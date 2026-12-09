# CINEVERSE implementation record

## Cinematic catalogue upgrade · 9 December 2026

Backed up the nine numbered files and the existing local favourites database in .build/live-upgrade-backup before modifying the project. Reviewed the original code, dataset, licence, official developer references and previous submission. The working directory has no Git repository. No backend read token or permission covering TMDB use in this AI application was available.

1. Added a server-side v3 service, regional and worldwide discovery, stable ID resolution, privacy-safe bounded caches, supported artwork sizes and official attribution. The September 2018 MovieLens source and fitted model were preserved.
2. Added independent sparse content retrieval for films outside the ratings matrix. The verified 5/95 historical ranker, frozen selection and all of its evaluation files match the pre-upgrade release.
3. Added film dossiers, responsive posters, a featured film, unified search, trailers when available, mixed favourites and cache-only demo mode. Migrated old favourite IDs and timestamps transactionally. An offline screenshot review exposed a clipped narrow-screen hero. The corrected layout has a dedicated Edge assertion.
4. Exercised server errors, auth isolation, date filters, rate limits, stable identities, cold start, migration, cache expiry, MIME validation and fixture-backed UI flows. The full suite passed 58 cases. Edge exercised 20 offline checks and 6 fixture-backed checks, including desktop 1920×1080, laptop 1366×768, tablet 768×1024 and phone 390×844.
5. Executed all 16 notebook code cells. Rebuilt the architecture figure, screenshots, editable report, its Word-exported PDF, viva and project explanation. Checked 35 A4 report pages, 11 figures, 10 editable tables, 13 viva pages and 62 numbered questions. Screenshots are from the real offline app. Fixture and production evidence are distinguished.
6. After the runtime path changed, refreshed the project's virtual-environment launcher against the installed Python 3.12.16 runtime. pip check passed. The primary Streamlit app returned HTTP 200 and Edge verified its analytics and six real Toy Story recommendations, with Toy Story 2 first at 98.2.

Commands used include python -m pytest -v tests, python -m pip check, node scripts/browser_smoke.cjs, node scripts/browser_live_fixture.cjs, python -m scripts.run_notebook, python -m scripts.make_figures, python -m scripts.generate_report, scripts/export_word.ps1, python -m scripts.generate_viva, pdftoppm and python -m scripts.package_submission. The optional python -m scripts.check_tmdb reported missing configuration with exit code 2.

Changed files include app.py, the sidebar and card styles, src/tmdb.py, src/live_catalogue.py, src/live_ui.py, src/cold_start.py, src/database.py, src/ui_components.py, requirements.txt, .env.example, the supplied TMDB logo, tests, test browser scripts, report generators, setup instructions, the notebook, documentation, measured test evidence and the numbered submission. No live metadata or cached poster files are distributed.

**Release verification.** All nine numbered files were checked. The eight direct copies matched their sources, the archive passed CRC validation and all 93 members matched the working project. A fresh extracted Windows setup created a new pinned Python 3.12.16 environment and rebuilt the 9,742-film model. All 58 tests, 20 offline browser checks and six fixture-backed checks passed in the extraction. A fresh backtest reproduced all five non-timing metrics for seven historical models. All original favourite identifiers were present after migration.

The supplementary landing-page style checker flagged generated Streamlit JavaScript as shaders, expected a static page wrapper, and raised keyboard-focus findings. Edge testing confirmed visible search labels and keyboard navigation. A high-contrast 3 px focus ring was applied and verified on the sidebar. The general-purpose style checker did not pass; its output is distinct from the application checks.

**Current handoff:** the offline project and submission are ready. Live provider checks require authorized configuration. Complete the editable academic fields before printing. See HANDOFF.md.

## Historical release record · 8 December 2026

### Recovery and existing implementation

The original master specification is in the project chat. Recovery inspected the workspace, model and dataset fingerprints, academic files, earlier build logs, installed packages and deliverables. Git status, root and log commands found no Git repository. The previous implementation had completed the six-page Streamlit app, SQLite collection, historical MovieLens catalogue, sparse content and item-based collaborative models, original hybrid, tests, notebook, diagrams and academic report. Recovery synchronized an older numbered test report and ZIP with the workspace. The earlier Windows setup check created a new pinned Python 3.12.16 environment, extracted the original dataset and fitted the models.

## Why the ranking changed

