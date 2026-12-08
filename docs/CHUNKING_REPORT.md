# Structure-Aware Semantic Chunking Report (Phase 02)

Reproducible report for the Phase 02 knowledge corpus generated from Phase 01 snapshot `7a4021f0172eb239` and curated multimodal assets in `data/verified/`.

- **Canonical Phase 02 Run ID:** `289bab1e0d429903`
- **Local Artifact Directory:** `data/chunks/phase02/289bab1e0d429903/`
- **Token-Counting Method:** `deterministic_subword_estimate_v1` (regex word/number/punctuation tokenization plus a subword surcharge `floor((len - 5) / 6)` for alphabetic words longer than 8 characters, approximating BGE WordPiece counts without downloading heavyweight models in Phase 02).
- **Planned BGE Safe Token Budget:** `450` estimated tokens (leaving >= 62 tokens of margin under BGE's 512 WordPiece input ceiling for instruction prefixes and tokenizer variance; exact tokenizer length checks will be executed in Phase 03).

## 1. Chunking Strategy & Overlap Rationale

| Content Category | Policy | Target / Budget | Overlap | Atomic Parent Preserved? |
| --- | --- | --- | --- | --- |
| Ordinary prose & definitions (`text`) | Section-scoped packing along natural paragraph, definition, key-idea, and callout boundaries; standalone headings folded into section context headers. | 250–380 est. tokens (hard cap 430) | ~40–60 tokens (trailing complete sentence(s) **within the same section only**; disabled across section boundaries and exercises) | Definitions, chapter summaries, and checklists kept whole |
| Worked examples (`worked_example`) | Dedicated indivisible chunk per boxed example (10/10). | Natural length (79–138 est. tokens) | None | Yes (10 / 10) |
| Tables (`table` + `table_rows`) | Complete atomic parent table preserving raw Phase 01 structure + normalized searchable Markdown & row-column facts. Tables > 300 est. tokens also emit linked 3-row `table_rows` child slices carrying full headers. | Parent natural; children <= 271 est. tokens | None (headers repeated in every child) | Yes (15 / 15) |
| Figures (`figure` + `figure_facts`) | Complete atomic parent figure combining caption, verified visual description, labels, axes, curves, visible numbers, visual-only facts, and ambiguities. Figures > 420 est. tokens or with decision trees emit a linked `figure_facts` child chunk. | Parent natural (476–870); children 185–430 est. tokens | None | Yes (18 / 18) |
| Formulas (`formula`) | Dedicated atomic parent chunk combining printed expression, normalized expression, variable definitions, required inputs, units, restrictions, and anchor source context. | Natural length (129–287 est. tokens) | None | Yes (29 / 29) |
| Navigation furniture (`Contents`, pp. 3–4) | Explicitly excluded from searchable chunks (`excluded_records`) to eliminate dot-leader noise and printed-vs-PDF page confusion. | — | — | Original Phase 01 records retained untouched |

## 2. Corpus Statistics (Verified Run `289bab1e0d429903`)

### Counts & Token Lengths by Content Type

| Content Type | Chunks | Min Tokens | Median Tokens | Mean Tokens | Max Tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| `figure` (atomic parent) | 18 | 476 | 646.0 | 659.33 | 870 |
| `figure_facts` (linked child) | 18 | 185 | 252.0 | 264.00 | 430 |
| `formula` (atomic parent) | 29 | 129 | 233.0 | 214.97 | 287 |
| `table` (atomic parent) | 15 | 148 | 286.0 | 285.93 | 518 |
| `table_rows` (linked child) | 9 | 133 | 223.0 | 214.56 | 271 |
| `text` (prose, summaries, checklist, exercises) | 77 | 43 | 183.0 | 195.38 | 405 |
| `worked_example` (atomic parent) | 10 | 79 | 119.5 | 113.60 | 138 |
| **Overall** | **176** | **43** | **227.5** | **257.12** | **870** |

### Token-Length Distribution

| Estimated Token Bucket | Chunk Count |
| --- | ---: |
| `<= 100` | 28 (Cover, chapter intros, 9 chapter summaries, exercises, short section 5.5) |
| `101–200` | 45 |
| `201–300` | 58 |
| `301–400` | 24 |
| `401–450` | 2 |
| `> 450` | 19 (all 18 full `figure` atomic parents + `Table A.1.1` atomic parent — every one has compact linked child chunks `<= 430` tokens) |

### Quality, Coverage & Integrity Metrics

| Metric | Verified Value |
| --- | --- |
| Total chunks | 176 (`82` atomic parents, `27` linked children, `67` semantic chunks) |
| Indexed physical PDF pages | 46 / 48 (pages 3–4 are `Contents`-only excluded pages) |
| Source record coverage | 405 covered + 11 explicitly excluded = **416 / 416** (`0` uncovered) |
| Duplicate chunks (by SHA-256 fingerprint) | **0** |
| Missing required metadata count | **0** |
| Unverified chunks | **0** |
| Cross-page chunks | **23** (all contributing physical PDF pages stored in `pages[]`) |
| Exact-label lookup entries | **129** (all 15 tables, 18 figures, 4 numbered equations, 29 formula names, 49 definitions, 10 worked examples) |
| Evidence relationships | **163** (`definition_in_section`: 49, `formula_grounded_in`: 29, `figure_explained_by`: 27, `parent_child`: 27, `table_explained_by`: 20, `formula_applied_in`: 11) |
| Diagnostic evidence checks (4 official task examples) | **4 / 4 PASSED** |

## 3. Embedding Truncation Risk Flags for Phase 03

Nineteen `atomic_parent` chunks exceed the 450-token BGE safe budget:

- **18 `figure` atomic parents** (`476`–`870` est. tokens): Every single one has a linked `figure_facts` child chunk (`185`–`430` est. tokens, all `<= 450`).
- **1 `table` atomic parent (`Table A.1.1`, `518` est. tokens):** Has 3 header-preserving `table_rows` linked child chunks (`251`, `231`, `199` est. tokens, all `<= 450`).

**Recommended Phase 03 Parent-Document Indexing Rule:**
1. Embed all **157 chunks** with `embedding_truncation_risk == False` (which includes all `text`, `worked_example`, `formula`, 14/15 `table` parents, all 9 `table_rows` children, and all 18 `figure_facts` children) into FAISS with zero truncation risk.
2. Index all **176 chunks** (including full `figure` and `Table A.1.1` atomic parents) into BM25 lexical search (no 512-token cutoff).
3. When a `linked_child` (`table_rows` or `figure_facts`) is retrieved, resolve its `parent_chunk_id` to supply the full atomic parent record as grounded LLM context.
