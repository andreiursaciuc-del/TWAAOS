from __future__ import annotations

import re
from collections import Counter


POSITIVE_WORDS = {
    "bun",
    "buna",
    "bune",
    "excelent",
    "excelenta",
    "super",
    "util",
    "utila",
    "interesant",
    "interesanta",
    "clar",
    "clara",
    "recomand",
    "placut",
    "placuta",
    "organizat",
    "organizata",
    "inspirat",
    "inspiranta",
    "perfect",
    "perfecta",
    "fain",
    "faina",
}

NEGATIVE_WORDS = {
    "slab",
    "slaba",
    "prost",
    "proasta",
    "plictisitor",
    "plictisitoare",
    "dezamagitor",
    "dezamagitoare",
    "haotic",
    "haotica",
    "confuz",
    "confuza",
    "greu",
    "gresit",
    "lipsa",
    "aglomerat",
    "aglomerata",
    "rau",
    "rea",
    "neclar",
    "neclara",
    "frig",
    "rece",
    "recea",
}


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-ZăâîșțĂÂÎȘȚ]+", text.lower())


def analyze_sentiment(comment: str | None, rating: int) -> tuple[str, int]:
    if not comment:
        if rating >= 4:
            return "positive", 1
        if rating <= 2:
            return "negative", -1
        return "neutral", 0

    words = tokenize(comment)
    positive_hits = sum(1 for word in words if word in POSITIVE_WORDS)
    negative_hits = sum(1 for word in words if word in NEGATIVE_WORDS)
    score = positive_hits - negative_hits

    if rating >= 4:
        score += 1
    elif rating <= 2:
        score -= 1

    if score > 0:
        return "positive", score
    if score < 0:
        return "negative", score
    return "neutral", score


def summarize_sentiments(labels: list[str]) -> dict[str, int | str]:
    counts = Counter(labels)
    if not labels:
        dominant = "neutral"
    else:
        dominant = counts.most_common(1)[0][0]

    return {
        "positive": counts.get("positive", 0),
        "neutral": counts.get("neutral", 0),
        "negative": counts.get("negative", 0),
        "dominant": dominant,
    }
