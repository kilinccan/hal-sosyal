"""Günlük App Store, Apple Ads ve TikTok metrikleri. Kullanım: VERI_KOKU=veri METRIK_KOKU=cikti python -X utf8 -I magaza.py
Girdi: VERI_KOKU/reklam/son.txt ve METRIK_KOKU/onceki/<dün>.json (magaza_kaydet.py getir). Çıktı: METRIK_KOKU/magaza/son.txt ve magaza/YYYY-MM-DD.json.
Ticari veri: çıktı yalnız private repoya gider (magaza_kaydet.py), loga rakam yazılmaz.
Secret'ı olmayan kaynak "atlandı" notuyla geçilir; hata veren kaynak "HATA" notu yazar ve çıkış kodu 1 olur."""
import base64, csv, gzip, http.client, io, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
import zlib
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

VERI = Path(os.environ.get("VERI_KOKU") or Path(__file__).resolve().parent)
CIKTI = Path(os.environ.get("METRIK_KOKU") or VERI)
APP_ID = "6837715909"
ASC = "https://api.appstoreconnect.apple.com/v1"
ADS = "https://api.ads.apple.com/v1"  # Platform API; Campaign Management API v5 26.01.2027'de kapanıyor
TOKEN_URL = "https://appleid.apple.com/auth/oauth2/token"
GUN = 14
TIKTOK = "https://open.tiktokapis.com/v2"
TR = timezone(timedelta(hours=3))

ILK_TIPLER = {"1", "1F", "1T", "F1"}
YENIDEN_TIPLER = {"3", "3F", "3T", "F3"}


class Hata(Exception):
    pass


# Bir kaynağın bozuk yanıtı diğer kaynakları ve son.txt'yi durdurmamalı
KAYNAK_HATALARI = (Hata, KeyError, ValueError, TypeError, AttributeError, IndexError)


def temizle(metin):
    metin = re.sub(r"eyJ[A-Za-z0-9_.-]+", "***", str(metin))
    metin = re.sub(r"(Bearer\s+|client_secret=)\S+", r"\1***", metin)
    metin = re.sub(r"\b(act|rft)\.[^\s\"',]+", "***", metin)
    return " ".join(metin.split())[:300]


# --- JWT (ES256, openssl ile; ek paket yok) ---

def b64(veri):
    return base64.urlsafe_b64encode(veri).rstrip(b"=").decode()


def der_ham(der):
    """openssl'in DER ECDSA imzasını JWS'nin istediği 64 baytlık r||s biçimine çevirir."""
    i, parcalar = 2, []
    for _ in range(2):
        n = der[i + 1]
        parcalar.append(der[i + 2:i + 2 + n].lstrip(b"\0").rjust(32, b"\0"))
        i += 2 + n
    return b"".join(parcalar)


def jwt_es256(baslik, govde, pem):
    veri = ".".join(b64(json.dumps(x, separators=(",", ":")).encode()) for x in (baslik, govde))
    fd, yol = tempfile.mkstemp(suffix=".pem")  # 0600
    try:
        with os.fdopen(fd, "w") as f:
            f.write(pem.strip() + "\n")
        s = subprocess.run(["openssl", "dgst", "-sha256", "-sign", yol], input=veri.encode(), capture_output=True)
    finally:
        os.unlink(yol)
    if s.returncode:
        raise Hata("JWT imzalanamadı: özel anahtar geçersiz")
    return f"{veri}.{b64(der_ham(s.stdout))}"


def asc_jwt(kid, issuer, pem):
    simdi = int(time.time())
    return jwt_es256({"alg": "ES256", "kid": kid, "typ": "JWT"},
                     {"iss": issuer, "iat": simdi, "exp": simdi + 1200, "aud": "appstoreconnect-v1"}, pem)


def ads_client_secret(client_id, team_id, kid, pem):
    simdi = int(time.time())
    return jwt_es256({"alg": "ES256", "kid": kid},
                     {"iss": team_id, "sub": client_id, "aud": "https://appleid.apple.com",
                      "iat": simdi, "exp": simdi + 3600}, pem)


# --- HTTP ---

