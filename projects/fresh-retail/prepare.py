"""Read pinned FreshRetailNet snapshots without writing to them. One row per pair-day."""
from pathlib import Path
import argparse
import hashlib
import json
import platform

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "analysis_data/portfolio-sources"
BUILD = ROOT / "tmp/frn"
REVISION = "c374e85975c82816c495acfa904cc55ab14a47d3"
HASHES = {
    "train": "6706832db892bbae4969c19d87e07975d2543d2ba7d7d4756360654785de5a3d",
    "eval": "1b118840664280c6b88bffc84c80ee1f54c05d911e354b7599e5da10995e960e",
}
START = np.datetime64("2024-03-28")
IDS = ["city_id", "store_id", "management_group_id", "first_category_id",
       "second_category_id", "third_category_id", "product_id"]
COVARIATES = ["discount", "holiday_flag", "activity_flag", "precpt", "avg_temperature", "avg_humidity", "avg_wind_level"]
N = 50_000


def digest(path):
    if path.suffix in {".json", ".py", ".sql", ".md"}:
        # Git may convert line endings on Windows.
        return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_split(source, split, start, days):
    path = source / f"fresh-{split}.parquet"
    require(digest(path) == HASHES[split], f"Unexpected {split} snapshot. Check the source revision.")
    file = pq.ParquetFile(path)
    require(file.metadata.num_rows == N * days, "Unexpected number of daily rows.")
    require(set(file.schema_arrow.names) == set(IDS + COVARIATES + [
        "dt", "hours_sale", "hours_stock_status", "sale_amount", "stock_hour6_22_cnt"
    ]), "Input fields changed.")
    data = {key: [] for key in IDS + ["day", "flags", "sales", "silent", "evening", "discount"]}
    hourly = np.zeros((24, 3), dtype=np.int64)
    bounds = {}
    zero_day = np.zeros(3, dtype=np.int64)
    discounts = np.zeros(2, dtype=np.int64)
    for batch in file.iter_batches(batch_size=32768):
        require(not any(c.null_count for c in batch.columns), "A source field contains nulls.")
        for key in ["hours_sale", "hours_stock_status"]:
            column = batch.column(key)
            require(column.values.null_count == 0 and np.all(pc.list_value_length(column).to_numpy() == 24),
                    f"Invalid hourly array in {key}.")
        hours = batch.column("hours_sale").values.to_numpy().reshape(-1, 24)
        stock = batch.column("hours_stock_status").values.to_numpy().reshape(-1, 24)
        require(np.isfinite(hours).all() and hours.min() >= 0, "Invalid normalized sales.")
        require(np.all((stock == 0) | (stock == 1)), "Unexpected stock code.")
        date = pc.strptime(batch.column("dt"), format="%Y-%m-%d", unit="s").to_numpy()
        day = (date.astype("datetime64[D]") - START).astype("int16")
        flags = batch.column("stock_hour6_22_cnt").to_numpy()
        total = batch.column("sale_amount").to_numpy()
        require(np.allclose(total, hours.sum(1), rtol=0, atol=1e-6), "Daily sales do not reconcile.")
        require(np.array_equal(flags, stock[:, 6:22].sum(1)), "Flag count does not match slots 6 to 21.")
        for key in IDS + COVARIATES + ["sale_amount", "stock_hour6_22_cnt"]:
            values = batch.column(key).to_numpy()
            require(np.isfinite(values).all(), f"Nonfinite {key}.")
            if key in ["holiday_flag", "activity_flag"]:
                require(np.isin(values, [0, 1]).all(), f"Invalid {key}.")
            lo, hi = bounds.get(key, (np.inf, -np.inf))
            bounds[key] = [float(min(lo, values.min())), float(max(hi, values.max()))]
            if key in IDS:
                require(values.min() >= 0 and values.max() < 32768, "Check identifier range.")
                data[key].append(values.astype("int16"))
        discount = batch.column("discount").to_numpy()
        discounts += [(discount == 0).sum(), (discount > 1).sum()]
        zero_day += np.bincount(np.where(flags == 0, 0, np.where(flags == 16, 2, 1))[total == 0], minlength=3)
        hourly[:, 0] += stock.sum(0)
        hourly[:, 1] += ((stock == 1) & (hours > 0)).sum(0)
        hourly[:, 2] += (hours > 0).sum(0)
        data["day"].append(day)
        data["flags"].append(flags.astype("int8"))
        data["sales"].append(hours[:, 6:22].sum(1))
        data["silent"].append(((stock[:, 6:22] == 1) & (hours[:, 6:22] == 0)).sum(1).astype("int8"))
        data["evening"].append(stock[:, 16:22].sum(1).astype("int8"))
        data["discount"].append(discount.copy())

    flat = {key: np.concatenate(items) for key, items in data.items()}
    idx = np.lexsort((flat["day"], flat["product_id"], flat["store_id"]))
    arrays = {key: values[idx].reshape(N, days) for key, values in flat.items()}
    require(np.all(arrays.pop("day") == np.arange(start, start+days)), "Dates must cover one consecutive window.")
    dimensions = {}
    for key in IDS:
        ids = arrays.pop(key)
        require(np.all(ids == ids[:, :1]), f"Unstable {key} within a pair.")
        dimensions[key] = ids[:, 0].copy()
    pairs = set(zip(dimensions["store_id"].tolist(), dimensions["product_id"].tolist()))
    require(len(pairs) == N, "Nonunique store-product keys.")
    require(len(set(zip(dimensions["store_id"], dimensions["city_id"]))) == 898, "Store-city mismatch.")
    require(len(set(zip(*(dimensions[k] for k in IDS[2:])))) == 865, "Product hierarchy mismatch.")
    counts = {key: len(np.unique(ids)) for key, ids in dimensions.items()}
    require([counts[k] for k in IDS] == [18, 898, 7, 32, 84, 233, 865], "Unexpected hierarchy sizes.")
    f = arrays["flags"]
    partial = (f > 0) & (f < 16)
    profile = {
        "rows": int(f.size), "first": str(START + start), "last": str(START + start + days - 1),
        "distinctIds": counts, "fields": file.schema_arrow.names, "ranges": bounds,
        "zeroDiscount": int(discounts[0]), "aboveOneDiscount": int(discounts[1]),
        "zeroDailySalesByState": zero_day.tolist(),
        "dayCounts": [int((f == 0).sum()), int(partial.sum()), int((f == 16).sum())],
        "partialHours": int(f[partial].sum()), "totalFlags": int(f.sum()),
        "flagHoursWithSales": int(hourly[6:22, 1].sum()),
        "hours": {"flags": hourly[:, 0].tolist(), "flagsWithSales": hourly[:, 1].tolist(),
                  "positiveSales": hourly[:, 2].tolist()},
    }
    return dimensions, arrays, profile


def prepare(source=RAW, build=BUILD):
    build.mkdir(exist_ok=True, parents=True)
    physical = {"hashes": HASHES, "revision": REVISION,
                "versions": {"python": platform.python_version(), "numpy": np.__version__, "pyarrow": pa.__version__}}
    parts = []
    for split, start, days in [("train", 0, 90), ("eval", 90, 7)]:
        dims, rows, info = read_split(source, split, start, days)
        if parts:
            require(all(np.array_equal(dims[k], first[k]) for k in IDS), "The evaluation panel changed.")
        else:
            first = dims
        parts.append(rows)
        physical[split] = info
        print(split, {k: v for k,v in info.items() if k not in ("ranges", "fields", "hours")}, flush=True)
    dense = {key: np.concatenate([part[key] for part in parts], axis=1) for key in parts[0]}
    np.savez(build / "panel.npz", **first, **dense)
    physical["panelHash"] = digest(build / "panel.npz")
    save_json(build / "audit.json", physical)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=RAW, type=Path)
    args = parser.parse_args()
    prepare(args.source)
