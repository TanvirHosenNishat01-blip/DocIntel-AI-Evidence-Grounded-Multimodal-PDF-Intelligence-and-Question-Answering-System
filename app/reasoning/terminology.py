"""Bengali terminology drawn from the audited book's technical vocabulary."""
from collections import Counter
import re

TERMS_BN = {
    "convergence": "অভিসরণ", "divergence": "অভিসরণ থেকে বিচ্যুতি", "loss function": "ক্ষতি ফাংশন",
    "cost function": "ব্যয় ফাংশন", "gradient": "গ্রেডিয়েন্ট", "learning rate": "শেখার হার",
    "bias": "বায়াস", "variance": "ভ্যারিয়েন্স", "residual": "অবশিষ্ট ত্রুটি",
    "regularisation": "রেগুলারাইজেশন", "overfitting": "ওভারফিটিং", "underfitting": "আন্ডারফিটিং",
    "generalisation": "নতুন ডেটায় কার্যকারিতা", "precision": "প্রিসিশন", "recall": "রিকল",
    "specificity": "স্পেসিফিসিটি", "information gain": "তথ্য লাভ", "entropy": "এনট্রপি",
    "probability": "সম্ভাবনা", "decision boundary": "সিদ্ধান্তসীমা",
    "nearest neighbours": "নিকটতম প্রতিবেশী", "centroid": "কেন্দ্রক", "support vectors": "সাপোর্ট ভেক্টর",
}

# These short phrases have domain-specific modal or directional meanings. The
# translator must retain auditable placeholders instead of rewriting them.
_LOCKED = {
    "may oscillate or diverge": "দোদুল্যমান হতে পারে বা অভিসারিত না হয়ে বিচ্যুত হতে পারে",
    "may diverge": "অভিসারিত না হয়ে বিচ্যুত হতে পারে",
    "can diverge": "অভিসারিত না হয়ে বিচ্যুত হতে পারে",
    "does not converge": "অভিসারিত হয় না",
    "diverge": "অভিসারিত না হয়ে বিচ্যুত হওয়া",
    "exactly zero": "ঠিক শূন্য",
    "approximately zero": "আনুমানিক শূন্য",
    "strictly greater than": "এর চেয়ে অবশ্যই বেশি",
    "strictly less than": "এর চেয়ে অবশ্যই কম",
    "greater than or equal to": "এর চেয়ে বেশি বা সমান",
    "less than or equal to": "এর চেয়ে কম বা সমান",
    "correlation does not imply causation": "সহসম্পর্ক কার্যকারণ প্রমাণ করে না",
}
_LOCKED_PATTERN = re.compile(r"\b(?:" + "|".join(
    re.escape(word) for word in sorted(_LOCKED, key=len, reverse=True)
) + r")\b", re.I)
_TOKEN = re.compile(r"\[\[D\d+\]\]")
_OPERATOR = re.compile(r"[≤≥=<>≈×÷−]|(?<!\w)[+-](?=\d|\s)")
_POLARITY = (
    (r"\b(?:not|never|without)\b", r"না|নয়|নেই|ছাড়া"),
    (r"\b(?:increase|increases|increasing|rises?|rising)\b", r"বাড়|বৃদ্ধি|ঊর্ধ্ব"),
    (r"\b(?:decrease|decreases|decreasing|falls?|falling|descend|declines?)\b", r"কম|হ্রাস|নিম্ন"),
    (r"\b(?:must|required)\b", r"অবশ্যই|প্রয়োজন|দরকার|বাধ্যতামূলক|করতে হবে|হতেই হবে"),
)


def locked_translation(source: str) -> tuple[str, dict[str, str]]:
    slots = {}

    def replace(match):
        slot = f"[[D{len(slots)}]]"
        slots[slot] = _LOCKED[match[0].casefold()]
        return slot

    return _LOCKED_PATTERN.sub(replace, source), slots


def restore_translation(text: str, slots: dict[str, str]) -> str | None:
    if Counter(_TOKEN.findall(text)) != Counter(slots.keys()):
        return None
    return _TOKEN.sub(lambda match: slots[match[0]], text)


def preserves_markers(source: str, masked_source: str, candidate: str) -> bool:
    if Counter(_OPERATOR.findall(source)) != Counter(_OPERATOR.findall(candidate)):
        return False
    return all(not re.search(en, masked_source, re.I) or re.search(bn, candidate)
               for en, bn in _POLARITY)


# A presentation vocabulary for already verified table cells. Missing terms
# go to the guarded prose translator rather than being guessed.
_TABLE_TERMS = {
    "penalty on weights": "ওজনের ওপর পেনাল্টি",
    "sum of squares": "বর্গের যোগফল",
    "sum of absolute values": "পরম মানের যোগফল",
    "direct formula available": "সরাসরি সূত্র পাওয়া যায়",
    "sets weights exactly to zero": "ওজন ঠিক শূন্য করে",
    "handles correlated features": "সহসম্পর্কযুক্ত ফিচার সামলানো",
    "well": "ভালোভাবে",
    "keeps one, drops others": "একটি রাখে, অন্যগুলো বাদ দেয়",
    "main benefit": "প্রধান সুবিধা",
    "stability": "স্থিতিশীলতা",
    "simplicity": "সরলতা",
    "feature selection": "ফিচার নির্বাচন",
    "yes": "হ্যাঁ", "no": "না", "none": "নেই",
}
_TABLE_PAIR = re.compile(r"([^—\n]+) — ([^:\n]+): ([^\n]+?)\. ([^:\n]+): ([^\n]+)\.")
_TABLE_POSITIVE = re.compile(r"([^:\n]+): ([^()\n]+) \(yes\)\.")
_LABEL_WORDS = re.compile(r"\b(?:table|figure|definition|chapter|equation)\s+[A-Z]?\d+(?:\.\d+)*", re.I)
_WORDS = re.compile(r"[\u0980-\u09ff]+|[a-z]+(?:-[a-z]+)*", re.I)
_TECH_WORDS = re.compile(r"\b(?:" + "|".join(
    re.escape(term) for term in sorted(TERMS_BN, key=len, reverse=True)
) + r"|KNN|k-NN|SVM|PCA|ReLU|Lasso|Ridge|Gemini)\b", re.I)


def bengali_prose(candidate: str) -> bool:
    """Require a Bengali explanation, discounting citation labels and terminology."""
    full = []
    for paragraph in re.split(r"\n\s*\n", candidate):
        words = _WORDS.findall(_TECH_WORDS.sub("", _LABEL_WORDS.sub("", paragraph)))
        bn = sum("\u0985" <= word[0] <= "\u09f1" for word in words)
        if len(words) >= 8 and bn * 5 < len(words) * 2:
            return False
        full.append((bn, len(words) - bn))
    return sum(bn for bn, _ in full) >= 2 and sum(bn for bn, _ in full) * 5 >= sum(
        bn + latin for bn, latin in full
    ) * 2


def localize_table_text(answer: str) -> str | None:
    """Render known labels and cells, preserving the live table's column order."""
    def term(text):
        return _TABLE_TERMS.get(text.strip().casefold())

    if positive := _TABLE_POSITIVE.fullmatch(answer):
        label = term(positive[1])
        if label:
            return f"{label} এমন পদ্ধতি: {positive[2]}।"

    rendered = []
    for line in answer.splitlines():
        match = _TABLE_PAIR.fullmatch(line)
        if not match:
            return None
        label, first, last = map(term, (match[1], match[3], match[5]))
        if not all((label, first, last)):
            return None
        rendered.append(f"{label} — {match[2]}: {first}। {match[4]}: {last}।")
    return "\n".join(rendered) or None