def ac(istek_, ne):
    try:
        with urllib.request.urlopen(istek_, timeout=60) as y:
            return y.read()
    except urllib.error.HTTPError as ex:
        try:
            govde = json.loads(ex.read(65536))
            hatalar = govde.get("errors") or [govde.get("error")]
            ilk = hatalar[0]
            mesaj = ilk if isinstance(ilk, str) else " ".join(str(ilk.get(k, "")) for k in ("code", "detail", "message"))
        except (ValueError, AttributeError, IndexError, TypeError, OSError, http.client.HTTPException):
            mesaj = "gövde okunamadı"
        hata = Hata(temizle(f"HTTP {ex.code} {ne}: {mesaj}"))
        hata.kod = ex.code
        raise hata from None
    except (OSError, http.client.HTTPException) as ex:  # URLError, TimeoutError ve IncompleteRead dahil
        raise Hata(temizle(f"{ne}: {getattr(ex, 'reason', None) or type(ex).__name__}")) from None


def api(url, token, govde=None, basliklar=None):
    """govde verilirse JSON POST, yoksa GET; token yalnız Authorization başlığında."""
    h = dict(basliklar or {})
    veri = None
    if govde is not None:
        veri, h["Content-Type"] = json.dumps(govde).encode(), "application/json"
    r = urllib.request.Request(url, data=veri, headers=h)
    r.add_unredirected_header("Authorization", f"Bearer {token}")  # yönlendirmede taşınmaz
    return ac(r, urllib.parse.urlsplit(url).path)


def asc_liste(yol, token):
    url, veri = f"{ASC}/{yol}", []
    while url:
        if not url.startswith(ASC + "/"):
            raise Hata("sayfalama adresi App Store Connect dışında")
        y = json.loads(api(url, token))
        veri += y["data"]
        url = y.get("links", {}).get("next")
    return veri


def tsv(veri):
    if veri[:2] == b"\x1f\x8b":
        try:
            veri = gzip.decompress(veri)
        except (OSError, EOFError, zlib.error):
            raise Hata("bozuk gzip yanıtı") from None
    return list(csv.DictReader(io.StringIO(veri.decode("utf-8-sig")), delimiter="\t", quoting=csv.QUOTE_NONE))


def sayi(metin):
    return float(metin or 0)


# --- Sales and Trends ---

def satis_raporu(token, satici, tur, surum, gun):
    """Satırlar; o gün satış yoksa [], rapor henüz hazır değilse None."""
    q = urllib.parse.urlencode({"filter[frequency]": "DAILY", "filter[reportType]": tur, "filter[reportSubType]": "SUMMARY",
                                "filter[vendorNumber]": satici, "filter[reportDate]": gun, "filter[version]": surum})
    try:
        return tsv(api(f"{ASC}/salesReports?{q}", token, basliklar={"Accept": "application/a-gzip"}))
    except Hata as ex:
        if getattr(ex, "kod", None) != 404:
            raise
        return [] if "no sales" in str(ex).lower() else None  # [Varsayım] Apple'ın 404 metni


def satis_ozeti(satirlar, sku):
    o = {"ilk": 0, "yeniden": 0, "iap": 0, "gelir": {}}
    for s in satirlar:
        tip = s["Product Type Identifier"].strip()
        uygulama = s["Apple Identifier"].strip() == APP_ID
        iap = tip.startswith(("IA", "FI")) and (sku is None or s["Parent Identifier"].strip() == sku)
        if not (uygulama or iap):
            continue
        adet = int(sayi(s["Units"]))
        if iap:
            o["iap"] += adet
        elif tip in ILK_TIPLER:
            o["ilk"] += adet
        elif tip in YENIDEN_TIPLER:
            o["yeniden"] += adet
        tutar = adet * sayi(s["Developer Proceeds"])
        if tutar:
            pb = s["Currency of Proceeds"].strip()
            o["gelir"][pb] = round(o["gelir"].get(pb, 0) + tutar, 2)
    return o


