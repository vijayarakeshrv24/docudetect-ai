
from app.services.citation_service import validate_citations

sources = [
    {"source_id": i}
    for i in range(1, 21)
]

tests = [
    ("[Source 1]", "[Source 1]", [1]),

    ("【Source 9】", "[Source 9]", [9]),

    ("【Source 9†L1-L4】", "[Source 9]", [9]),

    ("【14†source】", "[Source 14]", [14]),

    ("[Source 19-20]",
     "[Source 19] [Source 20]", [19, 20]),

    ("[Source 999]", "", []),

    ("【Source\u202f13†L1-L7】",
     "[Source 13]", [13]),

    ("[Documentation](https://example.com)",
     "[Documentation](https://example.com)", []),

    # Updated: Normalize reversed citation ranges
    ("[Source 20-19]",
     "[Source 19] [Source 20]", [19, 20]),

    ("[Source 19-21]",
     "[Source 19] [Source 20]", [19, 20])
]

print("\nCITATION SERVICE TEST")
print("=" * 60)

for index, test in enumerate(tests, start=1):

    original, expected, expected_ids = test

    answer, cited_sources = validate_citations(
        original,
        sources
    )

    actual_ids = [
        source["source_id"]
        for source in cited_sources
    ]

    assert answer == expected, (
        f"Test {index} normalization failed: "
        f"{answer!r}"
    )

    assert actual_ids == expected_ids, (
        f"Test {index} source validation failed"
    )

    print(f"Test {index}: PASSED")
    print(f"Input: {original}")
    print(f"Output: {answer}")
    print(f"Source IDs: {actual_ids}")
    print("-" * 40)

print("\nAll citation tests passed!")
