"""Test-only Streamlit entry point. Its local transport never contacts TMDB."""
import os
from pathlib import Path
import sys
from datetime import date

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import streamlit as st
from src import live_ui
from src.tmdb import TMDB, Settings


class MockResponse:
    headers={}
    def __init__(self,data,status=200):
        self.data=data
        self.status_code=status
    def json(self):
        return self.data


def transport(url,params,**kwargs):
    sample={"id":90000001,"title":"Fixture New Release","original_title":"Fixture Original",
            "release_date":str(date.today()),"genre_ids":[878,12],"overview":"A fictional test pilot explores space.",
            "original_language":"ja","vote_average":7.1,"vote_count":8,"poster_path":"/fixture.jpg",
            "backdrop_path":"/fixture.jpg"}
    peer=dict(sample,id=90000002,title="Fixture Companion")
    if url.endswith("/configuration"):
        return MockResponse({"images":{"secure_base_url":"https://image.tmdb.org/t/p/","poster_sizes":["w185","w342","w500"],
                                      "backdrop_sizes":["w780","w1280"]}})
    if "/trending/" in url or "/discover/" in url or "/search/" in url or url.rsplit("/",1)[-1] in ("now_playing","upcoming","popular","top_rated"):
        return MockResponse({"results":[sample,peer],"page":int(params.get("page",1)),"total_pages":2})
    for f in (sample,peer):
        if url.endswith("/"+str(f["id"])):
            return MockResponse(dict(f,runtime=103,genres=[{"name":"Science Fiction"}],status="Released",
                                production_countries=[{"name":"Japan"}],credits={"crew":[{"job":"Director","name":"Fixture Director"}],
                                "cast":[{"name":"Fixture Cast"}]},keywords={"keywords":[{"name":"pilot"}]},
                                videos={"results":[{"official":True,"type":"Trailer","site":"YouTube","key":"fixture0001"}]}))
    return MockResponse({},404)


@st.cache_resource
def fixture_client():
    return TMDB(Settings("synthetic-fixture-value-only",authorized=True),Path(os.environ["CINEVERSE_FIXTURE_CACHE"]),transport)


live_ui.resources=fixture_client
exec(compile((ROOT/"app.py").read_text(encoding="utf-8"),str(ROOT/"app.py"),"exec"))
