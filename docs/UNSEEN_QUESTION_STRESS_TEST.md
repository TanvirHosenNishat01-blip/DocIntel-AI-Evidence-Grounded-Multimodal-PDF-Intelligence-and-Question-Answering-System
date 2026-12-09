# Unseen question stress test

## What qualified as new

The pre-execution audit inspected the historical 30 development and 20 held-out cases, 24 natural-language cases, two synthesis probes, official NidusLab examples, browser scenarios, formula fixtures, generated definition tests, and the evaluation reports and Git history. The old holdout had only 20 cases and its results had already informed later development. The other suites did not meet the document-wide held-out criteria. Phase 05.2's 74/76 remains the historical regression baseline. [Release archive](PHASE_05_2_REPORT.md)

The new test put five questions in each of Chapters 1–9 and the appendix, then added ten challenge questions. It spans direct definitions, chapters, multi-row tables, figures, changed-input calculations, cross-chapter reasoning, false premises, partial support, ambiguity, and out-of-book claims. The 60 cases comprise 15 easy, 25 medium, and 20 hard questions. Physical PDF pages 1–48 were inspected. Original tables and figures used for gold answers were visually checked. Eight numerical generalisation questions use independently calculated targets. [Unseen questions](../evaluation/phase05_3_unseen_questions.json)

## Independence and freeze

Codex constructed answers from the original PDF and reviewed the official task. The released chatbot, stored embeddings, and generated figure descriptions provided no gold answers. The duplicate audit reviewed 98 historical source blobs from 8 Git revisions and 165 distinct prior prompts, then compared each proposed question using exact/normalized strings, lexical similarity, and the existing local BGE encoder. The BGE vectors for the duplicate check lived in memory. The runtime corpus and search index contain no test data. [Duplicate audit](../evaluation/results/phase05_3_duplicate_audit.json)

Three primary cases crossed the review similarity threshold. The housing table question filters two different rows and requests multiple fields. The appendix question filters on three conditions. The nested cross-validation question tests distinct inner and outer purposes and selection bias. The audit found zero exact or normalized duplicates. The 20-case confirmation audit also compared against the primary 60. Its close matches use different rows, targets, or explicitly changed calculation inputs. [Confirmation overlap](../evaluation/results/phase05_3_confirmation_overlap.json)

The original freeze recorded the SHA-256 for the book, question file, scoring spec, and reviewed overlap report before the first HTTP request. The separate confirmation freeze records the patched application commit and different unseen questions. The 60 questions and rubric were kept byte-for-byte throughout. [Primary freeze](../evaluation/phase05_3_freeze.json) · [Confirmation freeze](../evaluation/phase05_3_confirmation_freeze.json)

## Measurement

One client at a time sent the literal question to the normal FastAPI HTTP endpoint with the configured model. Each response was persisted before scoring. Retrieval traces came from a separate deterministic run against the same index; they report the fused parent order and evidence IDs. The all-source recall metric counts a question only when every predeclared essential source group is covered. The citation audit can accept an alternative source proven from the original PDF even where the predeclared location match fails. Failed HTTP calls count in every applicable overall denominator. [Scoring specification](../evaluation/phase05_3_scoring_spec.json)

The scored artifacts contain both automated cues and a separate case-by-case AI semantic review. Strict credit requires a complete answer or correct full abstention. The additional partial-credit rate gives a partially correct answer half credit. Returned pages, exact arithmetic, scope restrictions, and textual evidence were checked independently of the keyword cues. [Scored baseline](../evaluation/results/phase05_3_unseen_scored.json)

## Reproduce on Windows

Use the existing CPython 3.13.15 environment with the ignored local Gemini settings. Start each server from the indicated application checkout and run the evaluation CLI from this audit checkout so the frozen resources remain available. Keep the same verified source PDF, evidence corpus, and index in each app checkout. Use new filenames for repeat captures. Separate the two benchmark runs in time to manage provider quotas.

```powershell
# Start the original application at df42eb3 on port 8769
.\.venv\Scripts\python.exe -X utf8 -m uvicorn app.main:app --host 127.0.0.1 --port 8769

# Start the fixed application at 63066d4 on port 8770
.\.venv\Scripts\python.exe -X utf8 -m uvicorn app.main:app --host 127.0.0.1 --port 8770
```

```powershell
.\.venv\Scripts\python.exe -X utf8 -m evaluation.phase05_3 capture --freeze evaluation/phase05_3_freeze.json --output evaluation/results/phase05_3_unseen_repeat.json --base-url http://127.0.0.1:8769 --revision df42eb33636155cb0dec9edb504ea50f594940eb --provider-interval 4.5 --quota-cooldown 48
.\.venv\Scripts\python.exe -X utf8 -m evaluation.phase05_3 capture --freeze evaluation/phase05_3_confirmation_freeze.json --output evaluation/results/phase05_3_confirmation_repeat.json --base-url http://127.0.0.1:8770 --revision 63066d475a250dff8737f6178d1253268e7ae37b --provider-interval 4.5 --quota-cooldown 48
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split release --base-url http://127.0.0.1:8770 --provider-interval 4.5 --quota-cooldown 48 --output evaluation/results/phase05_3_release_repeat.json
.\.venv\Scripts\python.exe -X utf8 -m evaluation.phase05_3 capture --freeze evaluation/phase05_3_freeze.json --output evaluation/results/phase05_3_unseen_regression_repeat.json --base-url http://127.0.0.1:8770 --revision 63066d475a250dff8737f6178d1253268e7ae37b --provider-interval 4.5 --quota-cooldown 48
.\.venv\Scripts\python.exe -X utf8 -m evaluation.phase05_3 score --raw evaluation/results/phase05_3_unseen_raw.json --review evaluation/results/phase05_3_unseen_review.json --output evaluation/results/phase05_3_unseen_rescored.json
.\.venv\Scripts\python.exe -X utf8 -m pytest -q -ra
.\.venv\Scripts\python.exe -X utf8 -m app.retrieval.vector_store verify
```

The first archived baseline used sequential requests without the later inter-request pause. Its rate-limit failures remain in the baseline. A fresh HTTP capture needs its own semantic review before scoring, because the archived review is bound to the raw file SHA-256.