def abonelik_ozeti(satirlar):
    o = {"deneme": 0, "ucretli": 0, "iptal": 0, "olaylar": {}}
    for s in satirlar:
        if s["App Apple ID"].strip() != APP_ID:
            continue
        olay, adet = s["Event"].strip(), int(sayi(s["Quantity"]))
        o["olaylar"][olay] = o["olaylar"].get(olay, 0) + adet
        k = olay.lower()
        if k.startswith("start introductory"):
            teklif = s.get("Subscription Offer Type", "").strip().lower()
            if teklif in ("", "free trial"):
                o["deneme"] += adet
        elif k.startswith("paid subscription from introductory") or k == "subscribe":
            o["ucretli"] += adet
        elif k in ("cancel", "canceled from billing retry"):
            o["iptal"] += adet
    return o


def satis_topla(token, satici, gunler, notlar):
    try:
        sku = json.loads(api(f"{ASC}/apps/{APP_ID}?fields%5Bapps%5D=sku", token))["data"]["attributes"]["sku"]
    except KAYNAK_HATALARI as ex:
        sku = None
        notlar.append(f"uygulama SKU okunamadı, IAP satırları süzülmedi: {ex}")
    for ad, tur, surum, ozet in (("satış", "SALES", "1_1", lambda r: satis_ozeti(r, sku)),
                                 ("abonelik", "SUBSCRIPTION_EVENT", "1_3", abonelik_ozeti)):
        try:
            for gun, kayit in gunler.items():
                satirlar = satis_raporu(token, satici, tur, surum, gun)
                if satirlar is not None:
                    kayit.update(ozet(satirlar))
        except KAYNAK_HATALARI as ex:
            notlar.append(f"HATA {ad} raporu: {temizle(ex if isinstance(ex, Hata) else repr(ex))}")


# --- Analytics Reports ---

def analytics_satirlari(token, rapor_id, ilk_gun):
    """Tarih -> satırlar. Bir tarih için en yeni processingDate'li instance öncekinin yerine geçer."""
    ornekler = asc_liste(f"analyticsReports/{rapor_id}/instances?filter%5Bgranularity%5D=DAILY&limit=200", token)
    gunler = {}
    for o in sorted(ornekler, key=lambda o: o["attributes"]["processingDate"]):
        if o["attributes"]["processingDate"] < ilk_gun:
            continue
        yeni = {}
        for parca in asc_liste(f"analyticsReportInstances/{o['id']}/segments", token):
            url = parca["attributes"]["url"]
            if not url.startswith("https://"):
                raise Hata("segment adresi https değil")
            # İmzalı indirme adresi: Authorization gönderilmez
            for s in tsv(ac(urllib.request.Request(url), "analytics segment")):
                if s["App Apple Identifier"] == APP_ID:
                    yeni.setdefault(s["Date"], []).append(s)
        gunler.update(yeni)
    return gunler


def kaynak_ekle(kayit, kaynak, alan, adet):
    k = kayit.setdefault("kaynak", {}).setdefault(kaynak, {})
    k[alan] = k.get(alan, 0) + adet


def kesif_isle(gunler, veri):
    for gun, satirlar in veri.items():
        if gun not in gunler:
            continue
        kayit = gunler[gun]
        kayit["gosterim"] = kayit["sayfa"] = 0
        for s in satirlar:
            if s["Event"] == "Impression":
                alan = "gosterim"
            elif s["Event"] == "Page view" and s["Page Type"] == "Product page":
                alan = "sayfa"
            else:
                continue
            adet = int(sayi(s["Counts"]))
            kayit[alan] += adet
            kaynak_ekle(kayit, s["Source Type"], alan, adet)


def indirme_isle(gunler, veri):
    for gun, satirlar in veri.items():
        if gun not in gunler:
            continue
        for s in satirlar:
            if s["Download Type"].lower() == "first-time download":
                kaynak_ekle(gunler[gun], s["Source Type"], "ilk", int(sayi(s["Counts"])))


