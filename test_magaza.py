"""Ağsız birim testleri: python -X utf8 -m unittest test_magaza (PATH'te openssl gerekir)"""
import base64
import contextlib
import gzip
import http.client
import io
import json
import shutil
import subprocess
import tempfile
import unittest
import urllib.error
import urllib.parse
from datetime import date, datetime, timezone
from pathlib import Path
from unittest import mock

import magaza
import magaza_istek
import magaza_kaydet

BUGUN = date(2099, 1, 15)
DUN = "2099-01-14"


def anahtar():
    return subprocess.run(["openssl", "ecparam", "-genkey", "-name", "prime256v1", "-noout"],
                          capture_output=True, check=True, text=True).stdout


def coz(parca):
    return base64.urlsafe_b64decode(parca + "=" * (-len(parca) % 4))


def tsv_gz(*satirlar):
    metin = "\t".join(satirlar[0]) + "\n" + "".join("\t".join(map(str, s.values())) + "\n" for s in satirlar)
    return gzip.compress(metin.encode())


def satis(tip="1F", adet=3, kimlik=magaza.APP_ID, ust="", pay=0, pb="TRY"):
    return {"Product Type Identifier": tip, "Units": adet, "Developer Proceeds": pay, "Currency of Proceeds": pb,
            "Apple Identifier": kimlik, "Parent Identifier": ust}


def olay(ad, adet=1, teklif="Free Trial"):
    return {"Event": ad, "App Apple ID": magaza.APP_ID, "Subscription Offer Type": teklif, "Quantity": adet}


def http_hatasi(kod, detay):
    govde = io.BytesIO(json.dumps({"errors": [{"code": "X", "detail": detay}]}).encode())
    return urllib.error.HTTPError("https://x", kod, "x", {}, govde)


class Yanit(io.BytesIO):
    def __enter__(self):
        return self


class JwtTest(unittest.TestCase):
    def test_imza_dogrulanir(self):
        pem = anahtar()
        for _ in range(5):  # r/s uzunluğu imzadan imzaya değişir
            baslik, govde, imza = magaza.asc_jwt("KID", "ISS", pem).split(".")
            ham = coz(imza)
            self.assertEqual(len(ham), 64)
            der = b""
            for x in (ham[:32], ham[32:]):
                x = x.lstrip(b"\0")
                x = b"\0" + x if x[0] & 0x80 else x
                der += bytes([2, len(x)]) + x
            with tempfile.TemporaryDirectory() as d:
                ozel, acik, sig = Path(d, "o.pem"), Path(d, "a.pem"), Path(d, "s")
                ozel.write_text(pem)
                sig.write_bytes(bytes([0x30, len(der)]) + der)
                subprocess.run(["openssl", "ec", "-in", ozel, "-pubout", "-out", acik], capture_output=True, check=True)
                subprocess.run(["openssl", "dgst", "-sha256", "-verify", acik, "-signature", sig],
                               input=f"{baslik}.{govde}".encode(), capture_output=True, check=True)
        self.assertEqual(json.loads(coz(baslik)), {"alg": "ES256", "kid": "KID", "typ": "JWT"})
        g = json.loads(coz(govde))
        self.assertEqual((g["iss"], g["aud"], g["exp"] - g["iat"]), ("ISS", "appstoreconnect-v1", 1200))

    def test_ads_iddialari(self):
        g = json.loads(coz(magaza.ads_client_secret("C", "T", "K", anahtar()).split(".")[1]))
        self.assertEqual((g["iss"], g["sub"], g["aud"]), ("T", "C", "https://appleid.apple.com"))

    def test_bozuk_anahtar_sizmaz(self):
        with self.assertRaises(magaza.Hata) as c:
            magaza.asc_jwt("K", "I", "GIZLI-ICERIK")
        self.assertNotIn("GIZLI", str(c.exception))


