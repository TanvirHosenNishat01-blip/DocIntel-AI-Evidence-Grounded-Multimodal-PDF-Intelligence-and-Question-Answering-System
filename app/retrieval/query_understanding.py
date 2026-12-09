"""Lightweight, book-grounded natural-language query understanding."""
from dataclasses import dataclass, field
import re

# Verified against Machine_Learning_Essentials.pdf (Phase 05.1 audit).
# Ambiguous abbreviations (e.g., "CV" which can mean computer vision or
# cross-validation) are intentionally NOT expanded blindly.
BOOK_ABBREVIATIONS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    ("ML", re.compile(r"\bml\b", re.I), "machine learning"),
    ("KNN", re.compile(r"\b(?:knn|k[ -]nn)\b", re.I), "k-nearest neighbours"),
    ("SVMs", re.compile(r"\bsvms\b", re.I), "support vector machines"),
    ("SVM", re.compile(r"\bsvm\b", re.I), "support vector machine"),
    ("PCA", re.compile(r"\bpca\b", re.I), "principal component analysis"),
    ("SGD", re.compile(r"\bsgd\b", re.I), "stochastic gradient descent"),
    ("RMSE", re.compile(r"\brmse\b", re.I), "root mean squared error"),
    ("MSE", re.compile(r"\bmse\b", re.I), "mean squared error"),
    ("MAE", re.compile(r"\bmae\b", re.I), "mean absolute error"),
    ("ROC", re.compile(r"\broc\b", re.I), "receiver operating characteristic"),
    ("AUC", re.compile(r"\bauc\b", re.I), "area under the ROC curve"),
    ("RBF", re.compile(r"\brbf\b", re.I), "radial basis function"),
    ("ReLU", re.compile(r"\brelu\b", re.I), "rectified linear unit"),
)

# Chapter titles from Machine_Learning_Essentials.pdf in physical order.
CHAPTER_NUMBERS: dict[int, str] = {
    1: "What Is Machine Learning?",
    2: "Foundations: Data, Probability and Optimisation",
    3: "Linear Models for Regression",
    4: "Linear Models for Classification",
    5: "Model Evaluation and Selection",
    6: "Nearest Neighbours and Naïve Bayes",
    7: "Trees, Ensembles and Support Vector Machines",
    8: "Neural Networks",
    9: "Unsupervised Learning",
}

_BOOK_NOUN = r"(?:the\s+|this\s+)?(?:reference\s+)?(?:book|textbook|document|pdf|guide|manual)"
_OVERVIEW_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(rf"^\s*(?:please\s+)?(?:talk|tell(?:\s+me)?|speak|write)\s+about\s+{_BOOK_NOUN}\s*[?.!]*$", re.I),
    re.compile(rf"^\s*what\s+(?:is|does)\s+{_BOOK_NOUN}\s+(?:about|cover|contain|teach|include|discuss)\s*[?.!]*$", re.I),
    re.compile(rf"^\s*(?:please\s+)?(?:summari[sz]e|describe|introduce|overview|give(?:\s+me)?\s+an?\s+(?:overview|summary)\s+of)\s+{_BOOK_NOUN}\s*[?.!]*$", re.I),
    re.compile(rf"^\s*what\s+(?:topics|subjects|chapters|concepts|things)\s+(?:does|are\s+in)\s+{_BOOK_NOUN}(?:\s+(?:cover|covered|include|included|discuss|discussed))?\s*[?.!]*$", re.I),
    re.compile(rf"^\s*what\s+(?:will|can)\s+(?:i|a\s+reader|readers)\s+learn\s+from\s+{_BOOK_NOUN}\s*[?.!]*$", re.I),
    re.compile(rf"^\s*(?:book|document|pdf)\s+(?:overview|summary|outline|contents|topics)\s*[?.!]*$", re.I),
    re.compile(rf"^\s*(?:list|show|what\s+are)\s+(?:the\s+)?chapters\s+(?:in|of)\s+{_BOOK_NOUN}\s*[?.!]*$", re.I),
)

