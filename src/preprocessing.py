"""Clean the catalogue, retaining unknown metadata as unknown."""
import re
import numpy as np
import pandas as pd


def title_parts(title):
    text = " ".join(str(title).split())
    match = re.search(r"\((\d{4})\)\s*$", text)
    year = int(match[1]) if match else None
    title = text[:match.start()].strip() if match else text
    title = re.sub(r"^(.+), (The|A|An)$", r"\2 \1", title)
    return title, year


def clean(frames):
    data = {name: df.drop_duplicates().copy() for name, df in frames.items()}
    for name, df in data.items():
        numeric = [c for c in ["movieId", "userId", "timestamp", "rating"] if c in df]
        for col in numeric:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        df.dropna(subset=numeric, inplace=True)
        for col in set(numeric) - {"rating"}:
            if ((df[col] < 0) | (df[col] % 1 != 0)).any():
                raise ValueError(f"Invalid {col} in {name}")
            df[col] = df[col].astype("int64")
    movies = data["movies"].dropna(subset=["title"]).copy()
    movies = movies[movies.title.str.strip().ne("")].drop_duplicates("movieId")
    movies["genres"] = movies.genres.fillna("").replace("(no genres listed)", "")
    movies = movies.sort_values("movieId").reset_index(drop=True)
    if movies.empty:
        raise ValueError("Movie catalogue is empty.")
    for name in ["ratings", "tags", "links"]:
        if not data[name].movieId.isin(movies.movieId).all():
            raise ValueError(f"{name} contains an unknown movieId.")
    ratings = data["ratings"]
    if not (ratings.rating.between(.5, 5) & ((ratings.rating * 2) % 1 == 0)).all():
        raise ValueError("Ratings must use MovieLens half-star increments from 0.5 to 5.")
    ratings = ratings.sort_values("timestamp", kind="stable").drop_duplicates(["userId", "movieId"], keep="last")
    if ratings.empty:
        raise ValueError("No valid rating events.")
    tags = data["tags"].dropna(subset=["tag"]).copy()
    tags["tag"] = tags.tag.str.lower().str.split().str.join(" ")
    return dict(movies=movies, ratings=ratings, tags=tags[tags.tag.ne("")].drop_duplicates(),
                links=data["links"].drop_duplicates("movieId"))


def catalogue(data):
    movies = data["movies"].merge(data["links"], on="movieId", how="left", validate="one_to_one")
    parts = [title_parts(t) for t in movies.title]
    movies["name"] = [p[0] for p in parts]
    movies["year"] = pd.array([p[1] for p in parts], dtype="Int64")
    grouped = data["ratings"].groupby("movieId").rating.agg(["mean", "count"])
    movies["average"] = movies.movieId.map(grouped["mean"])
    movies["count"] = movies.movieId.map(grouped["count"]).fillna(0).astype(int)
    tags = data["tags"].groupby("movieId").tag.agg(lambda x: " ".join(sorted(set(x))))
    movies["tags"] = movies.movieId.map(tags).fillna("")
    # Prefix whole genre names to distinguish them from free-text tag tokens.
    genres = movies.genres.map(lambda s: " ".join("genre_" + re.sub(r"\W", "", g.lower()) for g in s.split("|") if g))
    movies["features"] = (genres + " " + genres + " " + movies.tags).str.strip()
    return movies.sort_values("movieId").reset_index(drop=True)


def filter_movies(movies, query="", genres=(), minimum=0., years=None):
    mask = movies.name.str.contains(query.strip(), case=False, regex=False, na=False)
    if genres:
        wanted = set(genres)
        mask &= movies.genres.map(lambda s: bool(wanted.intersection(s.split("|"))))
    if minimum > 0:
        mask &= movies.average.ge(minimum)
    if years is not None:
        mask &= movies.year.between(*years).fillna(False)
    return movies.loc[mask]


def stats(movies, data):
    genres = sorted(set("|".join(movies.genres).split("|")) - {""})
    return dict(movies=len(movies), users=int(data["ratings"].userId.nunique()), ratings=len(data["ratings"]),
                tags=len(data["tags"]), genres=len(genres), genre_names=genres,
                missing_years=int(movies.year.isna().sum()), unrated=int(movies.average.isna().sum()))

