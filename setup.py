"""Install one component per command. No sudo, network or live desktop changes."""

from pathlib import Path
import sys, shutil, tempfile, os

src = Path(__file__).resolve().parent
home = Path.home()
config = home / ".config"
base = config / "omarchy/themes"
app = home / ".local/share/atlas-aereo"
plugin = config / "omarchy/plugins/aitor.mapas"
units = config / "systemd/user"
marker = ".atlas-vivo-install"


def check(p):
    if p.is_symlink() or p.exists():
        raise SystemExit(f"Will not overwrite: {p}")


def owned(p):
    return not p.is_symlink() and (p / marker).is_file()


def install(targets):
    for p in targets:
        check(p)
    done = []
    try:
        for p, q in targets.items():
            p.parent.mkdir(parents=True, exist_ok=True)
            if q.is_file():
                with p.open("xb") as f:
                    done.append(p)
                    f.write(q.read_bytes())
                continue
            p.mkdir()
            done.append(p)
            if p == app:
                for name in [
                    "Atlas.qml",
                    "land.json",
                    "lugares.json",
                    "i18n",
                    "fondos",
                    *[f.name for f in q.glob("*.py")],
                ]:
                    f = q / name
                    if f.is_dir():
                        shutil.copytree(f, p / name)
                    else:
                        shutil.copyfile(f, p / name)
                (p / "solar.on").touch()
            elif p == plugin:
                shutil.copytree(q, p, dirs_exist_ok=True)
            else:
                shutil.copyfile(q / "colors.toml", p / "colors.toml")
                shutil.copytree(src / "backgrounds", p / "backgrounds")
            (p / marker).touch()
    except BaseException:
        for p in reversed(done):
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
        raise


def remove(targets):
    current = home / ".local/state/omarchy/current"
    for p, q in targets.items():
        if p.is_symlink() or not (
            owned(p) if q.is_dir() else p.is_file() and p.read_bytes() == q.read_bytes()
        ):
            raise SystemExit(f"Not managed or modified: {p}")
        if (current / "background").resolve().is_relative_to(p) or (
            p.parent == base
            and (current / "theme/colors.toml").exists()
            and (current / "theme/colors.toml").read_bytes()
            == (p / "colors.toml").read_bytes()
        ):
            raise SystemExit("Switch to a different theme and background first")
        if p.parent == units and any(
            units.glob("*.wants/" + p.name.replace("@.", "@*."))
        ):
            raise SystemExit("Disable Atlas units first")
    root = home / ".local/state/atlas-backups"
    root.mkdir(parents=True, exist_ok=True)
    dest = Path(tempfile.mkdtemp(dir=root))
    print("Archived:", dest)
    for p in targets:
        shutil.move(p, dest / p.name)


if len(sys.argv) != 2 or sys.argv[1] not in (
    "theme",
    "live",
    "remove-theme",
    "remove-live",
):
    raise SystemExit("Usage: setup.py theme | live | remove-live | remove-theme")
cmd = sys.argv[1]
night = base / "atlas-nocturno"
if cmd.endswith("theme"):
    if cmd.startswith("remove") and owned(app):
        raise SystemExit("Remove live first")
    targets = {night: src / "themes" / night.name}
else:
    if cmd == "live" and not owned(night):
        raise SystemExit("Install theme first")
    targets = {app: src / "app", plugin: src / "aitor.mapas"}
    targets.update(
        {
            base / q.name: q
            for q in (src / "themes").glob("atlas-*")
            if q.name != night.name
        }
    )
    targets.update({units / q.name: q for q in (src / "units").glob("atlas-*")})
(remove if cmd.startswith("remove") else install)(targets)
