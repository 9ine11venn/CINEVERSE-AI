"""MovieLens and optional TMDB presentation. Each Streamlit rerun reuses the server cache."""
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import hashlib
from html import escape
from time import time
from urllib.parse import quote
import re

import pandas as pd
import streamlit as st

from .cold_start import ColdStart
from .database import collection_keys, change_key, link_id
from .live_catalogue import (COUNTRIES, GENRES, LANGUAGES, SOUTH, SECTIONS, IdMap, browse,
                             movie, page_movies, unified)
from .preprocessing import filter_movies
from .tmdb import Settings, TMDB, RETENTION, image_url
from .ui_components import ART, art, section


def _loaded_settings():
    try:
        tmdb_section = st.secrets.get("tmdb")
        if isinstance(tmdb_section, Mapping):
            secrets = {**{k: v for k, v in st.secrets.items() if k != "tmdb"}, **tmdb_section}
        else:
            secrets = st.secrets
    except FileNotFoundError:
        secrets = {}
    return Settings.load(secrets=secrets)


@st.cache_resource
def _cached_tmdb(digest):
    return TMDB(_loaded_settings())


def resources():
    s = _loaded_settings()
    digest = hashlib.sha256(f"{s.token}|{s.region}|{s.language}|{s.authorized}".encode()).hexdigest()
    return _cached_tmdb(digest)


resources.clear = _cached_tmdb.clear


@st.cache_resource
def archive_mapping(_engine):
    return IdMap(_engine.movies)


@st.cache_resource
def cold_index(_engine):
    return ColdStart(_engine.movies)


def href(key, hosted=False):
    prefix = "./?id=" if hosted else "./film?id="
    return prefix+quote(key,safe=":")


def year_of(film):
    return film.get("date","")[:4] or "Year unknown"


def release_label(film):
    try:
        released = date.fromisoformat(film.get("date", ""))
    except ValueError:
        return year_of(film)
    return f"{released.day} {released:%b %Y}"


def art_style(config, film, kind, offline=False, width=342, client=None):
    genre=next(iter(film.get("genres",())), "Drama")
    fallback=art(ART.get(genre,"theatre"))
    url=image_url(config,film.get(kind),kind,width)
    if url and client:
        saved=client.saved_art(url)
        if not saved and offline and kind=="poster" and width<342:
            saved=client.saved_art(image_url(config,film.get(kind),kind,342))
        if saved:
            fallback=saved+","+fallback
    if offline:
        return fallback
    if not url:
        return fallback
    large=image_url(config,film.get(kind),kind,width*2)
    return f"image-set(url('{url}') 1x, url('{large}') 2x),{fallback}"


def poster_markup(config, film, offline, width, client, detail=False):
    # The local illustration stays underneath while the browser fetches the real poster.
    fallback = art_style(config, film, "poster", True, width, client)
    css = "one-sheet dossier-poster" if detail else "one-sheet"
    url = "" if offline else image_url(config, film.get("poster"), "poster", width)
    image = ""
    if url:
        large = image_url(config, film["poster"], "poster", width * 2)
        density = f' srcset="{url} 1x, {large} 2x"' if large and large != url else ""
        loading = "eager" if detail else "lazy"
        image = f'<img alt="" src="{url}"{density} loading="{loading}" decoding="async" referrerpolicy="no-referrer">'
    return f'<div class="{css}" style="background-image:{fallback}">{image}</div>'


