"""Compare fixed-origin, four-week emergency department workload forecasts."""
from pathlib import Path
from hashlib import sha256
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "analysis_data/portfolio-sources/weekly-ae.csv"
PIN = "276ec8312401545c5365d5545de83f788e0fd8e962785095cdb4c2ca13ba9d12"
OUT = ROOT / "public/data/emergency-care-metrics.json"
FIELDS = ["NumberOfAttendancesEpisode", "NumberWithin4HoursEpisode",
          "NumberOver4HoursEpisode", "NumberOver8HoursEpisode", "NumberOver12HoursEpisode"]


def panel(path):
    if sha256(path.read_bytes()).hexdigest() != PIN:
        raise ValueError("Unexpected PHS snapshot. Review the revision before rerunning.")
    raw = pd.read_csv(path)
    visits = raw.loc[raw.AttendanceCategory.eq("Unplanned")].copy()
    visits["date"] = pd.to_datetime(visits.WeekEndingDate, format="%Y%m%d")
    assert raw.shape == (43904, 14) and len(visits) == 18509
    assert not visits.isna().any().any()
    v, short, four, eight, twelve = visits[FIELDS].to_numpy().T
    assert np.all((v == short+four) & (short >= 0) & (four >= eight) & (eight >= twelve) & (twelve >= 0))
    key = ["TreatmentLocation", "date"]
    repeats = visits.loc[visits.duplicated(key), key]
    assert repeats.shape[0] == 1 and repeats.iloc[0].date == pd.Timestamp("2015-05-03")
    dates = pd.date_range(end=visits.date.max(), periods=158, freq="W-SUN")
    included = visits.loc[visits.date.isin(dates)].sort_values(key)
    assert len(included) == 30*158 and included.TreatmentLocation.nunique() == 30
    assert not included.duplicated(key).any() and included[FIELDS[0]].min() > 0
    assert included.groupby("TreatmentLocation").HBT.nunique().max() == 1
    data = included[FIELDS].to_numpy().reshape(30,158,5)
    return dates, data


def decompose(old, new, column, keep=None):
    if keep is not None:
        old, new = old[keep], new[keep]
    n0, n1 = old[:,0], new[:,0]
    p0, p1 = old[:,column]/n0, new[:,column]/n1
    volume = float(((n1-n0)*(p0+p1)/2).sum())
    rate = float(((p1-p0)*(n0+n1)/2).sum())
    delta = int((new[:,column]-old[:,column]).sum())
    assert abs(volume+rate-delta) < 1e-6
    return dict(volume=round(volume,4), rate=round(rate,4), change=delta,
                sitesRateUp=int((p1>p0).sum()), sitesRateDown=int((p1<p0).sum()))


def predict(data, origin, gap=2, lookback=8, column=2):
    # The target rows never enter this function's historical aggregates.
    end = origin-gap
    assert end >= 52 and gap >= 0
    recent = data[:,end-lookback:end].sum(1)
    annual = data[:,end-52:end].sum(1)
    last_year = data[:,origin-52:origin-48].sum(1)
    volume = recent[:,0]*4/lookback
    rate = annual[:,column]/annual[:,0]
    return {"seasonal":last_year[:,column], "annualRate":volume*rate,
            "recent":recent[:,column]*4/lookback}, rate


def backtest(data, start, gap=2, lookback=8, column=2, detail=False):
    errors = {k:[] for k in ("seasonal","annualRate","recent","oracleVolume")}
    actual = []
    for t in range(start,start+52,4):
        forecasts, rate = predict(data,t,gap,lookback,column)
        outcome = data[:,t:t+4].sum(1)
        # Hindsight-only diagnostic. Never a candidate forecast.
        forecasts["oracleVolume"] = outcome[:,0]*rate
        actual.append(outcome[:,column])
        for name, prediction in forecasts.items():
            errors[name].append(prediction-outcome[:,column])
    y = np.array(actual)
    errors = {name:np.array(e) for name,e in errors.items()}
    result = {}
    for name,e in errors.items():
        result[name] = dict(wape=round(float(abs(e).sum()/y.sum()*100),5),
                            bias=round(float(e.sum()/y.sum()*100),5),
                            mae=round(float(abs(e).mean()),3))
    if detail:
        difference = abs(errors["recent"])-abs(errors["annualRate"])
        rng = np.random.default_rng(2026)
        draws = rng.integers(0, len(data), (4000,len(data)))
        gap_pp = 100*difference.sum(0)[draws].sum(1)/y.sum(0)[draws].sum(1)
        result["paired"] = dict(interval=np.quantile(gap_pp,[.025,.975]).round(4).tolist(),
                                sitesBetter=int((difference.sum(0)<0).sum()),
                                periodsBetter=int((difference.sum(1)<0).sum()))
        result["periods"] = [
            {"observed":int(y[i].sum()), **{k:round(float(abs(e[i]).sum()),4) for k,e in errors.items()}}
            for i in range(len(y))]
    return result


def main():
    dates, data = panel(SOURCE)
    before, after = data[:,54:106].sum(1), data[:,106:].sum(1)
    results = {"sourceSha256":PIN,"rawRows":43904,"analysisRows":4740,
               "start":str(dates[0].date()),"end":str(dates[-1].date()),"sites":len(data),
               "fields":FIELDS,"years":[],"drivers":{}}
    for t in (54,106):
        block = data[:,t:t+52]
        results["years"].append({"firstWeek":str(dates[t].date()),"lastWeek":str(dates[t+51].date()),
            "totals":block.sum((0,1)).tolist(),"forecast":backtest(data,t,detail=True)})
    for col in (2,3,4):
        results["drivers"][FIELDS[col]] = decompose(before,after,col)
    size = before[:,0] <= np.median(before[:,0])
    results["byPriorVolume"] = {key:{"drivers":decompose(before,after,2,m),
        "forecast":backtest(data[m],106)} for key,m in [("smaller",size),("larger",~size)]}
    results["sensitivity"] = {f"gap{g}_window{w}_over{h}":backtest(data,106,g,w,c)
              for g,w,h,c in [(2,4,4,2),(2,13,4,2),(4,8,4,2),(2,8,8,3),(2,8,12,4)]}
    OUT.write_text(json.dumps(results,indent=2,allow_nan=False)+"\n", encoding="utf-8",newline="\n")
    for y in results["years"]:
        print(y["firstWeek"], y["lastWeek"],y["totals"],{k:v for k,v in y['forecast'].items() if k!='periods'})
    print(results['drivers'],results['byPriorVolume'])
    for k,v in results['sensitivity'].items():print(k,[m['wape'] for m in v.values()])


if __name__ == "__main__":
    main()
