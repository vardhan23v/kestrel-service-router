# Evaluation evidence

## Data and target

The labeled set has **10822** requests, from 2025-04-01 00:31 to 2026-06-30 23:33 IST. The future test set has **2178** requests, from 2026-07-01 00:31 to 2026-09-30 23:00 IST.
The scored target is the initial vendor queue (`team_label`), normalized from nine historical spellings to the seven names in `teams.csv`. The two renamed queues are mapped back to the submission names `Installations` and `Consumables`.

## Validation results

| Split | n | Accuracy | 95% Wilson interval | Macro F1 | Balanced accuracy | Errors |
|---|---:|---:|---:|---:|---:|---:|
| Stratified random 80/20 (seed 42) | 2165 | 96.40% | 95.53–97.10% | 0.9626 | 0.9642 | 78 |
| Chronological oldest 80% / latest 20% | 2165 | 96.67% | 95.83–97.35% | 0.9648 | 0.9677 | 72 |
| Chronological majority-class baseline | 2165 | 28.82% | — | — | — | — |

Chronological validation is the closer proxy for the all-CRM test period. It is still historical and does not account for a shift in message mix, policy, queue practices, or hidden-label quality.

## Most common errors and failure cases

The model made **72 errors out of 2165** on the chronological holdout. The most common actual-to-predicted confusions were:
- Repairs → Consumables: 10
- Repairs → Warranty Claims: 5
- Repairs → Billing: 5
- Consumables → Warranty Claims: 3
- Returns & Replacement → Warranty Claims: 3

20 of the 72 errors contained signals from more than one curated topic family, consistent with compound customer messages. Water-purifier fault, consumable, and warranty phrases overlap; ambiguous multi-issue messages should be checked by an employee.

A low-margin review cue flags the bottom quartile of temporal-holdout decision margins (n=542 of 2165); it flagged 63.9% of all validation errors and had an 8.5% error rate among flagged records. These margins are not probabilities; this rule is a triage suggestion, not a guarantee.

## Resolution-log audit (not a model target)

The resolution log shows 2696 / 10822 requests (24.9%) had at least one transfer and 3902 transfer events. Applying policy costs yields **Rs 1,891,070** across this historical sample (transfer events × Rs 305 plus requests with any transfer × Rs 260). This is descriptive, not an annual projection.
The label is the vendor's initial queue. A 96%+ label match does not show the new model reduces transfers; `final_team` and resolution fields were excluded from the model. Shadow-mode routing with transfer outcomes is needed before retiring the bot.

## Model and field controls

Candidate comparison on the same two holdouts: word TF-IDF logistic regression reached 93.90% / 93.76%; combined word+character logistic regression 95.80% / 95.70%; combined LinearSVC reached 96.40% / 96.67% (stratified / chronological). Categorical-only logistic regression was about 34.7–34.9%; majority baseline was 28.9% / 28.8%. The selected model is word+character TF-IDF plus channel, product, and warranty categories with LinearSVC C=1.
A policy-inspired single-topic keyword override reduced accuracy to 91.32% / 91.09%; a narrower Repairs-over-Consumables override reached 94.92% / 94.97%. Both were discarded. Curated signals are used only to expose conflicts and suggest human review, not to change the predicted team.
Request IDs, timestamps, source-system, labels, and resolution outcomes are not model features. Legacy encoding damage is partly mitigated with word/character features and replacement-character cleanup. The service makes no external model/API call; instruction-like text in customer messages is treated as ordinary classifier input.

## Expected hidden score

Estimate: **96% accuracy**, with a practical planning range of **94–98%** on the hidden outcomes. The estimate is based on 96.40% stratified and 96.67% latest-period accuracy (n=2,165; Wilson interval 95.83–97.35% for the chronological holdout), rounded down slightly to allow for the test being a later CRM period. This range is judgment, not a statistical future guarantee. The metric is accuracy because the brief scores exact team matches; macro F1 and balanced accuracy are included to expose class imbalance.

The client’s 90% label-match threshold is met in both historical checks, but the service should first run in shadow mode. Use actual transfer rate and queue outcomes as the release gate; do not interpret label match alone as routing quality.
