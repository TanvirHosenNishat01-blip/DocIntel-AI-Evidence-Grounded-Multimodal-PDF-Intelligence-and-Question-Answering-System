"""Phase 05.3 benchmark tools. Application code does not import this module."""
import argparse
import ast
from collections import Counter, defaultdict
from datetime import datetime, timezone
from difflib import SequenceMatcher
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from time import perf_counter, sleep
import unicodedata

import fitz
import httpx
import numpy as np

from app.config import Settings
from app.retrieval.embeddings import Embedder
from app.schemas import AskResponse
from evaluation.evaluate import build_retriever, _distribution, is_abstention

BASE = "df42eb33636155cb0dec9edb504ea50f594940eb"
BOOK = Path("data/raw/Machine_Learning_Essentials.pdf")
QUESTIONS = Path("evaluation/phase05_3_unseen_questions.json")
RESULTS = Path("evaluation/results")
SCORING = Path("evaluation/phase05_3_scoring_spec.json")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    temp.replace(path)


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf-8")


def normalize(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = re.sub(r"\b(?:k[ -]?nn|svm|pca|cv)\b",
                  lambda match: {"knn": "k nearest neighbours", "svm": "support vector machine",
                                 "pca": "principal component analysis", "cv": "cross validation"}
                  [match[0].replace("-", "").replace(" ", "")], text)
    return " ".join(re.findall(r"[a-z0-9]+", text))


def historic_questions():
    prompts = defaultdict(set)
    scanned = set()

    def add(value, ref):
        if not isinstance(value, str) or not 2 <= len(value) <= 800:
            return
        if normalize(value):
            prompts[value.strip()].add(ref)

    def json_prompts(value, ref):
        if isinstance(value, dict):
            for key, item in value.items():
                if key in {"question", "query", "prompt"}:
                    add(item, ref)
                else:
                    json_prompts(item, ref)
        elif isinstance(value, list):
            for item in value:
                json_prompts(item, ref)

    revisions = git("rev-list", BASE, "--", "evaluation", "tests", "docs", "TEST_REPORT.md").splitlines()
    for revision in revisions:
        tree = git("ls-tree", "-r", revision, "--", "evaluation", "tests", "docs", "TEST_REPORT.md")
        for entry in tree.splitlines():
            prefix, path = entry.split("\t", 1)
            blob = prefix.split()[-1]
            suffix = Path(path).suffix
            if blob in scanned or suffix not in {".json", ".md", ".py", ".cjs"}:
                continue
            scanned.add(blob)
            content = git("cat-file", "blob", blob)
            ref = f"{path}@{revision[:7]}"
            if suffix == ".json":
                json_prompts(json.loads(content), ref)
            elif suffix == ".py":
                for node in ast.walk(ast.parse(content)):
                    if isinstance(node, ast.Constant) and isinstance(node.value, str):
                        value = node.value
                        if "?" in value or re.match(r"(?i)^(compute|calculate|describe|define|summari[sz]e|"
                                                   r"using|find|predict|loan tree|compare|talk about)\s", value):
                            add(value, ref)
                    if isinstance(node, ast.Dict):
                        for key, value in zip(node.keys, node.values, strict=True):
                            if isinstance(key, ast.Constant) and key.value == "question":
                                if isinstance(value, ast.Constant):
                                    add(value.value, ref)
            else:
                for _, value in re.findall(r'(["`])([^"`\r\n]{3,350})\1', content):
                    if "?" in value or re.match(r"(?i)^(describe|define|using|calculate|summari[sz]e|compare) ", value):
                        add(value, ref)
    with fitz.open("docs/task/NidusLab_AI_Software_Engineer_Intern_Task.pdf") as task:
        for quote in re.findall("“([^”]+)”", task[0].get_text(), flags=re.S):
            if "?" in quote:
                add(" ".join(quote.split()), "official NidusLab task, physical page 1")
    with fitz.open(BOOK) as book:
        for page in book:
            for term in re.findall(r"(?m)^Definition [1-9A]\.\d+\.\d+ \(([^)\n]+)\)\.", page.get_text()):
                add(f"What is {term}?", "test_all_49_numbered_definitions_are_locally_matchable")
    return prompts, len(scanned), len(revisions)


def overlap(dataset, output, also_compare=()):
    candidate = read(dataset)
    prompts, blobs, revisions = historic_questions()
    for other in also_compare:
        for row in read(other):
            prompts[row["question"]].add(f"{other}/{row['question_id']}")
    history = sorted(prompts)
    questions = [item["question"] for item in candidate]
    normalized = [normalize(question) for question in history]
    embedder = Embedder(Settings(), local_only=True)
    # Separate the audit vectors from the vector-store workflow. No data is added to the index.
    old_vectors = embedder.encode(normalized)
    audit_rows = []
    similarities = embedder.encode([normalize(question) for question in questions]) @ old_vectors.T
    for question, item, scores in zip(questions, candidate, similarities, strict=True):
        tokens = set(normalize(question).split())

        def lexical(other):
            other_tokens = set(other.split())
            jaccard = len(tokens & other_tokens) / max(len(tokens | other_tokens), 1)
            return max(jaccard, SequenceMatcher(None, normalize(question), other, autojunk=False).ratio())

        lex = [lexical(n) for n in normalized]
        indices = set(np.argsort(-scores)[:3]) | set(np.argsort(-np.array(lex))[:3])
        raw_exact = [key for key in history if question.strip() == key]
        normalized_exact = [key for key, n in zip(history, normalized, strict=True) if normalize(question) == n]
        duplicates = [another["question_id"] for another in candidate
                      if another is not item and normalize(another["question"]) == normalize(question)]
        audit_rows.append({
            "question_id": item["question_id"], "exact": raw_exact, "normalized_exact": normalized_exact,
            "within_dataset_normalized": duplicates,
            "nearest_existing": [
                {"question": history[i], "references": sorted(prompts[history[i]]), "lexical": round(lex[i], 5),
                 "semantic_cosine": round(float(scores[i]), 5)}
                for i in sorted(indices, key=lambda x: (max(float(scores[x]), lex[x]), history[x]), reverse=True)
            ],
        })
    write(output, {"baseline": BASE, "history_revisions": revisions, "source_blobs": blobs,
                   "distinct_prior_prompts": len(history), "dataset_sha256": digest(dataset),
                   "embedding": embedder.signature["model"], "embedding_revision": embedder.signature["revision"],
                   "lexical_threshold": .75, "semantic_threshold": .82, "rows": audit_rows})


def validate_freeze(path):
    frozen = read(path)
    for name, info in frozen["inputs"].items():
        if digest(info["path"]) != info["sha256"]:
            raise ValueError(f"Frozen {name} fingerprint changed.")
    return frozen


def freeze(dataset, spec, duplicates, output, revision):
    rows = read(dataset)
    review = read(duplicates)
    if (review["dataset_sha256"] != digest(dataset)
            or any(r["exact"] or r["normalized_exact"] or r["within_dataset_normalized"] for r in review["rows"])
            or not review.get("manual_review")):
        raise ValueError("Resolve duplicate flags and record manual review before freeze.")
    if len(rows) != len({r["question_id"] for r in rows}):
        raise ValueError("Duplicate question IDs.")
    write(output, {
        "application_commit": revision, "frozen_at": datetime.now(timezone.utc).isoformat(),
        "question_count": len(rows), "chapter_counts": dict(Counter(r["primary_chapter"] for r in rows)),
        "difficulty_counts": dict(Counter(r["difficulty"] for r in rows)),
        "category_counts": dict(Counter(r["category"] for r in rows)),
        "inputs": {key: {"path": str(Path(path).as_posix()), "sha256": digest(path)}
                   for key, path in (("questions", dataset), ("scoring", spec), ("overlap", duplicates), ("book", BOOK))},
    })


def source_matches(citation, reference):
    if citation.page != reference["page"] or citation.section != reference["section"]:
        return False
    if citation.type == reference["type"] and citation.label == reference["label"]:
        return True
    return (reference.get("allow_book_text", False) and citation.type in {"text", "formula"}
            or reference["type"] == "text" and citation.type == "formula")


def retrieval_trace(question, retriever):
    found = retriever.search(question["question"])
    evidence_ids = [chunk.chunk_id for chunk in found.evidence]
    ranked = [retriever.by_id[cid] for cid in found.ranked_ids]
    first_ranks = []
    groups = question["expected_source_groups"] if question["answerability"] in {
        "answerable", "partially_answerable",
    } else []
    for group in groups:
        first_ranks.append(next((index for index, chunk in enumerate(ranked, 1)
                                if any(source_matches(c, r) for c in chunk.all_citations() for r in group)), None))
    analysis = found.query_analysis
    return {"evidence_ids": evidence_ids, "ranked_ids": found.ranked_ids,
            "essential_group_ranks": first_ranks,
            "exact_ids": sorted(found.exact_ids), "omitted_for_budget": found.omitted_for_budget,
            "normalized_question": analysis.normalized if analysis else None,
            "intent": analysis.intent if analysis else None}


def capture(freeze_path, output, base_url, revision, provider_interval, quota_cooldown):
    path = Path(output)
    if path.exists():
        raise FileExistsError(f"Choose a new output path: {path}")
    frozen = validate_freeze(freeze_path)
    rows = read(frozen["inputs"]["questions"]["path"])
    retriever = build_retriever()
    with httpx.Client(base_url=base_url, timeout=120.0) as client:
        ready = client.get("/ready")
        ready.raise_for_status()
        raw = {"application_revision": revision, "freeze_path": str(Path(freeze_path).as_posix()),
               "freeze_sha256": digest(freeze_path), "readiness": ready.json(),
               "base_url": base_url, "provider_interval_seconds": provider_interval,
               "quota_cooldown_seconds": quota_cooldown, "records": []}
        for row in rows:
            t0 = perf_counter()
            try:
                res = client.post("/ask", json={"question": row["question"]})
            except httpx.RequestError as error:
                result = {"http_status": None, "transport_error": type(error).__name__, "headers": {},
                          "body": None}
            else:
                headers = {key: value for key, value in res.headers.items()
                           if key.startswith("x-docintel-") or key == "server-timing"}
                try:
                    body = res.json()
                except ValueError:
                    body = res.text
                result = {"http_status": res.status_code, "headers": headers, "body": body}
            result.update(question_id=row["question_id"], question=row["question"],
                          latency_ms=round((perf_counter() - t0) * 1000, 2))
            raw["records"].append(result)
            # Each completed HTTP exchange is saved before diagnostic retrieval and scoring.
            write(path, raw)
            result["retrieval"] = retrieval_trace(row, retriever)
            write(path, raw)
            print(row["question_id"], result["http_status"],
                  result["headers"].get("x-docintel-route", "unavailable"), result["latency_ms"], flush=True)
            if result["headers"].get("x-docintel-provider-calls") == "1":
                was_limited = "provider_rate_limited" in result["headers"].get("x-docintel-provider-errors", "")
                sleep(max(provider_interval, quota_cooldown if was_limited else 0))


def automated_check(question, record, response):
    answer = response.answer.lower() if response else ""
    cues = question["scoring_rubric"]["automated_text_cues"]
    numbers = []
    for token in re.finditer(r"(?<!\w)[+−-]?\d[\d,]*(?:\.\d+)?\s*(%|thousand|k\b)?", answer):
        raw = token[0].replace("−", "-").replace(",", "")
        numbers.append((float(re.match(r"[+-]?\d+(?:\.\d+)?", raw)[0]), token[1]))
    arithmetic = []
    for target in question["numerical_tolerance"]:
        def convert(value, suffix):
            if target["unit"] == "probability" and suffix == "%":
                return value / 100
            if target["unit"] == "percent" and suffix != "%" and abs(value) <= 1:
                return value * 100
            if target["unit"] == "USD" and suffix in {"thousand", "k"}:
                return value * 1000
            return value
        arithmetic.append(any(abs(convert(v, suffix) - target["value"]) <= target["tolerance"]
                              for v, suffix in numbers))
    mode = question["answerability"]
    abstention = bool(response and is_abstention(response.answer) and not response.sources)
    if mode == "unsupported":
        citations = abstention
    elif mode == "clarification_required":
        citations = None
    else:
        citations = bool(response and all(any(source_matches(c, ref) for c in response.sources for ref in group)
                                         for group in question["expected_source_groups"]))
    return {"valid_http_200_schema": response is not None, "cues_matched": [all(re.search(c, answer) for c in group)
                                                                          for group in cues],
            "numbers_matched": arithmetic, "gold_location_match": citations, "canonical_abstention": abstention,
            "http_status": record["http_status"]}


def rate(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator,
            "rate": round(numerator / denominator, 5) if denominator else None}


def answer_summary(rows):
    classes = Counter(r["semantic"]["class"] for r in rows)
    strict = classes["fully_correct"] + classes["correct_abstention"]
    partial = classes["partially_correct"]
    return {"classes": dict(classes), "strict": rate(strict, len(rows)),
            "partial_credit_accuracy": rate(strict + .5 * partial, len(rows)),
            "partial_answer_rate": rate(partial, len(rows)),
            "citation_accuracy": rate(sum(r["semantic"]["citation_correct"] for r in rows), len(rows)),
            "claim_completeness": rate(sum(r["semantic"]["claims_met"] for r in rows),
                                       sum(len(r["required_factual_claims"]) for r in rows))}


def summarize_scored(rows):
    complete = [r for r in rows if r["http_status"] == 200]
    tracked = [r for r in rows if r["retrieval"]["essential_group_ranks"]]
    ranks = [r["retrieval"]["essential_group_ranks"] for r in tracked]
    providers = [r for r in rows if r["headers"].get("x-docintel-provider-calls") == "1"]
    attempted = [int(r["headers"]["x-docintel-provider-attempts"]) for r in providers
                 if "x-docintel-provider-attempts" in r["headers"]]
    provider_ms = [float(match[1]) for r in providers
                   if (match := re.search(r"\bprovider;dur=([\d.]+)", r["headers"].get("server-timing", "")))]

    def retrieve(rank_lists):
        mrr = sum(max((1 / n for n in group if n), default=0) for group in rank_lists)
        return {"any": {k: rate(sum(any(n is not None and n <= k for n in g) for g in rank_lists), len(rank_lists))
                        for k in (1, 3, 6)},
                "all": {k: rate(sum(all(n is not None and n <= k for n in g) for g in rank_lists), len(rank_lists))
                        for k in (1, 3, 6)}, "mrr": rate(round(mrr, 6), len(rank_lists))}

    metrics = answer_summary(rows)
    for field in ("primary_chapter", "category", "difficulty", "scope"):
        metrics[f"by_{field}"] = {key: answer_summary([r for r in rows if r[field] == key])
                                 for key in sorted({r[field] for r in rows})}
    unsupported = [r for r in rows if r["answerability"] == "unsupported"]
    answerable = [r for r in rows if r["answerability"] in {"answerable", "partially_answerable"}]
    numeric_rows = [r for r in rows if r["numerical_tolerance"]]
    citations_checked = [r for r in rows if r["automated"]["gold_location_match"] is not None]
    metrics.update({
        "cross_chapter": answer_summary([r for r in rows if r["additional_chapters"]]),
        "unsupported_abstention": rate(sum(r["semantic"]["class"] == "correct_abstention" for r in unsupported),
                                       len(unsupported)),
        "false_abstention": rate(sum(r["semantic"]["class"] == "incorrect_abstention" for r in answerable),
                                 len(answerable)),
        "unsupported_claim_rate": rate(sum(r["semantic"]["unsupported_claim"] for r in complete), len(complete)),
        "retrieval": {"all_gold_cases": retrieve(ranks), "multiple_gold_groups_only": retrieve([g for g in ranks if len(g) > 1])},
        "http_200": rate(len(complete), len(rows)),
        "http_schema": rate(sum(r["automated"]["valid_http_200_schema"] for r in complete), len(complete)),
        "automated_diagnostics": {
            "all_wording_cues": rate(sum(r["http_status"] == 200 and all(r["automated"]["cues_matched"])
                                         for r in rows), len(rows)),
            "all_numbers_in_tolerance": rate(sum(r["http_status"] == 200 and all(r["automated"]["numbers_matched"])
                                                 for r in numeric_rows), len(numeric_rows)),
            "frozen_location_match": rate(sum(r["automated"]["gold_location_match"] for r in citations_checked),
                                          len(citations_checked)),
        },
        "live_llm_invocations": len(providers),
        "llm_attempts": sum(attempted) if attempted else None,
        "llm_generations": sum(int(r["headers"].get("x-docintel-provider-generations", "1")) for r in providers),
        "llm_grounding_repairs": sum(max(0, int(r["headers"].get("x-docintel-provider-generations", "1")) - 1)
                                     for r in providers),
        "llm_retries": sum(max(0, int(r["headers"]["x-docintel-provider-attempts"])
                               - int(r["headers"].get("x-docintel-provider-generations", "1")))
                           for r in providers if "x-docintel-provider-attempts" in r["headers"]) if attempted else None,
        "llm_http_error_rate": rate(sum(r["http_status"] != 200 for r in providers), len(providers)),
        "provider_attempt_error_codes": dict(Counter(code for r in providers for code in
                                              r["headers"].get("x-docintel-provider-errors", "").split(",") if code)),
        "llm_latency_ms": _distribution(provider_ms),
        "http_latency_ms": _distribution([r["latency_ms"] for r in rows]),
        "local_latency_ms": _distribution([r["latency_ms"] for r in complete
                                           if r["headers"].get("x-docintel-provider-calls") == "0"]),
        "token_usage": {kind: _distribution([int(value) for r in providers
                                            if (value := r["headers"].get(f"x-docintel-{kind}-tokens"))])
                        for kind in ("input", "output", "thought")},
    })
    return metrics


def score(raw_path, review_path, output):
    raw, review = read(raw_path), read(review_path)
    if digest(raw_path) != review["raw_sha256"] or digest(raw["freeze_path"]) != raw["freeze_sha256"]:
        raise ValueError("Review, freeze and raw run fingerprints must agree.")
    frozen = validate_freeze(raw["freeze_path"])
    gold = {r["question_id"]: r for r in read(frozen["inputs"]["questions"]["path"])}
    reviewed = {r["question_id"]: r for r in review["records"]}
    if gold.keys() != reviewed.keys() or gold.keys() != {r["question_id"] for r in raw["records"]}:
        raise ValueError("Review and raw run must cover all frozen questions.")
    rows = []
    for record in raw["records"]:
        key = record["question_id"]
        item = gold[key]
        review_row = reviewed[key]
        if not 0 <= review_row["claims_met"] <= len(item["required_factual_claims"]):
            raise ValueError(f"Invalid semantic claim count for {key}.")
        if (record["http_status"] != 200) != (review_row["class"] == "infrastructure_failure"):
            raise ValueError(f"HTTP and audit grades disagree for {key}.")
        try:
            response = AskResponse.model_validate(record["body"]) if record["http_status"] == 200 else None
        except ValueError:
            response = None
        headers = record["headers"]
        count = headers.get("x-docintel-provider-attempts")
        generations = int(headers.get("x-docintel-provider-generations", "1")) if count else None
        execution = {"route": headers.get("x-docintel-route"),
                     "llm_invoked": headers.get("x-docintel-provider-calls") == "1",
                     "sdk_attempts": int(count) if count else None,
                     "generations": generations,
                     "retries": max(0, int(count) - generations) if count else None,
                     "errors": [e for e in headers.get("x-docintel-provider-errors", "").split(",") if e]}
        rows.append({**item, **record, "execution": execution,
                     "automated": automated_check(item, record, response), "semantic": review_row})
    write(output, {"raw_sha256": digest(raw_path), "review_sha256": digest(review_path),
                   "application_revision": raw["application_revision"], "metrics": summarize_scored(rows), "records": rows})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    audit = commands.add_parser("overlap")
    audit.add_argument("--dataset", type=Path, default=QUESTIONS)
    audit.add_argument("--output", type=Path, required=True)
    audit.add_argument("--also-compare", type=Path, nargs="*", default=[])
    seal = commands.add_parser("freeze")
    seal.add_argument("--dataset", type=Path, default=QUESTIONS)
    seal.add_argument("--spec", type=Path, default=SCORING)
    seal.add_argument("--duplicates", type=Path, required=True)
    seal.add_argument("--output", type=Path, required=True)
    seal.add_argument("--revision", required=True)
    run = commands.add_parser("capture")
    run.add_argument("--freeze", type=Path, required=True)
    run.add_argument("--output", type=Path, required=True)
    run.add_argument("--base-url", default="http://127.0.0.1:8769")
    run.add_argument("--revision", required=True)
    run.add_argument("--provider-interval", type=float, default=4.0)
    run.add_argument("--quota-cooldown", type=float, default=45.0)
    scoring = commands.add_parser("score")
    scoring.add_argument("--raw", type=Path, required=True)
    scoring.add_argument("--review", type=Path, required=True)
    scoring.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "overlap":
        overlap(args.dataset, args.output, args.also_compare)
    elif args.action == "freeze":
        freeze(args.dataset, args.spec, args.duplicates, args.output, args.revision)
    elif args.action == "capture":
        if args.provider_interval < 0 or args.quota_cooldown < 0:
            parser.error("Provider pacing values must be nonnegative.")
        capture(args.freeze, args.output, args.base_url, args.revision, args.provider_interval, args.quota_cooldown)
    else:
        score(args.raw, args.review, args.output)


if __name__ == "__main__":
    main()
