"""Phase 04 reproducible evaluation CLI for DocIntel AI.

Supports retrieval evaluation, 5-strategy ablation, controlled dev retrieval tuning,
end-to-end live HTTP POST /ask evaluation, baseline-vs-improved comparison, and live
Gemini probing. Evaluation questions and expected answers are never indexed.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
from time import perf_counter, sleep

import httpx

from app.config import Settings
from app.reasoning.grounding import UNKNOWN
from app.retrieval.corpus import load_corpus
from app.retrieval.embeddings import Embedder
from app.retrieval.hybrid_search import HybridRetriever, reciprocal_rank_fusion
from app.retrieval.keyword_search import terms
from app.retrieval.vector_store import load_index, select_backend
from app.schemas import AskResponse

DEV_PATH = Path("evaluation/dev_questions.json")
HELDOUT_PATH = Path("evaluation/heldout_questions.json")
ALL_PATH = Path("evaluation/questions.json")
SYNTHESIS_PATH = Path("evaluation/phase05_synthesis.json")
NL_CHALLENGE_PATH = Path("evaluation/phase05_1_nl_challenge.json")

_NUM_RX = re.compile(r"(?<![A-Za-z0-9])[-+−]?\d+(?:,\d{3})*(?:\.\d+)?%?")
RELEASE_SPLITS = ("all", "nl_challenge", "synthesis")


def _percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    idx = (len(ordered) - 1) * pct / 100.0
    lo = int(idx)
    hi = min(lo + 1, len(ordered) - 1)
    frac = idx - lo
    return round(ordered[lo] + frac * (ordered[hi] - ordered[lo]), 3)


def _distribution(values: list[float]) -> dict:
    return {
        "sample_count": len(values), "min": min(values, default=None),
        "p50": _percentile(values, 50), "p95": _percentile(values, 95),
        "max": max(values, default=None),
    }


def _normalize_text(text: str) -> str:
    return " ".join(text.replace("−", "-").replace("–", "-").casefold().split())


def _extract_floats(text: str) -> list[float]:
    out = []
    for raw in _NUM_RX.findall(text):
        cleaned = raw.replace(",", "").replace("−", "-")
        try:
            if cleaned.endswith("%"):
                out.append(float(cleaned[:-1]) / 100.0)
                out.append(float(cleaned[:-1]))
            else:
                out.append(float(cleaned))
        except ValueError:
            pass
    return out


def _claim_matched(claim: str, answer: str, tolerance: float | None) -> bool:
    norm_ans = _normalize_text(answer)
    norm_claim = _normalize_text(claim)
    if norm_claim in norm_ans:
        return True
    if tolerance is not None:
        try:
            target = float(claim.replace(",", "").replace("−", "-"))
            for val in _extract_floats(answer):
                if abs(val - target) <= tolerance:
                    return True
        except ValueError:
            pass
    return False


def is_abstention(answer: str) -> bool:
    norm = _normalize_text(answer)
    return "i don't know" in norm or "not available in the provided book" in norm


def score_response(item: dict, http_status: int, body: dict) -> dict:
    """Independently score factual answer correctness, citations, abstention, and errors."""
    category = item["category"]
    if http_status != 200:
        return {
            "completed_http_200": False,
            "provider_error": http_status in {502, 503, 504},
            "answer_correct": False,
            "answer_partial": False,
            "citation_correct": False,
            "calculation_correct": False if category == "calculation" else None,
            "abstention_correct": False if category == "unsupported" else None,
            "false_abstention": False,
            "unsupported_claim_detected": False,
            "schema_valid": False,
            "matched_claims": [],
            "missing_claims": list(item["required_factual_claims"]),
            "failure_reason": f"http_{http_status}:{body.get('detail', 'error')}",
        }

    schema_valid = True
    try:
        parsed = AskResponse.model_validate(body)
        sources = parsed.sources
        answer = parsed.answer
    except Exception:
        schema_valid = False
        sources = []
        answer = str(body.get("answer", ""))

    abstained = is_abstention(answer)

    if category == "unsupported":
        abstention_correct = abstained and len(sources) == 0
        citation_correct = len(sources) == 0 and schema_valid
        unsupported_claim = not abstained
        return {
            "completed_http_200": True,
            "provider_error": False,
            "answer_correct": abstention_correct,
            "answer_partial": False,
            "citation_correct": citation_correct,
            "calculation_correct": None,
            "abstention_correct": abstention_correct,
            "false_abstention": False,
            "unsupported_claim_detected": unsupported_claim,
            "schema_valid": schema_valid,
            "matched_claims": ["abstention"] if abstention_correct else [],
            "missing_claims": [] if abstention_correct else ["abstention_with_empty_sources"],
            "failure_reason": None if abstention_correct else "failed_to_abstain_or_returned_sources",
        }

    # Supported categories: text, table, figure, calculation
    claims = item["required_factual_claims"]
    tol = item["numeric_tolerance"]
    matched = [c for c in claims if _claim_matched(c, answer, tol)]
    missing = [c for c in claims if c not in matched]
    answer_correct = (not abstained) and len(missing) == 0
    answer_partial = (not abstained) and (not answer_correct) and (len(matched) >= max(1, len(claims) / 2))

    exp_page = item["expected_page"]
    exp_type = item["expected_source_type"]
    exp_label = item["expected_label"] or ""
    actual_tuples = {(s.type, s.page, s.label) for s in sources}
    # Allow adjacent cross-page citation for known cross-page section DEV-TXT-06 (pp. 26-27)
    allowed_pages = {exp_page}
    if item["question_id"] == "DEV-TXT-06":
        allowed_pages.add(27)
    citation_correct = schema_valid and any(
        t == exp_type and p in allowed_pages and lbl == exp_label
        for (t, p, lbl) in actual_tuples
    )
    additional = item.get("additional_source_groups", [])
    if additional:
        actual_sources = [source.model_dump() for source in sources]
        citation_correct = citation_correct and all(
            any(candidate in actual_sources for candidate in group) for group in additional
        )

    reason = None
    if abstained:
        reason = "false_abstention"
    elif not answer_correct:
        reason = f"missing_claims:{missing}"
    elif not citation_correct:
        reason = f"citation_mismatch:expected=({exp_type},{exp_page},{exp_label!r}),got={sorted(actual_tuples)}"

    return {
        "completed_http_200": True,
        "provider_error": False,
        "answer_correct": answer_correct,
        "answer_partial": answer_partial,
        "citation_correct": citation_correct,
        "calculation_correct": answer_correct if category == "calculation" else None,
        "abstention_correct": None,
        "false_abstention": abstained,
        "unsupported_claim_detected": False,
        "schema_valid": schema_valid,
        "matched_claims": matched,
        "missing_claims": missing,
        "failure_reason": reason,
    }


def load_questions(split: str) -> tuple[list[dict], str]:
    path = {
        "dev": DEV_PATH,
        "heldout": HELDOUT_PATH,
        "all": ALL_PATH,
        "synthesis": SYNTHESIS_PATH,
        "nl_challenge": NL_CHALLENGE_PATH,
    }[split]
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8")), sha256(raw).hexdigest()


def build_retriever(settings: Settings | None = None) -> HybridRetriever:
    cfg = settings or Settings(_env_file=None, gemini_api_key="", gemini_model="")
    corpus, fingerprint = load_corpus(cfg.corpus_manifest, cfg.data_root)
    backend = select_backend(cfg.vector_backend)
    embedder = Embedder(cfg, local_only=True)
    store = load_index(cfg.vector_index_path, corpus, fingerprint, embedder, backend)
    return HybridRetriever(corpus, embedder, store, cfg)


def evaluate_retrieval_strategy(
    retriever: HybridRetriever,
    questions: list[dict],
    strategy: str,
    *,
    semantic_k: int = 15,
    lexical_k: int = 15,
    rrf_k: int = 60,
    top_k: int = 6,
    use_related: bool = True,
) -> dict:
    """Measure Recall@1, Recall@3, Recall@6, MRR, parent recovery, and latency."""
    supported = [q for q in questions if q["gold_evidence"]]
    r1 = r3 = r6 = 0
    mrr_sum = 0.0
    parent_recovered = 0
    latencies = []
    per_question = []

    def parent_id(cid: str) -> str:
        return retriever.parent(cid).chunk_id

    def rrf_custom(*rankings: list[str]) -> list[str]:
        scores: dict[str, float] = {}
        for ranking in rankings:
            for pos, item in enumerate(dict.fromkeys(ranking), 1):
                scores[item] = scores.get(item, 0.0) + 1.0 / (rrf_k + pos)
        return sorted(scores, key=lambda x: (-scores[x], x))

    for q in supported:
        question = q["question"]
        gold = set(q["gold_evidence"])
        t0 = perf_counter()

        if strategy == "dense_only":
            vec = retriever.embedder.query(question)
            raw_ids = retriever.store.search(vec, semantic_k)
            ranked = list(dict.fromkeys(raw_ids))
            resolved_for_parent = [parent_id(cid) for cid in ranked]
        elif strategy == "bm25_only":
            raw_ids = retriever.keywords.search(question, lexical_k)
            ranked = list(dict.fromkeys(raw_ids))
            resolved_for_parent = [parent_id(cid) for cid in ranked]
        elif strategy == "hybrid_rrf":
            vec = retriever.embedder.query(question)
            sem = retriever.store.search(vec, semantic_k)
            lex = retriever.keywords.search(question, lexical_k)
            ranked = rrf_custom(sem, lex)
            resolved_for_parent = [parent_id(cid) for cid in ranked]
        elif strategy == "hybrid_exact_label":
            vec = retriever.embedder.query(question)
            sem = retriever.store.search(vec, semantic_k)
            lex = retriever.keywords.search(question, lexical_k)
            exact = retriever.exact_matches(question)
            ranked = list(dict.fromkeys(exact + rrf_custom(sem, lex)))
            resolved_for_parent = [parent_id(cid) for cid in ranked]
        elif strategy == "hybrid_full_parent":
            vec = retriever.embedder.query(question)
            sem = list(dict.fromkeys(parent_id(c) for c in retriever.store.search(vec, semantic_k)))
            lex = list(dict.fromkeys(parent_id(c) for c in retriever.keywords.search(question, lexical_k)))
            exact = list(dict.fromkeys(parent_id(c) for c in retriever.exact_matches(question)))
            ranked = list(dict.fromkeys(exact + rrf_custom(sem, lex)))
            if use_related and ranked:
                q_terms = terms(question)
                related = {
                    parent_id(cid)
                    for cand in ranked[:3]
                    for cid in retriever.related.get(cand, [])
                } - set(ranked[:3])
                rel = [cid for cid in related if len(q_terms & retriever.term_sets[cid]) >= 2]
                rel.sort(key=lambda cid: (-len(q_terms & retriever.term_sets[cid]), cid))
                ranked = list(dict.fromkeys(ranked[:3] + rel[:1] + ranked[3:]))
            resolved_for_parent = ranked
        else:
            raise ValueError(f"Unknown strategy: {strategy}")

        elapsed_ms = (perf_counter() - t0) * 1000.0
        latencies.append(elapsed_ms)

        # Direct chunk match (strict parent match on exact returned IDs)
        direct_rank = next((i for i, cid in enumerate(ranked, 1) if cid in gold), None)
        # Parent-resolved match (counts child hit whose parent is gold)
        parent_rank = next((i for i, cid in enumerate(dict.fromkeys(resolved_for_parent), 1) if cid in gold), None)

        eval_rank = direct_rank if strategy == "hybrid_full_parent" else direct_rank
        # Record both strict direct parent rank and parent-resolved rank!
        if direct_rank is not None:
            if direct_rank <= 1:
                r1 += 1
            if direct_rank <= 3:
                r3 += 1
            if direct_rank <= top_k:
                r6 += 1
            mrr_sum += 1.0 / direct_rank
        if parent_rank is not None and parent_rank <= top_k:
            parent_recovered += 1

        per_question.append({
            "question_id": q["question_id"],
            "category": q["category"],
            "gold_evidence": q["gold_evidence"],
            "top_ids": ranked[:top_k],
            "direct_gold_rank": direct_rank,
            "parent_resolved_rank": parent_rank,
            "latency_ms": round(elapsed_ms, 3),
        })

    n = len(supported)
    return {
        "strategy": strategy,
        "params": {
            "semantic_k": semantic_k, "lexical_k": lexical_k,
            "rrf_k": rrf_k, "top_k": top_k, "use_related": use_related,
        },
        "sample_count": n,
        "direct_parent_recall_at_1": round(r1 / n, 4),
        "direct_parent_recall_at_3": round(r3 / n, 4),
        "direct_parent_recall_at_k": round(r6 / n, 4),
        "direct_parent_mrr": round(mrr_sum / n, 4),
        "parent_evidence_recovery_at_k": round(parent_recovered / n, 4),
        "latency_p50_ms": _percentile(latencies, 50),
        "latency_p95_ms": _percentile(latencies, 95),
        "per_question": per_question,
    }


def run_ablation(retriever: HybridRetriever, questions: list[dict]) -> dict:
    strategies = [
        "dense_only",
        "bm25_only",
        "hybrid_rrf",
        "hybrid_exact_label",
        "hybrid_full_parent",
    ]
    results = [evaluate_retrieval_strategy(retriever, questions, s) for s in strategies]
    summary = [
        {k: v for k, v in r.items() if k != "per_question"}
        for r in results
    ]
    return {"summary": summary, "details": results}


def run_tuning_sweep(retriever: HybridRetriever, dev_questions: list[dict]) -> dict:
    """Controlled parameter grid on the development set only."""
    configs = [
        ("baseline_15_15_rrf60_k6_rel1", dict(semantic_k=15, lexical_k=15, rrf_k=60, top_k=6, use_related=True)),
        ("no_related_15_15_rrf60_k6", dict(semantic_k=15, lexical_k=15, rrf_k=60, top_k=6, use_related=False)),
        ("narrow_10_10_rrf60_k6_rel1", dict(semantic_k=10, lexical_k=10, rrf_k=60, top_k=6, use_related=True)),
        ("wide_25_25_rrf60_k6_rel1", dict(semantic_k=25, lexical_k=25, rrf_k=60, top_k=6, use_related=True)),
        ("rrf30_15_15_k6_rel1", dict(semantic_k=15, lexical_k=15, rrf_k=30, top_k=6, use_related=True)),
        ("compact_top4_15_15_rrf60", dict(semantic_k=15, lexical_k=15, rrf_k=60, top_k=4, use_related=True)),
        ("expanded_top8_15_15_rrf60", dict(semantic_k=15, lexical_k=15, rrf_k=60, top_k=8, use_related=True)),
    ]
    runs = []
    for name, params in configs:
        res = evaluate_retrieval_strategy(retriever, dev_questions, "hybrid_full_parent", **params)
        runs.append({"name": name, **{k: v for k, v in res.items() if k != "per_question"}})
    return {"split": "dev", "runs": runs}


def run_api_evaluation(
    base_url: str,
    questions: list[dict],
    split: str,
    dataset_sha256: str,
    retriever: HybridRetriever | None = None,
    *,
    provider_interval: float = 0.0,
    quota_cooldown: float = 0.0,
) -> dict:
    """Execute live HTTP POST /ask evaluation and compute full Phase 04 metrics."""
    records = []
    with httpx.Client(base_url=base_url, timeout=120.0) as client:
        ready = client.get("/ready")
        ready.raise_for_status()
        readiness = ready.json()

        for item in questions:
            qid = item["question_id"]
            question = item["question"]

            # Measure actual HTTP POST /ask
            t0 = perf_counter()
            resp = client.post("/ask", json={"question": question})
            latency_ms = round((perf_counter() - t0) * 1000.0, 2)
            try:
                body = resp.json()
            except Exception:
                body = {"raw_text": resp.text}

            # Optional local retrieval diagnostic (separate from HTTP call)
            retrieved_ids: list[str] = []
            gold_rank = None
            route_hint = "unknown"
            if retriever is not None:
                found = retriever.search(question)
                retrieved_ids = [c.chunk_id for c in found.evidence]
                gold = set(item["gold_evidence"])
                if gold:
                    gold_rank = next((i for i, cid in enumerate(found.ranked_ids, 1) if cid in gold), None)

            if resp.status_code == 503 and "configured Gemini" in str(body.get("detail", "")):
                route_hint = "provider_blocked_unconfigured"
            elif resp.status_code == 200:
                srcs = body.get("sources", [])
                if not srcs and is_abstention(body.get("answer", "")):
                    route_hint = "local_abstention"
                elif srcs:
                    route_hint = f"local_or_provider_{srcs[0].get('type', 'unknown')}"

            route_hint = resp.headers.get("X-DocIntel-Route", route_hint)
            calls = resp.headers.get("X-DocIntel-Provider-Calls")
            invocation_count = int(calls) if calls in {"0", "1"} else (
                0 if readiness.get("provider") == "unconfigured" else None
            )
            timings = dict(re.findall(r"([a-z_]+);dur=(\d+(?:\.\d+)?)", resp.headers.get("Server-Timing", "")))
            provider_metrics = {}
            for name in ("provider-attempts", "provider-responses", "provider-generations", "provider-schema-repairs",
                         "language-calls", "input-tokens", "output-tokens", "thought-tokens"):
                value = resp.headers.get(f"X-DocIntel-{name}")
                if value and value.isdecimal():
                    provider_metrics[name.replace("-", "_")] = int(value)
            scored = score_response(item, resp.status_code, body)
            records.append({
                "question_id": qid,
                "split": item["split"],
                "category": item["category"],
                "difficulty": item["difficulty"],
                "question": question,
                "expected_answer": item["expected_answer"],
                "expected_source": {
                    "page": item["expected_page"], "section": item["expected_section"],
                    "type": item["expected_source_type"], "label": item["expected_label"],
                } if item["expected_page"] else None,
                "additional_source_groups": item.get("additional_source_groups", []),
                "http_status": resp.status_code,
                "actual_answer": body.get("answer") if resp.status_code == 200 else None,
                "actual_sources": body.get("sources") if resp.status_code == 200 else [],
                "error_detail": None if resp.status_code == 200 else body.get("detail"),
                "retrieved_chunk_ids": retrieved_ids,
                "gold_evidence": item["gold_evidence"],
                "gold_retrieval_rank": gold_rank,
                "reasoning_route": route_hint,
                "live_gemini_invoked": bool(invocation_count) if invocation_count is not None else None,
                "provider_invocations": invocation_count,
                "provider_ms": float(timings["provider"]) if "provider" in timings else None,
                "provider_sdk_ms": float(timings["provider_sdk"]) if "provider_sdk" in timings else None,
                "provider_validation_ms": float(timings["provider_validation"]) if "provider_validation" in timings else None,
                "provider_attempt_errors": [code for code in resp.headers.get("X-DocIntel-Provider-Errors", "").split(",") if code],
                **provider_metrics,
                "latency_ms": latency_ms,
                **scored,
            })
            if invocation_count:
                limited = "provider_rate_limited" in resp.headers.get("X-DocIntel-Provider-Errors", "")
                sleep(max(provider_interval, quota_cooldown if limited else 0))

    return summarize_api(records, questions, split, dataset_sha256, readiness, retriever is not None)


def summarize_api(records: list[dict], questions: list[dict], split: str, dataset_sha256: str,
                  readiness: dict, retrieval_measured: bool) -> dict:
    latencies = [r["latency_ms"] for r in records]
    total = len(records)
    completed = [r for r in records if r["completed_http_200"]]
    provider_errors = [r for r in records if r["provider_error"]]
    supported = [r for r in records if r["category"] != "unsupported"]
    unsupported = [r for r in records if r["category"] == "unsupported"]
    calc_rows = [r for r in records if r["category"] == "calculation"]
    tree_qids = {q["question_id"] for q in questions if q.get("expected_label") == "Figure 7.1.1"}
    tree_records = [r for r in records if r["question_id"] in tree_qids]
    invocations = [r["provider_invocations"] for r in records if r["provider_invocations"] is not None]
    provider_rows = [r for r in records if r["live_gemini_invoked"]]
    attempted = [r for r in provider_rows if "provider_attempts" in r]
    provider_timing = {key: _distribution([r[key] for r in provider_rows if r.get(key) is not None])
                       for key in ("provider_ms", "provider_sdk_ms", "provider_validation_ms")}
    token_usage = {key: _distribution([r[key] for r in provider_rows if key in r])
                   for key in ("input_tokens", "output_tokens", "thought_tokens")}

    by_category = {}
    for cat in ("text", "table", "figure", "calculation", "unsupported"):
        rows = [r for r in records if r["category"] == cat]
        comp = [r for r in rows if r["completed_http_200"]]
        by_category[cat] = {
            "total": len(rows),
            "completed_http_200": len(comp),
            "provider_blocked_or_error": sum(1 for r in rows if r["provider_error"]),
            "answer_correct": sum(1 for r in rows if r["answer_correct"]),
            "answer_accuracy_overall": round(sum(1 for r in rows if r["answer_correct"]) / len(rows), 4) if rows else None,
            "answer_accuracy_on_completed": round(sum(1 for r in comp if r["answer_correct"]) / len(comp), 4) if comp else None,
            "citation_correct": sum(1 for r in rows if r["citation_correct"]),
            "citation_accuracy_overall": round(sum(1 for r in rows if r["citation_correct"]) / len(rows), 4) if rows else None,
            "citation_accuracy_on_completed": round(sum(1 for r in comp if r["citation_correct"]) / len(comp), 4) if comp else None,
        }

    # Retrieval metrics from retrieved_chunk_ids when retriever was passed
    ret_metrics = None
    if retrieval_measured:
        gold_rows = [r for r in records if r["gold_evidence"]]
        n_g = len(gold_rows)
        ret_metrics = {
            "denominator": n_g,
            "recall_at_1": round(sum(1 for r in gold_rows if r["gold_retrieval_rank"] == 1) / n_g, 4) if n_g else None,
            "recall_at_3": round(sum(1 for r in gold_rows if r["gold_retrieval_rank"] and r["gold_retrieval_rank"] <= 3) / n_g, 4) if n_g else None,
            "recall_at_6": round(sum(1 for r in gold_rows if r["gold_retrieval_rank"] and r["gold_retrieval_rank"] <= 6) / n_g, 4) if n_g else None,
            "mrr": round(sum(1.0 / r["gold_retrieval_rank"] for r in gold_rows if r["gold_retrieval_rank"]) / n_g, 4) if n_g else None,
        }

    metrics = {
        "split": split,
        "dataset_sha256": dataset_sha256,
        "readiness": readiness,
        "total_questions": total,
        "completed_http_200": len(completed),
        "request_completion_rate": round(len(completed) / total, 4) if total else None,
        "provider_error_count": len(provider_errors),
        "provider_error_rate": round(len(provider_errors) / total, 4) if total else None,
        "live_gemini_invocation_count": sum(invocations) if len(invocations) == total else None,
        "provider_latency_ms": provider_timing["provider_ms"],
        "provider_execution": {
            "instrumented_calls": len(attempted),
            "sdk_attempts": sum(r["provider_attempts"] for r in attempted),
            "sdk_responses": sum(r["provider_responses"] for r in attempted),
            "generations": sum(r.get("provider_generations", 1) for r in attempted),
            "schema_repairs": sum(r.get("provider_schema_repairs", 0) for r in attempted),
            "grounding_repairs": sum(max(0, r.get("provider_generations", 1) - 1 - r.get("provider_schema_repairs", 0))
                                     for r in attempted),
            "retries": sum(max(0, r["provider_attempts"] - r.get("provider_generations", 1)) for r in attempted),
            "accepted_http_200": sum(r["completed_http_200"] for r in provider_rows),
            "http_error_rate": round(sum(not r["completed_http_200"] for r in provider_rows) / len(provider_rows), 4)
            if provider_rows else None,
            "attempt_errors": dict(Counter(code for r in attempted for code in r["provider_attempt_errors"])),
            "sdk_latency_ms": provider_timing["provider_sdk_ms"],
            "draft_validation_latency_ms": provider_timing["provider_validation_ms"],
            **token_usage,
        },
        "overall_answer_correct": sum(1 for r in records if r["answer_correct"]),
        "overall_answer_accuracy": round(sum(1 for r in records if r["answer_correct"]) / total, 4) if total else None,
        "completed_answer_accuracy": round(sum(1 for r in completed if r["answer_correct"]) / len(completed), 4) if completed else None,
        "overall_citation_correct": sum(1 for r in records if r["citation_correct"]),
        "overall_citation_accuracy": round(sum(1 for r in records if r["citation_correct"]) / total, 4) if total else None,
        "completed_citation_accuracy": round(sum(1 for r in completed if r["citation_correct"]) / len(completed), 4) if completed else None,
        "mathematical_accuracy": {
            "correct": sum(1 for r in calc_rows if r["answer_correct"]),
            "denominator": len(calc_rows),
            "rate": round(sum(1 for r in calc_rows if r["answer_correct"]) / len(calc_rows), 4) if calc_rows else None,
        },
        "decision_tree_accuracy": {
            "correct": sum(1 for r in tree_records if r["answer_correct"]),
            "denominator": len(tree_records),
            "rate": round(sum(1 for r in tree_records if r["answer_correct"]) / len(tree_records), 4) if tree_records else None,
        },
        "unsupported_abstention": {
            "correct": sum(1 for r in unsupported if r["abstention_correct"]),
            "denominator": len(unsupported),
            "rate": round(sum(1 for r in unsupported if r["abstention_correct"]) / len(unsupported), 4) if unsupported else None,
        },
        "false_abstention": {
            "count": sum(1 for r in supported if r["false_abstention"]),
            "denominator": len(supported),
            "rate": round(sum(1 for r in supported if r["false_abstention"]) / len(supported), 4) if supported else None,
        },
        "unsupported_claim_rate": {
            "count": sum(1 for r in completed if r["unsupported_claim_detected"]),
            "denominator": len(completed),
            "rate": round(sum(1 for r in completed if r["unsupported_claim_detected"]) / len(completed), 4) if completed else None,
        },
        "api_schema_compliance_on_200": round(sum(1 for r in completed if r["schema_valid"]) / len(completed), 4) if completed else None,
        "latency_ms": _distribution(latencies),
        "local_latency_ms": _distribution([r["latency_ms"] for r in completed if r["live_gemini_invoked"] is False]),
        "retrieval_metrics": ret_metrics,
        "by_category": by_category,
    }
    failures = [r for r in records if not r["answer_correct"] or not r["citation_correct"]]
    return {"metrics": metrics, "records": records, "failures": failures}


def compare_runs(baseline_path: Path, improved_path: Path) -> dict:
    base = json.loads(baseline_path.read_text(encoding="utf-8"))
    imp = json.loads(improved_path.read_text(encoding="utf-8"))
    b_map = {r["question_id"]: r for r in base["records"]}
    i_map = {r["question_id"]: r for r in imp["records"]}
    changes = []
    for qid, brow in b_map.items():
        irow = i_map[qid]
        if (brow["answer_correct"], brow["citation_correct"], brow["http_status"]) != (
            irow["answer_correct"], irow["citation_correct"], irow["http_status"]
        ):
            changes.append({
                "question_id": qid,
                "category": brow["category"],
                "question": brow["question"],
                "before": {
                    "http": brow["http_status"], "answer_correct": brow["answer_correct"],
                    "citation_correct": brow["citation_correct"], "answer": brow["actual_answer"] or brow["error_detail"],
                },
                "after": {
                    "http": irow["http_status"], "answer_correct": irow["answer_correct"],
                    "citation_correct": irow["citation_correct"], "answer": irow["actual_answer"] or irow["error_detail"],
                },
            })
    return {
        "baseline_metrics": base["metrics"],
        "improved_metrics": imp["metrics"],
        "changed_questions": changes,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["retrieval", "ablation", "tune", "api", "compare", "probe-gemini"], required=True)
    parser.add_argument("--split", choices=["dev", "heldout", *RELEASE_SPLITS, "release"], default="dev")
    parser.add_argument("--base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--failures-output", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--improved", type=Path)
    parser.add_argument("--question-ids", nargs="+", help="Run specific benchmark IDs with API mode.")
    parser.add_argument("--prioritize-ids", nargs="+", default=[], help="Run these IDs first in API mode.")
    parser.add_argument("--provider-interval", type=float, default=0.0, help="Seconds between provider requests.")
    parser.add_argument("--quota-cooldown", type=float, default=0.0, help="Seconds to wait after a provider rate limit.")
    args = parser.parse_args()
    if args.provider_interval < 0 or args.quota_cooldown < 0:
        parser.error("Provider pacing values must be nonnegative.")

    if args.mode == "probe-gemini":
        from evaluation.phase03_diagnostics import main as diag_main
        import sys
        sys.argv = ["phase03_diagnostics", "--probe-gemini"]
        return diag_main()

    if args.mode == "compare":
        if not args.baseline or not args.improved:
            raise SystemExit("--baseline and --improved are required for compare mode")
        result = compare_runs(args.baseline, args.improved)
    else:
        suites = {}
        if args.split == "release":
            if args.mode != "api":
                parser.error("--split release requires API mode.")
            suites = {name: load_questions(name) for name in RELEASE_SPLITS}
            questions = [item for rows, _ in suites.values() for item in rows]
            dataset_sha = sha256("".join(digest for _, digest in suites.values()).encode("ascii")).hexdigest()
        else:
            questions, dataset_sha = load_questions(args.split)
        if args.question_ids:
            requested = set(args.question_ids)
            if args.mode != "api" or not requested.issubset({q["question_id"] for q in questions}):
                parser.error("--question-ids requires API mode and IDs present in the selected split.")
            questions = [item for item in questions if item["question_id"] in requested]
        if args.prioritize_ids:
            priority = {qid: index for index, qid in enumerate(args.prioritize_ids)}
            if args.mode != "api" or not priority.keys() <= {q["question_id"] for q in questions}:
                parser.error("--prioritize-ids requires API mode and IDs present in the selected run.")
            questions.sort(key=lambda question: priority.get(question["question_id"], len(priority)))
        if args.mode == "ablation":
            retriever = build_retriever()
            result = {"split": args.split, "dataset_sha256": dataset_sha, **run_ablation(retriever, questions)}
        elif args.mode == "tune":
            if args.split != "dev":
                raise SystemExit("Tuning is strictly restricted to --split dev to prevent held-out leakage.")
            retriever = build_retriever()
            result = {"dataset_sha256": dataset_sha, **run_tuning_sweep(retriever, questions)}
        elif args.mode == "retrieval":
            retriever = build_retriever()
            result = {
                "split": args.split, "dataset_sha256": dataset_sha,
                **evaluate_retrieval_strategy(retriever, questions, "hybrid_full_parent"),
            }
        else:  # api
            retriever = build_retriever()
            result = run_api_evaluation(args.base_url, questions, args.split, dataset_sha, retriever=retriever,
                                        provider_interval=args.provider_interval, quota_cooldown=args.quota_cooldown)
            if suites:
                per_suite = {}
                for name, (suite_questions, digest) in suites.items():
                    ids = {q["question_id"] for q in suite_questions}
                    records = [record for record in result["records"] if record["question_id"] in ids]
                    per_suite[name] = summarize_api(
                        records, suite_questions, name, digest, result["metrics"]["readiness"], True,
                    )["metrics"]
                result["metrics"]["suites"] = per_suite
            if args.failures_output:
                args.failures_output.parent.mkdir(parents=True, exist_ok=True)
                args.failures_output.write_text(
                    json.dumps(result["failures"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                )

    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    summary_view = result.get("metrics") or result.get("summary") or result.get("runs") or result
    print(json.dumps(summary_view, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
