"""Build the editable report from the measured outputs. See README for PDF export."""
import inspect
import json
from pathlib import Path
import pandas as pd
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
from src.data_loader import ROOT, OUTPUT, load_raw
from src.preprocessing import clean, catalogue, title_parts
from src.content_filter import ContentFilter
from src.collaborative_filter import CollaborativeFilter
from src.evaluation import metrics
from scripts.report_layout import Report

SOURCES={
    1:"GroupLens Research, MovieLens Latest Small, September 2018 release, README, Summary and Usage License. https://grouplens.org/datasets/movielens/latest/",
    2:"F. Maxwell Harper and Joseph A. Konstan, “The MovieLens Datasets: History and Context,” ACM Transactions on Interactive Intelligent Systems 5, no. 4 (2015), article 19. https://doi.org/10.1145/2827872",
    3:"Badrul Sarwar, George Karypis, Joseph Konstan and John Riedl, “Item-Based Collaborative Filtering Recommendation Algorithms,” WWW 2001, 285–295. https://doi.org/10.1145/371920.372071",
    4:"Scikit-learn developers, Feature extraction, § Text feature extraction and TF–IDF term weighting. https://scikit-learn.org/stable/modules/feature_extraction.html",
    5:"Streamlit, Caching overview, especially st.cache_resource. https://docs.streamlit.io/develop/concepts/architecture/caching",
    6:"Kalervo Järvelin and Jaana Kekäläinen, “Cumulated Gain-Based Evaluation of IR Techniques,” ACM Transactions on Information Systems 20, no. 4 (2002), 422–446. https://doi.org/10.1145/582415.582418",
    7:"Python Software Foundation, sqlite3 — DB-API 2.0 interface for SQLite databases. https://docs.python.org/3/library/sqlite3.html"}


