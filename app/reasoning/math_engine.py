"""Allowlisted deterministic calculations linked to audited formula chunks."""
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal, DecimalException, localcontext
import re

from app.ingestion.phase02_schemas import KnowledgeChunk

D = Decimal
NUMBER = r"[+\-−]?(?:\d{1,3}(?:,\d{3})+|\d+|(?=\.\d))(?:\.\d+)?(?:[eE][+\-]?\d{1,3})?"
NUMBER_TOKEN = re.compile(NUMBER)
HOUSE_EXPRESSION = "40 + 2.1 * area_m2 - 1.5 * age_years"


class InvalidInputs(ValueError):
    pass


def number(value) -> Decimal:
    if isinstance(value, bool):
        raise InvalidInputs("Use a finite number.")
    try:
        result = D(str(value).replace(",", "").replace("−", "-").strip())
    except DecimalException as exc:
        raise InvalidInputs("Use a finite number.") from exc
    if not result.is_finite() or (result and not -30 <= result.adjusted() <= 30):
        raise InvalidInputs("Use finite values within the supported numerical range.")
    return result


def display(value) -> str:
    if isinstance(value, list):
        return "[" + ", ".join(display(x) for x in value) + "]"
    if not value:
        return "0"
    if value.adjusted() > 18 or value.adjusted() < -8:
        return f"{value:.10g}"
    precise = f"{value:.12f}".rstrip("0").rstrip(".")
    return "0" if precise == "-0" else precise


def positive(value, name):
    if value <= 0:
        raise InvalidInputs(f"{name} must be positive.")
    return value


def nonnegative(value, name):
    if value < 0:
        raise InvalidInputs(f"{name} must be nonnegative.")
    return value


def probability(value):
    if not 0 <= value <= 1:
        raise InvalidInputs("Probabilities must be between 0 and 1.")
    return value


def aligned(x, y):
    if len(x) != len(y):
        raise InvalidInputs("Vectors must have equal length.")
    return zip(x, y, strict=True)


def mean(values):
    return sum(values) / len(values)


def sigmoid(z):
    # Branch before exponentiation, so a large negative score cannot overflow.
    if abs(z) > 100:
        return D(1) if z > 0 else D(0)
    e = (-abs(z)).exp()
    return 1 / (1 + e) if z >= 0 else e / (1 + e)


def bayes(likelihood, prior, evidence_probability):
    joint = probability(likelihood) * probability(prior)
    evidence = positive(probability(evidence_probability), "Evidence probability")
    if joint > evidence or evidence > joint + 1 - prior:
        raise InvalidInputs("The likelihood, prior, and evidence probability are inconsistent.")
    return joint / evidence


def expectation(value_i, probability_i):
    pairs = list(aligned(value_i, probability_i))
    if abs(sum(probability(p) for _, p in pairs) - 1) > D("1e-12"):
        raise InvalidInputs("The input probabilities must sum to one.")
    return sum(x * p for x, p in pairs)


def accuracy(tp, tn, total):
    if tp + tn > total:
        raise InvalidInputs("True positives plus true negatives cannot exceed the total.")
    return (tp + tn) / positive(total, "Total count")


def harmonic(precision, recall):
    return 2 * probability(precision) * probability(recall) / positive(precision + recall, "Precision plus recall")


def odds(p):
    return probability(p) / positive(1 - p, "Complement probability")


def gradient(weights, learning_rate, gradient):
    rate = positive(learning_rate, "Learning rate")
    if isinstance(weights, list) and isinstance(gradient, list):
        return [w - rate * g for w, g in aligned(weights, gradient)]
    if isinstance(weights, list) or isinstance(gradient, list):
        raise InvalidInputs("Weights and gradient must both be scalars or aligned vectors.")
    return weights - rate * gradient


def house_price(area_m2, age_years):
    return D("40") + D("2.1") * positive(area_m2, "Floor area") - D("1.5") * nonnegative(age_years, "Age")


def information_gain(parent_impurity, child_count_i, child_impurity_i, total_count):
    if sum(child_count_i) != total_count:
        raise InvalidInputs("Child counts must sum to the parent count.")
    weighted = sum(c * nonnegative(i, "Child impurity") for c, i in aligned(child_count_i, child_impurity_i))
    return nonnegative(parent_impurity, "Parent impurity") - weighted / positive(total_count, "Parent count")


def vote(votes_for_class, k):
    if votes_for_class > k:
        raise InvalidInputs("Votes for a class cannot exceed the number of neighbours.")
    return votes_for_class / positive(k, "Neighbour count")


