import json, pathlib
from language import catalog

for lang in json.loads(
    pathlib.Path("/usr/share/omarchy/default/i18n/locales.json").read_text()
):
    c = catalog(lang)
    assert set(c) == set(catalog("en")) and len(c) >= 74 and all(c.values()), lang
    assert c["hint"] != catalog("en")["hint"] or lang == "en", lang
assert catalog("es-MX")["active"] == "Fondo activo"
assert catalog("unknown") == catalog("en")
