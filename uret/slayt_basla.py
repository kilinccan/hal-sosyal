"""TikTok "Nereden başlayacağımı bilmiyorum." slaytları (5 slayt, 1080x1920, siyah + film greni, gerçek uygulama ekranı).
Kullanım: python -X utf8 -I slayt_basla.py  (çıktı: medya/instagram/slayt-basla/1..5.png, kontak.png).
Ekranlar slayt-soru/kaynak'taki gerçek ekran görüntüleri (828x1792), telefon çerçevesi yok."""
import subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import video as v  # noqa: E402
from slayt_soru import B64, CREAM, CSS, GOLD, K, W, H  # noqa: E402

e = v.e
OUT = v.ROOT / "medya" / "instagram" / "slayt-basla"
N = 5
GREN = ("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='300' height='300'>"
        "<filter id='f'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/>"
        "<feColorMatrix values='0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 .9 0'/></filter><rect width='300' height='300' filter='url(%23f)'/></svg>")
CSS2 = CSS + f"""
.zem{{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 42%,#1d1812 0%,#0b0a09 72%)}}
.gren{{position:absolute;inset:0;background-image:url("{GREN}");opacity:.09;mix-blend-mode:screen}}
.kart{{position:absolute;border-radius:40px;background-repeat:no-repeat;box-shadow:0 30px 80px rgba(0,0,0,.6),0 0 0 2px rgba(255,243,221,.18)}}
"""


def kart(img, left, top, w, y0, y1):
    """Gerçek ekran görüntüsünün [y0, y1] dilimi, w genişliğinde."""
    s = w / 828
    return (f'<div class="kart" style="left:{left}px;top:{top}px;width:{w}px;height:{round((y1 - y0) * s)}px;'
            f'background-image:url({B64(K / img, "image/png")});background-size:{w}px auto;background-position:0 {-round(y0 * s)}px"></div>')


ZEM = '<div class="zem"></div>'
SLIDES = [
    ZEM + '<div class="c" style="justify-content:center"><div class="h" style="font-size:128px">Kur\'an okumak istiyorum.</div>'
          f'<div class="h" style="font-size:96px;margin-top:56px;color:{GOLD};font-weight:500;font-style:italic">Ama bugün nereden başlayacağımı bilmiyorum.</div></div>'
          '<div class="go">kaydır →</div>',

    ZEM + '<div class="c" style="justify-content:center"><div class="h" style="font-size:120px">Belki de bir yerden başlaman <em>yeterlidir</em>.</div></div>',

    ZEM + '<div class="c"><div class="h" style="font-size:110px">Bugün nasılsın?</div>'
          f'<div class="t" style="margin-top:14px;color:{GOLD}">Hâlini seç.</div></div>'
    + kart("ekran-secim.png", 110, 640, 860, 675, 1240),

    ZEM + '<div class="c"><div class="h" style="font-size:84px">O hâline uygun bir <em>ayetle</em> başla.</div>'
          '<div class="t" style="font-size:64px;margin-top:16px">Arapçası, okunuşu ve mealiyle.</div></div>'
    + kart("ekran-ayet.png", 160, 640, 760, 250, 1240),

    ZEM + '<div class="c" style="justify-content:center"><div class="h" style="font-size:104px">Büyük başlangıçlara gerek yok.</div>'
          f'<div class="t" style="font-size:76px;margin-top:40px;color:{GOLD}">Bugün kendine bir dakika ayır.</div>'
          '<div class="hal" style="margin-top:90px">HÂL</div>'
          '<div class="t" style="margin-top:40px">App Store\'da “HÂL” diye ara</div></div>',
]


def render(body, png, tmp, i):
    f = tmp / f"s{i}.html"
    f.write_text(f'<!doctype html><html lang="tr"><meta charset="utf-8"><style>{CSS2}</style>'
                 f'<body>{body}<div class="gren"></div><div class="n">{i}/{N}<i></i></div></body>', encoding="utf-8")
    subprocess.run([v.CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--virtual-time-budget=5000", f"--window-size={W},{H}", f"--screenshot={png}", f.as_uri()],
                   check=True, capture_output=True, timeout=90)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        for i, body in enumerate(SLIDES, 1):
            render(body, OUT / f"{i}.png", Path(d), i)
    subprocess.run([v.FFMPEG, "-v", "error", "-y", *sum([["-i", str(OUT / f"{i}.png")] for i in range(1, N + 1)], []),
                    "-filter_complex", f"hstack=inputs={N},scale=2000:-1", "-frames:v", "1", str(OUT / "kontak.png")], check=True)
    print("ok")