def r_squared(explained, total):
    if explained > total:
        raise InvalidInputs("Explained variation cannot exceed total variation.")
    return explained / positive(total, "Total variation")


HANDLERS: dict[str, Callable] = {
    "linear-regression": lambda intercept, weight, feature: intercept + weight * feature,
    "multiple-regression": lambda intercept, weight_i, feature_i: intercept + sum(w * x for w, x in aligned(weight_i, feature_i)),
    "house-price": house_price,
    "residual": lambda target, prediction: target - prediction,
    "mse": lambda residual_i: mean([r * r for r in residual_i]),
    "rmse": lambda mse: nonnegative(mse, "MSE").sqrt(),
    "mae": lambda residual_i: mean([abs(r) for r in residual_i]),
    "r-squared": r_squared,
    "bayes-theorem": bayes,
    "gradient-descent": gradient,
    "euclidean-distance": lambda x_i, y_i: sum((x - y) ** 2 for x, y in aligned(x_i, y_i)).sqrt(),
    "sigmoid": sigmoid,
    "accuracy": accuracy,
    "precision": lambda tp, fp: tp / positive(tp + fp, "Predicted-positive count"),
    "recall": lambda tp, fn: tp / positive(tp + fn, "Actual-positive count"),
    "specificity": lambda tn, fp: tn / positive(tn + fp, "Actual-negative count"),
    "f1": harmonic,
    "dot-product": lambda x_i, y_i: sum(x * y for x, y in aligned(x_i, y_i)),
    "expected-value": expectation,
    "variance": lambda value_i, mean_value: mean([(value - mean_value) ** 2 for value in value_i]),
    "standard-deviation": lambda variance: nonnegative(variance, "Variance").sqrt(),
    "standardisation": lambda value, training_mean, training_std: (value - training_mean) / positive(training_std, "Training standard deviation"),
    "odds": odds,
    "log-odds": lambda odds: positive(odds, "Odds").ln(),
    "cross-validation-mean": lambda score_i: mean(score_i),
    "manhattan-distance": lambda x_i, y_i: sum(abs(x - y) for x, y in aligned(x_i, y_i)),
    "neighbour-vote": vote,
    "information-gain": information_gain,
    "within-cluster-ss": lambda distance_to_centroid_i: sum(nonnegative(x, "Distance") ** 2 for x in distance_to_centroid_i),
}

VECTOR_FIELDS = {
    "x_i", "y_i", "weight_i", "feature_i", "residual_i", "value_i", "probability_i",
    "score_i", "child_count_i", "child_impurity_i", "distance_to_centroid_i",
}
MIXED_FIELDS = {"weights", "gradient"}
COUNT_FIELDS = {"tp", "tn", "fp", "fn", "total", "votes_for_class", "k", "child_count_i", "total_count"}

ALIASES = {
    "house-price": r"house[ -]price|price .*house|house .*price|price .*\b(?:floor area|m²|m2|square metres|square meters)\b|\bhouse\b.*(?:worth|valued)",
    "multiple-regression": r"multiple (?:linear )?regression",
    "linear-regression": r"single.feature linear regression|linear regression|linear model",
    "residual": r"\bresidual\b",
    "mse": r"\bmse\b|mean squared error",
    "rmse": r"\brmse\b|root mean squared error",
    "mae": r"\bmae\b|mean absolute error",
    "r-squared": r"\br[ -]?squared\b|\br[²2]|coefficient of determination",
    "bayes-theorem": r"bayes.{0,2} theorem|bayesian posterior|posterior probability",
    "gradient-descent": r"gradient descent",
    "euclidean-distance": r"euclidean distance",
    "manhattan-distance": r"manhattan distance",
    "sigmoid": r"sigmoid",
    "accuracy": r"\baccuracy\b",
    "precision": r"\bprecision\b",
    "recall": r"\brecall\b",
    "specificity": r"\bspecificity\b",
    "f1": r"\bf1\b",
    "dot-product": r"dot product",
    "expected-value": r"expected value",
    "variance": r"\bvariance\b",
    "standard-deviation": r"standard deviation",
    "standardisation": r"standardi[sz](?:ation|e)",
    "log-odds": r"log[ -]odds",
    "odds": r"\bodds\b",
    "cross-validation-mean": r"cross.validation.*(?:mean|score)|(?:mean|score).*cross.validation",
    "neighbour-vote": r"vote fraction",
    "information-gain": r"information gain",
    "within-cluster-ss": r"within.cluster sum of squares",
}

