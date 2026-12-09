import numpy as np
from .fusion import fuse, selection
from .content_filter import ContentFilter
from .collaborative_filter import CollaborativeFilter
from .preprocessing import filter_movies

METHODS = ("Popularity", "Content", "Collaborative", "Hybrid")


class Recommender:
    def __init__(self, movies, ratings):
        self.movies = movies.reset_index(drop=True)
        self.ids = self.movies.movieId.to_numpy()
        self.rows = {int(mid): i for i, mid in enumerate(self.ids)}
        self.content = ContentFilter(self.movies.features)
        self.collaborative = CollaborativeFilter(self.ids, ratings)
        self.counts = self.movies["count"].to_numpy()

    def rank(self, seeds, method="Hybrid", k=10, excluded=(), allowed=None, content_weight=None, fusion=None):
        if method == "Hybrid" and fusion is None:
            chosen = selection()
            fusion = chosen["hybrid"]
            if content_weight is None:
                content_weight = chosen["weights"][fusion]
        if content_weight is None:
            content_weight = .6
        if method not in METHODS or not 0 <= content_weight <= 1 or k < 1:
            raise ValueError("Check the algorithm, weight and positive list length.")
        seeds = list(dict.fromkeys(int(i) for i in seeds))
        unknown = [i for i in seeds if i not in self.rows]
        if unknown:
            raise ValueError(f"Unknown MovieLens IDs: {unknown}")
        if not seeds and method != "Popularity":
            raise ValueError("Select at least one favourite movie.")
        eligible = ~np.isin(self.ids, [*seeds, *excluded])
        if allowed is not None:
            eligible &= np.isin(self.ids, list(allowed))
        content = np.zeros(len(self.ids))
        collab = np.zeros_like(content)
        evidence = np.zeros(len(self.ids), dtype=int)
        if method == "Popularity":
            score = self.counts / max(self.counts.max(), 1)
        else:
            for mid in seeds:
                row = self.rows[mid]
                if method in ("Content", "Hybrid"):
                    content += self.content.against(row)
                if method in ("Collaborative", "Hybrid"):
                    values, available = self.collaborative.against(row)
                    collab += values
                    evidence += available
            # Both inputs are bounded: unit-vector cosine, clipped to positive agreement.
            # Average supported CF contributions; average content over all selected films.
            content /= len(seeds)
            collab /= np.maximum(evidence, 1)
            if method == "Content":
                score = content
            elif method == "Collaborative":
                score = collab
            else:
                seed_counts = self.counts[[self.rows[mid] for mid in seeds]]
                score = fuse(content, collab, evidence, eligible, seed_counts, fusion, content_weight)
        candidates = np.flatnonzero(eligible & (score > 0))
        order = np.lexsort((self.ids[candidates], -self.counts[candidates], -score[candidates]))
        picks = candidates[order[:k]]
        result = self.movies.iloc[picks].copy()
        result["score"] = np.clip(score[picks], 0, 1)
        result["content_score"] = content[picks]
        result["collaborative_score"] = collab[picks]
        result["supported_seeds"] = evidence[picks]
        return result

    def recommend(self, seeds, method="Hybrid", k=10, genres=(), minimum=0., years=None, content_weight=None):
        chosen = selection() if method == "Hybrid" else None
        if content_weight is None:
            content_weight = chosen["weights"][chosen["hybrid"]] if chosen else .6
        allowed = filter_movies(self.movies, genres=genres, minimum=minimum, years=years).movieId
        result = self.rank(seeds, method, k, allowed=allowed, content_weight=content_weight,
                           fusion=chosen["hybrid"] if chosen else None)
        seed_genres = {g for mid in seeds for g in self.movies.iloc[self.rows[mid]].genres.split("|") if g}
        reasons = []
        for r in result.itertuples():
            shared = sorted(seed_genres.intersection(r.genres.split("|")))
            parts = []
            if method == "Popularity":
                parts.append(f"Ranked by {r.count:,} historical MovieLens ratings.")
            if method in ("Content", "Hybrid") and r.content_score > 0 and (content_weight > 0 or method == "Content" or r.collaborative_score == 0):
                parts.append("Shares " + ", ".join(shared[:3]) + " with your selection." if shared else
                             "Shares terms in the MovieLens genre and tag profile.")
            if method in ("Collaborative", "Hybrid") and r.collaborative_score > 0 and (method == "Collaborative" or content_weight < 1):
                if r.supported_seeds == 1:
                    parts.append("Viewer ratings follow a similar pattern for one of your selected films.")
                else:
                    parts.append(f"Viewer ratings show positive average agreement across {r.supported_seeds} comparable favourites.")
            if method == "Hybrid" and not r.supported_seeds:
                parts.append("Only content supplied evidence for this candidate.")
            reasons.append(" ".join(parts))
        result["reason"] = reasons
        return result

