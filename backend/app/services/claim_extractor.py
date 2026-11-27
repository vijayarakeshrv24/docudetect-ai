
import re


CITATION_PATTERN = re.compile(
    r"\[Source\s+(\d+)\]",
    re.IGNORECASE
)


TABLE_SEPARATOR = re.compile(
    r"^\s*:?-{3,}:?\s*$"
)


HTML_BREAK = re.compile(
    r"<br\s*/?>",
    re.IGNORECASE
)


MISSING_INFORMATION = {
    "not specified",
    "not mentioned",
    "not provided",
    "not available",
    "not specified in the retrieved documentation",
    "not specified in the retrieved documentation "
    "(deployment details not given)",
    "not specified (deployment details not given)",
    "the requested information was not found "
    "in the uploaded documents",
    "no evidence found",
    "n/a",
    "-",
    "–",
    "—"
}


EVIDENCE_HEADERS = {
    "evidence",
    "source",
    "sources",
    "citation",
    "citations",
    "reference",
    "references",
    "supporting evidence",
    "supporting sources",
    "source references"
}


# STEP 1: Clean Markdown formatting

def clean_text(text):

    text = CITATION_PATTERN.sub("", text)

    text = re.sub(
        r"\[No evidence found\]",
        "",
        text,
        flags=re.IGNORECASE
    )

    # Remove Markdown blockquote prefixes

    text = re.sub(
        r"^\s*(?:>\s*)+",
        "",
        text
    )

    text = text.replace("**", "")
    text = text.replace("`", "")

    # Remove emphasis without damaging
    # technical identifiers

    text = re.sub(
        r"(?<!\w)__(.+?)__(?!\w)",
        r"\1",
        text
    )

    text = re.sub(
        r"^\s*(?:[-*+•]\s+|\d+[.)]\s+)",
        "",
        text
    )

    text = text.strip().strip("*")

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    text = re.sub(
        r"\s+([.,;:])",
        r"\1",
        text
    )

    return text.strip()


# STEP 2: Extract citation IDs

def get_source_ids(text):

    return list(dict.fromkeys(
        int(source_id)
        for source_id in
        CITATION_PATTERN.findall(text)
    ))


# STEP 3: Recognize missing information

def is_missing_information(text):

    normalized = clean_text(text)

    normalized = normalized.lower().rstrip(".")

    return normalized in MISSING_INFORMATION


# STEP 4: Detect non-factual fragments

def is_empty_fragment(text):

    return not text or bool(
        re.fullmatch(
            r"[\s.,;:()\-–—]+",
            text
        )
    )


# STEP 5: Detect Markdown tables

def is_table_row(line):

    return (
        line.strip().startswith("|")
        and line.strip().endswith("|")
    )


def get_table_cells(line):

    return [
        cell.strip()
        for cell in
        line.strip().strip("|").split("|")
    ]


def is_table_separator(line):

    if not is_table_row(line):
        return False

    cells = get_table_cells(line)

    return bool(cells) and all(
        TABLE_SEPARATOR.fullmatch(cell)
        for cell in cells
    )


# STEP 6: Split citation-specific statements

def split_cited_statements(text):

    pattern = re.compile(
        r"(?:\[Source\s+\d+\]\s*)+",
        re.IGNORECASE
    )

    statements = []

    start = 0

    for match in pattern.finditer(text):

        end = match.end()

        statement = text[start:end].strip()

        if statement:

            statements.append(statement)

        start = end

    remaining = text[start:].strip()

    if remaining and not is_empty_fragment(
        remaining
    ):

        statements.append(remaining)

    return statements


# STEP 7: Build individual claim candidates