FIELD_ALIASES = {
    "feature": "feature(?: value)?|x", "weight": "weight|coefficient|slope",
    "target": "target|actual(?: value)?|observed", "prediction": "prediction|predicted(?: value)?",
    "weight_i": "weights|coefficients", "feature_i": "features|inputs",
    "x_i": "x|first (?:point|vector)", "y_i": "y|second (?:point|vector)",
    "residual_i": "residuals|errors", "value_i": "values", "probability_i": "probabilities",
    "posterior": "posterior", "p": "p|probability", "z": "z|score",
    "evidence_probability": "evidence probability|marginal(?: probability)?",
    "tp": "tp|true positives?", "tn": "tn|true negatives?",
    "fp": "fp|false positives?", "fn": "fn|false negatives?",
    "weights": "weights?|current weights?", "score_i": "scores|fold scores",
    "distance_to_centroid_i": "distances", "k": "k|number of neighbours",
    "parent_impurity": "parent impurity|impurity of the parent",
    "child_impurity_i": "child impurities|child group impurities",
    "child_count_i": "child counts|child sizes|child group sizes",
    "total_count": "total count|total examples|total sample count",
}


@dataclass
class Calculation:
    value: Decimal | list[Decimal]
    working: str


def _inputs_for(formula_id, required, supplied):
    values = {}
    for name, value in supplied.items():
        if name not in required and name not in {"tp", "tn", "fp", "fn", "total", "mse",
                                                 "residual_i", "residual_variation"}:
            raise InvalidInputs(f"Unexpected input {name}.")
        if isinstance(value, list):
            if not 1 <= len(value) <= 256 or name not in VECTOR_FIELDS | MIXED_FIELDS:
                raise InvalidInputs(f"Invalid vector for {name}.")
            values[name] = [number(x) for x in value]
        else:
            if name in VECTOR_FIELDS:
                raise InvalidInputs(f"Supply {name} as a vector.")
            values[name] = number(value)
        if name in COUNT_FIELDS:
            counts = values[name] if isinstance(values[name], list) else [values[name]]
            if any(v < 0 or v != v.to_integral_value() for v in counts):
                raise InvalidInputs("Counts must be nonnegative integers.")
    counts = {"tp", "tn", "fp", "fn"}
    if counts <= values.keys():
        total = sum(values[name] for name in counts)
        if "total" in values and total != values["total"]:
            raise InvalidInputs("Confusion-matrix counts do not add up to the total.")
        values.setdefault("total", total)
    elif "total" in values and sum(values.get(name, 0) for name in counts) > values["total"]:
        raise InvalidInputs("Confusion-matrix counts exceed the total.")
    if formula_id == "f1":
        if {"tp", "fp"} <= values.keys():
            precision = HANDLERS["precision"](values["tp"], values["fp"])
            if "precision" in values and values["precision"] != precision:
                raise InvalidInputs("Precision conflicts with the confusion-matrix counts.")
            values.setdefault("precision", precision)
        if {"tp", "fn"} <= values.keys():
            recall = HANDLERS["recall"](values["tp"], values["fn"])
            if "recall" in values and values["recall"] != recall:
                raise InvalidInputs("Recall conflicts with the confusion-matrix counts.")
            values.setdefault("recall", recall)
    if formula_id == "rmse" and "residual_i" in values:
        mse = HANDLERS["mse"](values["residual_i"])
        if "mse" in values and values["mse"] != mse:
            raise InvalidInputs("MSE conflicts with the supplied residuals.")
        values.setdefault("mse", mse)
    if formula_id == "r-squared" and {"residual_variation", "total_variation"} <= values.keys():
        explained = values["total_variation"] - nonnegative(values["residual_variation"], "Residual variation")
        if "explained_variation" in values and values["explained_variation"] != explained:
            raise InvalidInputs("Explained variation conflicts with the supplied variation values.")
        values.setdefault("explained_variation", explained)
    if formula_id == "variance" and {"value_i", "mean_value"} <= values.keys():
        actual_mean = mean(values["value_i"])
        tolerance = max(D("1e-6"), abs(actual_mean) * D("1e-2"))
        if abs(values["mean_value"] - actual_mean) > tolerance:
            raise InvalidInputs("Supplied mean_value conflicts with the mean of value_i.")
    missing = [name for name in required if name not in values]
    if missing:
        raise InvalidInputs("Please provide " + ", ".join(name.replace("_", " ") for name in missing) + ".")
    return values


