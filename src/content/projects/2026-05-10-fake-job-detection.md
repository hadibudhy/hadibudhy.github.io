---
title: "Detecting fake job posts with machine learning"
date: 2026-05-10
capabilities:
  - data-science
domains:
  - risk-fraud
  - operations
tags: ["Python","scikit-learn","LightGBM"]
excerpt: "On 3,576 test posts, LightGBM caught 126 scams in 130 alerts. Logistic regression caught 26 more scams but required 84 more reviews."
problem: "A job platform must catch scams without overwhelming reviewers or delaying legitimate posts. I compared two screening policies against the same historical labels."
result: "On 3,576 test posts, LightGBM caught 126 scams in 130 alerts. Logistic regression caught 26 more scams but required 84 more reviews."
decision: "Choose the threshold against review capacity and audit unflagged posts."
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

## What does another review buy?

Only 866 of the 17,880 posts in [EMSCAD](https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction) carry a fraud label. Calling every post legitimate would achieve 95.2% accuracy and miss every scam. I focused on the two costs the platform can influence, missed scams and review volume.

| Model and threshold | Reviews | Scams caught | Missed | False alerts |
|---|---:|---:|---:|---:|
| Combined, 0.50 | 124 | 121 | 52 | 3 |
| Combined, 0.30 | 130 | 126 | 47 | 4 |
| Text only, 0.50 | 214 | 152 | 21 | 62 |

The validation-selected combined model reached **96.9% precision and 72.8% recall**. The text model reached 87.9% recall. Compared with the combined model at 0.30, that means 58 additional legitimate posts flagged and about 3.2 additional reviews per net extra scam caught. The two queues may flag different posts.

![The text model led on recall and average precision. The tuned combined model led on F1, the harmonic mean of precision and recall.](/images/fake-job-all-models.png)

## Separate threshold selection from evaluation

I split the 2012–2014 records into 10,728 training, 3,576 validation and 3,576 test posts, preserving class proportions. I chose the combined model’s threshold by maximizing validation F1 before inspecting the test labels. Each evaluation split had 173 scams.

![At 0.30 the combined model correctly classified 3,399 legitimate posts and 126 scams. It missed 47 scams and raised four false alerts.](/images/fake-job-threshold-cv.png)

F1 gives a reproducible starting point. It does not encode reviewer capacity. Even the 96.9% precision estimate rests on just 130 alerts. A lower fraud rate in a new population could reduce it further.

## Recommendation

Start with human review in shadow mode. Use the combined model when capacity is tight and the text model as a challenger where missed scams carry greater cost. Neither result supports automatic rejection.

On a later month of postings, label a random sample of unflagged posts as well as the review queue. Measure missed scams, false alerts, review time and appeals by language and industry. Freeze the threshold before the next test. Keep manual routing if the queue exceeds capacity or the audited miss rate worsens.

## Technical notes

I fit a class-weighted logistic regression to TF-IDF unigrams and bigrams. The combined model joins 100 truncated SVD components with profile features for LightGBM. Encoders and text transforms fit on training rows only. Random splits can share templates and employers, and do not measure drift. A future evaluation should hold out both time and employer groups.

![In development data, “data entry” appeared in a 16.6 percentage point larger share of fake posts. Each term counts once per posting.](/images/fake-job-keywords.png)

![A separate profile-only LightGBM split most often on capitalization, text length, industry and word count. Split frequency cannot establish a cause.](/images/fake-job-feature-importance.png)

The [model script](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/fake-job-detection/fake_job_ml_v2.py) pins the snapshot, uses split seeds 42 and 43, and prints each confusion matrix. Average precision summarizes the precision-recall curve across thresholds.