def build_claims(
    text,
    subject=None,
    category=None,
    inherited_ids=None
):

    claims = []

    inherited_ids = inherited_ids or []

    text = HTML_BREAK.sub("\n", text)

    sections = re.split(
        r"\n+|(?=\s*•\s*)",
        text
    )

    for section in sections:

        section = section.strip()

        if not section:
            continue

        for statement in split_cited_statements(
            section
        ):

            source_ids = get_source_ids(
                statement
            )

            citation_scope = "direct"

            if not source_ids and inherited_ids:

                source_ids = inherited_ids.copy()

                citation_scope = "inherited"

            elif not source_ids:

                citation_scope = "none"

            claim = clean_text(statement)

            claim = claim.lstrip(
                ";,:. "
            ).strip()

            if is_empty_fragment(claim):
                continue

            if is_missing_information(claim):
                continue

            # Preserve subject and category

            if subject and category:

                claim = (
                    f"{subject} — "
                    f"{category}: {claim}"
                )

            elif subject:

                claim = f"{subject}: {claim}"

            claims.append({
                "claim": claim,
                "source_ids": source_ids,
                "citation_scope": citation_scope
            })

    return claims


# STEP 8: Extract table claims

def extract_table_claims(headers, rows):

    claims = []

    normalized_headers = [
        clean_text(header)
        for header in headers
    ]

    subject_index = (
        1
        if normalized_headers
        and normalized_headers[0] in {
            "#", "No.", "No", "S.No"
        }
        else 0
    )

    # Identify dedicated citation columns

    evidence_indices = {
        index
        for index, header
        in enumerate(normalized_headers)
        if header.lower().rstrip(":")
        in EVIDENCE_HEADERS
    }

    for row in rows:

        cells = get_table_cells(row)

        if len(cells) != len(headers):
            continue

        if subject_index >= len(cells):
            continue

        subject = clean_text(
            cells[subject_index]
        )

        # Remove empty parentheses left by
        # citation normalization

        subject = re.sub(
            r"\(\s*\)",
            "",
            subject
        ).strip()

        # Collect citations from the subject
        # and dedicated evidence columns

        row_source_ids = get_source_ids(
            cells[subject_index]
        )

        for index in evidence_indices:

            row_source_ids.extend(
                get_source_ids(cells[index])
            )

        row_source_ids = list(
            dict.fromkeys(row_source_ids)
        )

        for index, cell in enumerate(cells):

            if index <= subject_index:
                continue

            # Evidence columns are metadata,
            # not factual claims

            if index in evidence_indices:
                continue

            if is_empty_fragment(
                clean_text(cell)
            ):
                continue

            if is_missing_information(cell):
                continue

            category = normalized_headers[index]

            inherited_ids = row_source_ids.copy()

            # Shared citations within bullet cells

            if (
                HTML_BREAK.search(cell)
                or "•" in cell
            ):

                inherited_ids.extend(
                    get_source_ids(cell)
                )

            inherited_ids = list(
                dict.fromkeys(inherited_ids)
            )

            claims.extend(
                build_claims(
                    cell,
                    subject=subject,
                    category=category,
                    inherited_ids=inherited_ids
                )
            )

    return claims


# STEP 9: Main extraction function

def extract_claims(answer):

    claims = []

    lines = answer.splitlines()

    index = 0

    while index < len(lines):

        line = lines[index].strip()

        if not line:

            index += 1
            continue

        # Detect Markdown table

        if (
            is_table_row(line)
            and index + 1 < len(lines)
            and is_table_separator(
                lines[index + 1]
            )
        ):

            headers = get_table_cells(line)

            index += 2

            rows = []

            while (
                index < len(lines)
                and is_table_row(lines[index])
            ):

                rows.append(lines[index])

                index += 1

            claims.extend(
                extract_table_claims(
                    headers,
                    rows
                )
            )

            continue

        # Ignore Markdown headings

        if line.startswith("#"):

            index += 1
            continue

        # Ignore standalone bold headings

        if re.fullmatch(
            r"\*\*[^*]+\*\*",
            line
        ):

            index += 1
            continue

        # Ignore horizontal separators

        if re.fullmatch(
            r"[-_*]{3,}",
            line
        ):

            index += 1
            continue

        claims.extend(
            build_claims(line)
        )

        index += 1

    # Remove duplicate claim-source combinations

    unique_claims = []

    seen = set()

    for item in claims:

        key = (
            item["claim"],
            tuple(item["source_ids"])
        )

        if key not in seen:

            seen.add(key)

            unique_claims.append(item)

    return unique_claims
