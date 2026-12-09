"""Server-side TMDB v3 access. Tokens never enter URLs, browser state or cache keys."""
from contextlib import closing
from dataclasses import dataclass, field
from email.utils import parsedate_to_datetime
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
from threading import BoundedSemaphore
import time
from io import BytesIO

import requests
from PIL import Image
from .data_loader import ROOT

BASE = "https://api.themoviedb.org/3"
RETENTION = 7 * 86400
NOTICE = "This product uses the TMDB API but is not endorsed or certified by TMDB."


@dataclass(frozen=True)
class Settings:
    token: str = field(default="", repr=False)
    region: str = "IN"
    language: str = "en-US"
    authorized: bool = False

    @classmethod
    def load(cls, path=None, secrets=None):
        values = {}
        path = Path(path or ROOT / ".env")
        if path.is_file():
            for line in path.read_text(encoding="utf-8-sig").splitlines():
                key, sep, value = line.partition("=")
                if sep and key.strip().startswith("TMDB_"):
                    values[key.strip()] = value.strip().strip("'\"")
        def get(key, default=""):
            value=os.environ.get(key)
            if value is None and secrets is not None:
                value=secrets.get(key)
                if value is None:
                    value=secrets.get(key.lower())
            return str(values.get(key, default) if value is None else value).strip()
        region = get("TMDB_REGION","IN").upper()
        language = get("TMDB_LANGUAGE","en-US")
        raw_token = get("TMDB_READ_ACCESS_TOKEN")
        if raw_token.lower().startswith("bearer "):
            raw_token = raw_token[7:]
        token = re.sub(r"\s+", "", raw_token)
        return cls(token, region if re.fullmatch("[A-Z]{2}",region) else "IN",
                   language if re.fullmatch("[a-z]{2}(-[A-Z]{2})?",language) else "en-US",
                   get("TMDB_AI_APP_AUTHORIZED").lower()=="true")


@dataclass(frozen=True)
class Reply:
    data: dict
    state: str


