"""Service contract tests with a local transport. No user credentials or remote calls."""
from datetime import date
import json
import sqlite3

import pandas as pd
import pytest
import requests

from src.cold_start import ColdStart
from src.database import change, change_key, collection_keys, favourites, link_id
from src.live_catalogue import IdMap, browse, movie, unified, page_movies
from src.tmdb import Settings, TMDB, image_url, RETENTION

TEST_SECRET="test-only-opaque-credential"


def test_live_poster_and_offline_fallback_are_separate():
    from src.live_ui import poster_markup, release_label
    film={"date":"2032-02-29","genres":("Drama",),"poster":"/poster.jpg"}
    live=poster_markup(CONFIG,film,False,185,None)
    assert 'loading="lazy"' in live and 'decoding="async"' in live
    assert "https://image.tmdb.org/t/p/w342/poster.jpg" in live
    assert 'loading="eager"' in poster_markup(CONFIG,film,False,342,None,detail=True)
    assert "https://" not in poster_markup(CONFIG,film,True,185,None)
    assert "<img" not in poster_markup(CONFIG,dict(film,poster=""),False,185,None)
    assert release_label(film)=="29 Feb 2032"
    assert release_label({"date":"1995"})=="1995"


def test_auth_only_does_not_request_movie_data_or_print_credential(monkeypatch,capsys):
    from scripts import check_tmdb
    import sys
    monkeypatch.setattr(sys,"argv",["check_tmdb","--auth-only"])
    monkeypatch.setattr(Settings,"load",classmethod(lambda cls:Settings(TEST_SECRET,authorized=False)))
    calls=[]
    class AuthResponse:
        status_code=200
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def json(self): return {"success":True}
    def send(url,**kwargs):
        calls.append(url)
        assert kwargs["headers"]["Authorization"]=="Bearer "+TEST_SECRET
        assert kwargs["allow_redirects"] is False and kwargs["timeout"]
        return AuthResponse()
    monkeypatch.setattr(check_tmdb.requests,"get",send)
    assert check_tmdb.main()==0
    assert calls==["https://api.themoviedb.org/3/authentication"]
    assert TEST_SECRET not in capsys.readouterr().out


CONFIG={"secure_base_url":"https://image.tmdb.org/t/p/","poster_sizes":["w92","w342","w500","original"],
        "backdrop_sizes":["w300","w1280","original"]}
SAMPLE={"id":90000001,"title":"Fixture feature","original_title":"Fixture original","release_date":"2031-05-04",
        "overview":"A pilot explores space.","genre_ids":[878],"original_language":"en","poster_path":"/fixture.jpg",
        "backdrop_path":"/landscape.jpg","vote_average":7.2,"vote_count":12}
PAGE={"page":1,"total_pages":2,"results":[SAMPLE]}


class Response:
    def __init__(self,data,status=200,headers=None):
        self.payload=data
        self.status_code=status
        self.headers=headers or {}

    def json(self):
        return self.payload


@pytest.fixture
def client(tmp_path):
    calls=[]
    queue=[]
    t=[1000000000.]
    sleeps=[]
    def send(url,**kwargs):
        calls.append((url,kwargs))
        reply=queue.pop(0)
        if isinstance(reply,Exception):
            raise reply
        return reply
    api=TMDB(Settings(TEST_SECRET,"IN","en-US",True),tmp_path/"cache.db",send,lambda:t[0],sleeps.append)
    return api,calls,queue,t,sleeps


def test_auth_header_and_cache_privacy(client):
    api,calls,queue,*_=client
    queue.append(Response(PAGE))
    assert api.search("fixture").data==PAGE
    assert api.search("fixture").state=="Saved TMDB snapshot"
    url,kw=calls[0]
    assert len(calls)==1 and kw["headers"]["Authorization"]=="Bearer "+TEST_SECRET
    assert TEST_SECRET not in url+repr(kw["params"])+repr(api.settings)
    assert TEST_SECRET.encode() not in api.cache.read_bytes()
    assert kw["timeout"] and not kw["allow_redirects"]


