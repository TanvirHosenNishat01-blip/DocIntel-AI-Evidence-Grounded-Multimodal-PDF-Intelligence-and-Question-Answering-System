# DocIntel AI — Retrieval Evaluation and Ablation Report (Phase 04)

This report presents the independent vector store audit, 5-strategy retrieval ablation study, controlled development-set parameter sweep, and frozen held-out retrieval verification.

---

## 1. Vector Store Verification (NumPy Exact Search vs. Native FAISS)

Audited via `app.retrieval.vector_store verify` and direct float32 NumPy validation:

- **Format:** `flat-ip-f32-v1`
- **Active Backend on Host:** `numpy` (`NumpyFlatIP`: exact deterministic float32 inner-product search `query @ vectors.T`)
- **Native FAISS Status:** Blocked on this Windows 11 host by Windows Application Control (AppLocker/WDAC) DLL policy. `tests/test_phase03_rag.py::test_native_faiss_roundtrip_when_available` skips cleanly; native FAISS support remains intact for permitted Linux/Docker/Windows hosts via `VECTOR_BACKEND=faiss`.
- **Corpus Integrity:** `176` total chunks (`157` embedded vectors × `384` dims; `19` oversized atomic parents covered via linked retrieval children).
- **Tokenization Safety:** Real `BAAI/bge-small-en-v1.5` tokenizer limit = `512` tokens; longest embedded input = `473` tokens (`0` truncated inputs).
- **Numerical Integrity:** All `157 × 384` entries are finite; L2 norms lie in `[0.99999988, 1.00000012]`; manifest SHA-256 (`vector_sha256: a080beeb517d72b0fffd04e136bf3f710b9c1c3aa3eed388b9f6d58c37f79345`) verified byte-for-byte.
- **Scale & Practical Justification:** At `157` vectors (`~241 KB`), NumPy exact inner product executes in **`0.279 ms` median** (`0.451 ms` max) and yields mathematically identical top-K rankings to `faiss.IndexFlatIP` without risking host security bypasses.

---

## 2. Five-Strategy Retrieval Ablation (Development Split, `n=24` Supported Questions)

Source artifact: `evaluation/results/retrieval_ablation_dev.json`  
Evaluated on the 24 supported dev questions (`6` each of `text`, `table`, `figure`, `calculation`).

| Strategy | Direct Parent R@1 | Direct Parent R@3 | Direct Parent R@6 | Direct Parent MRR | Parent Recovery@6 | Latency p50 | Latency p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1. `dense_only` (BGE vector search) | `0.4583` | `0.5833` | `0.6250` | `0.5289` | `0.9167` | `57.73 ms` | `97.02 ms` |
| 2. `bm25_only` (BM25 lexical search) | `0.2917` | `0.7917` | `0.9583` | `0.5678` | `1.0000` | `1.27 ms` | `2.46 ms` |
| 3. `hybrid_rrf` (Dense + BM25 RRF) | `0.5000` | `0.5833` | `0.7500` | `0.5971` | `1.0000` | `53.60 ms` | `84.88 ms` |
| 4. `hybrid_exact_label` (+ exact labels) | `0.7500` | `0.8333` | `0.9583` | `0.8156` | `1.0000` | `56.13 ms` | `86.44 ms` |
| 5. `hybrid_full_parent` (+ parent expansion & related) | **`0.8333`** | **`0.9167`** | **`1.0000`** | **`0.8889`** | **`1.0000`** | `54.64 ms` | `84.45 ms` |

### Key Ablation Insights

