// Kullanıcının verdiği yeşil kod yağmuru örneğinden, canlı üç derinlik katmanı.
const digitalRain = (() => {
  const section = el("youtube"),
    canvas = document.createElement("canvas");
  canvas.className = "rain";
  canvas.ariaHidden = "true";
  section.prepend(canvas);
  const ctx = canvas.getContext("2d"),
    alphabet = Array.from(
      "0123456789:=<>*+ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ01",
    );
  let w,
    h,
    ratio,
    lanes,
    frame,
    last = 0,
    started = 0;
  function init() {
    w = canvas.clientWidth;
    h = canvas.clientHeight;
    ratio = Math.min(1.5, devicePixelRatio);
    canvas.width = w * ratio;
    canvas.height = h * ratio;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    lanes = [];
    for (const [size, pace, density] of [
      [11, 60, 0.46],
      [19, 132, 0.95],
      [39, 176, 1],
    ]) {
      const unit = size * Math.max(0.83, w / 1470),
        s = unit * ratio;
      const sheet = document.createElement("canvas");
      const cell = Math.ceil(s * 1.75);
      sheet.width = cell * alphabet.length;
      sheet.height = cell * 2;
      const brush = sheet.getContext("2d");
      brush.font =
        "bold " + s + "px 'Hiragino Kaku Gothic ProN','MS Gothic',monospace";
      brush.textAlign = "center";
      brush.textBaseline = "middle";
      for (let j = 0; j < 2; j++) {
        brush.shadowBlur = s * 0.29;
        brush.shadowColor = j ? "#baff59" : "#3bff0c";
        brush.fillStyle = j ? "#daffb2" : "#5aff16";
        alphabet.forEach((a, k) =>
          brush.fillText(a, (k + 0.5) * cell, (j + 0.5) * cell),
        );
      }
      for (let x = 0; x < w + unit; x += unit * (size === 39 ? 1.83 : 1.09)) {
        const length = Math.floor(8 + Math.random() * 25);
        lanes.push({
          x: x + Math.random() * unit,
          unit,
          sheet,
          cell,
          pace: pace * (0.8 + Math.random() * 0.75),
          density,
          length,
          phase: Math.random() * (h + length * unit),
          seed: Math.floor(1000 * Math.random()),
        });
      }
    }
  }
  function paint(now) {
    if (state.still || section !== sections[current] || document.hidden) return;
    frame = requestAnimationFrame(paint);
    if (now - last < 36) return;
    if (w !== canvas.clientWidth || h !== canvas.clientHeight) init();
    last = now;
    const t = (now - started) / 1000;
    ctx.clearRect(0, 0, w, h);
    for (const {
      x,
      unit,
      sheet,
      cell,
      pace,
      density,
      length,
      phase,
      seed,
    } of lanes) {
      const head = (t * pace + phase) % (h + unit * (length + 12));
      const step = Math.floor(head / unit);
      for (let j = 0; j < length; j++) {
        const y = (step - j) * unit;
        if (y < -unit || y > h + unit) continue;
        const slot = Math.abs(step - j + seed);
        const k =
          (slot * 1777 + Math.floor(t * (slot % 7 === 0 ? 5 : 0.6))) %
          alphabet.length;
        const alpha =
          j === 0
            ? 1
            : Math.pow(1 - j / length, 1.24) *
              (0.43 + 0.57 * Math.sin(slot * 17) ** 2);
        ctx.globalAlpha = density * alpha;
        const targetSize = cell / ratio;
        ctx.drawImage(
          sheet,
          k * cell,
          j === 0 ? cell : 0,
          cell,
          cell,
          x - targetSize / 2,
          y - targetSize / 2,
          targetSize,
          targetSize,
        );
      }
    }
  }
  function sync() {
    cancelAnimationFrame(frame);
    if (section !== sections[current] || state.still || document.hidden) {
      ctx.clearRect(0, 0, w || 0, h || 0);
      return;
    }
    started = performance.now();
    init();
    frame = requestAnimationFrame(paint);
  }
  document.addEventListener("visibilitychange", sync);
  new MutationObserver(sync).observe(document.body, {
    attributes: true,
    attributeFilter: ["class"],
  });
  return sync;
})();
