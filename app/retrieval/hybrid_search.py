"""Fuse retrieval ranks and assemble complete, deduplicated evidence."""
from dataclasses import dataclass
from json import dumps
import re
from time import perf_counter

from app.ingestion.chunker import lookup_by_label
from app.ingestion.phase02_schemas import KnowledgeChunk
from app.retrieval.keyword_search import KeywordIndex, terms

LABEL = re.compile(r"\b(Table|Figure|Definition|Equation|Section)\s+\(?([A1-9]\.\d+(?:\.\d+)?)\)?|\(([1-9]\.\d+\.\d+)\)", re.I)
RRF_K = 60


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


class HybridRetriever:
    def __init__(self, corpus, embedder, store, settings):
        self.corpus = corpus
        self.embedder = embedder
        self.store = store
        self.settings = settings
        self.by_id = {chunk.chunk_id: chunk for chunk in corpus.chunks}
        self.keywords = KeywordIndex(corpus.chunks)
        self.term_sets = {chunk.chunk_id: terms(chunk.searchable_text) for chunk in corpus.chunks}
        self.corpus_vocab = set().union(*self.term_sets.values()) if self.term_sets else set()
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
            kind, number, bare = match.groups()
            if bare or kind.lower() == "equation":
                matches.extend(chunk.chunk_id for chunk in lookup_by_label(self.corpus, f"({bare or number})"))
            elif kind.lower() == "section":
                prefix = number.upper() + " "
                matches.extend(chunk.chunk_id for chunk in self.corpus.chunks
                               if chunk.section.startswith(prefix) and chunk.content_type == "text")
            else:
                matches.extend(chunk.chunk_id for chunk in lookup_by_label(self.corpus, f"{kind} {number}"))
        return list(dict.fromkeys(matches))

    def search(self, question: str) -> RetrievalResult:
        started = perf_counter()
        vector = self.embedder.query(question)
        embedded = perf_counter()
        scored_semantic = self.store.search_scored(vector, self.settings.semantic_candidates)
        semantic = [cid for cid, _ in scored_semantic]
        max_semantic = scored_semantic[0][1] if scored_semantic else 0.0
        semantic_done = perf_counter()
        lexical = self.keywords.search(question, self.settings.lexical_candidates)
        lexical_done = perf_counter()
        explicit = self.exact_matches(question)

        def parents(ranking):
            return list(dict.fromkeys(self.parent(cid).chunk_id for cid in ranking))

        exact = parents(explicit)
        fused = reciprocal_rank_fusion(parents(semantic), parents(lexical))
        ranked = list(dict.fromkeys(exact + fused))
        if len(exact) > self.settings.retrieval_top_k:
            return RetrievalResult([], set(exact), self._profile(started, embedded, semantic_done, lexical_done),
                                   True, ranked, max_semantic)
        if ranked:
            query_terms = terms(question)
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
                                           True, ranked, max_semantic)
                continue
            evidence.append(chunk)
            budget -= size
            if len(evidence) == self.settings.retrieval_top_k:
                break
        return RetrievalResult(
            evidence, set(exact), self._profile(started, embedded, semantic_done, lexical_done),
            omitted, ranked, max_semantic,
        )

    @staticmethod
    def _profile(started, embedded, semantic_done, lexical_done):
        return {
            "query_embedding": (embedded - started) * 1000,
            "semantic": (semantic_done - embedded) * 1000,
            "bm25": (lexical_done - semantic_done) * 1000,
            "hybrid": (perf_counter() - started) * 1000,
        }
