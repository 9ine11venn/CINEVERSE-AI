"""A single local collection. One short transaction per change."""
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from .data_loader import ROOT


def connect(path=None):
    db = Path(path or os.environ.get("CINEVERSE_DB") or ROOT / "data/favourites.sqlite3")
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db, timeout=5)
    with con:
        con.execute("BEGIN IMMEDIATE")
        con.execute("CREATE TABLE IF NOT EXISTS favourites (movie_id INTEGER PRIMARY KEY, saved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        con.execute("CREATE TABLE IF NOT EXISTS film_collection (key TEXT PRIMARY KEY, saved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        con.execute("CREATE TABLE IF NOT EXISTS film_alias (tid INTEGER PRIMARY KEY, mid INTEGER NOT NULL)")
        con.execute("CREATE TABLE IF NOT EXISTS migrations (version INTEGER PRIMARY KEY)")
        if not con.execute("SELECT 1 FROM migrations WHERE version=1").fetchone():
            con.execute("INSERT OR IGNORE INTO film_collection SELECT 'ml:'||movie_id,saved_at FROM favourites")
            con.execute("INSERT INTO migrations VALUES (1)")
    return con


def favourites(path=None):
    return {int(k[3:]) for k in collection_keys(path) if k.startswith("ml:")}


def collection_keys(path=None):
    with closing(connect(path)) as con:
        return {r[0] for r in con.execute("SELECT key FROM film_collection")}


def link_id(tid, mid, path=None):
    """Merge an IMDb-confirmed saved TMDB identity atomically, retaining its time."""
    with closing(connect(path)) as con, con:
        con.execute("INSERT OR REPLACE INTO film_alias VALUES (?,?)",(int(tid),int(mid)))
        con.execute("INSERT OR IGNORE INTO film_collection SELECT ?,saved_at FROM film_collection WHERE key=?",
                    (f"ml:{int(mid)}",f"tmdb:{int(tid)}"))
        con.execute("DELETE FROM film_collection WHERE key=?",(f"tmdb:{int(tid)}",))


def change_key(key, add=True, path=None):
    namespace, number=key.split(":")
    if namespace not in ("ml","tmdb") or not number.isdigit() or int(number)<1:
        raise ValueError("Invalid movie identifier")
    with closing(connect(path)) as con, con:
        con.execute("BEGIN IMMEDIATE")
        if namespace=="tmdb":
            row=con.execute("SELECT mid FROM film_alias WHERE tid=?",(int(number),)).fetchone()
            if row:
                key=f"ml:{row[0]}"
        query="INSERT OR IGNORE INTO film_collection(key) VALUES (?)" if add else "DELETE FROM film_collection WHERE key=?"
        con.execute(query,(key,))


def change(movie_id, add=True, path=None):
    change_key(f"ml:{int(movie_id)}",add,path)