class AyristirmaTest(unittest.TestCase):
    def test_tsv_gzip(self):
        self.assertEqual(magaza.tsv(tsv_gz(satis()))[0]["Product Type Identifier"], "1F")

    def test_satis_ozeti(self):
        o = magaza.satis_ozeti(magaza.tsv(tsv_gz(
            satis(adet=3), satis("3F", 2), satis("7F", 9), satis(kimlik="1"),
            satis("IAY", 2, "55", "SKU", 50), satis("IAY", 4, "56", "BASKA", 50))), "SKU")
        self.assertEqual(o, {"ilk": 3, "yeniden": 2, "iap": 2, "gelir": {"TRY": 100}})

    def test_abonelik_ozeti(self):
        o = magaza.abonelik_ozeti(magaza.tsv(tsv_gz(
            olay("Start Introductory Price", 4), olay("Start Introductory Offer", 1, "Pay Up Front"),
            olay("Paid Subscription from Introductory Price", 2), olay("Cancel"), olay("Renew", 7))))
        self.assertEqual((o["deneme"], o["ucretli"], o["iptal"], o["olaylar"]["Renew"]), (4, 2, 1, 7))

    def test_satis_404(self):
        for detay, beklenen in (("There were no sales for the date specified.", []),
                                ("Report is not available yet.", None)):
            with mock.patch("urllib.request.urlopen", side_effect=http_hatasi(404, detay)):
                self.assertEqual(magaza.satis_raporu("t", "1", "SALES", "1_1", DUN), beklenen)
        with mock.patch("urllib.request.urlopen", side_effect=http_hatasi(403, "Bearer abc yetkisiz")):
            with self.assertRaises(magaza.Hata) as c:
                magaza.satis_raporu("t", "1", "SALES", "1_1", DUN)
        self.assertNotIn("abc", str(c.exception))

    def test_analytics_yeni_instance_eskiyi_degistirir(self):
        def satirlar(adet):
            return tsv_gz({"Date": DUN, "App Apple Identifier": magaza.APP_ID, "Event": "Impression",
                           "Page Type": "No page", "Source Type": "App Store search", "Counts": adet})

        def liste(yol, token):
            if yol.startswith("analyticsReports/"):
                return [{"id": i, "attributes": {"processingDate": p}} for i, p in (("b", BUGUN.isoformat()), ("a", DUN))]
            return [{"attributes": {"url": "https://s3/" + yol.split("/")[1]}}]

        def ac(istek, ne):
            self.assertIsNone(istek.get_header("Authorization"))
            return satirlar(8 if istek.full_url.endswith("b") else 5)

        with mock.patch.object(magaza, "asc_liste", liste), mock.patch.object(magaza, "ac", ac):
            veri = magaza.analytics_satirlari("t", "r", DUN)
        gunler = {DUN: {}}
        magaza.kesif_isle(gunler, veri)
        self.assertEqual(gunler[DUN]["gosterim"], 8)
        self.assertEqual(gunler[DUN]["kaynak"]["App Store search"]["gosterim"], 8)


class CiktiTest(unittest.TestCase):
    def test_son_txt_ortalama_fark_toplam(self):
        gunler = {f"2099-01-{g:02d}": {"ilk": 2 if g <= 7 else 4, "gosterim": 100} for g in range(1, 15)}
        gunler[DUN]["ads"] = {"harcama": 30.0, "gosterim": 5, "dokunma": 2, "indirme": 2}
        ads = {"para_birimi": "TRY", "ay_harcama": 30.0, "kampanyalar": {"k": gunler[DUN]["ads"]},
               "anahtar_kelimeler": {}}
        metin = magaza.son_metni(gunler, ads, 307.38, [], BUGUN)
        self.assertIn("son 7 gün ort. | 100 (7 gün) | - (0 gün) | 4 (7 gün) | 4 (7 gün) |", metin)
        self.assertIn("| 30 (1 gün) | 2 (1 gün) | 15 (1 gün)", metin)
        self.assertIn("2099-01-13 | 100 | - | 4 | 4 | - | - | - | - | - | - | -", metin)
        self.assertIn("fark | +0 | - | +2 | +2 |", metin)
        self.assertIn(f"{DUN} | 100 | - | 4 | 4 | - | - | - | - | 30 | 2 | 15", metin)
        self.assertIn("toplam reklam harcaması (bu ay): 337.38 TL", metin)

    def test_meta_harcama(self):
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d, "son.txt")
            self.assertIsNone(magaza.meta_harcama(yol))
            yol.write_text("ad | x\nhesap bu ay harcama 307.38 / 500 TL\n", encoding="utf-8")
            self.assertEqual(magaza.meta_harcama(yol), 307.38)

    def calistir(self, ortam):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            kod = magaza.calistir(ortam, Path(d), Path(d), BUGUN)
            return kod, Path(d, "magaza", "son.txt").read_text(encoding="utf-8")

    def test_secret_yoksa_atlandi_yazar_aga_cikmaz(self):
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError):
            kod, metin = self.calistir({})
        self.assertEqual(kod, 0)
        self.assertIn("atlandı App Store Connect: secret yok", metin)
        self.assertIn("atlandı Apple Ads: secret yok", metin)

    def test_apple_ads_uctan_uca(self):
        olcum = {"date": DUN, "localSpend": {"amount": "30.00", "currency": "TRY"}, "impressions": 9, "taps": 3,
                 "tapInstalls": 2}

        def urlopen(istek, timeout):
            url = istek.full_url
            if url == magaza.TOKEN_URL:
                return Yanit(b'{"access_token":"t"}')
            if url.endswith("/acls"):
                return Yanit(json.dumps({"result": {"acls": [{"adAccount": {"id": 9, "orgId": 7}}]}}).encode())
            self.assertEqual(istek.get_header("X-ap-context"), "adAccountId=9")
            meta = {"id": 1, "name": "K"} if "/campaigns/" in url else {"text": "dua", "matchType": "EXACT"}
            satirlar = [] if json.loads(istek.data)["pagination"]["offset"] else [
                {"metadata": meta, "granularMetrics": [olcum]}]
            return Yanit(json.dumps({"result": {"rows": satirlar}}).encode())

        ortam = {"ASA_CLIENT_ID": "c", "ASA_TEAM_ID": "t", "ASA_KEY_ID": "k", "ASA_PRIVATE_KEY": anahtar(),
                 "ASA_ORG_ID": "7"}
        with mock.patch("urllib.request.urlopen", urlopen):
            kod, metin = self.calistir(ortam)
        self.assertEqual(kod, 0, metin)
        self.assertIn("dua [EXACT] / K | 30.00 | 9 | 3 | 2", metin)

    def test_kaynak_hatasi_cikis_1(self):
        ortam = {"ASC_KEY_ID": "k", "ASC_ISSUER_ID": "i", "ASC_KEY_P8": anahtar(), "ASC_VENDOR_NUMBER": "1"}
        with mock.patch("urllib.request.urlopen", side_effect=lambda *a, **k: (_ for _ in ()).throw(http_hatasi(401, "yok"))):
            kod, metin = self.calistir(ortam)
        self.assertEqual(kod, 1)
        self.assertIn("HATA satış raporu: HTTP 401", metin)


