"""CINEVERSE entry point. Run with python -m streamlit run app.py."""
import json
import math
from urllib.parse import quote
import joblib
import pandas as pd
import streamlit as st
from src.data_loader import ROOT, OUTPUT, MODEL, RAW, FILES, load_raw, fingerprint
from src.preprocessing import filter_movies, clean, stats
from src.hosted import ARCHIVE, fit_archive, session_database
from src.ui_components import art, section, facts, grid, stretch_kwarg
from src.fusion import selection
from src.live_ui import LiveView, resources
from src.live_catalogue import browse, page_movies, SECTIONS
from src.tmdb import NOTICE

st.set_page_config(page_title="CINEVERSE · Movie discovery", page_icon="🎬", layout="wide")
st.html("<style>" + (ROOT/"assets/styles/cinema.css").read_text(encoding="utf-8") + "</style>")


@st.cache_resource(show_spinner="Opening the film archive…")
def load_app(hosted, stamps):
    if hosted:
        engine, data = fit_archive()
    else:
        bundle = joblib.load(MODEL)
        if bundle["hashes"] != fingerprint():
            raise ValueError("The dataset changed. Run setup.bat to rebuild the catalogue and model.")
        engine = bundle["engine"]
        data = clean(load_raw())
    names = dict(zip(engine.movies.movieId, engine.movies.title))
    return engine, data["ratings"], stats(engine.movies, data), names, list(names)


try:
    hosted = globals().get("CLOUD_DEPLOYMENT", False)
    inputs = [ARCHIVE] if hosted else [MODEL, *(RAW/f"{n}.csv" for n in FILES)]
    stamps = tuple(p.stat().st_mtime_ns for p in inputs)
    engine, ratings, stat, names, ids = load_app(hosted, stamps)
except (OSError, ValueError, EOFError, KeyError) as exc:
    st.error("Could not load the bundled MovieLens archive." if hosted else f"Run setup.bat in the project directory. Details: {exc}")
    st.stop()
movies = engine.movies
genres = stat["genre_names"]
year_range = (int(movies.year.min()), int(movies.year.max()))


def recommend_from(selected):
    st.session_state["seed_prefill"] = list(selected)
    st.session_state.pop("result_spec", None)
    st.switch_page(recommend_page)


def home():
    if hosted and st.query_params.get("id"):
        if st.button("← Back to Home", key="back_home_film"):
            st.query_params.clear()
            st.rerun()
        live.details()
        return
    if hosted and st.query_params.get("collection"):
        if st.button("← Back to Home", key="back_home_collection"):
            st.query_params.clear()
            st.rerun()
        live.catalogue()
        return
    films=live.spotlight()
    if live.ready:
        shelves=((SECTIONS[0],"Trending today","trending"),(SECTIONS[2],"Latest releases","released"),
                 (SECTIONS[3],"Now playing in India","theatres"))
        for collection_name,heading,widget in shelves:
            if widget=="trending":
                titles,state=films,live.status
            else:
                reply=browse(live.client,collection_name,offline=live.offline)
                titles,state=page_movies(reply),reply.state
            if titles:
                route_prefix = "./?collection=" if hosted else "./cinema?collection="
                section(heading,state,route_prefix+quote(collection_name))
                # Cover the page's illustrated films first, preserving provider order within each group.
                covers=sorted(titles,key=lambda film:not film["poster"])[:5]
                live.show_keys([live.remember(f) for f in covers],widget,shelf=True)
    if hasattr(live,"status"):
        st.caption(live.status)
    st.page_link(search_page,label="Search both catalogues",icon=":material/search:")
    picked = st.selectbox("Search the movie catalogue",ids,format_func=names.get,index=None,placeholder="Search by movie title…", key="home_search")
    if picked is not None:
        if st.button(f"Find films like {engine.movies.iloc[engine.rows[picked]]['name']}",type="primary"):
            recommend_from([picked])
    section("Featured films","Highest average rating among films with at least 100 ratings")
    featured = movies[movies["count"]>=100].sort_values(["average","count","movieId"],ascending=[False,False,True]).head(3)
    grid(featured,saved,"feature",live)
    section("Audience favourites","Most rated in this historical MovieLens snapshot")
    grid(movies.nlargest(3,"count"),saved,"popular",live)
    section("Explore by genre")
    genre = st.selectbox("Browse a genre",genres,index=genres.index("Sci-Fi"))
    if st.button("Explore this genre",icon=":material/explore:"):
        st.session_state["genre_prefill"] = [genre]
        st.switch_page(discover_page)
    facts(stat)


