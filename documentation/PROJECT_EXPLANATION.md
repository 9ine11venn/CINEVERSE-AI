# Explaining CINEVERSE

[Student name] · [Institution] · BCA AI/ML

## The project in one minute

**Introduction**

My name is [Student name]. I built CINEVERSE to answer a question I often ask after a good movie: what could I watch next? I select one or more favourites and the system compares them with the MovieLens catalogue. One model looks at genres and tags. Another looks for similar patterns in the ratings left by the same viewers. I can combine them, narrow the year or genre, and see a reason for each result. The app also saves a collection on my computer. I tested the methods by hiding later ratings and checking whether their movies returned in the top ten. An earlier validation period selected a weighted blend. It narrowly exceeded collaborative filtering on the final test. I can show both the result and the code that produced it.

## Classroom presentation

**Opening · about 30 seconds**

Imagine that I remember enjoying Toy Story, but I have no particular title in mind for tonight. A search box helps me retrieve a film I can name. CINEVERSE starts a different search from one or more examples of my taste. In this demonstration I will use a real MovieLens movie, request a list and explain where the first score came from.

**Data and content · about 45 seconds**

The dataset contains 9,742 films and 100,836 ratings. Each film has an original ID, which is more dependable than its title for joining the files. First I clean the titles and parse release years. Then I combine genres with the available viewer tags. TF-IDF gives each film a numerical description. A term appearing on almost every movie tells us less than a distinctive shared term. Cosine similarity compares two movie descriptions. I only calculate the column I need for the selected film.

**Ratings and hybrid · about 45 seconds**

The collaborative model compares films through the people who rated them. To make the numbers easier to interpret, I subtract three stars from each observed rating. This distinguishes positive and negative reactions around a fixed middle point. If two films have enough ratings in common, their vectors can be compared. I give weaker overlap less weight. I scale each list by the strongest eligible score. Earlier validation selected five percent content and ninety-five percent collaborative similarity. A film lacking co-rating evidence gets only the weighted content contribution. Its card explains that choice.

**Demonstration · about 30 seconds**

Here is the list for my selection. I can inspect the year, genres, historical average, number of ratings, and recommendation score separately. I can keep a movie using Add to favourites. If I reopen My favourites, the saved row comes from SQLite. If I select the same films and settings again, the ranking repeats.

**Evaluation and close · about 30 seconds**

For the backtest I train only on information available up to one date. I exclude films already rated by each viewer and try to recover later likes. Across 28 eligible viewers, collaborative filtering gave NDCG@10 of 0.1312. The hybrid gave 0.1323. Reciprocal rank fusion reached 0.1331 on that final period. I kept the method chosen on earlier validation and would check it on a fresh cohort before generalising.

## Live demonstration

**Start locally**

Open the extracted project directory. Run setup.bat once, then run.bat. Open http://127.0.0.1:8501. Leave the server window running during the demonstration.

**Explain the home page**

Point out the difference between the featured shelf ranked by supported average and the audience-favourites shelf ranked by count. Choose Toy Story (1995) using the Home search.

**Generate a first list**

Choose Find films like Toy Story, leave Hybrid and six results selected, then press Generate recommendations. Read the first card’s genres, count, score and evidence sentence aloud.

**Compare two signals**

Keep the same seed and switch to Collaborative. Generate again. Explain how co-raters can retrieve a different set of films. Add Finding Nemo (2003) as a second favourite and try the Animation filter.

**Save a real choice**

Select Add to favourites under a film. Open My favourites. Use Recommend from my collection and submit. Return to the collection, refresh and confirm the row persists. Remove only a film you saved for this demonstration.

**Show the evidence**

Open Analytics, toggle Validation and Final test, then inspect NDCG@10. Show About AI and the architecture diagram. Open the executed notebook if the examiner asks to see feature weights or matrix shapes.

**Handle an empty list**

Read the empty-state message. Broaden the year range, lower the minimum rating or switch a poorly supported collaborative request to Hybrid. Explain why showing fewer films preserves the meaning of a match.

**Show offline discovery**

Open Movie search, submit a title, open its dossier and select Find similar movies. Explain that a real live catalogue needs appropriate TMDB permission and a configured read token.

## Code walkthrough

**src/data_loader.py**

load_raw checks columns in all four CSVs. fingerprint hashes the source files, enabling the app to detect a stale fitted model.

**src/preprocessing.py**

clean validates the tables. catalogue joins original IDs and derives year, rating count, mean and text. filter_movies implements the same genre, year and rating rules for search and retrieval.

**src/content_filter.py**

ContentFilter fits the vectorizer once. against multiplies the sparse matrix by one seed’s normalised vector.

**src/collaborative_filter.py**

The constructor builds preference and support matrices. against checks shared raters and shrinks positive cosine scores.

**src/hybrid_recommender.py**

rank averages seed contributions, applies exclusions and calls src/fusion.py to combine eligible scores, then sorts. recommend adds user filters and an evidence sentence.

**src/evaluation.py**

split_events creates the global cutoff and restricts the training catalogue. validate chooses weights on earlier events. evaluate refits the model and grades the frozen configurations against later likes.

**src/database.py**

change writes a bound movie ID in one transaction. favourites reads the stored IDs using a new connection.

