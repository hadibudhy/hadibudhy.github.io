---
title: "Detecting fake job posts with machine learning"
date: 2026-05-10
capabilities:
  - data-science
domains:
  - risk-fraud
  - operations
tags: ["Python","scikit-learn","LightGBM"]
excerpt: "On 3,576 test job posts, LightGBM caught 126 scams in 130 alerts—while a grouped employer holdout exposed how much random splits overstate generalization."
problem: "A job board must catch fraudulent postings without drowning reviewers or blocking legitimate employers. Which screening policy fits tight review capacity—and how well does it generalize to unseen companies?"
result: "On 3,576 random-split test posts, LightGBM caught 126 scams in 130 alerts (96.9% precision). Text-only logistic regression caught 26 more scams but required 84 more reviews—and company-grouped testing lowered recall sharply."
decision: "Run LightGBM in shadow human-review mode first, size the threshold to reviewer capacity, and evaluate on unseen employers and future months before automating any rejection."
featured: true
published: true
caseId: fake-job-detection
kind: flagship
codePath: tree/master/projects/fake-job-detection
displayOrder: 2
evidenceManifest: /data/evidence/fake-job-detection.json
evidenceVisuals:
  - /images/fake-job-all-models.png
  - /images/fake-job-threshold-cv.png
  - /images/fake-job-keywords.png
  - /images/fake-job-feature-importance.png
header:
  teaser: /images/fake-job-all-models.png
---

## Why accuracy is the wrong metric for scam detection

In the **17,880** job postings from the public **EMSCAD** dataset, only **866 (4.8%)** are fraudulent. A lazy system that approves *every* post achieves **95.2% accuracy** while missing every single scam.

For a trust-and-safety team, the real decision is a trade-off between **missed scams** and **human review workload**. I compared two screening models—a combined **LightGBM** model (text + structured fields) and a **text-only logistic regression**—and then stress-tested both against *unseen employers* so random-split optimism wouldn't fool the launch plan.

## What does every extra review buy?

I split the records into `10,728` training, `3,576` validation, and `3,576` test posts (`173` scams in each evaluation split). Thresholds were chosen strictly on validation data before touching test labels.

| Model and threshold | Reviews | Scams caught | Missed | False alerts |
|---|---:|---:|---:|---:|
| Combined, 0.50 | 124 | 121 | 52 | 3 |
| Combined, 0.30 | 130 | 126 | 47 | 4 |
| Text only, 0.50 | 214 | 152 | 21 | 62 |

At its validation-selected `0.30` threshold, the combined **LightGBM** model reached **96.9% precision** and **72.8% recall**—catching **126 of 173 scams** while raising just **4 false alerts**. The text-only model pushed recall up to **87.9%** (`+26` extra scams caught), but flagged **58 more legitimate posts**—costing about **3.2 extra reviews per net additional scam caught**.

![The text-only model led on recall and average precision, while the tuned combined LightGBM model achieved the best F1 balance of precision and recall.](/images/fake-job-all-models.png)

![At threshold 0.30, combined LightGBM correctly approved 3,399 legitimate posts and flagged 130 total—catching 126 scams with only 4 false alerts.](/images/fake-job-threshold-cv.png)

## Missing metadata and unseen employers expose hidden risk

Aggregate test scores hide *where* fraud actually lives. Checking subgroups across the full dataset shows fraud concentrates heavily in incomplete listings:
- **No `company_profile` (`3,308` posts):** **17.74% fraud** (`587` of `866` scams, **67.8%**) versus **1.91%** with a profile (**9.3×** higher).
- **No company logo (`3,660` posts):** **15.93% fraud** versus **1.99%** (**8.0×** higher).
- **Telecommuting (`767` posts):** **8.34% fraud** versus **4.69%** for on-site listings.

Even more importantly, a *random* split allows identical templates or employers to appear in both training and test sets. To measure that leakage directly, I re-ran both models on an **80/20 company-grouped holdout** (`4,856` groups built from normalized `company_profile`, fallback `title|location`; `4,034` test posts, `266` scams):

| Grouped holdout (`4,034` test posts, `266` scams) | Reviews | Scams caught | False alerts | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| Combined LightGBM, 0.30 | 156 | 136 | 20 | 87.2% | 51.1% |
| Text-only Logistic, 0.50 | 312 | 172 | 140 | 55.1% | 64.7% |

Both models dropped substantially on unseen employers: **LightGBM precision fell from `96.9%` to `87.2%` and recall fell from `72.8%` to `51.1%`**, while **text-only false alerts jumped to `140`**.

## What this means for trust-and-safety teams

Random-split metrics dramatically overstate how well a scam detector handles brand-new fraudsters. Even a strong `96.9%` random-split precision rests on just `130` alerts—and drops to `87.2%` when employers are held out together. Human review remains essential, and missing company profiles or logos already provide a strong, interpretable risk signal.

## Recommendation

**Launch in human-reviewed shadow mode—never automate rejections from these scores.**

1. **Match the model to capacity.** Use the combined **LightGBM** model when reviewer queues are tight (`87%` grouped precision), or test the text-only model as a challenger where missed scams carry higher financial or safety cost.
2. **Audit unflagged posts on future data.** On a newer month of postings, label a random sample of *unflagged* posts alongside the review queue to measure true missed scams, false alerts, review minutes, and appeals by language and industry.
3. **Freeze thresholds and keep guardrails.** Revert to manual routing if review queues exceed staffing capacity or audited miss rates worsen.

## Limitations and takeaway

EMSCAD covers historical 2012–2014 English-dominant postings without explicit employer IDs or timestamps for a forward time split. Word patterns and split counts describe correlations inside this sample, not causes of fraud.

**Key takeaway.** LightGBM offers far cleaner precision than text-only screening (`4` vs `62` random-split false alerts), yet holding out unseen employers dropped recall from `72.8%` to `51.1%`. Always stress-test fraud models on grouped holdouts and keep humans in the loop.

## Technical notes

![In development data, phrases like "data entry" appeared 16.6 percentage points more often in fake postings (each term counted once per post).](/images/fake-job-keywords.png)

![In a profile-only LightGBM model, capitalization, text length, industry, and word count led split counts—descriptive signals, not proof of causation.](/images/fake-job-feature-importance.png)

**Pipeline and reproduction.** The text model fits class-weighted logistic regression on TF-IDF unigrams/bigrams. Combined LightGBM joins `100` truncated SVD components with profile features; all transforms fit on training rows only. See [fake_job_ml_v2.py](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/fake-job-detection/fake_job_ml_v2.py) (seeds `42` and `43`) and the companion [check_grouped_holdout.py](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/fake-job-detection/check_grouped_holdout.py) script for subgroup distributions and the company-grouped split.
