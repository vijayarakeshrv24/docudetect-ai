
import re


DASH_PATTERN = r"[-‐‑‒–—−]"

MAX_RANGE_SIZE = 100


CITATION_PATTERN = re.compile(
    r"\[(?P<square>[^\[\]\n]+)\]"
    r"|【(?P<unicode>[^【】\n]+)】"
    r"|\((?P<parenthesis>Sources?\s*\d+[^()\n]*)\)",
    re.IGNORECASE
)


SOURCE_PATTERN = re.compile(
    r"Sources?\s*(.+)",
    re.IGNORECASE
)


NUMBER_PATTERN = re.compile(
    rf"(\d+)(?:\s*{DASH_PATTERN}\s*(\d+))?"
)


LINE_REFERENCE_PATTERN = re.compile(
    rf"\s*†\s*L\d+"
    rf"(?:\s*{DASH_PATTERN}\s*L?\d+)?$",
    re.IGNORECASE
)


REVERSE_SOURCE_PATTERN = re.compile(
    r"(\d+)\s*†\s*source",
    re.IGNORECASE
)


# STEP 1: Parse citation content

def parse_source_ids(content):

    content = content.strip()

    reverse_match = REVERSE_SOURCE_PATTERN.fullmatch(
        content
    )

    if reverse_match:

        return [
            int(reverse_match.group(1))
        ]

    content = LINE_REFERENCE_PATTERN.sub(
        "",
        content
    )

    source_match = SOURCE_PATTERN.fullmatch(
        content
    )

    if not source_match:
        return None

    number_text = source_match.group(1)

    parts = re.split(
        r"\s*(?:,|;|\band\b)\s*",
        number_text,
        flags=re.IGNORECASE
    )

    source_ids = []

    for part in parts:

        part = re.sub(
            r"^Sources?\s*",
            "",
            part.strip(),
            flags=re.IGNORECASE
        )

        number_match = NUMBER_PATTERN.fullmatch(
            part
        )

        if not number_match:
            return []

        start_id = int(
            number_match.group(1)
        )

        end_id = number_match.group(2)

        if end_id is None:

            source_ids.append(start_id)

        else:

            end_id = int(end_id)

            # Normalize reversed ranges
            start_id, end_id = sorted(
                [start_id, end_id]
            )

            # Prevent excessive range expansion
            if (
                end_id - start_id + 1
                > MAX_RANGE_SIZE
            ):
                return []

            source_ids.extend(
                range(start_id, end_id + 1)
            )

    return list(dict.fromkeys(source_ids))


# STEP 2: Validate and normalize citations

def validate_citations(answer, sources):

    valid_source_ids = {
        source["source_id"]
        for source in sources
    }

    cited_ids = set()

    def normalize_citation(match):

        content = (
            match.group("square")
            or match.group("unicode")
            or match.group("parenthesis")
        ).strip()

        # Remove unsupported evidence markers

        if content.lower() == "no evidence found":
            return ""

        source_ids = parse_source_ids(content)

        # Preserve ordinary Markdown content

        if source_ids is None:
            return match.group(0)

        normalized = []

        for source_id in source_ids:

            if source_id not in valid_source_ids:
                continue

            cited_ids.add(source_id)

            normalized.append(
                f"[Source {source_id}]"
            )

        return " ".join(normalized)

    validated_answer = CITATION_PATTERN.sub(
        normalize_citation,
        answer
    )

    cited_sources = [
        source
        for source in sources
        if source["source_id"] in cited_ids
    ]

    return validated_answer, cited_sources
