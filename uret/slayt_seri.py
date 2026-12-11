"""TikTok markalı seri "Hâline 5 Ayet": tek şablon, set başına tek renk (profil ızgarasında seri görünür).
Kullanım: python -X utf8 -I slayt_seri.py  (çıktı: medya/instagram/<klasör>/1..7.png, kontak.png).
Ayet ve meal uygulamanın doğrulanmış içeriğinden; etiketler bizim hâl satırımız, meal birebir."""
import subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import video as v  # noqa: E402
from slayt_basla import CSS2  # noqa: E402
from slayt_soru import GOLD, CREAM, W, H  # noqa: E402

e = v.e
SERI = "HÂL · Hâline 5 Ayet"
SETLER = [
    ("seri-dua", "#1f4650", "Duan kabul olmuyor sanıyorsan,", "bu 5 ayeti oku.",
     [("O sana yakın", "2:186"), ("Derdini O'na anlat", "12:86"), ("Şah damarından yakın", "50:16"),
      ("Umudun bittiği yerde", "42:28"), ("Göğsün daraldıysa", "20:25")]),
    ("seri-af", "#4a2a44", "Affedilmeyeceğini düşünen birine", "bu 5 ayeti gönder.",
     [("O bağışlayandır", "15:49"), ("Kendine kötülük ettiysen", "4:110"), ("Tövben geri çevrilmez", "42:25"),
      ("Geçmişin silinebilir", "25:70"), ("Sadece iste", "71:10")]),
    ("seri-tevekkul", "#3a4627", "Her şeyi kontrol etmekten yorulduysan,", "bu 5 ayet senin için.",
     [("Vekil olarak O yeter", "33:3"), ("Hiç ummadığın yerden", "65:3"), ("Hastalandığında", "26:80"),
      ("Yolunu bilmiyorsan", "26:78"), ("Bırak ve güven", "26:217")]),
    ("seri-gece", "#1c2340", "Gece uyuyamayan birine", "bu 5 ayeti gönder.",
     [("Göğsün sıkışıyorsa", "15:97"), ("Gece dinlenmen için", "25:47"), ("İçin yanıyorsa", "21:69"),
      ("Kötü düşünceler gelirse", "23:97"), ("Korku da hüzün de yok", "10:62")]),
]
CSS3 = CSS2 + f"""
.top{{position:absolute;left:80px;right:80px;top:150px;text-align:center;font-size:38px;letter-spacing:3px;opacity:.9}}
.bar{{display:flex;gap:12px;margin:22px auto 0;width:560px}}
.bar i{{flex:1;height:7px;border-radius:4px;background:rgba(255,243,221,.25)}}
.bar i.on{{background:{CREAM}}}
.c{{top:300px;bottom:420px;justify-content:center;text-align:center}}
.hk{{font-size:118px;font-weight:700;line-height:1.08}}
.no{{font-size:140px;font-weight:700;color:{GOLD};line-height:1}}
.lb{{font-size:86px;font-weight:700;line-height:1.1;margin-top:8px}}
.ml{{font-size:62px;line-height:1.3;margin-top:44px}}
.ar{{font-size:58px;line-height:1.8;margin-top:36px;opacity:.85}}
.src{{border:0;padding:0;margin-top:30px}}
"""


def slaytlar(renk, h1, h2, ayetler):
    zem = (f'<div class="zem" style="background:radial-gradient(ellipse at 50% 40%,{renk} 0%,'
           f'color-mix(in srgb,{renk} 55%,#000) 100%)"></div>')
    out = [zem + f'<div class="c"><div class="hk">{e(h1)}</div><div class="hk" style="color:{GOLD};margin-top:20px">{e(h2)}</div>'
           '<div class="t" style="margin-top:70px">Kaydet, lazım olur.</div></div><div class="go">kaydır →</div>']
    for i, (lb, k) in enumerate(ayetler, 1):
        x = v.items[k]
        assert x.get("verified") is True and v.meal.get(k), k
        uz = ' style="font-size:54px"' if len(v.meal[k]) > 180 else ''
        out.append(zem + f'<div class="c"><div class="no">{i}</div><div class="lb">{e(lb)}</div>'
                   f'<div class="ml"{uz}>{e(v.meal[k])}</div><div class="ar"{uz and ' style="font-size:48px"'}>{e(x["arabic"])}</div>'
                   f'<div class="src">{e(v.ref(k))} · Meal: Elmalılı Hamdi Yazır</div></div>')
    out.append(zem + '<div class="c"><div class="hk" style="font-size:104px">Hangisi sana <span style="color:' + GOLD + '">dokundu</span>?</div>'
               '<div class="t" style="font-size:72px;margin-top:30px">Yorumda numarasını yaz.</div>'
               '<div class="hal" style="margin-top:110px;font-size:200px">HÂL</div>'
               '<div class="t" style="margin-top:30px">Her gün hâline uygun bir ayet.</div>'
               f'<div class="t" style="margin-top:12px;color:{GOLD}">App Store\'da “HÂL” diye ara</div></div>')
    return out


def render(body, png, tmp, i, n):
    bar = "".join(f'<i class="{"on" if j <= i else ""}"></i>' for j in range(1, n + 1))
    f = tmp / f"s{i}.html"
    f.write_text(f'<!doctype html><html lang="tr"><meta charset="utf-8"><style>{CSS3}</style><body>{body}'
                 f'<div class="top">{SERI}<div class="bar">{bar}</div></div><div class="gren"></div></body>', encoding="utf-8")
    subprocess.run([v.CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--virtual-time-budget=5000", f"--window-size={W},{H}", f"--screenshot={png}", f.as_uri()],
                   check=True, capture_output=True, timeout=90)


if __name__ == "__main__":
    for klasor, renk, h1, h2, ayetler in SETLER:
        out = v.ROOT / "medya" / "instagram" / klasor
        out.mkdir(parents=True, exist_ok=True)
        s = slaytlar(renk, h1, h2, ayetler)
        with tempfile.TemporaryDirectory() as d:
            for i, body in enumerate(s, 1):
                render(body, out / f"{i}.png", Path(d), i, len(s))
        subprocess.run([v.FFMPEG, "-v", "error", "-y", *sum([["-i", str(out / f"{i}.png")] for i in range(1, len(s) + 1)], []),
                        "-filter_complex", f"hstack=inputs={len(s)},scale=2400:-1", "-frames:v", "1", str(out / "kontak.png")],
                       check=True)
        print(klasor, "ok")
