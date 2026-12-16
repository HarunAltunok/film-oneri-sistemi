"""Puanlama tarihini ve satır sırasını kullanmadan beş favoriden profil oluştur."""

import numpy as np

SEED = 90463
N = 5


def favorites(events):
    """Her kullanıcı için sabit sırada tekil 4+ filmler. En az bir hedef sakla."""
    liked = events.loc[events.rating >= 4, ["user", "item"]].drop_duplicates()
    liked = liked.sort_values(["user", "item"])
    return {int(user): rows.to_numpy(dtype=np.int64) for user, rows in liked.groupby("user").item if len(rows) > N}


def draw(groups, seed=SEED):
    """Her kullanıcının çekilişi diğer kullanıcıların varlığından bağımsızdır."""
    if not groups:
        raise ValueError("En az altı farklı beğenisi olan kullanıcı bulunamadı.")
    picks, targets = [], []
    for user in sorted(groups):
        rng = np.random.default_rng([seed, user])
        films = rng.permutation(groups[user])
        picks.append(np.sort(films[:N]))
        targets.append(sorted(map(int, films[N:])))
    return np.stack(picks), targets


def holdout(events, n_val, n_test, seed=SEED):
    """Doğrulama ve test kullanıcılarının tüm satırlarını eğitimden ayır."""
    liked = events.loc[events.rating >= 4, ["user", "item"]]
    counts = liked.groupby("user").item.nunique()
    users = counts.index[counts > N].to_numpy()
    if min(n_val, n_test) <= 0 or len(users) < n_val + n_test + 1:
        raise ValueError("Ayrık eğitim, doğrulama ve test için yeterli kullanıcı gerekli.")
    held = np.random.default_rng(seed).choice(users, n_val + n_test, replace=False)
    train = events[~events.user.isin(held)]
    profiles = favorites(events.loc[events.user.isin(held)])
    return train, {u: profiles[u] for u in held[:n_val]}, {u: profiles[u] for u in held[n_val:]}