TT_ORTAM = {"TIKTOK_CLIENT_KEY": "ck", "TIKTOK_CLIENT_SECRET": "cs", "TIKTOK_REFRESH_TOKEN": "rft.gizli"}


def video(gun, **alanlar):
    zaman = datetime(gun.year, gun.month, gun.day, 12, tzinfo=timezone.utc).timestamp()
    return {"id": str(gun), "create_time": int(zaman), "title": "başlık | iki\nsatır " + "x" * 60, "view_count": 200,
            "like_count": 10, "share_count": 2, "comment_count": 1, **alanlar}


class TikTokTest(unittest.TestCase):
    def test_uctan_uca_sayfalama_ve_dunden_fark(self):
        def urlopen(istek, timeout):
            url = istek.full_url
            if url.endswith("/oauth/token/"):
                self.assertIn(b"grant_type=refresh_token", istek.data)
                y = {"access_token": "act.gizli", "refresh_token": "rft.yeni", "refresh_expires_in": 10 * 86400}
            elif "/user/info/" in url:
                self.assertEqual(istek.get_header("Authorization"), "Bearer act.gizli")
                y = {"data": {"user": {"display_name": "HÂL", "follower_count": 120, "likes_count": 900}},
                     "error": {"code": "ok"}}
            else:
                ikinci = "cursor" in json.loads(istek.data)
                v = video(date(2099, 1, 9) if ikinci else date(2099, 1, 13))
                y = {"data": {"videos": [v], "has_more": not ikinci, "cursor": 5}, "error": {"code": "ok"}}
            return Yanit(json.dumps(y).encode())

        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()), \
                mock.patch("urllib.request.urlopen", urlopen):
            Path(d, "onceki").mkdir()
            Path(d, "onceki", f"{DUN}.json").write_text(
                json.dumps({"tiktok": {"hesap": {"follower_count": 100, "likes_count": 905}}}), encoding="utf-8")
            self.assertEqual(magaza.calistir(TT_ORTAM, Path(d), Path(d), BUGUN), 0)
            metin = Path(d, "magaza", "son.txt").read_text(encoding="utf-8")
            ham = Path(d, "magaza", f"{BUGUN}.json").read_text(encoding="utf-8")
        self.assertIn("takipçi: 120 (dünden fark: +20)", metin)
        self.assertIn("toplam beğeni: 900 (dünden fark: -5)", metin)
        self.assertIn("\nson paylaşımdan bu yana 2 gün", metin)
        self.assertIn("2099-01-13 | 200 | 10 | 2 | 1 | 5 | başlık / iki satır " + "x" * 21 + "\n2099-01-09", metin)
        self.assertIn("TikTok refresh token bitişi: 2099-01-25", metin)
        self.assertEqual(len(json.loads(ham)["tiktok"]["videolar"]), 2)
        for gizli in ("gizli", "rft.yeni"):
            self.assertNotIn(gizli, metin + ham)

    def test_uyari_uc_gunu_gecince(self):
        for gun, beklenen in ((12, "son paylaşımdan bu yana 3 gün"), (11, "UYARI: son paylaşımdan bu yana 4 gün")):
            tiktok = {"hesap": {}, "videolar": [video(date(2099, 1, gun), view_count=0)], "refresh_bitis": None}
            metin = magaza.tiktok_metni(tiktok, None, BUGUN)
            self.assertEqual(metin[1], beklenen)
            self.assertIn("takipçi: - (dünden fark: -)", metin)

    def test_hata_sir_sizdirmaz_cikis_1(self):
        yanit = Yanit(b'{"error":"invalid_grant","error_description":"rft.gizli gecersiz"}')
        notlar = []
        with tempfile.TemporaryDirectory() as d, mock.patch("urllib.request.urlopen", return_value=yanit):
            self.assertIsNone(magaza.tiktok_topla(TT_ORTAM, BUGUN, notlar, Path(d)))
        self.assertEqual(notlar, ["HATA TikTok: TikTok token: invalid_grant *** gecersiz"])

    @unittest.skipUnless(shutil.which("openssl"), "openssl yok")
    def test_donen_token_sifreli_saklanir_ve_ertesi_gun_kullanilir(self):
        gonderilen = []

        def urlopen(istek, timeout):
            if istek.full_url.endswith("/oauth/token/"):
                gonderilen.append(urllib.parse.parse_qs(istek.data.decode()))
                y = {"access_token": "act.gizli", "refresh_token": f"rft.yeni{len(gonderilen)}"}
            elif "/user/info/" in istek.full_url:
                y = {"data": {"user": {}}, "error": {"code": "ok"}}
            else:
                y = {"data": {"videos": [], "has_more": False}, "error": {"code": "ok"}}
            return Yanit(json.dumps(y).encode())

        with tempfile.TemporaryDirectory() as d, mock.patch("urllib.request.urlopen", urlopen):
            kok = Path(d)
            olay = kok / "olay.json"
            olay.write_text(json.dumps({"inputs": {"tiktok_kod": " https://kilinccan.github.io/hal/gizlilik/"
                                                                  "?code=ab%2Ac%21d&scopes=x&state=s "}}), encoding="utf-8")
            kod = {**TT_ORTAM, "GITHUB_EVENT_PATH": str(olay)}
            self.assertIsNotNone(magaza.tiktok_topla(kod, BUGUN, [], kok))
            enc = (kok / "magaza" / magaza.TIKTOK_DOSYA).read_text(encoding="ascii")
            self.assertNotIn("rft.", enc)
            (kok / "onceki").mkdir()
            (kok / "onceki" / magaza.TIKTOK_DOSYA).write_text(enc, encoding="ascii")
            self.assertIsNotNone(magaza.tiktok_topla(TT_ORTAM, BUGUN, [], kok))
        self.assertEqual(gonderilen[0]["grant_type"], ["authorization_code"])
        self.assertEqual(gonderilen[0]["code"], ["ab*c!d"])
        self.assertEqual(gonderilen[0]["redirect_uri"], [magaza.TIKTOK_DONUS])
        self.assertEqual(gonderilen[1]["refresh_token"], ["rft.yeni1"])  # secret'taki eski token değil
        self.assertEqual(magaza.tiktok_kodu({"TIKTOK_KOD": "ab%2Ac"}), "ab*c")

    def test_secret_yoksa_atlandi(self):
        notlar = []
        self.assertIsNone(magaza.tiktok_topla({}, BUGUN, notlar, Path(".")))
        self.assertTrue(notlar[0].startswith("atlandı TikTok: secret yok"))


