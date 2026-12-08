"""Answer unambiguous table filters and comparisons from structured cells."""
import re

from app.retrieval.keyword_search import terms, tokenize


def _label_terms(text: str) -> set[str]:
    return terms(text) - {"regression", "model"} if len(terms(text)) > 1 else terms(text)


def table_answer(question: str, chunk) -> str | None:
    # Compound and quantified questions go to the structured-evidence prompt.
    if question.count("?") > 1 or re.search(r"\b(?:why|unless|except|how many|number of|without)\b", question, re.I):
        return None
    table = chunk.metadata["normalized_table"]
    rows, headers = table["rows"], table["headers"]
    query = terms(question)
    normalized_query = " ".join(tokenize(question))

    row_hits = [i for i, row in enumerate(rows) if _label_terms(row[0])
                and _label_terms(row[0]) <= query]
    column_hits = [i for i, header in enumerate(headers) if i and _label_terms(header)
                   and _label_terms(header) <= query]

    if len(column_hits) == 1 and not row_hits and re.search(r"\b(?:which|list)\b", question, re.I):
        column, = column_hits
        observed = {row[column] for row in rows}
        filters = [value for value in observed if value
                   and re.search(r"(?<!\w)" + re.escape(" ".join(tokenize(value))) + r"(?!\w)", normalized_query)]
        if len(filters) == 1 and not {"not", "never", "no"} & query:
            filter_value, = filters
            names = [row[0] for row in rows if row[column] == filter_value]
            return f"{headers[column]}: " + ", ".join(names) + f" ({filter_value})."

    if len(row_hits) == 1 and column_hits:
        row = rows[row_hits[0]]
        if len(column_hits) > 1 or not re.search(r"\b(?:does|is|can|do|which)\b", question, re.I):
            return f"{row[0]}: " + "; ".join(f"{headers[i]} = {row[i]}" for i in column_hits) + "."
        col, = column_hits
        if row[col] in {"yes", "no"}:
            response = f"{headers[col]} — {row[0].lower()}: {row[col]}."
            other_yes = [headers[i] for i in range(1, len(headers)) if i != col and row[i] == "yes"]
            if row[col] == "no" and other_yes:
                response += " The same row lists " + ", ".join(other_yes) + " as yes."
            return response
        return f"{row[0]} — {headers[col]}: {row[col]}."
    return None
