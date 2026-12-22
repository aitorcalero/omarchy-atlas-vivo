import vivo
from language import t
from paleta import themes, themefile, source, render, saved, remember
import sys, subprocess as sp, os, fcntl, time
from pathlib import Path

base = Path(__file__).resolve().parent
photos = sorted((base / "fondos").glob("*.jpg"))
link = Path.home() / ".local/state/omarchy/current/background"
minutes = [5, 15, 30, 60, 180]


def unit(n):
    return f"atlas-aereo@{n}.timer"


def ctl(*args):
    return sp.run(
        ["systemctl", "--user", *args], capture_output=True, text=True, check=True
    ).stdout.strip()


def interval(n):
    if n not in [0, *minutes]:
        raise ValueError(n)
    for i in minutes:
        if (
            Path.home()
            / ".config/systemd/user/graphical-session.target.wants"
            / unit(i)
        ).is_symlink():
            ctl("disable", "--now", unit(i))
    if n:
        ctl("enable", "--now", unit(n))
    sp.run(["notify-send", "Atlas aéreo", f"{n} min" if n else t("paused")])


def choose(p, tone, live):
    return vivo.sun(p).tone if live else tone


def change(mode, tone=None, live=None):
    with open(base / "lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        current = source(link.resolve())
        if mode in ("auto", "solar") and current not in photos:
            return
        if mode == "solar":
            if not vivo.flag.exists():
                return
            mode = current
        active = sp.check_output(["omarchy", "theme", "current"], text=True).strip()
        if active not in themes.values() and not tone:
            if mode != "auto":
                sp.run(["notify-send", "Atlas aéreo", "→ Atlas Nocturno"])
            return
        if mode == "original":
            target = link.parent / "theme/backgrounds/1-isohipsas.jpg"
        elif isinstance(mode, Path) and mode in photos:
            target = mode
        elif mode.isdigit():
            target = photos[int(mode)]
        else:
            target = (
                photos[(photos.index(current) + 1) % len(photos)]
                if current in photos
                else photos[0]
            )
        tone = tone or next(k for k, v in themes.items() if v == active)
        if live is None:
            live = vivo.flag.exists()
        if mode != "original":
            tone = choose(target, tone, live)
            target = vivo.card(target, tone) if live else render(target, tone)
        else:
            live = False
        previous = link.resolve()

        def switch(name):
            sp.run(
                ["omarchy", "theme", "set", name],
                env=dict(os.environ, OMARCHY_THEME_SKIP_BACKGROUND="1"),
                stdin=sp.DEVNULL,
                check=True,
            )

        def background(path):
            if path == link.resolve():
                return
            sp.run(["omarchy", "theme", "bg", "set", str(path)], check=True)
            for _ in range(80):
                if link.resolve() == path:
                    return
                time.sleep(0.1)
            raise RuntimeError("No se pudo confirmar el fondo")

        def layer(*args):
            try:
                sp.run(
                    [
                        "qs",
                        "ipc",
                        "-p",
                        str(base / "Atlas.qml"),
                        "call",
                        "atlas",
                        *args,
                    ],
                    timeout=2,
                    check=True,
                    stdout=sp.DEVNULL,
                )
                return True
            except (OSError, sp.SubprocessError):
                return False

        fading = previous != target and current in photos and previous.is_file()
        if fading and layer("hold", str(previous)):
            time.sleep(0.12)
        try:
            if active != themes[tone]:
                switch(themes[tone])
            if (link.parent / "theme/colors.toml").read_bytes() != themefile(
                tone
            ).read_bytes():
                raise RuntimeError("Tema no confirmado")
            background(target)
            if saved() != tone:
                remember(tone)
            if live and not vivo.flag.exists():
                vivo.flag.touch()
            if not live:
                vivo.flag.unlink(missing_ok=True)
        except Exception:
            if active != themes[tone]:
                switch(active)
            if previous.is_file():
                background(previous)
            raise
        finally:
            if fading:
                layer("finish")
            elif mode != "solar":
                layer("refresh")


def menu():
    os.execl(sys.executable, sys.executable, str(base / "panel.py"))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "menu":
        menu()
    elif cmd.startswith("time="):
        interval(int(cmd[5:]))
    else:
        change(cmd)