class DayaniklilikTest(unittest.TestCase):
    def test_ac_hatalari_hataya_cevrilir(self):
        for ex in (TimeoutError(), ConnectionResetError(), http.client.IncompleteRead(b"x")):
            with mock.patch("urllib.request.urlopen", side_effect=ex), self.assertRaises(magaza.Hata):
                magaza.api("https://x/y", "t")
        for bozuk in (b"\x1f\x8bbozuk", gzip.compress(b"a\tb\n")[:-6]):
            with self.assertRaises(magaza.Hata):
                magaza.tsv(bozuk)

    def test_zaman_asimi_diger_kaynagi_durdurmaz(self):
        ortam = {"ASC_KEY_ID": "k", "ASC_ISSUER_ID": "i", "ASC_KEY_P8": anahtar(), "ASC_VENDOR_NUMBER": "1"}
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as log, \
                mock.patch("urllib.request.urlopen", side_effect=TimeoutError):
            self.assertEqual(magaza.calistir(ortam, Path(d), Path(d, "cikti"), BUGUN), 1)
            metin = Path(d, "cikti", "magaza", "son.txt").read_text(encoding="utf-8")
        for ad in ("HATA satış", "HATA abonelik", "HATA analytics", "atlandı Apple Ads"):
            self.assertIn(ad, metin)
        self.assertNotRegex(log.getvalue(), r"\d")

    def test_ay_siniri(self):
        ayin_biri = date(2099, 2, 1)
        gunler = {"2099-01-31": {}}
        olcum = {"date": "2099-01-31", "localSpend": {"amount": "30", "currency": "TRY"}}
        ortam = {a: "1" for a in ("ASA_CLIENT_ID", "ASA_TEAM_ID", "ASA_KEY_ID", "ASA_PRIVATE_KEY", "ASA_ORG_ID")}

        def rapor(token, hesap, tur, bas, son, filtreler=()):
            return [{"metadata": {"id": 1, "name": "K"}, "granularMetrics": [olcum]}] if tur == "campaigns" else []

        with mock.patch.multiple(magaza, ads_token=mock.DEFAULT, ads_hesap=mock.DEFAULT, ads_rapor=rapor):
            ads = magaza.ads_topla(ortam, gunler, ayin_biri, [])
        self.assertEqual((ads["ay_harcama"], gunler["2099-01-31"]["ads"]["harcama"]), (0.0, 30.0))

    def test_analytics_ad_eslesmezse_uyarir(self):
        def liste(yol, token):
            if "analyticsReportRequests?" in yol:
                return [{"id": "r", "attributes": {}}]
            return [{"id": "x", "attributes": {"name": "Yeni Rapor Adı"}}]

        notlar = []
        with mock.patch.object(magaza, "asc_liste", liste):
            magaza.analytics_topla("t", {DUN: {}}, notlar)
        self.assertIn("UYARI: analytics rapor adı eşleşmedi: Yeni Rapor Adı", notlar)


