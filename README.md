# hal-sosyal

## Mağaza metrikleri (`magaza.py`, `.github/workflows/magaza.yml`)

Günde bir kez private `kilinccan/hal-metrik` reposuna `magaza/son.txt` ve `magaza/YYYY-MM-DD.json` yazar
(bu repo public: ticari veri buraya ve loglara yazılmaz).

`magaza` environment'ı (dağıtım dalı yalnız `main`):

| Tür | Ad | Nereden |
|---|---|---|
| secret | `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8` | App Store Connect > Users and Access > Integrations; rol: Sales and Reports |
| secret | `ASC_VENDOR_NUMBER` | App Store Connect > Payments and Financial Reports |
| secret | `ASA_CLIENT_ID`, `ASA_TEAM_ID`, `ASA_KEY_ID` | ads.apple.com > Account Settings > API (API kullanıcısı, salt okuma) |
| secret | `ASA_PRIVATE_KEY` | aşağıdaki `asa_private.pem` içeriği |
| secret | `ASA_ORG_ID` | Apple Ads organizasyon kimliği |
| secret | `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET` | developers.tiktok.com uygulaması |
| secret | `TIKTOK_REFRESH_TOKEN` | OAuth izni (`user.info.basic`, `user.info.stats`, `video.list`); süresi `son.txt`'te, bitmeden yenile |
| secret | `METRIK_DEPLOY_KEY` | hal-metrik'e yazma yetkili deploy key (ed25519 özel anahtar) |

### Apple Ads anahtar çifti (yerelde, repo klasörü dışında)

```sh
openssl ecparam -genkey -name prime256v1 -noout -out asa_private.pem
openssl ec -in asa_private.pem -pubout -out asa_public.pem
```

`asa_public.pem` içeriği Apple Ads'e yapıştırılır; `asa_private.pem` yalnız GitHub secret'ına girer.

### Analytics request (bir kez)

Geçici bir Admin API anahtarıyla yerelde çalıştır, sonra anahtarı App Store Connect'ten iptal et:

```sh
python -X utf8 magaza_istek.py --anahtar AuthKey_XXXX.p8 --kid XXXX --issuer UUID
```

Testler: `python -X utf8 -m unittest test_magaza`
