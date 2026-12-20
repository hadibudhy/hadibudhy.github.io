"""Independent DuckDB reconstruction of the annual changes and forecast errors."""
from analyze import SOURCE, OUT, panel, predict
import duckdb
import json
import numpy as np

data = json.loads(OUT.read_text())
db = duckdb.connect()
db.execute("""
    create table weeks as
    select TreatmentLocation as site, dense_rank() over (order by WeekEndingDate) - 1 as week_no,
           NumberOfAttendancesEpisode as n, NumberOver4HoursEpisode as delayed,
           NumberOver8HoursEpisode as long_wait, NumberOver12HoursEpisode as extreme
    from read_csv_auto(?)
    where AttendanceCategory = 'Unplanned' and WeekEndingDate >= 20231203
""",[str(SOURCE)])
assert db.sql("select count(*),count(distinct (site,week_no)) from weeks").fetchone() == (4740,4740)

for key, name in zip(data["fields"][2:],["delayed","long_wait","extreme"]):
    old,new,vol,rate = db.sql(f"""
        with parts as (
          select site, week_no>=106 as recent, sum(n) as visits, sum({name}) as events
          from weeks where week_no>=54 group by all
        )
        select sum(a.events),sum(b.events),
               sum((b.visits-a.visits)*(a.events/a.visits+b.events/b.visits)/2),
               sum((b.events/b.visits-a.events/a.visits)*(a.visits+b.visits)/2)
        from parts a join parts b using(site) where not a.recent and b.recent
    """).fetchone()
    k=data["fields"].index(key)
    assert [old,new] == [year["totals"][k] for year in data["years"]]
    assert round(vol,4) == data["drivers"][key]["volume"]
    assert round(rate,4) == data["drivers"][key]["rate"]

for start, year in zip([54,106], data["years"]):
    actual=db.sql(f"""
        with totals as (
          select site,t,
            sum(delayed) filter(where week_no between t and t+3) as y,
            sum(n) filter(where week_no between t and t+3) as actual_n,
            sum(delayed) filter(where week_no between t-52 and t-49) as seasonal,
            sum(delayed) filter(where week_no between t-10 and t-3)/2 as recent,
            sum(n) filter(where week_no between t-10 and t-3)/2 as estimate_n,
            sum(delayed) filter(where week_no between t-54 and t-3) /
            sum(n) filter(where week_no between t-54 and t-3) as rate
          from weeks cross join range({start},{start+52},4) origins(t) group by all
        )
        select 100*sum(abs(y-seasonal))/sum(y), 100*sum(abs(y-recent))/sum(y),
               100*sum(abs(y-estimate_n*rate))/sum(y),100*sum(abs(y-actual_n*rate))/sum(y)
        from totals
    """).fetchone()
    for value,rule in zip(actual,["seasonal","recent","annualRate","oracleVolume"]):
        assert round(value,5)==year["forecast"][rule]["wape"]
_,rows=panel(SOURCE)
for t in range(54,158,4):
    before,rate=predict(rows,t)
    altered=rows.copy()
    altered[:,t-2:]=999
    after,other=predict(altered,t)
    np.testing.assert_array_equal(rate,other)
    for rule in before:
        np.testing.assert_array_equal(before[rule],after[rule])
print("Three decompositions, eight WAPE estimates and 26 leakage checks passed.")
