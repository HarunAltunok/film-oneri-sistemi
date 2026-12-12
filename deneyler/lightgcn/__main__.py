"""Proje kökünden python -m deneyler.lightgcn ile çalıştır."""
import argparse
import math
import time

import numpy as np

from .paket import CONFIG, EXPECTED, atomic, best, done, export, verify
from .veri import LOCAL, OUT, load


def train(data, config, device, checkpoint, output):
    import torch

    from .model import adjacency, evaluate, item_vectors, train_epoch

    torch.manual_seed(config["seed"])
    likes = data.likes
    matrix = adjacency(likes, device)
    rows = np.repeat(np.arange(likes.shape[0], dtype=np.int32), np.diff(likes.indptr))
    initial = torch.nn.Parameter(torch.empty(sum(likes.shape), config["dim"], device=device))
    torch.nn.init.normal_(initial, std=0.1)
    opt = torch.optim.Adam([initial], lr=config["lr"])
    history, winner = [], None
    if checkpoint.exists():
        state = torch.load(checkpoint, map_location="cpu", weights_only=True)
        if state["config"] != config or state["data"] != data.info:
            raise ValueError("Yerel kayıt farklı bir eğitime ait. Önce yerel klasörünü yedekleyin.")
        initial.data.copy_(state["weights"])
        opt.load_state_dict(state["optimizer"])
        history, winner = state["history"], state["winner"]
        print(f"{len(history)} epoch tamamlanmış. Kayıt yüklendi.", flush=True)
        del state
    while not done(history, config):
        started = time.monotonic()
        epoch = len(history) + 1
        loss = train_epoch(matrix, initial, opt, likes, rows, epoch, config)
        vectors = item_vectors(matrix, initial, likes, config["depth"])
        if not math.isfinite(loss) or not torch.isfinite(vectors).all():
            raise ValueError("Sonlu olmayan değer bulundu. Önceki kayıt korundu.")
        row = {"epoch": epoch, "loss": loss, **evaluate(vectors, data.picks, data.targets)}
        history.append(row)
        if best(history) is row:
            winner = vectors.cpu()
        state = {"weights": initial.detach(), "optimizer": opt.state_dict(), "config": config,
                 "data": data.info, "history": history, "winner": winner}
        atomic(checkpoint, lambda f, snapshot=state: torch.save(snapshot, f))
        print(f"{epoch}/{config['epochs']} | BPR {loss:.5f} | Hit@50 {row['hit50']:.5f} | "
              f"NDCG@10 {row['ndcg10']:.5f} | en iyi {best(history)['epoch']} | "
              f"{time.monotonic() - started:.1f} sn", flush=True)
    export(output, data.info, config, history, winner.numpy())
    x, meta = verify(output, data.info, config)
    replay = evaluate(torch.from_numpy(x).to(device), data.picks, data.targets)
    if any(abs(value - best(history)[key]) > 1e-6 for key, value in replay.items()):
        raise ValueError("Dışa aktarılan vektörlerle ölçüm tekrarlanamadı.")
    print(f"Doğrulandı. En iyi epoch {meta['best_epoch']}. Klasör {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--smoke", action="store_true", help="Küçük CPU denemesi")
    modes.add_argument("--verify", action="store_true", help="Teslim paketini eğitim yapmadan doğrula")
    modes.add_argument("--check-data", action="store_true", help="Veri kimliğini karşılaştır")
    args = parser.parse_args()
    if args.verify:
        _, report = verify()
        print("Paket doğrulandı.", best(report["history"]))
        return
    if args.check_data:
        if load().info != EXPECTED:
            raise ValueError("Veri kimliği uyuşmuyor. Projenin split aşamasını kontrol edin.")
        print("Veri doğrulandı.")
        return
    import torch

    if args.smoke:
        torch.set_num_threads(4)
        config = dict(CONFIG, dim=16, batch=8192, epochs=2)
        train(load(True), config, "cpu", LOCAL / "deneme.pt", LOCAL / "deneme")
        return
    if not torch.cuda.is_available():
        raise SystemExit("CUDA bulunamadı. NVIDIA sürücüsünü ve CUDA destekli PyTorch kurulumunu kontrol edin.")
    print("GPU", torch.cuda.get_device_name(), "PyTorch", torch.__version__, flush=True)
    data = load()
    if data.info != EXPECTED:
        raise ValueError("Veri kimliği uyuşmuyor. Projenin split aşamasını kontrol edin.")
    print(f"Veri doğrulandı. {data.likes.nnz:,} bağlantı.", flush=True)
    train(data, CONFIG, "cuda", LOCAL / "egitim.pt", OUT)


if __name__ == "__main__":
    main()