def build():
    r=Report(SOURCES)
    page,p,sub,tab=r.page,r.p,r.sub,r.table
    fig=ROOT/"documentation/figures"
    shots=ROOT/"documentation/screenshots"
    out=ROOT/"documentation"
    ds=json.loads((OUTPUT/"dataset.json").read_text())
    measured=json.loads((OUTPUT/"evaluation.json").read_text())
    audit=measured["protocol"]
    chosen=measured["selection"]
    validation=pd.read_csv(OUTPUT/"validation.csv")
    validation_audit=json.loads((OUTPUT/"validation.json").read_text())
    diagnostics=pd.DataFrame(validation_audit["diagnostics"])
    scores=pd.DataFrame(measured["results"])
    raw=clean(load_raw())
    films=catalogue(raw)
    counts=films["count"]
    data=raw["ratings"]
    page("Title page",show=False)
    def centered(text,size,bold=False,before=0,after=10):
        para=r.doc.add_paragraph()
        para.alignment=WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.space_before=Pt(before)
        para.paragraph_format.space_after=Pt(after)
        run=para.add_run(text)
        run.font.size=Pt(size)
        run.bold=bold
    centered("[Institution]",16,True,18)
    centered("BCA Artificial Intelligence and Machine Learning",13)
    centered("CINEVERSE",32,True,67,6)
    centered("AI Movie Recommendation System",19,True)
    centered("Discover your next favourite.",13)
    centered("Academic project report",14,False,35)
    centered("[Student name]",16,True,14,4)
    centered("Registration number   [Registration number]",12)
    centered("Section   [Section]     •     Course code   [Course code]",12)
    centered("Faculty guide   [Faculty name]",12)
    centered("Submission deadline   11 December 2026",12,False,34)
    page("Certificate template")
    p("[Institution]")
    p("Programme: BCA Artificial Intelligence and Machine Learning")
    sub("For completion by the reviewing faculty")
    p("Project title: CINEVERSE — AI Movie Recommendation System")
    p("Student: [Student name]     Registration number: [Registration number]")
    p("Section: [Section]     Course code: [Course code]")
    p("After examining the submitted report and demonstration, the authorised reviewer may complete the following statement in accordance with the programme’s requirements.")
    p("I have reviewed the work presented for the above project. My assessment of its completion and suitability for submission is recorded below.")
    p("Faculty assessment / remarks: [To be completed by the faculty reviewer]")
    for role in ["Faculty guide","Authorised academic reviewer"]:
        para=p("____________________________________")
        para.paragraph_format.space_before=Pt(38)
        p(f"{role} signature                 Name: [Name]                 Date: [Date]")
    page("Student declaration")
    p("I, [Student name], submit CINEVERSE — AI Movie Recommendation System for review in the BCA Artificial Intelligence and Machine Learning programme at [Institution].")
    p("The project uses the MovieLens Latest Small dataset from GroupLens Research. The report identifies this source, the algorithms used and the software on which the implementation depends. Recommendations and measurements in the submission can be reproduced from the included scripts and the identified dataset snapshot.")
    p("AI-assisted development was used to produce the implementation and supporting materials. By signing below, I confirm that I have reviewed the submitted work, tested the demonstration and disclosed assistance as required by my programme.")
    p("Registration number: [Registration number]     Section: [Section]")
    p("Course code: [Course code]")
    para=p("____________________________________")
    para.paragraph_format.space_before=Pt(48)
    p("[Student name], student signature")
    p("Place: [Place]                 Date: [Date]")
    page("Acknowledgement")
    p("I acknowledge GroupLens Research at the University of Minnesota for making the MovieLens dataset available for research. The anonymous viewers who rated and tagged films supplied the observations that make this project possible.[[1]]")
    p("The maintainers of Python, pandas, NumPy, SciPy and scikit-learn provided the tools used to turn those records into searchable film profiles and comparable rating vectors. Streamlit and Plotly made it possible to present the results in a form that a viewer can explore.")
    p("I also acknowledge the open-source projects behind SQLite, Joblib, Jupyter, Pytest, python-docx and ReportLab. Their tools support the saved collection, the reproducible notebook, the tests and the printed submission.")
    p("[Student name]")
    page("Abstract")
    p(f"A viewer who remembers one favourite film can still find it difficult to select another from a large catalogue. CINEVERSE accepts one or more favourites, compares each eligible title with them, and displays a short ranked list. It runs on a local Windows computer. The dataset contains {ds['movies']:,} films, {ds['ratings']:,} ratings and {ds['tags']:,} tag applications from {ds['users']} viewers.")
    p("The content model encodes genres and tags with TF-IDF. The second model compares sparse viewer-rating vectors. An earlier validation period selected 5% content and 95% collaborative contribution after per-query scaling. A query with no positive collaborative match uses content alone.")
    p("An optional TMDB catalogue supplies current listings and artwork under appropriate permission. A separate content engine can rank unseen films using available metadata. The system is also deployed publicly on Streamlit Community Cloud with session-isolated SQLite collections and Streamlit Secrets authentication. The numerical backtest below describes MovieLens.")
    win=scores.loc[scores.ndcg.idxmax()]
    hy=scores.loc[scores.algorithm.eq(chosen["hybrid"])].iloc[0]
    p(f"Seven frozen configurations were evaluated at K = 10 for {audit['eligible_users']} returning viewers. The selected weighted hybrid achieved NDCG {hy.ndcg:.4f}. Reciprocal rank fusion had the highest observed final NDCG ({win.ndcg:.4f}). The small cohorts and previously reported test split limit generalisation.")
    p("Keywords: recommender systems, MovieLens, sparse matrices, TF-IDF, item-based collaborative filtering, ranking evaluation.")
    page("Table of contents")
    toc=r.doc.add_paragraph()
    page("List of figures")
    lof=r.doc.add_paragraph()
    page("1  Introduction and project objectives")
    sub("Problem statement")
    p("A title search suits a viewer who already knows the film’s name. It offers little guidance to someone who remembers enjoying a previous film and wants another with related qualities. A high average rating alone can also be difficult to interpret: a five-star average may come from one viewer, while a slightly lower average may represent hundreds.")
    sub("Objectives")
    p("Given one or more selected films, produce an ordered list of different films. Make the evidence visible by showing the genres, average stars, rating count and reason for each choice. Provide genre, release-year and minimum-rating controls so a viewer can narrow the list before choosing a film.")
    p("Compare the algorithm with a reproducible baseline. A ranking that sounds plausible in a classroom demonstration still needs to be tested against choices recorded later in time. Preserve original IDs so that the notebook, the web application and the evaluation all refer to the same records.")
    sub("Scope")
    p("The historical experiment ranks movies in a fixed MovieLens snapshot. Live discovery adds film metadata through stable external IDs. A viewer can save either kind of movie in the local collection. Saving a favourite records a private preference and leaves the historical ratings intact.")
    page("2  Existing approaches and background")
    p("A historical popularity list answers a simple question: which films received the most ratings? It is easy to compute and explain. Two viewers with different tastes see a similar list after their known films are excluded. An average-star ranking answers a different question and depends strongly on how many people rated each title.")
    p("Harper and Konstan describe how the MovieLens datasets emerged from an operating recommendation service. A recorded rating reveals a choice to rate a particular movie. Exposure and participation affect which ratings enter the data. An empty cell is therefore an unknown opinion.[[2]]")
    p("Item-based collaborative filtering compares items through patterns of viewer interaction. Sarwar and colleagues examined item-to-item approaches. CINEVERSE adapts that idea to movie retrieval with a fixed neutral point, a minimum common-viewer rule and overlap shrinkage. It does not attempt to reproduce their experiments.[[3]]")
    tab("Table 1. Signals available to each approach",["Method","Evidence","Practical consequence"],[
        ["Popularity","Historical rating count","Offers a baseline without a taste profile."],
        ["Content","Genre and tag terms","Can connect films with few rating events."],
        ["Collaborative","Common viewers’ ratings","Can connect different genres."],
        ["Hybrid","Both fitted signals","Can switch to content when overlap is weak."]],[3.2,4.7,7.9])
    sub("Proposed system")
    p("Both personalised signals run behind one ranking function. The user can hold the inputs fixed and change the algorithm. This makes differences in the resulting lists visible during a demonstration.")
    page("3  Requirements and operating environment")
    tab("Table 2. Software and hardware requirements",["Component","Role or operating requirement"],[
        ["Computer","64-bit Windows 11 PC with a CPU, a browser, input device and writable project folder."],
        ["Python","Python 3.11 or 3.12. This submission was exercised on Python 3.12, 64-bit."],
        ["Scientific stack","pandas prepares tables, NumPy aggregates scores, SciPy stores CSR matrices, and scikit-learn fits the text features."],
        ["Interface and storage","Streamlit, Plotly, SQLite from the Python standard library and local JPEG artwork."],
        ["Reproduction","Joblib, Pytest and Jupyter. The version pins are in requirements.txt."],
        ["Report production","python-docx creates the editable report. Word or LibreOffice exports its print layout. ReportLab generates the viva PDF."]],[4.1,11.7])
    sub("Installation boundary")
    p("The initial installation needs internet access or cached packages. The ZIP includes the verified MovieLens archive. The historical catalogue, original artwork and saved collection work offline. The optional live catalogue requires authorized TMDB access.")
    p("Run setup.bat from the extracted project directory. It checks the Python version, creates an isolated environment and prepares the model. Run run.bat and open the loopback address printed by Streamlit. A GPU, a cinema-service subscription and an API key play no role in the calculations.")
    page("4  Dataset and provenance")
    p("MovieLens Latest Small was generated in September 2018. The download URL is stable, but GroupLens describes Latest Small as a development release. The included ZIP and the recorded file digests identify the exact input for this project. The original README accompanies the source archive with the attribution and conditions for research use.")
    tab("Table 3. Source tables in the verified archive",["File","Rows","Meaning of one row"],[
        ["movies.csv",f"{ds['movies']:,}","One movie ID with a title and pipe-separated genre labels."],
        ["ratings.csv",f"{ds['ratings']:,}","One viewer’s half-star rating and its Unix timestamp."],
        ["tags.csv",f"{ds['tags']:,}","One free-text tag application with viewer, movie and time."],
        ["links.csv",f"{len(raw['links']):,}","One mapping from a MovieLens ID to external identifiers."]],[3.4,2.1,10.3])
    p(f"The catalogue contains {ds['genres']} distinct nonempty labels, including IMAX as supplied in the CSV. Multi-label films count once in each genre group. The missing-genre marker is removed before counting. External identifiers retain leading zeroes and missing values.")
    p("The ratings range from 0.5 to 5 stars. Movie IDs join all four files. A title is a display field and may contain punctuation, alternate names or a year suffix. Joining by title could merge unrelated remakes or split alternate spellings.")
    p("Attribution: F. Maxwell Harper and Joseph A. Konstan, The MovieLens Datasets: History and Context (2015). The complete GroupLens usage terms are in data/MovieLens-README.txt.")
    page("5  Data preparation")
    sub("Validation and cleaning")
    p("The loader checks file presence and required columns. The cleaning stage removes exact duplicate records, coerces event fields to numeric values and drops rows missing required numeric fields. IDs and timestamps must be nonnegative whole numbers. Ratings outside the published half-star scale and event references to unknown movies raise an error.")
    p("A repeated user–movie rating keeps the latest timestamp. Movie and link keys are deduplicated before joining. Tags are lowercased, trimmed and stripped of repeated spaces. Duplicate tag phrases are counted once in each film’s text, so frequent repetition of a phrase does not overwhelm its genres.")
    sub("Derived columns")
    tab("Table 4. From source field to model input",["Input","Transformation","Output"],[
        ["Title ending in (YYYY)","Parse final four digits in parentheses","Release year, display name"],
        ["Trailing English article","Move “The”, “A” or “An” to the front","The Matrix from Matrix, The"],
        ["Genre labels","Prefix and repeat each genre term twice","Text features for TF-IDF"],
        ["Rating events","Group by original movie ID","Mean stars and rating count"],
        ["Absent rating history","Assign zero count and preserve missing mean","Unrated label on the movie card"]],[4,6,5.8])
    p(f"The cleaned catalogue retains {ds['missing_years']} films with unknown years, {ds['unrated']} unrated films and {int(films.genres.eq('').sum())} films with no supplied genre. A bounded year filter excludes unknown years. The full catalogue view keeps them. No release dates or star ratings are invented.")
    page("6  Exploratory data analysis")
    p(f"The average of all recorded ratings is {data.rating.mean():.3f} stars. The most common rating is {data.rating.mode()[0]:.1f}. A film-level average would weight each film equally, while this event-level average gives one vote to every recorded rating.")
    r.image(fig/"eda.png","Recorded ratings and catalogue release years.")
    top=films.nlargest(4,"count")
    tab("Table 5. Historical popularity by number of ratings",["Film","Ratings","Average stars"],
        [[t.name,f"{t.count:,}",f"{t.average:.2f}"] for t in top.itertuples()],[9.1,3.3,3.4])
    density=len(data)/(len(films)*data.userId.nunique())
    p(f"Only {density:.2%} of possible viewer–film pairs have a rating. The release-year curve describes collection coverage. A rise for a particular decade can reflect MovieLens participation as well as film availability. These data cannot establish the worldwide popularity of current releases.")
    page("7  System architecture")
    r.image(fig/"architecture.png","MovieLens ranking, optional live discovery, and local storage.")
    p("A preparation script creates the searchable catalogue. The training script constructs an ID-to-row mapping, fits the text model and builds the movie-by-viewer matrix. Joblib serialises the engine and source-file hashes together. The application compares those hashes with its current source files when loading the resource.")
    sub("Two model lifecycles")
    p("The serving engine uses the complete snapshot so the classroom demonstration can search every title. The evaluation builds a different engine from records available by its cutoff. The evaluator calls the same ranking method and never reads the full-data model artifact.")
    p("Both rankers can run directly in the notebook. SQLite stores namespaced favourite IDs and identity aliases. A separate private database manages expiring service responses and explicitly saved artwork. Neither store changes the historical rating matrix.")
    page("8  Data flow and viewer use cases")
    r.image(fig/"data_flow.png","Preparation, model fitting and delivery of a ranked list.",14.2)
    r.image(fig/"use_cases.png","Actions available to the local viewer.",14.2)
    p("A discovery request can stop at a catalogue filter. A recommendation request continues to the similarity models. Saving either kind of result writes a movie ID to SQLite. Opening the collection joins those IDs to the current catalogue for presentation.")
    page("9  Recommendation workflow")
    r.image(fig/"workflow.png","Decisions made for a recommendation request.")
    sub("Inputs and selection")
    p("The application accepts one or more original movie IDs. It removes repeated seed IDs while preserving their order. Unknown IDs produce a clear error. A personalised request needs at least one seed. A genre preference acts as an inclusion filter for movies matching any selected genre.")
    sub("Ordering and explanation")
    p("Compute a score for each candidate against the selected films. Exclude selected titles and any explicit exclusion set. Apply the eligible movie mask, remove zero scores and rank by decreasing score. Resolve exact ties by larger historical rating count and then smaller movie ID. This makes repeated requests stable.")
    p("The card’s reason identifies shared genres when present and reports rating support when it contributed. If evidence is insufficient, the hybrid card explains the use of content alone. A short list is valid when few candidates qualify. Loosening a year or rating limit may increase its length.")
    page("10  Content-based filtering")
    p("A movie becomes a document made from genre tokens and distinct user tags. A genre such as Film-Noir has a single prefixed token. Repeating genre tokens increases their influence before sublinear term frequency is applied. A tag can connect titles across genre boundaries. Empty documents have zero similarity to every document.")
    sub("TF-IDF and cosine similarity")
    p("Let f be the positive count of a term in a movie, N the number of training movies, and df the number containing the term. With scikit-learn’s smoothed inverse document frequency and sublinear term frequency, the unnormalised positive weight is given below.[[4]]")
    p("tf = 1 + ln(f)     idf = 1 + ln((1 + N) / (1 + df))     weight = tf × idf")
    p("Absent terms have weight zero. Divide each nonempty movie vector by its Euclidean length. Cosine similarity is the dot product of two vectors divided by the product of their lengths. For unit vectors c and d, similarity is simply c · d.")
    sub("Worked interpretation")
    p("Suppose a teaching example has three movies and only one contains a particular tag. Its idf is 1 + ln(4/2), approximately 1.693. A genre in all three has idf 1. At equal frequency the rarer tag receives more weight. Final similarity still depends on every term and on normalisation.")
    p("The model multiplies the sparse catalogue matrix by one selected row transposed. It materialises one score per movie for that seed. Multiple favourites repeat the calculation and average the results. This avoids storing a square matrix of all movie pairs.")
    page("11  Item-based collaborative filtering")
    p("A row represents one movie and a column represents one anonymous viewer. A recorded four-star rating contributes +1, a two-star rating contributes −1, and a three-star rating contributes zero after subtracting three. An accompanying binary matrix records whether a rating exists, including neutral observations. Missing interactions supply no evidence of agreement.")
    sub("Support and normalisation")
    p("L2-normalise each movie row. The dot product then measures the direction of rating agreement. Negative similarity becomes zero because this task retrieves positively similar films. A pair needs two common viewers, at least three ratings per film and a nonzero norm on each side.")
    p("For n shared raters, multiply positive cosine by n / (n + 5). Two shared viewers contribute a factor of 2/7. Twenty shared viewers contribute 20/25. This reduces the influence of coincidental agreement in a small overlap. The constant is an engineering choice fixed before evaluation.")
    sub("Sparse data and cold start")
    p("A newly added or rarely rated film may fail the support rule even if its genres are known. The collaborative-only method then has fewer candidates, possibly none. For an all-neutral film the vector norm is zero and directional comparison is undefined. Content features can still supply evidence to the hybrid model.")
    p("Subtracting the same neutral point for everyone keeps the implementation easy to explain. It leaves individual rating habits untreated. A consistently generous viewer can still differ from a strict viewer who enjoyed the same set of films.")
    page("12  Hybrid ranking and a worked result")
    p("For each eligible film, average content similarities across distinct seed films. Average collaborative similarities across supported comparisons. Exclude seen and filtered titles before scaling each list by its strongest positive score. The selected hybrid combines 0.05 times scaled content and 0.95 times scaled collaborative evidence.")
    p("One supported seed is enough to define F for a candidate. Unsupported seeds are omitted from that mean. Supported pairs with nonpositive agreement contribute zero. This distinction keeps absence of evidence separate from observed disagreement.")
    import joblib
    from src.data_loader import MODEL
    engine=joblib.load(MODEL)["engine"]
    rec=engine.recommend([1],k=3)
    tab("Table 6. Full-snapshot hybrid results using Toy Story (1995)",["Candidate","C","F","Support¹","Match / 100"],
        [[a.name,f"{a.content_score:.3f}",f"{a.collaborative_score:.3f}",a.supported_seeds,f"{100*a.score:.1f}"] for a in rec.itertuples()],[6,2,2,2.6,3.2])
    p("¹ Support counts seeds with usable comparisons. C and F are raw query averages before scaling. Divide each by its own eligible maximum before blending. For Toy Story, the first result has the strongest collaborative score. The displayed match describes relative ranking within this request.")
    p("In a mixed-evidence request, an unsupported candidate can receive its weighted content contribution. A whole request with no positive collaborative signal falls back to content. Appendix C examines the ranking error that motivated this change.")
    page("13  SQLite collection design")
    p("A one-time SQLite transaction copies existing favourites and their timestamps to film_collection. The original table stays available. A migration record prevents removed entries from being copied again. The film_alias table relates confirmed external identities to MovieLens IDs.[[7]]")
    tab("Table 7. Schema of the film_collection table",["Column","Type and constraint","Use"],[
        ["key","TEXT PRIMARY KEY","Stable ml: or tmdb: key. A verified mapping uses the MovieLens identity."],
        ["saved_at","TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP","Records the save time when a row is inserted."]],[3.2,6,6.6])
    sub("Write path")
    p("Saving binds the namespaced key to INSERT OR IGNORE. Removing binds it to DELETE. Each operation uses a short transaction. A verified alias can merge an external save with an existing historical favourite.")
    sub("Read path and lifetime")
    p("A new connection reads the saved IDs into a set. The interface uses membership to choose between Add to favourites and Remove favourite. Because the file lives under data, closing the tab or restarting Streamlit preserves the rows. Tests use temporary database paths so the demonstration collection stays independent.")
    p("There is no external foreign-key table for movie metadata. The UI accepts IDs from the catalogue and displays the intersection of saved and current records. This compact design serves one shared local collection. Separate user libraries would require an additional identity model.")
    page("14  Frontend implementation")
    r.image(shots/"home.png","Home page of the running Windows application.")
    p("In this offline capture the spotlight shows the highest-rated eligible archive film, its release year, genres and MovieLens mean. Connected mode uses the daily TMDB collection, an available backdrop and the official trailer link when supplied. Source labels distinguish five-star historical averages from ten-point TMDB votes.")
    p("Streamlit controls handle forms, filters and favourites. Responsive covers use a portrait frame and a local illustration when official artwork is missing. The fitted archive model is cached between reruns.[[5]]")
    page("15  Recommendation cards")
    r.image(shots/"match_detail.png","A genuine result card for the Toy Story demonstration.",8)
    p("The card shows a movie’s display name, release year, supplied genres and historical rating statistics. The coloured match value comes from the selected algorithm. The sentence beneath it describes the actual source of the score. A movie may have a high match with only one observed star rating because text similarity uses a different signal.")
    p("The form supports several favourites, a genre restriction, a minimum average, a year interval, model choice and list length. The user submits a single request after adjusting the controls. The result remains visible while a film is saved. For a comparison, keep the same inputs, change only the algorithm and submit again.")
    page("16  Discovery and the saved collection")
    r.image(shots/"discover.png","A title search for Matrix on the Discover movies page.")
    p("Discovery matches literal title text without case sensitivity. It supports sorting by count, average, year or title. Nine cards appear on each page. Changing filters resets the page number, so an old offset cannot hide a short result set. If a query finds nothing, the user sees an explicit empty state.")
    p("A historical collection can prefill the verified recommender. A mixed collection shows historical hybrid matches and a separate content list when descriptive features are available. A saved external ID survives expiry of its cached display metadata.")
    page("17  Analytics and historical context")
    r.image(shots/"analytics.png","Interactive dataset statistics and charts in the running application.")
    p("Genre distribution counts movies after exploding multi-label records. Mean rating by genre joins individual ratings to each assigned genre, then averages those events. An Action–Drama rating contributes once to each of those two groups. Summing the genre bars would count that film twice.")
    p("The dashboard also shows rating frequencies, counts by release year and most-rated films. The performance chart reads the saved evaluation results. Switching the metric changes its vertical scale. Coverage uses a fraction of eligible titles, and the timing measure uses milliseconds per ranking request.")
    page("18  Evaluation protocol")
    p("Fit to 17 November 2009 and validate on later events through the March 2016 cutoff. For final testing refit on the combined earlier periods. Appendix C details the experiment.")
    p(f"Events at or before {audit['cutoff_utc']} form the training period. The cutoff is the lower 80th percentile rating timestamp. Equal timestamps remain on the same side. There are {audit['train_ratings']:,} training ratings and {audit['future_ratings']:,} later ratings. Only {audit['train_tags']:,} pre-cutoff tag applications enter the feature corpus.")
    p(f"The training catalogue contains {audit['candidate_movies']:,} titles seen in a training rating or tag. Descriptive movie metadata is treated as static. Fit the vocabulary, IDF weights, rating norms, overlaps, means, counts and popularity ordering on this training catalogue. A film first appearing after the cutoff cannot enter a recommended list.")
    p(f"Of {audit['future_users']} viewers with later ratings, {audit['eligible_users']} had at least one training like and at least one eligible future like. For each viewer, select up to five most recent training ratings of four stars or higher. Exclude every previously rated movie, including earlier dislikes. Relevant items are known, unseen titles the viewer rated at least four stars later. There are {audit['eligible_relevant_items']} such viewer–movie pairs.")
    sub("What each metric measures")
    p("Precision@10 divides retrieved relevant items by ten. Recall@10 divides them by the user’s eligible future likes. Hit rate is one if any eligible like is retrieved. NDCG discounts later hits by 1/log₂(rank + 1) and divides by ideal discounted gain. Average these four measures across eligible viewers.[[6]]")
    p("Coverage divides the number of distinct recommended titles by the training catalogue size. Mean inference time measures ranking, exclusions and result construction after fitting. It excludes disk loading and UI rendering. Classification accuracy is unsuitable here: there is no observed negative label for every unrated film, and accuracy would ignore ordering.")
    page("19  Measured model comparison")
    tab("Table 8. Macro-averaged top-ten metrics and catalogue coverage",["Model","P@10","R@10","Hit@10","NDCG","Cover.","ms"],
        [[a.algorithm,*[f"{v:.4f}" for v in [a.precision,a.recall,a.hit_rate,a.ndcg,a.coverage]],f"{a.mean_inference_ms:.2f}"] for a in scores.itertuples()],[3.7,2.05,2.05,2.05,2.05,2.05,1.8])
    r.image(fig/"evaluation.png","Final holdout. Old = original hybrid, W = weighted fusion, Ada = adaptive.")
    p("Weighted fusion edged collaborative filtering on NDCG and precision. RRF had the highest final NDCG, while adaptive fusion reached the most viewers with a hit. The app keeps the validation winner. Differences between the top methods are small.")
    page("20  Functional testing and validation")
    testlog=(OUTPUT/"pytest.txt").read_text(encoding="utf-8-sig").strip().splitlines()[-1]
    p("Recorded Pytest result: "+testlog+". The suite exercises the public ranking interface, preprocessing, persistence and application startup. Tests that alter records or write a collection use copies or temporary files.")
    tab("Table 9. Representative checks and expected outcomes",["Check","Evidence checked"],[
        ["Source integrity","Missing files and broken foreign keys produce actionable errors. Invalid star increments are rejected."],
        ["Search and filtering","Normalised titles, genre membership, unknown years and rating bounds behave consistently."],
        ["Ranking","Scores stay within bounds. Lists exclude seeds, contain distinct IDs and repeat deterministically."],
        ["Cold start","An unrated seed can use content fallback. Collaborative-only ranking can return an empty set."],
        ["Time isolation","Changing later ratings or inserting a future tag leaves the training catalogue and training ratings unchanged."],
        ["Local persistence","Repeated inserts keep one ID. A newly opened connection sees the saved rows. Removal persists."],
        ["Browser","Edge exercised selection, generation, saving, reloading, removing and empty states with external HTTP blocked."]],[4.15,11.65])
    p("The desktop and phone-width checks examined document overflow, image loading and uncaught browser exceptions. Screenshots in this report come from that running application. The complete test transcript and browser outcomes accompany the source. They cover the exercised flows and viewport sizes.")
    page("21  Advantages, limitations and future work")
    sub("Advantages")
    p("The full inference path runs locally. Each method can be explained by tracing sparse vectors and score arithmetic. Original movie IDs make it possible to inspect a result in the source CSV. Transparent rating counts and support explanations let a viewer judge how much evidence accompanies a suggested title.")
    sub("Limitations observed in this study")
    p(f"{int(films.tags.eq('').sum()):,} archive films lack an aggregated tag. Films with identical genre profiles can therefore tie exactly. The MovieLens snapshot ends in 2018. Historical viewers are self-selected and their unseen preferences remain unknown. The final test covers {audit['eligible_users']} eligible returning viewers. Timing depends on machine load.")
    p("A high match is relative to eligible candidates. Changing filters can change the two scales. Genre-only results may have little evidence, and collaborative retrieval can miss niche films. A numerical match measures ranking similarity.")
    sub("Future enhancements")
    p("Repeat selection across multiple earlier dates, evaluate popular and rare titles separately and reserve genuinely new data for confirmation. The validation cohort contains 25 users and was also used to choose among weights.")
    p("A second study could invite viewers to judge novelty and usefulness directly with consent. This would answer a question the offline ratings cannot settle: whether a relevant discovery was one the person would otherwise have missed.")
    page("22  Conclusion and reproducibility")
    p("CINEVERSE turns a remembered film into a reproducible retrieval task. Its content and item-based models share a catalogue, an exclusion rule and an explanation interface. The notebook reveals the underlying vectors, while the web application lets a viewer inspect the same scores without writing code.")
    p(f"Weighted fusion was selected using validation NDCG and reached {hy.ndcg:.4f} on the final test. The best final NDCG was {win.ndcg:.4f} for {win.algorithm}. The application keeps the frozen validation choice. The formulas and weights were fixed before this final comparison.")
    sub("Reproduce the classroom demonstration")
    for line in ["1. Extract the complete source ZIP into a writable folder. Run setup.bat with Python 3.11 or 3.12 available.",
                 "2. Start run.bat. Search Home for Toy Story (1995), open similar films and generate six recommendations.",
                 "3. Save a result and open My favourites. Reopen the application to demonstrate SQLite persistence.",
                 "4. Open Analytics. Compare the seven frozen configurations and identify which metric answers the examiner’s question.",
                 "5. From the activated environment, run python -m scripts.evaluate_model and python -m pytest -q. Review the JSON protocol alongside the CSV values."]:
        p(line)
    p("The executed notebook, test record, report sources and selected code excerpts make each part of the demonstration traceable to the submitted implementation.")
    page("References")
    for i,source in SOURCES.items():
        p(f"[{i}] {source}")
    p("[8] SciPy community, Sparse arrays and matrices. https://docs.scipy.org/doc/scipy/reference/sparse.html")
    p("[9] pandas development team, pandas user guide. https://pandas.pydata.org/docs/user_guide/")
    p("[10] Plotly Technologies, Plotly Python graphing library. https://plotly.com/python/")
    p("[11] TensorFlow Datasets, MovieLens archive checksums. https://github.com/tensorflow/datasets/blob/master/tensorflow_datasets/url_checksums/movielens.txt")
    p("[12] G. V. Cormack, C. L. A. Clarke and S. Büttcher. Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. SIGIR 2009, pp. 758–759. https://doi.org/10.1145/1571941.1572114")
    page("Appendix A  Reading the source")
    p("The following excerpts are taken from the submitted Python files when this report is generated. Read the title parser first, then trace how an original ID is translated to a row in the sparse content matrix.")
    def code(fn):
        para=r.doc.add_paragraph()
        para.paragraph_format.line_spacing=1.0
        for line in inspect.getsource(fn).strip("\n").splitlines():
            run=para.add_run(line+"\n")
            run.font.name="Courier New"
            run.font.size=Pt(9)
    sub("A.1  Extracting the display name and release year")
    code(title_parts)
    p("Tracing Matrix, The (1999) through this function produces the display name The Matrix and the integer year 1999. Parenthetical text earlier in a title stays in place.")
    sub("A.2  One content query")
    code(ContentFilter.against)
    p("The transpose turns the seed row into a column. Matrix multiplication returns one similarity per catalogue row. Only this result vector becomes dense. The selected movie’s own score is removed during ranking.")
    page("Appendix B  Rating support and evaluation")
    sub("B.1  Computing collaborative evidence")
    code(CollaborativeFilter.against)
    p("Two arrays return from this function. One contains numeric similarities. The other says whether each comparison had sufficient data. Keeping both allows the hybrid to distinguish weak agreement from missing support.")
    sub("B.2  Grading a ranked list")
    code(metrics)
    p("For relevant items at ranks one and four, both hits count equally toward precision. The first hit adds more discounted gain. The ideal denominator considers the number of eligible relevant items, capped by K.")
    p("See src/hybrid_recommender.py for aggregation and tie-breaking, src/evaluation.py for the time cutoff, and tests/test_system.py for assertions against the normal application entry points.")
    page("Appendix C  Fusion audit and selection")
    p(f"The original blend gave unsupported candidates their complete content score. In validation, {diagnostics.unsupported_top.sum()} of {diagnostics.original_slots.sum()} top-ten positions lacked collaborative support. These items made up {diagnostics.unsupported_pool.sum()/diagnostics.positive_candidates.sum():.1%} of positive candidates. Per-query positive-score medians averaged {diagnostics.content_positive_median.mean():.3f} for content and {diagnostics.cf_positive_median.mean():.3f} for collaborative. Bounded signals still had different scales.")
    p(f"Removing only the unsupported-item bonus from the original 60/40 formula raised validation NDCG from {validation.loc[validation.algorithm.eq('Original hybrid'),'ndcg'].iloc[0]:.4f} to {diagnostics.ablated_ndcg.mean():.4f}. Candidate enumeration, exclusions, rating support and tie-breaking stayed fixed.")
    p("Weighted fusion divides each score by its eligible maximum. Weighted RRF uses 61/(60 + rank), average positions for ties and zero for missing contributions [12]. Adaptive fusion increases the content share when the seeds have fewer ratings. Its collaborative fraction is (1 − base content weight) times the mean of n/(n+10) over seed rating counts.")
    p("Fit on 60,502 rating events and validate on 20,167 later events with 25 eligible viewers and 6,259 known films. Test content weights of 5%, 15%, 30% and 60% in each family. Select by NDCG, breaking ties by precision and then grid order.")
    best=validation.sort_values(["ndcg","precision"],ascending=False,kind="stable").drop_duplicates("family")
    tab("Table 10. Best validation settings within each fusion family",["Family","Content weight","NDCG@10","Precision@10"],
        [[row.family,f"{row.content_weight:.0%}",f"{row.ndcg:.4f}",f"{row.precision:.4f}"] for row in best.itertuples() if row.family in ("Weighted","Adaptive","RRF")],[4.2,4.1,3.75,3.75])
    p("Weighted fusion led collaborative filtering by 0.0093 validation NDCG. Paired user resampling (10,000 draws, seed 42) gave a descriptive interval of +0.0017 to +0.0185, conditional on grid selection. The earlier release had already reported the historical final baseline.")
    page("Appendix D  Live catalogue and offline operation")
    r.image(shots/"dossier.png","Movie dossier in the running app, captured in MovieLens offline mode.",14.3)
    p("TMDB API v3 supplies metadata and image paths for authorized connections. Trending uses a daily or weekly window. Other collections request one page at a time. Indian theatrical listings use the India region; film industry collections approximate origin and original language. Recent releases use a moving 45-day window.")
    p("The server sends its read token in an HTTPS Authorization header. Configuration supplies image sizes and the secure CDN base. Poster links use stable MovieLens mappings, with unique IMDb lookup for missing or ambiguous mappings. A film can retain local genre artwork when images fail.")
    p("The private cache keeps up to 384 responses. Search and list entries refresh after 30 minutes; details and image configuration refresh after a day. Offline demo can reuse entries and up to 24 user-saved images for seven days. The distribution excludes the cache.")
    page("Appendix E  Cold-start retrieval and verification")
    sub("A new title without viewer history")
    p("The independent content path tokenizes overview and keywords, with identified genres, director, cast and original language where available. A fixed sparse hashing vectorizer projects both catalogues into the same space. Genre tokens occur three times and directors twice. Archive films contribute their genres and recorded tags. Fields missing from one catalogue add no features.")
    p("Each nonempty seed vector is compared with candidates by cosine. Positive scores are averaged over usable seeds and the selected films are excluded. A bounded set of recently browsed films and one discovery page supplement the historical archive. The process needs no new user ratings, no dense all-pairs matrix and no retraining when a new title appears.")
    p("Content and historical hybrid results appear in separate lists. Mixing their raw scores could reward a candidate for missing evidence. The historical metrics on page 26 apply only to the MovieLens experiment. No independent relevance labels were available for new releases.")
    sub("What was exercised")
    p("Edge verified the authenticated TMDB catalogue at four screen sizes locally and verified the deployed Streamlit Community Cloud site (https://cineverse-ai-z.streamlit.app/) on desktop (1366×768) and mobile (390×844) widths. Live checks confirmed TMDB Secrets authentication, w1280 hero backdrop, 15 Home shelf posters, Latest Released Movies 2:3 cards, live film dossiers with cold-start recommendations, and Toy Story Hybrid AI recommendations (Toy Story 2 at 98.2/100) with zero client token exposure.")
    p("This product uses the TMDB API but is not endorsed or certified by TMDB. Consult the current API agreement and obtain permission for this AI application before enabling live access. TMDB developer guides: https://developer.themoviedb.org/docs/getting-started and https://developer.themoviedb.org/docs/faq. Terms: https://www.themoviedb.org/api-terms-of-use")
    page("Appendix F  Cloud deployment and live access")
    p("CINEVERSE is deployed publicly on Streamlit Community Cloud at https://cineverse-ai-z.streamlit.app/ from the private GitHub repository (9ine11venn/CINEVERSE-AI, main branch, entry point cloud/app.py). On startup, src/hosted.py verifies the SHA-256 digest of the bundled ml-latest-small.zip archive and builds the read-only sparse recommender once per server process (0.18 s, +18.2 MB RSS). Each browser session receives an isolated temporary SQLite database for favourites.")
    p("cloud/requirements.txt pins exact tested library versions for Python 3.12–3.13 and prebuilt binary wheel bounds for Python 3.14, while stretch_kwarg() adapts container-width parameters across Streamlit 1.49 and 1.51–1.66. TMDB credentials reside exclusively in Streamlit Community Cloud Secrets ([tmdb]) and are keyed by SHA-256 digest in @st.cache_resource so credential updates propagate immediately without exposing any token to the browser.")
    r.image(fig/"live_qr.png","QR code for the verified live deployment (https://cineverse-ai-z.streamlit.app/).",5.2)
    # Section ranges keep the printed front matter compact. Numbers are verified after export.
    groups=[("Certificate, declaration and acknowledgement",2),("Abstract",5),("List of figures",7),
            ("1–3   Introduction, background and requirements",8),("4–6   Dataset, preparation and exploration",11),
            ("7–9   Architecture, data flow and workflow",14),("10–12   Content, collaborative and hybrid models",17),
            ("13   Local database design",20),("14–17   Interface and application screenshots",21),
            ("18–19   Evaluation protocol and results",25),("20   Functional testing and validation",27),
            ("21–22   Limitations, future work and conclusion",28),("References",30),
            ("Appendix A   Reading the source",31),("Appendix B   Rating support and evaluation",32),("Appendix C   Fusion audit and selection",33),
            ("Appendices D–F   Live catalogue, cold start and cloud access",34)]
    r.contents(toc,groups)
    r.contents(lof,r.figures)
    path=out/"CINEVERSE_Project_Report.docx"
    r.save(path)
    print(f"Wrote {len(r.pages)} designed pages and {len(r.figures)} figures to {path.name}.")
    return path


if __name__=="__main__":
    build()

