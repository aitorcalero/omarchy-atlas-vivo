#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
export HOME=$(mktemp -d)
trap 'rm -rf -- "$HOME"' EXIT
export XDG_CONFIG_HOME=$HOME/.config OMARCHY_LANGUAGE_FILE=$HOME/lang
unset DBUS_SESSION_BUS_ADDRESS XDG_RUNTIME_DIR
python=/usr/bin/python3
$python setup.py theme
test -f "$HOME/.config/omarchy/themes/atlas-nocturno/backgrounds/1-isohipsas.jpg"
test ! -e "$HOME/.local/share/atlas-aereo"
$python setup.py live
app=$HOME/.local/share/atlas-aereo
test ! -e "$app/weather.on"
if $python setup.py live; then exit 1; fi
( cd "$app"; for t in test_*.py; do $python "$t"; done
$python -c 'from mundo import places; from mapas import photos;assert sorted(places)==photos; print(len(photos),"offline")'
for lang in $(jq -r 'keys[]' /usr/share/omarchy/default/i18n/locales.json); do
 printf '%s' "$lang" > "$HOME/lang"
 $python -c 'from language import *;assert (root/(lang+".json")).exists(); assert t("active")==json.loads((root/(lang+".json")).read_text())["active"]'
done )
$python setup.py remove-live
$python setup.py remove-theme
test ! -e "$app"
test ! -e "$HOME/.config/omarchy/themes/atlas-nocturno"
$python setup.py theme
mkdir -p "$app"; touch "$app/private"
if $python setup.py live; then exit 1; fi
test -f "$app/private"
echo PASS
