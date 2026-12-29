"""TikTok "Açtım, bana bunu söyledi" videosu: en iyi gönderinin (7 Ara, 7.347 izlenme, hal-1.1-muzikli.mp4) kalıbı.
0. saniyede kanca + gerçek ayet ekranı, açık zemin; 4 sahne, ~9 sn, sessiz (ses TikTok'ta eklenir).
Ekranlar Owner'ın gerçek iPhone görüntüleri/kaydı (hal-kaynaklar/ekran); ayet ve meal uygulamanın ekranından, metin eklenmez.
Kullanım: python -X utf8 -I video_actim.py  (çıktı: medya/video/actim/<ad>.mp4 ve <ad>-kontak.png)."""
import subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import video as v  # noqa: E402
from slayt_soru import B64, K, W, H  # noqa: E402

EK = Path("C:/Users/lastp/Documents/hal-kaynaklar/ekran")
MOOD = EK / "WhatsApp Image 2026-11-21 at 20.38.10 (1).jpeg"
SETLER = [  # (ad, kanca, ayet ekranı); kanca ayetin anlamından yazıldı
    ("daralmisti", "İçim daralmıştı.", EK / "WhatsApp Image 2026-11-21 at 20.38.09 (4).jpeg"),  # Nahl 16:127
    ("anlatamiyordum", "Kimseye anlatamıyordum.", EK / "WhatsApp Image 2026-11-21 at 20.38.09 (8).jpeg"),  # Yûsuf 12:86
    ("gucum", "Dayanacak gücüm kalmamıştı.", EK / "video_kare" / "bakara-2-153.png"),  # Bakara 2:153
]
INK, GOLD, BG, GREEN = "#1F3A2C", "#9A7432", "#F3EEE3", "#1F3A2C"
SURE = (3.2, 2.6, 2.4, 2.4)
GECIS = 0.4

CSS = f"""
@font-face{{font-family:Fraunces9;src:url({B64(K / 'Fraunces.ttf', 'font/ttf')});font-weight:100 900}}
html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden;background:{BG}}}
body{{font-family:Fraunces9,serif;color:{INK};position:relative}}
.c{{position:absolute;left:90px;width:900px;top:190px}}
.h{{font-size:96px;font-weight:600;line-height:1.08;letter-spacing:-1px}}
em{{font-style:italic;color:{GOLD};font-weight:500}}
.ph{{position:absolute;left:150px;top:560px;width:780px;height:1690px;box-sizing:border-box;border:24px solid #121212;
border-radius:120px;overflow:hidden;background:#f6f4ef;box-shadow:0 40px 90px rgba(31,58,44,.28),0 10px 26px rgba(0,0,0,.18)}}
.ph img{{width:732px;display:block}}
.son{{position:absolute;inset:0;background:{GREEN};color:#F3EEE3;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}}
"""


def tel(img):
    return f'<div class="ph"><img src="{B64(img, "image/png" if img.suffix == ".png" else "image/jpeg")}"></div>'


def sahneler(kanca, ayet):
    return [
        f'<div class="c"><div class="h" style="font-size:{96 if len(kanca) < 20 else 80}px">{v.e(kanca)}<br>'
        '<em>Açtım, bana bunu söyledi.</em></div></div>' + tel(ayet),
        '<div class="c"><div class="h">Ayet tam<br><em>derdimdi.</em></div></div>' + tel(ayet),
        '<div class="c"><div class="h">Sen bugün<br><em>nasılsın?</em></div></div>' + tel(MOOD),
        '<div class="son"><div style="font-size:250px;font-weight:700;letter-spacing:10px">HÂL</div>'
        '<div style="font-size:76px;margin-top:20px">Her gün bir dakika.</div>'
        '<div style="font-size:54px;margin-top:90px;color:#E9CF94">App Store\'da “HÂL” diye ara</div>'
        '<div style="font-size:42px;margin-top:16px;opacity:.8">iPhone için</div></div>',
    ]


def png(body, hedef, tmp):
    f = tmp / (hedef.stem + ".html")
    f.write_text(f'<!doctype html><html lang="tr"><meta charset="utf-8"><style>{CSS}</style><body>{body}</body>',
                 encoding="utf-8")
    subprocess.run([v.CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--virtual-time-budget=5000", f"--window-size={W},{H}", f"--screenshot={hedef}", f.as_uri()],
                   check=True, capture_output=True, timeout=90)


def video(kareler, cikti):
    """Her sahne hafif yakınlaşır (2x ölçekten zoompan: titreme olmaz), sahneler arası yumuşak geçiş."""
    girdi, suz, fps = [], [], 30
    for i, (kare, d) in enumerate(zip(kareler, SURE)):
        n = int(d * fps)
        girdi += ["-loop", "1", "-framerate", str(fps), "-t", str(d), "-i", str(kare)]
        suz.append(f"[{i}:v]scale={W * 2}:{H * 2},zoompan=z='1+0.035*on/{n}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2'"
                   f":d=1:s={W}x{H}:fps={fps},setsar=1,format=yuv420p[s{i}]")
    son, t = "s0", SURE[0]
    for i in range(1, len(kareler)):
        suz.append(f"[{son}][s{i}]xfade=transition=fade:duration={GECIS}:offset={t - GECIS:.2f}[x{i}]")
        son, t = f"x{i}", t + SURE[i] - GECIS
    subprocess.run([v.FFMPEG, "-v", "error", "-y", *girdi, "-f", "lavfi", "-t", f"{t:.2f}", "-i", "anullsrc=r=44100:cl=stereo",
                    "-filter_complex", ";".join(suz), "-map", f"[{son}]", "-map", f"{len(kareler)}:a",
                    "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-r", str(fps), "-c:a", "aac", "-b:a", "128k",
                    "-shortest", "-movflags", "+faststart", str(cikti)], check=True)


if __name__ == "__main__":
    out = v.ROOT / "medya" / "video" / "actim"
    out.mkdir(parents=True, exist_ok=True)
    for ad, kanca, ayet in SETLER:
        with tempfile.TemporaryDirectory() as d:
            kareler = [Path(d, f"{ad}{i}.png") for i in range(4)]
            for body, kare in zip(sahneler(kanca, ayet), kareler):
                png(body, kare, Path(d))
            video(kareler, out / f"{ad}.mp4")
            subprocess.run([v.FFMPEG, "-v", "error", "-y", *sum([["-i", str(k)] for k in kareler], []), "-filter_complex",
                            "hstack=inputs=4,scale=1800:-1", "-frames:v", "1", str(out / f"{ad}-kontak.png")], check=True)
        print(ad, "ok")