def limits(prefix):
    a,b=st.columns(2)
    minimum=a.slider("Minimum average rating",0.,5.,0.,.5,key=f"{prefix}_rating")
    period=b.slider("Release year range",*year_range,year_range,key=f"{prefix}_years")
    return minimum, None if period==year_range else period


def recommend():
    st.title("Find your next film")
    st.write("Choose films you love. CINEVERSE compares their genres, tags and viewer ratings.")
    if "seed_prefill" in st.session_state:
        st.session_state["seed_movies"] = st.session_state.pop("seed_prefill")
    chosen = selection()
    algorithms = ["Hybrid","Content","Collaborative"]
    with st.form("recommend_form"):
        seeds=st.multiselect("Favourite movies",ids,format_func=names.get,key="seed_movies",placeholder="Search for one or more films")
        prefs=st.multiselect("Preferred genres",genres,placeholder="Any genre")
        minimum,period=limits("rec")
        left,right=st.columns(2)
        method=left.selectbox("Algorithm",algorithms,index=algorithms.index(chosen["default"]))
        count=right.number_input("Number of recommendations",1,30,6,1)
        with st.expander("Hybrid weighting"):
            weight=st.slider("Content contribution (%)",0,100,round(100*chosen["weights"][chosen["hybrid"]]),5)
            st.caption("Applies to Hybrid. If the entire request has no positive rating match, it uses content alone.")
        submitted=st.form_submit_button("Generate recommendations",type="primary",icon=":material/auto_awesome:")
    if submitted:
        st.session_state["result_spec"] = (seeds,method,count,prefs,minimum,period,weight/100)
    if "result_spec" in st.session_state:
        spec=st.session_state["result_spec"]
        if not spec[0]:
            st.info("Select at least one favourite movie to generate a list.")
            return
        result=engine.recommend(*spec)
        labels={"Hybrid":"Hybrid AI Recommendation","Content":"Content-Based AI Recommendation",
                "Collaborative":"Collaborative filtering"}
        section("Your recommendations",f"{labels[spec[1]]} · {len(result)} films")
        st.caption("Match scores measure ranking similarity on a 0–100 scale. Higher scores indicate a closer match.")
        if result.empty:
            st.info("No films qualified. Broaden the filters or try the hybrid model for a content fallback.")
        grid(result,saved,"rec",live)


def discover():
    st.title("Discover movies")
    if "genre_prefill" in st.session_state:
        st.session_state["discover_genres"] = st.session_state.pop("genre_prefill")
    query=st.text_input("Search movies",placeholder="Enter a film title")
    prefs=st.multiselect("Genres",genres,key="discover_genres")
    minimum,period=limits("discover")
    sort=st.selectbox("Sort films",["Most rated","Highest average","Newest first","Title A–Z"])
    col={"Most rated":"count","Highest average":"average","Newest first":"year","Title A–Z":"name"}[sort]
    result=filter_movies(movies,query,prefs,minimum,period).sort_values([col,"movieId"],ascending=[col=="name",True])
    if result.empty:
        st.info("No titles match these filters.")
        return
    pages=math.ceil(len(result)/9)
    signature=(query,tuple(prefs),minimum,period,sort)
    if st.session_state.get("browse_filter") != signature:
        st.session_state["browse_filter"]=signature
        st.session_state["browse_page"]=1
    page=st.number_input(f"Page (1–{pages:,})",1,pages,key="browse_page")
    section("Film catalogue",f"{len(result):,} results · Page {page} of {pages}")
    grid(result.iloc[(page-1)*9:page*9],saved,"browse",live)


