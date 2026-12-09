import base64
from functools import lru_cache
from html import escape
import inspect
import pandas as pd
import streamlit as st
from .data_loader import ROOT
from .database import change

ART = {"Sci-Fi":"orbit", "Crime":"city","Film-Noir":"city","Western":"dunes","War":"alpine",
       "Animation":"sunset","Adventure":"alpine","Comedy":"sunset","Thriller":"midnight",
       "Horror":"midnight","Drama":"forest","Romance":"ocean","Action":"dunes",
       "Documentary":"ocean","Fantasy":"forest","Mystery":"midnight","Children":"forest","Musical":"city"}


@lru_cache(maxsize=8)
def stretch_kwarg(fn):
    """Return width='stretch' when supported, falling back to use_container_width=True on Streamlit 1.49."""
    return {"width": "stretch"} if "width" in inspect.signature(fn).parameters else {"use_container_width": True}


@lru_cache(maxsize=24)
def art(name):
    path = ROOT / "assets/images" / (name + ".jpg")
    if not path.is_file():
        return "linear-gradient(140deg,#292038,#59434f)"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"url(data:image/jpeg;base64,{encoded})"


def section(title, detail="", collection_url=""):
    link = (f'<a href="{escape(collection_url)}" target="_self" aria-label="Browse {escape(title)}">'
            'Browse collection <span aria-hidden="true">→</span></a>') if collection_url else ""
    st.html(f'<div class="section-head"><h2>{escape(title)}</h2><span>{escape(detail)}</span>{link}</div>')


def facts(stat):
    cells = "".join(f"<div><strong>{stat[key]:,}</strong><small>{label}</small></div>" for key,label in
                    [("movies","Films in the catalogue"),("users","MovieLens users"),("ratings","Historical ratings"),("genres","Genre labels")])
    st.html(f'<div class="facts">{cells}</div>')


def card(row, saved, prefix, covers=None,collection_path=None,hosted=False):
    mid = int(row.movieId)
    genres = [g for g in row.genres.split("|") if g]
    genre = genres[(mid // 4) % len(genres)] if genres else "Film"
    rating = f"MovieLens {row.average:.2f} / 5" if pd.notna(row.average) else "MovieLens unrated"
    year = str(int(row.year)) if pd.notna(row.year) else "Year unknown"
    extra = ""
    if hasattr(row,"score"):
        extra = f'<p class="match">{row.score*100:.1f} / 100 match</p><p class="reason">{escape(row.reason)}</p>'
    with st.container(border=True):
        artwork=(covers or {}).get(mid,art(ART.get(genre,"alpine")))
        target = f"./?id=ml:{mid}" if hosted else f"./film?id=ml:{mid}"
        st.html(f'''<article class="film"><a class="film-cover" href="{target}" target="_self"><div aria-hidden="true" class="poster" style="background-image:{artwork}">
            <span class="stamp">{escape(genre)}</span></div><h3>{escape(row.name)}</h3></a>
            <p class="muted">{year} · {escape(" / ".join(genres) or "Genre unlisted")}</p>
            <p class="stars">{rating} <span class="muted"> · {row.count:,} {"rating" if row.count == 1 else "ratings"}</span></p>{extra}</article>''')
        if prefix == "browse":
            with st.expander("Movie details"):
                st.text(row.title)
                st.text(f"MovieLens ID {mid}")
                if pd.notna(row.imdbId):
                    st.text(f"IMDb ID tt{row.imdbId}")
                if pd.notna(row.tmdbId):
                    st.text(f"TMDB ID {row.tmdbId}")
                st.caption("MovieLens tag text")
                st.text(row.tags or "No viewer tags recorded.")
        is_saved = mid in saved
        if st.button("Remove favourite" if is_saved else "Add to favourites", key=f"{prefix}_{mid}",
                     icon=":material/bookmark_remove:" if is_saved else ":material/bookmark_add:", **stretch_kwarg(st.button)):
            change(mid, add=not is_saved,path=collection_path)
            st.rerun()


def grid(frame, saved, prefix, live=None):
    covers=live.historical_art(frame) if live else {}
    for start in range(0,len(frame),3):
        columns = st.columns(3)
        for column, row in zip(columns,frame.iloc[start:start+3].itertuples()):
            with column:
                card(row,saved,prefix,covers,live.collection_path if live else None,live.hosted if live else False)

