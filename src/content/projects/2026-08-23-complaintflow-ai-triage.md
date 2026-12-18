---
title: "ComplaintFlow triage and escalation"
date: 2026-08-23
categories: [applied AI]
tags: ["FastAPI","Python","SQLite","pytest"]
excerpt: "The service and its keyword baseline matched the same 20 synthetic labels. All three unknown cases escalated."
problem: "Can support staff inspect a suggested queue and its source before acting? I built a routing prototype with playbook retrieval, fallback handling and a human review path."
result: "The service and its keyword baseline matched the same 20 synthetic labels. All three unknown cases escalated."
decision: "Keep human review until a separate holdout shows an advantage over the baseline."
featured: false
kind: completed
published: true
artifactLabel: AI & machine learning
codePath: tree/master/ai_engineering/complaintflow
caseId: complaintflow-ai-triage
primaryTrack: analytics-engineering
secondaryTracks: [product-analytics, experimentation-growth]
displayOrder: 9
evidenceManifest: /data/evidence/complaintflow-ai-triage.json
evidenceVisuals:
  - /images/portfolio-complaintflow-boundary.svg
  - /images/portfolio-complaintflow-fixture.svg
  - /images/complaintflow-evaluation-slices.svg
header:
  teaser: /images/complaintflow-architecture.svg
---

## A perfect score needs a baseline

A wrong route can delay a response. Unsupported guidance creates a separate risk even when the queue is correct. I tested routing, citations and escalation separately, starting with the simplest alternative to a hosted model.

The default local provider calls the **same keyword classifier** as the baseline. Both scored 1.00 macro-F1 across the five labels. The tie is expected. The experiment checks the service around the classifier and gives no evidence that a hosted model would improve routing.

![The fixture has 20 hand-written cases. The service cited a playbook on 17 of 17 routed cases, or 85% of all cases including escalations.](/images/portfolio-complaintflow-fixture.svg)

### Where the evidence is thin

![The fixture covers four standard cases, three unknowns, two with personal information, eight paraphrases and three short cases.](/images/complaintflow-evaluation-slices.svg)

Three successful escalations leave many plausible failure modes untested. A citation confirms that a reference exists. A reviewer must still check that the guidance fits the case. The evaluation used no customer traffic or real complaint narratives.

## How a case moves through the service

![FastAPI validates inputs. The service redacts common identifiers, finds a candidate queue and retrieves approved playbooks before calling a provider.](/images/complaintflow-architecture.svg)

The local score is a keyword heuristic. Scores below 0.62 and unknown queues trigger escalation. A missing narrative goes directly to review. A failed provider call falls back to the baseline. If a provider changes the queue, the service withholds the original citation and escalates the case. The optional JSON gateway was outside this evaluation.

![SQLite records the queue, score, citation, provider, latency and escalation reason. Reusing a complaint ID replaces its record.](/images/portfolio-complaintflow-log.svg)

## Recommendation

Keep the baseline as the comparison and run any candidate in shadow mode. Have two reviewers label a privacy-reviewed, time-based holdout and resolve disagreements. Compare paired routing errors and escalation recall before measuring handling time.

After the first review window, proceed to a small controlled trial only if routing and escalation match or beat the baseline without unsupported guidance or personal-data leaks. Pause on either failure. Track cost per correctly routed case, latency and reviewer corrections. No operational savings were measured.

## Technical notes

![The synthetic tests cover routing behavior and failure handling. They cannot establish production accuracy, privacy protection or customer outcomes.](/images/portfolio-complaintflow-boundary.svg)

Run `python -m evaluation.evaluate` and `python -m pytest -q` from [the service directory](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/ai_engineering/complaintflow). The default retry wrapper makes at most two attempts on transient failures. Test data stays in an in-memory database during evaluation.

The redaction rules cover common email, phone and account patterns. They cannot guarantee removal of indirect identifiers. A live pilot would require access controls, retention rules, privacy review and a record of reviewer outcomes.
