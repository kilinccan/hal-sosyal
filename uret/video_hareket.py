"""video_actim.py kalıbının hareketli hâli: telefon çerçevesinde ekran görüntüsü yerine gerçek iPhone kaydı (IMG_8023.MP4).
Kaydın sesi alınmaz (ses TikTok'ta eklenir); kayıt gerçek hızda oynar, süresi yetmezse son karede bekler.
Kullanım: python -X utf8 -I video_hareket.py  (çıktı: medya/video/actim2/<ad>.mp4 ve <ad>-kontak.png)."""
import math, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import video as v  # noqa: E402
from video_actim import CSS, EK, GECIS, png  # noqa: E402

KAYIT = EK / "IMG_8023.MP4"
FPS = 30
TX, TY, TW, TH = 174, 584, 732, 1336  # telefon ekranının tuvaldeki görünen alanı (.ph içi)
SON = ('<div class="son"><div style="font-size:250px;font-weight:700;letter-spacing:10px">HÂL</div>'
       '<div style="font-size:64px;margin-top:20px">Yorumlara bugünkü hâlini yaz</div>'
       '<div style="font-size:54px;margin-top:90px;color:#E9CF94">App Store\'da “HÂL” diye ara</div>'
       '<div style="font-size:42px;margin-top:16px;opacity:.8">iPhone için</div></div>')
MASKE = (f'<div style="position:absolute;inset:0;background:#000"></div><div style="position:absolute;left:0;top:0;'
         f'width:{TW}px;height:1584px;border-radius:96px;background:#fff"></div>')


def yazi(satir1, satir2, boy=96):
    return (f'<div class="c"><div class="h" style="font-size:{boy}px;text-wrap:balance">{satir1}<br><em>{satir2}</em></div></div>'
            '<div class="ph"></div>')


def kanca(metin):
    return yazi(v.e(metin), "Açtım, bana bunu söyledi.", 96 if len(metin) < 20 else 80)


# (sahne HTML'i, sahne süresi, kayıttan (başlangıç, uzunluk) | None)
SETLER = {
    "soz": [
        (kanca("Birinin sözü çok ağırıma gitti."), 6.4, (21.6, 6.4)),  # Yûnus 10:65, Dinle dokunuşu
        (yazi("Ayet tam", "derdimdi."), 3.0, (32.1, 3.0)),  # Kaydet dokunuşu
        (yazi("Fidanım:", "“Yanındayım.”"), 2.7, (35.9, 2.7)),  # fidan balonu, Bahçem'e geçiş
        (SON, 2.5, None),
    ],
    "uyku": [
        (kanca("Gece kaygıdan uyuyamıyordum."), 6.4, (146.3, 3.2)),  # Zuhruf 43:68, Oynat dokunuşu
        (yazi("Ayet tam", "derdimdi."), 3.2, (149.0, 0.5)),
        (SON, 2.8, None),
    ],
}


def sahne(bg, maske, sure, klip, cikti):
    girdi = ["-loop", "1", "-framerate", str(FPS), "-i", str(bg)]
    suz = "[0:v]format=yuv420p[v]"
    if klip:
        girdi += ["-loop", "1", "-framerate", str(FPS), "-i", str(maske), "-ss", str(klip[0]), "-t", str(klip[1]),
                  "-i", str(KAYIT)]
        suz = (f"[2:v]fps={FPS}:start_time=0,scale={TW}:-2,crop={TW}:{TH}:0:0,tpad=stop_mode=clone:stop_duration={math.ceil(sure)},"
               f"format=rgba[k];[1:v]crop={TW}:{TH}:0:0,format=gray[m];[k][m]alphamerge[ka];"
               f"[0:v][ka]overlay={TX}:{TY},format=yuv420p[v]")
    subprocess.run([v.FFMPEG, "-v", "error", "-y", *girdi, "-filter_complex", suz, "-map", "[v]", "-an",
                    "-t", str(sure), "-r", str(FPS), "-c:v", "libx264", "-crf", "12", "-preset", "medium", str(cikti)],
                   check=True, timeout=600)


def birlestir(parcalar, sureler, cikti):
    girdi = sum([["-i", str(p)] for p in parcalar], [])
    suz, son, t = [], "0:v", sureler[0]
    for i in range(1, len(parcalar)):
        suz.append(f"[{son}][{i}:v]xfade=transition=fade:duration={GECIS}:offset={t - GECIS:.2f}[x{i}]")
        son, t = f"x{i}", t + sureler[i] - GECIS
    subprocess.run([v.FFMPEG, "-v", "error", "-y", *girdi, "-f", "lavfi", "-t", f"{t:.2f}", "-i",
                    "anullsrc=r=44100:cl=stereo", "-filter_complex", ";".join(suz), "-map", f"[{son}]",
                    "-map", f"{len(parcalar)}:a", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                    "-r", str(FPS), "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(cikti)],
                   check=True, timeout=600)
    return t


if __name__ == "__main__":
    out = v.ROOT / "medya" / "video" / "actim2"
    out.mkdir(parents=True, exist_ok=True)
    for ad, sahneler in SETLER.items():
        with tempfile.TemporaryDirectory() as d:
            maske = Path(d, "maske.png")
            png(MASKE, maske, Path(d))
            parcalar = []
            for i, (html, sure, klip) in enumerate(sahneler):
                bg, parca = Path(d, f"{ad}{i}.png"), Path(d, f"{ad}{i}.mp4")
                png(html, bg, Path(d))
                sahne(bg, maske, sure, klip, parca)
                parcalar.append(parca)
            t = birlestir(parcalar, [s[1] for s in sahneler], out / f"{ad}.mp4")
        subprocess.run([v.FFMPEG, "-v", "error", "-y", "-i", str(out / f"{ad}.mp4"), "-vf",
                        f"fps=1:round=up,scale=270:-1,tile={math.ceil(t)}x1", "-frames:v", "1",
                        str(out / f"{ad}-kontak.png")], check=True, timeout=120)
        print(ad, f"{t:.1f} sn")
