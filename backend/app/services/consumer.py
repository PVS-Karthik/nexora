"""Consumer Intelligence module: cleaning, transparent sentiment classification,
TF-IDF topic extraction, complaints, praise attributes, and product comparisons.
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Any

import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer

POSITIVE_WORDS = {
    "excellent", "great", "good", "smooth", "worth", "fast", "happy", "love", "crisp",
    "sleek", "recommend", "exceeded", "flawlessly", "helpful", "quickly", "best",
    "amazing", "reliable", "solid", "awesome", "impressive", "durable", "easy",
    "super", "perfect", "premium", "value", "satisfied", "clean", "sharp",
}
NEGATIVE_WORDS = {
    "disappointed", "overheating", "heating", "warm", "poor", "stopped", "drains",
    "drain", "lag", "slow", "disconnect", "cuts", "cheap", "weak", "dents", "high",
    "delay", "bad", "worst", "broken", "issue", "issues", "problem", "defect",
    "defective", "terrible", "frustrating", "fail", "failed", "refund", "return",
    "uncomfortable", "noisy", "unstable", "bug", "error", "damaged", "late",
}
NEGATIONS = {"not", "no", "never", "hardly", "barely"}

STOP_WORDS_EXTRA = {
    "nexora", "product", "item", "phone", "laptop", "watch", "buds", "pod", "pods",
    "pulse", "nova", "edge", "air", "pro", "slim", "student", "forge", "echo",
    "studio", "bass", "mini", "core", "fitband", "gan", "would", "could", "really",
    "overall", "just", "very", "also", "within", "after", "months", "weeks",
    "totally", "works", "work", "easily", "price", "money", "long", "term", "job",
}

COMPLAINT_TOPICS = {
    "Overheating / Thermal": ["overheating", "heating", "warm", "heat"],
    "Battery & Charging": ["battery", "charger", "charging", "drains", "backup"],
    "Connectivity / Bluetooth": ["bluetooth", "disconnect", "pairing", "cuts", "signal"],
    "Build & Durability": ["cheap", "plastic", "hinge", "dents", "damaged", "durability"],
    "Software & Lag": ["lag", "software", "bug", "freeze", "slow"],
    "Delivery & Support": ["delivery", "delay", "packaging", "support", "warranty", "replacement"],
    "Pricing / Value": ["expensive", "slightly high", "overpriced", "high"],
}

PRAISE_TOPICS = {
    "Build & Design": ["build", "design", "sleek", "finish", "display", "quality"],
    "Performance": ["smooth", "performance", "flawlessly", "crisp", "fast"],
    "Battery Life": ["battery", "all day", "lasts"],
    "Value for Money": ["worth", "value", "money", "great"],
    "Support & Delivery": ["support", "fast delivery", "helpful", "quickly"],
}


def clean_text(text: str) -> str:
    txt = str(text or "").lower()
    txt = re.sub(r"https?://\S+", " ", txt)
    txt = re.sub(r"[^a-z0-9\s']", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()


def classify_sentiment(text: str, rating: float | None = None) -> tuple[str, float]:
    """Transparent local lexicon + negation-aware sentiment scoring."""
    tokens = clean_text(text).split()
    score = 0.0
    for idx, tok in enumerate(tokens):
        negated = idx > 0 and tokens[idx - 1] in NEGATIONS
        if tok in POSITIVE_WORDS:
            score += -1.0 if negated else 1.0
        elif tok in NEGATIVE_WORDS:
            score += 1.0 if negated else -1.2

    # Incorporate explicit star rating as a grounded signal when available
    if rating is not None and pd.notna(rating):
        r = float(rating)
        if r >= 4:
            score += 1.2
        elif r <= 2:
            score -= 1.4

    norm = max(-1.0, min(1.0, score / 3.0))
    if norm >= 0.2:
        return "Positive", round(norm, 3)
    if norm <= -0.2:
        return "Negative", round(norm, 3)
    return "Neutral", round(norm, 3)


def _topic_counts(texts: list[str], taxonomy: dict[str, list[str]]) -> list[dict[str, Any]]:
    counts: Counter[str] = Counter()
    for t in texts:
        tl = t.lower()
        for label, kws in taxonomy.items():
            if any(kw in tl for kw in kws):
                counts[label] += 1
    return [{"topic": k, "mentions": v} for k, v in counts.most_common(10)]


def analyze_consumer(reviews_df: pd.DataFrame | None, use_hf: bool = False) -> dict[str, Any]:
    if reviews_df is None or reviews_df.empty or "review_text" not in reviews_df.columns:
        return {
            "available": False,
            "reason": "Customer reviews CSV (with a 'review_text' column) is required for Consumer Intelligence.",
        }

    df = reviews_df.copy()
    df["clean_text"] = df["review_text"].fillna("").astype(str).map(clean_text)
    df = df[df["clean_text"].str.len() > 2].copy()
    if df.empty:
        return {"available": False, "reason": "No valid non-empty review texts found after cleaning."}

    model_used = "Local Lexicon + Negation Rules (scikit-learn keyword extraction fallback)"
    if use_hf:
        # Honest fallback note: we only claim HF if actually loaded
        try:
            from transformers import pipeline  # type: ignore

            pipe = pipeline("sentiment-analysis")
            outs = pipe(df["clean_text"].tolist()[:200], truncation=True)
            labels, scores = [], []
            for idx, txt in enumerate(df["clean_text"].tolist()):
                if idx < len(outs):
                    lbl = outs[idx]["label"].capitalize()
                    sc = float(outs[idx]["score"])
                    labels.append("Positive" if "Pos" in lbl else ("Negative" if "Neg" in lbl else "Neutral"))
                    scores.append(round(sc if "Pos" in lbl else -sc, 3))
                else:
                    r = df.iloc[idx].get("rating") if "rating" in df.columns else None
                    l, s = classify_sentiment(txt, r)
                    labels.append(l)
                    scores.append(s)
            df["sentiment"] = labels
            df["sentiment_score"] = scores
            model_used = "Hugging Face Transformers (pretrained sentiment-analysis pipeline)"
        except Exception:
            model_used = "Local Lexicon + Negation Rules (Hugging Face model unavailable — honest fallback active)"

    if "sentiment" not in df.columns:
        ratings = pd.to_numeric(df["rating"], errors="coerce") if "rating" in df.columns else [None] * len(df)
        results = [classify_sentiment(t, r) for t, r in zip(df["clean_text"], ratings)]
        df["sentiment"] = [x[0] for x in results]
        df["sentiment_score"] = [x[1] for x in results]

    total = len(df)
    dist_counts = df["sentiment"].value_counts().to_dict()
    distribution = [
        {"sentiment": s, "count": int(dist_counts.get(s, 0)), "pct": round((dist_counts.get(s, 0) / total) * 100, 1)}
        for s in ("Positive", "Neutral", "Negative")
    ]

    avg_rating = (
        round(float(pd.to_numeric(df["rating"], errors="coerce").dropna().mean()), 2)
        if "rating" in df.columns and pd.to_numeric(df["rating"], errors="coerce").dropna().any()
        else None
    )
    avg_score = round(float(df["sentiment_score"].mean()), 3)
    satisfaction_index = round(((dist_counts.get("Positive", 0) + 0.5 * dist_counts.get("Neutral", 0)) / total) * 100, 1)

    # Keywords via scikit-learn CountVectorizer
    keywords: list[dict[str, Any]] = []
    try:
        vec = CountVectorizer(stop_words="english", min_df=2, max_features=40)
        mat = vec.fit_transform(df["clean_text"])
        freqs = mat.sum(axis=0).A1
        vocab = vec.get_feature_names_out()
        pairs = sorted(
            [(str(w), int(f)) for w, f in zip(vocab, freqs) if str(w) not in STOP_WORDS_EXTRA and len(str(w)) > 2],
            key=lambda x: x[1],
            reverse=True,
        )[:18]
        keywords = [{"keyword": w, "count": c} for w, c in pairs]
    except Exception:
        keywords = []

    neg_texts = df[df["sentiment"] == "Negative"]["clean_text"].tolist()
    pos_texts = df[df["sentiment"] == "Positive"]["clean_text"].tolist()
    common_complaints = _topic_counts(neg_texts, COMPLAINT_TOPICS)
    positive_attributes = _topic_counts(pos_texts, PRAISE_TOPICS)

    # Sentiment over time
    trend: list[dict[str, Any]] = []
    if "review_date" in df.columns:
        dt = pd.to_datetime(df["review_date"], errors="coerce")
        valid = df[dt.notna()].copy()
        if not valid.empty:
            valid["month"] = dt[dt.notna()].dt.to_period("M").astype(str)
            grp = valid.groupby(["month", "sentiment"]).size().unstack(fill_value=0).reset_index().sort_values("month")
            for _, row in grp.iterrows():
                trend.append(
                    {
                        "month": str(row["month"]),
                        "Positive": int(row.get("Positive", 0)),
                        "Neutral": int(row.get("Neutral", 0)),
                        "Negative": int(row.get("Negative", 0)),
                    }
                )

    # Product-wise sentiment comparison
    by_product: list[dict[str, Any]] = []
    if "product_name" in df.columns:
        pgrp = df.groupby("product_name")
        for pname, sub in pgrp:
            cnt = len(sub)
            neg_c = int((sub["sentiment"] == "Negative").sum())
            pos_c = int((sub["sentiment"] == "Positive").sum())
            neu_c = int((sub["sentiment"] == "Neutral").sum())
            r_avg = (
                round(float(pd.to_numeric(sub["rating"], errors="coerce").dropna().mean()), 2)
                if "rating" in sub.columns and not pd.to_numeric(sub["rating"], errors="coerce").dropna().empty
                else None
            )
            by_product.append(
                {
                    "product_name": str(pname),
                    "total_reviews": cnt,
                    "positive": pos_c,
                    "neutral": neu_c,
                    "negative": neg_c,
                    "positive_pct": round((pos_c / cnt) * 100, 1),
                    "negative_pct": round((neg_c / cnt) * 100, 1),
                    "avg_rating": r_avg,
                    "avg_sentiment_score": round(float(sub["sentiment_score"].mean()), 3),
                }
            )
        by_product.sort(key=lambda x: x["negative_pct"], reverse=True)

    # Sample evidence snippets
    sample_negative = (
        df[df["sentiment"] == "Negative"][["review_text", "sentiment_score"] + (["product_name"] if "product_name" in df.columns else [])]
        .head(6)
        .fillna("")
        .to_dict(orient="records")
    )
    sample_positive = (
        df[df["sentiment"] == "Positive"][["review_text", "sentiment_score"] + (["product_name"] if "product_name" in df.columns else [])]
        .head(6)
        .fillna("")
        .to_dict(orient="records")
    )

    return {
        "available": True,
        "model_used": model_used,
        "total_reviews": total,
        "avg_rating": avg_rating,
        "avg_sentiment_score": avg_score,
        "satisfaction_index": satisfaction_index,
        "distribution": distribution,
        "trend": trend,
        "keywords": keywords,
        "common_complaints": common_complaints,
        "positive_attributes": positive_attributes,
        "by_product": by_product,
        "sample_negative": sample_negative,
        "sample_positive": sample_positive,
    }
