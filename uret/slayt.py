"""TikTok/Instagram slayt setleri (1080x1350). Kanca dersi (6 Ara): 1. slayt vaat, 2. slayt hemen ayet,
3. slaytta uygulama satırı, sonda "gönder". Kullanım: python -X utf8 -I slayt.py  (çıktı: medya/instagram/slayt-*/)"""
import subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import video as v  # noqa: E402

OUT = v.ROOT / "medya" / "instagram"
W, H = 1080, 1350
e = v.e
CSS = v.CSS.replace(f"width:{v.W}px;height:{v.H}px", f"width:{W}px;height:{H}px").replace(
    "padding:260px 130px 440px", "padding:150px 110px 170px") + """
body{background:radial-gradient(circle at 50% 40%,#FAF8F3,#F1EDE4);color:#1E1C18;text-align:center}
.n{position:fixed;top:60px;right:72px;font-size:34px;color:#8C877C}
.h{font-size:88px;line-height:1.12;color:#1E1C18;font-weight:600}
.s{font-size:46px;color:#8A6A2A;margin-top:0}
.line{width:80px;border-top:3px solid #C7A96B;margin:56px auto}
.k{font-size:36px;letter-spacing:5px;color:#8A6A2A;margin-bottom:34px}
.ar{color:#1E1C18}
.m{font-size:48px;line-height:1.4;color:#1E1C18;margin-top:30px}
.r{font-size:32px;color:#8A6A2A;border:0;margin-top:34px;padding:0}
.app{position:fixed;left:0;right:0;bottom:64px;font-size:32px;color:#6E695F}
.app b{color:#1E1C18;letter-spacing:4px;font-weight:600}
.swipe{position:fixed;bottom:64px;left:0;right:0;font-size:34px;color:#8C877C}
.hal{font-size:110px;letter-spacing:22px;margin-top:10px}
"""
APP = '<div class="app">Hâline göre bir ayet, her gün: <b>HÂL</b> · App Store</div>'


def hook(t, s):
    return f'<div class="h">{e(t)}</div><div class="line"></div><div class="s">{e(s)}</div><div class="swipe">kaydır →</div>'


def ayet(label, k, app=False):
    x = v.items[k]
    n = len(x["arabic"])
    size = 72 if n < 90 else 60 if n < 160 else 50 if n < 240 else 42
    mz = 48 if len(v.meal[k]) < 150 else 42
    return (f'<div class="k">{e(label)}</div><div class="ar" style="font-size:{size}px;line-height:1.9">{e(x["arabic"])}</div>'
            f'<div class="m" style="font-size:{mz}px">{e(v.meal[k])}</div>'
            f'<div class="r">{e(v.ref(k))} · Meal: Elmalılı Hamdi Yazır</div>' + (APP if app else ""))


def son(t):
    return (f'<div class="h">{e(t)}</div><div class="line"></div><div class="hal">HÂL</div>'
            '<div class="s" style="margin-top:24px">Hâline uygun bir ayet, her gün</div>'
            '<div class="s" style="color:#8C877C;font-size:40px;margin-top:20px">App Store\'da “HÂL” diye ara</div>')


SETS = {
    "slayt-yetis": [
        hook("Herkese yetişmeye çalışıp kendine yetişemiyorsan", "Kur'an'ın “O ona yetişir” dediği ayet 4. slaytta"),
        ayet("Her şeyi taşımak zorunda değilsin", "4:28"),
        ayet("Bu yorgunluk geçecek", "94:5", app=True),
        ayet("Sana kim yetişir?", "65:3"),
        ayet("Yılma", "3:139"),
        son("Herkese yetişen birine gönder"),
    ],
    "slayt-dert": [
        hook("Derdini kimseye anlatamıyorsan", "Bir peygamberin tam bu hâlde söylediği cümle bir sonraki slaytta"),
        ayet("Hz. Yakub'un cümlesi", "12:86"),
        ayet("Seni bırakmadı", "93:3", app=True),
        ayet("Sandığından da yakın", "50:16"),
        ayet("Dua et, O yakın", "2:186"),
        son("İçini dökemeyen birine gönder"),
    ],
    "slayt-sekme": [
        hook("Kafanda 40 sekme açık ve hiçbiri kapanmıyorsa", "Bir dakika dur. 3 ayet, 3 nefes."),
        ayet("1. nefes", "20:46"),
        ayet("2. nefes", "13:28", app=True),
        ayet("3. nefes", "2:153"),
        son("Kafası kalabalık birine gönder"),
    ],
}


def render(body, png, tmp, i, n):
    f = tmp / (png.parent.name + png.stem + ".html")
    f.write_text(f'<!doctype html><html lang=tr><meta charset=utf-8><style>{CSS}</style>'
                 f'<body><div class="n">{i}/{n}</div>{body}</body>', encoding="utf-8")
    subprocess.run([v.CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--virtual-time-budget=5000", f"--window-size={W},{H}", f"--screenshot={png}", f.as_uri()],
                   check=True, capture_output=True, timeout=60)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        for name, slides in SETS.items():
            (OUT / name).mkdir(parents=True, exist_ok=True)
            for i, body in enumerate(slides, 1):
                render(body, OUT / name / f"{i}.png", Path(d), i, len(slides))
    print("ok")
