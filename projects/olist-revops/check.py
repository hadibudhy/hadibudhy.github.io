"""Rebuild the funnel independently in DuckDB, using one temporary directory."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import duckdb
from analyze import ROOT, OUT

report = json.loads(OUT.read_text())
with TemporaryDirectory() as tmp, duckdb.connect() as db:
    for archive, tables in [("funnel",["marketing_qualified_leads","closed_deals"]),("commerce",["orders","order_items"])]:
        with ZipFile(ROOT/f"analysis_data/portfolio-sources/olist-{archive}.zip") as z:
            for table in tables:
                name = "olist_"+table+"_dataset.csv"
                path=Path(tmp)/name
                path.write_bytes(z.read(name))
                db.read_csv(str(path)).create_view(table)
    db.execute("""
      create table cohort as
      select l.mql_id, origin, first_contact_date as dt, won_date, seller_id,
             coalesce(date_diff('day',dt,won_date) between 0 and 29,false) as won
      from marketing_qualified_leads l left join closed_deals using (mql_id)
      where first_contact_date between date '2018-01-01' and date '2018-05-31'
        and (won_date is null or won_date >= first_contact_date)
    """)
    for metric,days in [("d14",14),("d30",30),("d60",60),("any30",30)]:
        clause="true" if metric=="any30" else "order_status='delivered'"
        db.execute(f"""
          create or replace temp table totals as
          with eligible_items as (
            select seller_id, order_purchase_timestamp as purchased, cast(price as decimal(16,2)) amount
            from orders join order_items using(order_id) where {clause}
          )
          select mql_id,origin,month(dt) as m,won,coalesce(sum(amount),0) as amount
          from cohort c left join eligible_items i
            on c.seller_id=i.seller_id and c.won and purchased>=won_date
            and purchased<won_date+interval {days} day
          group by all
        """)
        for name,r in [("overall",report["overall"]),*report["channels"].items()]:
            where="true" if name=="overall" else f"origin='{name}'"
            for suffix,row in [("",r)]+([] if name=="overall" else [(f" and m={i}",v) for i,v in enumerate(r["months"],1)]):
                actual=db.sql(f"""select count(*), countif(won), countif(amount>0), sum(amount)*100,max(amount)*100
                                  from totals where {where}{suffix}""").fetchone()
                assert actual==(row["leads"],row["wins"],row[metric]["active"],row[metric]["cents"],row[metric]["maxCents"])
print("DuckDB checks passed for all four windows/status rules, channel totals and 15 monthly cells.")
