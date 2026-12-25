# Hotel Booking Cancellations & Revenue Exposure

This project analyzes the Portuguese hotel booking dataset (`hotels.csv`, CC BY 4.0). It covers `119,390` raw rows and `117,398` commercial bookings using the 10-stage structured problem-solving framework.

## Local Reproduction

Put `hotels.csv` and `sources.json` in `analysis_data/portfolio-sources/`. Then run these commands:

```bash
python projects/hotel-booking-cancellations/analyze.py
python projects/hotel-booking-cancellations/check.py
python projects/hotel-booking-cancellations/publish.py
python -m pytest analytics/tests/test_hotel_booking_cancellations.py -q
```
