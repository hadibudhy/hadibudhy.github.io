"""Fixed-origin backtest. Run prepare.py first. Only aggregate results leave tmp/."""
import json

import lightgbm as lgb
import numpy as np

from prepare import BUILD, HASHES, N, START, digest, require, save_json

SEED = 402
RULES = ["partial7", "partial28", "all7", "zero7"]
CAPACITIES = [2500, 5000, 10000]
MAIN = 5000
ORIGINS = list(range(34, 91, 7))
PARAMS = dict(objective="regression", learning_rate=0.08, num_leaves=15, min_data_in_leaf=200,
              deterministic=True, force_col_wise=True, num_threads=3, seed=SEED, verbosity=-1)
ROUNDS = 55


def load_panel():
    audit = json.loads((BUILD / "audit.json").read_text())
    require(audit["hashes"] == HASHES and audit["panelHash"] == digest(BUILD / "panel.npz"),
            "Stale intermediate data. Run prepare.py.")
    with np.load(BUILD / "panel.npz") as data:
        return dict(data), audit


def partial(flags):
    return np.where(flags < 16, flags, 0)


def past(panel, t):
    """Build a weekly score from a strict 28-day prefix. No identifiers or future covariates."""
    require(t >= 28, "A 28-day history is required.")
    flags, sales, discount = [panel[k][:, t-28:t] for k in ("flags", "sales", "discount")]
    f = partial(flags)
    scores = {
        "partial7": f[:, -7:].sum(1),
        "partial28": f.sum(1) / 4,
        "all7": flags[:, -7:].sum(1),
        "zero7": (sales[:, -7:] == 0).sum(1),
    }
    features = {}
    for start in (0, 7, 14, 21):
        week = slice(start, start+7)
        features[f"partial_{start}"] = f[:, week].sum(1)
        features[f"affected_days_{start}"] = (f[:, week] > 0).sum(1)
        features[f"full_days_{start}"] = (flags[:, week] == 16).sum(1)
        features[f"sales_{start}"] = sales[:, week].sum(1)
    features["partial28"] = scores["partial28"]
    features["partial_last2"] = f[:, -2:].sum(1)
    features["sales_last2"] = sales[:, -2:].sum(1)
    features["zero7"] = scores["zero7"]
    features["discounted_days"] = ((discount > 0) & (discount < 1)).sum(1)
    features["discount_unknown"] = ((discount <= 0) | (discount > 1)).sum(1)

    history = sales.reshape(-1, 4, 7)
    clear = flags.reshape(-1, 4, 7) == 0
    usual = history.mean(1)
    available = np.divide((history * clear).sum(1), clear.sum(1), out=usual.copy(), where=clear.any(1))
    forecasts = {"last": history[:, -1], "mean4": usual, "clear4": available}
    return scores, features, forecasts, int((~clear.any(1)).sum())


def train_and_predict(X, y, current):
    names = list(current)
    train = lgb.Dataset(np.vstack(X), label=np.concatenate(y), feature_name=names)
    model = lgb.train(PARAMS, train, num_boost_round=ROUNDS)
    return model.predict(np.column_stack(list(current.values())), num_threads=3).clip(0, 105)


def select(score, k, tie, store=None):
    """Central or store-specific ranking. Largest remainder allocation keeps the total exact."""
    order = np.lexsort((tie, -score))
    selected = np.zeros(len(score), dtype=bool)
    if store is None:
        selected[order[:k]] = True
    else:
        size = np.bincount(store)
        quota, remainder = np.divmod(size * k, len(score))
        quota[np.argsort(-remainder, kind="stable")[:k - quota.sum()]] += 1
        grouped = order[np.argsort(store[order], kind="stable")]
        ranks = np.arange(len(store)) - np.repeat(size.cumsum() - size, size)
        selected[grouped] = ranks < quota[store[grouped]]
        require(np.array_equal(np.bincount(store[selected], minlength=len(size)), quota), "Store quota mismatch.")
    require(selected.sum() == k, "Review capacity mismatch.")
    return selected


def ratio(n, d):
    return round(float(n.sum() / d.sum() * 100), 6) if d.sum() else None


