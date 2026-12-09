# CINEVERSE handoff · 9 December 2026

The working app is local at http://127.0.0.1:8501. Start it using run.bat. From an activated environment the manual command is python -m streamlit run app.py. A fresh installation starts with setup.bat. The prior release and local SQLite backup are under .build/live-upgrade-backup; these private files are excluded from distribution.

The original historical ranker still uses 5% content and 95% collaborative scoring. The verified final NDCG@10 is 0.1323 for this hybrid, 0.1312 for collaborative filtering and 0.1331 for reciprocal rank fusion on 28 eligible viewers. All published numerical comparisons refer to MovieLens. The newly added content path uses hashed metadata and cosine similarity. Its relevance accuracy has not been evaluated on newly released films.

For the university demo, turn on Offline demo, search Toy Story, open the dossier, generate results, save a favourite and inspect Analytics. The notebook executes without credentials. Real screenshots in the report show this mode. The release has 58 passing automated cases, 20 offline Edge checks and 6 controlled connected-mode Edge checks. The notebook has 16 executed code cells, the report 35 A4 pages and the viva 62 questions.

For actual live use, review the current TMDB agreement and obtain permission covering this AI application. Copy .env.example to a private .env, enter the read token locally, configure language and region, and set TMDB_AI_APP_AUTHORIZED=true only with appropriate permission. Restart; run python -m scripts.check_tmdb then inspect Live catalogue and the dossier. The standard test suite and offline installation require no token. Real provider results and CDN movie art have not been verified in this environment. A second physical PC and Python 3.11 have not been tested.

Release evidence is in outputs/pytest_cases.txt, browser_tests.txt, browser_fixture.txt, test_report.txt and the unchanged evaluation/validation files. README.md gives reproduction commands and TMDB sources.

**Final package verified.** All nine files and 93 source ZIP members were checked. An extracted Windows setup passed the automated and browser suites and reproduced all five historical quality/coverage metrics across seven methods. The optional landing-page style checker raised framework and template findings. The specific keyboard navigation and focus checks passed in Edge.

**Next action:** run the offline demo, or complete the permission and token steps for live acceptance. Before printing, fill the editable academic fields, review the declaration, obtain signatures and export the completed DOCX.


## GitHub publication, 9 December 2026

Repository: https://github.com/9ine11venn/CINEVERSE-AI (private). Git checkout for future commits: github-source/. Last verified main commit: 48fa2dcd4a23a0fe88b327216dca79225074c6dd. The original project and personalized university files remain in the parent folder. Review any future changes there before copying them into the Git checkout. The publication is complete. The repository URL can now be entered in the TMDB application; GitHub limits viewing to authorized accounts.


## Current live installation · 9 December 2026

Live access was enabled after the owner confirmed permission, and the local read token passed the official authentication endpoint. Open http://127.0.0.1:8501 or run run.bat. Use Live catalogue for all collections, or use the Home shelf links. Leave Offline demo off for live discovery. The 67 automated tests and three browser suites passed. The production browser check writes only local captures under .build/live-verification. Rerun python -m scripts.check_tmdb and node scripts/browser_live_acceptance.cjs against the running app to repeat acceptance. The original MovieLens metrics remain the historical benchmark.

## Public cloud deployment · 9 December 2026

Live URL: https://cineverse-ai-z.streamlit.app/ (Streamlit Community Cloud, `9ine11venn/CINEVERSE-AI` `main`, entry point `cloud/app.py`). Encrypted `[tmdb]` Secrets power live TMDB posters, backdrops, Trending, Latest Released Movies, Now Playing in India, and film dossiers while keeping each visitor's SQLite favourites session-isolated. QR code: `documentation/figures/live_qr.png`. Verified live across desktop (`1366×768`) and mobile (`390×844`) with zero horizontal overflow, zero console errors, and zero leaked credentials.
