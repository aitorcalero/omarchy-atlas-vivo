import os, json
from pathlib import Path
from functools import lru_cache

root = Path(__file__).parent / "i18n"
config = Path(
    os.environ.get(
        "OMARCHY_LANGUAGE_FILE",
        Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
        / "omarchy/language",
    )
)


def current():
    try:
        return config.read_text().strip()
    except OSError:
        return os.getenv("LANG", "en").split(".")[0].replace("_", "-")


@lru_cache(maxsize=60)
def catalog(code):
    if code.startswith("es"):
        code = "es-MX"
    for key in (code, code.split("-")[0], "en"):
        if not key.replace("-", "").isalnum():
            continue
        file = root / (key + ".json")
        if file.is_file():
            return json.loads(file.read_text())


lang = current()
t = catalog(lang).__getitem__


def name(p):
    return t("name" + str(int(p.name[:2])))
