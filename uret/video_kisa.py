"""TikTok kısa video: kanca + Arapça + kelime kelime yazılan meal (telefon çerçevesi ve uygulama kapanışı yok).
Ayet ve meal uygulamanın içerik dosyalarından aynen alınır; ses TikTok'ta eklenir.
Kullanım: python -X utf8 -I video_kisa.py  (çıktı: medya/video/kisa/<ad>.mp4 ve <ad>-kontak.png)."""
import math, os, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import video as v  # noqa: E402
from slayt_soru import B64, K, W, H  # noqa: E402

FPS, KANCA_SN, KELIME_KARE, BEKLE_SN, TOPLAM_SN = 30, 1.2, 5, 2.5, 8.0
YAKINLASMA = 0.05
SETLER = [  # (ad, kanca, kanca punto, ayet anahtarı)
    ("unuttu", "Allah beni unuttu mu?", 160, "93:3"),
    ("iki-kez", "Bu cümle Kur'an'da art arda iki kez geçer.", 120, "94:5"),
    ("hatirla", "Kimse beni hatırlamıyor gibi.", 140, "2:152"),
    ("yatismiyor", "Kalbim bir türlü yatışmıyor.", 144, "13:28"),
]
GREN = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='300' height='300'%3E%3Cfilter id='n'%3E"
        "%3CfeTurbulence type='fractalNoise' baseFrequency='.8' numOctaves='2' stitchTiles='stitch'/%3E"
        "%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E"
        "%3Crect width='300' height='300' filter='url(%23n)' opacity='.07'/%3E%3C/svg%3E")

CSS = f"""
@font-face{{font-family:Fraunces9;src:url({B64(K / 'Fraunces.ttf', 'font/ttf')});font-weight:100 900}}
@font-face{{font-family:HalAmiri;src:url({B64(v.APP / 'assets/fonts/AmiriQuran-Regular.ttf', 'font/ttf')})}}
html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden}}
body{{position:relative;font-family:Fraunces9,serif;color:#F3EEE3;
background:url("{GREN}"),radial-gradient(circle at 50% 42%,#27483700,#15291F99),#1F3A2C}}
.orta{{position:absolute;left:100px;width:880px;top:200px;height:1420px;display:flex;flex-direction:column;justify-content:center}}
.kanca{{position:absolute;left:80px;top:0;width:920px;height:{H}px;display:flex;align-items:center;justify-content:center;
font-weight:650;line-height:1.12;text-align:center;text-wrap:balance}}
.ar{{font-family:HalAmiri;font-size:60px;line-height:2.1;direction:rtl;text-align:center;color:#C9A45C;margin-bottom:70px}}
.meal{{font-size:76px;line-height:1.28}}
.ref{{font-size:34px;color:#C9A45C;margin-top:56px}}
.gizli{{visibility:hidden}}
.wm{{position:absolute;left:0;width:{W}px;bottom:250px;text-align:center;font-size:36px;letter-spacing:8px;opacity:.5}}
"""


FILIGRAN = '<div class="wm">HÂL</div>'


def png(govde, hedef, olcek=1, saydam=False):
    f = hedef.with_suffix(".html")
    f.write_text(f'<!doctype html><html lang="tr"><meta charset="utf-8"><style>{CSS}{"body{background:none}" if saydam else ""}</style><body>{govde}</body></html>', encoding="utf-8")
    subprocess.run([v.CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--force-device-scale-factor={olcek}",
                    *(["--default-background-color=00000000"] if saydam else []),
                    "--virtual-time-budget=5000", f"--window-size={W},{H}", f"--screenshot={hedef}", f.as_uri()],
                   check=True, capture_output=True, timeout=90)


def ayet(anahtar, gorunen):
    x = next(i for i in v.items.values() if i["translation_key"] == anahtar)
    kelimeler = " ".join(f'<span class="{"" if i < gorunen else "gizli"}">{v.e(k)}</span>'
                         for i, k in enumerate(v.meal[anahtar].split()))
    return (f'<div class="orta"><div class="ar">{v.e(x["arabic"])}</div><div class="meal">{kelimeler}</div>'
            f'<div class="ref">— {v.e(v.ref(anahtar))} · Elmalılı Hamdi Yazır meali</div></div>')


def kanca_kareleri(kanca, punto, adet, tmp):
    """Kanca ilk kareden yavaşça yakınlaşır (2x kaynak, 4x ara ölçek: titreme olmaz); filigran sabit kalır."""
    zemin, wm = tmp / "kanca.png", tmp / "wm.png"
    png(f'<div class="kanca" style="font-size:{punto}px"><span>{v.e(kanca)}</span></div>', zemin, olcek=2)
    png(FILIGRAN, wm, saydam=True)
    suz = (f"[0:v]scale={W * 4}:{H * 4},zoompan=z='1+{YAKINLASMA}*on/{adet - 1}':x='iw/2-iw/zoom/2':"
           f"y='ih/2-ih/zoom/2':d=1:s={W}x{H}:fps={FPS}[z];[z][1:v]overlay,format=rgb24")
    subprocess.run([v.FFMPEG, "-v", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-i", str(zemin), "-i", str(wm),
                    "-filter_complex", suz, "-frames:v", str(adet), "-start_number", "0", str(tmp / "k%04d.png")],
                   check=True, timeout=300)


def uret(ad, kanca, punto, anahtar, out, tmp):
    n = len(v.meal[anahtar].split())
    bas, adim = round(KANCA_SN * FPS), KELIME_KARE
    son_kelime = bas + (n - 1) * adim
    toplam = max(round(TOPLAM_SN * FPS), son_kelime + math.ceil(BEKLE_SN * FPS))
    kanca_kareleri(kanca, punto, bas, tmp)
    durumlar = [(ayet(anahtar, i), adim) for i in range(1, n)]
    durumlar.append((ayet(anahtar, n), toplam - son_kelime))
    kare = bas
    for i, (govde, adet) in enumerate(durumlar):
        kaynak = tmp / f"d{i}.png"
        png(govde + FILIGRAN, kaynak)
        for _ in range(adet):
            os.link(kaynak, tmp / f"k{kare:04d}.png")
            kare += 1
    mp4 = out / f"{ad}.mp4"
    subprocess.run([v.FFMPEG, "-v", "error", "-y", "-framerate", str(FPS), "-i", str(tmp / "k%04d.png"),
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-c:v", "libx264", "-crf", "18",
                    "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest",
                    "-movflags", "+faststart", str(mp4)], check=True, timeout=600)
    sn = kare / FPS
    subprocess.run([v.FFMPEG, "-v", "error", "-y", "-i", str(mp4), "-vf",
                    f"fps=1:round=up,scale=270:-1,tile={math.ceil(sn)}x1", "-frames:v", "1",
                    str(out / f"{ad}-kontak.png")], check=True, timeout=120)
    bilgi = subprocess.run([v.FFPROBE, "-v", "error", "-show_entries", "format=duration,bit_rate", "-of", "csv=p=0",
                            str(mp4)], check=True, capture_output=True, text=True).stdout.strip()
    print(ad, f"{n} kelime", "süre,bit/sn:", bilgi)


if __name__ == "__main__":
    out = v.ROOT / "medya" / "video" / "kisa"
    out.mkdir(parents=True, exist_ok=True)
    for ad, kanca, punto, anahtar in SETLER:
        with tempfile.TemporaryDirectory() as d:
            uret(ad, kanca, punto, anahtar, out, Path(d))
