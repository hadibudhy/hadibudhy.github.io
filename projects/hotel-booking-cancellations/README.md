# Hotel Booking Cancellations & Revenue Exposure

Reproducible revenue-management and temporal-backtest analysis of the Portuguese hotel booking demand dataset (`hotels.csv`, `119,390` raw rows / `117,398` valid commercial bookings, CC BY 4.0), structured around the 10-stage hypothesis-driven problem-solving framework.

## Local Reproduction

Ensure `hotels.csv` and `sources.json` are present in `analysis_data/portfolio-sources/`, then run:

```bash
python projects/hotel-booking-cancellations/analyze.py
python projects/hotel-booking-cancellations/check.py
python projects/hotel-booking-cancellations/publish.py
python -m pytest analytics/tests/test_hotel_booking_cancellations.py -q
```
