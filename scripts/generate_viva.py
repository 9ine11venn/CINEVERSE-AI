"""Build the viva guide and explanation from shared, student-friendly study notes."""
import json
import os
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, PageBreak, Spacer, KeepTogether
from src.data_loader import ROOT, OUTPUT


def material():
    result=json.loads((OUTPUT/"evaluation.json").read_text())
    n=result["protocol"]["eligible_users"]
    scores={r["algorithm"]:r for r in result["results"]}
    stat=json.loads((OUTPUT/"dataset.json").read_text())
    a=scores["Collaborative"]["ndcg"]
    h=scores[result["selection"]["hybrid"]]["ndcg"]
    rrf=scores["RRF"]["ndcg"]
    introduction=f"""My name is [Student name]. I built CINEVERSE to answer a question I often ask after a good movie: what could I watch next? I select one or more favourites and the system compares them with the MovieLens catalogue. One model looks at genres and tags. Another looks for similar patterns in the ratings left by the same viewers. I can combine them, narrow the year or genre, and see a reason for each result. The app also saves a collection on my computer. I tested the methods by hiding later ratings and checking whether their movies returned in the top ten. An earlier validation period selected a weighted blend. It narrowly exceeded collaborative filtering on the final test. I can show both the result and the code that produced it."""
    presentation=[
        ("Opening · about 30 seconds","Imagine that I remember enjoying Toy Story, but I have no particular title in mind for tonight. A search box helps me retrieve a film I can name. CINEVERSE starts a different search from one or more examples of my taste. In this demonstration I will use a real MovieLens movie, request a list and explain where the first score came from."),
        ("Data and content · about 45 seconds",f"The dataset contains {stat['movies']:,} films and {stat['ratings']:,} ratings. Each film has an original ID, which is more dependable than its title for joining the files. First I clean the titles and parse release years. Then I combine genres with the available viewer tags. TF-IDF gives each film a numerical description. A term appearing on almost every movie tells us less than a distinctive shared term. Cosine similarity compares two movie descriptions. I only calculate the column I need for the selected film."),
        ("Ratings and hybrid · about 45 seconds","The collaborative model compares films through the people who rated them. To make the numbers easier to interpret, I subtract three stars from each observed rating. This distinguishes positive and negative reactions around a fixed middle point. If two films have enough ratings in common, their vectors can be compared. I give weaker overlap less weight. I scale each list by the strongest eligible score. Earlier validation selected five percent content and ninety-five percent collaborative similarity. A film lacking co-rating evidence gets only the weighted content contribution. Its card explains that choice."),
        ("Demonstration · about 30 seconds","Here is the list for my selection. I can inspect the year, genres, historical average, number of ratings, and recommendation score separately. I can keep a movie using Add to favourites. If I reopen My favourites, the saved row comes from SQLite. If I select the same films and settings again, the ranking repeats."),
        ("Evaluation and close · about 30 seconds",f"For the backtest I train only on information available up to one date. I exclude films already rated by each viewer and try to recover later likes. Across {n} eligible viewers, collaborative filtering gave NDCG@10 of {a:.4f}. The hybrid gave {h:.4f}. Reciprocal rank fusion reached {rrf:.4f} on that final period. I kept the method chosen on earlier validation and would check it on a fresh cohort before generalising.")]
    demo=[
        ("Start locally","Open the extracted project directory. Run setup.bat once, then run.bat. Open http://127.0.0.1:8501. Leave the server window running during the demonstration."),
        ("Explain the home page","Point out the difference between the featured shelf ranked by supported average and the audience-favourites shelf ranked by count. Choose Toy Story (1995) using the Home search."),
        ("Generate a first list","Choose Find films like Toy Story, leave Hybrid and six results selected, then press Generate recommendations. Read the first card’s genres, count, score and evidence sentence aloud."),
        ("Compare two signals","Keep the same seed and switch to Collaborative. Generate again. Explain how co-raters can retrieve a different set of films. Add Finding Nemo (2003) as a second favourite and try the Animation filter."),
        ("Save a real choice","Select Add to favourites under a film. Open My favourites. Use Recommend from my collection and submit. Return to the collection, refresh and confirm the row persists. Remove only a film you saved for this demonstration."),
        ("Show the evidence","Open Analytics, toggle Validation and Final test, then inspect NDCG@10. Show About AI and the architecture diagram. Open the executed notebook if the examiner asks to see feature weights or matrix shapes."),
        ("Handle an empty list","Read the empty-state message. Broaden the year range, lower the minimum rating or switch a poorly supported collaborative request to Hybrid. Explain why showing fewer films preserves the meaning of a match.")]
    groups=[
        ("Python and the project",[
            ("What problem does CINEVERSE solve?","It ranks unseen catalogue films related to the movies a viewer selects and explains the evidence behind the list."),
            ("Why use Python?","Python lets me inspect tables, fit sparse numerical models, test functions and build an interface in one language."),
            ("What is a virtual environment?","It keeps this project’s interpreter packages separate. setup.bat installs the pinned requirements there."),
            ("What is a module?","It is a Python file containing related functions or classes. The app and notebook import the same Recommender class."),
            ("Why use a dictionary for movie IDs?","A dictionary maps the original movieId to the contiguous row used by the matrices. Movie ID 2571 is not necessarily row 2571."),
            ("What does a set do in this project?","It stores distinct IDs and supports fast membership checks, for example when excluding a viewer’s watched films."),
            ("How do exceptions help?","An invalid movie ID or unreadable data file can stop the operation with an explanation instead of silently returning misleading results.")]),
        ("Data preparation and exploration",[
            ("Why MovieLens Latest Small?","It has real viewer ratings, tags and timestamps and is small enough for local CPU experiments. The archive is credited to GroupLens."),
            ("What is a pandas DataFrame?","It is a table with labelled columns. Here one DataFrame represents films and another represents rating events."),
            ("Why use NumPy?","Its numerical arrays let the ranker add scores, compare masks and order candidates efficiently."),
            ("Why join by movieId?","Different films can share titles. An original movie ID consistently links all four MovieLens files."),
            ("What happens to a missing year?","It remains unknown. The default catalogue can display the film. Applying a narrower year interval requires an actual year."),
            ("How are duplicate ratings handled?","Exact duplicate rows are removed. If a viewer rates the same movie more than once, the latest timestamp wins within the data being prepared."),
            ("Why display both average and count?","A high average from one rating has less observed support than an average based on hundreds. The count gives context."),
            ("What data is available for posters and plots?","MovieLens provides titles, genres, ratings and tags. Authorized TMDB results can supply official posters and overviews. Offline mode has local genre illustrations.")]),
        ("Content, TF-IDF and cosine",[
            ("What is a content-based recommender?","It finds films whose own features resemble the selected films. CINEVERSE uses genre tokens and tags."),
            ("What is term frequency?","It measures how often a term occurs within a movie profile. For positive counts the project uses one plus the natural log of the count."),
            ("What does inverse document frequency measure?","It measures a term’s rarity across the training catalogue. A term on nearly every film carries less distinguishing information."),
            ("Why repeat the genres?","Most films have no tags. Repeating genre terms gives available structured labels extra weight before vectorisation."),
            ("How does cosine similarity work?","It compares vector directions. Once each nonempty vector has length one, its dot product with another unit vector is their cosine."),
            ("Why use a sparse matrix?","Each movie uses few vocabulary terms and has ratings from few viewers. Storing the nonzero entries and their positions saves space."),
            ("Why exclude the seed movie?","A movie often matches itself perfectly. The task asks for another film to watch."),
            ("Can different films tie?","Yes. Two untagged films with identical genres can have identical text vectors. Rating count, then movie ID, breaks ties.")]),
        ("Collaborative and hybrid ranking",[
            ("What is item-based collaborative filtering?","It compares two films through patterns of reactions from common viewers. A movie can match another even when their genres differ."),
            ("What does an empty rating cell mean?","No rating was observed. It does not tell us that the viewer disliked the film."),
            ("Why subtract three stars?","Three is the chosen fixed neutral point. Four stars becomes +1 and two stars becomes −1. It is a simplifying assumption."),
            ("Why maintain a separate support matrix?","A three-star rating becomes numerically zero after centring, but the viewer did rate the film. The support matrix records that observation."),
            ("When is a pair usable?","Each movie needs at least three ratings, a nonzero norm and at least two shared viewers. Pairs failing those conditions lack collaborative support."),
            ("What does shrinkage do?","It multiplies similarity by n/(n+5), where n is the shared-rater count. Small overlaps carry less weight."),
            ("How are multiple favourites combined?","Content averages over all selected movies. Collaborative similarity averages only over supported seed comparisons for each candidate."),
            ("What is hybrid fallback?","When the entire query has no positive collaborative match, Hybrid uses its content ranking. With both signals present an unsupported movie earns only the weighted content contribution."),
            ("Does a 72-point match mean a 72% chance of liking the film?","No. It is the model’s bounded similarity multiplied by 100. Predicting a probability would require a separate calibrated model.")]),
        ("Evaluation and interpretation",[
            ("Why split by time?","At a real prediction date, future ratings and future tags are unavailable. Separate chronological fitting, validation and test periods preserve this boundary. We select weights using validation only."),
            ("What counts as relevant?","A known, unseen movie that the viewer later rated at least four stars. Previously rated films are removed from the candidates."),
            ("What is Precision@10?","The number of relevant films among the ten returned positions divided by ten. A short list still uses ten as the denominator."),
            ("What is Recall@10?","The number of relevant movies retrieved divided by that viewer’s total eligible future likes."),
            ("What is Hit Rate@10?","The fraction of evaluated viewers whose top ten contains at least one relevant film."),
            ("What is NDCG@10?","It rewards a relevant film more at an earlier rank. Divide discounted gain by the ideal gain for that viewer’s available relevant items."),
            ("What is coverage?","Count distinct movies returned across the cohort, then divide by the size of the eligible training catalogue."),
            ("What is the baseline?","Rank movies by the number of training ratings, excluding already-seen films for each viewer."),
            ("Why is accuracy unsuitable?","The task orders films. Unrated films are unlabelled, and ordinary classification accuracy does not reward putting a useful result first."),
            ("Which model performed best?",f"Weighted fusion won validation. On the final {n} viewers its NDCG@10 was {h:.4f}, collaborative scored {a:.4f}, and RRF scored {rrf:.4f}. The default follows validation.")]),
        ("Application, testing and storage",[
            ("What does Streamlit do?","It runs the Python interface and reruns the page after interactions. The fitted engine is cached to avoid refitting."),
            ("Why use SQLite?","It stores favourites in a small local file, supports atomic changes and needs no separate database server."),
            ("How do you prevent duplicate favourites?","The namespaced collection key is unique. Cross-catalogue matches resolve to one historical ID. A migration preserves previous saves and their timestamps."),
            ("What does Joblib save?","The fitted engine and data fingerprints. setup.bat rebuilds the artifact from the provided dataset."),
            ("What is tested automatically?","The suite tests loading, cleaning, filtering, ranking, sparse cold starts, leakage, SQLite persistence and application startup."),
            ("How was the real interface checked?","A headless Edge browser selected films, generated results, saved and removed favourites, opened analytics and checked a mobile viewport."),
            ("How does the application work offline?","It loads local CSVs, sparse model data, artwork and SQLite records. Internet access is needed initially if the dependencies or archive must be downloaded.")]),
        ("Frequently asked follow-up questions",[
            ("Why does this count as machine learning without a neural network?","The text vocabulary and term weights are learned from the corpus, and the interaction model builds relationships from observed ratings. Retrieval uses those learned representations."),
            ("Why did the original hybrid perform poorly?","Its full-strength fallback promoted unsupported films into 248 of 250 validation slots. Removing just that bonus lifted validation NDCG from 0.0038 to 0.0548."),
            ("What if all selected films have no collaborative evidence?","Hybrid can still rank candidates with matching text. Collaborative-only can return an empty result."),
            ("What prevents leakage through popularity?","The evaluator recomputes counts, means and the candidate list from pre-cutoff records. It does not reuse the serving model."),
            ("Why are only some future viewers evaluated?","The experiment needs an earlier liked seed and at least one eligible later like. Many viewers rate movies in just one period."),
            ("Can you recommend current releases?","With authorized TMDB access, new films can be ranked by shared metadata without waiting for ratings. The held-out quality scores apply to MovieLens only."),
            ("What would you improve first?","Repeat selection across several earlier time windows and test on genuinely new data. The current validation and final cohorts have 25 and 28 viewers.")])]
    modules=[
        ("src/data_loader.py","load_raw checks columns in all four CSVs. fingerprint hashes the source files, enabling the app to detect a stale fitted model."),
        ("src/preprocessing.py","clean validates the tables. catalogue joins original IDs and derives year, rating count, mean and text. filter_movies implements the same genre, year and rating rules for search and retrieval."),
        ("src/content_filter.py","ContentFilter fits the vectorizer once. against multiplies the sparse matrix by one seed’s normalised vector."),
        ("src/collaborative_filter.py","The constructor builds preference and support matrices. against checks shared raters and shrinks positive cosine scores."),
        ("src/hybrid_recommender.py","rank averages seed contributions, applies exclusions and calls src/fusion.py to combine eligible scores, then sorts. recommend adds user filters and an evidence sentence."),
        ("src/evaluation.py","split_events creates the global cutoff and restricts the training catalogue. validate chooses weights on earlier events. evaluate refits the model and grades the frozen configurations against later likes."),
        ("src/database.py","change writes a bound movie ID in one transaction. favourites reads the stored IDs using a new connection."),
        ("app.py and src/ui_components.py","The page functions own the widgets and selected IDs. The card renderer displays fields from the ranked DataFrame and calls the database when a viewer saves a film."),
        ("scripts and tests","download_data, prepare_data, train_model and evaluate_model reproduce the pipeline. tests/test_system.py checks the logic using the real dataset and isolated temporary databases.")]
    revision=[
        ("Dataset",f"{stat['movies']:,} movies • {stat['users']} viewers • {stat['ratings']:,} ratings • {stat['tags']:,} tags • {stat['genres']} nonempty genre labels."),
        ("Content","Movie profile = prefixed genres repeated twice + distinct tags. Smoothed IDF downweights common terms. Unit-row dot product = cosine."),
        ("Collaborative","Movie × viewer sparse matrix. Subtract three stars. Require three ratings per film, two shared raters and nonzero norms. Multiply positive cosine by n/(n+5)."),
        ("Hybrid","Scale the eligible content and CF averages by their own maxima. Use 5% content and 95% collaborative. If the request has no positive CF score, use content. RRF combines positions. Adaptive fusion changes weight with seed support."),
        ("Evaluation",f"Validate between November 2009 and March 2016. Refit through the March cutoff and test on later events. Training likes ≥ 4 stars. Up to five recent likes per viewer. Top ten against later likes, all seen items excluded. Eligible viewers: {n}."),
        ("Read the metrics","Precision asks how many returned titles were relevant. Recall asks how many eligible likes were recovered. Hit rate asks who received any hit. NDCG rewards early hits. Coverage measures catalogue reach."),
        ("Result to remember",f"Final NDCG@10: collaborative {a:.4f}, deployed weighted hybrid {h:.4f}, RRF {rrf:.4f}. Validation picked the deployed blend. Small cohorts limit confidence."),
        ("Live route","Home → Toy Story → Generate → compare Collaborative → save → My favourites → Analytics. Mention local genre art, dates, counts and SQLite persistence."),
        ("If challenged","Show the source-CSV hashes, original movie IDs, evaluation cutoff and Pytest output. Say what the evidence supports. An unrated title has unknown quality.")]
    return introduction,presentation,demo,groups,modules,revision


