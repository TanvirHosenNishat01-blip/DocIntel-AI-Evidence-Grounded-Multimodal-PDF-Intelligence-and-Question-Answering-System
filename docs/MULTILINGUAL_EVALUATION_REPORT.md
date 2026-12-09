# Experimental multilingual evaluation

The final release audit reran both existing multilingual datasets and froze a separate independent set. The measurements below remain the first captured results. [Final release report](FINAL_MULTILINGUAL_RELEASE_REPORT.md)

This file records the first experimental capture. The final rerun and fresh independent confirmation are reported separately. [Final multilingual acceptance](MULTILINGUAL_FINAL_ACCEPTANCE_REPORT.md)

Captured against the application revision recorded in the frozen benchmark. The worktree used port 8775 and the existing BGE/NumPy index, the original book, and `gemini-3.5-flash-lite`. The protected release on `main` remained available on port 8774. The worktree includes the launcher commit that followed `b07c8a3`.

## Method

Codex inspected the original task PDF for the exact API, evidence, and calculation requirements and reviewed book pages for each gold answer. The frozen dataset contains 4 standard English questions, 6 English questions with spelling or grammar variants, 8 Bengali questions, 8 Banglish questions, and 6 mixed-language or explicit-language requests. Equivalent questions intentionally repeat supported concepts in different languages. The remaining cases include an unfamiliar multi-source phrasing, a signed-decimal calculation, and an ambiguous referent. These results describe the sample and do not establish document-wide multilingual accuracy.

The capture exercised actual `POST /ask` requests. It waited 4.5 seconds after requests that used Gemini and reserved a 48-second rate-limit cooldown. The raw capture stores HTTP status, response body, language diagnostics, provider attempts, and request latency. Codex performed the semantic and citation review against the original PDF. No human semantic review was performed. A fallback English answer can earn factual credit when it is correct and cited, while failing the requested Bengali language criterion. All HTTP failures remain in the factual, citation, response language, and completion denominators.

## Historical English regression

| Run | Strict answers | Citations | HTTP 200 |
| --- | ---: | ---: | ---: |
| Protected Phase 05.5 release | 74/76 | 74/76 | 76/76 |
| Experimental multilingual build | 74/76 | 73/76 | 75/76 |

All 76 questions reached the English answer path without a textual change. The only change in case-level scores was `HO-TXT-04`, where two Gemini transport timeouts caused HTTP 504. Its protected result had a valid citation and missed one required answer detail. This run matched the old answer count and lost one citation and successful request to the timeout. The run does not demonstrate parity for HTTP or citations. Ten requests routed to Gemini, with 10 generations and 12 SDK attempts. A timeout on another request recovered. [English regression output](../evaluation/results/multilingual_english_regression.json) · [Protected Phase 05.5 output](../evaluation/results/phase05_5_76_regression.json)

The earlier untouched confirmation remains 12/20. The Phase 05.5 independent sanity check remains 7/12 for answers and 9/12 for citations. [Release evaluation](PHASE_05_5_FINAL_RELEASE_REPORT.md)

## Interface and automated checks

The actual OpenAPI document declares exactly `question` for the request and `answer`, `sources` for a successful response. Citations retain `section`, `page`, `type` and `label`. The full suite passed 190 tests, including all 172 existing ones, with one native FAISS skip due to Windows Application Control. Chrome verified the Bengali input, readable arithmetic at 360, 768 and 1440 pixels, and the original p. 16 formula citation. The inspected mobile screenshot showed the final `$179,500.00` amount and the untouched arithmetic.
## Frozen multilingual results

| Metric | Result |
| --- | ---: |
| Input-language detection | **32/32 (100%)** |
| Requested response language | **25/32 (78.1%)** |
| Strict factual answers | **27/32 (84.4%)** |
| Correct citations and required empty source lists | **28/32 (87.5%)** |
| Cross-language factual consistency | **9/14 (64.3%)** |
| Correct paired answers with identical citation metadata | **9/14 (64.3%)** |
| Correct mathematical results with source working | **5/5 (100%)** |
| Correct unsupported abstentions | **2/3 (66.7%)** |
| False abstentions on supported questions | **0/28** |
| HTTP 200 completion | **28/32 (87.5%)** |

Pairs use the first English answer for each shared supported concept. A failed English anchor counts against each of its related Bengali or Banglish pairs. The successful KNN equivalents `E06`, `B02` and `X03` all described neighbour selection, majority voting and target averaging, while the nominal English anchor `E02` failed. [Frozen questions](../evaluation/multilingual_questions.json) · [Capture and per-case review](../evaluation/results/multilingual_evaluation.json)

