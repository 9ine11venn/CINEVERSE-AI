"""Global chronological backtest. The serving model is never loaded here."""
from time import perf_counter
import numpy as np
import pandas as pd
from .preprocessing import clean, catalogue
from .hybrid_recommender import Recommender, METHODS
from .fusion import FAMILIES, REFERENCE, selection

# Published final split of the verified September 2018 archive. Never reselect
# a boundary from the test outcomes during the optimization audit.
FINAL_CUTOFF = 1458635171
WEIGHTS = (.05, .15, .30, .60)


def split_events(raw, fraction=.8, cutoff=None):
    times = pd.to_numeric(raw["ratings"].timestamp, errors="coerce").dropna()
    if cutoff is None:
        cutoff = int(times.quantile(fraction, interpolation="lower"))
    before = {**raw}
    for table in ["ratings", "tags"]:
        before[table] = raw[table][pd.to_numeric(raw[table].timestamp, errors="coerce") <= cutoff]
    train = clean(before)
    # Restrict even the TF-IDF vocabulary and candidate set to movies observed before cutoff.
    known = set(train["ratings"].movieId) | set(train["tags"].movieId)
    train["movies"] = train["movies"][train["movies"].movieId.isin(known)]
    train["links"] = train["links"][train["links"].movieId.isin(known)]
    future = raw["ratings"][pd.to_numeric(raw["ratings"].timestamp, errors="coerce") > cutoff].copy()
    future = future.dropna().sort_values("timestamp", kind="stable").drop_duplicates(["userId","movieId"], keep="last")
    return train, future, cutoff


def metrics(recommended, relevant, k):
    hits = np.array([int(mid in relevant) for mid in recommended])
    dcg = (hits / np.log2(np.arange(len(hits)) + 2)).sum()
    ideal = (1 / np.log2(np.arange(min(k, len(relevant))) + 2)).sum()
    return [hits.sum() / k, hits.sum() / len(relevant), float(hits.any()), dcg / ideal]


def benchmark(raw, configs, k=10, fraction=.8, cutoff=None, diagnose=False):
    train, future, cutoff = split_events(raw, fraction, cutoff)
    engine = Recommender(catalogue(train), train["ratings"])
    known = set(engine.ids)
    histories = {u: h for u, h in train["ratings"].groupby("userId")}
    values = {label: [] for label in configs}
    emitted = {label: set() for label in configs}
    elapsed = {label: [] for label in configs}
    diagnostics = []
    relevant_events = 0
    cases = []
    for user, group in future.groupby("userId", sort=True):
        if user not in histories:
            continue
        history = histories[user].sort_values(["timestamp", "movieId"])
        seen = set(history.movieId)
        seeds = history.loc[history.rating >= 4, "movieId"].tail(5).tolist()
        relevant = (set(group.loc[group.rating >= 4, "movieId"]) & known) - seen
        if not seeds or not relevant:
            continue
        relevant_events += len(relevant)
        for label, (method, family, weight) in configs.items():
            start = perf_counter()
            ids = engine.rank(seeds, method, k, excluded=seen, fusion=family, content_weight=weight).movieId.tolist()
            elapsed[label].append((perf_counter() - start) * 1000)
            emitted[label].update(ids)
            values[label].append(metrics(ids, relevant, k))
        if diagnose:
            ranked = engine.rank(seeds, "Hybrid", len(known), excluded=seen, fusion=REFERENCE, content_weight=.6)
            # A one-change ablation: remove the candidate-specific fallback bonus.
            ablated = ranked.assign(ablation=.6*ranked.content_score+.4*ranked.collaborative_score)
            ablated = ablated[ablated.ablation > 0].sort_values(["ablation","count","movieId"],ascending=[False,False,True])
            cs = ranked.content_score
            fs = ranked.collaborative_score
            diagnostics.append(dict(user=int(user), positive_candidates=len(ranked),
                original_slots=len(ranked.head(k)), unsupported_top=int(ranked.head(k).supported_seeds.eq(0).sum()),
                unsupported_pool=int(ranked.supported_seeds.eq(0).sum()),
                content_positive_median=float(cs[cs>0].median()), cf_positive_median=float(fs[fs>0].median()),
                ablated_ndcg=float(metrics(ablated.movieId.head(k),relevant,k)[3])))
        cases.append(int(user))
    if not cases:
        raise ValueError("No evaluable returning users at this time split.")
    rows = []
    for method in configs:
        precision, recall, hit, ndcg = np.mean(values[method], axis=0)
        rows.append(dict(algorithm=method, k=k, users=len(cases), precision=precision, recall=recall,
                         hit_rate=hit, ndcg=ndcg, coverage=len(emitted[method]) / len(known),
                         mean_inference_ms=np.mean(elapsed[method])))
    audit = dict(cutoff_unix=cutoff, cutoff_utc=pd.Timestamp(cutoff, unit="s", tz="UTC").isoformat(),
                 train_ratings=len(train["ratings"]), future_ratings=len(future), train_tags=len(train["tags"]),
                 candidate_movies=len(known), future_users=int(future.userId.nunique()), eligible_users=len(cases),
                 eligible_relevant_items=relevant_events, evaluated_user_ids=cases, k=k, relevance_min=4,
                 max_recent_likes=5, train_fraction_target=fraction)
    if diagnose:
        audit["diagnostics"] = diagnostics
        audit["user_ndcg"] = {name:[float(row[3]) for row in observations]
                              for name,observations in values.items()}
    return pd.DataFrame(rows), audit


