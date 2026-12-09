from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from scipy.sparse import issparse
from streamlit.testing.v1 import AppTest
from src.data_loader import ROOT, load_raw, fingerprint
from src.preprocessing import clean, catalogue, filter_movies, title_parts, stats
from src.hybrid_recommender import Recommender, METHODS
from src.evaluation import split_events, metrics
from src.database import favourites, change


@pytest.fixture(scope="module")
def raw():
    return load_raw()


@pytest.fixture(scope="module")
def prepared(raw):
    return clean(raw)


@pytest.fixture(scope="module")
def model(prepared):
    return Recommender(catalogue(prepared),prepared["ratings"])


def test_raw_tables(raw):
    assert set(raw)=={"movies","ratings","tags","links"}
    assert all(len(v)>0 for v in raw.values())


def test_integrity(raw,prepared):
    assert len(prepared["movies"])==raw["movies"].movieId.nunique()
    assert prepared["ratings"].movieId.isin(prepared["movies"].movieId).all()
    assert len(fingerprint()["ratings"])==64


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError,match="Extract"):
        load_raw(tmp_path)


def test_missing_metadata(model):
    assert not model.movies.features.isna().any()
    assert model.movies.loc[model.movies["count"]==0,"average"].isna().all()
    assert model.movies.year.isna().any()


def test_duplicate_and_missing_tags(raw):
    copy=dict(raw)
    copy["ratings"]=pd.concat([raw["ratings"],raw["ratings"].iloc[:1]])
    copy["tags"]=pd.concat([raw["tags"],raw["tags"].iloc[:1].assign(tag=None)])
    result=clean(copy)
    assert len(result["ratings"])==len(raw["ratings"])
    assert len(result["tags"])==len(raw["tags"])


def test_invalid_rating(raw):
    altered=raw["ratings"].copy()
    altered.loc[0,"rating"]=5.5
    with pytest.raises(ValueError,match="half-star"):
        clean(dict(raw,ratings=altered))


def test_unknown_foreign_key(raw):
    links=raw["links"].copy()
    links.loc[0,"movieId"]=99999999
    with pytest.raises(ValueError,match="unknown"):
        clean(dict(raw,links=links))


@pytest.mark.parametrize("title,expected",[("Matrix, The (1999)",("The Matrix",1999)),("Film (Part II) (2001)",("Film (Part II)",2001)),("No Year",("No Year",None))])
def test_title_year(title,expected):
    assert title_parts(title)==expected


def test_search(model):
    assert 2571 in filter_movies(model.movies,query="tHe mAtRiX").movieId.values
    assert filter_movies(model.movies,query="^$[!]").empty


def test_filters(model):
    rows=filter_movies(model.movies,genres=["Animation"],minimum=3.5,years=(1995,2000))
    assert len(rows) and rows.year.between(1995,2000).all() and rows.average.ge(3.5).all()
    assert rows.genres.str.contains("Animation").all()


@pytest.mark.parametrize("method",METHODS)
def test_top_k(model,method):
    ranked=model.recommend([1,1,2571],method,k=8)
    assert len(ranked)==8 and ranked.movieId.is_unique
    assert not {1,2571}.intersection(ranked.movieId)
    assert ranked.score.between(0,1).all() and ranked.score.is_monotonic_decreasing
    assert ranked.reason.str.len().gt(10).all()
    assert ranked.equals(model.recommend([1,2571],method,k=8))


def test_sparse(model):
    assert issparse(model.content.matrix) and issparse(model.collaborative.matrix)


def test_unknown(model):
    with pytest.raises(ValueError,match="Unknown"):
        model.rank([9999999])


def test_empty(model):
    with pytest.raises(ValueError,match="at least one"):
        model.rank([])


def test_cold_start(model):
    cold=int(model.movies.loc[(model.movies["count"]==0) & model.movies.features.ne(""),"movieId"].iloc[0])
    assert model.rank([cold],"Collaborative").empty
    hybrid=model.rank([cold])
    assert len(hybrid) and hybrid.movieId.tolist()==model.rank([cold],"Content").movieId.tolist()
    assert (hybrid.supported_seeds==0).all()


def test_weight_and_bounds(model):
    with pytest.raises(ValueError):
        model.rank([1],content_weight=1.1)
    a=model.rank([1],content_weight=1)
    b=model.rank([1],"Content")
    assert np.allclose(a.score,b.score) and a.movieId.tolist()==b.movieId.tolist()


def test_recommendation_filters(model):
    result=model.recommend([1],genres=["Comedy"],minimum=3.5,years=(1990,2001))
    assert len(result) and result.genres.str.contains("Comedy").all()
    assert result.year.between(1990,2001).all() and result.average.ge(3.5).all()
    assert model.recommend([1],years=(1100,1101)).empty


def test_multiple_seed_mean(model):
    rank=model.rank([1,2571],"Content")
    expected=(model.content.against(model.rows[1])+model.content.against(model.rows[2571]))/2
    assert np.allclose(rank.score,[expected[model.rows[i]] for i in rank.movieId])


def test_database_reopen(tmp_path):
    path=tmp_path/"test.sqlite"
    change(1,path=path)
    change(1,path=path)
    change(2,path=path)
    assert favourites(path)=={1,2}
    change(1,False,path)
    assert favourites(path)=={2}


def test_temporal_isolation(raw):
    train,future,cut=split_events(raw)
    assert train["ratings"].timestamp.max()<=cut<future.timestamp.min()
    assert train["tags"].timestamp.max()<=cut
    assert set(train["movies"].movieId)==set(train["ratings"].movieId)|set(train["tags"].movieId)


def test_future_edits_do_not_train(raw):
    train,_,cut=split_events(raw)
    altered=raw["ratings"].copy()
    altered.loc[altered.timestamp>cut,"rating"]=.5
    tags=pd.concat([raw["tags"],raw["tags"].iloc[:1].assign(tag="futureonlytoken",timestamp=cut+1)])
    other,_,_=split_events(dict(raw,ratings=altered,tags=tags))
    pd.testing.assert_frame_equal(catalogue(train),catalogue(other))
    pd.testing.assert_frame_equal(train["ratings"],other["ratings"])


def test_known_metrics():
    p,r,h,n=metrics([2,1,3],{1,4},3)
    assert (p,r,h)==(1/3,.5,1.)
    assert n==pytest.approx((1/np.log2(3))/(1+1/np.log2(3)))


def test_application_startup(tmp_path,monkeypatch):
    monkeypatch.setenv("CINEVERSE_DB",str(tmp_path/"app.sqlite"))
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=30).run()
    assert not app.exception
    assert any(box.label=="Search the movie catalogue" for box in app.selectbox)

