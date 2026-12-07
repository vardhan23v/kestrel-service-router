# Task 1 V2 submission form

## What did you build, and what business outcome does it move? State the number and the money.

An offline service-request classifier, JSON prediction endpoint, and simple browser screen that suggest one of seven Kestrel teams. Historical validation matched the bot's initial queue label at 96.67% on the most recent 2,165-request holdout. The bot licence is ₹3.20 lakh a year, so that is the maximum gross licence saving if it can be retired. Net savings are not established: local support, hosting, review time, and routing outcomes still need to be measured. The model does not yet prove fewer transfers.

## What score do you expect predictions.csv to get on the hidden outcomes, on which metric, and why that metric? Say how you estimated it.

Expected hidden accuracy: **about 96%**, with a practical planning range of **94–98%**. Metric: exact-match accuracy, because the brief scores whether the assigned team matches the hidden label. Estimate uses a stratified 80/20 holdout (n=2,165; 96.40%) and the latest chronological 20% (n=2,165; 96.67%). The chronological Wilson 95% interval is reported in `evidence/evaluation.md`; it captures holdout sampling uncertainty, not future drift or target-definition risk. Both checks beat the 90% request, but future performance is not guaranteed.

## How do you know it works? Sample size, how you checked, error rate, and the kind of case it gets wrong.

The training set has 10,822 labeled requests. I compared a majority baseline, categorical-only logistic regression, word-text logistic regression, combined word/character logistic regression, and combined word/character LinearSVC. I used one stratified holdout and one chronological holdout; the latter ends immediately before the all-CRM test period. The selected model made 72 errors out of 2,165 on the chronological holdout (3.33% error rate). Full metrics and per-team results are in `evidence/evaluation.json` and `evidence/evaluation.md`.

Errors commonly involve messages combining unrelated topics, especially purifier fault versus filter/consumable or warranty requests. One evidence record contains instruction-like noise in the customer text; the product does not use a generative model or execute instructions from text. A bottom-quartile decision-margin cue was checked on the temporal holdout; it is not a calibrated probability or an automatic dispatch gate.

## Did you change, narrow, or push back on the client's ask? What, when, and why?

Yes. The 90% label-match target is met, but I recommend shadow mode before retiring the bot. The target `team_label` records the bot's initial queue, while the resolution log shows 2,696 of 10,822 requests (24.9%) had a transfer. Reproducing initial labels does not prove that transfers fall. The memo proposes a two-week shadow pilot with transfer rate and handling cost as the release gate.

## What is wrong with what you are handing us? Be specific.

- Hidden outcomes are unavailable; the expected score is an estimate.
- Historical labels represent bot queue choices, not independently verified correct routing.
- The future test period starts after the training period and may have message or policy drift.
- Two renamed queues were normalized to the seven submission names in `teams.csv`; if the scorer expects the newer display names, the target convention must be confirmed.
- Historical timestamps in the resolution log are known by policy to be UTC-imported without conversion; I did not use resolution timestamps as model inputs.
- Local service has no authentication, audit database, CRM integration, production monitoring, or access-control layer. It binds to loopback by default and is a prototype.
- Model margins are not calibrated probabilities. Explanations summarize request text and team responsibilities; they are not causal explanations.
- The account owner explicitly requested public GitHub and Vercel publishing. This conflicts with the operations policy's prohibition on publishing operational data; the repository includes derived predictions and a trained model. Raw source files are excluded from Git and the Vercel deployment bundle. No public Drive upload is part of this project.

## What did you deliberately leave out, and why that rather than something else?

CRM integrations, cloud deployment, paid language-model APIs, staffing forecasts, automatic dispatch, and production-grade security. They need approved access, cost estimates, and outcome measurement. I kept the deliverable local, dependency-light, and usable without a paid API key. Resolution data was reserved for analysis rather than used as a feature, to avoid leakage from post-routing outcomes.

## Anything you built or found that nobody asked for?

I normalized the two queue renames; added a low-margin human-review cue; and used the resolution log to quantify transfers and policy-based sample costs. It records 3,902 transfer events and an estimated ₹18,91,070 in handling/contact costs across this sample using the policy rates. This is descriptive sample cost, not an annual forecast. It also revealed why label-match alone is an insufficient retirement test.

## What did you use AI for? Which tools and models, where they helped, where they wasted your time, what you threw away. Link your three-minute screen recording here.

OpenAI Codex coding assistant (GPT-6) helped inspect the pack, write the analysis, model, local service, tests, memo, and documentation. No paid model API was called and the product itself uses a conventional scikit-learn TF-IDF + LinearSVC model, not a generative model. No paid API cost was incurred; local compute/dependency-install cost was not separately metered. The majority and categorical-only baselines were discarded for low accuracy; word-only logistic regression and Naive Bayes were also lower scoring than the combined model. A policy-inspired keyword override reduced temporal accuracy from 96.67% to 91.09% (the narrower Repairs-over-Consumables override scored 94.97%), so I discarded it and kept keywords only for explanations and human-review cues. A calibrated SVM experiment emitted numerical warnings and scored lower, so it was not used. The screen recording was not created in this environment; record it locally and add its URL if an approved channel permits.

**Screen recording URL:** `[USER TO ADD: up to 3-minute recording URL, if approved for the engagement]`

## Your Public Google Drive Link

Not provided. The public GitHub repo and Vercel site are being created at the account owner's request. This conflicts with the supplied policy; raw source data are excluded, but predictions and the trained model remain derived from that data.

## Someone picks this up on Monday and you are unreachable. The three things they need to know.

1. Run `python train_model.py` to rebuild `model.joblib`, `predictions.csv`, and evaluation evidence from the local input pack; run `python -m unittest discover -s tests -v` for the included tests.
2. `team_label` is the vendor's initial queue. `resolution_log.csv` contains later outcomes and must not be treated as model inputs. Use shadow mode and track transfers before switching routing.
3. Do not add the raw source pack to Git or the Vercel bundle. This submission's predictions and trained model are public at the account owner's request despite the policy conflict.

## Honest hours spent. One number.

`[USER TO ENTER actual hours spent; not observable to the assistant]`

## Github Repo Link (Public)

[Public GitHub repository](https://github.com/vardhan23v/kestrel-service-router). This public-sharing choice conflicts with the included operations policy; raw input files are excluded from Git, while `predictions.csv` and `model.joblib` are included as requested.

**Live Vercel demo:** https://kestrel-service-router.vercel.app
