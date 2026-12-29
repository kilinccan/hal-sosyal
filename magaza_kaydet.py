"""METRIK_KOKU/magaza dosyalarını private kilinccan/hal-metrik reposuna deploy key ile yazar.
Kullanım: METRIK_KOKU=cikti METRIK_DEPLOY_KEY=... python -X utf8 -I magaza_kaydet.py [getir]
getir: dünkü json'ı METRIK_KOKU/onceki/ altına kopyalar (fark hesabı için)."""
import contextlib, os, shlex, shutil, subprocess, sys, tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

DEPO = "git@github.com:kilinccan/hal-metrik.git"
# GitHub'ın yayımladığı host anahtarı (api.github.com/meta, ssh_keys)
HOST_ANAHTARI = "github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl\n"


@contextlib.contextmanager
def depo(ortam):
    """hal-metrik'in geçici klonu: (klon yolu, git komutu)."""
    anahtar = ortam.get("METRIK_DEPLOY_KEY")
    if not anahtar:
        sys.exit("METRIK_DEPLOY_KEY yok: hal-metrik açılamadı")
    with tempfile.TemporaryDirectory() as d:  # anahtar ve klon çıkışta silinir
        gecici, klon = Path(d), Path(d, "klon")
        ozel, hostlar = gecici / "anahtar", gecici / "known_hosts"
        with os.fdopen(os.open(ozel, os.O_WRONLY | os.O_CREAT, 0o600), "w", newline="\n") as f:
            f.write(anahtar.replace("\r", "").strip() + "\n")
        hostlar.write_text(HOST_ANAHTARI, encoding="ascii")
        env = {k: v for k, v in ortam.items() if k != "METRIK_DEPLOY_KEY"}
        env["GIT_SSH_COMMAND"] = (f"ssh -i {shlex.quote(ozel.as_posix())} -o IdentitiesOnly=yes "
                                  f"-o UserKnownHostsFile={shlex.quote(hostlar.as_posix())} -o StrictHostKeyChecking=yes")

        def git(*args, cwd=klon):
            return subprocess.run(["git", *args], cwd=cwd, env=env).returncode

        if git("clone", "-q", "--depth", "1", DEPO, str(klon), cwd=gecici):
            sys.exit("hal-metrik klonlanamadı")
        yield klon, git


def getir(ortam, hedef):
    ad = f"{datetime.now(timezone.utc).date() - timedelta(days=1)}.json"
    with depo(ortam) as (klon, _):
        for dosya in (ad, "tiktok.enc"):  # tiktok.enc: şifreli son refresh token (magaza.py)
            if (klon / "magaza" / dosya).is_file():
                (hedef / "onceki").mkdir(parents=True, exist_ok=True)
                shutil.copyfile(klon / "magaza" / dosya, hedef / "onceki" / dosya)


def kaydet(ortam, kaynak):
    dosyalar = sorted((kaynak / "magaza").glob("*"))
    if not dosyalar:
        print("kaydedilecek dosya yok")
        return
    with depo(ortam) as (klon, git):
        (klon / "magaza").mkdir(exist_ok=True)
        for dosya in dosyalar:
            shutil.copyfile(dosya, klon / "magaza" / dosya.name)
        git("config", "user.name", "github-actions[bot]")
        git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
        if git("add", "magaza"):
            sys.exit("git add başarısız")
        if not git("diff", "--cached", "--quiet"):
            return
        if git("commit", "-q", "-m", f"magaza: {datetime.now(timezone.utc).date()}"):
            sys.exit("commit başarısız")
        for _ in range(3):
            if not git("pull", "-q", "--rebase") and not git("push", "-q"):
                return
        sys.exit("hal-metrik'e push başarısız")


if __name__ == "__main__":
    islem = getir if sys.argv[1:] == ["getir"] else kaydet
    islem(os.environ, Path(os.environ["METRIK_KOKU"]))
