"""Combine retrieved evidence, deterministic tools, and grounded generation."""
from contextlib import nullcontext
from time import perf_counter
import re

from app.retrieval.keyword_search import terms
from app.retrieval.query_understanding import analyze_query, chapter_title_for, expand_abbreviations
from app.reasoning.book_calculations import RULE_INPUTS, derived_answer, find_rule, missing_inputs, planned_derivation
from app.reasoning.figure_reasoner import describe_figure, loan_answer
from app.reasoning.grounding import (
    GroundingError, INJECTION, UNKNOWN, answer_from, prompt_for, validated_support,
)
from app.reasoning.language import (
    BN_UNKNOWN, CLARIFY_REFERENT, LanguageCache, detect_language, localize_answer, missing_referent, prepare_query,
)
from app.reasoning.llm_provider import GeminiProvider, ProviderFailure, ProviderMetrics
from app.reasoning.math_engine import (
    InvalidInputs, calculate, house_sale_price, local_inputs, match_calculation, parse_bound_scalar, parse_numeric,
)
from app.reasoning.table_reasoner import table_answer

BUDGET_LIMIT = "I could not include the complete supporting evidence within the current context budget."
COMPOUND = re.compile(
    r"\b(?:also|in addition|as well as|and\s+(?:what|which|how|why|who|does|do|are|is|"
    r"give|list|name|identify|explain|calculate|provide))\b", re.I,
)
DEFINITION = re.compile(r"^Definition ([1-9A]\.\d+\.\d+) \((.+?)\)\.\s+(.+)$", re.S)
UNLABELLED_SCORE = re.compile(
    r"^(?:my |the )?(?:classifier|model)\s+(?:got|scored)\s+[01](?:\.\d+)?%?\.?\s*"
    r"(?:is (?:that|it) good|how good is that)\??$", re.I,
)


