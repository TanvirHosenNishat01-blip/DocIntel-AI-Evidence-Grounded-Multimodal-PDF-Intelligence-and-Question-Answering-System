"""Fuse retrieval ranks and assemble complete, deduplicated evidence."""
from dataclasses import dataclass
from json import dumps
import re
from time import perf_counter

from app.ingestion.chunker import lookup_by_label
from app.ingestion.phase02_schemas import KnowledgeChunk
from app.retrieval.keyword_search import KeywordIndex, terms, tokenize
from app.retrieval.query_understanding import QueryAnalysis, analyze_query, chapter_title_for, extract_chapter_mentions

LABEL = re.compile(
    r"\b(?P<kind>Tables?|Figures?|Definitions?|Equations?|Sections?)\s+"
    r"(?P<nums>\(?[A1-9]\.\d+(?:\.\d+)?\)?(?:\s*(?:,|and|&)\s*\(?[A1-9]\.\d+(?:\.\d+)?\)?)*)"
    r"|\((?P<bare>[1-9]\.\d+\.\d+)\)",
    re.I,
)
_LABEL_NUM = re.compile(r"[A1-9]\.\d+(?:\.\d+)?")
RRF_K = 60
PAIRED_TOPICS = re.compile(
    r"\bboth ([\w-]+(?: [\w-]+){0,2}) and ([\w-]+(?: [\w-]+){0,2}) "
    r"(?:get|use|reduce|increase|have|need|learn|work|are)\b", re.I,
)


def reciprocal_rank_fusion(*rankings: list[str]) -> list[str]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for position, item in enumerate(dict.fromkeys(ranking), 1):
            scores[item] = scores.get(item, 0.0) + 1 / (RRF_K + position)
    return sorted(scores, key=lambda item: (-scores[item], item))


@dataclass
class RetrievalResult:
    evidence: list[KnowledgeChunk]
    exact_ids: set[str]
    profile_ms: dict[str, float]
    omitted_for_budget: bool
    ranked_ids: list[str]
    max_semantic_score: float = 0.0
    query_analysis: QueryAnalysis | None = None


