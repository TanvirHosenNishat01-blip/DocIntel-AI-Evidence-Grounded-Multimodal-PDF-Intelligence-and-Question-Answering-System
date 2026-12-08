"""BM25 tokenization for labels, technical terms, numbers, and negations."""
import re
import unicodedata

import numpy as np
from rank_bm25 import BM25Okapi

TOKENS = re.compile(r"[a-z]?\d+(?:\.\d+)+|\d+(?:[.,]\d+)?%?|[a-z]+\d*|[≤≥=<>+×÷−²³]", re.I)
ALIASES = {
    "neighbours": "neighbors", "neighbour": "neighbor", "optimisation": "optimization",
    "regularisation": "regularization", "standardisation": "standardization",
    "generalisation": "generalization", "labelled": "labeled", "sets": "set",
    "weights": "weight", "scales": "scale", "scaling": "scale",
    "reduces": "reduce", "reduced": "reduce", "reducing": "reduce",
    "needs": "need", "needed": "need", "requires": "require", "required": "require",
    "handles": "handle", "handled": "handle",
}
STOP = set("a an the of to is it for in on at as with and or be are from by how what which when where "
           "could can would should does do did this that about according book pdf figure table section "
           "explain show tell give calculate compute please me you use using".split())


def tokenize(text: str) -> list[str]:
    folded = "".join(c for c in unicodedata.normalize("NFKD", text.casefold())
                     if not unicodedata.combining(c))
    folded = re.sub(r"\bk[ -]nn\b", "k-nearest neighbors", folded)
    folded = re.sub(r"['’]s\b", "", folded)
    return [ALIASES.get(token, token) for token in TOKENS.findall(folded)]


def terms(text: str) -> set[str]:
    return set(tokenize(text)) - STOP


class KeywordIndex:
    def __init__(self, chunks):
        self.ids = [c.chunk_id for c in chunks]
        self.model = BM25Okapi([tokenize(c.searchable_text) for c in chunks])

    def search(self, question: str, limit: int) -> list[str]:
        # Keep common terms in the index. Drop only question boilerplate
        # when scoring a query, and retain negations and formula symbols.
        tokens = [word for word in tokenize(question) if word not in STOP]
        scores = self.model.get_scores(tokens) if tokens else np.zeros(len(self.ids))
        ranked = sorted(zip(self.ids, scores), key=lambda pair: (-pair[1], pair[0]))
        return [chunk_id for chunk_id, score in ranked if score > 0][:limit]
