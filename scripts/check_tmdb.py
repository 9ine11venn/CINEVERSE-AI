"""Opt-in authenticated check. Never prints tokens, raw responses or movie data."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from src.live_catalogue import browse, page_movies, movie
from src.tmdb import Settings, TMDB, image_url


def main():
    settings=Settings.load()
    if not settings.token or not settings.authorized:
        print("Live check unavailable. Configure a read token and permission for this AI application. See README.md.")
        return 2
    with TemporaryDirectory() as staging:
        service=TMDB(settings,Path(staging)/"check.sqlite")
        config=service.config()
        for section in ("Trending Today","Latest Released Movies","Now Playing in India"):
            reply=browse(service,section)
            films=page_movies(reply)
            if not films:
                print(section+" returned no usable results. "+reply.state)
                return 1
            print(section+" returned "+str(len(films))+" films.")
        for summary in films[:5]:
            record=movie(service.details(summary["id"]).data)
            if not record:
                continue
            poster=image_url(config,record.get("poster"),"poster",342)
            backdrop=image_url(config,record.get("backdrop"),"backdrop",1280)
            if poster and backdrop and service.save_art(poster) and service.save_art(backdrop):
                print("Movie detail ID, configured CDN poster and backdrop verified.")
                return 0
        print("Could not verify both image types for the sampled films.")
        return 1


if __name__=="__main__":
    sys.exit(main())
