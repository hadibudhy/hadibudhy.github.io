"""Exercise a replacement event snapshot in an isolated DuckDB database with dbt."""
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

import duckdb

PROJECT = Path(__file__).resolve().parents[1] / "analytics"


def main():
    with TemporaryDirectory() as directory:
        work = Path(directory)
        database = work / "replay.duckdb"
        profile = {"target": "replay", "outputs": {"replay": {"type": "duckdb", "path": database.as_posix()}}}
        (work / "profiles.yml").write_text(json.dumps({"ae_product_analytics": profile}), encoding="utf-8")
        command = ["dbt", "run", "--project-dir", str(PROJECT), "--profiles-dir", directory,
                   "--target-path", str(work / "build"), "--log-path", str(work / "logs"),
                   "--select", "+fct_product_funnel", "mart_event_quality", "--quiet"]
        with duckdb.connect(str(database)) as db:
            db.execute("create schema raw")
            db.execute("create table raw.events as select * from read_csv_auto(?)",
                       [str(PROJECT / "seeds/ci/events.csv")])
        run(command, cwd=work, check=True)
        with duckdb.connect(str(database)) as db:
            assert db.sql("select source_rows from mart_event_quality").fetchone() == (5,)
            # The replacement corrects a price, removes a purchase and adds two older events.
            db.execute("update raw.events set price=12 where source_row_number=1")
            db.execute("delete from raw.events where source_row_number=3")
            db.execute("""
                insert into raw.events values
                (6,'2020-01-01 00:03:30','cart',2,11,'electronics.video',null,20,101,'session-b'),
                (7,'2020-01-01 00:03:45','purchase',2,11,'electronics.video',null,20,101,'session-b')
            """)
        run(command, cwd=work, check=True)
        with duckdb.connect(str(database), read_only=True) as db:
            actual = db.sql("""
                select (select source_rows from mart_event_quality),
                       (select price from stg_rees46_events where source_row_number=1),
                       (select user_id from stg_rees46_events where event_type='purchase'),
                       identified_sessions, cart_sessions, purchase_sessions
                from fct_product_funnel
            """).fetchall()
            print("Rows, corrected price, purchasing user, sessions, carts, purchases", actual)
            assert actual == [(6, 12, "101", 2, 2, 1)], "The funnel does not reflect the replacement snapshot."


if __name__ == "__main__":
    main()
