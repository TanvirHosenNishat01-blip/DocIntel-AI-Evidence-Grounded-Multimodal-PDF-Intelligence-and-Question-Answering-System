"""Combine retrieved evidence, deterministic tools, and grounded generation."""
from time import perf_counter
import re

from app.retrieval.keyword_search import terms
from app.reasoning.figure_reasoner import describe_figure, loan_answer
from app.reasoning.grounding import (
    GroundingError, INJECTION, UNKNOWN, answer_from, prompt_for, validated_support,
)
from app.reasoning.llm_provider import ProviderFailure
from app.reasoning.math_engine import (
    InvalidInputs, calculate, local_inputs, match_calculation, parse_numeric,
)
from app.reasoning.table_reasoner import table_answer

BUDGET_LIMIT = "I could not include the complete supporting evidence within the current context budget."
COMPOUND = re.compile(r"\b(?:also|in addition|as well as|and (?:what|which|how|why|who|does))\b", re.I)
DEFINITION = re.compile(r"^Definition ([1-9A]\.\d+\.\d+) \((.+?)\)\.\s+(.+)$", re.S)


class AnswerService:
    def __init__(self, retriever, provider=None):
        self.retriever = retriever
        self.provider = provider
        self.trees = {tree.figure_id: tree for tree in retriever.corpus.decision_trees}
        self.figures = {figure.figure_id: figure for figure in retriever.corpus.figure_descriptions}

    def ask(self, question: str, profile: dict | None = None):
        if profile is None:
            profile = {}
        if INJECTION.search(question):
            profile["route"] = "abstention"
            return answer_from(UNKNOWN, [])
        found = self.retriever.search(question)
        profile.update(found.profile_ms)
        if not found.evidence and found.omitted_for_budget:
            profile["route"] = "evidence_limit"
            return answer_from(BUDGET_LIMIT, [])
        evidence = found.evidence
        if not self._plausibly_relevant(question, found):
            profile["route"] = "abstention"
            return answer_from(UNKNOWN, [])

        # Exact references constrain standalone local answers. Multi-source
        # requests retain their full evidence set for provider synthesis.
        local = [chunk for chunk in evidence if not found.exact_ids or chunk.chunk_id in found.exact_ids]
        if len(found.exact_ids) <= 1 and not COMPOUND.search(question) and question.count("?") <= 1:
            for chunk in local:
                if chunk.content_type == "text":
                    result = self._definition(question, chunk)
                    if result is not None:
                        profile["route"] = "definition"
                        return answer_from(result, [chunk])
                if chunk.content_type == "figure":
                    result = self._figure(question, chunk)
                    if result is not None:
                        profile["route"] = "figure"
                        return answer_from(result, [chunk])
                if chunk.content_type == "table":
                    result = table_answer(question, chunk)
                    if result is not None:
                        profile["route"] = "table"
                        return answer_from(result, [chunk])

            linked = {key for cid in found.exact_ids for key in self.retriever.related.get(cid, [])}
            calculation_evidence = [
                chunk for chunk in evidence
                if not found.exact_ids or chunk.chunk_id in found.exact_ids | linked
            ]
            matched = match_calculation(question, calculation_evidence)
            if len(matched) == 1:
                chunk = matched[0]
                start = perf_counter()
                try:
                    supplied = local_inputs(chunk.chunk_id.rsplit(":", 1)[-1], chunk.metadata["required_inputs"], question)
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
            profile["route"] = "provider_unconfigured"
            raise ProviderFailure("provider_unconfigured")
        payload = prompt_for(question, evidence)
        started = perf_counter()
        try:
            draft = self.provider.generate(payload)
        finally:
            profile["llm"] = (perf_counter() - started) * 1000
            profile["route"] = "provider"
        support = validated_support(draft, question, evidence, found.exact_ids)

        if draft.status == "insufficient":
            return answer_from(UNKNOWN, [])
        if draft.status == "calculate":
            start = perf_counter()
            try:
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

    def _plausibly_relevant(self, question, found):
        if found.exact_ids:
            return True
        query = {term for term in terms(question) if any(ch.isalpha() for ch in term)}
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
            unseen = self._unseen_named_entities(question, corpus_vocab)
            if unseen and (best_overlap / len(query)) <= 0.60:
                return False
        return True

    @staticmethod
    def _unseen_named_entities(question: str, corpus_vocab: set[str]) -> set[str]:
        ignored = {"PDF", "AI", "ML", "JSON", "API", "HTTP", "HTML", "URL", "CSV", "SQL"}
        raw_tokens = re.findall(r"[A-Za-z][A-Za-z0-9'-]*", question)
        unseen: set[str] = set()
        for idx, tok in enumerate(raw_tokens):
            clean = tok.strip("'-")
            if len(clean) < 2 or clean.upper() in ignored:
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
                if item not in corpus_vocab and not (item.endswith("s") and item[:-1] in corpus_vocab):
                    unseen.add(item)
        return unseen

    @staticmethod
    def _definition(question, chunk):
        intent = re.fullmatch(r"(?:define|what is|what are)\s+(.+?)\s*[?.]?", question.strip(), re.I)
        if not intent:
            return None
        subject = terms(intent[1])
        body = chunk.searchable_text
        if body.startswith("Chapter:") and "\n" in body:
            body = body.split("\n", 1)[1]
        for paragraph in body.split("\n\n"):
            match = DEFINITION.match(paragraph.strip())
            if match and subject in (terms(match[2]), {"definition", match[1].lower()}):
                return match[3]
        return None

    @staticmethod
    def _planned_calculation(question, plan, chunk):
        inputs = {}
        for binding in plan.bindings:
            quote = binding.user_quote.strip()
            expression = rf"(?<![\w.,+−-]){re.escape(quote)}(?!\w|[.,]\d|\s*%)"
            if binding.input_name in inputs or not re.search(expression, question):
                raise GroundingError("Calculation inputs must come directly from the question.")
            try:
                inputs[binding.input_name] = parse_numeric(quote)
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
