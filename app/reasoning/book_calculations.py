"""Deterministic deductions from book definitions and worked examples."""
import re

from app.reasoning.grounding import GroundingError, answer_from
from app.reasoning.math_engine import (
    HANDLERS, InvalidInputs, NUMBER, display, mean, parse_bound_scalar, parse_scalar,
)

_LIST = rf"{NUMBER}(?:\s*(?:,\s*(?:and\s+)?|\band\s+){NUMBER})+"
_WORD_COUNTS = dict(zip("one two three four five six seven eight nine ten".split(), range(1, 11)))
_SIZE = r"\d+|one|two|three|four|five|six|seven|eight|nine|ten"


def _field(text, label, value, *, suffix="", before_label=None):
    # Require identical values when the same input is mentioned more than once.
    matches = {parse_scalar(m[1]) for m in re.finditer(
        rf"(?:{label})\s*(?:=|:|of\b|is\b|was\b)?\s*({value})(?![\w%]|[.,]\d){suffix}", text
    )}
    if before_label:
        matches.update(parse_scalar(m[1]) for m in re.finditer(
            rf"(?<![\w.,+−-])({value})\s+(?:{before_label})\b", text
        ))
    if len(matches) > 1:
        raise InvalidInputs("Please give one value for each input.")
    return next(iter(matches), None)


def _items(text, label):
    connector = r"(?:=|:|(?:starts?|begins?|are|is)\s+(?:at|with)\b|at\b|of\b|are\b)"
    match = re.search(rf"(?:{label})\s*{connector}?\s*[\[(]?({_LIST})", text)
    if not match:
        return None
    result = [parse_scalar(value.strip()) for value in re.split(r",\s*(?:and\s+)?|\s+and\s+", match[1])]
    if len(result) > 256:
        raise InvalidInputs("Please supply at most 256 values.")
    return result


def _math_fields(question):
    q = question.casefold()
    # Only rules with fixed semantics are applied to supplied inputs.
    if (re.search(r"\b(?:medical test|prevalence|base rate)\b", q) and "positive" in q
            and re.search(r"posterior|true cases|actually (?:ill|have)|really (?:ill|have)|case given", q)):
        return "medical", q
    if "specificity" in q and ("flag" in q or "predicted positive" in q):
        return "specificity", q
    if ("k-nearest" in q or "k-nn" in q) and ("regression" in q or "unweighted" in q) and "prediction" in q:
        return "neighbours", q
    if "fully connected" in q and re.search(r"\b(?:weights|biases|parameters)\b", q):
        return "network", q
    if "k-means" in q and re.search(r"\b(?:one|first|single|1)\s+(?:round|iteration|update|step)\b", q):
        return "centroids", q
    if re.search(r"\bleave[- ]one[- ]out\b", q) and re.search(r"\b(?:fits?|models?|training)\b", q):
        return "leave_one_out", q
    if "epoch" in q and "batch size" in q and re.search(r"\b(?:updates|batches)\b", q):
        return "batch", q
    return None, q


def find_rule(question, evidence, *, compound=False):
    if not re.search(r"\d|\b(?:one|two|three|four|five|six|seven|eight|nine|ten)\b", question, re.I):
        return None
    kind, q = _math_fields(question)
    if compound and (kind != "leave_one_out" or not re.search(
            r"and how many (?:observations|examples|samples|records) (?:go into|are used in) each fit\?*$", q)):
        return None
    anchors = {
        "medical": ("2.2 ", "worked_example", "medical test"),
        "specificity": ("5.3 ", "table", "specificity"),
        "neighbours": ("6.1 ", "text", "average of their targets"),
        "network": ("8.1 ", "figure", "fully connected"),
        "centroids": ("9.1 ", "text", "nearest centroid"),
        "leave_one_out": ("5.2 ", "text", "leave-one-out"),
        "batch": ("8.3 ", "text", "batch size"),
    }
    if kind is None:
        return None
    section, evidence_type, phrase = anchors[kind]
    source = next((c for c in evidence if c.section.startswith(section)
                   and c.content_type == evidence_type and phrase in c.searchable_text.casefold()), None)
    if source is None and kind == "specificity":
        source = next((c for c in evidence if c.section.startswith(section) and c.content_type == "formula"
                       and c.chunk_id.endswith(":specificity")), None)
    return (kind, source) if source is not None and _eligible(kind, q) else None