**app.py and src/ui_components.py**

The page functions own the widgets and selected IDs. The card renderer displays fields from the ranked DataFrame and calls the database when a viewer saves a film.

**scripts and tests**

download_data, prepare_data, train_model and evaluate_model reproduce the pipeline. tests/test_system.py checks the logic using the real dataset and isolated temporary databases.

**src/tmdb.py and src/live_catalogue.py**

The server client manages the private bearer header, timeouts, expiring cache and image configuration. The catalogue translates browsing choices to API parameters and resolves stable film identities.

**src/cold_start.py and src/live_ui.py**

The content index compares sparse metadata vectors using cosine. The interface shows film details and routes archive and cold-start results to separately labelled lists.

## Common examiner follow-ups

**Why does this count as machine learning without a neural network?**

The text vocabulary and term weights are learned from the corpus, and the interaction model builds relationships from observed ratings. Retrieval uses those learned representations.

**Why did the original hybrid perform poorly?**

Its full-strength fallback promoted unsupported films into 248 of 250 validation slots. Removing just that bonus lifted validation NDCG from 0.0038 to 0.0548.

**What if all selected films have no collaborative evidence?**

Hybrid can still rank candidates with matching text. Collaborative-only can return an empty result.

**What prevents leakage through popularity?**

The evaluator recomputes counts, means and the candidate list from pre-cutoff records. It does not reuse the serving model.

**Why are only some future viewers evaluated?**

The experiment needs an earlier liked seed and at least one eligible later like. Many viewers rate movies in just one period.

**Can you recommend current releases?**

With authorized TMDB access, new films can be ranked by shared metadata without waiting for ratings. The held-out quality scores apply to MovieLens only.

**What would you improve first?**

Repeat selection across several earlier time windows and test on genuinely new data. The current validation and final cohorts have 25 and 28 viewers.

## Live discovery and cold-start retrieval

**Where do current releases come from?**

TMDB v3 supplies release dates, languages, credits, keywords, artwork and videos. MovieLens remains the historical training dataset.

**How do you identify the right poster?**

Use the supplied TMDB movie ID and supported image configuration. For a missing or ambiguous map, use a unique IMDb lookup. Matching names alone can confuse remakes.

**How does a film with no ratings get a score?**

The content path hashes descriptive terms into sparse unit vectors. It averages positive or zero cosine evidence across usable seeds, then displays positive matches in a separate list.

**What can you demonstrate without Wi-Fi?**

Search MovieLens, generate hybrid recommendations, save your collection and inspect analytics. Authorized recent snapshots and selected artwork can also be reused for up to seven days.

**Where does the read token go?**

Locally the server reads it from environment variables or a private .env file; on Streamlit Community Cloud it lives in encrypted Streamlit Secrets under [tmdb] and sends a bearer header server-side. Movie images load directly from image.tmdb.org without that header.

**How is the project hosted publicly?**

CINEVERSE runs on Streamlit Community Cloud at https://cineverse-ai-z.streamlit.app/ via cloud/app.py, building the read-only MovieLens engine once from ml-latest-small.zip while giving each visitor an isolated temporary SQLite favourites database.

**What did the browser checks prove?**

Edge verified the offline and live catalogues at desktop, laptop, tablet and phone viewports locally, and live browser inspection confirmed https://cineverse-ai-z.streamlit.app/ renders TMDB posters, backdrops, Latest Released Movies, dossiers and Toy Story recommendations (98.2/100) cleanly on desktop and 390-pixel mobile. New-release ranking quality still needs its own evaluation.

## One-page revision notes

**Dataset**

9,742 movies • 610 viewers • 100,836 ratings • 3,683 tags • 19 nonempty genre labels.

**Content**

Movie profile = prefixed genres repeated twice + distinct tags. Smoothed IDF downweights common terms. Unit-row dot product = cosine.

**Collaborative**

Movie × viewer sparse matrix. Subtract three stars. Require three ratings per film, two shared raters and nonzero norms. Multiply positive cosine by n/(n+5).

**Hybrid**

Scale the eligible content and CF averages by their own maxima. Use 5% content and 95% collaborative. If the request has no positive CF score, use content. RRF combines positions. Adaptive fusion changes weight with seed support.

**Evaluation**

Validate between November 2009 and March 2016. Refit through the March cutoff and test on later events. Training likes ≥ 4 stars. Up to five recent likes per viewer. Top ten against later likes, all seen items excluded. Eligible viewers: 28.

**Read the metrics**

Precision asks how many returned titles were relevant. Recall asks how many eligible likes were recovered. Hit rate asks who received any hit. NDCG rewards early hits. Coverage measures catalogue reach.

**Result to remember**

Final NDCG@10: collaborative 0.1312, deployed weighted hybrid 0.1323, RRF 0.1331. Validation picked the deployed blend. Small cohorts limit confidence.

**Live route**

Home → Toy Story → Generate → compare Collaborative → save → My favourites → Analytics. Mention local genre art, dates, counts and SQLite persistence.

**If challenged**

Show the source-CSV hashes, original movie IDs, evaluation cutoff and Pytest output. Say what the evidence supports. An unrated title has unknown quality.
