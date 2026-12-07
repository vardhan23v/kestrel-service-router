"""Offline service-request routing model and safe, readable explanations."""
from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List

from scipy.sparse import hstack
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.feature_extraction import DictVectorizer

TEAM_ALIASES = {
    "Installs & Demo": "Installations",
    "Filters & Consumables": "Consumables",
}
TEAM_DESCRIPTIONS = {
    "Installations": "new-product installation, demonstrations, and visit scheduling",
    "Repairs": "product faults, breakdowns, error codes, noise, leaks, and technician fixes",
    "Consumables": "filters, candles, membranes, jars, brushes, blades, and spare kits",
    "Billing": "payment issues such as invoices, GST, double charges, refunds, EMI, and coupons",
    "Returns & Replacement": "damaged or wrong deliveries, returns, and exchanges",
    "Warranty Claims": "warranty or Shield coverage, registration, and claim status",
    "Product Advice": "product use, setup questions, and advice when no fault is reported",
}

# Signals are deliberately short and are matched only against the submitted text.
# No training record text or customer identifiers are returned in explanations.
SIGNALS = {
    "Billing": [r"emi conversion", r"coupon", r"gst", r"invoice", r"refund", r"double charge", r"payment", r"paid in full"],
    "Consumables": [r"filter", r"membrane", r"candle", r"spare blade", r"brush roll", r"amc kit", r"consumable"],
    "Installations": [r"install", r"demo", r"wall mount", r"technician come", r"installation slot", r"reschedule installation"],
    "Product Advice": [r"how to clean", r"best settings", r"recipe", r"difference between", r"how to use"],
    "Repairs": [r"error code", r"not working", r"leaking", r"loud noise", r"burnt smell", r"stopped working", r"tripping"],
    "Returns & Replacement": [r"damaged", r"wrong model", r"return", r"replacement", r"exchange", r"box was open"],
    "Warranty Claims": [r"warranty", r"shield plan", r"claim status", r"coverage", r"warranty card"],
}


def normalize_team(name: str) -> str:
    return TEAM_ALIASES.get(name, name)


def clean_record(record: Dict[str, Any]) -> Dict[str, str]:
    """Select known request fields; never use IDs or resolution outcomes as features."""
    text = str(record.get("request_text", "") or "")
    # Replacement characters and common broken-encoding markers are noise.
    text = text.replace("\ufffd", " ")
    return {
        "request_text": text,
        "channel": str(record.get("channel", "unknown") or "unknown").strip().lower(),
        "product_family": str(record.get("product_family", "unknown") or "unknown").strip().lower(),
        "warranty_status": str(record.get("warranty_status", "unknown") or "unknown").strip().lower(),
    }


class RequestFeatures(BaseEstimator, TransformerMixin):
    """Word, character, and low-cardinality categorical TF-IDF features."""
    def __init__(self):
        self.word = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True,
                                    strip_accents="unicode", max_features=120000)
        self.char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2,
                                    sublinear_tf=True, strip_accents="unicode", max_features=180000)
        self.cats = DictVectorizer()

    def fit(self, records: Iterable[Dict[str, Any]], y=None):
        rows = [clean_record(x) for x in records]
        texts = [x["request_text"].lower() for x in rows]
        cats = [{k: r[k] for k in ("channel", "product_family", "warranty_status")} for r in rows]
        self.word.fit(texts)
        self.char.fit(texts)
        self.cats.fit(cats)
        return self

    def transform(self, records: Iterable[Dict[str, Any]]):
        rows = [clean_record(x) for x in records]
        texts = [x["request_text"].lower() for x in rows]
        cats = [{k: r[k] for k in ("channel", "product_family", "warranty_status")} for r in rows]
        return hstack([self.word.transform(texts), self.char.transform(texts), self.cats.transform(cats)]).tocsr()


def explanation(record: Dict[str, Any], team: str) -> Dict[str, Any]:
    row = clean_record(record)
    text = row["request_text"].lower()
    hits: Dict[str, List[str]] = {}
    for signal_team, patterns in SIGNALS.items():
        for pattern in patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                hits.setdefault(signal_team, []).append(match.group(0))
    matches = hits.get(team, [])
    conflicts = {other: terms for other, terms in hits.items() if other != team}
    if matches:
        reason = "Request mentions " + ", ".join('“%s”' % x for x in matches[:3]) + "; " + team + " handles " + TEAM_DESCRIPTIONS[team] + "."
    elif conflicts:
        competing = ["%s (%s)" % (", ".join('“%s”' % s for s in terms[:2]), other) for other, terms in conflicts.items()]
        reason = "The text also mentions " + "; ".join(competing[:2]) + ". The model suggests " + team + " based on the full wording and product details; verify the primary issue before dispatch."
    else:
        reason = "The request wording and product details most closely match historical " + team + " assignments; this team handles " + TEAM_DESCRIPTIONS[team] + "."
    if conflicts and matches:
        competing = ["%s (%s)" % (", ".join('“%s”' % s for s in terms[:2]), other) for other, terms in conflicts.items()]
        reason += " It also mentions " + "; ".join(competing[:2]) + "; verify the primary issue before dispatch."
    return {"summary": reason, "matched_signals": matches[:3],
            "competing_topics": {other: terms[:2] for other, terms in conflicts.items()},
            "team_scope": TEAM_DESCRIPTIONS[team]}


def prediction_payload(model, record: Dict[str, Any], review_margin: float = 0.0) -> Dict[str, Any]:
    if not isinstance(record, dict):
        raise ValueError("Request body must be a JSON object.")
    row = clean_record(record)
    if not row["request_text"].strip() and all(row[k] == "unknown" for k in ("channel", "product_family", "warranty_status")):
        raise ValueError("Provide request_text or at least one request detail.")
    team = normalize_team(str(model.predict([row])[0]))
    scores = model.decision_function([row])[0]
    ordered = sorted((float(v) for v in scores), reverse=True)
    margin = ordered[0] - ordered[1] if len(ordered) > 1 else ordered[0]
    reason = explanation(row, team)
    review = margin < review_margin or bool(reason["competing_topics"])
    return {
        "team": team,
        "reasons": reason,
        "review_recommended": review,
        "confidence_note": "Decision margin is a ranking signal, not a calibrated probability.",
        "decision_margin": round(margin, 4),
    }