def _eligible(kind, q):
    if kind == "network":
        return bool(re.search(r"\b(?:one|a|1) hidden layer\b", q)
                    and not re.search(r"without\s+bias|no\s+bias|\b(?:shared|sparse|convolutional)\b", q))
    if kind == "centroids":
        return bool(re.search(r"\b(?:1d|one-dimensional|on a line)\b", q))
    if kind == "neighbours":
        return not re.search(r"\b(?:distance[- ]weighted|weighted average|weighted prediction|classification)\b", q)
    return True


def derived_answer(question, rule):
    kind, source = rule
    try:
        result = _OPERATIONS[kind](question.casefold())
    except InvalidInputs as error:
        return answer_from(str(error), [source])
    return answer_from(result, [source]) if result is not None else None


def _medical(q, supplied=None):
    if supplied is None:
        positive = _field(q, r"\b(?:sensitivity|true[- ]positive rate)\b", NUMBER + r"\s*%?")
        prior = _field(q, r"\b(?:prevalence|base rate|prior(?: probability)?)\b", NUMBER + r"\s*%?")
        wrong = _field(q, r"\bfalse[- ]positive rate\b", NUMBER + r"\s*%?")
    else:
        positive, prior, wrong = (supplied[name] for name in RULE_INPUTS["medical"])
    if None in (positive, prior, wrong):
        return None
    if not all(0 <= v <= 1 for v in (positive, prior, wrong)):
        raise InvalidInputs("Give each probability as a fraction from zero to one or as a percentage.")
    tp, fp = prior * positive, (1 - prior) * wrong
    if not tp + fp:
        raise InvalidInputs("There are no positive tests under those assumptions.")
    return (f"True positives per person = {display(prior)} × {display(positive)} = {display(tp)}. "
            f"False positives = (1 − {display(prior)}) × {display(wrong)} = {display(fp)}. "
            f"Bayes: P(case | positive) = {display(tp)} / {display(tp + fp)} ≈ {100 * tp / (tp + fp):.4f}%.")


def _specificity(q, supplied=None):
    if supplied is None:
        total = _field(q, r"\b(?:total|saw|tested|examined)\b", NUMBER)
        actual = _field(q, r"\b(?:actual positives|actual frauds|of which)\b", NUMBER,
                        before_label=r"actual (?:positives|frauds)")
        predicted = _field(q, r"\b(?:flagged|predicted positives)\b", NUMBER)
        detected = _field(q, r"\b(?:true positives|including)\b", NUMBER, before_label=r"true positives")
    else:
        total, actual, predicted, detected = (supplied[name] for name in RULE_INPUTS["specificity"])
    if None in (total, actual, predicted, detected):
        return None
    if any(v < 0 or v != v.to_integral_value() for v in (total, actual, predicted, detected)):
        raise InvalidInputs("Counts must be nonnegative integers.")
    fp, tn = predicted - detected, total - actual - predicted + detected
    if min(fp, tn, actual - detected, total - actual, total - predicted) < 0:
        raise InvalidInputs("The supplied class and flag counts are inconsistent.")
    value = HANDLERS["specificity"](tn, fp)
    return (f"False positives = {predicted} − {detected} = {fp}. "
            f"True negatives = {total} − {actual} − {fp} = {tn}. "
            f"Specificity = TN / (TN + FP) = {tn} / {tn + fp} ≈ {value * 100:.4f}%.")