class HybridRetriever:
    def __init__(self, corpus, embedder, store, settings):
        self.corpus = corpus
        self.embedder = embedder
        self.store = store
        self.settings = settings
        self.by_id = {chunk.chunk_id: chunk for chunk in corpus.chunks}
        self.keywords = KeywordIndex(corpus.chunks)
        self.term_sets = {chunk.chunk_id: terms(chunk.searchable_text) for chunk in corpus.chunks}
        # Retain full tokenized vocabulary (including structural terms like
        # "section", "table", "chapter") so entity checks never false-abstain on them.
        self.corpus_vocab = {tok for chunk in corpus.chunks for tok in tokenize(chunk.searchable_text)}
        self.related = {}
        for edge in corpus.relationships:
            if edge.source_id in self.by_id and edge.target_id in self.by_id and edge.relationship_type != "parent_child":
                self.related.setdefault(edge.source_id, []).append(edge.target_id)
                self.related.setdefault(edge.target_id, []).append(edge.source_id)

    def parent(self, item: str) -> KnowledgeChunk:
        chunk = self.by_id[item]
        return self.by_id[chunk.parent_chunk_id] if chunk.parent_chunk_id else chunk

    def exact_matches(self, question: str) -> list[str]:
        matches = []
        for match in LABEL.finditer(question):
            bare = match.group("bare")
            if bare:
                matches.extend(chunk.chunk_id for chunk in lookup_by_label(self.corpus, f"({bare})"))
                continue
            kind = match.group("kind").rstrip("sS").lower()
            for number in _LABEL_NUM.findall(match.group("nums")):
                if kind == "equation":
                    matches.extend(chunk.chunk_id for chunk in lookup_by_label(self.corpus, f"({number})"))
                elif kind == "section":
                    prefix = number.upper() + " "
                    matches.extend(chunk.chunk_id for chunk in self.corpus.chunks
                                   if chunk.section.startswith(prefix) and chunk.content_type == "text")
                else:
                    matches.extend(chunk.chunk_id for chunk in lookup_by_label(self.corpus, f"{kind.capitalize()} {number}"))
        return list(dict.fromkeys(matches))

    def overview_chunks(self, analysis: QueryAnalysis) -> list[str]:
        if analysis.intent == "book_overview":
            preferred = [
                c.chunk_id for c in self.corpus.chunks
                if not c.parent_chunk_id and c.section in {"Preface", "Cover"}
            ]
            # Put Preface first (most informative overview), then Cover.
            preferred.sort(key=lambda cid: (0 if "preface" in cid else 1, cid))
            return preferred
        if analysis.intent == "chapter_summary" and analysis.chapter_target is not None:
            title = chapter_title_for(analysis.chapter_target)
            if analysis.chapter_target == "A":
                return [
                    c.chunk_id for c in self.corpus.chunks
                    if not c.parent_chunk_id and c.chapter == title
                    and c.content_type in {"text", "table"}
                ][:4]
            summaries = [
                c.chunk_id for c in self.corpus.chunks
                if not c.parent_chunk_id and c.chapter == title
                and ("chapter-summary" in c.chunk_id or "Chapter Summary" in c.searchable_text)
            ]
            if summaries:
                return summaries
            return [
                c.chunk_id for c in self.corpus.chunks
                if not c.parent_chunk_id and c.chapter == title and c.content_type == "text"
            ][:2]
        return []

    def search(self, question: str) -> RetrievalResult:
        started = perf_counter()
        analysis = analyze_query(question)
        retrieval_text = analysis.retrieval_query
        vector = self.embedder.query(retrieval_text)
        embedded = perf_counter()
        scored_semantic = self.store.search_scored(vector, self.settings.semantic_candidates)
        semantic = [cid for cid, _ in scored_semantic]
        max_semantic = scored_semantic[0][1] if scored_semantic else 0.0
        semantic_done = perf_counter()
        lexical = self.keywords.search(retrieval_text, self.settings.lexical_candidates)
        lexical_done = perf_counter()
        explicit = self.exact_matches(question)
        overview = self.overview_chunks(analysis)

        def parents(ranking):
            return list(dict.fromkeys(self.parent(cid).chunk_id for cid in ranking))

        exact = parents(explicit)
        fused = reciprocal_rank_fusion(parents(semantic), parents(lexical))
        ranked = list(dict.fromkeys(exact + parents(overview) + fused))
        if not exact and (pair := PAIRED_TOPICS.search(question)):
            # Give each explicit comparison subject one candidate. Append the
            # other fused results within the existing cap and byte budget.
            focus = []
            for subject in pair.groups():
                ids = parents(self.keywords.search(subject, self.settings.lexical_candidates))
                if ids and any(terms(subject) <= self.term_sets[cid] for cid in ids):
                    focus.append(next(cid for cid in ids if terms(subject) <= self.term_sets[cid]))
            ranked = list(dict.fromkeys(focus + ranked))
        if not exact and len(extract_chapter_mentions(question)) == 1 and re.search(r"\band\s+what\b", question, re.I):
            title = chapter_title_for(extract_chapter_mentions(question)[0])
            matching = next((cid for cid in ranked if self.by_id[cid].chapter == title and self.by_id[cid].content_type == "text"), None)
            if matching:
                ranked = list(dict.fromkeys(ranked[:2] + [matching] + ranked[2:]))
        if len(exact) > self.settings.retrieval_top_k:
            return RetrievalResult([], set(exact), self._profile(started, embedded, semantic_done, lexical_done),
                                   True, ranked, max_semantic, analysis)
        if ranked:
            query_terms = terms(retrieval_text)
            related = {
                self.parent(cid).chunk_id for candidate in ranked[:3]
                for cid in self.related.get(candidate, [])
            } - set(ranked[:3])
            relevant = [cid for cid in related if len(query_terms & self.term_sets[cid]) >= 2]
            relevant.sort(key=lambda cid: (-len(query_terms & self.term_sets[cid]), cid))
            ranked = list(dict.fromkeys(ranked[:3] + relevant[:1] + ranked[3:]))

        evidence = []
        budget = self.settings.evidence_char_budget
        omitted = False
        for cid in ranked:
            chunk = self.by_id[cid]
            # Account for JSON string escaping, IDs and the supplied type.
            size = len(dumps({"id": cid, "type": chunk.content_type, "content": chunk.searchable_text},
                             ensure_ascii=False)) + 4
            if size > budget:
                if len(evidence) < self.settings.retrieval_top_k:
                    omitted = True
                if cid in exact or not evidence:
                    return RetrievalResult([], set(exact), self._profile(started, embedded, semantic_done, lexical_done),
                                           True, ranked, max_semantic, analysis)
                continue
            evidence.append(chunk)
            budget -= size
            if len(evidence) == self.settings.retrieval_top_k:
                break
        return RetrievalResult(
            evidence, set(exact), self._profile(started, embedded, semantic_done, lexical_done),
            omitted, ranked, max_semantic, analysis,
        )

    @staticmethod
    def _profile(started, embedded, semantic_done, lexical_done):
        return {
            "query_embedding": (embedded - started) * 1000,
            "semantic": (semantic_done - embedded) * 1000,
            "bm25": (lexical_done - semantic_done) * 1000,
            "hybrid": (perf_counter() - started) * 1000,
        }
