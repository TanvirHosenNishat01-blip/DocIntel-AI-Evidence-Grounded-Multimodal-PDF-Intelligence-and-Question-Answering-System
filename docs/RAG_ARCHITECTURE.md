# Phase 03 RAG architecture

```mermaid
flowchart LR
    Corpus["Verified Phase 02 corpus"] --> BM25["BM25 over all chunks"]
    Corpus --> Build["BGE token audit and local embedding"]
    Build --> Dense["Persistent exact vector index"]
    Q["POST /ask"] --> Search["Exact labels, ranked fusion, and complete parents"]
    BM25 --> Search
    Dense --> Search
    Search --> Local["Definition, table, figure, tree, and calculator routes"]
    Search --> Gemini["Gemini structured drafts for synthesis"]
    Gemini --> Guard["Quote, citation, and calculation validation"]
    Local --> Contract["Answer and source citations"]
    Guard --> Contract
```

`app.retrieval.corpus.load_corpus` validates the Phase 02 manifest, its five payload hashes, linked Phase 01 manifest hash, and the three committed audited input hashes. It validates the corpus model, text fingerprints, lookup references, parent linkage, and matching public metadata. The task PDF, documentation, evaluation questions, and gold answers stay outside the input corpus.

A local build measures token lengths and persists exact-search vectors and a manifest. At request time the application verifies and loads these artifacts, constructs BM25, and reuses the model and indexes per process. Native FAISS is preferred when permitted. The validated no-native fallback uses the same normalized vectors and exact NumPy dot products. See [the embedding report](EMBEDDING_INDEX_REPORT.md).

Retrieval passes full table and figure parents rather than child excerpts to the answer layer. Deterministic paths work with local structured evidence. Gemini receives selected book evidence and the user question only when generation is needed. Public citations come from complete chunks and are deduplicated across all contributing physical pages. See [retrieval](RETRIEVAL_REPORT.md), [grounding](GROUNDING_STRATEGY.md), and [the API](API_REFERENCE.md).