- Kept the published final cutoff, catalogue construction, relevance threshold of four stars, five most recent training likes, full candidate pool, filtering, seen-film exclusion, sparse support thresholds and tie rules.
- Diagnosed the original 60/40 blend on an earlier period. Candidates without a supported collaborative comparison received their full content score. They occupied 248 of 250 top-ten positions. Removing this bonus alone raised validation NDCG@10 from 0.00379 to 0.05481. Positive content and collaborative scores also had different scales.
- Compared weighted normalized scores, weighted reciprocal rank fusion and a seed-support adaptive blend. Scaling uses eligible candidates after exclusions. With no positive collaborative evidence for a request, the hybrid uses content.
- Fitted the validation model on 60,502 ratings and validated on the next 20,167 events. The 25 eligible returning viewers supplied 819 relevant user–film pairs. Selected by NDCG@10, then precision, then configuration order. Four content weights per family and four references gave 16 configurations.
- Weighted and reciprocal rank fusion each selected 5% content. Adaptive selected a 15% base content weight. Weighted fusion had the highest validation NDCG (0.13077 versus 0.12145 for collaborative). A descriptive, selection-conditional paired user bootstrap gave a difference interval of +0.00171 to +0.01847. The stability check and defaults were recorded before the final comparison.
- The frozen selection SHA-256 is 31ad425c253bec912455c57b8c0557ca2ef5d633d6a499745195007001968ae3. Final refitting used only ratings and tags through 22 March 2016. On the following 20,167 ratings, 28 eligible viewers supplied 665 relevant pairs. NDCG@10 was 0.00262 for the original hybrid, 0.13117 for collaborative, 0.13229 for weighted and 0.13310 for RRF. Weighted remains the validation-selected default. The earlier project's public baseline and the small returning-user cohorts limit interpretation.

## Files and commands

| Milestone | Updated files and evidence |
| --- | --- |
| Ranking and model selection | `src/fusion.py`, `src/hybrid_recommender.py`, `src/evaluation.py`, `scripts/evaluate_model.py`, `outputs/selection.json`, `outputs/validation.*`, `outputs/evaluation.*` |
| Serving, presentation and tests | `app.py`, `assets/styles/cinema.css`, `setup.bat`, `run.bat`, `tests/test_optimization.py`, `scripts/browser_smoke.cjs`, `documentation/screenshots/`, `outputs/browser_tests.txt`, `outputs/pytest*.txt` |
| Academic reproducibility | `notebooks/movie_recommendation.ipynb`, `scripts/generate_report.py`, `scripts/make_figures.py`, `scripts/export_word.ps1`, `scripts/generate_viva.py`, `documentation/`, `README.md` |
| Submission | This file, `TASKS.md`, `HANDOFF.md`, `outputs/test_report.txt` and the nine numbered deliverables |

Ran `python -m scripts.evaluate_model --phase validation`, then `python -m scripts.evaluate_model --phase test`. Ran `python -m pytest` and `python -m pip check`. All 34 cases passed in the recorded run and the dependency check was clean. Ran `node scripts/browser_smoke.cjs` with Edge. All 17 checks passed at desktop, tablet and phone dimensions using an isolated SQLite collection. Refreshed screenshots and checked chart switching, recommendation generation, persistence, controls and layout.

Ran `python -m scripts.run_notebook` and checked stored results from 15 code cells. Regenerated the figures, Word report and viva materials, then exported the DOCX using Microsoft Word. Verified both PDFs after rendering every page. The report has 33 A4 pages, 10 figures, 10 editable tables and 12-point Times New Roman body text. The viva has 56 questions on 12 A4 pages. The report's final results table and validation appendix match their data files.

## Release verification

Ran `python -m scripts.package_submission`. Checked the exact nine numbered filenames, byte identity of eight direct copies, ZIP CRC, all 79 archive members against their sources, and exclusion of environments, private SQLite data, caches and fitted artifacts. Validated the notebook execution sequence, frozen selection digest and correspondence between the final CSV and JSON.

Extracted the ZIP in a separate directory. There `setup.bat` created a fresh isolated Python 3.12.16 environment on Windows using the pinned constraints, unpacked the supplied MovieLens archive and fitted the 9,742-film model. All 34 tests passed again in 6.54 s, all 17 Edge browser checks passed again, and `python -m pip check` found no broken requirements. Refit and scored both splits. Every non-timing measure matched for all 16 validation rows and all seven final rows. Dataset hashes, cutoff, eligible users, candidate count and frozen weights matched.

Tested a missing validation CSV in the disposable extraction. The launcher directed the user to setup; setup recreated the chart offline and reproduced the identical selection. The restored `run.bat` started Streamlit on an isolated port. The main installation separately returned HTTP 200 at http://127.0.0.1:8501. Edge rendered the 7- and 16-entry evaluation charts and six default Toy Story recommendations, with Toy Story 2 first at 98.2/100.

**Next action** — [Student name] reviews the declaration, completes the editable academic fields, obtains the required signatures and exports the edited DOCX for printing. The nine current deliverables are in `CINEVERSE_FINAL_SUBMISSION/`.



## Private GitHub publication, 9 December 2026

Published the reviewed project to https://github.com/9ine11venn/CINEVERSE-AI on main at 48fa2dcd4a23a0fe88b327216dca79225074c6dd. The Git working copy is github-source/. The original personalized academic files stay in this workspace. The repository includes anonymized academic guides, report generators, actual screenshots, the executed notebook and all measured ranking results.

