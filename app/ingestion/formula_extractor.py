"""Source-linked registry of calculations expressed or defined by the book."""

from dataclasses import dataclass

import pymupdf

from app.ingestion.text_extractor import source_region
from app.schemas import FormulaContent, FormulaRecord


@dataclass(frozen=True)
class Rule:
    key: str
    name: str
    page: int
    anchor: str
    original: str | None
    normalized: str
    inputs: dict[str, str]
    units: dict[str, str]
    restrictions: str
    equation: tuple[str, float, float] | None = None
    inline: bool = False


TARGET = {"result": "same units as the target"}
DIMENSIONLESS = {"result": "dimensionless"}
COUNTS = {
    "tp": "true positive count", "tn": "true negative count",
    "fp": "false positive count", "fn": "false negative count",
}

RULES = (
    Rule("dot-product", "Dot product", 10, "Dot product.",
         None, "sum(x_i * y_i for each i)",
         {"x_i": "element i of the first vector", "y_i": "element i of the second vector"},
         {"result": "product of component units"}, "Align vectors of equal length and compatible component units."),
    Rule("bayes-theorem", "Bayes’ theorem", 11, "Definition 2.2.1",
         "P(hypothesis | evidence) = (P(evidence | hypothesis) × P(hypothesis)) / P(evidence)",
         "likelihood * prior / evidence_probability",
         {"likelihood": "P(evidence | hypothesis)", "prior": "P(hypothesis)",
          "evidence_probability": "P(evidence)"},
         DIMENSIONLESS, "Evidence probability must be positive. All inputs are probabilities.",
         ("2.2.1", 370, 401)),
    Rule("expected-value", "Expected value", 11, "Expected value.",
         None, "sum(value_i * probability_i for each i)",
         {"value_i": "possible value i", "probability_i": "probability of value i"},
         {"result": "same units as the random variable"},
         "This summation represents the book's weighting rule for a discrete distribution with a finite mean."),
    Rule("variance", "Variance", 11, "Variance and standard deviation.",
         None, "mean((value_i - mean_value) ** 2)",
         {"value_i": "value for each equally weighted repetition", "mean_value": "mean of the values"},
         {"result": "squared units of the observed value"},
         "Use nonempty, equally weighted observations. This is a mean squared distance, with no inferred sample correction."),
    Rule("standard-deviation", "Standard deviation", 11, "Variance and standard deviation.",
         None, "sqrt(variance)", {"variance": "variance of the observed values"},
         {"result": "same units as the observed value"}, "Use a nonnegative variance."),
    Rule("gradient-descent", "Gradient descent update", 13, "Definition 2.3.2",
         "new weights = old weights − learning rate × gradient",
         "weights - learning_rate * gradient",
         {"weights": "current weights", "learning_rate": "step size",
          "gradient": "objective gradient at the current weights"},
         {"result": "same units as the weights"},
         "Apply elementwise to aligned weights and gradient. Use a positive learning rate.",
         ("2.3.1", 136, 154)),
    Rule("linear-regression", "Single-feature linear regression", 15, "Intercept.",
         "predicted value = intercept + weight × feature", "intercept + weight * feature",
         {"intercept": "prediction at feature zero", "weight": "learned weight",
          "feature": "input feature value"},
         TARGET, "Use the units and preprocessing used to fit the weight.",
         ("3.1.1", 427, 447)),
    Rule("multiple-regression", "Multiple linear regression", 15, "Definition 3.1.1",
         None, "intercept + sum(weight_i * feature_i for each i)",
         {"intercept": "prediction at all-zero features", "weight_i": "weight for feature i",
          "feature_i": "value of feature i"},
         TARGET, "Pair each learned weight with the corresponding feature."),
    Rule("residual", "Signed regression residual", 15, "Residual.",
         None, "target - prediction",
         {"target": "true target value", "prediction": "model prediction"},
         TARGET, "Use the same target scale for both values."),
    Rule("mse", "Mean squared error", 15, "Mean squared error.",
         None, "mean(residual_i ** 2)",
         {"residual_i": "signed residual for each example"},
         {"result": "squared target units"}, "Requires a nonempty set of residuals."),
    Rule("house-price", "Fitted house-price model", 16, "Worked Example: Reading a fitted model",
         "40 + 210 − 30 = 220 thousand dollars", "40 + 2.1 * area_m2 - 1.5 * age_years",
         {"area_m2": "floor area of the house", "age_years": "age of the house"},
         {"area_m2": "m²", "age_years": "years", "result": "thousands of dollars"},
         "Use the coefficients from this worked example. The 70 m², 5-year query is a different input from the printed worked example.",
         inline=True),
    Rule("rmse", "Root mean squared error", 18, "RMSE and MAE.",
         None, "sqrt(mse)", {"mse": "mean squared error for the evaluated residuals"},
         TARGET, "MSE is nonnegative and computed over a nonempty set."),
    Rule("mae", "Mean absolute error", 18, "RMSE and MAE.",
         None, "mean(abs(residual_i))", {"residual_i": "signed residual for each example"},
         TARGET, "Requires a nonempty set of residuals."),
    Rule("r-squared", "Coefficient of determination", 19, "Coefficient of determination.",
         None, "explained_variation / total_variation",
         {"explained_variation": "variation explained relative to the always-predict-the-mean baseline",
          "total_variation": "total target variation"},
         DIMENSIONLESS, "Total variation must be nonzero. The book describes the fraction and its interpretation in prose."),
    Rule("standardisation", "Feature standardisation", 18, "Standardisation.",
         None, "(value - training_mean) / training_std",
         {"value": "feature value", "training_mean": "feature mean on the training set",
          "training_std": "feature standard deviation on the training set"},
         DIMENSIONLESS, "Training standard deviation must be positive. Apply training statistics to later data."),
    Rule("sigmoid", "Sigmoid", 20, "Sigmoid function.",
         "sigmoid(z) = 1 / (1 + e⁻ᶻ)", "1 / (1 + exp(-z))",
         {"z": "real-valued score"}, DIMENSIONLESS, "Output is strictly between 0 and 1 for finite real scores.",
         ("4.1.1", 429, 461)),
    Rule("odds", "Odds from probability", 20, "Odds and log-odds.",
         None, "p / (1 - p)", {"p": "probability of the event"},
         DIMENSIONLESS, "Require 0 ≤ p < 1 for finite odds."),
    Rule("log-odds", "Natural log-odds", 20, "Odds and log-odds.",
         None, "ln(odds)", {"odds": "probability divided by its complement"},
         DIMENSIONLESS, "Require strictly positive, finite odds."),
    Rule("cross-validation-mean", "Mean cross-validation score", 24, "Definition 5.2.1",
         None, "mean(score_i)",
         {"score_i": "validation score for held-out fold i"},
         {"result": "same units as the fold scores"}, "Use comparable scores, one for each fold."),
    Rule("accuracy", "Accuracy", 26, "Table 5.3.2",
         "(TP + TN) / all", "(tp + tn) / total",
         {"tp": COUNTS["tp"], "tn": COUNTS["tn"], "total": "total number of predictions"},
         DIMENSIONLESS, "Total count must be positive."),
    Rule("precision", "Precision", 26, "Table 5.3.2",
         "TP / (TP + FP)", "tp / (tp + fp)",
         {key: COUNTS[key] for key in ("tp", "fp")},
         DIMENSIONLESS, "There must be at least one predicted positive."),
    Rule("recall", "Recall", 26, "Table 5.3.2",
         "TP / (TP + FN)", "tp / (tp + fn)",
         {key: COUNTS[key] for key in ("tp", "fn")},
         DIMENSIONLESS, "There must be at least one actual positive."),
    Rule("specificity", "Specificity", 26, "Table 5.3.2",
         "TN / (TN + FP)", "tn / (tn + fp)",
         {key: COUNTS[key] for key in ("tn", "fp")},
         DIMENSIONLESS, "There must be at least one actual negative."),
    Rule("f1", "F1 score", 26, "Table 5.3.2",
         "harmonic mean of precision and recall", "2 * precision * recall / (precision + recall)",
         {"precision": "positive predictive fraction", "recall": "true positive fraction"},
         DIMENSIONLESS, "Require defined precision and recall with a positive sum."),
    Rule("euclidean-distance", "Euclidean distance", 30, "Euclidean, Manhattan and cosine distance.",
         None, "sqrt(sum((x_i - y_i) ** 2 for each i))",
         {"x_i": "coordinate i of the first point", "y_i": "coordinate i of the second point"},
         {"result": "coordinate units on a common scale"}, "Use aligned coordinates on comparable scales."),
    Rule("manhattan-distance", "Manhattan distance", 30, "Euclidean, Manhattan and cosine distance.",
         None, "sum(abs(x_i - y_i) for each i)",
         {"x_i": "coordinate i of the first point", "y_i": "coordinate i of the second point"},
         {"result": "coordinate units on a common scale"}, "Use aligned coordinates on comparable scales."),
    Rule("neighbour-vote", "Nearest-neighbour vote fraction", 30, "Worked Example: Classifying a new customer",
         "four in five", "votes_for_class / k",
         {"votes_for_class": "neighbours voting for the class", "k": "number of neighbours"},
         DIMENSIONLESS, "Require positive k and a vote count between zero and k. The book treats this as rough confidence.",
         inline=True),
    Rule("information-gain", "Information gain", 34, "Definition 7.1.2",
         None, "parent_impurity - sum(child_count_i * child_impurity_i) / total_count",
         {"parent_impurity": "impurity before the split", "child_count_i": "number of samples in child i",
          "child_impurity_i": "impurity of child i", "total_count": "number of samples in parent"},
         {"result": "units of the chosen impurity measure"}, "Children partition a nonempty parent. Use the same impurity measure."),
    Rule("within-cluster-ss", "Within-cluster sum of squares", 43, "Within-cluster sum of squares.",
         None, "sum(distance_to_centroid_i ** 2)",
         {"distance_to_centroid_i": "distance of each example to the centroid of its assigned cluster"},
         {"result": "squared distance units"}, "Use distances on a consistent scale for every assigned example."),
)