def _neighbours(q, supplied=None):
    values = supplied["targets"] if supplied is not None else _items(q, r"\b(?:targets|target values|neighbou?rs' values)\b")
    if values is None:
        return None
    k = _field(q, r"\bk\s*=", NUMBER)
    if k is not None and k != len(values):
        raise InvalidInputs("The number of target values must match k.")
    return f"Mean of the neighbour targets = ({' + '.join(map(display, values))}) / {len(values)} = {display(mean(values))}."


def _network(q, supplied=None):
    def width(suffix):
        matches = {int(v) if v.isdecimal() else _WORD_COUNTS[v]
                   for v in re.findall(rf"\b({_SIZE})\s+{suffix}", q)}
        return matches.pop() if len(matches) == 1 else None
    if supplied is None:
        inputs = width(r"inputs?\b")
        outputs = width(r"outputs?(?:\s+units?)?\b")
        hidden = re.search(rf"\b(?:one|a|1) hidden layer\s+(?:of|with)\s+({_SIZE})\s+units?\b", q)
        if inputs is None or outputs is None or hidden is None:
            return None
        h = int(hidden[1]) if hidden[1].isdecimal() else _WORD_COUNTS[hidden[1]]
    else:
        sizes = [supplied[name] for name in RULE_INPUTS["network"]]
        if any(v != v.to_integral_value() for v in sizes):
            raise InvalidInputs("Layer sizes must be integers.")
        inputs, h, outputs = map(int, sizes)
    if min(inputs, h, outputs) <= 0 or max(inputs, h, outputs) > 1_000_000:
        raise InvalidInputs("Supply positive layer sizes of at most one million units.")
    w1, w2 = inputs * h, h * outputs
    return (f"Weights = {inputs} × {h} + {h} × {outputs} = {w1} + {w2} = {w1+w2}. "
            f"Biases = {h} + {outputs} = {h+outputs}. Total = {w1+w2+h+outputs} trainable parameters.")


def _centroids(q, supplied=None):
    if supplied is None:
        centres = _items(q, r"\b(?:centres|centers|centroids)\b")
        points = _items(q, r"\b(?:points|observations|values)\b")
    else:
        centres, points = supplied["centres"], supplied["points"]
    if centres is None or points is None:
        return None
    if len(set(centres)) != len(centres):
        raise InvalidInputs("Supply distinct starting centres.")
    groups = [[] for _ in centres]
    for point in points:
        distances = [abs(point - centre) for centre in centres]
        nearest = min(distances)
        if distances.count(nearest) != 1:
            raise InvalidInputs("A point is tied between centres. Specify a tie-breaking rule.")
        groups[distances.index(nearest)].append(point)
    if not all(groups):
        raise InvalidInputs("A cluster is empty. Specify how to reinitialise its centre.")
    return "Assign to the nearest centre, then take each group mean. " + " ".join(
        f"Centre {display(c)} receives {display(g)} and moves to {display(mean(g))}."
        for c, g in zip(centres, groups, strict=True)
    )


def _sample_size(q):
    return _field(q, r"(?<![\w.])", NUMBER, suffix=r"\s+(?:examples|observations|samples|records)\b")


def _leave_one_out(q, supplied=None):
    n = supplied["sample_count"] if supplied is not None else _sample_size(q)
    if n is None:
        return None
    if n < 2 or n != n.to_integral_value():
        raise InvalidInputs("Leave-one-out requires an integer sample count of at least two.")
    return f"Leave one observation out for each fit. With {n} observations, train {n} models on {n} − 1 = {n-1} observations per fit."