class AnswerService:
    def __init__(self, retriever, provider=None):
        self.retriever = retriever
        self.provider = provider
        self.language_cache = LanguageCache(retriever.corpus)
        self.trees = {tree.figure_id: tree for tree in retriever.corpus.decision_trees}
        self.figures = {figure.figure_id: figure for figure in retriever.corpus.figure_descriptions}
        self.residual_formula = next((chunk for chunk in retriever.corpus.chunks
                                      if chunk.content_type == "formula" and chunk.chunk_id.endswith(":residual")), None)

    def ask(self, question: str, profile: dict | None = None):
        budget = self.provider.request_budget() if isinstance(self.provider, GeminiProvider) else nullcontext()
        with budget:
            return self._ask(question, profile)

    def _ask(self, question, profile):
        if profile is None:
            profile = {}
        intent = detect_language(question)
        profile["input_language"], profile["response_language"] = intent.detected, intent.response
        if INJECTION.search(question):
            profile["route"] = "abstention"
            return answer_from(BN_UNKNOWN if intent.response == "bn" else UNKNOWN, [])
        if missing_referent(intent.question):
            profile["route"] = "clarification"
            return answer_from(CLARIFY_REFERENT[intent.response], [])
        metrics = ProviderMetrics()
        if intent.detected in {"bn", "banglish", "mixed"} or intent.response == "bn":
            profile["language_metrics"] = metrics
        started = perf_counter()
        try:
            normalized = prepare_query(intent, self.provider, metrics, cache=self.language_cache)
        finally:
            profile["normalization"] = (perf_counter() - started) * 1000
        if normalized is None:
            profile["route"] = "clarification"
            response = ("প্রশ্নটি আরেকটু স্পষ্ট করে বলবেন? হিসাবের জন্য প্রতিটি মানের নাম ও একক দিন।"
                        if intent.response == "bn" else
                        "Could you rephrase the question? For a calculation, give each value with its role and unit.")
            return answer_from(response, [])

        if INJECTION.search(normalized):
            profile["route"] = "abstention"
            return answer_from(BN_UNKNOWN if intent.response == "bn" else UNKNOWN, [])
        result = self._answer_english(normalized, profile)
        if intent.response != "bn":
            return result
        started = perf_counter()
        localized, outcome = localize_answer(
            result, profile["route"], self.provider, metrics, cache=self.language_cache,
        )
        profile["localization"] = (perf_counter() - started) * 1000
        profile["localization_outcome"] = outcome
        return localized

    def _answer_english(self, question, profile):
        if UNLABELLED_SCORE.fullmatch(question.strip()):
            profile["route"] = "clarification"
            return answer_from("Which metric is that score, and what baseline, class balance or goal should it be compared with?", [])
        found = self.retriever.search(question)
        profile.update(found.profile_ms)
        if not found.evidence and found.omitted_for_budget:
            profile["route"] = "evidence_limit"
            return answer_from(BUDGET_LIMIT, [])
        evidence = found.evidence
        analysis = found.query_analysis or analyze_query(question)
        normalized_q = analysis.normalized
        # A retrieved, explicit book rule can anchor a calculation even when
        # the scenario uses terminology absent from the original example.
        compound = COMPOUND.search(question)
        rule = find_rule(normalized_q, evidence, compound=bool(compound or question.count("?") > 1))
        if rule is not None and (result := derived_answer(normalized_q, rule)) is not None:
            profile["route"] = "calculation"
            return result
        if rule is None and not self._plausibly_relevant(question, found):
            profile["route"] = "abstention"
            return answer_from(UNKNOWN, [])

        # Broad document-level and chapter-summary requests use actual Preface,
        # Cover, and Chapter Summary chunks directly from the verified corpus.
        if analysis.intent in {"book_overview", "chapter_summary"}:
            overview = self._overview_answer(analysis, evidence)
            if overview is not None:
                answer_text, used_chunks = overview
                profile["route"] = analysis.intent
                return answer_from(answer_text, used_chunks)

        # Exact references constrain standalone local answers. Multi-source
        # requests retain their full evidence set for provider synthesis.
        local = [chunk for chunk in evidence if not found.exact_ids or chunk.chunk_id in found.exact_ids]
        if len(found.exact_ids) <= 1 and not compound and question.count("?") <= 1:
            for chunk in local:
                if chunk.content_type == "text":
                    result = self._definition(normalized_q, chunk)
                    if result is not None:
                        profile["route"] = "definition"
                        return answer_from(result, [chunk])
                if chunk.content_type == "figure":
                    result = self._figure(normalized_q, chunk)
                    if result is not None:
                        profile["route"] = "figure"
                        return answer_from(result, [chunk])
                if chunk.content_type == "table":
                    result = table_answer(question, chunk) or table_answer(normalized_q, chunk)
                    if result is not None:
                        profile["route"] = "table"
                        return answer_from(result, [chunk])

            linked = {key for cid in found.exact_ids for key in self.retriever.related.get(cid, [])}
            calculation_evidence = [
                chunk for chunk in evidence
                if not found.exact_ids or chunk.chunk_id in found.exact_ids | linked
            ]
            matched = match_calculation(normalized_q, calculation_evidence)
            by_formula = {chunk.chunk_id.rsplit(":", 1)[-1]: chunk for chunk in matched}
            if self.residual_formula is not None and "house-price" in by_formula and re.search(r"\bresidual\b", normalized_q, re.I):
                profile["route"] = "calculation"
                house, residual = by_formula["house-price"], self.residual_formula
                try:
                    sale = house_sale_price(normalized_q)
                    if sale is None:
                        return answer_from("Please provide the actual sale price in dollars.", [house, residual])
                    if sale < 0:
                        raise InvalidInputs("The sale price must be nonnegative.")
                    inputs = local_inputs("house-price", house.metadata["required_inputs"], normalized_q)
                    prediction = calculate(house, inputs)
                    difference = calculate(residual, {"target": sale, "prediction": prediction.value})
                    working = f"Residual = actual − predicted = ${sale:,.2f} − ${prediction.value:,.2f} = {difference.value:+,.2f} dollars."
                    return answer_from(f"{prediction.working} {working}", [house, residual])
                except InvalidInputs as error:
                    return answer_from(str(error), [house, residual])
            if len(matched) == 1:
                chunk = matched[0]
                start = perf_counter()
                try:
                    supplied = local_inputs(chunk.chunk_id.rsplit(":", 1)[-1], chunk.metadata["required_inputs"], normalized_q)
                    # A provider can interpret unfamiliar phrasings when the
                    # deterministic parser found no inputs in scope.
                    has_numeric = re.search(r"\d", question)
                    if supplied or not self.provider or not has_numeric:
                        return answer_from(calculate(chunk, supplied).working, [chunk])
                except InvalidInputs as exc:
                    return answer_from(str(exc), [chunk])
                finally:
                    profile["calculation"] = (perf_counter() - start) * 1000
                    profile["route"] = "calculation"

        if self.provider is None:
            if rule is not None:
                profile["route"] = "calculation"
                return missing_inputs(rule[1], RULE_INPUTS[rule[0]])
            profile["route"] = "provider_unconfigured"
            raise ProviderFailure("provider_unconfigured")
        if isinstance(self.provider, GeminiProvider):
            profile["provider_metrics"] = ProviderMetrics()
        option = None
        if rule is not None:
            kind, source = rule
            option = {"operation": kind, "evidence_id": source.chunk_id, "input_names": list(RULE_INPUTS[kind])}
        draft = self._generate(question, evidence, profile, option)
        try:
            return self._complete_draft(draft, question, evidence, found.exact_ids, profile, rule, bool(compound))
        except GroundingError as error:
            if not isinstance(self.provider, GeminiProvider) or INJECTION.search(draft.answer):
                raise
            draft = self._generate(question, evidence, profile, option, feedback=str(error))
            return self._complete_draft(draft, question, evidence, found.exact_ids, profile, rule, bool(compound))

    def _generate(self, question, evidence, profile, option, *, feedback=None):
        payload = prompt_for(question, evidence, calculation_rule=option, correction=feedback)
        started = perf_counter()
        try:
            if isinstance(self.provider, GeminiProvider):
                return self.provider.generate(payload, metrics=profile["provider_metrics"], repair=feedback is not None)
            return self.provider.generate(payload)
        finally:
            profile["llm"] = profile.get("llm", 0) + (perf_counter() - started) * 1000
            profile["route"] = "provider"

    def _complete_draft(self, draft, question, evidence, exact_ids, profile, rule, compound):
        support = validated_support(draft, question, evidence, exact_ids, calculation_rule=rule)
        if rule and draft.status not in {"calculate", "needs_input"}:
            raise GroundingError("Use the supplied book rule and bind literal inputs or indicate which inputs are missing.")

        if draft.status == "insufficient":
            return answer_from(UNKNOWN, [])
        if draft.status == "calculate":
            if rule is None and (compound or question.count("?") > 1):
                raise GroundingError("A single calculation plan must not discard other requested parts.")
            start = perf_counter()
            try:
                if rule is not None:
                    return planned_derivation(question, draft.calculation, support[0])
                return self._planned_calculation(question, draft.calculation, support[0])
            finally:
                profile["calculation"] = (perf_counter() - start) * 1000
        answer = draft.answer.strip()
        # Free-form clarification text is limited to field-like identifiers to
        # prevent unverified claims hidden in a missing-information field.
        if draft.status in {"needs_input", "partial"}:
            fields = [field.strip() for field in draft.missing_information]
            if any(not re.fullmatch(r"[\w][\w /-]{0,75}", field) or INJECTION.search(field)
                   for field in fields):
                raise GroundingError("Invalid clarification fields.")
            if draft.status == "needs_input":
                answer = "Please provide " + ", ".join(fields) + "."
            else:
                answer += " The supplied evidence does not establish: " + ", ".join(fields) + "."
        return answer_from(answer, support)

    def _figure(self, question, chunk):
        tree = self.trees.get(chunk.parent_record_id)
        if tree and (re.search(r"\b(?:loan|income|debt|guarantor|traverse)\b", question, re.I)
                     or chunk.public_label.casefold() in question.casefold()):
            result = loan_answer(question, tree)
            if result is not None:
                return result
        description = self.figures.get(chunk.parent_record_id)
        if description and chunk.public_label.casefold() in question.casefold():
            if description.ambiguities_and_limitations and re.search(
                r"\b(?:exact|coordinates?|numerical|sweet spot|overlap|ambiguity)\b", question, re.I,
            ):
                notes = re.sub(r"Both strings were verified[^.]*\.\s*", "",
                               " ".join(description.ambiguities_and_limitations))
                return "The exact value is not established by the figure. " + notes
            return describe_figure(question, description)
        return None

    def _overview_answer(self, analysis, evidence):
        def strip_header(text: str) -> str:
            return text.split("\n", 1)[1].strip() if text.startswith("Chapter:") and "\n" in text else text.strip()

        if analysis.intent == "book_overview":
            preface = next((c for c in evidence if c.section == "Preface"), None)
            cover = next((c for c in evidence if c.section == "Cover"), None)
            if preface is None:
                return None
            paragraphs = [p.strip() for p in strip_header(preface.searchable_text).split("\n\n") if p.strip()]
            parts = ["Machine Learning Essentials — Book Overview"]
            if cover is not None:
                cover_lines = [line.strip() for line in strip_header(cover.searchable_text).splitlines() if line.strip()]
                if len(cover_lines) >= 2:
                    parts.append(f"{cover_lines[0]}: {cover_lines[1]}")
            if paragraphs:
                parts.append(paragraphs[0])
            for para in paragraphs[1:]:
                if para.startswith("How to read this book."):
                    parts.append("Structure & Topics\n" + para.removeprefix("How to read this book.").strip())
                elif para.startswith("Prerequisites."):
                    parts.append("Prerequisites\n" + para.removeprefix("Prerequisites.").strip())
            used = [c for c in (preface, cover) if c is not None]
            return "\n\n".join(parts), used

        if analysis.intent == "chapter_summary" and analysis.chapter_target is not None:
            title = chapter_title_for(analysis.chapter_target)
            if analysis.chapter_target == "A":
                app_chunks = [c for c in evidence if c.chapter == title]
                if not app_chunks:
                    return None
                sections = list(dict.fromkeys(c.section for c in app_chunks))
                lines = [
                    f"Appendix — {title}",
                    "The appendix covers: " + "; ".join(sections) + ".",
                ]
                return "\n\n".join(lines), app_chunks[:3]
            summary_chunk = next(
                (c for c in evidence if c.chapter == title
                 and ("chapter-summary" in c.chunk_id or "Chapter Summary" in c.searchable_text)),
                None,
            )
            if summary_chunk is None:
                return None
            body = strip_header(summary_chunk.searchable_text)
            body = re.sub(r"^Chapter Summary\s*", "", body).strip()
            return f"Chapter {analysis.chapter_target} — {title}\n\n{body}", [summary_chunk]

        return None

    def _plausibly_relevant(self, question, found):
        if found.exact_ids:
            return True
        analysis = found.query_analysis or analyze_query(question)
        if analysis.intent in {"book_overview", "chapter_summary"}:
            return True
        query = {term for term in terms(analysis.retrieval_query) if any(ch.isalpha() for ch in term)}
        query -= {"model", "data", "learning", "algorithm", "algorithms", "who", "many", "much",
                  "long", "new", "different", "called", "according", "given", "would"}
        if not query:
            return False
        vocabulary = self.retriever.term_sets
        # Lexical support is only a routing signal. Require more than a lone
        # incidental term on longer questions.
        required = 2 if len(query) >= 4 else 1
        best_overlap = max((len(query & vocabulary[chunk.chunk_id]) for chunk in found.evidence), default=0)
        if best_overlap < required:
            return False
        if found.max_semantic_score > 0 and found.max_semantic_score < 0.50 and best_overlap < 2:
            return False
        corpus_vocab = getattr(self.retriever, "corpus_vocab", None)
        if corpus_vocab:
            unseen = self._unseen_named_entities(question, corpus_vocab, analysis.expansions)
            if unseen and (best_overlap / len(query)) <= 0.60:
                return False
        return True

    @staticmethod
    def _unseen_named_entities(question: str, corpus_vocab: set[str], expansions: dict[str, str] | None = None) -> set[str]:
        ignored = {
            "PDF", "AI", "ML", "JSON", "API", "HTTP", "HTML", "URL", "CSV", "SQL",
            "SECTION", "SECTIONS", "CHAPTER", "CHAPTERS", "TABLE", "TABLES",
            "FIGURE", "FIGURES", "EQUATION", "EQUATIONS", "DEFINITION", "DEFINITIONS",
            "APPENDIX", "PREFACE", "BOOK", "DOCUMENT", "TEXTBOOK", "REFERENCE",
        }
        expanded_keys = {k.lower() for k in (expansions or {})}
        raw_tokens = re.findall(r"[A-Za-z][A-Za-z0-9'-]*", question)
        unseen: set[str] = set()
        for idx, tok in enumerate(raw_tokens):
            clean = tok.strip("'-")
            if len(clean) < 2 or clean.upper() in ignored or clean.lower() in expanded_keys:
                continue
            is_acronym = clean.isupper() and len(clean) >= 2
            is_mixed_case = any(c.islower() for c in clean) and any(c.isupper() for c in clean[1:])
            is_mid_proper = idx > 0 and clean[0].isupper() and clean[1:].islower() and len(clean) >= 3
            if not (is_acronym or is_mixed_case or is_mid_proper):
                continue
            norm = {t for t in terms(clean) if any(ch.isalpha() for ch in t)}
            if not norm:
                continue
            for item in norm:
                if (item not in corpus_vocab
                        and not (item.endswith("s") and item[:-1] in corpus_vocab)
                        and item not in expanded_keys):
                    unseen.add(item)
        return unseen

    @staticmethod
    def _definition(question, chunk):
        cleaned = question.strip()
        intent = re.fullmatch(
            r"(?:define|what is|what are|what does|meaning of|explain|tell me about)\s+(.+?)(?:\s+mean)?\s*[?.!]?",
            cleaned,
            re.I,
        )
        procedure = re.fullmatch(r"how does (.+?) work[?.!]?", cleaned, re.I)
        candidate = (intent[1] if intent else procedure[1] if procedure else
                     cleaned.rstrip("?.!") if len(cleaned.split()) <= 3 else None)
        if not candidate:
            return None
        expanded_candidate, _ = expand_abbreviations(candidate)
        subjects = [s for s in (terms(candidate), terms(expanded_candidate)) if s]
        if not subjects:
            return None
        body = chunk.searchable_text
        if body.startswith("Chapter:") and "\n" in body:
            body = body.split("\n", 1)[1]
        for paragraph in body.split("\n\n"):
            match = DEFINITION.match(paragraph.strip())
            if not match:
                continue
            if procedure and not re.search(r"\b(?:by|returns?|predicts?|assigns?|groups?)\s+\w", match[3], re.I):
                continue
            def_expanded, _ = expand_abbreviations(match[2])
            targets = (terms(match[2]), terms(def_expanded), {"definition", match[1].lower()})
            for subject in subjects:
                if subject in targets:
                    return f"Definition {match[1]} — {match[2]}\n{match[3]}"
                for target in targets[:2]:
                    if len(subject) == len(target) and {t.rstrip("s") for t in subject} == {t.rstrip("s") for t in target}:
                        return f"Definition {match[1]} — {match[2]}\n{match[3]}"
        return None

    @staticmethod
    def _planned_calculation(question, plan, chunk):
        inputs = {}
        for binding in plan.bindings:
            quote = binding.user_quote.strip()
            expression = rf"(?<![\w.,+−-]){re.escape(quote)}(?!\w|[.,]\d|\s*(?:%|per cent\b|percent\b))"
            match = re.search(expression, question, re.I)
            if (binding.input_name in inputs or not match
                    or re.search(r"\b(?:minus|negative|plus|positive)\s+$", question[:match.start()], re.I)):
                raise GroundingError("Calculation inputs must come directly from the question.")
            try:
                inputs[binding.input_name] = parse_numeric(quote) if quote.startswith(("[", "(")) else parse_bound_scalar(quote)
            except InvalidInputs:
                raise GroundingError("Calculation binding is not an explicit numeric value.") from None
        if chunk.chunk_id.endswith(":house-price"):
            # Named user inputs are required so that a number from an
            # unrelated phrase or a different unit cannot enter the model.
            try:
                inputs = local_inputs("house-price", chunk.metadata["required_inputs"], question)
            except InvalidInputs as exc:
                return answer_from(str(exc), [chunk])
        try:
            return answer_from(calculate(chunk, inputs).working, [chunk])
        except InvalidInputs as exc:
            return answer_from(str(exc), [chunk])
