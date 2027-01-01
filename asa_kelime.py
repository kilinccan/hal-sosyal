"""Apple Ads anahtar kelime yönetimi (elle tetiklenir). Elle tetiklenir (asa.yml).
Çalıştırma: python -X utf8 -E -s (-I yerel importu bozar). Ortam: ASA_* secret'ları; KAMPANYA (ad), DURDUR ve EKLE (virgülle kelime listesi), ESLESME (EXACT/BROAD), UYGULA=1.
UYGULA yoksa yalnız plan yazılır. Loga harcama/teklif yazılmaz (repo public); yalnız kelime ve durum."""
import json, os, sys

from magaza import ADS, Hata, ads_hesap, ads_token, api


def liste(metin):
    return [k.strip() for k in (metin or "").split(",") if k.strip()]


def sorgu(token, hesap, yol, filtreler):
    govde = {"filters": filtreler, "pagination": {"offset": 0, "pageSize": 1000}}
    return json.loads(api(f"{ADS}/{yol}/query", token, govde, {"X-AP-Context": f"adAccountId={hesap}"}))["result"]


def toplu(token, hesap, yol, ogeler):
    govde = {"allowPartialSuccess": True, "items": [{"correlationId": i, "data": d} for i, d in enumerate(ogeler)]}
    sonuc = json.loads(api(f"{ADS}/keywords/{yol}", token, govde, {"X-AP-Context": f"adAccountId={hesap}"}))["result"]
    return [s.get("success") for s in sonuc]


def main():
    o = os.environ
    durdur, ekle = liste(o.get("DURDUR")), liste(o.get("EKLE"))
    eslesme, uygula = o.get("ESLESME", "EXACT"), o.get("UYGULA") == "1"
    if eslesme not in ("EXACT", "BROAD"):
        raise Hata("ESLESME EXACT ya da BROAD olmalı")
    token = ads_token(o["ASA_CLIENT_ID"], o["ASA_TEAM_ID"], o["ASA_KEY_ID"], o["ASA_PRIVATE_KEY"])
    hesap = ads_hesap(token, o["ASA_ORG_ID"])
    kampanya = [k for k in sorgu(token, hesap, "campaigns", []) if k["name"] == o.get("KAMPANYA", "R-arama")]
    if len(kampanya) != 1:
        raise Hata("kampanya bulunamadı ya da birden fazla")
    kid = kampanya[0]["id"]
    gruplar = [g for g in sorgu(token, hesap, "adgroups", [{"field": "campaignId", "operator": "EQUALS", "value": kid}])
               if g.get("status") == "ENABLED"]
    if len(gruplar) != 1:
        raise Hata(f"etkin reklam grubu sayısı {len(gruplar)}; tek grup bekleniyor")
    gid = gruplar[0]["id"]
    mevcut = [k for k in sorgu(token, hesap, "keywords", [{"field": "adGroupId", "operator": "EQUALS", "value": gid}])
              if not k.get("deleted")]
    print("mevcut:", "; ".join(f"{k['text']} [{k['matchType']}] {k['status']}" for k in mevcut))

    adlar = {k["text"].casefold() for k in mevcut}
    bilinmeyen = [d for d in durdur if d.casefold() not in adlar]
    if bilinmeyen:
        raise Hata(f"durdurulacak kelime yok: {', '.join(bilinmeyen)}")
    hedef = [k for k in mevcut if k["text"].casefold() in {d.casefold() for d in durdur} and k["status"] != "PAUSED"]
    yeni = [e for e in ekle if e.casefold() not in adlar]
    # Yeni kelimeye teklif: etkin kelimelerin en düşük teklifi (harcamayı artırmaz; günlük bütçe kampanyada)
    teklifler = [k["bid"] for k in mevcut if k.get("bid") and k["status"] in ("ENABLED", "ACTIVE")]
    teklif = min(teklifler, key=lambda b: float(b["amount"])) if teklifler else None
    print("durdurulacak:", ", ".join(k["text"] for k in hedef) or "-")
    print(f"eklenecek [{eslesme}]:", ", ".join(yeni) or "-", "| zaten var:", ", ".join(set(ekle) - set(yeni)) or "-")
    if yeni and not teklif:
        raise Hata("etkin kelimede teklif yok; grup varsayılanı daha yüksek olabileceği için ekleme yapılmaz")
    if not uygula:
        print("kuru koşu: UYGULA=1 değil, değişiklik yok")
        return
    basarili = True
    if hedef:
        ok = toplu(token, hesap, "bulk-update", [{"id": k["id"], "status": "PAUSED"} for k in hedef])
        print("durduruldu:", ok)
        basarili = all(ok)
    if yeni:
        ok = toplu(token, hesap, "bulk-create", [{"adGroupId": gid, "text": e, "matchType": eslesme, "bid": teklif}
                                                 for e in yeni])
        print("eklendi:", ok)
        basarili = basarili and all(ok)
    if not basarili:
        sys.exit(1)


if __name__ == "__main__":
    main()
