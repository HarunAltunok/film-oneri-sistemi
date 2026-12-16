// Film sahnesi slaytın içinde kalır. Tek çözücü ve yerel video kaynağı kullanılır.
const projection = (() => {
  const index = new Map(reels.map((r) => [r.key, r]));
  let active,
    animation = 0,
    fx = 0;
  const track = document.createElement("div");
  track.className = "filmTrack";
  track.setAttribute("aria-hidden", "true");
  const layer = document.createElement("canvas");
  layer.className = "frameDust";
  layer.setAttribute("aria-hidden", "true");
  const urls = new Map();
  function url(key) {
    if (!urls.has(key)) {
      const node = el("footage-" + key);
      const data = node.textContent.trim();
      const bytes = Uint8Array.fromBase64
        ? Uint8Array.fromBase64(data)
        : Uint8Array.from(atob(data), (v) => v.charCodeAt(0));
      urls.set(
        key,
        URL.createObjectURL(new Blob([bytes], { type: "video/mp4" })),
      );
      node.remove();
    }
    return urls.get(key);
  }
  function drop() {
    if (!active) return;
    cancelAnimationFrame(animation);
    cancelAnimationFrame(fx);
    const { s, v } = active;
    active = null;
    v.pause();
    v.removeAttribute("src");
    v.load();
    track.remove();
    layer.remove();
    track.replaceChildren();
    s.classList.remove("rolling", "resolving", "projecting");
    s.querySelector(".filmByline")?.remove();
  }
  function fade(s, v) {
    if (active?.v !== v || active.ended) return;
    active.ended = true;
    s.classList.remove("projecting");
    s.classList.add("resolving");
    if (active.r.kind === "signal") scatter(s, v);
    animation = requestAnimationFrame(function finalFrame() {
      if (active?.v !== v) return;
      if (v.ended || v.duration - v.currentTime < 0.05) drop();
      else animation = requestAnimationFrame(finalFrame);
    });
  }
  function scatter(s, v) {
    // Konum ve renk doğrudan oynayan filmin parlak piksellerinden gelir.
    const sink = s.querySelector(s.id === "harita" ? "#sky" : ".viewport");
    const a = s.getBoundingClientRect(),
      b = sink.getBoundingClientRect(),
      rect = v.getBoundingClientRect();
    const scale = Math.max(
      rect.width / v.videoWidth,
      rect.height / v.videoHeight,
    );
    const w = v.videoWidth * scale,
      h = v.videoHeight * scale;
    const sample = document.createElement("canvas");
    const width = 112,
      height = 64;
    sample.width = width;
    sample.height = height;
    const reader = sample.getContext("2d", { willReadFrequently: true });
    reader.drawImage(v, 0, 0, width, height);
    const pixels = reader.getImageData(0, 0, width, height).data;
    const targetX = b.left - a.left + b.width * 0.5,
      targetY = b.top - a.top + b.height * 0.5;
    const points = [];
    for (let j = 0; j < width * height; j += 2) {
      const k = 4 * j,
        l = pixels[k] * 0.3 + pixels[k + 1] * 0.54 + pixels[k + 2] * 0.16;
      const x =
        rect.left -
        a.left +
        rect.width / 2 +
        w * (((j % width) + 0.5) / width - 0.5);
      const y =
        rect.top -
        a.top +
        rect.height / 2 +
        h * ((Math.floor(j / width) + 0.5) / height - 0.5);
      if (
        l < 48 ||
        x < a.width * 0.46 ||
        x > a.width * 0.99 ||
        y < a.height * 0.09 ||
        y > a.height * 0.9
      )
        continue;
      const phase = j * 2.399963 + Math.sin(j) * 0.08;
      const [px, py, pz] = profileData.pos[(j * 37) % 13172];
      const dx =
        s.id !== "harita"
          ? b.width * ((j % 4) - 1.5) * 0.18
          : b.width * (px * 0.06 + pz * 0.02);
      const dy =
        s.id !== "harita"
          ? Math.sin(phase) * b.height * (0.08 + 0.074 * (j % 4))
          : b.height * py * 0.073;
      points.push({
        x,
        y,
        dx: dx + targetX,
        dy: dy + targetY,
        phase,
        size: 0.8 + l / 146,
        ink: pixels[k + 2] > pixels[k] ? "#b5ebec" : "#ffb682",
      });
    }
    s.append(layer);
    const ratio = Math.min(devicePixelRatio, 1.6);
    layer.width = a.width * ratio;
    layer.height = a.height * ratio;
    const c = layer.getContext("2d");
    c.scale(ratio, ratio);
    const start = performance.now();
    function move(now) {
      if (active?.v !== v) return;
      const t = Math.min(1, (now - start) / 2150),
        gain = t * t * (3 - 2 * t),
        arc = Math.sin(Math.PI * t);
      c.clearRect(0, 0, a.width, a.height);
      c.globalAlpha = Math.min(0.94, arc * 1.55);
      for (const p of points) {
        const x =
          p.x + (p.dx - p.x) * gain + arc * 32 * Math.cos(p.phase + t * 2);
        const y =
          p.y +
          (p.dy - p.y) * gain -
          arc * (42 + 31 * Math.sin(p.phase + t * 3));
        c.fillStyle = p.ink;
        c.fillRect(x, y, p.size, p.size);
      }
      if (t < 1) fx = requestAnimationFrame(move);
      else layer.remove();
    }
    fx = requestAnimationFrame(move);
  }
  function show(s) {
    drop();
    const r = index.get(s?.id);
    if (!r || state.still || document.hidden || !cinema.hidden) return;
    const v = document.createElement("video");
    v.playsInline = true;
    v.muted = true;
    v.defaultMuted = true;
    v.loop = r.kind === "loop";
    v.disablePictureInPicture = true;
    v.preload = "auto";
    const by = document.createElement("span");
    by.className = "filmByline credit";
    by.textContent = r.label;
    const run = (active = { s, v, r, ended: false });
    track.append(v);
    s.prepend(track);
    s.append(by);
    v.onplaying = () => {
      if (active !== run) return;
      s.classList.add("rolling");
      if (r.kind === "signal") s.classList.add("projecting");
    };
    v.ontimeupdate = () => {
      if (active !== run || r.kind === "loop" || run.ended) return;
      if (v.currentTime >= v.duration - 2.55) fade(s, v);
    };
    v.onerror = () => {
      if (active === run) drop();
    };
    v.onended = () => {
      if (active === run) drop();
    };
    try {
      v.src = url(s.id);
      v.play().catch(() => {
        if (active === run) drop();
      });
    } catch (_) {
      drop();
    }
  }
  function sync() {
    if (document.hidden || !cinema.hidden || state.still) {
      drop();
      return;
    }
    if (!active) show(sections[current]);
  }
  document.addEventListener("visibilitychange", sync);
  new MutationObserver(sync).observe(cinema, {
    attributes: true,
    attributeFilter: ["hidden"],
  });
  new MutationObserver(sync).observe(document.body, {
    attributes: true,
    attributeFilter: ["class"],
  });
  return { show };
})();
