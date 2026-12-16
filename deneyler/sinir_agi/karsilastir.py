"""SASRec ve HSTU sonuclarini yan yana koyar ve DOGRULAMA sonucuna gore birini secer.

Kullanim:  python deneyler/sinir_agi/karsilastir.py
Okur  : sonuclar_sirasiz/sasrec/metrics.json, sonuclar_sirasiz/hstu/metrics.json (egit.py'nin tam calistirma ciktilari)
Yazar : sonuclar_sirasiz/secim.json

Neden dogrulamaya gore? Test sonucuna bakarak model secersek test "deneme sinavina" donusur ve raporladigimiz
test sayisi iyimser olur. Secim val ile yapilir, test yalnizca raporlanir (KNN'de de ayni kural).
"""
import json
import sys
from pathlib import Path

SONUC = Path(__file__).resolve().parent / "sonuclar_sirasiz"


def main() -> int:
    satirlar = {}
    for ad in ("sasrec", "hstu"):
        f = SONUC / ad / "metrics.json"
        if f.exists():
            satirlar[ad] = json.loads(f.read_text())
    if any(d.get("protocol") != "unordered_five" for d in satirlar.values()):
        raise ValueError("Sadece sırasız beşli ölçümleri karşılaştırılabilir.")
    if len(satirlar) != 2:
        print("Sonuc yok. Once egit.py'yi calistirin (bkz. README.md).")
        return 1

    print(f"{'model':8} {'val NDCG@10':>12} {'test NDCG@10':>13} {'Item-KNN':>9} {'fark (%95 GA)':>26} {'epoch':>6}")
    for ad, d in satirlar.items():
        knn = d.get("item_knn_test", {}).get("ndcg@10", float("nan"))
        b = d.get("bootstrap_model_eksi_knn")
        fark = f"{b['diff']:+.4f} ({b['ci_low']:+.4f}, {b['ci_high']:+.4f})" if b else "-"
        print(f"{ad:8} {d['val_ndcg@10']:12.4f} {d['test']['ndcg@10']:13.4f} {knn:9.4f} {fark:>26} "
              f"{d['en_iyi_epoch']:6d}")

    secilen = max(satirlar, key=lambda ad: satirlar[ad]["val_ndcg@10"])
    d = satirlar[secilen]
    secim = {"secilen": secilen, "kural": "en yuksek dogrulama (val) NDCG@10",
             "val_ndcg@10": d["val_ndcg@10"], "test_ndcg@10": d["test"]["ndcg@10"],
             "item_knn_test_ndcg@10": d.get("item_knn_test", {}).get("ndcg@10"),
             "bootstrap_model_eksi_knn": d.get("bootstrap_model_eksi_knn")}
    (SONUC / "secim.json").write_text(json.dumps(secim, indent=2, ensure_ascii=False))
    print(f"\nSecilen: {secilen} (dogrulamaya gore). Kaydedildi: {SONUC / 'secim.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
