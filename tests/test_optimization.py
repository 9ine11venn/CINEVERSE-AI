import numpy as np
import pytest
from src.fusion import FAMILIES, REFERENCE, fuse, relative_scores, selection
from src.evaluation import FINAL_CUTOFF, validate, validation_prefix
from src.data_loader import load_raw


@pytest.mark.parametrize("family", FAMILIES)
def test_cold_profile_and_missing_candidate_have_different_meanings(family):
    c = np.array([1., .9])
    f = np.array([0., .4])
    eligible = np.ones(2, dtype=bool)
    counts = np.array([100])
    result = fuse(c, f, np.array([0,1]), eligible, counts, family, .05)
    assert 0 < result[0] < result[1] <= 1
    cold = fuse(c, f*0, np.zeros(2), eligible, counts*0, family, .05)
    np.testing.assert_array_equal(cold,c)
    np.testing.assert_array_equal(fuse(c,f,[0,1],eligible,counts,family,1), c)


def test_ineligible_scores_do_not_set_scale_or_position():
    eligible = np.array([False,True,True,True])
    values = np.array([100., .2,.1,.1])
    np.testing.assert_allclose(relative_scores(values,eligible),[0,1,.5,.5])
    np.testing.assert_allclose(relative_scores(values,eligible,True),[0,1,61/62.5,61/62.5])


def test_reference_formula_is_preserved():
    c=np.array([.9,.9])
    f=np.array([0.,.5])
    result=fuse(c,f,np.array([0,1]),np.array([True,True]),np.array([5]),REFERENCE,.6)
    np.testing.assert_allclose(result,[.9,.74])


def test_validation_boundary_and_frozen_choice():
    raw=load_raw()
    with pytest.raises(ValueError,match="pre-test"):
        validate(raw)
    prefix=validation_prefix(raw)
    altered=dict(raw)
    altered["ratings"]=raw["ratings"].copy()
    altered["ratings"].loc[altered["ratings"].timestamp>FINAL_CUTOFF,"rating"]=.5
    assert validation_prefix(altered)["ratings"].equals(prefix["ratings"])
    grid, audit, chosen=validate(prefix)
    assert chosen==selection()
    assert audit["cutoff_unix"] < FINAL_CUTOFF and audit["eligible_users"]==grid.users.iloc[0]
    assert all(prefix[t].timestamp.max()<=FINAL_CUTOFF for t in ("ratings","tags"))

