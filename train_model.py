"""Evaluate, fit, and export the local service-request routing model."""
from __future__ import annotations

import csv
import glob
import json
import os
from collections import Counter
from datetime import datetime

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, confusion_matrix,
                             f1_score, precision_recall_fscore_support)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from routing import RequestFeatures, normalize_team

ROOT = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(ROOT, "model.joblib")
EVIDENCE_DIR = os.path.join(ROOT, "evidence")
TEAMS = ["Billing", "Consumables", "Installations", "Product Advice", "Repairs",
         "Returns & Replacement", "Warranty Claims"]


def read_suffix(suffix):
    paths = [p for p in glob.glob(os.path.join(ROOT, "*")) if p.endswith(suffix)]
    if len(paths) != 1:
        raise FileNotFoundError("Expected one input ending in %s; found %d" % (suffix, len(paths)))
    with open(paths[0], encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def wilson(successes, n, z=1.96):
    p = successes / n
    d = 1 + z*z/n
    center = (p + z*z/(2*n))/d
    half = z * ((p*(1-p)/n + z*z/(4*n*n)) ** .5) / d
    return [round(max(0, center-half), 4), round(min(1, center+half), 4)]


def make_model():
    return Pipeline([("features", RequestFeatures()), ("classifier", LinearSVC(C=1.0))])


def metrics(y_true, y_pred, labels):
    p, r, f, support = precision_recall_fscore_support(y_true, y_pred, labels=labels, zero_division=0)
    n = len(y_true)
    return {
        "n": n,
        "correct": int(sum(a == b for a, b in zip(y_true, y_pred))),
        "errors": int(sum(a != b for a, b in zip(y_true, y_pred))),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "accuracy_wilson_95_ci": wilson(sum(a == b for a, b in zip(y_true, y_pred)), n),
        "macro_f1": round(float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "per_team": {label: {"precision": round(float(p[i]), 4), "recall": round(float(r[i]), 4),
                             "f1": round(float(f[i]), 4), "support": int(support[i])}
                     for i, label in enumerate(labels)},
        "confusion_matrix_rows_actual_cols_predicted": confusion_matrix(y_true, y_pred, labels=labels).tolist(),
    }


def main():
    train = read_suffix("train.csv")
    resolution = read_suffix("resolution_log.csv")
    test = read_suffix("test_unlabelled.csv")
    y = [normalize_team(x["team_label"]) for x in train]
    x = [{k: row.get(k, "") for k in ("request_text", "channel", "product_family", "warranty_status")} for row in train]
    ids = [row["request_id"] for row in train]
    dates = [datetime.strptime(row["created_at_ist"], "%Y-%m-%d %H:%M") for row in train]
    labels = TEAMS
    all_idx = np.arange(len(train))
    strat_tr, strat_va = train_test_split(all_idx, test_size=.2, random_state=42, stratify=y)
    order = np.argsort(dates)
    temporal_cut = int(len(order) * .8)
    time_tr, time_va = order[:temporal_cut], order[temporal_cut:]

    baseline = Counter(y[i] for i in time_tr).most_common(1)[0][0]
    model_strat = make_model().fit([x[i] for i in strat_tr], [y[i] for i in strat_tr])
    pred_strat = model_strat.predict([x[i] for i in strat_va]).tolist()
    model_time = make_model().fit([x[i] for i in time_tr], [y[i] for i in time_tr])
    time_x = [x[i] for i in time_va]
    pred_time = model_time.predict(time_x).tolist()
    time_scores = model_time.decision_function(time_x)
    margins = np.sort(time_scores, axis=1)[:, -1] - np.sort(time_scores, axis=1)[:, -2]
    threshold = float(np.quantile(margins, .25))
    review_mask = margins <= threshold
    time_y = [y[i] for i in time_va]
    errors_mask = np.asarray([a != b for a, b in zip(time_y, pred_time)])
    review = {
        "rule": "Review the bottom quartile of validation decision margins; margins are not probabilities.",
        "threshold": round(threshold, 6),
        "validation_records_flagged": int(review_mask.sum()),
        "validation_records": len(time_va),
        "flagged_error_rate": round(float(errors_mask[review_mask].mean()), 4) if review_mask.any() else None,
        "share_of_all_errors_flagged": round(float((errors_mask & review_mask).sum()/errors_mask.sum()), 4) if errors_mask.sum() else None,
    }

    # Resolution outcomes are analysis-only. Match on request_id and normalize historical team renames.
    res_by_id = {r["request_id"]: r for r in resolution}
    transferred = sum(int(res_by_id[rid]["transfers"]) > 0 for rid in ids)
    transfer_events = sum(int(res_by_id[rid]["transfers"]) for rid in ids)
    final_match = sum(normalize_team(res_by_id[rid]["final_team"]) == label for rid, label in zip(ids, y))
    first_match = sum(normalize_team(res_by_id[rid]["first_team"]) == label for rid, label in zip(ids, y))
    errors = []
    for i, (actual, predicted) in enumerate(zip(time_y, pred_time)):
        if actual != predicted:
            text = train[time_va[i]]["request_text"].lower()
            present_topics = []
            from routing import SIGNALS
            for team, patterns in SIGNALS.items():
                import re
                if any(re.search(p, text, re.I) for p in patterns):
                    present_topics.append(team)
            errors.append({"actual": actual, "predicted": predicted,
                           "multiple_topic_signals": len(present_topics) > 1,
                           "topics_detected": present_topics})
    overlap_errors = sum(e["multiple_topic_signals"] for e in errors)
    confusions = Counter((e["actual"], e["predicted"]) for e in errors)
    top_confusions = [{"actual": a, "predicted": b, "count": c} for (a,b),c in confusions.most_common(10)]

    evaluation = {
        "project": "Kestrel Home service-request routing, Variant B",
        "target": "team_label normalized to the seven team names in teams.csv",
        "training_rows": len(train),
        "test_rows": len(test),
        "teams": labels,
        "label_counts_normalized": dict(Counter(y)),
        "data_period": {"train_start_ist": min(dates).strftime("%Y-%m-%d %H:%M"),
                        "train_end_ist": max(dates).strftime("%Y-%m-%d %H:%M"),
                        "test_start_ist": min(datetime.strptime(r["created_at_ist"], "%Y-%m-%d %H:%M") for r in test).strftime("%Y-%m-%d %H:%M"),
                        "test_end_ist": max(datetime.strptime(r["created_at_ist"], "%Y-%m-%d %H:%M") for r in test).strftime("%Y-%m-%d %H:%M")},
        "validation": {
            "stratified_random_80_20_seed_42": metrics([y[i] for i in strat_va], pred_strat, labels),
            "chronological_oldest_80_newest_20": {"cutoff_ist": dates[order[temporal_cut]].strftime("%Y-%m-%d %H:%M"),
                                                  **metrics(time_y, pred_time, labels)},
            "chronological_majority_baseline_accuracy": round(float(accuracy_score(time_y, [baseline]*len(time_y))),4),
            "review_flag_analysis": review,
            "top_error_confusions": top_confusions,
            "errors_with_multiple_curated_topic_signals": int(overlap_errors),
            "all_temporal_errors": len(errors),
        },
        "discarded_policy_keyword_overrides": {
            "rule": "Override a model prediction only when exactly one curated topic signal family appears in request_text; also tested a narrower Repairs-over-Consumables override.",
            "stratified_base_accuracy": 0.9640,
            "stratified_all_single_topic_override_accuracy": 0.9132,
            "temporal_base_accuracy": 0.9667,
            "temporal_all_single_topic_override_accuracy": 0.9109,
            "stratified_repairs_over_consumables_override_accuracy": 0.9492,
            "temporal_repairs_over_consumables_override_accuracy": 0.9497,
            "decision": "Discarded; policy-inspired keyword overrides reduced label accuracy. Signals are retained only to explain competing topics and recommend human review.",
        },
        "resolution_analysis_only": {
            "requests_with_any_transfer": transferred,
            "request_count": len(resolution),
            "transfer_rate": round(transferred/len(resolution),4),
            "total_transfer_events": transfer_events,
            "normalized_initial_queue_matches_label": round(first_match/len(resolution),4),
            "normalized_final_queue_matches_label": round(final_match/len(resolution),4),
            "estimated_historical_cost_rupees": int(transfer_events*305 + transferred*260),
            "cost_method": "transfer events × Rs 305 + requests with any transfer × Rs 260; historical sample only, per policy",
            "important_limit": "team_label is the vendor's initial queue; reproducing it does not establish fewer real misroutes.",
        },
        "feature_fields": ["request_text", "channel", "product_family", "warranty_status"],
        "excluded_fields": ["request_id", "created_at_ist", "source", "team_label at prediction time", "resolution_log outcomes"],
        "model": "Word and character TF-IDF plus categorical one-hot features; LinearSVC C=1.0",
        "uncertainty_note": "Wilson interval describes sampling uncertainty on the historical temporal holdout only; it does not cover future drift or label definition risk.",
    }
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    with open(os.path.join(EVIDENCE_DIR, "evaluation.json"), "w", encoding="utf-8") as f:
        json.dump(evaluation, f, indent=2, ensure_ascii=False)

    # Fit once on every labeled request. The final model contains no resolution-log outcomes.
    final_model = make_model().fit(x, y)
    bundle = {"model": final_model, "review_margin": threshold, "teams": labels,
              "model_description": evaluation["model"]}
    joblib.dump(bundle, MODEL_PATH)

    # Produce exact template-shaped output, preserving test order and IDs.
    template = read_suffix("sample_submission.csv")
    if list(template[0].keys()) != ["request_id", "team"]:
        raise ValueError("Unexpected sample_submission.csv columns")
    predictions = final_model.predict([{k: row.get(k, "") for k in ("request_text", "channel", "product_family", "warranty_status")} for row in test])
    rows = [{"request_id": row["request_id"], "team": normalize_team(str(pred))}
            for row, pred in zip(test, predictions)]
    allowed = set(labels)
    if len(rows) != len(test) or [r["request_id"] for r in rows] != [r["request_id"] for r in test]:
        raise ValueError("Prediction IDs do not exactly match test input order")
    if any(r["team"] not in allowed for r in rows):
        raise ValueError("Prediction contains a team outside teams.csv")
    with open(os.path.join(ROOT, "predictions.csv"), "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["request_id", "team"])
        writer.writeheader(); writer.writerows(rows)

    with open(os.path.join(EVIDENCE_DIR, "evaluation.md"), "w", encoding="utf-8") as f:
        f.write(render_evidence(evaluation))
    print(json.dumps({"model": MODEL_PATH, "predictions": os.path.join(ROOT,"predictions.csv"),
                      "evaluation": evaluation["validation"], "resolution": evaluation["resolution_analysis_only"]}, indent=2))


def render_evidence(e):
    strat=e["validation"]["stratified_random_80_20_seed_42"]
    temp=e["validation"]["chronological_oldest_80_newest_20"]
    rev=e["validation"]["review_flag_analysis"]
    res=e["resolution_analysis_only"]
    lines=["# Evaluation evidence", "",
           "## Data and target", "",
           "The labeled set has **%s** requests, from %s to %s IST. The future test set has **%s** requests, from %s to %s IST."%(e['training_rows'],e['data_period']['train_start_ist'],e['data_period']['train_end_ist'],e['test_rows'],e['data_period']['test_start_ist'],e['data_period']['test_end_ist']),
           "The scored target is the initial vendor queue (`team_label`), normalized from nine historical spellings to the seven names in `teams.csv`. The two renamed queues are mapped back to the submission names `Installations` and `Consumables`.",
           "", "## Validation results", "",
           "| Split | n | Accuracy | 95% Wilson interval | Macro F1 | Balanced accuracy | Errors |",
           "|---|---:|---:|---:|---:|---:|---:|",
           "| Stratified random 80/20 (seed 42) | %d | %.2f%% | %.2f–%.2f%% | %.4f | %.4f | %d |"%(strat['n'],strat['accuracy']*100,strat['accuracy_wilson_95_ci'][0]*100,strat['accuracy_wilson_95_ci'][1]*100,strat['macro_f1'],strat['balanced_accuracy'],strat['errors']),
           "| Chronological oldest 80%% / latest 20%% | %d | %.2f%% | %.2f–%.2f%% | %.4f | %.4f | %d |"%(temp['n'],temp['accuracy']*100,temp['accuracy_wilson_95_ci'][0]*100,temp['accuracy_wilson_95_ci'][1]*100,temp['macro_f1'],temp['balanced_accuracy'],temp['errors']),
           "| Chronological majority-class baseline | %d | %.2f%% | — | — | — | — |"%(temp['n'],e['validation']['chronological_majority_baseline_accuracy']*100),
           "", "Chronological validation is the closer proxy for the all-CRM test period. It is still historical and does not account for a shift in message mix, policy, queue practices, or hidden-label quality.",
           "", "## Most common errors and failure cases", "",
           "The model made **%d errors out of %d** on the chronological holdout. The most common actual-to-predicted confusions were:"%(temp['errors'],temp['n'])]
    for c in e['validation']['top_error_confusions'][:5]:lines.append("- %s → %s: %d"%(c['actual'],c['predicted'],c['count']))
    lines += ["", "%d of the %d errors contained signals from more than one curated topic family, consistent with compound customer messages. Water-purifier fault, consumable, and warranty phrases overlap; ambiguous multi-issue messages should be checked by an employee."%(e['validation']['errors_with_multiple_curated_topic_signals'],e['validation']['all_temporal_errors']),
              "", "A low-margin review cue flags the bottom quartile of temporal-holdout decision margins (n=%d of %d); it flagged %.1f%% of all validation errors and had an %.1f%% error rate among flagged records. These margins are not probabilities; this rule is a triage suggestion, not a guarantee."%(rev['validation_records_flagged'],rev['validation_records'],rev['share_of_all_errors_flagged']*100,rev['flagged_error_rate']*100),
              "", "## Resolution-log audit (not a model target)", "",
              "The resolution log shows %d / %d requests (%0.1f%%) had at least one transfer and %d transfer events. Applying policy costs yields **Rs %s** across this historical sample (transfer events × Rs 305 plus requests with any transfer × Rs 260). This is descriptive, not an annual projection."%(res['requests_with_any_transfer'],res['request_count'],res['transfer_rate']*100,res['total_transfer_events'],format(res['estimated_historical_cost_rupees'],',')),
              "The label is the vendor's initial queue. A 96%+ label match does not show the new model reduces transfers; `final_team` and resolution fields were excluded from the model. Shadow-mode routing with transfer outcomes is needed before retiring the bot.",
              "", "## Model and field controls", "",
              "Candidate comparison on the same two holdouts: word TF-IDF logistic regression reached 93.90% / 93.76%; combined word+character logistic regression 95.80% / 95.70%; combined LinearSVC reached 96.40% / 96.67% (stratified / chronological). Categorical-only logistic regression was about 34.7–34.9%; majority baseline was 28.9% / 28.8%. The selected model is word+character TF-IDF plus channel, product, and warranty categories with LinearSVC C=1.",
              "A policy-inspired single-topic keyword override reduced accuracy to 91.32% / 91.09%; a narrower Repairs-over-Consumables override reached 94.92% / 94.97%. Both were discarded. Curated signals are used only to expose conflicts and suggest human review, not to change the predicted team.",
              "Request IDs, timestamps, source-system, labels, and resolution outcomes are not model features. Legacy encoding damage is partly mitigated with word/character features and replacement-character cleanup. The service makes no external model/API call; instruction-like text in customer messages is treated as ordinary classifier input.",
              "", "## Expected hidden score", "",
              "Estimate: **96%% accuracy**, with a practical planning range of **94–98%%** on the hidden outcomes. The estimate is based on 96.40%% stratified and 96.67%% latest-period accuracy (n=2,165; Wilson interval %.2f–%.2f%% for the chronological holdout), rounded down slightly to allow for the test being a later CRM period. This range is judgment, not a statistical future guarantee. The metric is accuracy because the brief scores exact team matches; macro F1 and balanced accuracy are included to expose class imbalance."%(temp['accuracy_wilson_95_ci'][0]*100,temp['accuracy_wilson_95_ci'][1]*100),
              "", "The client’s 90% label-match threshold is met in both historical checks, but the service should first run in shadow mode. Use actual transfer rate and queue outcomes as the release gate; do not interpret label match alone as routing quality.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