def _batch(q, supplied=None):
    if supplied is None:
        n, size = _sample_size(q), _field(q, r"\bbatch size\b", NUMBER)
    else:
        n, size = supplied["sample_count"], supplied["batch_size"]
    if None in (n, size):
        return None
    if min(n, size) <= 0 or any(v != v.to_integral_value() for v in (n, size)):
        raise InvalidInputs("Example count and batch size must be positive integers.")
    count, remainder = divmod(n, size)
    if remainder:
        return (f"{n} ÷ {size} gives {count} full batches and {remainder} leftover examples. "
                f"That is {count+1} updates if the final partial batch is used, or {count} if it is dropped.")
    return f"One epoch covers all {n} examples. {n} ÷ {size} = {count} batches, so {count} updates."


_OPERATIONS = {"medical": _medical, "specificity": _specificity, "neighbours": _neighbours,
               "network": _network, "centroids": _centroids, "leave_one_out": _leave_one_out, "batch": _batch}

_SAMPLE_ROLE = r"examples|observations|samples|records|training set"
RULE_INPUTS = {
    "medical": {"sensitivity": r"sensitivity|true[- ]positive rate", "prior": r"prevalence|base rate|prior",
                "false_positive_rate": r"false[- ]positive rate"},
    "specificity": {"total": r"total|tested|saw|examined|transactions|payments",
                    "actual_positive": r"actual|of which|really|fraudulent", "predicted_positive": r"flagged|predicted positives",
                    "true_positive": r"true positives|including|correctly flagged"},
    "neighbours": {"targets": r"targets?|values|labels"},
    "network": {"inputs": r"inputs?", "hidden": r"hidden", "outputs": r"outputs?"},
    "centroids": {"centres": r"centres|centers|centroids", "points": r"points|observations|values"},
    "leave_one_out": {"sample_count": _SAMPLE_ROLE},
    "batch": {"sample_count": _SAMPLE_ROLE, "batch_size": r"batch size"},
}
_VECTOR_INPUTS = {"targets", "centres", "points"}
_VALUE = re.compile(rf"(?<![\w.+−-])(?P<value>(?:(?:minus|negative|plus|positive)\s+)?"
                    rf"(?:{NUMBER}|zero|{_SIZE})(?:\s*(?:%|per cent\b|percent\b))?)(?![\w%]|\.\d)", re.I)


def planned_derivation(question, plan, source):
    fields = RULE_INPUTS[plan.operation]
    values = {}
    occupied = set()
    for binding in plan.bindings:
        field, quote = binding.input_name, binding.user_quote.strip()
        spans = list(re.finditer(rf"(?<!\w){re.escape(quote)}(?!\w)", question))
        if field in values or field not in fields or len(spans) != 1 or not re.search(
                rf"\b(?:{fields[field]})\b", quote, re.I):
            raise GroundingError("Each calculation input needs one literal, role-labelled passage from the question.")
        phrase = re.sub(r"\b(?:one|a|1) hidden layer\b", "hidden layer", quote, flags=re.I) if field == "hidden" else quote
        matches = _VALUE.findall(phrase)
        span = set(range(spans[0].start(), spans[0].end()))
        vector = field in _VECTOR_INPUTS
        if occupied & span or not matches or len(matches) > 256 or (not vector and len(matches) != 1):
            raise GroundingError("Each calculation input must have its own explicit values.")
        if plan.operation != "medical" and any(re.search(r"%|percent|per cent", m, re.I) for m in matches):
            raise GroundingError("This book rule requires unscaled numbers or counts, not percentages.")
        try:
            parsed = [parse_bound_scalar(value) for value in matches]
        except InvalidInputs:
            raise GroundingError("Calculation bindings must contain literal numeric values.") from None
        values[field] = parsed if vector else parsed[0]
        occupied.update(span)
    if missing := fields.keys() - values.keys():
        return missing_inputs(source, missing)
    try:
        return answer_from(_OPERATIONS[plan.operation](question.casefold(), values), [source])
    except InvalidInputs as error:
        return answer_from(str(error), [source])


def missing_inputs(source, names):
    labels = [name.replace("_", " ") for name in sorted(names)]
    return answer_from("Please identify the values for " + ", ".join(labels) + ".", [source])
