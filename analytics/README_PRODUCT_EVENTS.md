# Product event foundation

The REES46 Electronics event source contains observed view, cart, and purchase events. It has no signup, impression, order ID, quantity, or experiment assignment. The product case therefore measures an observed browse-to-purchase journey and includes a same-product sensitivity check; it does not claim a deployed onboarding experiment.

The first model keeps every event, quarantines missing-session rows from ordered-session analysis, orders ties deterministically by event time, source row and event key, and records source quality beside funnel metrics.


## Snapshot refresh

The loader replaces the source table. Event time cannot identify corrections, deletions or late events in an older part of a new file. Staging rebuilds the table for each snapshot. This costs a full scan and avoids relying on row numbers that can change across files.

Run `python scripts/check_event_replay.py` at the repository root with dbt on PATH. The test runs dbt twice in a temporary database. The second snapshot corrects a price, removes the original purchase and adds a cart and purchase for another user. The purchase total stays at one. The check also verifies the purchasing user, price, event count and funnel steps.