@pytest.mark.parametrize("token,permission",[("",False),("",True),(TEST_SECRET,False)])
def test_missing_credentials_or_scope(client,token,permission):
    api,calls,*_=client
    api.settings=Settings(token,authorized=permission)
    assert not api.search("fixture").data and not calls


def test_invalid_auth_sanitized(client):
    api,calls,queue,*_=client
    queue.append(Response({"message":TEST_SECRET},401))
    result=api.search("fixture")
    assert "credential" in result.state and TEST_SECRET not in repr(result)
    assert not api.config() and len(calls)==1


def test_timeout_uses_bounded_backoff(client):
    api,calls,queue,_,sleeps=client
    queue.extend([requests.Timeout(TEST_SECRET)]*3)
    assert api.search("fixture").state=="TMDB temporarily unreachable"
    assert len(calls)==3 and sleeps==[.25,.5]


def test_rate_limit_retry_then_success(client):
    api,_,queue,_,sleeps=client
    queue.extend([Response({},429,{"Retry-After":"1"}),Response(PAGE)])
    assert page_movies(api.search("fixture"))[0]["title"]=="Fixture feature"
    assert sleeps==[1]


def test_long_retry_after_blocks_subsequent_request(client):
    api,calls,queue,t,_=client
    queue.append(Response({},429,{"Retry-After":"90"}))
    assert "rate limit" in api.search("fixture").state
    api.search("new query")
    assert len(calls)==1
    t[0]+=91
    queue.append(Response(PAGE))
    assert api.search("new query").data


def test_expiry_offline_and_outage_snapshot(client):
    api,calls,queue,t,_=client
    queue.append(Response(PAGE))
    api.search("fixture")
    t[0]+=3600
    assert api.search("fixture",offline=True).data
    queue.extend([requests.Timeout()]*3)
    assert "saved snapshot" in api.search("fixture").state
    t[0]+=RETENTION
    assert not api.search("fixture",offline=True).data and len(calls)==4


def test_reject_malformed_and_reflected_secrets(client):
    api,_,queue,*_=client
    queue.extend([Response({"results":"bad"}),Response(dict(PAGE,note=TEST_SECRET))])
    for _ in range(2):
        assert not api.search("fixture").data


def test_settings_dotenv_precedence(tmp_path,monkeypatch):
    p=tmp_path/"settings"
    p.write_text("TMDB_LANGUAGE=hi-IN\nTMDB_REGION=FR\nTMDB_AI_APP_AUTHORIZED=false\n")
    for k in ("TMDB_LANGUAGE","TMDB_REGION","TMDB_AI_APP_AUTHORIZED","TMDB_READ_ACCESS_TOKEN"):
        monkeypatch.delenv(k,raising=False)
    monkeypatch.setenv("TMDB_REGION","IN")
    settings=Settings.load(p)
    assert (settings.language,settings.region,settings.authorized)==("hi-IN","IN",False)


def test_dates_filters_and_pagination(client):
    api,calls,queue,*_=client
    queue.extend([Response(PAGE)]*3)
    browse(api,"Latest Released Movies",2,today=date(2035,1,1))
    assert calls[-1][1]["params"]["primary_release_date.lte"]=="2035-01-01"
    assert calls[-1][1]["params"]["page"]==2
    browse(api,"Now Playing in India")
    assert calls[-1][0].endswith("/movie/now_playing") and calls[-1][1]["params"]["region"]=="IN"
    browse(api,"Trending This Week")
    assert calls[-1][0].endswith("/week") and "page" not in calls[-1][1]["params"]


@pytest.mark.parametrize("section,country,language",[("Hollywood","US","en"),("Bollywood","IN","hi"),
    ("South Indian Cinema","IN","ta"),("Korean Cinema","KR","ko"),("Japanese Cinema","JP","ja")])
