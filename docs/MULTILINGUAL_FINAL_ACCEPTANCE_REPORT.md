# Multilingual final acceptance report

This report records the preceding experimental checkpoint. Use the [final submission decision](FINAL_MULTILINGUAL_RELEASE_REPORT.md) for the last tested revision and release selection.

**Release decision: keep the experimental branch separate and submit the protected main release.** Both multilingual sets missed the 95% requested response-language target. The protected English checkpoint on main is `a03969b8febc066966cfb1922f4a5a5e652dbcb3`, including the launcher update. [Correction audit](MULTILINGUAL_IMPROVEMENT_REPORT.md) · [Terminology audit](TRANSLATION_FIDELITY_AUDIT.md)

## Results and release gates

| Metric | Previous experiment, 32 | Rerun, same 32 | Fresh confirmation, 20 | Target |
| --- | ---: | ---: | ---: | ---: |
| Input-language detection | 32/32 | **32/32** | **20/20** | 95% |
| Requested response language | 25/32 | **29/32 (90.6%)** | **18/20 (90%)** | 95% |
| Strict factual answers | 27/32 | **30/32 (93.8%)** | **18/20 (90%)** | 90% |
| Citation correctness and appropriate empty lists | 28/32 | **31/32 (96.9%)** | **20/20 (100%)** | 95% |
| Original English-anchor factual consistency | 9/14 | **14/14** | **5/5** | 90% |
| Same pairs checked independently against book gold | 12/14 | **14/14** | **5/5** | 90% |
| Paired correct answers and identical citations | 9/14 | **14/14** | **5/5** | Reported |
| Mathematical result and working | 5/5 | **5/5** | **4/4** | 100% |
| Unsupported abstentions | 2/3 | **3/3** | **2/2** | 100% |
| False abstentions on supported questions | 0/28 | **0/28** | **0/17** | Reported |
| HTTP 200 completion | 28/32 | **31/32 (96.9%)** | **20/20** | 95% |

The 12/14 baseline figure in the independent-gold row is a retrospective calculation from the already published semantic grades. It does not change the original 9/14 English-anchor result. The denominator is the same set of equivalent pairs. The additional wide check across every supported Bengali-response question, including cases without an English anchor, is **16/18** on the rerun and **12/13** on fresh confirmation. A factually correct marked English fallback earns factual credit while losing requested-language credit. The fresh set was frozen before its first request. Its lexical audit found no exact normalized copies among 215 earlier normalized questions examined. Some numerical families deliberately use different inputs, and translation variants within the set share the same book-backed gold. [Frozen confirmation](../evaluation/multilingual_confirmation_v2.json) · [Rerun and review](../evaluation/results/multilingual_regression_v2.json) · [Confirmation and review](../evaluation/results/multilingual_confirmation_v2.json)

### Bengali, Banglish and English results

| Input group | Rerun reply language | Rerun factual | Fresh reply language | Fresh factual |
| --- | ---: | ---: | ---: | ---: |
| Standard English | 4/4 | 4/4 | — | — |
| English grammar or spelling variant | 6/6 | 6/6 | 4/4 | 4/4 |
| Bengali | 6/8 | 8/8 | 5/5 | 5/5 |
| Banglish | 7/8 | 6/8 | 5/5 | 3/5 |
| Mixed or explicit language preference | 6/6 | 6/6 | 4/6 | 6/6 |

The prior KNN schema failures now use a retrieved operational definition. The Bengali Einstein question abstains through evidence retrieval. In the rerun, two localization calls were unavailable, one Banglish request returned HTTP 503 after failed provider attempts, and one early-stopping answer omitted the direction of both curves. In the confirmation, two translations fell back to English. One answer omitted Naïve Bayes's conditional-on-class qualification and one ambiguous Banglish question wrongly returned an abstention where clarification was expected. The localized residual-connection explanation preserves the operation but its name is awkward. Citation scores count the correct empty list for a question with no identifiable referent. [Semantic review details](../evaluation/results/multilingual_confirmation_v2.json)

