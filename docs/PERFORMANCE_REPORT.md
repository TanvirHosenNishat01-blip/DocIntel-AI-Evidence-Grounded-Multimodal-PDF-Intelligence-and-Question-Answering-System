# DocIntel AI performance report

## Phase 05.2 · Live provider and warm local HTTP

The same 11 Gemini-routed questions ran first in the baseline and release checks. Both used `gemini-3.5-flash-lite`, one pooled SDK client per server process, 20-second SDK timeout, up to one application retry, complete retrieved evidence, and a 1,200-token output cap. The final prompt removes JSON spacing and clarifies evidence use based on observed draft rejections. [Provider baseline](../evaluation/results/phase05_2_provider_baseline.json) · [Final run](../evaluation/results/phase05_2_release.json)

| Measurement | Samples | Min | Median | p95 | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| Provider lifecycle, Phase 05.1 prompt | 11 | 1,054.67 ms | 2,222.06 ms | 9,535.59 ms | 14,409.07 ms |
| Provider lifecycle, release | 11 | 1,129.27 ms | 2,193.20 ms | 14,455.04 ms | 20,287.31 ms |
| SDK calls including retries, release | 11 | 1,125.27 ms | 2,172.90 ms | 14,326.28 ms | 20,033.44 ms |
| Local draft parsing and validation, release | 11 | 0.05 ms | 0.08 ms | 0.23 ms | 0.28 ms |
| Warm HTTP without Gemini, release | 65 | 51.38 ms | 66.73 ms | 113.06 ms | 122.65 ms |

| Token usage across release drafts | Samples | Min | Median | p95 | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| Input | 11 | 1,805 | 2,052 | 2,480 | 2,500 |
| Output | 11 | 12 | 150 | 325 | 356 |

Thought-token telemetry was absent. In the baseline, median input was 2,114 tokens and median output was 155 tokens. Accepted provider responses improved from 7/11 to 11/11. The baseline made 11 SDK attempts with no retries. The release made 12 attempts with one timeout, one retry, and zero terminal HTTP failures. The median moved by about 29 ms, while the tail grew. These sample sizes and changing provider conditions provide insufficient evidence for a general speedup.

Three independent connections to the Gemini host measured **212–340 ms** for DNS, TCP connection, and TLS handshake combined. Those samples estimate fresh connection setup. SDK timing includes network transfer, provider queueing and generation, SDK parsing, and any retried attempt. The service lacks provider-side queue, initialization and generation breakdowns. Separately measured local BGE initialization took **19.97 s** and index verification/load took **149.97 ms**. `/ready` warms the local app before benchmark timing starts.

The local SDK version was `google-genai 3.8.0`. The adapter passes `20,000` milliseconds to `HttpOptions`, and the installed SDK converts it to seconds for transport and sets the server timeout header. SDK retry options cap the SDK at one attempt. The application applies a 250 ms backoff before its sole retry. The timeout is applied at the SDK/transport level, so total request time can include connection stages, retry and backoff. In the release run, `DEV-TXT-06` timed out once and succeeded after **20,287.31 ms** of provider lifecycle time. A separate live experiment used `llm_timeout_seconds=0.05` and returned HTTP 504 after two SDK timeouts in **826.50 ms** of provider lifecycle time. This demonstrates why a successful call can exceed 20 seconds. The cause of the applicant's **20,818.3 ms** sample cannot be assigned without that sample's attempt data. [Google Gen AI SDK](https://googleapis.github.io/python-genai/genai.html)

## Archived Phase 04 measurements

**Host Environment:** Windows 11, CPython `3.13.15` AMD64, local CPU (`BAAI/bge-small-en-v1.5`), persistent NumPy exact-search backend (`157` × `384` float32 vectors).  
**Structured Data Artifact:** `evaluation/results/performance_profile.json`

---

## 1. Cold Startup vs. Warm Query Latency

| Stage | Phase 03 Reference | Phase 04 Measured | Measurement Method |
| --- | ---: | ---: | --- |
| Cold BGE model initialization (local cache) | `3,802.0 ms` | `31,134.69 ms` (`verify`) / `27,794.98 ms` (`--profile-local`) | `app.retrieval.vector_store verify` & `phase03_diagnostics --profile-local` |
| Vector index verification & load (157 × 384) | `75.7 ms` | `113.93 ms` | `app.retrieval.vector_store verify` |
| Warm query embedding (`n=30`) | `23.1 ms` median | `37.10 ms` median (`46.75 ms` max) | `evaluation.phase03_diagnostics --profile-local` |
| Exact NumPy semantic search (`n=30`) | `0.21 ms` median | `0.28 ms` median (`0.45 ms` max) | `evaluation.phase03_diagnostics --profile-local` |
| BM25 lexical search over 176 chunks (`n=30`) | `0.65 ms` median | `1.05 ms` median (`2.03 ms` max) | `evaluation.phase03_diagnostics --profile-local` |
| Total hybrid retrieval (`n=30`) | `24.4 ms` median | `38.91 ms` median (`48.60 ms` max) | `evaluation.phase03_diagnostics --profile-local` |
| Deterministic calculation (`n=6`) | `0.14 ms` median | `0.31 ms` median (`2.45 ms` max) | `evaluation.phase03_diagnostics --profile-local` |

---

## 2. End-to-End Live HTTP `POST /ask` Latency

Measured via `httpx.Client` against a live local Uvicorn server (`http://127.0.0.1:8765/ask`):

| Evaluation Run | Samples | p50 Latency | p95 Latency | Max Latency |
| --- | ---: | ---: | ---: | ---: |
| Baseline Dev (`baseline_dev_api.json`) | 30 | `68.98 ms` | `88.56 ms` | `118.75 ms` |
| Improved Dev (`improved_dev_api.json`) | 30 | `49.41 ms` | `62.36 ms` | `83.16 ms` |
| Frozen Held-Out (`heldout_api.json`) | 20 | `79.08 ms` | `120.19 ms` | `123.07 ms` |
| Live Gemini Synthesis Latency | — | **BLOCKED** | **BLOCKED** | **BLOCKED** |

---

## 3. Bottleneck Analysis

1. **Startup bottleneck (~28–31 s):** Almost 99.6% of cold initialization time is PyTorch/Transformers loading `BAAI/bge-small-en-v1.5` weights on CPU under Windows disk/AV scanning; loading and SHA-256-verifying the `241 KB` vector index takes only `113.9 ms`. Because `app/main.py` lazy-loads the engine on first `/ready` or `/ask`, `/health` responds immediately while `/ready` should be used as the startup readiness probe before routing traffic.
2. **Per-query bottleneck (~37 ms):** Warm query embedding accounts for ~95% of local retrieval time (`37.1 ms` of `38.9 ms`), whereas NumPy exact inner-product search (`0.28 ms`), BM25 (`1.05 ms`), and deterministic math (`0.31 ms`) are sub-2 ms.
3. **End-to-end budget:** Warm local HTTP responses complete in **~49–79 ms p50** (`<= 123 ms` max), leaving ample headroom for network LLM calls when Gemini is configured.

The final 50-case local HTTP regression measured p50 **47.720 ms**, p95 **85.828 ms**, and maximum **102.14 ms** after the server became ready. The 50-sample denominator includes four provider-unconfigured HTTP 503 requests. Separate clean-checkout verification measured **12.06 s** to initialize cached BGE and **59.89 ms** to validate and load the NumPy index. Fresh model setup including download was **58.04 s** and construction was **22.88 s**. No live LLM durations were available. See [the final regression](../evaluation/results/phase05_regression.json).