class KaydetTest(unittest.TestCase):
    def dolu(self, d):
        Path(d, "magaza").mkdir()
        Path(d, "magaza", "son.txt").write_text("x")

    def test_anahtar_yoksa_hata_git_calismaz(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("subprocess.run", side_effect=AssertionError):
            self.dolu(d)
            with self.assertRaisesRegex(SystemExit, "METRIK_DEPLOY_KEY yok"):
                magaza_kaydet.kaydet({}, Path(d))

    def test_anahtar_dosyasi_silinir_host_denetimi_siki(self):
        gorulen = []

        def run(komut, env, **kw):
            gorulen.append(env["GIT_SSH_COMMAND"])
            self.assertNotIn("METRIK_DEPLOY_KEY", env)
            return subprocess.CompletedProcess(komut, 1 if komut[1] == "clone" else 0)

        with tempfile.TemporaryDirectory() as d, mock.patch("subprocess.run", run):
            self.dolu(d)
            with self.assertRaisesRegex(SystemExit, "klonlanamadı"):
                magaza_kaydet.kaydet({"METRIK_DEPLOY_KEY": "K"}, Path(d))
        self.assertIn("StrictHostKeyChecking=yes", gorulen[0])
        yol = gorulen[0].split(" -i ")[1].split(" -o ")[0].strip("'")
        self.assertFalse(Path(yol).exists())


class IstekTest(unittest.TestCase):
    def test_varsa_olusturmaz(self):
        var = [{"id": "r1", "attributes": {"stoppedDueToInactivity": False}}]
        with mock.patch.object(magaza, "asc_liste", return_value=var), mock.patch.object(magaza, "api") as api, \
                contextlib.redirect_stdout(io.StringIO()) as cikti:
            magaza_istek.calistir("t")
        api.assert_not_called()
        self.assertIn("zaten var: r1", cikti.getvalue())


if __name__ == "__main__":
    unittest.main()
