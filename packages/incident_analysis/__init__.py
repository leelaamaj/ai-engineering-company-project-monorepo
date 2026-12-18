"""TrackFlow CSV validation, aggregation, and report export."""

import csv
from collections import Counter
from typing import TextIO

from packages.shared.incident_validation import (
    ALL_CARRIERS, CARRIERS, CATEGORIES, FIELDS, ISSUES, SCORES, STATUSES, CsvInputError,
    invalid_reasons, is_valid_date,
)


def analyze(stream: TextIO) -> dict:
    """Aggregate a CSV in one pass, with bounded storage for the six-digit ID space."""
    try:
        return _read_records(stream)
    except UnicodeDecodeError:
        raise CsvInputError("The CSV must use UTF-8 encoding.") from None
    except csv.Error:
        raise CsvInputError("The file contains malformed CSV data.") from None


def _read_records(stream):
    reader = csv.reader(stream, strict=True)
    header = next(reader, [])
    if not header:
        raise CsvInputError("The CSV file is empty.")
    if tuple(header) != FIELDS:
        raise CsvInputError("The CSV header must match the TrackFlow field names and order.")

    seen_ids = bytearray(1_000_000)
    category_counts = Counter(dict.fromkeys(CATEGORIES, 0))
    status_counts = Counter(dict.fromkeys(STATUSES, 0))
    country_counts = Counter(dict.fromkeys(CARRIERS, 0))
    score_counts = Counter(dict.fromkeys(SCORES, 0))
    reasons = Counter()
    total = invalid = 0

    for row in reader:
        if not row:
            continue
        total += 1
        row_reasons, category, status, country, score = invalid_reasons(row, seen_ids)
        if row_reasons:
            invalid += 1
            reasons.update(row_reasons)
            continue
        category_counts[category] += 1
        status_counts[status] += 1
        country_counts[country] += 1
        if status == "CLOSED":
            score_counts[score] += 1

    if not total:
        raise CsvInputError("The CSV has a header but contains no incident records.")

    scored = sum(score_counts.values())
    weighted_score = sum(int(score) * count for score, count in score_counts.items())
    return {
        "total": total,
        "valid": total - invalid,
        "invalid": invalid,
        "invalid_reasons": [
            {"code": code, "label": label, "count": reasons[code]}
            for code, label in ISSUES.items() if reasons[code]
        ],
        "categories": dict(category_counts),
        "statuses": dict(status_counts),
        "countries": dict(country_counts),
        "satisfaction": {
            "scored": scored,
            "average": round(weighted_score / scored, 2) if scored else None,
            "scores": dict(score_counts),
        },
    }


def write_csv(stream: TextIO, summary: dict) -> None:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("section", "metric", "value"))
    for metric in ("total", "valid", "invalid"):
        writer.writerow(("totals", metric, summary[metric]))
    for issue in summary["invalid_reasons"]:
        writer.writerow(("invalid_reasons", issue["code"], issue["count"]))
    for section in ("categories", "statuses", "countries"):
        for name, count in summary[section].items():
            writer.writerow((section, name, count))
    satisfaction = summary["satisfaction"]
    average = satisfaction["average"]
    writer.writerow(("satisfaction", "scored", satisfaction["scored"]))
    writer.writerow(("satisfaction", "average", f"{average:.2f}" if average is not None else ""))
    for score, count in satisfaction["scores"].items():
        writer.writerow(("satisfaction", f"score_{score}", count))
