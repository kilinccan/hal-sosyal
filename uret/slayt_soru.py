"""TikTok "Sana bir şey soracağım." carousel'i (7 slayt, 1080x1920, fotoğraf + serif metin).
Kullanım: python -X utf8 -I slayt_soru.py  (çıktı: medya/instagram/slayt-soru/1..7.png, kontak.png).
Güvenli alan: üst 180, alt 420, sağ 140 boş. Fotoğraf/lisans: medya/instagram/slayt-soru/LISANS.md"""
import base64, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import video as v  # noqa: E402

e = v.e
OUT = v.ROOT / "medya" / "instagram" / "slayt-soru"
K = OUT / "kaynak"
W, H = 1080, 1920
B64 = lambda p, m: f"data:{m};base64," + base64.b64encode(p.read_bytes()).decode()
CREAM, GOLD = "#FFF3DD", "#F2C879"

CSS = f"""
@font-face{{font-family:Fraunces9;src:url({B64(K / 'Fraunces.ttf', 'font/ttf')});font-weight:100 900}}
@font-face{{font-family:HalAmiri;src:url({v.F('AmiriQuran-Regular.ttf')})}}
html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden;background:#1a1109}}
body{{font-family:Fraunces9,serif;color:{CREAM};position:relative}}
.bg{{position:absolute;inset:0;background-size:cover}}
.sh{{position:absolute;inset:0}}
.c{{position:absolute;left:80px;width:860px;top:250px;bottom:420px;display:flex;flex-direction:column}}
.n{{position:absolute;left:80px;top:196px;font-size:40px;letter-spacing:2px;color:{CREAM};opacity:.85}}
.n i{{display:inline-block;width:90px;border-top:3px solid {GOLD};vertical-align:middle;margin-left:14px}}
.h{{font-weight:600;line-height:1.1;text-shadow:0 3px 24px rgba(0,0,0,.5)}}
em{{font-style:italic;color:{GOLD};font-weight:500}}
.t{{font-size:68px;line-height:1.25;text-shadow:0 2px 18px rgba(0,0,0,.6)}}
.go{{position:absolute;right:140px;bottom:430px;font-size:64px;color:{GOLD}}}
.chip{{display:flex;align-items:center;gap:30px;height:112px;margin-top:24px;padding:0 34px 0 18px;border-radius:60px;
background:rgba(255,243,221,.14);border:2px solid rgba(255,243,221,.45);font-size:66px;box-sizing:border-box}}
.chip b{{width:76px;height:76px;border-radius:50%;background:{GOLD};color:#2b1b0a;font-size:48px;display:flex;align-items:center;justify-content:center;font-weight:700}}
.ar{{font-family:HalAmiri;direction:rtl;text-align:center;font-size:80px;line-height:1.9;text-shadow:0 2px 18px rgba(0,0,0,.6)}}
.src{{font-size:40px;color:{GOLD};margin-top:34px;border-top:3px solid {GOLD};padding-top:22px}}
.ph{{position:absolute;left:130px;width:820px;height:1714px;box-sizing:border-box;border:26px solid #0b0b0c;border-radius:126px;
box-shadow:0 0 0 2px #3b3b3e,0 40px 90px rgba(0,0,0,.45),0 12px 28px rgba(0,0,0,.3);overflow:hidden;background:#f6f4ef}}
.ph img{{width:768px;display:block}}
.ph .sb{{position:absolute;left:0;top:0;width:644px;height:60px;transform:scale(1.192);transform-origin:0 0}}
.ph .sb .t{{position:absolute;left:62px;top:15px;font:600 23px 'Segoe UI',Arial,sans-serif;color:#111}}
.ph .sb svg{{position:absolute}}
.ph .isl{{position:absolute;left:321px;top:14px;width:150px;height:44px;border-radius:22px;background:#000}}
.hal{{font-size:260px;font-weight:700;letter-spacing:12px;line-height:1;margin-top:30px;color:{CREAM}}}
"""


def photo(name, pos="50% 50%", flt="sepia(.55) saturate(1.1)", top=.8, mid=.4, bot=.8):
    img = B64(K / name, "image/jpeg")
    return (f'<div class="bg" style="background-image:url({img});background-position:{pos};filter:{flt}"></div>'
            f'<div class="sh" style="background:linear-gradient(to bottom,rgba(24,14,6,{top}) 0%,rgba(24,14,6,{mid}) 50%,rgba(24,14,6,{bot}) 100%)"></div>')


def plain():
    return ('<div class="bg" style="background:radial-gradient(circle at 50% 45%,#6b4524,#2a1a0c 70%)"></div>'
            '<div class="sh" style="background:linear-gradient(to bottom,rgba(24,14,6,.2),rgba(24,14,6,.5))"></div>')


SB = """<div class="sb"><div class="t">9:41</div>
<svg style="left:488px;top:19px" width="30" height="20" viewBox="0 0 30 20"><g fill="#111"><rect x="0" y="14" width="5" height="6" rx="1.2"/><rect x="8" y="10" width="5" height="10" rx="1.2"/><rect x="16" y="5" width="5" height="15" rx="1.2"/><rect x="24" y="0" width="5" height="20" rx="1.2"/></g></svg>
<svg style="left:527px;top:18px" width="28" height="21" viewBox="0 0 28 21"><g fill="none" stroke="#111" stroke-width="2.6" stroke-linecap="round"><path d="M2.5 8.2C9 2 19 2 25.5 8.2"/><path d="M6.7 12.6C11 8.6 17 8.6 21.3 12.6"/></g><circle cx="14" cy="17" r="2.6" fill="#111"/></svg>
<svg style="left:565px;top:18px" width="44" height="22" viewBox="0 0 44 22"><rect x="1" y="1" width="36" height="20" rx="6" fill="none" stroke="#111" stroke-opacity=".4" stroke-width="2"/><rect x="4" y="4" width="30" height="14" rx="3.6" fill="#111"/><rect x="39" y="7.5" width="3.5" height="7" rx="1.5" fill="#111" fill-opacity=".45"/></svg></div>"""