def calculate(chunk: KnowledgeChunk, supplied: dict) -> Calculation:
    key = chunk.chunk_id.rsplit(":", 1)[-1]
    handler = HANDLERS.get(key)
    if chunk.content_type != "formula" or not handler:
        raise InvalidInputs("The selected evidence has no audited calculation handler.")
    required = chunk.metadata["required_inputs"]
    expression = chunk.metadata["normalized_expression"]
    if key == "house-price" and expression != HOUSE_EXPRESSION:
        raise InvalidInputs("The fitted house-price coefficients could not be verified.")
    try:
        with localcontext() as context:
            context.prec = 32
            values = _inputs_for(key, required, supplied)
            value = handler(*(values[name] for name in required))
            if key == "house-price":
                area, age = (values[name] for name in required)
                dollars = value * 1000
                return Calculation(dollars, f"Price = 40 + 2.1 × {display(area)} − 1.5 × {display(age)} "
                                   f"= {display(value)} thousand dollars, or ${dollars:,.2f}.")
            substitutions = ", ".join(f"{name} = {display(val)}" for name, val in values.items())
            if key == "dot-product":
                left, right = (values[name] for name in required)
                products = [display(a * b) for a, b in zip(left, right, strict=True)]
                substitutions += f". Individual products = [{', '.join(products)}]"
            units = chunk.metadata["units"].get("result", "")
            approx = "≈" if key == "sigmoid" or any(
                display(x) != str(x) and x != D(display(x))
                for x in (value if isinstance(value, list) else [value])
            ) else "="
            return Calculation(value, f"{chunk.metadata['formula_name']}: {expression}. "
                               f"Using {substitutions}, result {approx} {display(value)} ({units}).")
    except DecimalException as exc:
        raise InvalidInputs("The calculation is outside the supported numeric range.") from exc


def parse_numeric(text: str):
    text = text.strip()
    if text.startswith(("(", "[")) and text.endswith((")", "]")):
        # Vector commas are delimiters. Use plain ungrouped numbers in vectors.
        cells = text[1:-1].split(",")
        if not cells or any(not cell.strip() for cell in cells):
            raise InvalidInputs("Please provide a nonempty numeric vector.")
        return [parse_scalar(cell.strip()) for cell in cells]
    return parse_scalar(text)


def parse_scalar(text: str) -> Decimal:
    if not re.fullmatch(NUMBER + r"\s*%?", text):
        raise InvalidInputs("Please supply explicit numeric values.")
    return number(text.rstrip("%").strip()) / (100 if text.endswith("%") else 1)


def parse_bound_scalar(text: str) -> Decimal:
    """Parse literal scalar bindings without evaluating expressions."""
    value = " ".join(text.casefold().split())
    value = re.sub(r"\s+per cent$|\s+percent$", "%", value)
    if match := re.fullmatch(r"(?:(minus|negative|plus|positive)\s+)?(.+)", value):
        sign, value = match.groups()
        words = "zero one two three four five six seven eight nine ten".split()
        percent = "%" if value.endswith("%") else ""
        if value.removesuffix("%") in words:
            value = str(words.index(value.removesuffix("%"))) + percent
        if sign and value.startswith(("-", "−", "+")):
            raise InvalidInputs("Supply a numeric sign once.")
        return parse_scalar(("-" if sign in {"minus", "negative"} else "") + value)
    raise InvalidInputs("Supply a literal numeric value.")


def _single_match(question: str, pattern: str):
    values = {match.group("value") for match in re.finditer(pattern, question, flags=re.I)}
    parsed = [parse_numeric(value) for value in sorted(values)]
    if parsed and any(value != parsed[0] for value in parsed):
        raise InvalidInputs("Several conflicting values were provided. Please specify a single input.")
    return parsed[0] if parsed else None


def house_sale_price(question: str) -> Decimal | None:
    label = r"\b(?:sold for|actual sale price(?:\s+(?:is|was|of))?|sale price(?:\s+(?:is|was|of))?)\s*[:=]?\s*"
    price = _single_match(question, rf"{label}\$\s*(?P<value>{NUMBER})(?!\w|[.,]\d)")
    dollars = _single_match(question, rf"{label}(?P<value>{NUMBER})\s+dollars?\b")
    if price is not None and dollars is not None and price != dollars:
        raise InvalidInputs("Several conflicting sale prices were provided.")
    return price if price is not None else dollars