def paired(gaps, panel):
    """Resample whole stores and, separately, whole products. Keep each pair's rows together."""
    out = {}
    for key in ["store_id", "product_id"]:
        ids = panel[key]
        n = int(ids.max()) + 1
        rng = np.random.default_rng(SEED)
        sampled = rng.integers(0, n, size=(2000, n))
        for name, (delta, denominator) in gaps.items():
            numerator = np.bincount(ids, delta, minlength=n)[sampled].sum(1)
            total = np.bincount(ids, denominator, minlength=n)[sampled].sum(1)
            ci = np.quantile(numerator / total * 100, [.025, .975])
            out.setdefault(name, {"pp": ratio(delta, denominator)})[key] = ci.round(6).tolist()
    return out


def sales_test(actual, flags, forecasts, gaps):
    results = {}
    for scope, mask in [("all", np.ones_like(flags, bool)), ("clear", flags == 0), ("partial", partial(flags) > 0),
                        ("full", flags == 16)]:
        total = (actual * mask).sum(1)
        scores = {}
        errors = {}
        for key, forecast in forecasts.items():
            diff = (forecast - actual) * mask
            errors[key] = np.abs(diff).sum(1)
            scores[key] = {"wape": ratio(errors[key], total), "bias": ratio(diff.sum(1), total),
                           "absoluteError": round(float(errors[key].sum()), 6)}
        if scope in ("all", "clear"):
            gaps[f"clear4_minus_mean4_{scope}"] = (errors["clear4"] - errors["mean4"], total)
        results[scope] = {"rows": int(mask.sum()), "volume": round(float(total.sum()), 6), "scores": scores}
    return results


def segments(panel, masks, target, sales, forecasts, prior):
    results = {}
    stores = panel["store_id"]
    sizes = np.bincount(stores)
    groups = {
        "productGroup": panel["management_group_id"],
        "storeAssortment": np.where(sizes[stores] <= np.median(sizes), "smaller", "larger"),
        "salesHistory": np.where(prior <= np.median(prior), "lower", "higher"),
    }
    for name, values in groups.items():
        rows = {}
        for value in np.unique(values):
            m = values == value
            rows[str(value)] = {
                "pairs": int(m.sum()), "target": int(target[m].sum()),
                "selected": {key: int(chosen[m].sum()) for key, chosen in masks.items()},
                "covered": {key: int(target[m & chosen].sum()) for key, chosen in masks.items()},
                "salesWape": {key: ratio(abs(forecast[m] - sales[m]), sales[m]) for key, forecast in forecasts.items()},
            }
        results[name] = rows
    return results


def robustness(panel, scores, masks, target, prior, rule, tie):
    """Post-comparison sensitivity checks. No model refitting or selection."""
    low = prior <= np.median(prior)
    matched = np.zeros(N, dtype=bool)
    for group in (low, ~low):
        slots = int(masks[rule][group].sum())
        matched[group] = select(scores["model"][group], slots, tie[group])
    delta = target * (masks["model"].astype(int) - masks[rule])
    group_checks = {}
    for key in ("city_id", "product_id"):
        net = np.bincount(panel[key], delta)
        totals = np.bincount(panel[key], target)
        removed = 100 * (delta.sum() - net) / (target.sum() - totals)
        group_checks[key] = {
            "groups": len(net), "positive": int((net > 0).sum()), "negative": int((net < 0).sum()),
            "leaveOneOutRange": [round(float(removed.min()), 6), round(float(removed.max()), 6)],
            "largestNetGainHours": int(net.max()), "largestNetLossHours": int(net.min()),
        }
    return {
        "sameMixHours": int(target[matched].sum()), "sameMixPairs": int(matched.sum()),
        "pastSalesWeightedShare": {key: ratio(target*prior*mask, target*prior) for key, mask in masks.items()},
        "overlap": int((masks[rule] & masks["model"]).sum()), "groups": group_checks,
    }


