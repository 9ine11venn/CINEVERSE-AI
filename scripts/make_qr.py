"""Generate a high-contrast QR code PNG for the verified public CINEVERSE URL."""
from pathlib import Path
from PIL import Image, ImageDraw
from reportlab.graphics.barcode import qr
from src.data_loader import ROOT

LIVE_URL = "https://cineverse-ai-z.streamlit.app/"
OUT = ROOT / "documentation/figures/live_qr.png"


def make_qr(url=LIVE_URL, out=OUT, box=16, border=4):
    widget = qr.QrCodeWidget(url, barLevel="M")
    widget.qr.make()
    modules = widget.qr.modules
    n = len(modules)
    size = (n + 2 * border) * box
    img = Image.new("RGB", (size, size), "white")
    draw = ImageDraw.Draw(img)
    for r, row in enumerate(modules):
        for c, dark in enumerate(row):
            if dark:
                x0 = (c + border) * box
                y0 = (r + border) * box
                draw.rectangle((x0, y0, x0 + box - 1, y0 + box - 1), fill="black")
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG")
    return out, n, size


if __name__ == "__main__":
    path, modules, size = make_qr()
    print(f"Wrote {path.name} ({modules}x{modules} modules, {size}x{size} px) for {LIVE_URL}")
