"""Opt-in authenticated check. Never prints tokens, raw responses or movie data."""
from pathlib import Path
import argparse
import sys
from tempfile import TemporaryDirectory
from datetime import date, timedelta
import requests

from src.live_catalogue import browse, page_movies, movie
from src.tmdb import Settings, TMDB, image_url


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--auth-only",action="store_true",help="Check the token without fetching movie data.")
    args=parser.parse_args()
    settings=Settings.load()
    if not settings.token:
        print("No configured TMDB read token.")
        return 2
    try:
        with requests.get("https://api.themoviedb.org/3/authentication",
                          headers={"Authorization":"Bearer "+settings.token,"Accept":"application/json"},
                          allow_redirects=False,timeout=(4,8)) as response:
            if response.status_code!=200 or response.json().get("success") is not True:
                print(f"TMDB authentication unsuccessful (HTTP {response.status_code}).")
                return 1
    except (requests.RequestException,ValueError,AttributeError):
        print("Authentication could not be verified. Check the connection and retry.")
        return 1
    print("TMDB authentication verified.")
    if args.auth_only:
        return 0
    if not settings.authorized:
        print("Live catalogue permission is unconfigured. See README.md.")
        return 2
    with TemporaryDirectory() as staging:
        service=TMDB(settings,Path(staging)/"check.sqlite")
        config=service.config()
        today=date.today()
        for section in ("Trending Today","Trending This Week","Latest Released Movies","Upcoming Movies","Now Playing in India"):
            reply=browse(service,section)
            films=page_movies(reply)
            if not films:
                print(section+" returned no usable results. "+reply.state)
                return 1
            if section=="Latest Released Movies" and not all(
                str(today-timedelta(days=45))<=f["date"]<=str(today) for f in films
            ):
                print("A latest-release date is outside the requested window.")
                return 1
            print(section+" returned "+str(len(films))+" films.")
        for summary in films[:5]:
            record=movie(service.details(summary["id"]).data)
            if not record:
                continue
            images=[image_url(config,record.get(kind),kind,width)
                    for kind,width in (("poster",185),("poster",342),("backdrop",1280))]
            if all(url and service.save_art(url) for url in images):
                print("Movie detail ID, configured CDN thumbnail, poster and backdrop verified.")
                return 0
        print("Could not verify all three image sizes for the sampled films.")
        return 1


if __name__=="__main__":
    sys.exit(main())
