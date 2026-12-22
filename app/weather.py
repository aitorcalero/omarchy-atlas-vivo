from mundo import places, base
from pathlib import Path
import time, json, subprocess, fcntl

flag = base / "weather.on"


def parse(data, now):
    row = data["current"]
    v = row["temperature_2m"]
    if (
        data["current_units"]["temperature_2m"] == "°C"
        and type(v) in (float, int)
        and -95 <= v <= 65
        and -90 <= now - row["time"] < 1800
    ):
        return f"{v:.0f} °C"
    return ""


def temperature(p):
    if not flag.exists():
        return ""
    _, lat, lon, *_ = places[p]
    now = time.time()
    root = Path.home() / ".cache/atlas-vivo"
    root.mkdir(parents=True, exist_ok=True)
    file = root / (p.name[:2] + ".json")
    with open(file.with_suffix(".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            cached = json.loads(file.read_text())
        except (OSError, ValueError):
            cached = {}
        if cached.get("next", 0) <= now:
            url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m&timeformat=unixtime&cell_selection=nearest"
            cached["next"] = now + 180
            try:
                data = json.loads(
                    subprocess.check_output(
                        [
                            "curl",
                            "-qfsS",
                            "--max-time",
                            "5",
                            "--max-filesize",
                            "16384",
                            url,
                        ],
                        timeout=7,
                    )
                )
                if parse(data, now):
                    cached = dict(next=(int(now) // 900 + 1) * 900, data=data)
            except (
                subprocess.SubprocessError,
                OSError,
                ValueError,
                TypeError,
                KeyError,
            ):
                pass
            file.write_text(json.dumps(cached))
        try:
            return parse(cached["data"], now)
        except (ValueError, KeyError, TypeError):
            return ""
