---
title: "ComplaintFlow triage and escalation"
date: 2026-08-23
capabilities:
  - applied-ai
domains:
  - operations
  - marketing-customer
tags: ["FastAPI","Python","SQLite","pytest"]
excerpt: "A working complaint-routing prototype with playbook citations, redaction, and safe escalation—tested honestly against a keyword baseline rather than hype."
problem: "Can customer support staff inspect a suggested queue and its policy source before acting? I built a routing prototype with playbook retrieval, safe fallbacks, and human escalation."
result: "The local service and its simple keyword baseline tied on all 20 synthetic test cases (1.00 macro-F1), escalating all 3 unknown cases safely without inventing citations."
decision: "Keep human review in control until a privacy-reviewed real holdout proves an external model beats the keyword baseline."
featured: false
kind: completed
published: true
codePath: tree/master/ai_engineering/complaintflow
caseId: complaintflow-ai-triage
displayOrder: 9
evidenceManifest: /data/evidence/complaintflow-ai-triage.json
evidenceVisuals:
  - /images/portfolio-complaintflow-boundary.svg
  - /images/portfolio-complaintflow-fixture.svg
  - /images/complaintflow-evaluation-slices.svg
header:
  teaser: /images/complaintflow-architecture.svg
---

## Why an AI routing prototype needs guardrails before models

Routing customer complaints to the wrong queue delays resolution; handing an agent *fabricated* policy guidance creates compliance risk even when the queue is right. Before plugging in a paid large language model, support teams need dependable plumbing: input validation, identifier redaction, grounded citations, and a clean path to escalate uncertain cases to humans.

**ComplaintFlow** is a working FastAPI + SQLite prototype designed around those guardrails. I evaluated two disciplined questions: does the service safely route, cite, and escalate across tricky edge cases—and does a perfect score on a small test fixture actually prove AI superiority?

## A perfect score means nothing without an honest baseline

The default local provider calls the **exact same keyword classifier** as the baseline. Unsurprisingly, both scored **1.00 macro-F1** across five complaint categories on the `20` hand-written test cases. That tie is intentional and transparent: it validates the service *around* the classifier, while making **zero claim** that a hosted LLM would improve real-world accuracy.

![The service cited an approved playbook on all 17 routed synthetic cases (85% of all 20 cases) and escalated the remaining 3 unknowns without fabricating guidance.](/images/portfolio-complaintflow-fixture.svg)

Look at how thin a 20-case fixture is: **4** standard messages, **3** unknowns, **2** containing personal information, **8** paraphrases, and **3** short notes. Three clean escalations do not cover real customer chaos. Crucially, the fixture **cannot show real production distributions** for confidence scores, response latency, or error rates by queue.

![Twenty synthetic test cases split across five slices verify workflow wiring—not real-world accuracy, tone, or latency variation.](/images/complaintflow-evaluation-slices.svg)

## How a complaint moves safely through the service

Every request follows a strict fail-safe pipeline so no uncertain prediction bypasses a reviewer:

![FastAPI validates inputs, redacts common identifiers, picks a candidate queue, and retrieves approved playbooks before calling any model provider.](/images/complaintflow-architecture.svg)

1. **Redaction & lookup:** Common email, phone, and account patterns are masked before retrieval or logging.
2. **Confidence & fallback gates:** Scores below `0.62`, unknown queues, or missing narratives escalate straight to human review. Failed provider calls fall back to the keyword baseline.
3. **Citation lock:** If an external provider overrides the queue, the service *withholds* the original playbook citation and escalates—stopping mismatched policy advice.

![SQLite logs the queue, confidence score, playbook citation, provider, latency, and escalation reason—overwriting previous rows when a complaint ID is reused.](/images/portfolio-complaintflow-log.svg)

## What this means for support teams

Most AI-triage pilots skip the boring safety plumbing and demo a cherry-picked prompt. ComplaintFlow demonstrates the reverse: build the citation lock, fallback, audit log, and escalation threshold *first*, so swapping in a hosted model later is a controlled, measurable experiment rather than a compliance gamble.

## Recommendation

**Keep the keyword baseline as your yardstick and run any candidate LLM strictly in shadow mode before letting it route live tickets.**

1. **Build a real holdout.** Have two reviewers label a privacy-approved, time-based sample of real complaints and resolve disagreements before testing any model.
2. **Log full operational distributions.** Measure paired routing errors, escalation recall, confidence-score spread, latency tails, and cost per correctly routed case.
3. **Gate rollout on safety.** Run a small live trial only if the candidate matches or beats the baseline with zero unsupported citations and zero personal-data leaks.

## Limitations and takeaway

No real customer traffic, hosted LLM gateway, or operational time savings were measured. Regex redaction covers common emails, phones, and account numbers—it cannot guarantee removal of indirect personal clues. A live deployment needs access controls, retention rules, and privacy review.

**Key takeaway.** A tie on `20` synthetic cases validates safe architecture, not model intelligence. Guardrails, baselines, and shadow evaluation belong *before* a paid AI model ever touches customer tickets.

## Technical notes

![Synthetic evaluation checks workflow behavior and failure handling; it does not establish production accuracy, privacy protection, or customer impact.](/images/portfolio-complaintflow-boundary.svg)

**Reproduction.** Run `python -m evaluation.evaluate` and `python -m pytest -q` from [the service directory](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/ai_engineering/complaintflow). Evaluation uses an in-memory SQLite database. The retry wrapper caps transient retries at two attempts.
