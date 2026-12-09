# CINEVERSE — AI Movie Recommendation System

**Discover your next favourite.**

CINEVERSE is a local Streamlit film discovery app. It recommends from 9,742 historical MovieLens titles using a hybrid of TF-IDF similarity and item-based collaborative filtering. An optional TMDB integration adds current releases, film metadata and official artwork. SQLite keeps favourites across sessions.

![CINEVERSE home with local cinema artwork](documentation/screenshots/home.png)

## Features

- Search the archive, filter by genre or year, and build a recommendation profile from several favourites.
- Compare collaborative, content and weighted hybrid results, including the score and reason for each match.
- Browse current films and open film dossiers with an authorized TMDB configuration. The historical model runs offline.
- Explore historical ratings and compare the seven measured rankings on the analytics dashboard.

![Recommendations from the running offline application](documentation/screenshots/recommendations.png)

## Architecture

The MovieLens pipeline cleans ratings and tags, builds two sparse matrices and ranks eligible films against the selected profile. The live catalogue uses a separate server-side TMDB client, bounded cache and content matcher. Stable movie identifiers connect the catalogues and the local favourites database.

![System architecture of the MovieLens and TMDB pipelines](documentation/figures/architecture.png)

## Live catalogue setup and demonstration

1. Review the TMDB API terms for this AI application and obtain permission covering the integration and ML use. Ordinary developer access alone does not establish that permission. [TMDB agreement](https://www.themoviedb.org/api-terms-of-use) · [Indexed restriction](https://apis.io/api-terms/tmdb/tmdb-terms-of-service/)
2. In your TMDB account's API settings, obtain the **API Read Access Token**. [TMDB account API settings](https://www.themoviedb.org/settings/api)
3. In the project root run `Copy-Item .env.example .env` if you have no existing .env. Open the private file locally, fill `TMDB_READ_ACCESS_TOKEN`, keep `TMDB_REGION=IN` and `TMDB_LANGUAGE=en-US` or choose your locale, and set `TMDB_AI_APP_AUTHORIZED=true` only when the permission covers this use. Environment variables take precedence. Restart Streamlit after changing settings.
4. Open **Live catalogue** for day/week trending, the rolling latest-release window, India theatrical releases, regional upcoming films, popularity, top-rated films and country/language collections. Hollywood and Bollywood are country/language approximations. South Indian Cinema provides four language selections. Discovery filters run on the server except the explicitly labelled per-page popularity threshold. **Movie search** combines historical title matches with localized TMDB search results.
5. Open a film dossier for its metadata, official YouTube trailer when supplied, similar films and save control. **Keep artwork for offline demo** stores up to two verified images for that film. Select **Offline demo** in the sidebar before disconnecting. Missing or expired items use archive artwork; an external favourite retains its identifier.

The server caches at most 384 responses and 24 selected images in private SQLite storage. List responses refresh after 30 minutes and details/configuration after a day. Entries expire after seven days and are pruned on cache access. Asset requests use no API credentials. Poster URLs use the official configuration and stable IDs. [TMDB image guide](https://developer.themoviedb.org/docs/image-basics)

For cold starts, a separate normalized sparse hashing vectorizer compares genres, overview, keywords, cast, director and original language where available. MovieLens genres and tags use the same feature space. The ranker considers the archive, recently browsed films and a paginated candidate request. Its cosine matches are displayed separately from the validated hybrid ranking. TMDB votes never enter the historical ratings matrix. No new-release accuracy was measured.

On 9 December 2026, the production check authenticated successfully and returned 20 films from each of five feeds. It verified the latest-release date window and decoded official thumbnails, posters and backdrops. Edge followed a poster to its matching dossier and opened the latest-release collection at desktop, laptop, tablet and phone widths. The Home shelves link directly to their collections. Release cards show the supplied release date, and posters load as they approach the viewport.

To repeat the live browser check, start the configured app on port 8501 and run `node scripts/browser_live_acceptance.cjs` with Playwright and Edge. Live captures stay in the private `.build/live-verification/` directory. The distributable screenshots show the offline application. Run `node scripts/browser_smoke.cjs` and `node scripts/browser_live_fixture.cjs` for the offline and controlled-service checks.

This product uses the TMDB API but is not endorsed or certified by TMDB. The About page includes the approved TMDB mark. [TMDB attribution](https://developer.themoviedb.org/docs/faq)

Run `python -m scripts.check_tmdb --auth-only` for the official token check. After configuring authorized access, run `python -m scripts.check_tmdb` to verify real listings, detail identity and decoded CDN images. Exit code 2 means required configuration is absent. Both commands keep credentials out of their output.

## Streamlit Community Cloud

**Live public deployment:** [https://cineverse-ai-z.streamlit.app/](https://cineverse-ai-z.streamlit.app/)  
QR code: `documentation/figures/live_qr.png`.

Deploy the private GitHub repository `9ine11venn/CINEVERSE-AI`, branch `main`, with entry point `cloud/app.py`. Community Cloud installs the runtime dependencies in `cloud/requirements.txt` (exact verified pins for Python 3.12–3.13 and binary wheel bounds for Python 3.14). Windows setup and the academic tools continue to use the root requirements file.

The hosted entry point verifies the bundled MovieLens ZIP and fits the same sparse models once per server process. Sessions share the read-only model. Each visitor gets a separate temporary SQLite favourites database. Reloads, full-page navigation or a server restart may clear a hosted collection. The desktop app retains its local SQLite database across restarts.

In **Advanced settings → Secrets**, enter the following TOML and replace the empty token value privately. Enable AI use only with the corresponding TMDB permission. Environment variables take precedence over Streamlit Secrets and local dotenv values.

```toml
[tmdb]
TMDB_READ_ACCESS_TOKEN = ""
TMDB_REGION = "IN"
TMDB_LANGUAGE = "en-US"
TMDB_AI_APP_AUTHORIZED = true
```

After deployment, set **Settings → Sharing → This app is public and searchable** for public access to the app. The source repository can remain private. Test in a signed-out browser. [Deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) · [Sharing settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app)

## Start on Windows 11

1. Install 64-bit Python 3.12 from [Python for Windows](https://www.python.org/downloads/windows/). The setup script also accepts Python 3.11. The verified environment used Python 3.12.16.
2. Clone the repository into a writable directory with `git clone https://github.com/9ine11venn/CINEVERSE-AI.git`, then run `cd CINEVERSE-AI`. GitHub requires an account with access to this private repository.
3. Double-click **setup.bat** or run `.\setup.bat` in PowerShell. The first installation needs PyPI access or cached wheels. Setup creates `.venv`, installs the pinned packages, extracts or downloads the dataset, prepares the catalogue and builds the sparse models. It produces evaluation results if they are missing.
4. Run **run.bat**. Open [CINEVERSE on this computer](http://127.0.0.1:8501). Keep the console window open while using the app. Press Ctrl+C there to stop it.
5. On subsequent launches, run **run.bat** directly. No API key is required. The app, data, artwork and inference work offline.

Manual launch from the project directory after setup, in Command Prompt:

```bat
call .venv\Scripts\activate.bat
python -m streamlit run app.py
```

In PowerShell, `.\.venv\Scripts\python.exe -m streamlit run app.py` also works without activation. If port 8501 is occupied, add `--server.port 8502` and open the corresponding port.

## A first demonstration

Search Home for **Toy Story (1995)**, choose **Find films like Toy Story**, and generate six hybrid recommendations. Inspect each card’s match score, count and explanation. Keep the same seed and change the algorithm to **Collaborative** to compare rankings. Add **Finding Nemo (2003)** for a two-seed query.

| Page | What you can do |
| --- | --- |
| Home | Search by title, explore high-average films with at least 100 ratings, view the most-rated shelf and browse a genre. |
| AI recommendations | Select several films, set genre, year, minimum rating and list length, and choose the algorithm. The hybrid weight is adjustable. |
| Discover movies | Search literal title text, filter, sort, page through nine films at a time and expand details for original IDs and tag text. |
| My favourites | Save and remove films locally and prefill a recommendation request from the collection. |
| Analytics | Explore historical ratings, genres, release years, most-rated titles and the actual held-out results. |
| About AI | Follow the model architecture, workflow and limitations in plain English. |

## Dataset and licence

The nine local JPEG illustrations are reproducible with `python -m scripts.make_art`. The screenshots show that local artwork in the running app. TMDB supplies online posters and backdrops at runtime. The TMDB logo in the About page serves as attribution. [TMDB attribution requirements](https://developer.themoviedb.org/docs/faq)

The submission uses the September 2018 MovieLens Latest Small snapshot from GroupLens Research at the University of Minnesota. The verified archive contains 9,742 films, 610 viewers, 100,836 ratings and 3,683 tag applications. The CSV contains 19 distinct nonempty genre labels including IMAX. The dataset is historical. [Official dataset page](https://grouplens.org/datasets/movielens/latest/)

**Original data citation.** F. Maxwell Harper and Joseph A. Konstan. 2015. *The MovieLens Datasets: History and Context*. ACM Transactions on Interactive Intelligent Systems 5(4), Article 19. [DOI](https://doi.org/10.1145/2827872)

The unmodified official ZIP is included as `data/ml-latest-small.zip` under the original research-use terms. Read **data/MovieLens-README.txt** for the complete licence, attribution, redistribution conditions and commercial-use restrictions. The same conditions apply to distributed MovieLens-derived data. Source archive SHA-256 is `696d65a3dfceac7c45750ad32df2c259311949efec81f0f144fdfb91ebc9e436`. [Independent archive checksum](https://github.com/tensorflow/datasets/blob/master/tensorflow_datasets/url_checksums/movielens.txt)

**Dataset recovery.** Run `python -m scripts.download_data`. With neither extracted data nor a bundled archive, the script downloads from GroupLens. If your network blocks the download, obtain the [official ZIP](https://files.grouplens.org/datasets/movielens/ml-latest-small.zip) and either place it at `data/ml-latest-small.zip` or extract it so that `data/raw/ml-latest-small/` contains `movies.csv`, `ratings.csv`, `tags.csv`, `links.csv` and `README.txt`. Run setup again. Supplying a local ZIP explicitly also works with `python -m scripts.download_data --archive "path/to/ml-latest-small.zip"`.

## Ranking

- **Content** fits a sparse TF-IDF matrix on prefixed genres and aggregated tags. Each request multiplies the catalogue by a selected unit vector. A film’s title is used for search and display.
- **Collaborative** compares L2-normalized rows of a movie–viewer matrix. Recorded stars are centred at three. A usable pair needs three ratings per film, nonzero norms and at least two shared viewers. Positive cosine is multiplied by `overlap / (overlap + 5)`.
- **Hybrid (deployed)** uses weighted score fusion. Average content over all distinct seeds and collaborative similarity over supported comparisons. After all exclusions, divide each positive list by its strongest eligible score. Validation chose 5% content and 95% collaborative. An unsupported candidate can earn the weighted content contribution. An entire query with no positive collaborative match uses its content scores. A pure-component endpoint returns the underlying similarity.
- **Ranking** excludes selected movies and any explicitly seen films, applies the requested filters, and keeps positive scores. Ties use rating count and original movie ID. A match of 72/100 measures similarity. The observed average star rating is shown separately.
- **Audit comparisons** preserve the original 60/40 rule as a named reference. Weighted RRF combines average-tie reciprocal ranks with constant 60. Adaptive fusion scales the collaborative share by mean seed reliability, `n/(n+10)`, where n is the seed’s historical rating count. Every method considers the same eligible catalogue.

## Reproduce the measurements

Run these commands from the project root with the virtual environment active:

```bat
python -m scripts.download_data
python -m scripts.prepare_data
python -m scripts.train_model
python -m scripts.evaluate_model
python -m pytest -q
python -m scripts.run_notebook
```

Open `notebooks/movie_recommendation.ipynb` in Jupyter with `python -m notebook`. The saved notebook contains real outputs and charts. Its evaluation fits an independent historical model. Running the notebook updates its outputs. Running the evaluator updates `outputs/evaluation.csv`, `outputs/evaluation.json` and the comparison figure.

**Validation and selection.** Fit on the first 60,502 ratings through 17 November 2009. Validate on the following 20,167 ratings through 22 March 2016, with 25 eligible viewers and 6,259 known movies. The 16 configurations include the four reference models and 5%, 15%, 30% and 60% content weights in each new family. Select by validation NDCG@10, then precision, then grid order. Weighted 5% led at 0.13077 versus 0.12145 for collaborative. Their within-validation paired bootstrap interval for the difference was [+0.00171, +0.01847], conditional on model selection. The app uses this weighted blend. The final scores did not determine the deployment choice.

**Diagnosis.** On validation, 248 of the original hybrid’s 250 top-ten slots lacked collaborative support. The average per-query median among positive scores was 0.1423 for content and 0.0324 for collaborative. A one-change ablation removed the unsupported-candidate bonus, moving NDCG from 0.00379 to 0.05481. Pure CF, sparse support thresholds, seed aggregation, exclusions and tie-breaking stayed fixed.

**Final test.** The global cutoff is 22 March 2016 at 08:26:11 UTC. Equal timestamps stay together. The 80,669 earlier ratings and 2,443 earlier tags define a 7,886-film candidate catalogue. Of 116 viewers with later ratings, 28 have both a training like and an eligible later like. Their five most recent training likes at four stars or more form the maximum profile. All previously rated movies are excluded. A relevant film is a previously unseen training-catalogue film rated at least four stars later. The 28 users have 665 eligible user–film relevance pairs in total.

| Model | Precision@10 | Recall@10 | Hit rate@10 | NDCG@10 | Coverage | Mean inference (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Popularity | 0.0750 | 0.0393 | 0.2500 | 0.0857 | 0.0085 | 1.21 |
| Content | 0.0286 | 0.0120 | 0.1786 | 0.0315 | 0.0318 | 3.16 |
| Collaborative | 0.1179 | 0.0518 | 0.3571 | 0.1312 | 0.0235 | 7.24 |
| Original hybrid (60/40 reference) | 0.0036 | 0.0005 | 0.0357 | 0.0026 | 0.0304 | 9.04 |
| Weighted (deployed) | 0.1214 | 0.0546 | 0.3571 | 0.1323 | 0.0245 | 9.38 |
| Reciprocal rank fusion | 0.1214 | 0.0546 | 0.3571 | 0.1331 | 0.0246 | 9.45 |
| Adaptive | 0.1000 | 0.0562 | 0.4286 | 0.1097 | 0.0278 | 9.14 |

The first four metrics are user averages. Coverage is distinct recommended films divided by 7,886. Timings include ranking and result construction on this machine. RRF had the highest final NDCG and adaptive had the highest recall and hit rate. The small gap between weighted and collaborative is descriptive. The previous release had already reported baseline results on this period. New viewers or a prospectively withheld dataset would provide stronger confirmation.

Run `python -m scripts.evaluate_model --phase validation` to write the full grid, per-user diagnostics and frozen selection. Run `python -m scripts.evaluate_model --phase test` to apply that selection. The default command performs both steps in order. Compare `outputs/validation.csv`, `outputs/selection.json` and `outputs/evaluation.csv`. RRF follows the rank-fusion idea of Cormack, Clarke and Büttcher, with weighted contributions and average tie ranks in this implementation. [SIGIR paper](https://doi.org/10.1145/1571941.1572114)

## Project map

| Location | Contents |
| --- | --- |
| `app.py`, `src/ui_components.py`, `assets/` | Streamlit pages, accessible controls, local illustrations and styling |
| `src/data_loader.py`, `src/preprocessing.py` | Source validation, cleaning, feature engineering and search |
| `src/content_filter.py`, `src/collaborative_filter.py`, `src/hybrid_recommender.py`, `src/fusion.py` | Sparse models, scoring, filtering, ranking and explanations |
| `src/database.py` | SQLite collection at `data/favourites.sqlite3`; optional path override with `CINEVERSE_DB` |
| `src/evaluation.py`, `outputs/` | Leakage-controlled backtest, protocol, measured metrics and test evidence |
| `scripts/` | Data preparation, fitting, evaluation, notebook execution, UI checks, authoring and packaging |
| `data/processed/`, `models/` | Regenerated catalogue CSV and locally fitted Joblib artifact |
| `documentation/`, `notebooks/`, `tests/` | Academic report, study material, actual screenshots, diagrams, notebook and Pytest suite |
| `requirements.txt`, `requirements-win312.lock` | Pinned direct dependencies and the complete tested Python 3.12 Windows package constraints |

## Rebuild academic material

Read the [project explanation](documentation/PROJECT_EXPLANATION.md) and [viva guide](documentation/VIVA_PREPARATION.md). The report sources use editable placeholders for student details. Personal university submission files stay in the original local workspace. Regenerate documents after updating measurements or screenshots using the following commands:

```bat
python -m scripts.make_figures
python -m pytest -q > outputs\pytest.txt
python -m scripts.generate_report
python -m scripts.generate_viva
```

The report generator reads the local verified data, fitted model, screenshots and test evidence. On Windows with Word installed, run `.\scripts\export_word.ps1 documentation/CINEVERSE_Project_Report.docx` in PowerShell. Word exports the same document’s A4 layout to PDF. Alternatively open the DOCX in Word or LibreOffice and export to PDF. Check pagination after editing the student or faculty fields. The viva PDF is generated directly by ReportLab.

The included screenshots were captured by Playwright with Microsoft Edge at desktop, tablet and phone widths and a separate local test database. To repeat that optional browser test, make the Node.js `playwright` package available to Node, set `BROWSER_PATH` to your installed Edge or Chrome executable if required, and run `node scripts/browser_smoke.cjs`. Port 8524 must be available. No Node.js installation is needed to use CINEVERSE.

Use `python -m scripts.package_submission` after the reports, notebook and test evidence are in place. The ZIP excludes local environments, saved preferences, caches and fitted artifacts. Setup recreates the artifacts from the official archive.

## Academic use

Complete the registration number, section, course code, faculty name and dates in the editable report. Leave academic review and signatures to the appropriate people. Review the declaration and your programme’s submission instructions before signing and printing the A4 report.

