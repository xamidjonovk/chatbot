import pytest

from app.modules.faq.schemas import FaqRow
from app.modules.faq.service import find_answers


@pytest.fixture
def rows():
    return [
        FaqRow(
            id=f"REF-0{index}",
            category="Sovitkich",
            model=model,
            keywords="sig‘imi litr",
            question=f"{model} necha litr?",
            answer=f"Sig‘imi {liters} litr.",
            url="https://shop.artelelectronics.com/uz/catalog",
            section="Mahsulot kartasi",
            cells=f"FAQ!G{index + 5}:H{index + 5}",
        )
        for index, (model, liters) in enumerate([("HD 316FN", 243), ("HD 276FN", 212)], start=1)
    ]


@pytest.mark.parametrize("code", ["HD-316FN", "HD 316FN", "HD316FN", "hd‑316fn"])
def test_find_answers_matches_model_code_variants(rows, code):
    status, matches = find_answers(f"{code} necha litr?", rows)

    assert status == "found"
    assert [row.id for row in matches] == ["REF-01"]


def test_find_answers_asks_for_a_missing_model_code(rows):
    assert find_answers("Muzlatkich necha litr?", rows) == ("needs_model", [])