def analytics_topla(token, gunler, notlar):
    try:
        istekler = [i for i in asc_liste(f"apps/{APP_ID}/analyticsReportRequests?filter%5BaccessType%5D=ONGOING", token)
                    if not i["attributes"].get("stoppedDueToInactivity")]
        if not istekler:
            notlar.append("atlandı analytics: etkin ONGOING request yok (magaza_istek.py bir kez çalıştırılmalı)")
            return
        raporlar = asc_liste(f"analyticsReportRequests/{istekler[0]['id']}/reports?limit=200", token)
        for parca, isle in (("discovery and engagement", kesif_isle), ("downloads standard", indirme_isle)):
            uyan = [r["id"] for r in raporlar
                    if parca in r["attributes"]["name"].lower() and "standard" in r["attributes"]["name"].lower()]
            if raporlar and not uyan:
                adlar = ", ".join(sorted(r["attributes"]["name"] for r in raporlar))
                notlar.append(f"UYARI: analytics rapor adı eşleşmedi: {adlar}")
                continue
            veri = analytics_satirlari(token, uyan[0], min(gunler)) if uyan else {}
            if not veri:
                notlar.append(f"analytics '{parca}': henüz veri yok (ilk rapor 1-2 gün sürer)")
            isle(gunler, veri)
    except KAYNAK_HATALARI as ex:
        notlar.append(f"HATA analytics: {temizle(ex if isinstance(ex, Hata) else repr(ex))}")


# --- Apple Ads ---

def ads_token(client_id, team_id, kid, pem):
    govde = urllib.parse.urlencode({"grant_type": "client_credentials", "scope": "searchadsorg", "client_id": client_id,
                                    "client_secret": ads_client_secret(client_id, team_id, kid, pem)}).encode()
    r = urllib.request.Request(TOKEN_URL, data=govde, headers={"Content-Type": "application/x-www-form-urlencoded"})
    return json.loads(ac(r, "Apple Ads token"))["access_token"]


def ads_hesap(token, org_id):
    """Platform API orgId değil adAccountId ister; ASA_ORG_ID'ye bağlı hesabı bulur."""
    for a in json.loads(api(f"{ADS}/acls", token))["result"]["acls"]:
        h = a["adAccount"]
        if org_id in (str(h.get("orgId")), str(h["id"])):
            return str(h["id"])
    raise Hata("ASA_ORG_ID ile eşleşen reklam hesabı yok")


def ads_rapor(token, hesap, tur, bas, son, filtreler=()):
    satirlar = []
    while True:
        govde = {"timeRange": {"start": bas, "end": son, "timeZone": "ORTZ", "granularity": "DAILY"},
                 "filters": list(filtreler), "pagination": {"offset": len(satirlar), "pageSize": 1000}}
        y = json.loads(api(f"{ADS}/reports/apps/{tur}/query", token, govde, {"X-AP-Context": f"adAccountId={hesap}"}))
        yeni = (y.get("result") or {}).get("rows") or []
        satirlar += yeni
        toplam = (y.get("pagination") or {}).get("totalCount")
        if not yeni or (toplam is not None and len(satirlar) >= toplam):
            return satirlar


def metrik(m):
    return {"harcama": sayi((m.get("localSpend") or {}).get("amount")), "gosterim": m.get("impressions", 0),
            "dokunma": m.get("taps", 0), "indirme": m.get("tapInstalls", 0)}


def topla_metrik(hedef, m):
    for k, v in m.items():
        hedef[k] = round(hedef.get(k, 0) + v, 2)


def ads_topla(ortam, gunler, bugun, notlar):
    adlar = ("ASA_CLIENT_ID", "ASA_TEAM_ID", "ASA_KEY_ID", "ASA_PRIVATE_KEY", "ASA_ORG_ID")
    eksik = [a for a in adlar if not ortam.get(a)]
    if eksik:
        notlar.append(f"atlandı Apple Ads: secret yok ({', '.join(eksik)})")
        return None
    try:
        token = ads_token(*(ortam[a] for a in adlar[:4]))
        hesap = ads_hesap(token, ortam["ASA_ORG_ID"])
        dun = bugun - timedelta(days=1)
        ay_basi = bugun.replace(day=1).isoformat()  # Meta'nın "bu ay"ı ile aynı ay
        bas, son = min(ay_basi, min(gunler)), dun.isoformat()
        ads = {"para_birimi": None, "ay_harcama": 0.0, "kampanyalar": {}, "anahtar_kelimeler": {}}
        gunluk = {}  # verisi gelmeyen gün "-" kalır
        for k in ads_rapor(token, hesap, "campaigns", bas, son):
            meta = k["metadata"]
            for g in k.get("granularMetrics") or []:
                m = metrik(g)
                ads["para_birimi"] = (g.get("localSpend") or {}).get("currency") or ads["para_birimi"]
                if g["date"] >= ay_basi:
                    ads["ay_harcama"] = round(ads["ay_harcama"] + m["harcama"], 2)
                if g["date"] in gunler:
                    topla_metrik(gunluk.setdefault(g["date"], {}), m)
                    topla_metrik(ads["kampanyalar"].setdefault(meta["name"], {}), m)
            filtre = [{"field": "campaignId", "operator": "EQUALS", "value": str(meta["id"])}]
            for a in ads_rapor(token, hesap, "keywords", min(gunler), son, filtre):
                ad = f"{a['metadata']['text']} [{a['metadata']['matchType']}] / {meta['name']}"
                for g in a.get("granularMetrics") or []:
                    if g["date"] in gunler:
                        topla_metrik(ads["anahtar_kelimeler"].setdefault(ad, {}), metrik(g))
        for g, m in gunluk.items():
            gunler[g]["ads"] = m
        return ads
    except KAYNAK_HATALARI as ex:
        notlar.append(f"HATA Apple Ads: {temizle(ex if isinstance(ex, Hata) else repr(ex))}")
        return None


