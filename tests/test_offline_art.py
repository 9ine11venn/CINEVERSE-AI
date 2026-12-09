from io import BytesIO
from PIL import Image
from src.tmdb import TMDB, Settings, RETENTION


def test_offline_art_cache_limits_origin_credentials_and_lifetime(tmp_path):
    clock=[100.]
    api=TMDB(Settings("test-secret",authorized=True),tmp_path/"cache.db",clock=lambda:clock[0])
    raw=BytesIO()
    Image.new("RGB",(3,4),"navy").save(raw,"JPEG")
    received=[]
    class ImageResponse:
        status_code=200
        headers={"Content-Type":"image/jpeg"}
        def __enter__(self):
            return self
        def __exit__(self,*args):
            pass
        def iter_content(self,size):
            yield raw.getvalue()
    def download(url,**params):
        received.append(params)
        return ImageResponse()
    url="https://image.tmdb.org/t/p/w342/fixture.jpg"
    assert api.save_art(url,download)
    assert api.saved_art(url).startswith("url(data:image/jpeg;base64,")
    assert api.save_art(url,download) and len(received)==1
    assert not api.save_art("https://elsewhere.invalid/p.jpg",download)
    assert "headers" not in received[0] and received[0]["allow_redirects"] is False
    clock[0]+=RETENTION
    assert not api.saved_art(url)


def test_malformed_image_never_cached(tmp_path):
    api=TMDB(Settings("test-secret",authorized=True),tmp_path/"cache.db")
    class InvalidImage:
        status_code=200
        headers={"Content-Type":"image/jpeg"}
        def __enter__(self):
            return self
        def __exit__(self,*args):
            pass
        def iter_content(self,size):
            yield b"not an image"
    url="https://image.tmdb.org/t/p/w342/fixture.jpg"
    assert not api.save_art(url,lambda *args,**kwargs:InvalidImage())
    assert not api.saved_art(url)
