"""Paginated discovery, stable identity and a common set of descriptive features."""
from datetime import date, timedelta
from functools import lru_cache
import re
import pandas as pd

GENRES={28:"Action",12:"Adventure",16:"Animation",35:"Comedy",80:"Crime",99:"Documentary",18:"Drama",
        10751:"Family",14:"Fantasy",36:"History",27:"Horror",10402:"Music",9648:"Mystery",10749:"Romance",
        878:"Science Fiction",10770:"TV Movie",53:"Thriller",10752:"War",37:"Western"}
SECTIONS=("Trending Today","Trending This Week","Latest Released Movies","Now Playing in India","Upcoming Movies",
          "Popular Worldwide","Top Rated Movies","Hollywood","Bollywood","South Indian Cinema","Korean Cinema",
          "Japanese Cinema","International Cinema","Filter the catalogue")
SOUTH={"ta":"Tamil","te":"Telugu","ml":"Malayalam","kn":"Kannada"}
LANGUAGES={"en":"English","hi":"Hindi",**SOUTH,"ko":"Korean","ja":"Japanese","fr":"French","es":"Spanish",
           "de":"German","zh":"Chinese","bn":"Bengali","mr":"Marathi","pt":"Portuguese","it":"Italian"}
COUNTRIES={"IN":"India","US":"United States","KR":"South Korea","JP":"Japan","GB":"United Kingdom","FR":"France",
           "CA":"Canada","DE":"Germany","ES":"Spain","HK":"Hong Kong","IT":"Italy","BR":"Brazil","CN":"China"}


def browse(client, section, page=1, filters=None, offline=False, today=None):
    today=today or date.today()
    filters=dict(filters or {})
    params={"language":client.settings.language,"page":max(1,min(500,int(page)))}
    path="/discover/movie"
    if section.startswith("Trending"):
        path="/trending/movie/"+("day" if section==SECTIONS[0] else "week")
        params.pop("page")
    elif section in (SECTIONS[3],SECTIONS[4],SECTIONS[5],SECTIONS[6]):
        name=dict(zip(SECTIONS[3:7],("now_playing","upcoming","popular","top_rated")))[section]
        path="/movie/"+name
        if name in ("now_playing","upcoming"):
            params["region"]="IN" if name=="now_playing" else client.settings.region
    else:
        params.update(include_adult="false",sort_by="popularity.desc")
        if section==SECTIONS[2]:
            params.update({"primary_release_date.gte":str(today-timedelta(days=45)),"primary_release_date.lte":str(today),
                           "sort_by":"primary_release_date.desc"})
        markets={"Hollywood":("US","en"),"Bollywood":("IN","hi"),"Korean Cinema":("KR","ko"),"Japanese Cinema":("JP","ja")}
        if section in markets:
            params["with_origin_country"],params["with_original_language"]=markets[section]
        elif section=="South Indian Cinema":
            lang=filters.pop("with_original_language","ta")
            params.update(with_origin_country="IN",with_original_language=lang if lang in SOUTH else "ta")
        params.update({k:v for k,v in filters.items() if v not in ("",None)})
    return client.get(path,params,offline=offline)


def numeric_id(value):
    if pd.isna(value):
        return None
    text=str(value).removesuffix(".0")
    return int(text) if text.isdigit() and int(text)>0 else None


def imdb_id(value):
    if pd.isna(value):
        return ""
    txt=str(value).removeprefix("tt").removesuffix(".0")
    return "tt"+txt.zfill(7) if txt.isdigit() else ""


class IdMap:
    def __init__(self, movies):
        self.forward={}
        self.reverse={}
        self.imdb={}
        self.by_imdb={}
        for r in movies.itertuples():
            mid=int(r.movieId)
            tid=numeric_id(r.tmdbId)
            imdb=imdb_id(r.imdbId)
            if imdb:
                self.imdb[mid]=imdb
                self.by_imdb[imdb]=mid
            if tid:
                self.forward[mid]=tid
                self.reverse[tid]=mid if tid not in self.reverse else None

    def external(self, mid, client, offline):
        tid=self.forward.get(mid)
        if tid and self.reverse.get(tid)==mid:
            return tid
        return client.find_imdb(self.imdb.get(mid,""),offline)

    def key(self, film):
        tid=film["id"]
        imdb=film.get("imdb_id")
        mid=self.by_imdb.get(imdb) if imdb else self.reverse.get(tid)
        return f"ml:{mid}" if mid else f"tmdb:{tid}"


def entries(value):
    return [v for v in value if isinstance(v,dict)] if isinstance(value,list) else []


def nested(data, key, child):
    block=data.get(key)
    return entries(block.get(child)) if isinstance(block,dict) else []


def textval(data,key):
    v=data.get(key)
    return v if isinstance(v,str) else ""


def movie(data):
    if not isinstance(data,dict) or type(data.get("id")) is not int or data["id"]<1 or data.get("adult") is True:
        return None
    title=textval(data,"title") or textval(data,"original_title")
    if not title:
        return None
    genres=[g["name"] for g in entries(data.get("genres")) if isinstance(g.get("name"),str)]
    if not genres and isinstance(data.get("genre_ids"),list):
        genres=[GENRES[g] for g in data["genre_ids"] if type(g) is int and g in GENRES]
    trailer=""
    for v in nested(data,"videos","results"):
        if v.get("official") is True and v.get("site")=="YouTube" and v.get("type")=="Trailer" and re.fullmatch(r"[\w-]{11}",str(v.get("key","")),re.ASCII):
            trailer="https://www.youtube.com/watch?v="+v["key"]
            break
    def names(items):
        return tuple(i["name"] for i in items if isinstance(i.get("name"),str))
    vote=data.get("vote_average")
    count=data.get("vote_count")
    countries=names(entries(data.get("production_countries")))
    if not countries and isinstance(data.get("origin_country"),list):
        countries=tuple(COUNTRIES.get(c,c) for c in data["origin_country"] if isinstance(c,str))
    def artwork(field,collection):
        return textval(data,field) or next((textval(i,"file_path") for i in nested(data,"images",collection) if textval(i,"file_path")),"")
    return dict(id=data["id"],title=title,original=textval(data,"original_title"),date=textval(data,"release_date"),
                overview=textval(data,"overview"),genres=tuple(genres),lang=textval(data,"original_language"),
                countries=countries,cast=names(nested(data,"credits","cast")[:6]),
                director=names([i for i in nested(data,"credits","crew") if i.get("job")=="Director"]),
                keywords=names(nested(data,"keywords","keywords")),poster=artwork("poster_path","posters"),
                backdrop=artwork("backdrop_path","backdrops"),trailer=trailer,status=textval(data,"status"),
                runtime=data.get("runtime") if isinstance(data.get("runtime"),int) else None,
                rating=vote if isinstance(vote,(float,int)) and 0<=vote<=10 and isinstance(count,int) and count>0 else None,
                imdb_id=textval(data,"imdb_id"),popularity=data.get("popularity") if isinstance(data.get("popularity"),(int,float)) else 0)


def page_movies(reply):
    return [m for row in entries(reply.data.get("results")) if (m:=movie(row))]


def unified(local, films, mapping):
    """Stable deduplication across originals, localized titles and MovieLens IDs."""
    results={}
    for f in films:
        results.setdefault(mapping.key(f),f)
    for row in local.itertuples():
        results.setdefault(f"ml:{row.movieId}",None)
    return results
