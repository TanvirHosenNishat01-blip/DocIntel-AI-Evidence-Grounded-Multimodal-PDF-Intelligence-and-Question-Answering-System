"""Capture the frozen multilingual benchmark and aggregate a source-backed review."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
from time import perf_counter, sleep
import subprocess
from statistics import median, quantiles

import httpx

from app.reasoning.language import BENGALI, BN_FALLBACK, BN_UNKNOWN
from app.reasoning.grounding import UNKNOWN
from app.schemas import AskResponse
from evaluation.phase05_3 import digest, read, write


QUESTIONS = Path("evaluation/multilingual_questions.json")
RESULT = Path("evaluation/results/multilingual_evaluation.json")
ERROR_HEADERS = ("x-docintel-provider-errors", "x-docintel-language-errors")


def capture(base_url, output, provider_interval, quota_cooldown, questions=QUESTIONS, revision=None):
    if output.exists():
        raise FileExistsError(f"Choose a new output path: {output}")
    frozen = read(questions)
    if digest(Path("data/raw/Machine_Learning_Essentials.pdf")) != frozen["book_sha256"]:
        raise ValueError("The reference PDF does not match the frozen dataset.")
    revision = revision or frozen["application_revision"]
    if subprocess.run(["git", "diff", "--quiet", revision, "--", "app"], check=False).returncode:
        raise ValueError("The application files differ from the frozen revision.")
    data = {"questions_sha256": digest(questions), "dataset": questions.as_posix(),
            "application_revision": revision, "base_url": base_url,
            "provider_interval_seconds": provider_interval, "quota_cooldown_seconds": quota_cooldown, "records": []}
    with httpx.Client(base_url=base_url, timeout=100) as client:
        readiness = client.get("/ready")
        readiness.raise_for_status()
        data["readiness"] = readiness.json()
        for item in frozen["questions"]:
            start = perf_counter()
            try:
                response = client.post("/ask", json={"question": item["question"]})
            except httpx.RequestError as exc:
                record = {"http_status": None, "body": None, "headers": {},
                          "transport_error": type(exc).__name__}
            else:
                headers = {k: v for k, v in response.headers.items() if k.startswith("x-docintel-") or k == "server-timing"}
                record = {"http_status": response.status_code, "body": response.json(), "headers": headers}
            record.update(id=item["id"], latency_ms=round((perf_counter() - start) * 1000, 2))
            data["records"].append(record)
            write(output, data)
            profile = record["headers"]
            print(item["id"], record["http_status"], profile.get("x-docintel-localization"), record["latency_ms"], flush=True)
            if _calls(profile):
                errors = ",".join(profile.get(h, "") for h in ERROR_HEADERS)
                sleep(max(provider_interval, quota_cooldown if "provider_rate_limited" in errors else 0))


def _calls(headers):
    return int(headers.get("x-docintel-provider-generations", 0)) + int(headers.get("x-docintel-language-calls", 0))


def _p95(values):
    return round(quantiles(values, n=100, method="inclusive")[94], 2) if len(values) > 1 else values[0]


def _count(n, d):
    return {"correct": n, "denominator": d, "rate": round(n / d, 4) if d else None}


def _summary(rows):
    headers = [r["headers"] for r in rows]
    durations = [r["latency_ms"] for r in rows]
    language_times = [float(duration) for h in headers for duration in re.findall(
        r"(?:normalization|localization);dur=(\d+(?:\.\d+)?)", h.get("server-timing", ""))]
    return {
        "detected_language": _count(sum(r["detected_correct"] for r in rows), len(rows)),
        "response_language": _count(sum(r["response_language_correct"] for r in rows), len(rows)),
        "factual": _count(sum(r["review"]["correct"] for r in rows), len(rows)),
        "citation": _count(sum(r["review"]["citation_correct"] for r in rows), len(rows)),
        "http_completion": _count(sum(r["http_status"] == 200 for r in rows), len(rows)),
        "http_statuses": dict(Counter(str(r["http_status"]) for r in rows)),
        "synthesis_requests": sum(h.get("x-docintel-provider-calls") == "1" for h in headers),
        "synthesis_generations": sum(int(h.get("x-docintel-provider-generations", 0)) for h in headers),
        "synthesis_sdk_attempts": sum(int(h.get("x-docintel-provider-attempts", 0)) for h in headers),
        "language_generations": sum(int(h.get("x-docintel-language-calls", 0)) for h in headers),
        "language_sdk_attempts": sum(int(h.get("x-docintel-language-attempts", 0)) for h in headers),
        "language_cache_hits": sum(int(h.get("x-docintel-language-cache-hits", 0)) for h in headers),
        "language_transport_retries": sum(int(h.get("x-docintel-language-transport-retries", 0)) for h in headers),
        "synthesis_schema_repairs": sum(int(h.get("x-docintel-provider-schema-repairs", 0)) for h in headers),
        "language_errors": dict(Counter(error for h in headers for error in h.get(ERROR_HEADERS[1], "").split(",") if error)),
        "synthesis_errors": dict(Counter(error for h in headers for error in h.get(ERROR_HEADERS[0], "").split(",") if error)),
        "localization_outcomes": dict(Counter(h.get("x-docintel-localization", "unavailable") for h in headers)),
        "latency_ms": {"p50": round(median(durations), 2), "p95": _p95(durations)},
        "language_stage_ms_sum": round(sum(language_times), 2),
    }


def score(capture_path, review_path, questions=QUESTIONS):
    frozen, data, review = read(questions), read(capture_path), read(review_path)
    if data["questions_sha256"] != digest(questions) or review["capture_sha256"] != digest(capture_path):
        raise ValueError("The dataset, capture and review checksums must match.")
    gold = {q["id"]: q for q in frozen["questions"]}
    labels = {r["id"]: r for r in review["records"]}
    if set(gold) != set(labels) or set(gold) != {r["id"] for r in data["records"]}:
        raise ValueError("Every frozen question needs an HTTP record and semantic review.")
    grouped = defaultdict(list)
    for record in data["records"]:
        q = gold[record["id"]]
        judgment = labels[record["id"]]
        headers = record["headers"]
        answer = AskResponse.model_validate(record["body"]) if record["http_status"] == 200 else None
        if answer is None and (judgment["correct"] or judgment["citation_correct"]):
            raise ValueError(f"A failed request cannot be awarded a score: {q['id']}")
        record.update(category=q["category"], equivalence_group=q["equivalence_group"], review=judgment,
                      detected_correct=headers.get("x-docintel-input-language") == q["input_language"],
                      response_language_correct=bool(answer and
                          headers.get("x-docintel-response-language") == q["response_language"] and
                          bool(BENGALI.search(answer.answer)) == (q["response_language"] == "bn") and
                          not answer.answer.startswith(BN_FALLBACK)),
                      abstained=bool(answer and not answer.sources and answer.answer in {UNKNOWN, BN_UNKNOWN}))
        grouped[q["equivalence_group"]].append(record)

    rows = data["records"]
    supported = [r for r in rows if gold[r["id"]]["answerability"] == "supported"]
    unsupported = [r for r in rows if gold[r["id"]]["answerability"] == "unsupported"]
    clarification = [r for r in rows if gold[r["id"]]["answerability"] == "clarification"]
    math = [r for r in rows if "numeric_result" in gold[r["id"]]]
    localized_supported = [r for r in supported if gold[r["id"]]["response_language"] == "bn"]
    pairs = []
    for group in grouped.values():
        anchor = next((r for r in group if gold[r["id"]]["response_language"] == "en"), None)
        if anchor is None or gold[anchor["id"]]["answerability"] != "supported":
            continue
        for item in group:
            if gold[item["id"]]["response_language"] == "bn":
                correct = anchor["review"]["correct"] and item["review"]["correct"]
                same = (correct and anchor["review"]["citation_correct"] and item["review"]["citation_correct"]
                        and {tuple(sorted(s.items())) for s in anchor["body"]["sources"]} ==
                            {tuple(sorted(s.items())) for s in item["body"]["sources"]})
                pairs.append({"english_id": anchor["id"], "localized_id": item["id"],
                              "same_verified_facts": correct, "identical_citations": same,
                              "english_anchor_correct": anchor["review"]["correct"],
                              "localized_against_gold": item["review"]["correct"]})
    summary = _summary(rows)
    summary.update(
        unsupported_abstention=_count(sum(r["abstained"] for r in unsupported), len(unsupported)),
        ambiguous_clarification=_count(sum(
            r["review"]["correct"] and r["headers"].get("x-docintel-route") == "clarification"
            for r in clarification), len(clarification)),
        false_abstention=_count(sum(r["abstained"] for r in supported), len(supported)),
        mathematical_consistency=_count(sum(r["review"]["correct"] for r in math), len(math)),
        cross_language_factual_consistency=_count(sum(r["same_verified_facts"] for r in pairs), len(pairs)),
        source_based_paired_consistency=_count(sum(r["localized_against_gold"] for r in pairs), len(pairs)),
        source_based_bengali_consistency=_count(sum(r["review"]["correct"] for r in localized_supported),
                                                len(localized_supported)),
        identical_cross_language_citations=_count(sum(r["identical_citations"] for r in pairs), len(pairs)),
        by_category={name: _summary([r for r in rows if r["category"] == name])
                     for name in dict.fromkeys(r["category"] for r in rows)},
    )
    data.update(reviewed_by=review["reviewed_by"], capture_sha256=digest(capture_path),
                metrics=summary, pairs=pairs)
    write(capture_path, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture", "score"))
    parser.add_argument("--base-url", default="http://127.0.0.1:8775")
    parser.add_argument("--output", type=Path, default=RESULT)
    parser.add_argument("--review", type=Path)
    parser.add_argument("--questions", type=Path, default=QUESTIONS)
    parser.add_argument("--revision", help="Application revision to run against the historical frozen questions.")
    parser.add_argument("--provider-interval", type=float, default=4.5)
    parser.add_argument("--quota-cooldown", type=float, default=48)
    args = parser.parse_args()
    if args.action == "capture":
        capture(args.base_url, args.output, args.provider_interval, args.quota_cooldown, args.questions, args.revision)
    elif args.review:
        score(args.output, args.review, args.questions)
    else:
        parser.error("Score requires a source-backed review.")


if __name__ == "__main__":
    main()
