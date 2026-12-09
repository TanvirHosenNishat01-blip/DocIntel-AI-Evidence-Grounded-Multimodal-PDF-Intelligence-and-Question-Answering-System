# DocIntel AI architecture

```mermaid
flowchart TB
    PDF["Verified reference PDF"] --> Extract["PyMuPDF text, vector crops, formulas<br/>pdfplumber structured table cells"]
    Assets["Audited table corrections<br/>Figure descriptions and decision tree"] --> Chunk["Structure-aware corpus and labels"]
    Extract --> Chunk
    Chunk --> Dense["CPU BGE → checked NumPy float32 vectors"]
    Chunk --> Sparse["BM25 and exact labels"]
    Browser["Chat UI / POST /ask"] --> Query["Query understanding<br/>(book abbreviations & overview intents)"]
    Query --> Fuse["Rank fusion and parent recovery"]
    Dense --> Fuse
    Sparse --> Fuse
    Fuse --> Local["Tables, definitions, figures,<br/>Python formulas and decision tree"]
    Fuse --> Gemini["Gemini evidence synthesis"]
    Gemini --> Guard["Structured draft, quotation,<br/>calculation and citation validation"]
    Guard -->|Validated literal inputs| Local
    Guard -->|One bounded grounding repair| Gemini
    Guard --> API["FastAPI answer + sources"]
    Local --> API
    API --> Browser
    Browser --> Evidence["Separate evidence preview API"]
    Chunk --> Evidence
```

## Ingestion and retrieval

Only the 48-page **Machine Learning Essentials** PDF enters extraction. Its expected SHA-256, Phase 01 and Phase 02 manifests, and audited JSON assets establish provenance. Physical pages and printed folios are tracked separately. PyMuPDF extracts layout-aware text and renders vector figures. pdfplumber plus audited geometry reconstructs tables without flattening their cells. Figure descriptions and the loan decision tree are tracked offline. The reviewed descriptions support retrieval without a vision API at query time.

Phase 02 organizes 416 source records into 176 chunks while keeping tables, formulas, figures, and worked examples intact. Contents navigation is explicitly excluded. Parent-child retrieval keeps smaller representations searchable without losing the original evidence. The build uses the actual BGE tokenizer rather than estimated lengths. This snapshot has 157 normalized 384-dimensional vectors, with a 473-token maximum input against a 512-token effective limit.

NumPy computes exact inner products on normalized vectors, equivalent to cosine similarity. With this corpus size, exact search is simple and preserves rankings without a native dependency on the verified Windows host. The manifest binds vector bytes to the corpus, model revision, tokenizer settings and chunk mapping. FAISS is optional. BM25 covers all chunks, including full parents. Reciprocal rank fusion combines ranks rather than incompatible raw scores, and exact labels handle stable figure, table, section and equation identifiers. The retrieval budget keeps essential atomic evidence complete.

## Answers and evidence

The final experimental request path distinguishes stateless clarification from evidence-based abstention before language-model work. In the localization stage it can present vetted table labels and values directly, verify Bengali prose coverage, and retry a transient language call once within the existing shared budget. The verified English answer and canonical citations remain the basis for localized responses. [Final release audit](docs/FINAL_MULTILINGUAL_RELEASE_REPORT.md)

The final experimental adapter uses a shared HTTP request budget, sanitized schema validation evidence, and one scoped corrective generation for recoverable malformed synthesis. The language stages share a bounded cache of accepted outputs and protect scientific qualifications before translating. The deterministic renderer formats the validated formula or decision trace, and citations remain backend-owned. [Multilingual improvement](docs/MULTILINGUAL_IMPROVEMENT_REPORT.md)

On the experimental branch, a language layer sits before retrieval and after verified answering. The first stage prepares an English query through book vocabulary, grammar patterns and optional schema-checked Gemini normalization. The second stage renders Bengali around deterministic arithmetic or uses bounded translation and an equivalence check. The existing English grounding stage and citation assembly run before localization. [Multilingual support](docs/MULTILINGUAL_SUPPORT.md)

The local math parser runs first. A Gemini calculation plan can select an offered audited formula or one of seven registered book-derived operations. Every required role must bind to an unambiguous literal passage in the question. Python checks evidence identity, input roles, overlap, units and domains before computing. Gemini can make one corrective generation after a grounding rejection using the same evidence and a safe validation message. HTTP headers distinguish corrective generations from transport retries. [Phase 05.5 verification](docs/PHASE_05_5_FINAL_RELEASE_REPORT.md)

Phase 05.4 audits a retrieved book rule before running new deterministic deductions. Confusion counts, neighbour targets, fully connected layer sizes, and one-dimensional clustering inputs are validated in Python. Related chapter or topic evidence can occupy a slot in the existing fused ranking. The evidence budget and complete-parent policy still apply. Chapter numbers count as source metadata only when the already validated quotes come from those chapters. [Reasoning changes](docs/REASONING_IMPROVEMENT_REPORT.md) · [Grounding analysis](docs/GROUNDING_REJECTION_ANALYSIS.md)

Deterministic routes answer structured lookups, book and chapter overviews from the Preface/Cover/Chapter Summary chunks, all 49 numbered definitions (including book-grounded abbreviations such as ML, KNN, SVM, PCA, SGD, MSE, RMSE, MAE, ROC), trace the audited Figure 7.1.1 tree, and use allowlisted Python calculations with explicit inputs and units. The provider route sends only retrieved reference evidence and the question. It requests structured output with evidence IDs and quotations; backend checks validate the sources, numeric claims, sentence-level lexical grounding, and calculation bindings. Invalid provider responses and network failures remain distinct from insufficient book evidence. A source cannot be invented by the model because citations are assembled from verified physical pages and labels.

FastAPI keeps the required `POST /ask` body intact while exposing runtime capability status via `GET /ready` and `GET /api/status`. The UI resolves each citation through a separate read-only endpoint, renders structured typography safely via DOM text nodes (zero `innerHTML`), and supports accessible lightbox zooming on verified figure crops. Table previews preserve real rows and headers. A figure request selects a registered ID, then verifies the path stays under the data root and verifies the PNG hash. Text previews show the chunks that share the cited page and section, which can be broader than an individual answer phrase. Runtime route and provider-call measurements travel in HTTP headers.

The service keeps one Gemini SDK client per loaded FastAPI process. Only questions that need synthesis send a request, with complete retrieved evidence serialized as compact JSON. The adapter allows one SDK attempt per call and applies its own bounded retry policy. It measures SDK time and draft validation time separately and emits aggregate attempt counts, safe failure codes, and available token counts in HTTP headers. Citation and grounding checks still gate the draft before the backend returns any answer. [Live Gemini verification](docs/LIVE_LLM_VERIFICATION.md)

Ambiguous abbreviations such as `CV` remain unexpanded. Figure 3.4.1 retains source ambiguity, generic mathematical phrasing can require clarification, and exact quote checks cannot prove general entailment. The Windows deployment uses NumPy exact search. [README](README.md) · [RAG architecture](docs/RAG_ARCHITECTURE.md) · [Release verification](docs/PHASE_05_2_REPORT.md)
