"""Analytics ONGOING report request'ini bir kez oluşturur (Admin rolünde API anahtarı gerekir; yerelde çalıştırılır).
Kullanım: python -X utf8 magaza_istek.py --anahtar AuthKey_XXXX.p8 --kid XXXX --issuer UUID"""
import argparse, json, sys
from pathlib import Path

import magaza


def calistir(token):
    var = magaza.asc_liste(f"apps/{magaza.APP_ID}/analyticsReportRequests?filter%5BaccessType%5D=ONGOING", token)
    etkin = [i for i in var if not i["attributes"].get("stoppedDueToInactivity")]
    if etkin:
        for i in etkin:
            print(f"zaten var: {i['id']}")
        return
    govde = {"data": {"type": "analyticsReportRequests", "attributes": {"accessType": "ONGOING"},
                      "relationships": {"app": {"data": {"type": "apps", "id": magaza.APP_ID}}}}}
    y = json.loads(magaza.api(f"{magaza.ASC}/analyticsReportRequests", token, govde))
    print(f"oluşturuldu: {y['data']['id']} (ilk rapor 1-2 gün içinde)")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--anahtar", required=True, help=".p8 dosya yolu")
    p.add_argument("--kid", required=True)
    p.add_argument("--issuer", required=True)
    a = p.parse_args()
    try:
        calistir(magaza.asc_jwt(a.kid, a.issuer, Path(a.anahtar).read_text(encoding="utf-8")))
    except (magaza.Hata, OSError) as ex:
        sys.exit(f"hata: {ex}")


if __name__ == "__main__":
    main()
