"""Yalnızca açıkça istenince, doğrulanmış iki dosyayı aynı dala gönder."""
import subprocess

from filmrec.config import ROOT

from .paket import NAMES, OUT, verify


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def main():
    verify()
    branch = git("branch", "--show-current")
    if branch != "lightgcn":
        raise SystemExit("Teslim için lightgcn dalında olmalısınız.")
    files = [(OUT / name).relative_to(ROOT).as_posix() for name in NAMES]
    if set(git("diff", "--cached", "--name-only").splitlines()) - set(files):
        raise SystemExit("Başka dosyalar staged durumda. Teslim durduruldu.")
    git("fetch", "origin", "lightgcn")
    ahead = git("rev-list", "FETCH_HEAD..HEAD").splitlines()
    if ahead:
        if len(ahead) != 1 or set(git("diff", "--name-only", "FETCH_HEAD", "HEAD").splitlines()) != set(files):
            raise SystemExit("Gönderilmemiş başka commit var. Önce dalı kontrol edin.")
    if git("rev-list", "HEAD..FETCH_HEAD"):
        raise SystemExit("Uzak dal ilerlemiş. Önce git pull --ff-only origin lightgcn çalıştırın.")
    git("add", "--", *files)
    if git("diff", "--cached", "--name-only", "--", *files):
        git("commit", "--only", "-m", "LightGCN film vektörlerini ve doğrulama sonuçlarını ekle", "--", *files)
    git("push", "origin", "HEAD:refs/heads/lightgcn")
    if git("ls-remote", "origin", "refs/heads/lightgcn").split()[0] != git("rev-parse", "HEAD"):
        raise SystemExit("Uzak commit doğrulanamadı.")
    print("Teslim doğrulandı.", git("rev-parse", "--short", "HEAD"))


if __name__ == "__main__":
    main()
