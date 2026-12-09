"""Answer unambiguous table filters and comparisons from structured cells."""
import re

from app.retrieval.keyword_search import terms, tokenize


def _label_terms(text: str) -> set[str]:
    # Ignore parenthetical unit suffixes (e.g., "Price ($1000)" -> "Price") when matching headers.
    stripped = re.sub(r"\([^)]*\)", " ", text)
    base = terms(stripped) or terms(text)
    return base - {"regression", "model"} if len(base) > 1 else base


def _row_matches(row_key: str, key_header: str, query: set[str], normalized_query: str) -> bool:
    stripped = row_key.strip()
    if re.fullmatch(r"\d+", stripped):
        header_tokens = tokenize(re.sub(r"\([^)]*\)", " ", key_header))
        if not header_tokens:
            return False
        # Require the key column name adjacent to a bare numeric row ID
        # (e.g., "house 3"), so unrelated numbers like "5 years old" never collide.
        prefix = re.escape(" ".join(header_tokens))
        return bool(re.search(rf"(?<!\w){prefix}\s+{re.escape(stripped)}(?!\w)", normalized_query))
    label = _label_terms(row_key)
    return bool(label and label <= query)


def table_answer(question: str, chunk) -> str | None:
    # Compound and quantified questions go to the structured-evidence prompt.
    if question.count("?") > 1 or re.search(r"\b(?:why|unless|except|how many|number of|without)\b", question, re.I):
        return None
    table = chunk.metadata["normalized_table"]
    rows, headers = table["rows"], table["headers"]
    query = terms(question)
    normalized_query = " ".join(tokenize(question))

    row_hits = [i for i, row in enumerate(rows) if _row_matches(row[0], headers[0], query, normalized_query)]
    column_hits = [i for i, header in enumerate(headers) if i and _label_terms(header)
                   and _label_terms(header) <= query]

    comparison = re.fullmatch(
        r"(?:what is the difference between|compare)\s+(.+?)\s+(?:and|with|versus)\s+(.+?)\s*[?.!]?",
        question.strip(), re.I,
    )
    if comparison:
        left, right = (_label_terms(subject) for subject in comparison.groups())
        matched = [[i for i, label in enumerate(headers) if i and _label_terms(label) == subject]
                   for subject in (left, right)]
        if all(len(columns) == 1 for columns in matched):
            first, second = (columns[0] for columns in matched)
            if first != second and rows and all(len(row) == len(headers) for row in rows):
                return "\n".join(
                    f"{row[0]} — {headers[first]}: {row[first]}. {headers[second]}: {row[second]}."
                    for row in rows if row[first] != row[second]
                ) or None

    if not column_hits and re.search(r"\bwhich\s+(?:methods?|models?|algorithms?)\b", question, re.I):
        if not {"not", "never", "approximately", "almost", "nearly"} & query and not re.search(r"n['’]t\b", question, re.I):
            candidates = [row for row in rows if len(row) == len(headers) and len(row) > 1
                          and set(row[1:]) <= {"yes", "no"}
                          and (labels := _label_terms(row[0]) - {"exactly"}) and labels <= query]
            if len(candidates) == 1:
                row, = candidates
                matching = [name for name, value in zip(headers[1:], row[1:], strict=True) if value == "yes"]
                if matching:
                    return f"{row[0]}: " + ", ".join(matching) + " (yes)."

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
