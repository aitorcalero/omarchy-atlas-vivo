from pathlib import Path
import subprocess as sp, tempfile

base = Path(__file__).resolve().parent
cache = base / "paletas"
state = base / "paleta.txt"
colors = {
    "Atlas": ["#050e18", "#123046", "#62dfc8"],
    "Rojos": ["#150912", "#471523", "#93262e", "#e4513a", "#ffc59a"],
    "Ocres": ["#140f0b", "#382316", "#805025", "#cd8735", "#ffe1a0"],
    "Verdes": ["#04140f", "#0e3525", "#24623b", "#68ac5b", "#d4f29a"],
    "Azules": ["#050e21", "#102950", "#17538e", "#3d9bda", "#b2eafa"],
}


def saved():
    s = state.read_text().strip() if state.exists() else "Atlas"
    return s if s in colors else "Atlas"


def remember(s):
    tmp = state.with_suffix(".tmp")
    tmp.write_text(s)
    tmp.replace(state)


def source(p):
    return base / "fondos" / p.name if p.parent.parent == cache else p


def render(p, s, small=False):
    if s == "Atlas" and not small:
        return p
    folder = cache / (("mini-" if small else "") + s)
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / p.name
    if out.exists() and out.stat().st_mtime_ns >= p.stat().st_mtime_ns:
        return out
    cmd = ["magick", p]
    if small:
        cmd += ["-resize", "960x540"]
    if s != "Atlas":
        cmd += [
            "-channel",
            "G",
            "-separate",
            "+channel",
            "-level",
            "5%,89%,1.65",
            "-colorspace",
            "sRGB",
            "(",
            "-size",
            "1x1",
            *["xc:" + c for c in colors[s]],
            "-append",
            "-filter",
            "Catrom",
            "-resize",
            "1x1024!",
            ")",
            "-clut",
        ]
    with tempfile.TemporaryDirectory(dir=folder) as d:
        tmp = Path(d) / "color.jpg"
        sp.run(cmd + ["-quality", "95", tmp], check=True, timeout=40)
        tmp.replace(out)
    return out


import tomllib

themes = {s: "Atlas " + ("Nocturno" if s == "Atlas" else s) for s in colors}


def themefile(s):
    return (
        Path.home()
        / ".config/omarchy/themes"
        / themes[s].lower().replace(" ", "-")
        / "colors.toml"
    )


def palette(s):
    return tomllib.loads(themefile(s).read_text())
