# Experimental multilingual support

The final experiment on 8777 adds local clarification for an unnamed referent and a coverage check for Bengali prose. It uses the existing verified cache and at most one transport retry across its language stages for a request. The candidate's narrower deterministic table renderer translates known labels and values from the verified table while retaining the original citation. [Final multilingual release](FINAL_MULTILINGUAL_RELEASE_REPORT.md)

The preceding experiment ran on port 8776. It adds protected scientific phrases, an in-memory cache for accepted language results, and bounded structured-response correction. It preserves the independently verified English answer as the localization source. Broad numeric phrasing or an unclear referent can need clarification, and Gemini can still cause a marked English fallback. [Final startup and acceptance](MULTILINGUAL_FINAL_ACCEPTANCE_REPORT.md)

The experimental branch accepts English, Bengali, and common Banglish question forms. The reference book, NumPy index, Gemini model, public API, and citation schema are unchanged. The saved HTML files were planning references. The pasted brief defined the implementation scope.

## From question to answer

1. Keep the submitted text for the chat display. Detect Bengali letters by their Unicode range and distinguish mixed English/Bengali text. Banglish uses co-occurring markers and phrase structure. A known subject followed by a Banglish question suffix is one supported pattern. Uncertain Latin input defaults to English. A clear response-language suffix such as “Answer in English” or “in Bangla” takes priority.
2. Apply a small vocabulary of technical terms, grammar patterns, and known English spelling variants. Ordinary English uses the existing retrieval and response path without a language-model call for normalization. Unfamiliar Bengali and Banglish phrasing can use one strict Gemini JSON normalization call. The backend checks the selected language, literal numbers, exact book references, protected abbreviations, negation, and question boundaries. A translation that changes those fields fails before retrieval. Numeric questions with unclear input roles ask for clarification.
3. Retrieve and answer through the existing English pipeline. The original grounding checks still run before localization. Source sections, physical pages, types, and labels are carried forward from the verified answer. They never pass through the localization model.
4. Localize canonical abstention, selected clarification messages, and deterministic working locally. The house-price response uses Bengali prose and retains the formula, operands, minus sign, units, and exact result. Other supported calculation forms can show Bengali explanatory prose above verbatim working.
5. For other Bengali answers, Gemini translates the verified answer and separately checks its equivalence. Python independently checks numeric literals, signs, currency, percentages, labels, and protected abbreviations. The semantic review uses the same model and is an additional check, with the limits of model judgment. On failure the service labels and displays the verified English answer with its citations.

The text input supports Bengali IMEs and has a local font fallback for Bengali characters. The chat interface keeps the existing source cards and formula formatting.

## Error handling and privacy

A successful POST still accepts exactly '{"question": "..."}' and returns exactly the answer and sources. Unsupported questions use the selected response language and an empty source array. An ambiguous numeric question asks for clarification. Provider and evidence-validation failures preserve their HTTP statuses. A failed localization may return a clearly labelled English fallback with its original citations.

The optional normalization call sends the user's question to the existing configured Gemini provider. The localization and equivalence calls receive the verified answer and, for the equivalence call, its proposed translation. No source metadata change, new model, index rebuild, or credential storage was introduced. Normalization, localization, and equivalence use the existing client with one SDK attempt each. English answering keeps its existing transport safeguards.

## Local startup

From the experimental worktree, after making the local book corpus, BGE cache, and index available:

```powershell
& "C:\Users\TANVIR HOSEN NISHAT\Projects\DocIntel-AI\.venv\Scripts\python.exe" -X utf8 -m uvicorn app.main:app --host 127.0.0.1 --port 8777
```

Use port 8777 for the final experiment. This checkout reuses the verified local corpus and cached model. The release on port 8774 and the older server on 8000 are separate. [Evaluation report](MULTILINGUAL_EVALUATION_REPORT.md)
