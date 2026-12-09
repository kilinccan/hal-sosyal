"""TikTok sayılı liste: "Nereden başlayacağını bilmiyorsan bu 5 ayetle başla." (7 slayt, siyah + gren).
Kullanım: python -X utf8 -I slayt_bes.py  (çıktı: medya/instagram/slayt-bes/1..7.png, kontak.png).
Ayet ve meal uygulamanın doğrulanmış içeriğinden (video.items / video.meal), metne karakter eklenmez."""
import subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import video as v  # noqa: E402
from slayt_basla import CSS2, ZEM  # noqa: E402
from slayt_soru import GOLD, W, H  # noqa: E402

e = v.e
OUT = v.ROOT / "medya" / "instagram" / "slayt-bes"
AYETLER = [("Yalnız hissediyorsan", "93:3"), ("Korkuyorsan", "20:46"), ("Zihnin dağınıksa", "13:28"),
           ("Yıkılmış hissediyorsan", "3:139"), ("Dayanacak gücün kalmadıysa", "2:153")]
N = len(AYETLER) + 2
CSS3 = CSS2 + f"""
.no{{font-size:150px;font-weight:700;color:{GOLD};line-height:1}}
.lb{{font-size:84px;font-weight:600;line-height:1.1;margin-top:10px}}
.ar{{font-size:70px;line-height:1.85;margin-top:50px}}
.ml{{font-size:64px;line-height:1.28;margin-top:36px}}
"""


def ayet(i, lb, k):
    x = v.items[k]
    assert x.get("verified") is True and v.meal.get(k), k
    return (ZEM + f'<div class="c" style="justify-content:center"><div class="no">{i}</div><div class="lb">{e(lb)}</div>'
            f'<div class="ar">{e(x["arabic"])}</div><div class="ml">{e(v.meal[k])}</div>'
            f'<div class="src">{e(v.ref(k))} · Meal: Elmalılı Hamdi Yazır</div></div>')


SLIDES = ([ZEM + '<div class="c" style="justify-content:center"><div class="h" style="font-size:112px">Kur\'an\'a nereden başlayacağını bilmiyorsan,</div>'
           f'<div class="h" style="font-size:124px;margin-top:40px;color:{GOLD}">bu 5 ayetle başla.</div>'
           '<div class="t" style="margin-top:70px">Kaydet, lazım olur.</div></div><div class="go">kaydır →</div>']
          + [ayet(i, lb, k) for i, (lb, k) in enumerate(AYETLER, 1)]
          + [ZEM + '<div class="c" style="justify-content:center"><div class="h" style="font-size:104px">Hangisi sana <em>dokundu</em>?</div>'
             '<div class="t" style="font-size:72px;margin-top:30px">Yorumda numarasını yaz.</div>'
             '<div class="hal" style="margin-top:110px;font-size:200px">HÂL</div>'
             '<div class="t" style="margin-top:30px">Her gün hâline uygun bir ayet.</div>'
             f'<div class="t" style="margin-top:12px;color:{GOLD}">App Store\'da “HÂL” diye ara</div></div>'])


def render(body, png, tmp, i):
    f = tmp / f"s{i}.html"
    f.write_text(f'<!doctype html><html lang="tr"><meta charset="utf-8"><style>{CSS3}</style>'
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
                    "-filter_complex", f"hstack=inputs={N},scale=2400:-1", "-frames:v", "1", str(OUT / "kontak.png")], check=True)
    print("ok")
