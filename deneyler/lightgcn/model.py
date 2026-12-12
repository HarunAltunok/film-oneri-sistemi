"""Simetrik LightGCN yayılımı ve pozitif-negatif film çiftleriyle BPR."""
import numpy as np
import torch
from scipy import sparse
from torch.nn import functional as F


def adjacency(likes, device):
    matrix = sparse.bmat([[None, likes], [likes.T, None]], format="csr", dtype=np.float32)
    scale = 1 / np.sqrt(np.maximum(np.diff(matrix.indptr), 1).astype(np.float32))
    matrix.data = np.repeat(scale, np.diff(matrix.indptr)) * scale[matrix.indices]
    return torch.sparse_csr_tensor(torch.from_numpy(matrix.indptr), torch.from_numpy(matrix.indices),
                                   torch.from_numpy(matrix.data), size=matrix.shape, device=device,
                                   check_invariants=True)


class SymmetricMM(torch.autograd.Function):
    """A sabit ve simetrik olduğundan geriye geçiş de A @ grad. Yoğun A gradyanı üretilmez."""

    @staticmethod
    def forward(ctx, matrix, x):
        ctx.save_for_backward(matrix)
        return torch.sparse.mm(matrix, x)

    @staticmethod
    def backward(ctx, grad):
        (matrix,) = ctx.saved_tensors
        return None, torch.sparse.mm(matrix, grad.contiguous())


def propagate(matrix, initial, depth):
    total = x = initial
    for _ in range(depth):
        x = SymmetricMM.apply(matrix, x)
        total = total + x
    return total / (depth + 1)


def negatives(likes, users, rng):
    """Her pozitif kenar için aynı kullanıcının beğenileri dışından bir film çek."""
    out = rng.integers(likes.shape[1], size=len(users), dtype=np.int32)
    pending = np.arange(len(users))
    while len(pending):
        bad = np.asarray(likes[users[pending], out[pending]]).ravel() > 0
        pending = pending[bad]
        out[pending] = rng.integers(likes.shape[1], size=len(pending), dtype=np.int32)
    return out


def train_epoch(matrix, initial, opt, likes, rows, epoch, config):
    rng = np.random.default_rng(config["seed"] + epoch)
    order = rng.permutation(len(rows))
    loss_sum = torch.zeros((), device=initial.device)
    batch = config["batch"]
    for start in range(0, len(order), batch):
        ix = order[start:start + batch]
        users = rows[ix]
        pos = likes.indices[ix]
        neg = negatives(likes, users, rng)
        ids = np.stack([users, pos + likes.shape[0], neg + likes.shape[0]])
        u, p, n = torch.as_tensor(ids, dtype=torch.long, device=initial.device)
        opt.zero_grad(set_to_none=True)
        z = propagate(matrix, initial, config["depth"])
        margin = (z[u] * (z[p] - z[n])).sum(1)
        reg = sum(initial[idx].square().sum() for idx in (u, p, n)) / (2 * len(ix))
        loss = F.softplus(-margin).mean() + config["l2"] * reg
        loss.backward()
        opt.step()
        loss_sum += loss.detach() * len(ix)
    return float(loss_sum / len(rows))


@torch.no_grad()
def item_vectors(matrix, initial, likes, depth):
    vectors = propagate(matrix, initial, depth)[likes.shape[0]:]
    absent = torch.as_tensor(likes.getnnz(axis=0) == 0, device=initial.device)
    vectors[absent] = 0
    return F.normalize(vectors, dim=1)


@torch.no_grad()
def recommend(vectors, picks, count=50):
    """Bir kullanıcı düğümü olmadan seçilen beş filmle kosinüs sıralaması."""
    chosen = torch.as_tensor(picks, dtype=torch.long, device=vectors.device)
    profile = vectors[chosen].mean(1)
    scores = profile @ vectors.T
    scores[:, vectors.square().sum(1) == 0] = -torch.inf
    scores.scatter_(1, chosen, -torch.inf)
    values, ids = scores.topk(count, dim=1)
    ids[~values.isfinite() | (profile.square().sum(1) == 0)[:, None]] = -1
    return ids.cpu().numpy()


def evaluate(vectors, picks, targets):
    batches = [recommend(vectors, picks[i:i + 512]) for i in range(0, len(picks), 512)]
    lists = np.concatenate(batches)
    actual = np.array([[i in truth for i in ids] for ids, truth in zip(lists, targets, strict=True)])
    sizes = np.array([len(t) for t in targets])
    discount = 1 / np.log2(np.arange(2, 12))
    ideal = np.cumsum(discount)[np.minimum(10, sizes) - 1]
    return {"ndcg10": float(np.mean((actual[:, :10] @ discount) / ideal)),
            "hit10": float(actual[:, :10].any(1).mean()), "hit50": float(actual.any(1).mean()),
            "recall50": float(np.mean(actual.sum(1) / sizes)), "full50": int((lists[:, -1] >= 0).sum())}
