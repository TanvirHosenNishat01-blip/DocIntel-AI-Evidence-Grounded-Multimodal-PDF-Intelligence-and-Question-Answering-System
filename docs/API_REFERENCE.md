# FastAPI reference

- `GET /health` is liveness and does not load the corpus, index, model, or runtime provider. It returns `{"status":"ok","project":"DocIntel AI"}`.
- `GET /ready` loads and verifies local retrieval artifacts once per process. It reports the active vector backend and whether the provider is configured. It returns 503 if the local runtime cannot initialize. A configured status indicates that the runtime variables are present. Use the provider probe to verify actual access.
- `GET /docs` serves Swagger UI. `GET /openapi.json` serves the schema.

## Ask

```json
{"question":"Using Figure 7.1.1, income is 40k and they have no guarantor. Approve?"}
```

```json
{
  "answer": "Reject. Income above 40k? No (income 40k). Has guarantor? No (no guarantor).",
  "sources": [{"section":"7.1 Decision Trees","page":33,"type":"figure","label":"Figure 7.1.1"}]
}
```

The only public citation types are text, table, figure, and formula. Page means the one-based physical PDF page (1–48). Text and formula labels are empty. Unsupported questions use the canonical abstention with an empty source list.

| HTTP | Meaning |
| --- | --- |
| 400 | Malformed JSON or invalid Content-Length |
| 413 | Body, question, or tokenizer length exceeded |
| 422 | Empty or whitespace-only question, incorrect field type, missing field, or unexpected field |
| 502 | Invalid or unverifiable provider response |
| 503 | Retrieval artifacts unavailable, provider unavailable, provider configuration rejected, or rate limit |
| 504 | Provider timeout after configured retries |

Defaults are 1,500 question characters and 16,384 request bytes. `MAX_QUESTION_CHARS` and `MAX_REQUEST_BYTES` configure those limits. Streamed request bodies are also size-checked before decoding. Blocking retrieval and synchronous HTTP calls run in FastAPI's threadpool. The model is shared per process with serialized encoding. This local app binds to loopback with the supplied launchers. The API uses the exact success schema and emits no internal evidence ID, trace, prompt, or credentials.