def local_inputs(key: str, required: list[str], question: str) -> dict:
    if key == "house-price":
        if re.search(r"\b(?:sq\.?\s*(?:ft|feet)|square feet|ft²|ft2|acres?|hectares?|months?)\b", question, re.I):
            raise InvalidInputs("Please give the area in square metres and the age in years.")
        if re.search(r"\b(?:intercept|coefficient|weights?|slope)\b", question, re.I):
            raise InvalidInputs("The fitted book example uses fixed coefficients. For a different model, specify a regression calculation separately.")
        area = _single_match(question, rf"(?P<value>{NUMBER})\s*(?:m²|m2|m\^2|sq\.?\s*m|square meters?|square metres?)\b")
        age = _single_match(question, rf"(?P<value>{NUMBER})\s*[- ]?\s*(?:years?|yrs?)\b")
        return {k: v for k, v in {"area_m2": area, "age_years": age}.items() if v is not None}
    extras = {"tp", "tn", "fp", "fn", "total"} if key in {"accuracy", "precision", "recall", "f1", "specificity"} else set()
    if key == "rmse":
        extras.add("residual_i")
    if key == "r-squared":
        extras.add("residual_variation")
    supplied = {}
    for field in dict.fromkeys([*required, *sorted(extras)]):
        alias = FIELD_ALIASES.get(field, field.replace("_", "[_ -]"))
        scalar = NUMBER + r"\s*%?"
        vector = r"\[[^\[\]]{1,400}\]|\([^()]{1,400}\)"
        pattern = vector if field in VECTOR_FIELDS else (rf"{vector}|{scalar}" if field in MIXED_FIELDS else scalar)
        value = _single_match(
            question,
            rf"\b(?:{alias})\b\s*(?:=|:|\bis\b|\bare\b|\bequals?\b|\bequal to\b|\bof\b)?\s*(?P<value>{pattern})(?!\w|\.\d)",
        )
        if value is not None:
            supplied[field] = value
    if key in {"euclidean-distance", "manhattan-distance", "dot-product"} and not supplied:
        pairs = re.findall(r"\([^()]+,[^()]+\)|\[[^\[\]]+,[^\[\]]+\]", question)
        if len(pairs) == 2:
            supplied = dict(zip(("x_i", "y_i"), map(parse_numeric, pairs), strict=True))
    if key == "sigmoid" and not supplied:
        spoken = re.search(rf"\bscore\s+(?:of\s+|is\s+)?(minus|negative|plus|positive)\s+({NUMBER})"
                           r"(?!\w|\.\d)", question, re.I)
        match = re.search(
            rf"\bsigmoid(?:\s*\(\s*({NUMBER})\s*\)|\s+(?:of|at|for)\s+({NUMBER})(?!\w|\.\d))",
            question,
            re.I,
        )
        if spoken:
            magnitude = parse_scalar(spoken[2])
            if magnitude < 0 or spoken[2].startswith(("+", "−", "-")):
                raise InvalidInputs("Please provide the sign of the score once.")
            supplied["z"] = -magnitude if spoken[1].lower() in {"minus", "negative"} else magnitude
        elif match:
            supplied["z"] = parse_scalar(match[1] or match[2])
    if key == "information-gain":
        pair = rf"({NUMBER})\s*(?:,|\band\b)\s*({NUMBER})(?!\w|\.\d)"
        for field, phrase in (("child_impurity_i", r"children\s+(?:have\s+)?impurit(?:y|ies)(?:\s+of)?"),
                              ("child_count_i", r"(?:contain|have)\s+")):
            if field not in supplied and (match := re.search(rf"\b{phrase}\s*{pair}", question, re.I)):
                supplied[field] = [parse_scalar(text) for text in match.groups()]
        if "total_count" not in supplied and "child_count_i" in supplied:
            explicit = _single_match(question, rf"\bof (?:the )?(?P<value>{NUMBER})\s+examples?\b")
            supplied["total_count"] = explicit if explicit is not None else sum(supplied["child_count_i"])
    return supplied


def match_calculation(question: str, evidence: list[KnowledgeChunk]) -> list[KnowledgeChunk]:
    intent = re.search(r"\b(?:calculate|compute|predict|evaluate|find|estimate|price|residual)\b", question, re.I)
    if not intent and not NUMBER_TOKEN.search(question):
        return []
    candidates = {chunk.chunk_id.rsplit(":", 1)[-1]: chunk for chunk in evidence if chunk.content_type == "formula"}
    found = [key for key, pattern in ALIASES.items() if key in candidates and re.search(pattern, question, re.I)]
    # Explicit measures take precedence over their component names. F1 can
    # take precision and recall as inputs, and RMSE can take an MSE.
    precedence = {"house-price": {"linear-regression", "multiple-regression"},
                  "multiple-regression": {"linear-regression"}, "f1": {"precision", "recall"},
                  "rmse": {"mse", "residual"}, "mae": {"residual"}, "mse": {"residual"},
                  "log-odds": {"odds"}, "standard-deviation": {"variance"}}
    suppressed = set().union(*(precedence.get(key, set()) for key in found))
    return [candidates[key] for key in found if key not in suppressed]