def validation_prefix(raw):
    prefix = dict(raw)
    for table in ("ratings", "tags"):
        prefix[table] = raw[table].loc[raw[table].timestamp <= FINAL_CUTOFF]
    return prefix


def base_configs():
    return {**{name:(name, None, None) for name in METHODS if name != "Hybrid"},
            REFERENCE:("Hybrid", REFERENCE, .6)}


def validate(prefix, k=10):
    if any(prefix[t].timestamp.max() > FINAL_CUTOFF for t in ("ratings", "tags")):
        raise ValueError("Validation must receive pre-test events only.")
    configs = base_configs()
    for family in FAMILIES:
        for weight in WEIGHTS:
            configs[f"{family} {weight:.2f}"] = ("Hybrid", family, weight)
    rows, audit = benchmark(prefix, configs, k, fraction=.75, diagnose=True)
    rows["family"] = [configs[name][1] or name for name in rows.algorithm]
    rows["content_weight"] = [configs[name][2] for name in rows.algorithm]
    ordered = rows.sort_values(["ndcg","precision"],ascending=False,kind="stable")
    finalists = ordered.drop_duplicates("family")
    hybrids = finalists[finalists.family.isin([REFERENCE,*FAMILIES])]
    hybrid = hybrids.iloc[0].family
    winner = finalists[finalists.family != "Popularity"].iloc[0]
    # Stability check against the established CF baseline, using validation
    # viewers only. The exploratory interval is conditional on the selected grid.
    observations = audit["user_ndcg"]
    difference = np.array(observations[winner.algorithm]) - observations["Collaborative"]
    samples = np.random.default_rng(42).choice(difference, size=(10000,len(difference)), replace=True)
    interval = np.quantile(samples.mean(axis=1), [.025,.975])
    default = winner.family if interval[0] > 0 else "Collaborative"
    chosen = dict(hybrid=hybrid, default="Hybrid" if default in hybrids.family.values else default,
                  best_validation=winner.algorithm, paired_ndcg_interval=interval.tolist(),
                  default_rule="Keep collaborative unless the validation winner has positive lower paired bootstrap bound (10,000 user resamples; seed 42).",
                  weights=dict(zip(hybrids.family,hybrids.content_weight)),
                  validation_start_exclusive=audit["cutoff_unix"], validation_end_inclusive=FINAL_CUTOFF,
                  criterion="Highest validation NDCG@10, then precision, then configuration order.")
    return rows, audit, chosen


def evaluate(raw, k=10, chosen=None):
    chosen = selection() if chosen is None else chosen
    configs = base_configs()
    for family in FAMILIES:
        configs[family] = ("Hybrid", family, chosen["weights"][family])
    return benchmark(raw, configs, k, cutoff=FINAL_CUTOFF)