1. **Dense-only misses exact table/figure/formula parents (`R@6 = 0.6250`)** because oversized atomic parents (all 18 figures and `Table A.1.1`) are intentionally embedded via their compact children; without parent collapse, dense search returns child chunks rather than complete parents.
2. **BM25-only achieves strong `R@6 = 0.9583` but poor `R@1 = 0.2917`**, ranking boilerplate or exercise sections ahead of primary definitions/tables.
3. **Exact-label lookup (`Table X.Y.Z`, `Figure X.Y.Z`, `Equation X.Y.Z`, `Section X.Y`) produces the single largest rank-1 jump** (`R@1`: `0.5000 -> 0.7500`, `MRR`: `0.5971 -> 0.8156`).
4. **Parent expansion + deduplication + bounded related-evidence lookup delivers `1.0000` Recall@6 and `0.8889` MRR** with virtually zero latency overhead over `dense_only` (`54.64 ms` vs `57.73 ms`, dominated by CPU query embedding).

---

## 3. Controlled Development-Set Parameter Tuning Sweep

Source artifact: `evaluation/results/retrieval_tuning_dev.json`  
Seven controlled configurations were evaluated strictly on `evaluation/dev_questions.json` (`n=24` supported questions):

| Configuration | `sem_k` | `lex_k` | `rrf_k` | `top_k` | `related` | R@1 | R@3 | R@K | MRR | p50 (ms) |
| --- | ---: | ---: | ---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: |
| `baseline_15_15_rrf60_k6_rel1` | 15 | 15 | 60 | 6 | Yes | `0.8333` | `0.9167` | `1.0000` | `0.8889` | `66.15` |
| `no_related_15_15_rrf60_k6` | 15 | 15 | 60 | 6 | No | `0.8333` | `0.9167` | `1.0000` | `0.8889` | `67.15` |
| `narrow_10_10_rrf60_k6_rel1` | 10 | 10 | 60 | 6 | Yes | `0.8333` | `0.9167` | `1.0000` | `0.8889` | `67.50` |
| `wide_25_25_rrf60_k6_rel1` | 25 | 25 | 60 | 6 | Yes | `0.8333` | `0.9167` | `1.0000` | `0.8889` | `65.94` |
| `rrf30_15_15_k6_rel1` | 15 | 15 | 30 | 6 | Yes | `0.8333` | `0.9167` | `1.0000` | `0.8889` | `64.59` |
| `compact_top4_15_15_rrf60` | 15 | 15 | 60 | 4 | Yes | `0.8333` | `0.9167` | `1.0000` | `0.8889` | `65.95` |
| `expanded_top8_15_15_rrf60` | 15 | 15 | 60 | 8 | Yes | `0.8333` | `0.9167` | `1.0000` | `0.8889` | `67.97` |

**Decision:** Retain the Phase 03 production settings (`semantic_candidates=15`, `lexical_candidates=15`, `RRF_K=60`, `retrieval_top_k=6`, bounded `related[:1]`). Widening candidate pools or increasing `top_k` to `8` yielded zero accuracy gain while adding unnecessary prompt-context bloat; shrinking `top_k` to `4` risked cutting off multi-source or cross-reference questions.

---

## 4. Frozen Held-Out Retrieval Verification (`n=16` Supported Questions)

Source artifact: `evaluation/results/heldout_retrieval.json`  
Evaluated once after freezing the implementation:

- **Direct Parent Recall@1:** **`0.8750`** (`14 / 16`)
- **Direct Parent Recall@3:** **`1.0000`** (`16 / 16`)
- **Direct Parent Recall@6:** **`1.0000`** (`16 / 16`)
- **Direct Parent MRR:** **`0.9375`**
- **Parent Evidence Recovery@6:** **`1.0000`** (`16 / 16`)
- **Latency p50 / p95:** `49.08 ms / 86.72 ms`

The 2 held-out questions ranked at #2 (both recovered inside top 3):
- `HO-TXT-01` (underfitting/overfitting definition): ranked #2 behind `Section 5.5 Diagnosing Problems`.
- `HO-CAL-02` (Manhattan distance calculation): ranked #2 behind `formula:euclidean-distance` (and still routed cleanly to `manhattan-distance` via `match_calculation`).