class TMDB:
    def __init__(self, settings, cache=None, transport=requests.get, clock=time.time, sleep=time.sleep):
        self.settings = settings
        self._default_cache = cache is None
        self.cache = Path(cache or ROOT / "data/tmdb-cache.sqlite3")
        self.transport, self.clock, self.sleep = transport, clock, sleep
        self.slots = BoundedSemaphore(3)
        self.pause_until = 0
        self.problem = ""
        self.misses = {}

    @property
    def enabled(self):
        return bool(self.settings.token and self.settings.authorized)

    def _open_db(self, target):
        target.parent.mkdir(parents=True,exist_ok=True)
        con=sqlite3.connect(target,timeout=15)
        con.execute("CREATE TABLE IF NOT EXISTS responses (key TEXT PRIMARY KEY, stamp REAL, body TEXT)")
        con.execute("CREATE TABLE IF NOT EXISTS artwork (url TEXT PRIMARY KEY, stamp REAL, content BLOB, mime TEXT)")
        con.execute("DELETE FROM responses WHERE stamp<=?",(self.clock()-RETENTION,))
        con.execute("DELETE FROM artwork WHERE stamp<=?",(self.clock()-RETENTION,))
        con.commit()
        return con

    def _db(self):
        try:
            return self._open_db(self.cache)
        except (OSError, sqlite3.OperationalError):
            if not self._default_cache:
                raise
            self.cache = Path(tempfile.gettempdir()) / "cineverse-tmdb-cache.sqlite3"
            return self._open_db(self.cache)

    @staticmethod
    def valid(path, data):
        if not isinstance(data, dict):
            return False
        if path=="/configuration":
            return isinstance(data.get("images"),dict)
        if path.startswith("/find/"):
            return isinstance(data.get("movie_results"),list)
        if re.fullmatch(r"/movie/\d+",path):
            return data.get("id")==int(path.split("/")[-1]) and isinstance(data.get("title"),str)
        if path=="/genre/movie/list":
            return isinstance(data.get("genres"),list)
        return isinstance(data.get("results"),list) and isinstance(data.get("total_pages",1),int)

    def get(self, path, params=None, *, offline=False, ttl=1800):
        if not self.settings.authorized:
            return Reply({}, "MovieLens mode · live access unconfigured")
        if not self.settings.token and not offline:
            offline=True
        params = dict(params or {})
        key = hashlib.sha256(json.dumps([path,params],sort_keys=True).encode()).hexdigest()
        with closing(self._db()) as con:
            row=con.execute("SELECT stamp, body FROM responses WHERE key=?",(key,)).fetchone()
        cached=json.loads(row[1]) if row else {}
        if row and (offline or self.clock()-row[0]<ttl):
            return Reply(cached,"Saved TMDB snapshot")
        fallback = lambda state: Reply(cached, state + (" · saved snapshot" if row else ""))
        if offline:
            return fallback("Offline")
        if self.misses.get(key,0)>self.clock():
            return fallback("Movie unavailable")
        with self.slots:
            if self.clock()<self.pause_until:
                return fallback(self.problem)
            for attempt in range(3):
                try:
                    response=self.transport(BASE+path,params=params,
                        headers={"Authorization":"Bearer "+self.settings.token,"Accept":"application/json","User-Agent":"CINEVERSE/1.0"},
                        timeout=(2.5,4),allow_redirects=False)
                    status=response.status_code
                    if status==200:
                        data=response.json()
                        if not self.valid(path,data):
                            return fallback("Unexpected TMDB response")
                        body=json.dumps(data,ensure_ascii=False)
                        if self.settings.token in body:
                            return fallback("Unexpected TMDB response")
                        with closing(self._db()) as con, con:
                            con.execute("INSERT OR REPLACE INTO responses VALUES (?,?,?)",(key,self.clock(),body))
                            con.execute("DELETE FROM responses WHERE key IN (SELECT key FROM responses ORDER BY stamp DESC LIMIT -1 OFFSET 384)")
                        self.problem=""
                        return Reply(data,"TMDB connected")
                    if status==404:
                        if len(self.misses)>=512:
                            self.misses.clear()
                        self.misses[key]=self.clock()+1800
                        return fallback("Movie unavailable")
                    if status == 401:
                        self.problem="TMDB rejected the credential (HTTP 401)"
                        self.pause_until=self.clock()+60
                        return fallback(self.problem)
                    if status == 403:
                        self.problem="TMDB denied access to the credential or host (HTTP 403)"
                        self.pause_until=self.clock()+60
                        return fallback(self.problem)
                    if status!=429 and status<500:
                        return fallback("TMDB request unavailable")
                    wait = 0.25 * 2**attempt
                    if status==429:
                        header=response.headers.get("Retry-After","")
                        try:
                            wait=max(wait,float(header))
                        except ValueError:
                            try:
                                wait=max(wait,parsedate_to_datetime(header).timestamp()-self.clock())
                            except (ValueError,TypeError,OverflowError):
                                pass
                        self.problem="TMDB rate limit"
                        if wait>2 or attempt==2:
                            self.pause_until=self.clock()+max(wait,2)
                            return fallback(self.problem)
                except (requests.RequestException,ValueError):
                    wait=0.25*2**attempt
                if attempt<2:
                    self.sleep(wait)
            self.problem="TMDB temporarily unreachable"
            self.pause_until=self.clock()+30
            return fallback(self.problem)

    def config(self, offline=False):
        return self.get("/configuration",offline=offline,ttl=86400).data.get("images",{})

    def saved_art(self,url):
        if not url or not self.settings.authorized:
            return ""
        with closing(self._db()) as con:
            row=con.execute("SELECT content,mime FROM artwork WHERE url=?",(url,)).fetchone()
        return "url(data:"+row[1]+";base64,"+base64.b64encode(row[0]).decode("ascii")+")" if row else ""

    def save_art(self,url,download=requests.get):
        """A viewer can keep a small, time-limited offline copy of a visited film's artwork."""
        if not self.enabled or not re.fullmatch(r"https://image\.tmdb\.org/t/p/(?:w\d{1,4}|original)/[\w-]+\.(?:jpg|jpeg|png|webp)",url):
            return False
        if self.saved_art(url):
            return True
        try:
            with self.slots, download(url,timeout=(2.5,4),stream=True,allow_redirects=False) as response:
                if response.status_code!=200 or not response.headers.get("Content-Type","").startswith("image/"):
                    return False
                raw=BytesIO()
                for chunk in response.iter_content(65536):
                    raw.write(chunk)
                    if raw.tell()>2_000_000:
                        return False
            raw.seek(0)
            with Image.open(raw) as img:
                if img.width*img.height>8_000_000 or img.format not in ("JPEG","PNG","WEBP"):
                    return False
                mime=Image.MIME[img.format]
                img.verify()
            with closing(self._db()) as con,con:
                con.execute("INSERT OR REPLACE INTO artwork VALUES (?,?,?,?)",(url,self.clock(),raw.getvalue(),mime))
                con.execute("DELETE FROM artwork WHERE url IN (SELECT url FROM artwork ORDER BY stamp DESC LIMIT -1 OFFSET 24)")
            return True
        except (requests.RequestException,OSError,ValueError,Image.DecompressionBombError):
            return False

    def details(self, movie_id, offline=False, full=True):
        movie_id=int(movie_id)
        if movie_id<=0:
            return Reply({},"Movie unavailable")
        params={"language":self.settings.language}
        if full:
            params.update(append_to_response="credits,videos,keywords,images",
                          include_image_language=self.settings.language[:2]+",null")
        return self.get(f"/movie/{movie_id}",params,offline=offline,ttl=86400)

    def find_imdb(self, imdb, offline=False):
        if not re.fullmatch(r"tt\d{7,10}",str(imdb)):
            return None
        reply=self.get("/find/"+imdb,{"external_source":"imdb_id","language":self.settings.language},
                       offline=offline,ttl=86400)
        films=reply.data.get("movie_results",[])
        if len(films)==1 and isinstance(films[0],dict) and isinstance(films[0].get("id"),int):
            return films[0]["id"]
        return None

    def search(self, query, page=1, offline=False):
        if not query.strip():
            return Reply({},"Enter a movie title")
        return self.get("/search/movie",{"query":query.strip()[:160],"include_adult":"false",
                        "language":self.settings.language,"page":max(1,min(500,int(page)))},offline=offline)


def image_url(config, file, kind="poster", width=342):
    if not isinstance(file,str) or not re.fullmatch(r"/[A-Za-z0-9_-]+\.(?:jpg|jpeg|png|webp)",file):
        return ""
    base=config.get("secure_base_url","")
    if base!="https://image.tmdb.org/t/p/" or kind not in ("poster","backdrop"):
        return ""
    sizes=config.get(kind+"_sizes",[])
    if not isinstance(sizes,list):
        return ""
    widths=sorted(int(x[1:]) for x in sizes if isinstance(x,str) and re.fullmatch(r"w\d{1,4}",x))
    size=next(("w"+str(x) for x in widths if x>=width), "w"+str(widths[-1]) if widths else "original")
    return base+size+file if size in sizes else ""
