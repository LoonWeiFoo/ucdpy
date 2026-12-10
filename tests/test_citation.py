import pytest

from ucdpy import cite
from ucdpy.citation import CANDIDATE


def test_ged_yearly_cites_annual_paper_and_ged_paper():
    refs = cite("gedevents", "26.1")
    assert len(refs) == 2
    assert "Davies" in refs[0] and "Sundberg, R. & Melander" in refs[1]


def test_battledeaths_cites_annual_paper_only():
    assert len(cite("battledeaths")) == 1


def test_candidate_version_cites_candidate_paper():
    assert cite("gedevents", "26.0.10") == [CANDIDATE]


def test_unknown_resource_raises():
    with pytest.raises(ValueError, match="Unknown resource"):
        cite("gedevent")


def test_older_yearly_version_raises():
    with pytest.raises(ValueError, match="No bundled references"):
        cite("dyadic", "25.1")