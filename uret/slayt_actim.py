"""TikTok "…açtım, bana bunu söyledi" formatı (en iyi gönderi: 7.347 izlenme). Gerçek iPhone ekran görüntüleriyle 3 slayt.
Kullanım: python -X utf8 -I slayt_actim.py  (çıktı: medya/instagram/actim-<ad>/1..3.png, kontak.png).
İkinci sürüm (--tek): izleyici ~1,2 slayt görüyordu (29 Ara, 79 izlenme); ayet ekranı 1. slayta, 2 slayt.
Ekranlar Owner'ın 21 Kas iPhone görüntüleri (hal-kaynaklar/ekran); ayet ve meal uygulamanın kendi ekranından, metin eklenmez."""
import subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import video as v  # noqa: E402
from slayt_soru import CSS, B64, GOLD, W, H, plain  # noqa: E402

EK = Path("C:/Users/lastp/Documents/hal-kaynaklar/ekran")
ACIK, KOYU = "WhatsApp Image 2026-11-21 at 20.38.10 (1).jpeg", "WhatsApp Image 2026-11-21 at 20.38.10 (3).jpeg"
SETLER = [
    ("sikiliyor", "İçim sıkılıyordu.", "WhatsApp Image 2026-11-21 at 20.38.09 (4).jpeg", ACIK),
    ("anlatamiyorum", "Kimseye anlatamıyordum.", "WhatsApp Image 2026-11-21 at 20.38.09 (8).jpeg", ACIK),
    ("gece", "Gece yarısı üzgündüm.", "WhatsApp Image 2026-11-21 at 20.38.09 (6).jpeg", KOYU),
]
CSS2 = CSS + """
.ph{border-color:#0b0b0c}
.ph img{width:768px}
"""


def tel(ad, top):
    return f'<div class="ph" style="top:{top}px;background:#000"><img src="{B64(EK / ad, "image/jpeg")}"></div>'


def slaytlar(hook, ekran, secim):
    return [
        plain() + f'<div class="c"><div class="h" style="font-size:104px">{v.e(hook)}</div>'
                  f'<div class="h" style="font-size:88px;margin-top:16px;color:{GOLD}">HÂL\'i açtım…</div></div>' + tel(secim, 640),
        plain() + f'<div class="c"><div class="h" style="font-size:104px">…bana <em>bunu</em> söyledi.</div></div>' + tel(ekran, 500),
        plain() + '<div class="c" style="justify-content:center;text-align:center"><div class="h" style="font-size:100px">Sen bugün <em>nasılsın?</em></div>'
                  '<div class="t" style="margin-top:30px">Yorumda yaz.</div>'
                  '<div class="hal" style="margin-top:110px;font-size:200px">HÂL</div>'
                  f'<div class="t" style="margin-top:30px;color:{GOLD}">App Store\'da “HÂL” diye ara</div></div>',
    ]


def slaytlar_tek(hook, ekran):
    return [
        plain() + f'<div class="c"><div class="h" style="font-size:92px">{v.e(hook)}</div>'
                  f'<div class="h" style="font-size:64px;margin-top:14px;color:{GOLD}">HÂL\'i açtım, bana <em>bunu</em> söyledi:</div></div>'
                  + tel(ekran, 560),
        slaytlar(hook, ekran, ekran)[2],
    ]


def render(body, png, tmp, i, n):
    f = tmp / f"s{i}.html"
    f.write_text(f'<!doctype html><html lang="tr"><meta charset="utf-8"><style>{CSS2}</style>'
                 f'<body>{body}<div class="n">{i}/{n}<i></i></div></body>', encoding="utf-8")
    subprocess.run([v.CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--virtual-time-budget=5000", f"--window-size={W},{H}", f"--screenshot={png}", f.as_uri()],
                   check=True, capture_output=True, timeout=90)


if __name__ == "__main__":
    tek = "--tek" in sys.argv
    for ad, hook, ekran, secim in SETLER:
        out = v.ROOT / "medya" / "instagram" / f"actim-{ad}{'-tek' if tek else ''}"
        out.mkdir(parents=True, exist_ok=True)
        s = slaytlar_tek(hook, ekran) if tek else slaytlar(hook, ekran, secim)
        with tempfile.TemporaryDirectory() as d:
            for i, body in enumerate(s, 1):
                render(body, out / f"{i}.png", Path(d), i, len(s))
        subprocess.run([v.FFMPEG, "-v", "error", "-y", *sum([["-i", str(out / f"{i}.png")] for i in range(1, len(s) + 1)], []),
                        "-filter_complex", f"hstack=inputs={len(s)},scale=1800:-1", "-frames:v", "1", str(out / "kontak.png")],
                       check=True)
        print(ad, "ok")