def main():
    intro,talk,demo,groups,modules,revision=material()
    modules.extend([
        ("src/tmdb.py and src/live_catalogue.py","The server client manages the private bearer header, timeouts, expiring cache and image configuration. The catalogue translates browsing choices to API parameters and resolves stable film identities."),
        ("src/cold_start.py and src/live_ui.py","The content index compares sparse metadata vectors using cosine. The interface shows film details and routes archive and cold-start results to separately labelled lists.")])
    groups.append(("Live discovery and cold-start retrieval",[
        ("Where do current releases come from?","TMDB v3 supplies release dates, languages, credits, keywords, artwork and videos. MovieLens remains the historical training dataset."),
        ("How do you identify the right poster?","Use the supplied TMDB movie ID and supported image configuration. For a missing or ambiguous map, use a unique IMDb lookup. Matching names alone can confuse remakes."),
        ("How does a film with no ratings get a score?","The content path hashes descriptive terms into sparse unit vectors. It averages positive or zero cosine evidence across usable seeds, then displays positive matches in a separate list."),
        ("What can you demonstrate without Wi-Fi?","Search MovieLens, generate hybrid recommendations, save your collection and inspect analytics. Authorized recent snapshots and selected artwork can also be reused for up to seven days."),
        ("Where does the read token go?","Locally the server reads it from environment variables or a private .env file; on Streamlit Community Cloud it lives in encrypted Streamlit Secrets under [tmdb] and sends a bearer header server-side. Movie images load directly from image.tmdb.org without that header."),
        ("How is the project hosted publicly?","CINEVERSE runs on Streamlit Community Cloud at https://cineverse-ai-z.streamlit.app/ via cloud/app.py, building the read-only MovieLens engine once from ml-latest-small.zip while giving each visitor an isolated temporary SQLite favourites database."),
        ("What did the browser checks prove?","Edge verified the offline and live catalogues at desktop, laptop, tablet and phone viewports locally, and live browser inspection confirmed https://cineverse-ai-z.streamlit.app/ renders TMDB posters, backdrops, Latest Released Movies, dossiers and Toy Story recommendations (98.2/100) cleanly on desktop and 390-pixel mobile. New-release ranking quality still needs its own evaluation.")]))
    demo.append(("Show offline discovery","Open Movie search, submit a title, open its dossier and select Find similar movies. Explain that a real live catalogue needs appropriate TMDB permission and a configured read token."))
    sections=[("60-second project introduction",[("Opening statement",intro)]),("Three-minute classroom presentation",talk),
              ("Live demonstration guide",demo)]
    index=0
    for title,pairs in groups:
        numbered=[]
        for q,a in pairs:
            index+=1
            numbered.append((f"{index}. {q}",a))
        sections.append((title,numbered))
    sections.extend([("Reading the important source modules",modules),("Last-minute revision sheet",revision)])
    folder=ROOT/"documentation"
    def markdown(title,parts):
        pieces=[f"# {title}","[Student name] · [Institution] · BCA AI/ML"]
        for heading,items in parts:
            pieces.append("## "+heading)
            for label,body in items:
                pieces.append("**"+label+"**\n\n"+body)
        return "\n\n".join(pieces)+"\n"
    (folder/"VIVA_PREPARATION.md").write_text(markdown("CINEVERSE viva preparation",sections),encoding="utf-8")
    (folder/"PROJECT_EXPLANATION.md").write_text(markdown("Explaining CINEVERSE",[
        ("The project in one minute",[("Introduction",intro)]),("Classroom presentation",talk),("Live demonstration",demo),
        ("Code walkthrough",modules),("Common examiner follow-ups",groups[-2][1]),groups[-1],("One-page revision notes",revision)]),encoding="utf-8")
    regular,bold="Times-Roman","Times-Bold"
    fonts=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
    if (fonts/"times.ttf").exists():
        pdfmetrics.registerFont(TTFont("VivaTimes",str(fonts/"times.ttf")))
        pdfmetrics.registerFont(TTFont("VivaBold",str(fonts/"timesbd.ttf")))
        regular,bold="VivaTimes","VivaBold"
    styles=[ParagraphStyle("title",fontName=bold,fontSize=17,leading=20,spaceAfter=12),
            ParagraphStyle("q",fontName=bold,fontSize=12,leading=14,spaceAfter=3),
            ParagraphStyle("a",fontName=regular,fontSize=12,leading=15,spaceAfter=9)]
    def footer(c,doc):
        c.saveState()
        c.setFont(regular,10)
        c.drawString(23*mm,281*mm,"CINEVERSE     /     Viva preparation")
        c.drawRightString(187*mm,14*mm,f"[Student name]     ·     {doc.page}")
        c.restoreState()
    pdf=SimpleDocTemplate(str(folder/"VIVA_PREPARATION.pdf"),pagesize=A4,leftMargin=23*mm,rightMargin=23*mm,
                          topMargin=25*mm,bottomMargin=22*mm,title="CINEVERSE viva preparation",author="[Student name]")
    story=[]
    for i,(heading,items) in enumerate(sections):
        if i:
            story.append(PageBreak())
        story.append(Paragraph(escape(heading),styles[0]))
        for label,body in items:
            story.append(KeepTogether([Paragraph(escape(label),styles[1]),Paragraph(escape(body),styles[2])]))
    pdf.build(story,onFirstPage=footer,onLaterPages=footer)
    print(f"Prepared {index} numbered questions, two speaking scripts, demo, module walkthrough and revision sheet.")


if __name__=="__main__":
    main()

