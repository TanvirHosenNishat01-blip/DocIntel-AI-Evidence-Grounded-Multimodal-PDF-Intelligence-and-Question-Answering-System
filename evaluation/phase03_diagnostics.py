"""Small Phase 03 HTTP diagnostics. Questions and checks are never indexed."""
import argparse
import json
from pathlib import Path
from statistics import median
from time import perf_counter

import httpx

UNKNOWN = "I don't know. The answer is not available in the provided book."
CASES = [
    ("official-scaling", "Which algorithms are slow to scale to big data?",
     ("k-nearest neighbours", "kernel svm"), ("table", 47, "Table A.1.1")),
    ("official-loan", "Loan tree: income above 40k, debt ratio 0.5. Approve?",
     ("reject", "0.45"), ("figure", 33, "Figure 7.1.1")),
    ("official-house", "House-price model: 70 m², 5 years old. Price?",
     ("179,500",), ("formula", 16, "")),
    ("official-ridge", "Does ridge regression set weights to exactly zero?",
     ("no", "lasso"), ("table", 18, "Table 3.5.1")),
    ("text-definition", "What is data leakage?",
     ("training",), ("text", 24, "")),
    ("text-synthesis", "What is data leakage in model evaluation?",
     ("train",), ("text", 24, "")),
    ("table", "In Table 3.5.1, what is the penalty on weights for Lasso?",
     ("sum of absolute values",), ("table", 18, "Table 3.5.1")),
    ("figure", "What is the exact sweet spot coordinate in Figure 3.4.1?",
     ("not established", "overlap"), ("figure", 18, "Figure 3.4.1")),
    ("calculation", "Calculate Euclidean distance between (1, 2) and (4, 6).",
     ("result = 5",), ("formula", 30, "")),
    ("changed-loan", "Using Figure 7.1.1, income is 40k and they have no guarantor. Approve?",
     ("reject", "no guarantor"), ("figure", 33, "Figure 7.1.1")),
    ("unsupported", "Who discovered penicillin?", (UNKNOWN,), None),
]


def run(client):
    results = []
    for name, question, expected, source in CASES:
        start = perf_counter()
        response = client.post("/ask", json={"question": question})
        elapsed = round((perf_counter() - start) * 1000, 2)
        body = response.json()
        actual_sources = {(c["type"], c["page"], c["label"]) for c in body.get("sources", [])}
        answer = body.get("answer", "")
        passed = response.status_code == 200 and all(text.lower() in answer.lower() for text in expected)
        passed &= (source in actual_sources if source else not actual_sources)
        results.append({
            "case": name, "question": question, "http": response.status_code,
            "latency_ms": elapsed, "status": "pass" if passed else (
                "blocked" if response.status_code in {503, 504} else "fail"
            ), "expected_terms": expected, "expected_source": source, "response": body,
        })
    return results


def profile_local():
    from app.config import Settings
    from app.main import load_service

    started = perf_counter()
    engine = load_service(Settings(_env_file=None, gemini_api_key="", gemini_model=""))
    initialization = (perf_counter() - started) * 1000
    cases = [question for name, question, _, _ in CASES if name != "text-synthesis"]
    engine.ask(cases[0])
    timings = {}
    for _ in range(3):
        for question in cases:
            profile = {}
            engine.ask(question, profile)
            for operation, duration in profile.items():
                if isinstance(duration, float):
                    timings.setdefault(operation, []).append(duration)
    return {
        "initialization_ms": round(initialization, 2),
        "backend": engine.retriever.store.manifest["backend"],
        "timings": {name: {"n": len(values), "median_ms": round(median(values), 3),
                           "max_ms": round(max(values), 3)} for name, values in timings.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--profile-local", action="store_true")
    mode.add_argument("--probe-gemini", action="store_true")
    args = parser.parse_args()
    if args.probe_gemini:
        from app.config import Settings
        from app.reasoning.llm_provider import GeminiProvider, ProviderFailure
        try:
            provider = GeminiProvider(Settings())
            started = perf_counter()
            probe = provider.generate('{"question":"What is the source answer?", "evidence":[]}')
            if probe.status != "insufficient" or probe.answer or probe.support or probe.calculation or probe.missing_information:
                raise ProviderFailure("invalid_probe_response")
        except ProviderFailure as error:
            print(json.dumps({"provider_probe": error.kind}))
            return 1
        results = {"provider_probe": "passed", "latency_ms": round((perf_counter() - started) * 1000, 2)}
    elif args.profile_local:
        results = profile_local()
    else:
        with httpx.Client(base_url=args.base_url, timeout=120) as client:
            ready = client.get("/ready")
            ready.raise_for_status()
            results = {"readiness": ready.json(), "cases": run(client)}
    rendered = json.dumps(results, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(exist_ok=True, parents=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 1 if any(item["status"] == "fail" for item in results.get("cases", [])) else 0


if __name__ == "__main__":
    raise SystemExit(main())