# --- TikTok ---

TIKTOK_DONUS = "https://kilinccan.github.io/hal/gizlilik/"  # developers.tiktok.com'daki redirect URI
TIKTOK_DOSYA = "tiktok.enc"


def tiktok_sifre(metin, anahtar, coz=False):
    """TikTok her yenilemede yeni refresh token verip eskisini iptal eder: yenisi hal-metrik'e
    şifreli yazılır (AES-256, parola client secret; openssl, ek paket yok)."""
    komut = ["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-a", "-A", "-pass", "env:TT_SIFRE"]
    r = subprocess.run(komut + (["-d"] if coz else []), input=(metin.strip() + "\n").encode(), capture_output=True,
                       env={**os.environ, "TT_SIFRE": anahtar})
    if r.returncode or not r.stdout.strip():
        raise Hata(f"TikTok token dosyası {'çözülemedi' if coz else 'şifrelenemedi'}")
    return r.stdout.decode().strip()


def tiktok_kodu(ortam):
    """Yeni izin kodu: workflow_dispatch girdisi tiktok_kod (olay dosyasından okunur, env'e konmaz: public logda
    görünmez) ya da TIKTOK_KOD. Yönlenilen adresin tamamı ya da yalnız code değeri olabilir."""
    girdi = ortam.get("TIKTOK_KOD") or ""
    if not girdi and ortam.get("GITHUB_EVENT_PATH"):
        try:
            olay = json.loads(Path(ortam["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
            girdi = (olay.get("inputs") or {}).get("tiktok_kod") or ""
        except (OSError, ValueError, AttributeError):
            girdi = ""
    girdi = girdi.strip()
    if "code=" in girdi:
        return urllib.parse.parse_qs(urllib.parse.urlsplit(girdi).query).get("code", [""])[0]
    return urllib.parse.unquote(girdi)


def tiktok_token(client_key, client_secret, izin):
    govde = urllib.parse.urlencode({"client_key": client_key, "client_secret": client_secret, **izin}).encode()
    r = urllib.request.Request(f"{TIKTOK}/oauth/token/", data=govde,
                               headers={"Content-Type": "application/x-www-form-urlencoded"})
    y = json.loads(ac(r, "TikTok token"))
    if "access_token" not in y:  # OAuth hatası HTTP 200 ile de gelebilir
        raise Hata(temizle(f"TikTok token: {y.get('error')} {y.get('error_description', '')}"))
    return y


def tiktok_api(yol, token, govde=None):
    y = json.loads(api(f"{TIKTOK}/{yol}", token, govde))
    hata = y.get("error") or {}
    if hata.get("code", "ok") != "ok":
        raise Hata(temizle(f"TikTok {hata['code']}: {hata.get('message', '')}"))
    return y["data"]


def tiktok_videolar(token):
    videolar, govde = [], {"max_count": 20}
    for _ in range(100):
        d = tiktok_api("video/list/?fields=id,title,create_time,view_count,like_count,share_count,comment_count",
                       token, govde)
        videolar += d.get("videos") or []
        if not d.get("has_more"):
            return sorted(videolar, key=lambda v: -v["create_time"])
        govde = {"max_count": 20, "cursor": d["cursor"]}
    raise Hata("TikTok video listesi 100 sayfada bitmedi")


def tiktok_topla(ortam, bugun, notlar, cikti_koku):
    """Token kaynağı sırası: TIKTOK_KOD (yeni izin) > dünkü tiktok.enc > TIKTOK_REFRESH_TOKEN secret'ı."""
    eksik = [a for a in ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET") if not ortam.get(a)]
    dosya, kod = cikti_koku / "onceki" / TIKTOK_DOSYA, tiktok_kodu(ortam)
    if not eksik and not (kod or dosya.is_file() or ortam.get("TIKTOK_REFRESH_TOKEN")):
        eksik = ["TIKTOK_REFRESH_TOKEN"]
    if eksik:
        notlar.append(f"atlandı TikTok: secret yok ({', '.join(eksik)})")
        return None
    anahtar, sir = ortam["TIKTOK_CLIENT_KEY"], ortam["TIKTOK_CLIENT_SECRET"]
    try:
        if kod:
            izin = {"grant_type": "authorization_code", "code": kod,
                    "redirect_uri": TIKTOK_DONUS}
        else:
            yenile = tiktok_sifre(dosya.read_text(encoding="ascii"), sir, coz=True) if dosya.is_file() \
                else ortam["TIKTOK_REFRESH_TOKEN"]
            izin = {"grant_type": "refresh_token", "refresh_token": yenile}
        t = tiktok_token(anahtar, sir, izin)
        if t.get("refresh_token"):  # API çağrıları düşse de yeni token kaybolmasın
            (cikti_koku / "magaza").mkdir(parents=True, exist_ok=True)
            (cikti_koku / "magaza" / TIKTOK_DOSYA).write_text(tiktok_sifre(t["refresh_token"], sir) + "\n",
                                                              encoding="ascii")
        token, omur = t["access_token"], t.get("refresh_expires_in")
        hesap = tiktok_api("user/info/?fields=display_name,follower_count,likes_count,video_count", token)["user"]
        return {"hesap": hesap, "videolar": tiktok_videolar(token),
                "refresh_bitis": (bugun + timedelta(seconds=omur)).isoformat() if omur else None}
    except KAYNAK_HATALARI as ex:
        notlar.append(f"HATA TikTok: {temizle(ex if isinstance(ex, Hata) else repr(ex))}")
        return None


def onceki_tiktok(yol, notlar):
    try:
        return json.loads(yol.read_text(encoding="utf-8")).get("tiktok")
    except FileNotFoundError:
        return None
    except (OSError, ValueError, AttributeError) as ex:
        notlar.append(f"HATA dünkü veri okunamadı: {type(ex).__name__}")
        return None


def tiktok_metni(tiktok, onceki, bugun):
    def gun(v):
        return datetime.fromtimestamp(v["create_time"], TR).date()

    hesap, eski, videolar = tiktok["hesap"], (onceki or {}).get("hesap", {}), tiktok["videolar"]
    s = [f"TikTok: {hesap.get('display_name', '-')}"]
    if videolar:
        fark = (bugun - gun(videolar[0])).days
        s.append(f"{'UYARI: ' if fark > 3 else ''}son paylaşımdan bu yana {fark} gün")
    else:
        s.append("UYARI: hiç video yok")
    for ad, alan in (("takipçi", "follower_count"), ("toplam beğeni", "likes_count")):
        x, y = hesap.get(alan), eski.get(alan)
        s.append(f"{ad}: {yaz(x)} (dünden fark: {yaz(None if x is None or y is None else x - y, '+')})")
    s += ["", "tarih | izlenme | beğeni | paylaşım | yorum | beğeni/izlenme % | başlık"]
    for v in videolar[:15]:
        izlenme, begeni = v.get("view_count"), v.get("like_count")
        yuzde = 100 * begeni / izlenme if izlenme and begeni is not None else None
        baslik = " ".join((v.get("title") or "").split()).replace("|", "/")[:40]
        s.append(" | ".join([gun(v).isoformat()] + [yaz(x) for x in (
            izlenme, begeni, v.get("share_count"), v.get("comment_count"), yuzde)] + [baslik]))
    if tiktok["refresh_bitis"]:
        s += ["", f"TikTok refresh token bitişi: {tiktok['refresh_bitis']}"]
    return s


# --- Çıktı ---

SUTUNLAR = ("gösterim", "sayfa", "dönüşüm%", "ilk ind.", "yeniden", "deneme", "ücretli", "iptal",
            "ASA harcama", "ASA ind.", "ASA CPI")


def degerler(k):
    a = k.get("ads") or {}
    return [k.get("gosterim"), k.get("sayfa"), None, k.get("ilk"), k.get("yeniden"), k.get("deneme"), k.get("ucretli"),
            k.get("iptal"), a.get("harcama"), a.get("indirme"), None]


def oran(kayitlar, pay, payda, carpan):
    """Yalnız iki değeri de bilinen günlerden toplam/toplam."""
    cift = [(pay(k), payda(k)) for k in kayitlar]
    cift = [(a, b) for a, b in cift if a is not None and b is not None]
    bolen = sum(b for _, b in cift)
    return carpan * sum(a for a, _ in cift) / bolen if bolen else None


def gun_sayisi(kayitlar):
    """Her sütunun ortalamasına giren gün sayısı; oranlarda iki değeri de bilinen günler."""
    sayilar = [sum(x is not None for x in sutun) for sutun in zip(*(degerler(k) for k in kayitlar))]
    sayilar[2] = sum(k.get("ilk") is not None and k.get("gosterim") is not None for k in kayitlar)
    sayilar[10] = sum((k.get("ads") or {}).get("harcama") is not None and (k.get("ads") or {}).get("indirme") is not None
                      for k in kayitlar)
    return sayilar


def satir(kayitlar):
    """Günlerin ortalaması (tek gün verilirse o gün); oranlar toplamlardan."""
    sonuc = []
    for sutun in zip(*(degerler(k) for k in kayitlar)):
        dolu = [x for x in sutun if x is not None]
        sonuc.append(sum(dolu) / len(dolu) if dolu else None)
    sonuc[2] = oran(kayitlar, lambda k: k.get("ilk"), lambda k: k.get("gosterim"), 100)
    sonuc[10] = oran(kayitlar, lambda k: (k.get("ads") or {}).get("harcama"),
                     lambda k: (k.get("ads") or {}).get("indirme"), 1)
    return sonuc


def yaz(x, isaret=""):
    if x is None:
        return "-"
    return format(x, isaret + (".0f" if float(x).is_integer() else ".2f"))


def meta_harcama(yol):
    try:
        m = re.search(r"^hesap bu ay harcama ([\d.]+)", yol.read_text(encoding="utf-8"), re.M)
    except FileNotFoundError:
        return None
    return float(m.group(1)) if m else None


def son_metni(gunler, ads, meta, notlar, bugun, tiktok=None, onceki=None):
    tarihler = sorted(gunler)
    simdi, once = [gunler[g] for g in tarihler[-7:]], [gunler[g] for g in tarihler[-14:-7]]
    s = [f"HÂL mağaza metrikleri, {bugun.isoformat()} ('-' = veri yok; dönüşüm = ilk indirme / gösterim)", "",
         " | ".join(("tarih",) + SUTUNLAR)]
    s += [" | ".join([g] + [yaz(x) for x in satir([gunler[g]])]) for g in tarihler]
    a, b = satir(simdi), satir(once)
    def ortalama(ad, degerleri, kayitlar):
        return " | ".join([ad] + [f"{yaz(x)} ({n} gün)" for x, n in zip(degerleri, gun_sayisi(kayitlar))])

    s += ["", ortalama("son 7 gün ort.", a, simdi), ortalama("önceki 7 gün ort.", b, once),
          " | ".join(["fark"] + [yaz(None if x is None or y is None else round(x - y, 2), "+") for x, y in zip(a, b)])]

    gelir, kaynak = {}, {}
    for k in simdi:
        for pb, t in k.get("gelir", {}).items():
            gelir[pb] = gelir.get(pb, 0) + t
        for ad, v in k.get("kaynak", {}).items():
            topla_metrik(kaynak.setdefault(ad, {}), v)
    iap = [k["iap"] for k in simdi if "iap" in k]
    s += ["", f"son 7 gün IAP/abonelik birimi: {sum(iap) if iap else '-'}; gelir (geliştirici payı): "
          + (", ".join(f"{t:.2f} {pb}" for pb, t in sorted(gelir.items())) or "-")]
    if kaynak:
        s += ["", "son 7 gün kaynak | gösterim | sayfa | ilk ind."]
        s += [f"{ad} | {v.get('gosterim', 0)} | {v.get('sayfa', 0)} | {v.get('ilk', 0)}" for ad, v in sorted(kaynak.items())]
    if ads:
        for baslik, grup in (("kampanya", ads["kampanyalar"]), ("anahtar kelime", ads["anahtar_kelimeler"])):
            s += ["", f"Apple Ads son {GUN} gün, {baslik} | harcama | gösterim | dokunma | indirme"]
            s += [f"{ad} | {m['harcama']:.2f} | {m['gosterim']} | {m['dokunma']} | {m['indirme']}"
                  for ad, m in sorted(grup.items(), key=lambda x: -x[1]["harcama"])[:15]]

    ads_tl = ads["ay_harcama"] if ads and ads["para_birimi"] in ("TRY", None) else None
    ads_yazi = f"{ads['ay_harcama']:.2f} {ads['para_birimi'] or 'TRY'}" if ads else "bilinmiyor"
    toplam = f"{meta + ads_tl:.2f} TL" if meta is not None and ads_tl is not None else "hesaplanamadı"
    s += ["", f"toplam reklam harcaması (bu ay): {toplam} (Meta {'bilinmiyor' if meta is None else f'{meta:.2f} TL'}, "
          f"Apple Ads {ads_yazi})"]
    if tiktok:
        s += [""] + tiktok_metni(tiktok, onceki, bugun)
    if notlar:
        s += ["", "notlar:"] + [f"- {n}" for n in notlar]
    return "\n".join(s) + "\n"


def calistir(ortam, veri_koku, cikti_koku, bugun):
    gunler = {(bugun - timedelta(days=i)).isoformat(): {} for i in range(GUN, 0, -1)}
    notlar = []
    eksik = [a for a in ("ASC_KEY_ID", "ASC_ISSUER_ID", "ASC_KEY_P8") if not ortam.get(a)]
    if eksik:
        notlar.append(f"atlandı App Store Connect: secret yok ({', '.join(eksik)})")
    else:
        try:
            token = asc_jwt(ortam["ASC_KEY_ID"], ortam["ASC_ISSUER_ID"], ortam["ASC_KEY_P8"])
        except Hata as ex:
            notlar.append(f"HATA App Store Connect: {ex}")
        else:
            if ortam.get("ASC_VENDOR_NUMBER"):
                satis_topla(token, ortam["ASC_VENDOR_NUMBER"], gunler, notlar)
            else:
                notlar.append("atlandı satış/abonelik: ASC_VENDOR_NUMBER yok")
            analytics_topla(token, gunler, notlar)
    ads = ads_topla(ortam, gunler, bugun, notlar)
    meta = meta_harcama(veri_koku / "reklam" / "son.txt")

    tiktok = tiktok_topla(ortam, bugun, notlar, cikti_koku)
    onceki = onceki_tiktok(cikti_koku / "onceki" / f"{(bugun - timedelta(days=1)).isoformat()}.json", notlar)

    klasor = cikti_koku / "magaza"
    klasor.mkdir(parents=True, exist_ok=True)
    ham = {"tarih": bugun.isoformat(), "gunler": gunler, "apple_ads": ads, "meta_ay_tl": meta, "tiktok": tiktok,
           "notlar": notlar}
    (klasor / f"{bugun.isoformat()}.json").write_text(json.dumps(ham, ensure_ascii=False, indent=1), encoding="utf-8")
    metin = son_metni(gunler, ads, meta, notlar, bugun, tiktok, onceki)
    (klasor / "son.txt").write_text(metin, encoding="utf-8")
    if any(n.startswith("HATA") for n in notlar):
        print("kaynak hatası var; ayrıntı magaza/son.txt notlarında")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(calistir(os.environ, VERI, CIKTI, datetime.now(timezone.utc).date()))
