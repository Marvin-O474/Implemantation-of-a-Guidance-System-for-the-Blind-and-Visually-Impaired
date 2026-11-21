import pytest

from avs.speech.announcer import build_announcement, clean_label


def test_clean_label():
    assert clean_label("potted_plant") == "potted plant"
    assert clean_label("Waste container ") == "Waste container"
    assert clean_label("tv!") == "tv"


@pytest.mark.parametrize(
    ("labels", "expected"),
    [
        ([], None),
        (["person"], "person"),
        (["chair", "chair"], "2 chairs"),
        (["bed", "person"], "bed and person"),
        (["chair", "bed", "chair", "person"], "2 chairs, bed and person"),
        (["!!!"], None),
    ],
)
def test_build_announcement(labels, expected):
    assert build_announcement(labels) == expected
