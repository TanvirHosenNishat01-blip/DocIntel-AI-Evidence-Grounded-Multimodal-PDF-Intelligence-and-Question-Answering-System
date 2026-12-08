"""Source-limited decision tree traversal and saved figure descriptions."""
from decimal import Decimal
from math import inf, nextafter
import re

from app.ingestion.multimodal_assets import evaluate_decision_tree
from app.reasoning.math_engine import InvalidInputs, NUMBER, parse_scalar

INCOME = re.compile(
    rf"\bincome\s*(?:is\s+|of\s+|[:=]\s*)?(?P<op>above|over|greater than|below|under|less than|at most|at least|>=|<=|[<>])?"
    rf"\s*(?P<value>{NUMBER})\s*(?P<scale>k\b|thousand\b)?", re.I,
)
DEBT = re.compile(
    rf"\bdebt[ -]ratio\s*(?:is\s+|of\s+|[:=]\s*)?"
    rf"(?P<op>above|over|greater than|below|under|less than|at most|at least|>=|<=|[<>])?"
    rf"\s*(?P<value>{NUMBER}\s*%?)",
    re.I,
)
GUARANTOR = re.compile(
    r"\b(?:has|with|without|no|lacks|having|has no|does not have|doesn['’]t have|do not have|don['’]t have)"
    r"\s+(?:a\s+|any\s+)?guarantor\b|"
    r"\bguarantor\s*(?:=|:|is)?\s*\b(?:yes|no|true|false)\b",
    re.I,
)


def describe_figure(question, description) -> str | None:
    if not re.search(r"\b(?:describe|summari[sz]e|what (?:does|is|do) .*show)\b", question, re.I):
        return None
    answer = description.factual_visual_description
    if description.ambiguities_and_limitations:
        answer += " Source caveat: " + " ".join(description.ambiguities_and_limitations)
    return answer


def loan_answer(question, tree) -> str | None:
    income = list(INCOME.finditer(question))
    debt = list(DEBT.finditer(question))
    guarantor = GUARANTOR.findall(question)
    intent = re.search(r"\b(?:approve|approved|reject|rejected|outcome|decision|qualify|traverse)\b", question, re.I)
    if not intent and not (income and (debt or guarantor)):
        return None

    if re.search(r"[$€£]|\b(?:usd|eur|gbp|currency conversion)\b", question, re.I):
        return "The figure gives its income threshold in thousands with no currency specified. Please give the income on that scale."

    fields = {
        node.condition.feature: node.condition.threshold
        for node in tree.nodes if node.condition
    }
    inputs = {}
    notes = {}
    try:
        if income:
            threshold = Decimal(str(fields["income_k"]))
            parsed = set()
            for match in income:
                value = parse_scalar(match["value"])
                if not match["scale"]:
                    value /= 1000
                if value < 0:
                    raise InvalidInputs("Income must be nonnegative.")
                op = (match["op"] or "").lower()
                if op in {"above", "over", "greater than", ">"} and value >= threshold:
                    snapshot, note = nextafter(float(threshold), inf), f"income stated as above {value:g}k"
                elif op in {"below", "under", "less than", "at most", "<", "<="} and value <= threshold:
                    snapshot, note = float(threshold), f"income stated as at most {value:g}k"
                elif op in {"at least", ">="} and value > threshold:
                    snapshot, note = nextafter(float(threshold), inf), f"income stated as at least {value:g}k"
                elif op:
                    raise InvalidInputs("The stated income range straddles the decision threshold. Please give a more precise income.")
                else:
                    snapshot, note = _tree_number(value, threshold), f"income {value:g}k"
                parsed.add((snapshot, note))
            if len(parsed) != 1:
                raise InvalidInputs("Please give a single income value or range.")
            inputs["income_k"], notes["income_k"] = parsed.pop()

        # Find the actual branch before requiring or validating a secondary input.
        need_debt = inputs.get("income_k", 0) > fields["income_k"]
        if income and need_debt and debt:
            debt_threshold = Decimal(str(fields["debt_ratio"]))
            parsed = set()
            for match in debt:
                ratio = parse_scalar(match["value"])
                if not 0 <= ratio <= 1:
                    raise InvalidInputs("Debt ratio must be between 0 and 1. Use a fraction or an explicit percentage.")
                op = (match["op"] or "").lower()
                if op in {"above", "over", "greater than", ">"} and ratio >= debt_threshold:
                    snapshot, note = nextafter(float(debt_threshold), inf), f"debt ratio stated as above {ratio:g}"
                elif op in {"below", "under", "less than", "at most", "<", "<="} and ratio <= debt_threshold:
                    snapshot, note = float(debt_threshold), f"debt ratio stated as at most {ratio:g}"
                elif op in {"at least", ">="} and ratio > debt_threshold:
                    snapshot, note = nextafter(float(debt_threshold), inf), f"debt ratio stated as at least {ratio:g}"
                elif op:
                    raise InvalidInputs("The stated debt ratio range straddles the decision threshold. Please give a more precise debt ratio.")
                else:
                    snapshot, note = _tree_number(ratio, debt_threshold), f"debt ratio {ratio:g}"
                parsed.add((snapshot, note))
            if len(parsed) != 1:
                raise InvalidInputs("Please give a single debt ratio.")
            inputs["debt_ratio"], notes["debt_ratio"] = parsed.pop()
        if income and not need_debt and guarantor:
            parsed = set()
            for phrase in guarantor:
                parsed.add(not re.search(r"\b(?:no|false|without|lacks|not)\b|n['’]t\b", phrase, re.I))
            if len(parsed) != 1:
                raise InvalidInputs("Please clarify whether the applicant has a guarantor.")
            inputs["has_guarantor"] = parsed.pop()
            notes["has_guarantor"] = "guarantor present" if inputs["has_guarantor"] else "no guarantor"

        trace = evaluate_decision_tree(tree, inputs)
    except InvalidInputs as exc:
        return str(exc)
    except KeyError as exc:
        message = str(exc.args[0])
        for name, prompt in {
            "income_k": "Please provide the income so I can choose the first branch.",
            "debt_ratio": "Income is on the high-income branch. Please provide the debt ratio.",
            "has_guarantor": "Income is on the lower-income branch. Please say whether the applicant has a guarantor.",
        }.items():
            if name in message:
                return prompt
        raise

    by_id = {node.node_id: node for node in tree.nodes}
    steps = []
    for node_id, branch in zip(trace["visited_nodes"][:-1], trace["branches"], strict=True):
        condition = by_id[node_id].condition
        steps.append(f"{condition.printed_question} {branch.capitalize()} ({notes[condition.feature]}).")
    return f"{trace['outcome']}. " + " ".join(steps)


def _tree_number(value: Decimal, threshold: Decimal) -> float:
    # Preserve the exact decimal side of a threshold if non-equal values
    # round to the same binary float as the Phase 02 evaluator's threshold.
    converted = float(value)
    if value > threshold and converted == float(threshold):
        return nextafter(converted, inf)
    return converted
