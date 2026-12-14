"""Tarayıcıdaki aritmetiğin etkisini ölç ve tarayıcı için yerel kontrol örnekleri yaz."""

import json
import sys
from pathlib import Path

import numpy as np

from deneyler.lambdarank import aday, dogrula, graf, sirala


def check(work):
    report = json.loads((work / "dogrulama.json").read_text())
    if not report["passed"]:
        raise ValueError("Bağımsız doğrulama geçmedi.")
    c = aday.Catalog(work)
    model = dogrula.load(work)
    profiles = aday.profiles(graf.split(fresh=True)[-1])
    ref = aday.build(c, profiles)["knn"]
    plain, full = dogrula.rank(model, ref)
    _, baseline = sirala.evaluate(ref, sirala.baseline(ref))
    _, normal = sirala.evaluate(ref, plain)
    _, target = sirala.evaluate(ref, full)
    packed = aday.build(c, profiles, browser=True)["knn"]
    assert np.array_equal(ref.ids, packed.ids)
    original, balanced = dogrula.rank(model, packed)
    stats, frame = sirala.evaluate(packed, balanced)
    _, compact = sirala.evaluate(packed, original)
    delta = sirala.paired(frame, normal)
    vs_knn = sirala.paired(frame, baseline)
    vs_compact = sirala.paired(frame, compact)
    info = dict(
        profiles=len(frame),
        stats=stats,
        vs_lambda=delta,
        vs_knn=vs_knn,
        vs_compact=vs_compact,
        vs_full=sirala.paired(frame, target),
        exact=int((full == balanced).all(axis=1).sum()),
        passed=dogrula.passed(delta, vs_knn) and dogrula.passed(vs_compact, vs_knn),
    )
    dogrula.write(work / "paket.json", info)
    print(info)
    # Yalnız yerel tarayıcı kontrolü. Kullanıcı kimliği ve hedefler dışarı çıkmaz.
    ids = np.take_along_axis(packed.ids, balanced, axis=1)
    data = [profiles[0].tolist(), ids.tolist()]
    (work / "kontrol.json").write_text(json.dumps(data))


if __name__ == "__main__":
    check(Path(sys.argv[1]))