def evaluate(panel, t, scores, forecasts, rule, tie):
    week = slice(t, t+7)
    flags = panel["flags"][:, week]
    actual = panel["sales"][:, week]
    stores = panel["store_id"]
    target = partial(flags).sum(1)
    gaps = {}
    out = {
        "from": str(START + t), "through": str(START + t + 6),
        "trainingWeeks": ORIGINS.index(t),
        "targetHours": int(target.sum()), "allHours": int(flags.sum()),
        "sales": sales_test(actual, flags, forecasts, gaps),
        "capacities": {},
    }
    for k in CAPACITIES:
        masks = {name: select(score, k, tie) for name, score in scores.items()}
        masks["quota"] = select(scores[rule], k, tie, stores)
        masks["localModel"] = select(scores["model"], k, tie, stores)
        masks["ceiling"] = select(target, k, tie)
        out["capacities"][str(k)] = {
            name: {"hours": int(target[chosen].sum()), "stores": int(np.unique(stores[chosen]).size),
                   "pairsWithFlags": int((target[chosen] > 0).sum())}
            for name, chosen in masks.items()
        }
        if k != MAIN:
            continue
        h = {name: chosen * target for name, chosen in masks.items()}
        gaps["partial7_minus_all7"] = (h["partial7"] - h["all7"], target)
        gaps["model_minus_rule"] = (h["model"] - h[rule], target)
        gaps["rule_minus_quota"] = (h[rule] - h["quota"], target)
        if t == 90:
            prior = panel["sales"][:, t-28:t].sum(1).round(6)
            out["segments"] = segments(panel, masks, target, actual, forecasts, prior)
            out["robustness"] = robustness(panel, scores, masks, target, prior, rule, tie)
            gaps["localModel_minus_quota"] = (h["localModel"] - h["quota"], target)
            np.savez(BUILD / "final-scores.npz", store=stores, product=panel["product_id"],
                     tie=tie, target=target, **scores, **{f"pick_{key}": m for key,m in masks.items()})
            no_sale = (panel["silent"][:, week] * (flags < 16)).sum(1)
            evening = (panel["evening"][:, week] * (flags < 16)).sum(1)
            out["alternateTargets"] = {
                label: {"total": int(y.sum()), "hours": {key: int(y[m].sum()) for key, m in masks.items()}}
                for label, y in [("allFlags", flags.sum(1)), ("noSale", no_sale), ("evening", evening)]
            }
            out["tieSensitivity"] = {
                name: [int(target[select(score, k, x)].sum()) for x in (np.arange(N), -np.arange(N))]
                for name, score in scores.items()
            }
            out["forecast"] = {
                key: {"mae": round(float(abs(score - target).mean()), 6),
                      "bias": ratio(score-target, target)}
                for key, score in scores.items() if key in ("model", "partial7", "partial28")
            }
            out["concentration"] = {str(p): int(np.sort(target)[-N*p//100:].sum()) for p in (1,5,10,20,50)}
            out["assortmentMedian"] = float(np.median(np.bincount(stores)))
            out["historyMedian"] = float(np.median(prior))
            out["intervals"] = paired(gaps, panel)
            out["coveredByDay"] = {key: partial(flags[m]).sum(0).tolist() for key,m in masks.items()}
            out["targetByDay"] = partial(flags).sum(0).tolist()
            out["noPriorPartial"] = int(target[scores["partial28"] == 0].sum())
    return out


def run():
    panel, audit = load_panel()
    tie = np.random.default_rng(SEED).permutation(N)
    X, y = [], []
    weeks = []
    backtests = []
    for t in ORIGINS:
        scores, features, forecasts, fallback = past(panel, t)
        if t >= 62:
            if t == 90:
                # Only completed development weeks set the transparent comparator.
                means = {}
                for key in RULES:
                    captures = []
                    for origin, ranks, _, _ in backtests:
                        target = partial(panel["flags"][:, origin:origin+7]).sum(1)
                        mask = select(ranks[key], MAIN, tie)
                        captures.append(target[mask].sum() / target.sum())
                    means[key] = float(np.mean(captures))
                rule = max(means, key=means.get)
                print("Development winner", rule, means, flush=True)
            scores["model"] = train_and_predict(X, y, features)
            backtests.append((t, scores, forecasts, fallback))
        if t < 90:
            X.append(np.column_stack(list(features.values())))
            y.append(partial(panel["flags"][:, t:t+7]).sum(1))
    for t, scores, forecasts, fallback in backtests:
        week = evaluate(panel, t, scores, forecasts, rule, tie)
        week["salesFallbackRows"] = fallback
        weeks.append(week)
        print(week["from"], week["targetHours"], week["capacities"][str(MAIN)]["model"]["hours"], flush=True)
    audit.pop("panelHash")
    save_json(BUILD / "results.json", {
        "audit": audit, "development": weeks[:-1], "final": weeks[-1], "rule": rule,
        "model": {"lightgbm": lgb.__version__, "features": list(features), "rounds": ROUNDS, "params": PARAMS},
        "bootstrapReplicates": 2000, "seed": SEED,
    })


if __name__ == "__main__":
    run()
