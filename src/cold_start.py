"""On-demand content retrieval using one vocabulary for the archive and a bounded live pool."""
from functools import lru_cache
import re
import numpy as np
from scipy.sparse import vstack
from sklearn.feature_extraction.text import HashingVectorizer

VECTOR = HashingVectorizer(n_features=2**18, alternate_sign=False, norm="l2", stop_words="english",
                           dtype=np.float32)


def profile(film):
    def tokens(prefix, items):
        return " ".join(prefix+"_"+re.sub(r"[^\w]+","",str(v).casefold()) for v in items if v)
    aliases={"sci-fi":"science fiction","children":"family","musical":"music"}
    genres=[aliases.get(g.casefold(),g.casefold()) for g in film.get("genres",()) if g]
    genre=tokens("genre",genres)
    director=tokens("person",film.get("director",()))
    return " ".join([genre]*3+[film.get("overview","")," ".join(film.get("keywords",())),
                    director,director,tokens("person",film.get("cast",())),tokens("lang",[film.get("lang","")])]).strip()


@lru_cache(maxsize=512)
def vector(description):
    return VECTOR.transform([description])


class ColdStart:
    def __init__(self, movies):
        self.keys=tuple("ml:"+str(k) for k in movies.movieId)
        self.rows={key:i for i,key in enumerate(self.keys)}
        self.descriptions=[profile({"genres":r.genres.split("|"),"keywords":(r.tags,)}) for r in movies.itertuples()]
        self.archive=VECTOR.transform(self.descriptions)

    def explanations(self, seeds, picks, live):
        analyze=VECTOR.build_analyzer()
        def terms(key):
            if key in live:
                return set(analyze(profile(live[key])))
            return set(analyze(self.descriptions[self.rows[key]])) if key in self.rows else set()
        selected=set().union(*(terms(key) for key in seeds))
        reasons={}
        for key in picks:
            common=selected.intersection(terms(key))
            genres=sorted(t[6:] for t in common if t.startswith("genre_"))
            words=sorted(t for t in common if "_" not in t)
            if genres:
                reasons[key]="Shared genre: "+", ".join(genres[:3])+"."
            elif words:
                reasons[key]="Shared descriptive terms: "+", ".join(words[:3])+"."
            else:
                people=any(t.startswith("person_") for t in common)
                language=any(t.startswith("lang_") for t in common)
                reasons[key]=("Shares a cast or director credit." if people else
                              "Shares the original language." if language else "Overlapping hashed metadata features.")
        return reasons

    def rank(self, seeds, live, limit=9):
        """One cosine per supported seed and candidate; only positive mean evidence ranks."""
        seeds=list(dict.fromkeys(seeds))
        descriptions={k:profile(f) for k,f in live.items()}
        descriptions={k:v for k,v in descriptions.items() if v}
        query=[]
        for key in seeds:
            if key in descriptions:
                q=vector(descriptions[key])
            elif key in self.rows:
                q=self.archive[self.rows[key]]
            else:
                continue
            if q.nnz:
                query.append(q)
        if not query:
            return []
        queries=vstack(query).tocsr()
        def score(matrix):
            return np.asarray((matrix @ queries.T).sum(axis=1)).ravel()/len(query)
        scores=dict(zip(self.keys,score(self.archive)))
        if descriptions:
            enriched=vstack([vector(t) for t in descriptions.values()]).tocsr()
            scores.update(zip(descriptions,score(enriched)))
        for key in seeds:
            scores.pop(key,None)
        best=sorted(((k,float(s)) for k,s in scores.items() if s>0),key=lambda pair:(-pair[1],pair[0]))
        return [(k,min(1.,s)) for k,s in best[:limit]]
