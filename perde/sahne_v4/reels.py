"""Sessiz, kare sınırında döngüye giren sahne filmleri."""

import os
import json
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

root = Path(os.environ["R"])
out = root / "reels"
out.mkdir(exist_ok=True)
films = {
    "eye": (
        "Kameralı Adam · 1929",
        "https://commons.wikimedia.org/wiki/File:Man_with_a_Movie_Camera_(1929)_by_Dziga_Vertov.webm",
        "Dziga Vertov • 1929",
    ),
    "camera": (
        "Kameralı Adam · 1929",
        "https://commons.wikimedia.org/wiki/File:Man_With_A_Movie_Camera_(Dziga_Vertov,_1929).webm",
        "Dziga Vertov • 1929",
    ),
    "train": (
        "General · 1926",
        "https://commons.wikimedia.org/wiki/File:The_General_(1926).webm",
        "The General • Clyde Bruckman ve Buster Keaton • 1926",
    ),
    "tears": (
        "Tears of Steel · 2012",
        "https://mango.blender.org/download/",
        "(CC) Blender Foundation | mango.blender.org • CC BY 3.0 • 2012",
    ),
    "orbit": ("NASA / JPL-Caltech", "https://svs.gsfc.nasa.gov/14619/", "NASA/JPL-Caltech/R. Hurt (IPAC)"),
    "grid": ("NASA / JPL-Caltech", "https://svs.gsfc.nasa.gov/14619/", "NASA/JPL-Caltech/R. Hurt (IPAC)"),
    "hole": (
        "NASA / Goddard",
        "https://svs.gsfc.nasa.gov/13326/",
        "NASA’s Goddard Space Flight Center / Jeremy Schnittman",
    ),
}
# Saniye cinsinden ilk kare, kaynak süresi, oynatma süresi, döngü türü.
cuts = [
    ("acilis", "orbit", 0.2, 14.4, 16, "loop"),
    ("niyet", "eye", 134.40, 16.9, 20, "loop"),
    ("youtube", "tears", 45.8, 5.1, 10, "loop"),
    ("zaman", "train", 1398.1, 9.38, 12, "loop"),
    ("graf", "tears", 215.8, 5.4, 7, "signal"),
    ("perm", "train", 929.4, 7.6, 11, "loop"),
    ("pop", "eye", 189.7, 3.8, 8, "loop"),
    ("kesif", "eye", 171.24, 3.05, 7, "loop"),
    ("harita", "grid", 0.2, 8.5, 7, "signal"),
    ("demo", "eye", 230.3, 2.55, 6, "loop"),
    ("dongu", "hole", 0.2, 4.9, 8, "loop"),
    ("son", "camera", 4014.35, 2.38, 9, "ending"),
]


def render(row):
    key, src, start, length, seconds, kind = row
    target = out / (key + ".mp4")
    source = next(
        root.glob(src + (".mov" if src == "tears" else ".webm*" if src in ("eye", "train", "camera") else ".mp4"))
    )
    w, h = (
        (1920, 800)
        if src == "tears"
        else (1440, 1080)
        if src in ("eye", "train")
        else (960, 720)
        if src == "camera"
        else (1920, 1080)
    )
    # Yalnızca kesilen parçayı çözüp, döngü ek yerinde 1 saniyelik çapraz geçiş uygula.
    rate = seconds / length
    vf = f"[0:v]setpts=(PTS-STARTPTS)*{rate},fps=24,scale={w}:{h},setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=0.20,trim=end_frame={seconds * 24},settb=1/24,setpts=N"
    if kind == "loop":
        vf += f",split=2[a][b];[a]trim=start_frame=24,setpts=PTS-STARTPTS[rest];[b]trim=end_frame=24,setpts=PTS-STARTPTS[head];[rest][head]xfade=transition=fade:duration=1:offset={seconds - 2},format=yuv420p"
    vf += "[v]"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-y",
            "-threads",
            "3",
            "-ss",
            str(start),
            "-t",
            str(length),
            "-i",
            str(source),
            "-filter_complex_threads",
            "2",
            "-filter_complex",
            vf,
            "-map",
            "[v]",
            "-an",
            "-map_metadata",
            "-1",
            "-vcodec",
            "libx264",
            "-threads",
            "4",
            "-crf",
            "23",
            "-maxrate",
            "2400k",
            "-bufsize",
            "4200k",
            "-preset",
            "veryfast",
            "-g",
            "48",
            "-movflags",
            "+faststart",
            str(target),
        ],
        check=True,
    )
    probe = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=codec_type,nb_frames,width,height",
                "-of",
                "json",
                str(target),
            ]
        )
    )["streams"]
    assert (
        len(probe) == 1
        and probe[0]["codec_type"] == "video"
        and int(probe[0]["nb_frames"]) == (seconds - int(kind == "loop")) * 24
    ), (key, probe)
    print(key, probe, flush=True)
    label, url, credit = films[src]
    return dict(
        key=key,
        source=src,
        credit=credit,
        label=label,
        url=url,
        kind=kind,
        start=start,
        length=length,
        duration=seconds - int(kind == "loop"),
    )


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as workers:
        data = list(workers.map(render, cuts))
    (out / "reels.json").write_text(json.dumps(data, ensure_ascii=False, indent=2))
