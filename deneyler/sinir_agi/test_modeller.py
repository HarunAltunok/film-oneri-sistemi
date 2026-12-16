"""Sinir agi modellerinin temel dogruluk testleri (sentetik veri). Calistirma:  pytest deneyler/sinir_agi"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

torch = pytest.importorskip("torch")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from egit import Diziler  # noqa: E402
from hstu import HSTU  # noqa: E402
from sasrec import SASRec  # noqa: E402

MODELLER = [SASRec, HSTU]


def _ornek(B=3, L=8, n_film=20):
    g = torch.Generator().manual_seed(0)
    X = torch.randint(1, n_film + 1, (B, L), generator=g)
    X[0, :3] = 0                                   # ilk kullanicinin dizisi kisa: soldan bosluk
    T = torch.cumsum(torch.randint(0, 100_000, (B, L), generator=g), dim=1)
    return X, T


@pytest.mark.parametrize("Sinif", MODELLER)
def test_cikti_boyutu_ve_nan_yok(Sinif):
    X, T = _ornek()
    m = Sinif(20, uzunluk=8, boyut=16, katman=2, kafa=2).eval()
    h = m(X, T)
    assert h.shape == (3, 8, 16)
    assert torch.isfinite(h).all()                 # bosluk satirlari NaN uretmemeli
    assert m.film_vektorleri().shape == (20, 16)


@pytest.mark.parametrize("Sinif", MODELLER)
def test_gelecegi_gormez(Sinif):
    """Son filmi degistirmek onceki konumlarin ciktisini degistirmemeli (nedensel maske)."""
    X, T = _ornek()
    m = Sinif(20, uzunluk=8, boyut=16, katman=2, kafa=2).eval()
    X2 = X.clone()
    X2[:, -1] = (X[:, -1] % 20) + 1
    with torch.no_grad():
        a, b = m(X, T), m(X2, T)
    assert torch.allclose(a[:, :-1], b[:, :-1], atol=1e-5)
    assert not torch.allclose(a[:, -1], b[:, -1])


def test_egitim_partisi_hedef_bir_adim_kayik():
    df = pd.DataFrame({"user": [0] * 5 + [1] * 12, "item": list(range(5)) + list(range(12)),
                       "ts": np.arange(17)})
    d = Diziler(df, n_kullanici=2)
    X, Y, _ = d.egitim_partisi([0, 1], L=6, rng=np.random.default_rng(0))
    # kullanici 0: 5 film -> 4 girdi, 4 hedef; soldan 2 bosluk
    assert X[0].tolist() == [0, 0, 1, 2, 3, 4] and Y[0].tolist() == [0, 0, 2, 3, 4, 5]
    # kullanici 1: uzun dizi -> rastgele pencere, ama hedef hep girdinin bir sonraki filmi
    assert (Y[1] == X[1] + 1).all()
    Xs, _ = d.son([1], L=6)
    assert Xs[0].tolist() == [7, 8, 9, 10, 11, 12]   # son 6 film, en yenisi sonda


def test_besli_tarihsiz_ve_ayrik():
    from deneyler.sinir_agi.besli import draw, favorites, holdout

    rows = [(u, i, 4 if i < 7 else 3.5, u * 100 + i) for u in range(10) for i in range(8)]
    events = pd.DataFrame(rows + [(10, i, 5, 0) for i in [0, 1, 2, 3, 4, 4]], columns=["user", "item", "rating", "ts"])
    groups = favorites(events)
    assert 10 not in groups
    picks, truth = draw(groups)
    shuffled, hidden = draw(favorites(events.sample(frac=1, random_state=3).drop(columns="ts")))
    np.testing.assert_array_equal(picks, shuffled)
    assert truth == hidden
    for selected, targets in zip(picks, truth, strict=True):
        assert len(set(selected)) == 5 and set(selected).isdisjoint(targets)
        assert set(selected).union(targets) == set(range(7))
    train, val, test = holdout(events, 2, 3)
    assert len(val) == 2 and len(test) == 3 and not set(val).intersection(test)
    assert set(train.user).isdisjoint(set(val).union(test))


@pytest.mark.parametrize("Sinif", MODELLER)
def test_sirasiz_dogrulama(Sinif):
    from egit import Puanlayici, evaluation_set
    from deneyler.bes_sirali.vektor import PERM

    net = Sinif(20, uzunluk=8, boyut=16, katman=1, kafa=2).eval()
    inputs, targets, _ = evaluation_set({40: np.arange(8)}, 20)
    assert inputs.nnz == 5 and len(targets) == 3
    assert set(inputs.indices).isdisjoint(targets.item)
    score = Puanlayici(net, torch.device("cpu")).score(inputs)
    x = torch.nn.functional.pad(torch.tensor(inputs.indices, dtype=torch.long)[PERM] + 1, (3, 0))
    with torch.inference_mode():
        expected = (net(x, torch.zeros_like(x))[:, -1] @ net.film_vektorleri().T).mean(0)
    np.testing.assert_allclose(score[0], expected.numpy(), atol=1e-5)
