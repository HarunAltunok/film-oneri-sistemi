"""Ahmet'in yerel Python ortamını seç, gerekirse ayrı ortam kur ve eğit."""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXE = "Scripts/python.exe" if os.name == "nt" else "bin/python"
ENV = ROOT / "deneyler/lightgcn/yerel/ortam" / EXE
MODULE = "deneyler.lightgcn"


def run(*args):
    subprocess.run([str(a) for a in args], cwd=ROOT, check=True)


def suitable(python, gpu):
    if not python.is_file():
        return False
    probe = "import filmrec, numpy, pandas, scipy, pyarrow, torch"
    if gpu:
        probe += "; torch.ones(1, device='cuda').sum().item()"
    return subprocess.run([str(python), "-c", probe], cwd=ROOT, stderr=subprocess.DEVNULL).returncode == 0


def environment(gpu):
    for py in (ENV, ROOT / ".venv" / EXE, Path(sys.executable)):
        if suitable(py, gpu):
            return py
    if not gpu:
        raise SystemExit("Proje ortamı bulunamadı. Önce eğitim komutunu çalıştırın.")
    if not (3, 11) <= sys.version_info[:2] <= (3, 13):
        raise SystemExit("Bu kurulum için Python 3.11, 3.12 veya 3.13 seçin.")
    if not ENV.exists():
        run(sys.executable, "-m", "venv", ENV.parents[1])
    run(ENV, "-m", "pip", "install", "torch==2.11.0", "--index-url", "https://download.pytorch.org/whl/cu128")
    run(ENV, "-m", "pip", "install", "-e", ".")
    if not suitable(ENV, True):
        raise SystemExit("CUDA testi başarısız. NVIDIA sürücüsünü ve GPU erişimini kontrol edin.")
    return ENV


def prepare(py):
    interim = ROOT / "data/interim"
    processed = ROOT / "data/processed"
    required = [interim / "users.parquet", interim / "items_ml.parquet",
                *(processed / f"{part}.parquet" for part in ("eval_users", "ratings_fit", "ratings_val"))]
    if all(p.exists() for p in required):
        return
    if any(p.exists() for p in required):
        raise SystemExit("Veriler kısmen mevcut. Mevcut dosyalar korunuyor. Eksikleri dvc repro split ile tamamlayın.")
    if not (interim / "ratings.parquet").exists():
        if not (ROOT / "data/raw/ml-25m/ratings.csv").exists():
            run(py, "-m", "filmrec.data.download")
        run(py, "-m", "filmrec.data.filter")
    else:
        raise SystemExit("Kullanıcı ve film eşlemeleri eksik. dvc repro split ile tamamlayın.")
    run(py, "-m", "filmrec.data.split")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    option = parser.add_mutually_exclusive_group()
    option.add_argument("--teslim", action="store_true", help="Doğrulanmış iki dosyayı commit et ve pushla")
    option.add_argument("--kontrol", action="store_true", help="Gelen paketi doğrula")
    args = parser.parse_args()
    os.environ["PYTHONPATH"] = str(ROOT / "src")
    py = environment(not (args.teslim or args.kontrol))
    if args.teslim:
        run(py, "-m", MODULE + ".teslim")
    elif args.kontrol:
        run(py, "-m", MODULE, "--verify")
    else:
        prepare(py)
        run(py, "-m", MODULE)
        print("Eğitim bitti. GitHub'a göndermek için python deneyler/lightgcn/baslat.py --teslim")


if __name__ == "__main__":
    main()