def equation_bounds(page, equation):
    _, top, bottom = equation
    return pymupdf.Rect(0, top, page.rect.width, bottom)


def extract_formulas(doc, texts, tables, prefix):
    records = []
    for rule in RULES:
        if rule.anchor.startswith("Table"):
            anchor, = [t for t in tables if t.page == rule.page and t.label == rule.anchor]
            excerpt, = [" ".join(row[1].split()) for row in anchor.content.rows
                        if row[0].casefold() == rule.name.casefold()]
            if excerpt != rule.original:
                raise ValueError(f"Unexpected table expression for {rule.name}: {excerpt}")
            form = "table_expression"
        else:
            matches = [
                t for t in texts if t.page == rule.page and t.content.text.startswith(rule.anchor)
            ]
            if len(matches) != 1:
                raise ValueError(f"Expected one source for {rule.name} on PDF page {rule.page}")
            anchor = matches[0]
            excerpt = anchor.content.text
            form = "inline_calculation" if rule.inline else "prose_rule"

        regions = anchor.sources
        equation_number = None
        if rule.equation:
            equation_number = rule.equation[0]
            page = doc[rule.page - 1]
            bbox = equation_bounds(page, rule.equation)
            excerpt = page.get_text(clip=bbox).strip()
            if f"({equation_number})" not in excerpt:
                raise ValueError(f"Cannot locate numbered equation {equation_number}")
            form = "numbered_equation"
            regions = [source_region(page, bbox)]

        records.append(FormulaRecord(
            content_id=f"{prefix}:formula:{rule.key}", chapter=anchor.chapter,
            section=anchor.section, subsection=anchor.subsection, page=rule.page,
            printed_page=anchor.printed_page, label=f"Equation {equation_number}" if equation_number else "",
            sources=regions, extraction_method="Source-anchored formula transcription and normalization",
            verification_status="source_verified",
            content=FormulaContent(
                name=rule.name, source_form=form, original_expression=rule.original or excerpt,
                normalized_expression=rule.normalized, variable_definitions=rule.inputs,
                required_inputs=list(rule.inputs), units=rule.units, restrictions=rule.restrictions,
                source_excerpt=excerpt, equation_number=equation_number,
                related_content_ids=[anchor.content_id],
            ),
        ))
    return records
