from paleta import source
import json, math, subprocess as sp, datetime, tempfile, fcntl, sys, os
from pathlib import Path

base = Path(__file__).resolve().parent
rows = json.loads((base / "lugares.json").read_text())
places = {
    base / "fondos" / f"{i:02}-{row[0]}.jpg": row for i, row in enumerate(rows, 1)
}
link = Path.home() / ".local/state/omarchy/current/background"


def fav(p):
    return base / (p.stem + ".fav")


def toggle(p):
    if fav(p).exists():
        fav(p).unlink()
    else:
        fav(p).touch()


def url(p):
    name, y, x, z, *m = places[p]
    return f"https://www.arcgis.com/apps/mapviewer/index.html?center={x},{y}&level={6 if m else 13}&basemap=satellite"


def renew():
    with open(base / "refresh.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        candidates = [
            p
            for p, v in places.items()
            if len(v) == 5 and not fav(p).exists() and p != source(link.resolve())
        ]
        if not candidates:
            return

        def priority(p):
            attempt = base / (p.stem + ".attempt")
            return max(
                p.stat().st_mtime if p.exists() else 0,
                attempt.stat().st_mtime if attempt.exists() else 0,
            )

        p = min(candidates, key=priority)
        (base / (p.stem + ".attempt")).touch()
        name, y, x, z, month = places[p]
        X = 6378137 * math.radians(x)
        Y = 6378137 * math.asinh(math.tan(math.radians(y)))
        bbox = ",".join(
            str(round(v)) for v in [X - 600000, Y - 337500, X + 600000, Y + 337500]
        )
        day = 8 if not p.exists() else (8 + int(p.stat().st_mtime) % 19)
        date = str(
            datetime.date(2025, 1, 1)
            + datetime.timedelta(
                days=8
                * ((datetime.date(2025, month, day).timetuple().tm_yday - 1) // 8)
            )
        )
        endpoint = f"https://gibs.earthdata.nasa.gov/wms/epsg3857/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1&LAYERS=MODIS_Terra_L3_SurfaceReflectance_Bands143_8Day&TIME={date}&STYLES=&FORMAT=image/jpeg&SRS=EPSG:3857&BBOX={bbox}&WIDTH=3840&HEIGHT=2160"
        with tempfile.TemporaryDirectory(dir=base) as d:
            raw = Path(d) / "source.jpg"
            out = Path(d) / "image.jpg"
            sp.run(
                [
                    "curl",
                    "-fsS",
                    "--max-time",
                    "55",
                    "--max-filesize",
                    "16000000",
                    "-o",
                    raw,
                    endpoint,
                ],
                check=True,
            )
            if raw.read_bytes()[:3] != bytes.fromhex("ffd8ff"):
                raise ValueError("JPEG")
            info = sp.check_output(
                ["magick", "identify", "-ping", "-format", "%m:%wx%h", raw], text=True
            )
            if info != "JPEG:3840x2160":
                raise ValueError(info)
            avg, dev, black = map(
                float,
                sp.check_output(
                    [
                        "magick",
                        raw,
                        "-resize",
                        "320x180!",
                        "-colorspace",
                        "gray",
                        "-format",
                        "%[fx:mean] %[fx:standard_deviation] ",
                        "-write",
                        "info:",
                        "-threshold",
                        "1%",
                        "-format",
                        "%[fx:1-mean]",
                        "info:",
                    ],
                    text=True,
                ).split(),
            )
            if dev < 0.025 or black > 0.85 or avg > 0.89:
                raise ValueError("Cobertura insuficiente")
            sp.run(
                [
                    "magick",
                    raw,
                    "-colorspace",
                    "gray",
                    "-contrast-stretch",
                    "0.5%x0.5%",
                    "-gamma",
                    "0.85",
                    "-colorspace",
                    "sRGB",
                    "(",
                    "-size",
                    "1x1",
                    "xc:#050e18",
                    "xc:#0b1927",
                    "xc:#123046",
                    "xc:#206060",
                    "xc:#62dfc8",
                    "-append",
                    "-filter",
                    "Catrom",
                    "-resize",
                    "1x1024!",
                    ")",
                    "-clut",
                    "-gravity",
                    "southeast",
                    "-font",
                    "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf",
                    "-pointsize",
                    "23",
                    "-fill",
                    "#c5dce5",
                    "-undercolor",
                    "#08131fce",
                    "-annotate",
                    "+40+36",
                    f"  {name.upper()}   /   NASA GIBS · Terra MODIS · 8 d · {date}  ",
                    "-quality",
                    "94",
                    out,
                ],
                check=True,
                timeout=35,
            )
            with open(base / "lock", "w") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                if p != source(link.resolve()) and not fav(p).exists():
                    out.replace(p)
                    print(p)


if __name__ == "__main__":
    renew()