class LiveView:
    def __init__(self,engine,offline,collection_path=None,hosted=False):
        self.engine=engine
        self.client=resources()
        self.mapping=archive_mapping(engine)
        self.collection_path=collection_path
        self.hosted=hosted
        self.offline=offline
        self.ready=self.client.enabled or (offline and self.client.settings.authorized)
        self.images=self.client.config(offline) if self.ready else {}
        self.pool=st.session_state.setdefault("film_metadata_pool",{})
        for key in list(self.pool):
            if not self.ready or time()-self.pool[key][0]>=RETENTION:
                self.pool.pop(key)
        self.saved=collection_keys(self.collection_path)

    def remember(self,f):
        key=self.mapping.key(f)
        present=self.pool.pop(key,(0,{}))[1]
        self.pool[key]=(time(),{**present,**{k:v for k,v in f.items() if v or k not in present}})
        while len(self.pool)>160:
            self.pool.pop(next(iter(self.pool)))
        return key

    def local(self,key):
        if not key.startswith("ml:"):
            return None
        pos=self.engine.rows.get(int(key[3:]))
        return self.engine.movies.iloc[pos] if pos is not None else None

    def fetch(self,key,full=True):
        if not self.ready:
            return None
        if key.startswith("ml:"):
            mid=int(key[3:])
            tid=self.mapping.external(mid,self.client,self.offline)
        else:
            tid=int(key.split(":")[1])
        if not tid:
            return None
        f=movie(self.client.details(tid,self.offline,full).data)
        if f and key.startswith("ml:"):
            expected=self.mapping.imdb.get(mid)
            if expected and f["imdb_id"] and f["imdb_id"]!=expected:
                correct=self.client.find_imdb(expected,self.offline)
                f=movie(self.client.details(correct,self.offline,full).data) if correct and correct!=tid else None
                if not f or f["imdb_id"]!=expected:
                    return None
        return f

    def historical_art(self,frame):
        if not self.ready:
            return {}
        keys=["ml:"+str(i) for i in frame.movieId]
        # Streamlit state is used only on the main thread.
        with ThreadPoolExecutor(max_workers=3) as pool:
            films=list(pool.map(lambda k:self.fetch(k,False),keys))
        result={}
        for key,film in zip(keys,films):
            if film:
                self.remember(film)
                result[int(key[3:])]=art_style(self.images,film,"poster",self.offline,client=self.client)
        return result

    def button(self,key,widget,film=None):
        saved=key in self.saved
        if st.button("Remove favourite" if saved else "Add to favourites",key=widget,
                     icon=":material/bookmark_remove:" if saved else ":material/bookmark_add:"):
            if film and self.ready and not saved:
                detail=self.fetch("tmdb:"+str(film["id"]))
                if detail:
                    key=self.remember(detail)
                    if key.startswith("ml:"):
                        link_id(detail["id"],int(key[3:]),self.collection_path)
            change_key(key,not saved,self.collection_path)
            st.rerun()

    def data_for(self,key):
        f=self.pool.get(key,(0,None))[1]
        if f:
            return f
        r=self.local(key)
        if r is None:
            return {"title":"Saved TMDB film "+key.split(":")[1],"genres":(),"date":"","rating":None}
        return {"title":r["name"],"genres":tuple(filter(None,r.genres.split("|"))),
                "date":str(int(r.year)) if pd.notna(r.year) else "", "rating":None}

    def card(self,key,widget,score=None,compact=False,reason=""):
        f=self.data_for(key)
        r=self.local(key)
        rating=f"TMDB {f['rating']:.1f}/10" if f.get("rating") is not None else (
            f"MovieLens {r.average:.2f}/5" if r is not None and pd.notna(r.average) else "Unrated")
        meta=" · ".join((release_label(f),*f["genres"][:2]))
        match=f'<p class="match">{score*100:.1f} / 100 content match</p>' if score is not None else ""
        if reason:
            match+=f'<p>{escape(reason)}</p>'
        st.html(f'''<article class="live-card"><a href="{href(key,self.hosted)}" target="_self">
        {poster_markup(self.images,f,self.offline,185 if compact else 342,self.client)}
        <h3>{escape(f["title"])}</h3></a><p>{escape(meta)}</p><p class="stars">{rating}</p>{match}</article>''')
        self.button(key,widget,f if "id" in f else None)

    def show_keys(self,keys,prefix,scores=None,shelf=False,reasons=None):
        keys=list(dict.fromkeys(keys))
        if not keys:
            return
        n=len(keys) if shelf else 4
        with st.container(key="shelf_"+prefix if shelf else "tiles_"+prefix):
            for start in range(0,len(keys),n):
                cols=st.columns(n)
                for col,key in zip(cols,keys[start:start+n]):
                    with col:
                        self.card(key,prefix+"_"+key,(scores or {}).get(key),compact=shelf,reason=(reasons or {}).get(key,""))

    def spotlight(self):
        films=[]
        if self.ready:
            reply=browse(self.client,SECTIONS[0],offline=self.offline)
            films=page_movies(reply)
            self.status=reply.state
        if films:
            for f in films:
                self.remember(f)
            summary=next((f for f in films if f.get("backdrop")),films[0])
            f=self.fetch("tmdb:"+str(summary["id"])) or summary
            key=self.remember(f)
            label="Trending today · TMDB" if not self.offline and not self.client.problem else "TMDB · saved discovery"
            rating=f"TMDB {f['rating']:.1f}/10" if f["rating"] is not None else "TMDB unrated"
            description=f["overview"]
        else:
            best=self.engine.movies.query("count >= 100").sort_values(["average","count","movieId"],ascending=[False,False,True]).iloc[0]
            key="ml:"+str(best.movieId)
            f=self.data_for(key)
            label="MovieLens · Archive spotlight"
            rating=f"MovieLens {best.average:.2f}/5"
            description=f"Highest average in the archive among films with at least 100 ratings. Based on {best['count']} historical viewer ratings."
        self.hero(f,key,label,rating,description)
        return films

    def hero(self,f,key,label,rating,description,detail=False):
        meta="  ·  ".join([year_of(f),*f["genres"][:3],rating])
        short=description[:235].rsplit(" ",1)[0]+"…" if len(description)>235 else description
        trailer=f.get("trailer","")
        watch=f'<a class="watch" href="{escape(trailer)}" rel="noopener noreferrer" target="_blank">Watch trailer ↗</a>' if trailer else ""
        info="" if detail else f'<a href="{href(key,self.hosted)}" target="_self">More information</a>'
        st.html(f'''<section class="hero cinema-hero" style="background-image:{art_style(self.images,f,"backdrop",self.offline,1280,self.client)}">
        <div class="kicker">{escape(label)}</div><h1>{escape(f["title"])}</h1><p class="hero-meta">{escape(meta)}</p>
        <p class="synopsis">{escape(short)}</p><div class="hero-links">{info}{watch}</div></section>''')
        self.button(key,"hero_"+key,f if "id" in f else None)

    def cold_results(self,seeds):
        # A deep link starts a fresh browser session. Retrieve one candidate page
        # even when the user did not arrive through the home shelves.
        if self.ready:
            seed_genres={g for k in seeds for g in self.data_for(k).get("genres",())}
            ids=[str(i) for i,g in GENRES.items() if g in seed_genres]
            reply=browse(self.client,"Filter the catalogue",filters={"with_genres":"|".join(ids)},offline=self.offline)
            for f in page_movies(reply):
                self.remember(f)
        films={k:v[1] for k,v in self.pool.items()}
        for key in seeds:
            if key.startswith("tmdb:") and key not in films and self.ready:
                f=movie(self.client.details(int(key[5:]),offline=True).data)
                if f:
                    films[key]=f
        cold=cold_index(self.engine)
        pairs=cold.rank(seeds,films,8)
        section("Content-Based AI Recommendation","Cosine similarity · MovieLens archive and recently browsed films")
        if not pairs:
            st.info("Open a film with descriptive metadata, then try again.")
            return
        st.caption("Scores compare shared genres and words. Keywords, cast, director and original language contribute when supplied.")
        keys=[k for k,_ in pairs]
        self.show_keys(keys,"cold",dict(pairs),reasons=cold.explanations(seeds,keys,films))

    def search(self):
        st.title("Search both catalogues")
        with st.form("unified"):
            query=st.text_input("Movie title",placeholder="Search a local, translated or original title")
            submitted=st.form_submit_button("Search films",type="primary")
        if submitted:
            st.session_state["unified_query"]=query.strip()
            st.session_state["unified_page"]=1
        term=st.session_state.get("unified_query","")
        if not term:
            st.caption("Try a title from the archive, such as Toy Story, or enter a recent release.")
            return
        page=st.number_input("Search page",1,500,key="unified_page")
        archive=filter_movies(self.engine.movies,term)
        reply=self.client.search(term,page,self.offline) if self.ready else None
        films=page_movies(reply) if reply else []
        for f in films:
            self.remember(f)
        hits=unified(archive.iloc[(page-1)*20:page*20],films,self.mapping)
        st.caption((reply.state+" · " if reply else "MovieLens only · ")+f"{len(archive)} archive matches")
        if hits:
            self.show_keys(hits,"unified")
        else:
            st.info("No titles on this page. Try the original title, fewer words, or page one.")

    def catalogue(self):
        st.title("Live movie catalogue")
        if not self.ready:
            st.info("Live listings require a configured TMDB connection. Browse the MovieLens archive for the offline demonstration.")
            st.markdown("[Browse the archive](./discover)")
            return
        requested=st.query_params.get("collection")
        section_name=st.selectbox("Collection",SECTIONS,index=SECTIONS.index(requested) if requested in SECTIONS else 0)
        filters={}
        popularity_min=0.
        if section_name=="South Indian Cinema":
            filters["with_original_language"]=st.selectbox("Film language",list(SOUTH),format_func=SOUTH.get)
        if section_name=="Filter the catalogue":
            a,b,c=st.columns(3)
            year=a.number_input("Release year (0 for any)",0,date.today().year+10,0)
            country=b.selectbox("Country of origin",["",*COUNTRIES],format_func=lambda x:COUNTRIES.get(x,"Any country"))
            language=c.selectbox("Original language",["",*LANGUAGES],format_func=lambda x:LANGUAGES.get(x,"Any language"))
            genre=a.selectbox("Genre",[0,*GENRES],format_func=lambda x:GENRES.get(x,"Any genre"))
            stars=b.slider("Minimum TMDB rating",0.,10.,0.,.5)
            phase=c.selectbox("Release date status",["Any","Released","Upcoming"])
            order=a.selectbox("Order by",["Most popular","Least popular","Newest","Highest rating"])
            popularity_min=b.number_input("Minimum popularity on this page",0.,value=0.,step=1.)
            filters.update(primary_release_year=year or None,with_genres=genre or None,with_origin_country=country,
                with_original_language=language,sort_by={"Most popular":"popularity.desc","Least popular":"popularity.asc",
                "Newest":"primary_release_date.desc","Highest rating":"vote_average.desc"}[order])
            if stars:
                filters["vote_average.gte"]=stars
            if phase!="Any":
                filters["primary_release_date.lte" if phase=="Released" else "primary_release_date.gte"]=str(
                    date.today() if phase=="Released" else date.today()+timedelta(days=1))
        if section_name=="International Cinema":
            st.caption("Worldwide discovery across all original languages and countries.")
        elif section_name in ("Hollywood","Bollywood","South Indian Cinema","Korean Cinema","Japanese Cinema"):
            st.caption("Collections use country of origin and original language as approximations of film industries.")
        signature=(section_name,tuple(filters.items()),popularity_min)
        if st.session_state.get("live_filter")!=signature:
            st.session_state.update(live_filter=signature,live_page=1)
        page=1 if section_name.startswith("Trending") else st.number_input("Catalogue page",1,500,key="live_page")
        reply=browse(self.client,section_name,page,filters,self.offline)
        films=[f for f in page_movies(reply) if f["popularity"]>=popularity_min]
        st.caption(f"{reply.state} · {len(films)} films on this page")
        if films:
            self.show_keys([self.remember(f) for f in films],"catalogue")
        else:
            st.info("No films available for this page or filter. Try the archive or a broader selection.")

    def details(self):
        key=st.query_params.get("id","")
        if not re.fullmatch(r"(ml|tmdb):[1-9]\d{0,9}",key):
            st.title("Movie details")
            st.markdown("[Choose a film from search](./search)")
            return
        r=self.local(key)
        detail=self.fetch(key)
        if detail:
            key=self.remember(detail)
            r=self.local(key)
        f=detail or self.data_for(key)
        if r is None and "id" not in f:
            st.title(f["title"])
            st.info("Details need a live connection or a recent cached record.")
            self.button(key,"missing_"+key)
            return
        section("Movie details")
        self.hero(f,key,"Film dossier",f"TMDB {f['rating']:.1f}/10" if f.get("rating") is not None else (
                  f"MovieLens {r.average:.2f}/5" if r is not None and pd.notna(r.average) else "Unrated"),"",detail=True)
        poster,info=st.columns([1,3])
        with poster:
            st.html(poster_markup(self.images,f,self.offline,342,self.client,detail=True))
            if detail and not self.offline and (f.get("poster") or f.get("backdrop")):
                if st.button("Keep artwork for offline demo"):
                    urls=[image_url(self.images,f.get(kind),kind,size) for kind,size in (("poster",342),("backdrop",1280))]
                    kept=sum(self.client.save_art(url) for url in urls if url)
                    st.caption(f"{kept} images available offline for up to seven days.")
        with info:
            st.subheader("Synopsis")
            st.write(f.get("overview") or "No synopsis available in the local archive.")
            values=[("Release",f.get("date")),("Runtime",f"{f['runtime']} min" if f.get("runtime") else ""),
                    ("Original language",LANGUAGES.get(f.get("lang"),f.get("lang"))),("Countries",", ".join(f.get("countries",()))),
                    ("Director",", ".join(f.get("director",()))),("Cast",", ".join(f.get("cast",()))),("Status",f.get("status"))]
            for label,value in values:
                if value:
                    st.text(label+"  ·  "+value)
        if r is None or r["count"]<3:
            st.caption("New Release — Limited Rating History" if self.recent(f) else "Limited MovieLens rating history")
        if st.button("Find similar movies",type="primary",key="more_"+key):
            st.session_state["similar_to"]=key
        if st.session_state.get("similar_to")==key:
            supported=(r is not None and r["count"]>=3 and
                       not self.engine.rank([int(r.movieId)],method="Collaborative",k=1).empty)
            if supported:
                from .ui_components import grid
                recs=self.engine.recommend([int(r.movieId)],k=6)
                section("Hybrid AI Recommendation","Verified MovieLens ranking")
                grid(recs,{int(v[3:]) for v in self.saved if v.startswith("ml:")},"dossier",self)
            if detail or not supported:
                self.cold_results([key])

    @staticmethod
    def recent(f):
        try:
            return date.fromisoformat(f.get("date",""))>=date.today()-timedelta(days=365)
        except ValueError:
            return False