_CHAPTER_SUMMARY = re.compile(
    r"^\s*(?:please\s+)?"
    r"(?:(?:summari[sz]e|overview(?:\s+of)?|give(?:\s+me)?\s+an?\s+(?:overview|summary)\s+of|"
    r"describe|explain|talk\s+about|tell(?:\s+me)?\s+about|what\s+(?:is|does))\s+)?"
    r"(?:the\s+)?(?:chapter\s+(?P<num>[1-9])\b|(?P<appendix>appendix)\b)"
    r"(?:\s+(?:summary|overview|about|cover|covers|discuss|discusses|teach|teaches))?\s*[?.!]*$",
    re.I,
)

_CHAPTER_MENTION = re.compile(r"\bchapter\s+([1-9])\b", re.I)
_QUALIFIED_CV = re.compile(r"\b(nested|stratified|k[- ]fold|leave[- ]one[- ]out)\s+cv\b", re.I)


@dataclass(frozen=True)
class QueryAnalysis:
    original: str
    normalized: str
    retrieval_query: str
    intent: str = "standard"
    chapter_target: int | str | None = None
    expansions: dict[str, str] = field(default_factory=dict)


def expand_abbreviations(text: str) -> tuple[str, dict[str, str]]:
    """Expand unambiguous, book-verified ML abbreviations while recording edits."""
    expanded = text
    applied: dict[str, str] = {}
    for canonical, pattern, replacement in BOOK_ABBREVIATIONS:
        if pattern.search(expanded):
            # Avoid duplicating the expansion if the full phrase is already written.
            if replacement.lower() not in expanded.lower():
                expanded = pattern.sub(replacement, expanded)
            applied[canonical] = replacement
    expanded, qualified = _QUALIFIED_CV.subn(r"\1 cross-validation", expanded)
    if qualified:
        applied["CV"] = "cross-validation"
    return expanded, applied


def analyze_query(question: str) -> QueryAnalysis:
    """Normalize a user query and detect broad document-level or chapter intents."""
    cleaned = " ".join(question.strip().split())
    expanded, applied = expand_abbreviations(cleaned)

    # Preserve both the original question tokens and expanded book terminology
    # so retrieval matches acronyms AND spelled-out forms.
    if applied:
        extra = " ".join(
            phrase for phrase in applied.values() if phrase.lower() not in cleaned.lower()
        )
        retrieval_query = f"{cleaned} {extra}".strip() if extra else cleaned
    else:
        retrieval_query = cleaned

    for pattern in _OVERVIEW_PATTERNS:
        if pattern.match(cleaned):
            return QueryAnalysis(
                original=question,
                normalized=expanded,
                retrieval_query=f"{retrieval_query} preface cover chapter summary machine learning essentials",
                intent="book_overview",
                expansions=applied,
            )

    chap = _CHAPTER_SUMMARY.match(cleaned)
    if chap:
        if chap.group("appendix"):
            return QueryAnalysis(
                original=question,
                normalized=expanded,
                retrieval_query=f"{retrieval_query} Practical Guide and Further Reading appendix algorithm selection checklist responsible",
                intent="chapter_summary",
                chapter_target="A",
                expansions=applied,
            )
        num = int(chap.group("num"))
        title = CHAPTER_NUMBERS[num]
        return QueryAnalysis(
            original=question,
            normalized=expanded,
            retrieval_query=f"{retrieval_query} {title} Chapter Summary",
            intent="chapter_summary",
            chapter_target=num,
            expansions=applied,
        )

    return QueryAnalysis(
        original=question,
        normalized=expanded,
        retrieval_query=retrieval_query,
        intent="standard",
        expansions=applied,
    )


def chapter_title_for(target: int | str) -> str:
    if target == "A":
        return "Practical Guide and Further Reading"
    return CHAPTER_NUMBERS[int(target)]


def extract_chapter_mentions(question: str) -> list[int]:
    return [int(m.group(1)) for m in _CHAPTER_MENTION.finditer(question)]