### Provider calls and latency

| Measure | Previous 32 | Rerun 32 | Fresh 20 |
| --- | ---: | ---: | ---: |
| Extra language generations / SDK attempts | 28 / 28 | **20 / 20** | **27 / 27** |
| Synthesis generations / SDK attempts | 13 / 16 | **3 / 4** | **12 / 13** |
| Language cache hits | 0 | **4** | **0** |
| HTTP median / p95 | 2,045 / 18,784 ms | **74 / 3,726 ms** | **2,690 / 8,619 ms** |

The rerun started with a new service and used the same 4.5-second provider pacing and 48-second quota cooldown as the previous experiment. The fresh capture immediately followed the rerun in the same process. It observed no cache hits because it exercised new canonical answers. On the rerun's Bengali KNN request, cold translation took 2,068.8 ms and two calls. Its matching warm Banglish variant took 59.0 ms and zero calls, with the same Bengali answer and citations. Repeating the original Bengali input via a separate client also returned the same answer with zero calls, measuring 1,234.5 ms including client setup. These are single observations.

The rerun recorded two language-stage unavailable errors and two synthesis-stage unavailable errors. The latter two SDK attempts led to one HTTP 503. Confirmation had one provider rate-limit episode affecting synthesis and localization, and one unavailable localization. The two cases with localization failures retained their verified English answers. There were no terminal structured-response failures in either v2 capture. Mocked SDK truncation exercised the bounded schema correction. The prior invalid-response payloads are unavailable, so that test does not establish why the two archived KNN drafts were malformed.

A separate live probe translated the original p. 13 divergence warning as “অভিসারিত না হয়ে বিচ্যুত হতে পারে,” preserving the conditional wording and original source. It used two language calls. It is outside the frozen score denominators. [Translation fidelity](TRANSLATION_FIDELITY_AUDIT.md)

## English, contract, and verification

The 76-question historical suite matched the protected result at **74/76 answers, 74/76 citations and 76/76 HTTP 200**. All 76 submitted queries were unchanged by the normalizer. The cases differed neither in strict answer or citation grade nor in HTTP completion from the protected Phase 05.5 run. The previously timed-out `HO-TXT-04` returned 200 again but still omitted the hidden-layer detail required by the strict answer rubric. This is recovery of observed parity in one run, alongside provider timing variability. [English rerun](../evaluation/results/multilingual_english_regression_v2.json)

- **204 tests passed**, including every previously passing test. The optional Windows native FAISS test remains skipped.
- Chrome verified Bengali and Banglish input, formula readability, a decoded decision-tree figure, a structured table citation, and layouts at 360, 768 and 1440 pixels. The recorded fallback and provider error were replayed into the browser to verify Bengali presentation without generating more provider calls.
- The exact `POST /ask` body and answer/source schema were verified. Main and port 8774 remain available, along with the older local server on port 8000. Original PDFs and the existing index were retained. The branch's staged content was scanned for credentials and restricted source files.
- The captures ran against `3701ffa`. The post-capture compatibility and browser fixes in `3e766b2` preserve the scoped HTTP reasoning path and benchmark scoring. They restore the contract for direct SDK adapter calls outside a request and display Bengali API errors as Bengali in the browser. No answers, expected claims, or numerical thresholds were tuned after the confirmation capture.

## Start the final experiment

```powershell
Set-Location 'C:\Users\TANVIR HOSEN NISHAT\.codex\worktrees\multilingual-support\DocIntel-AI'
& 'C:\Users\TANVIR HOSEN NISHAT\Projects\DocIntel-AI\.venv\Scripts\python.exe' -X utf8 -m uvicorn app.main:app --host 127.0.0.1 --port 8776
```

The measured feature is experimental. The translation provider can still be unavailable, and unknown numeric wording may require explicitly bound units or roles. The original technical task continues to use the protected release checkpoint. No merge or remote update was made.
