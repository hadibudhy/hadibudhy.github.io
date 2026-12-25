# Bank Telemarketing Targeting

This project analyzes the UCI Bank Marketing dataset (`bank_marketing.zip`, CC BY 4.0). It covers `41,188` outbound calls from May 2008 to November 2010 using the 10-stage structured problem-solving framework.

## Local Reproduction

Put `bank_marketing.zip` and `inventory.json` in `analysis_data/raw/` and `analysis_data/`. Then run these commands:

```bash
python projects/bank-telemarketing-targeting/analyze.py
python projects/bank-telemarketing-targeting/check.py
python projects/bank-telemarketing-targeting/publish.py
python -m pytest analytics/tests/test_bank_telemarketing_targeting.py -q
```