def collection():
    st.title("My favourites")
    st.caption("Your favourites are private to this browser session. A reload or server restart can clear them."
               if hosted else "Your collection is saved in SQLite on this computer.")
    selected=movies[movies.movieId.isin(saved)]
    external=sorted(k for k in live.saved if k.startswith("tmdb:"))
    if selected.empty and not external:
        st.info("Your collection is empty. Save a film from Home or Discover movies.")
        st.page_link(discover_page,label="Explore the catalogue",icon=":material/explore:")
        return
    if st.button("Recommend from my collection",type="primary",icon=":material/auto_awesome:"):
        if not external:
            recommend_from(selected.movieId)
        st.session_state["collection_matches"]=True
    if external:
        pages=math.ceil(len(external)/8)
        offset=st.number_input("Saved live films page",1,max(1,pages),1)-1 if pages>1 else 0
        shown=external[offset*8:(offset+1)*8]
        for key in shown:
            f=live.fetch(key)
            if f:
                live.remember(f)
        if st.session_state.get("collection_matches"):
            if not selected.empty and not engine.rank(selected.movieId.tolist(),"Collaborative",k=1).empty:
                section("Hybrid AI Recommendation","Historical favourites in your collection")
                grid(engine.recommend(selected.movieId.tolist(),k=6),saved,"collection_rec",live)
            live.cold_results(list(live.saved))
    section("Saved films",f"{len(live.saved)} in your collection")
    if len(selected)>9:
        saved_page=st.number_input("Saved archive films page",1,math.ceil(len(selected)/9),1)
        selected=selected.iloc[(saved_page-1)*9:saved_page*9]
    grid(selected,saved,"saved",live)
    if external:
        live.show_keys(shown,"external_saved")


def chart(frame,x,y,title,kind="bar"):
    import plotly.express as px
    fn=px.line if kind=="line" else px.bar
    fig=fn(frame,x=x,y=y,title=title,color_discrete_sequence=["#c48193" if kind=="bar" else "#ab8af2"])
    fig.update_layout(height=330,margin=dict(l=15,r=15,t=50,b=10),paper_bgcolor="#12141c",plot_bgcolor="#12141c",
                      font_color="#efeaf2",title_font_size=16)
    st.plotly_chart(fig,**stretch_kwarg(st.plotly_chart),theme=None,config={"displaylogo":False})


def analytics():
    st.title("Dataset analytics")
    facts(stat)
    exploded=movies.assign(Genre=movies.genres.str.split("|")).explode("Genre")
    exploded=exploded[exploded.Genre.ne("")]
    left,right=st.columns(2)
    with left:
        chart(exploded.Genre.value_counts().rename_axis("Genre").reset_index(name="Films"),"Genre","Films","Films by genre")
        chart(movies.year.value_counts().sort_index().rename_axis("Year").reset_index(name="Films"),"Year","Films","Films by release year","line")
        top=movies.nlargest(10,"count").rename(columns={"name":"Film","count":"Ratings"})
        chart(top,"Film","Ratings","Ten most-rated films")
    with right:
        chart(ratings.rating.value_counts().sort_index().rename_axis("Stars").reset_index(name="Ratings"),"Stars","Ratings","Rating distribution")
        avg=ratings.merge(exploded[["movieId","Genre"]],on="movieId").groupby("Genre").rating.mean().reset_index(name="Mean stars")
        chart(avg,"Genre","Mean stars","Mean viewer rating by genre")
    section("Offline evaluation","Global chronological holdout")
    path=OUTPUT/"evaluation.csv"
    if path.exists():
        metrics=pd.read_csv(path)
        stage=st.radio("Evaluation period",["Final test","Validation"],horizontal=True)
        if stage=="Validation":
            metrics=pd.read_csv(OUTPUT/"validation.csv")
            st.caption("Earlier period used to choose fusion weights. Values in model names are the content weights.")
        else:
            st.caption("Frozen weights, refitted on data through 22 March 2016. The original hybrid is the 60/40 reference.")
        labels={"precision":"Precision@10","recall":"Recall@10","hit_rate":"Hit rate@10","ndcg":"NDCG@10",
                "coverage":"Catalogue coverage","mean_inference_ms":"Mean inference (ms)"}
        metric=st.selectbox("Evaluation metric",list(labels),format_func=labels.get,index=3)
        chart(metrics,"algorithm",metric,f"{labels[metric]} by algorithm")
        st.dataframe(metrics,hide_index=True,**stretch_kwarg(st.dataframe))
        st.caption(f"Top {metrics.k.iloc[0]} recommendations per eligible user. {metrics.users.iloc[0]} users. Inference time is measured in milliseconds.")
    else:
        st.info("Run python -m scripts.evaluate_model to populate the comparison.")