| Input category | Detect | Reply language | Facts | Citations | HTTP 200 | Additional Gemini calls | HTTP p50 / p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Standard English | 4/4 | 3/4 | 3/4 | 3/4 | 3/4 | 0 | 53 / 2,504 ms |
| English with grammar or spelling variants | 6/6 | 5/6 | 5/6 | 5/6 | 5/6 | 0 | 1,154 / 29,015 ms |
| Bengali | 8/8 | 6/8 | 7/8 | 7/8 | 7/8 | 11 | 1,482 / 6,948 ms |
| Banglish | 8/8 | 6/8 | 7/8 | 7/8 | 7/8 | 12 | 4,033 / 16,434 ms |
| Mixed and explicit language requests | 6/6 | 5/6 | 5/6 | 6/6 | 6/6 | 5 | 977 / 15,516 ms |

Overall HTTP p50 and p95 were **2,045 ms** and **18,784 ms**, including unsuccessful requests. Twelve cases used standard synthesis, with 13 generations and 16 SDK attempts. Language support added **28 Gemini generations and 28 SDK attempts**. The reported p95 is a descriptive statistic from a small sample.

### What passed and what failed

- The English agreement error and the overfitting typos resolved to the correct definitions. The informal English KNN variant produced a supported algorithm explanation. Gemini returned invalid structured responses for the standard and Banglish KNN phrasings (`E02` and `R02`). The informal English ridge/Lasso comparison timed out (`E08`).
- The Bengali and Banglish house-price questions produced **$179,500.00** with the same p. 16 formula metadata as English. The mixed-language sigmoid request kept **−2.5** and returned **0.075858180021** with p. 20. Figure 7.1.1 kept its p. 33 citation and the correct rejection decision when the answer fell back to English.
- The Banglish early-stopping response cited both Table 7.2.1 (p. 35) and Figure 5.5.1 (p. 27). The Banglish table lookup named Lasso and cited Table 3.5.1 (p. 18).
- The Banglish Einstein question abstained in Bengali with no sources. The Bengali Einstein question failed during provider normalization (`B05`, HTTP 503). The ambiguous Bengali referent received clarification. Neither successful response included a source.
- Rate limiting or timeouts caused three labelled English fallbacks (`B07`, `R01` and `X05`). Each preserved the verified English answer and matching citations. The Bengali gradient descent reply in `X01` stated the main rule correctly but translated “may diverge” as “may be different.” The model equivalence check accepted that wording. The strict fact score excludes the response, and its citations still support the underlying explanation.

## Release decision

| Acceptance check | Result |
| --- | --- |
| At least 95% input-language detection | **Pass** |
| At least 95% response-language accuracy | **Fail**, 78.1% |
| At least 90% cross-language factual consistency | **Fail**, 64.3% |
| At least 95% citation correctness | **Fail**, 87.5% |
| No numerical changes in tested calculations | **Pass**, 5/5 |
| Correct localized abstention | **Partial**, one Bengali normalization transport failure |
| Exact API, existing automated tests, and credential checks | **Pass** |
| English release parity | **Unverified**, matching answer count and one fewer citation and HTTP 200 due to a provider timeout |

The implementation stays experimental on `feature/multilingual-support`. Main stays at the verified launcher release and no remote update was made. The language examples cover selected question forms. Unfamiliar numeric expressions require clearer role or unit labels, and the semantic equivalence check can accept imperfect phrasing. See the exact startup command in [Multilingual support](MULTILINGUAL_SUPPORT.md).
## Reproduction

Start the experimental application with the command in [Multilingual support](MULTILINGUAL_SUPPORT.md). From the experimental worktree, run the checks below in a second PowerShell window. A repeat uses a new output path and needs a separate source-backed semantic review. The raw statuses, answers and review notes from this run are retained together in the scored capture.

```powershell
$docIntelPython = 'C:\Users\TANVIR HOSEN NISHAT\Projects\DocIntel-AI\.venv\Scripts\python.exe'
& $docIntelPython -X utf8 -m pytest -q -ra
& $docIntelPython -X utf8 -m evaluation.evaluate --mode api --split release --base-url http://127.0.0.1:8775 --provider-interval 4.5 --quota-cooldown 48 --output logs/english_replay.json
& $docIntelPython -X utf8 -m evaluation.multilingual capture --base-url http://127.0.0.1:8775 --output logs/multilingual_replay.json
```
