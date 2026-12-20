"""Rebuild ranks, quotas, totals and forecast errors from raw Parquet in DuckDB."""
import argparse
import json
import math
from pathlib import Path

import duckdb
import numpy as np

from prepare import BUILD, HASHES, RAW, digest, require, save_json


def verify(source=RAW):
    for key, expected in HASHES.items():
        require(digest(source / f"fresh-{key}.parquet") == expected, "Source drift.")
    path = BUILD / "results.json"
    final = json.loads(path.read_text())["final"]
    with duckdb.connect(config={"memory_limit": "2GB", "threads": 4}) as db:
        db.from_parquet([str(source/f"fresh-{name}.parquet") for name in HASHES]).create_view("raw")
        with np.load(BUILD / "final-scores.npz") as scores:
            db.register("predictions", {key: scores[key] for key in ("store", "product", "tie", "model")})
        db.execute(Path(__file__).with_name("check.sql").read_text(encoding="utf-8"))
        rows, target = db.sql("select count(*),sum(outcome) from ranked").fetchone()
        require(rows == 50000 and target == final["targetHours"], "Target mismatch.")
        for k, cells in final["capacities"].items():
            slots = int(k)
            for rank, method in [("previous","partial7"), ("history","partial28"), ("all","all7"),
                                 ("zero","zero7"), ("model","model"), ("oracle","ceiling")]:
                result = db.sql(f"""
                    select sum(outcome), count(distinct store), countif(outcome>0)
                    from ranked where {rank}_rank <= {slots}
                """).fetchone()
                expected = cells[method]
                require(result == (expected["hours"], expected["stores"], expected["pairsWithFlags"]),
                        f"Rank mismatch for {k} {method}.")
            local = db.execute("""
                with allocations as (
                    select store, (count(*) * ?) // 50000 as base,
                           (count(*) * ?) % 50000 as frac
                    from ranked group by store
                ), quotas as (
                    select store, base + (row_number() over (order by frac desc,store)
                           <= ? - sum(base) over ())::int as allowance
                    from allocations
                )
                select count(*), sum(outcome), count(distinct store) from ranked
                join quotas using (store) where local_rank <= allowance
            """, [slots]*3).fetchone()
            require(local == (slots, cells["quota"]["hours"], cells["quota"]["stores"]), "Quota mismatch.")
        by_sales = db.sql("""
            select round(prev_sales,6) <= 18.7 as lower_sales,
                   sum(outcome * ((model_rank<=5000)::int - (history_rank<=5000)::int))
            from ranked group by 1 order by 1
        """).fetchall()
        for low, net in by_sales:
            segment = final["segments"]["salesHistory"]["lower" if low else "higher"]["covered"]
            require(net == segment["model"]-segment["partial28"], "Segment gain mismatch.")
        for scope, condition in [("all","true"),("clear","flags=0"),("partial","flags between 1 and 15"),("full","flags=16")]:
            for method, field in [("last","lag7"),("mean4","mean4"),("clear4","clear4")]:
                count, volume, wape, bias = db.sql(f"""
                    select count(*),sum(volume),100*sum(abs({field}-volume))/sum(volume),
                           100*sum({field}-volume)/sum(volume)
                    from errors where {condition}
                """).fetchone()
                actual = final["sales"][scope]
                require(count == actual["rows"] and math.isclose(volume, actual["volume"], abs_tol=1e-5)
                        and abs(wape-actual["scores"][method]["wape"]) < 1e-5
                        and abs(bias-actual["scores"][method]["bias"]) < 1e-5, f"Sales mismatch for {scope} {method}.")
    save_json(BUILD / "verified.json", {"resultsSha256": digest(path), "duckdb": duckdb.__version__})
    print("Raw SQL verified final outcomes, six rankings and store quotas at three capacities, sales groups and twelve forecast comparisons.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=RAW, type=Path)
    verify(parser.parse_args().source)