Verified the official MovieLens archive checksum and licence, reproduced all nine JPEG illustrations from their generator, and reviewed eleven offline screenshots. Ran the data preparation, model build and pytest in the publication copy (58 passed). Gitleaks 8.30.1 found no leaks in the final staged files or full commit history. GitHub confirmed private visibility. A fresh clone matched the local commit, tree and all 93 paths, and passed git fsck.


## Authenticated catalogue and artwork verification · 9 December 2026

TMDB accepted the server-side bearer token at its official authentication endpoint. The project owner confirmed authorization for this AI application. The live checker returned 20 films each for daily and weekly trending, latest releases, upcoming titles and Indian theatrical listings. The latest-release dates passed the rolling-window check. A stable movie ID supplied verified CDN thumbnail, poster and backdrop files.

Live Home now offers individually linked collections. Poster cards include full release dates, lazy thumbnails and device-density variants. Edge checked the release collection at 1920×1080, 1366×768, 768×1024 and 390×844, decoded real artwork and followed a poster to its matching dossier. All 60 automated tests passed, along with 20 offline and six fixture browser checks. The local Python 3.12.16 environment was relinked after its base installation updated; pip check passed.

Commands included python -m scripts.check_tmdb, node scripts/browser_live_acceptance.cjs, node scripts/browser_smoke.cjs, node scripts/browser_live_fixture.cjs, python -m pytest -v and the existing report, viva and packaging scripts. Changes cover the Home and catalogue views, poster markup and styles, checker scripts, regression tests, documentation and evidence. The production screenshots and private cache stay in the local build and data folders.


## Cloud hardening and repository sync · 9 December 2026

Reviewed the Codex handover state (`github-source` commit `7987e10` at `origin/main`) and audited all files, git blobs and submission artifacts for exposed credentials using Gitleaks 8.30.1 and pattern/token scanning (zero leaks found). Verified Linux `manylinux` binary dependency resolution for `cloud/requirements.txt` on Python 3.12 and 3.13, confirmed `fit_archive()` cold startup in 0.18 s (+18.2 MB RSS), and verified `cloud/app.py` HTTP 200 startup. Hardened `src/live_ui.py` and `src/tmdb.py` for nested `[tmdb]` and flat Streamlit Secrets, lowercase key fallback, increased SQLite lock timeout, and read-only cache fallback to the system temporary directory. Updated `cloud/requirements.txt` with PEP 508 environment markers so Python 3.12/3.13 keep exact pins while Python 3.14 (Streamlit Community Cloud default) installs prebuilt binary wheels without source builds (`numpy>=2.3.4`, `pandas>=2.3.3,<3`, `scipy>=1.16.2`, `scikit-learn>=1.7.2`, `streamlit>=1.51.0,<2`), and added `stretch_kwarg()` in `src/ui_components.py` and `app.py` for Streamlit 1.49–1.68 compatibility. Expanded `tests/test_hosted.py` to 7 tests covering Secrets precedence, read-only cache fallback, stretch compatibility, token sanitization, and hosted query-param dossier navigation; all 67 automated tests and `pip check` pass. Hardened `src/tmdb.py`, `src/live_ui.py`, `src/ui_components.py`, and `app.py` with `User-Agent: CINEVERSE/1.0`, explicit 401/403 status reporting, SHA-256 keyed `@st.cache_resource`, Tornado-backed `streamlit>=1.51.0,<1.67` on Python 3.14, and root query-param routing (`./?id=...`, `./?collection=...`) for Cloud deployments.

## Streamlit Community Cloud deployment & final submission · 9 December 2026

Deployed commit `036b49c` from `9ine11venn/CINEVERSE-AI` (`main`, entry point `cloud/app.py`) to Streamlit Community Cloud at https://cineverse-ai-z.streamlit.app/ with encrypted `[tmdb]` Streamlit Secrets and public sharing enabled. Live browser verification confirmed `"TMDB enabled"` with `"Offline demo"` off, zero client-exposed credentials, live w1280 hero backdrop, 15 Home shelf posters, 6 TMDB-illustrated historical cards, Latest Released Movies collection (20 films, 2:3 `w342` posters and release dates), live film dossier (`tmdb:1437511`) cold-start AI recommendations, archive dossier (`ml:1` Toy Story) Hybrid AI recommendations (`Toy Story 2` at 98.2/100), AI recommendations page, and clean desktop (`1366×768`) and mobile (`390×844`) responsiveness with zero horizontal overflow or console errors. Generated and pixel-verified `documentation/figures/live_qr.png` (29×29 QR decoding to https://cineverse-ai-z.streamlit.app/), updated academic report generators (with Appendix F and QR code), viva materials, test evidence, and submission packaging script.