def test_region_language_discovery(client,section,country,language):
    api,calls,queue,*_=client
    queue.append(Response(PAGE))
    browse(api,section)
    assert (calls[0][1]["params"]["with_origin_country"],calls[0][1]["params"]["with_original_language"])==(country,language)


def test_verified_image_sizes_and_missing_art():
    assert image_url(CONFIG,"/a.jpg","poster",80).endswith("/w92/a.jpg")
    assert image_url(CONFIG,"/a.jpg","backdrop",1200).endswith("/w1280/a.jpg")
    for bad in (None,"","/../a.jpg","https://untrusted.test/a.jpg"):
        assert not image_url(CONFIG,bad)
    assert not image_url(dict(CONFIG,secure_base_url="https://elsewhere.test/"),"/a.jpg")


def test_details_identity_and_trailer(client):
    api,calls,queue,*_=client
    data=dict(SAMPLE,videos={"results":[{"site":"YouTube","official":True,"type":"Trailer","key":"a1234567890"}]})
    queue.extend([Response(data),Response(data)])
    f=movie(api.details(SAMPLE["id"]).data)
    assert f["trailer"].endswith("a1234567890") and f["genres"]==("Science Fiction",)
    assert set(calls[0][1]["params"]["append_to_response"].split(","))=={"credits","videos","keywords","images"}
    assert not api.details(99).data
    assert not movie(dict(data,videos={"results":[{"official":False}]}))["trailer"]


def archive():
    return pd.DataFrame({"movieId":[1,2,3],"tmdbId":["10","20","20"],"imdbId":["0000001","0000002","0000003"],
                         "genres":["Sci-Fi","Drama","Western"],"tags":["space pilot","family","desert"]})


def test_cross_catalogue_identity_and_search(client):
    api,calls,queue,*_=client
    maps=IdMap(archive())
    assert maps.external(1,api,False)==10 and not calls
    queue.append(Response({"movie_results":[{"id":21}]}))
    assert maps.external(2,api,False)==21 and calls[0][0].endswith("/find/tt0000002")
    films=[movie(dict(SAMPLE,id=10)),movie(dict(SAMPLE,id=100)),movie(dict(SAMPLE,id=100))]
    assert list(unified(archive().iloc[:1],films,maps))==["ml:1","tmdb:100"]
    assert maps.key(movie(dict(SAMPLE,id=20)))=="tmdb:20"


def test_sparse_cold_start_and_historical_metrics_unchanged():
    ranker=ColdStart(archive())
    live={"tmdb:101":movie(SAMPLE),"tmdb:102":movie(dict(SAMPLE,id=102))}
    ranks=ranker.rank(["tmdb:101","tmdb:101"],live)
    assert ranks[0][0]=="tmdb:102" and ranks[0][1]==pytest.approx(1)
    assert "ml:1" in dict(ranks) and "tmdb:101" not in dict(ranks)
    assert ranker.rank(["tmdb:404"],live)==[]
    assert ranks==ranker.rank(["tmdb:101"],{k:dict(v,rating=0) for k,v in live.items()})


def test_legacy_migration_alias_and_restart(tmp_path):
    db=tmp_path/"legacy.db"
    with sqlite3.connect(db) as con:
        con.execute("CREATE TABLE favourites(movie_id INTEGER PRIMARY KEY,saved_at TEXT)")
        con.execute("INSERT INTO favourites VALUES (1,'2019-01-01')")
    assert favourites(db)=={1}
    change_key("tmdb:10",path=db)
    link_id(10,1,db)
    change_key("tmdb:10",path=db)
    assert collection_keys(db)=={"ml:1"}
    change(1,False,db)
    assert not collection_keys(db)
    with sqlite3.connect(db) as con:
        assert con.execute("SELECT saved_at FROM favourites").fetchone()[0]=="2019-01-01"
