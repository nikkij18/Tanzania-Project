"""Builds ../presentation.html: one self-contained file (fonts, audio and image inlined).

Usage:  python3 build/build.py
"""
import base64, pathlib

here = pathlib.Path(__file__).resolve().parent
root = here.parent
src = (here / "src.html").read_text(encoding="utf-8")
fonts = (here / "fonts.css").read_text(encoding="utf-8") + "\n" + (here / "fonts-flyer.css").read_text(encoding="utf-8")
geo = (here / "geo.js").read_text(encoding="utf-8")
audio = base64.b64encode((root / "Promo.mp3").read_bytes()).decode()

out = (src.replace("/*__FONTS__*/", fonts)
          .replace("__AUDIO__", "data:audio/mpeg;base64," + audio)
          .replace("/*__GEO__*/", geo))
(root / "presentation.html").write_text(out, encoding="utf-8")
print("wrote", root / "presentation.html", f"{len(out)/1e6:.1f} MB")