def about():
    st.title("How CINEVERSE works")
    st.write("A recommender sorts a catalogue into a short list for a particular viewer. Your selected films provide the starting point.")
    flow=ROOT/"documentation/figures/architecture.png"
    if flow.exists():
        st.image(str(flow),caption="From MovieLens records to a ranked shortlist.",**stretch_kwarg(st.image))
    for label,body in [
        ("Content-based filtering","Each film has a text profile built from its genres and viewer tags. TF-IDF gives distinctive words more weight. Cosine similarity compares the direction of two profiles. A larger value means more shared emphasis."),
        ("Collaborative filtering","Two films can appeal to the same viewers even if their genres differ. We compare sparse columns of viewer preferences, measured relative to three stars. Pairs need two shared raters and each film needs three ratings."),
        ("Hybrid ranking","Each component is averaged across your favourites, using supported comparisons for collaborative filtering. We scale each list by its strongest eligible positive score. Validation selected 5% content and 95% collaborative weight. An unsupported film can receive the content contribution. When the whole query has no positive rating match, we return content results."),
        ("Recommendation workflow","Select films → set preferences → calculate similarities → exclude the selected films and apply filters → sort the positive scores → save favourites."),
        ("Limitations","MovieLens Latest Small records historical activity through 2018. Some titles lack tags, years or ratings. Similar genre profiles can tie. Local favourites are shared by anyone using this installation. Match scores describe similarity and carry no probability interpretation.")]:
        st.subheader(label)
        st.write(body)
    st.markdown("[MovieLens Latest Small and usage terms](https://grouplens.org/datasets/movielens/latest/)")
    st.caption("Data by GroupLens Research, University of Minnesota. Harper and Konstan (2015). Genre artwork created for CINEVERSE.")
    st.subheader("Live catalogue credits")
    st.image(str(ROOT/"assets/images/tmdb.svg"),width=90)
    st.write(NOTICE)
    st.markdown("[The Movie Database](https://www.themoviedb.org) provides live metadata, trailers and artwork when configured. The historical evaluation uses MovieLens alone.")
    st.write("For films without viewer interactions, CINEVERSE compares sparse text features from the archive and the live films browsed in this session. The cosine score has its own scale. No held-out accuracy has been measured for this catalogue.")


home_page=st.Page(home,title="Home",icon=":material/home:",default=True)
recommend_page=st.Page(recommend,title="AI recommendations",url_path="recommend",icon=":material/auto_awesome:")
discover_page=st.Page(discover,title="Discover movies",url_path="discover",icon=":material/explore:")
collection_page=st.Page(collection,title="My favourites",url_path="favourites",icon=":material/bookmarks:")
analytics_page=st.Page(analytics,title="Analytics",url_path="analytics",icon=":material/bar_chart:")
about_page=st.Page(about,title="About AI",url_path="about",icon=":material/hub:")
def live_catalogue():
    live.catalogue()

def search_catalogues():
    live.search()

def film_details():
    live.details()

live_page=st.Page(live_catalogue,title="Live catalogue",url_path="cinema",icon=":material/theaters:")
search_page=st.Page(search_catalogues,title="Movie search",url_path="search",icon=":material/search:")
film_page=st.Page(film_details,title="Film dossier",url_path="film")
pages=[home_page,live_page,search_page,recommend_page,discover_page,collection_page,analytics_page,about_page,film_page]
current=st.navigation(pages,position="hidden")
with st.sidebar:
    st.html('<div class="word"><span class="aperture" aria-hidden="true">▶</span>CINEVERSE</div><div class="brand-sub">Discover your next favourite.</div>')
    st.html('<div class="rail-label">Screening room</div>')
    for page in pages[:6]:
        st.page_link(page,**stretch_kwarg(st.page_link))
    st.html('<div class="rail-label">Behind the screen</div>')
    for page in pages[6:8]:
        st.page_link(page,**stretch_kwarg(st.page_link))
    demo=st.toggle("Offline demo",value=not resources().enabled,help="External requests stop. Recent metadata and the full MovieLens archive stay available.")
    st.caption("Offline demo" if demo else (resources().problem or "TMDB enabled") if resources().enabled else "MovieLens only · TMDB unconfigured")
live=LiveView(engine,demo,session_database(st.session_state) if hosted else None,hosted=hosted)
saved={int(key[3:]) for key in live.saved if key.startswith("ml:")}
current.run()