def phone(img, top):
    return f'<div class="ph" style="top:{top}px"><img src="{B64(K / img, "image/png")}">{SB}<div class="isl"></div></div>'


AYET = "94:5"
ARABIC, MEAL = v.items[AYET]["arabic"], v.meal[AYET]
_w = ARABIC.split(" ")
AR1, AR2 = " ".join(_w[:len(_w) // 2]), " ".join(_w[len(_w) // 2:])
M1, M2 = MEAL.split(" Evet ", 1)
M2 = "Evet " + M2
assert AR1 + " " + AR2 == ARABIC and M1 + " " + M2 == MEAL
assert v.ref(AYET) == "İnşirah 94:5-6"

SLIDES = [
    photo("pencere.jpg", "49% 50%", "sepia(.9) saturate(1.5) brightness(1.0)", .85, .5, .75)
    + '<div class="c" style="justify-content:flex-start"><div class="h" style="font-size:160px;margin-top:370px;line-height:1.05">Sana bir şey soracağım.</div>'
      f'<div class="t" style="margin-top:24px;color:{GOLD}">Dürüst cevap ver.</div></div><div class="go">kaydır →</div>',

    photo("yatak.jpg", "50% 30%", "sepia(.3)", .75, .5, .85)
    + '<div class="c"><div class="h" style="font-size:96px">Bugün <em>gerçekten</em> nasılsın?</div><div style="margin-top:20px">'
      + "".join(f'<div class="chip"><b>{i}</b>{e(t)}</div>' for i, t in enumerate(["Yorgunum", "Kaygılıyım", "Üzgünüm", "Şükrediyorum"], 1))
      + '</div><div class="t" style="margin-top:44px">Birini seç.<br>Yorumda numaranı yaz.</div></div>'
      '<div class="go" style="bottom:430px;font-size:56px">Sana bir şey söyleyeceğim →</div>',

    photo("cay.jpg", "50% 60%", "sepia(.85) saturate(1.25) brightness(.9)", .8, .6, .8)
    + f'<div class="c" style="justify-content:center"><div class="h" style="font-size:84px;margin-bottom:24px">Hangisini seçtiysen…</div>'
      f'<div class="ar">{e(AR1)}<br>{e(AR2)}</div><div class="t" style="font-size:76px;margin-top:30px">{e(M1)}</div>'
      f'<div class="t" style="font-size:76px;margin-top:30px">{e(M2)}</div>'
      '<div class="src">İnşirah, 94:5-6 · Meal: Elmalılı Hamdi Yazır</div></div>',

    plain() + '<div class="c"><div class="h" style="font-size:88px">HÂL\'de önce nasıl hissettiğini <em>seçiyorsun</em>.</div></div>'
    + phone("ekran-secim.png", 600),

    plain() + '<div class="c"><div class="h" style="font-size:88px">Sonra hâline uygun bir ayet.</div>'
      '<div class="t" style="font-size:64px;margin-top:20px">Arapçası, okunuşu, meali.<br>İstersen dinle.</div></div>'
    + phone("ekran-ayet.png", 660),

    photo("fincan.jpg", "0% 50%", "sepia(.7) saturate(1.2) brightness(.85)", .85, .45, .65)
    + '<div class="c"><div class="h" style="font-size:104px">Bir gün kaçırırsan <em>her şey sıfırlanmaz</em>.</div>'
      '<div class="t" style="margin-top:50px;color:' + GOLD + '">Kimse seni suçlamaz.</div></div>',

    photo("minare.jpg", "52% 50%", "sepia(.3) saturate(1.1)", .75, .45, .85)
    + '<div class="c"><div class="h" style="font-size:96px">Belki bugün <em>bir ayetle</em> başlarsın.</div>'
      '<div class="hal" style="margin-top:80px">HÂL</div>'
      '<div class="t" style="margin-top:50px">App Store\'da “HÂL” diye ara</div>'
      f'<div class="t" style="font-size:64px;color:{CREAM};margin-top:12px">iPhone için</div></div>',
]


def render(body, png, tmp, i):
    f = tmp / f"s{i}.html"
    f.write_text(f'<!doctype html><html lang="tr"><meta charset="utf-8"><style>{CSS}</style>'
                 f'<body>{body}<div class="n">{i}/7<i></i></div></body>', encoding="utf-8")
    subprocess.run([v.CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--virtual-time-budget=5000", f"--window-size={W},{H}", f"--screenshot={png}", f.as_uri()],
                   check=True, capture_output=True, timeout=90)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        for i, body in enumerate(SLIDES, 1):
            render(body, OUT / f"{i}.png", Path(d), i)
    subprocess.run([v.FFMPEG, "-v", "error", "-y", *sum([["-i", str(OUT / f"{i}.png")] for i in range(1, 8)], []),
                    "-filter_complex", "hstack=inputs=7,scale=2100:-1", "-frames:v", "1", str(OUT / "kontak.png")], check=True)
    print("ok")
