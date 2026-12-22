from datetime import datetime, UTC, timedelta
from zoneinfo import ZoneInfo
from math import *
from types import SimpleNamespace
from mundo import places, base
from paleta import palette
import cairo, json, textwrap

flag = base / "solar.on"
zones = """Europe/Madrid Europe/Madrid Europe/Madrid Atlantic/Canary Europe/Madrid Europe/Madrid Africa/Cairo America/La_Paz Africa/Khartoum America/Phoenix Africa/Windhoek Australia/Adelaide Asia/Qatar Africa/Cairo Asia/Ulaanbaatar America/Santiago Asia/Shanghai Africa/Gaborone America/Argentina/Rio_Gallegos Africa/Nairobi Asia/Kathmandu America/Denver Asia/Aqtau Indian/Antananarivo Europe/Rome America/Mazatlan""".split()


def sun(p, now=None):
    n, y, x, *_ = places[p]
    zone = ZoneInfo(zones[int(p.name[:2]) - 1])
    now = (now or datetime.now(UTC)).astimezone(UTC)

    def events(day):
        start = datetime(day.year, day.month, day.day, tzinfo=UTC)
        g = tau * (day.timetuple().tm_yday - 1) / 365
        eq = 229.18 * (
            0.000075
            + 0.001868 * cos(g)
            - 0.032077 * sin(g)
            - 0.014615 * cos(2 * g)
            - 0.040849 * sin(2 * g)
        )
        dec = (
            0.006918
            - 0.399912 * cos(g)
            + 0.070257 * sin(g)
            - 0.006758 * cos(2 * g)
            + 0.000907 * sin(2 * g)
            - 0.002697 * cos(3 * g)
            + 0.00148 * sin(3 * g)
        )
        lat = radians(y)
        half = timedelta(
            minutes=4
            * degrees(
                acos(
                    (cos(radians(90.833)) - sin(lat) * sin(dec)) / (cos(lat) * cos(dec))
                )
            )
        )
        noon = start + timedelta(minutes=720 - 4 * x - eq)
        return noon - half, noon, noon + half, dec, eq

    local = now.astimezone(zone)
    rise, noon, setting, dec, eq = events(local)
    f = (now - rise) / (setting - rise)
    phase, tone = (
        ("Noche", "Atlas")
        if not 0 <= f < 1
        else ("Amanecer", "Rojos")
        if f < 0.13
        else ("Mañana", "Verdes")
        if f < 0.34
        else ("Mediodía", "Azules")
        if f < 0.78
        else ("Atardecer", "Ocres")
    )
    event = (
        rise
        if now < rise
        else setting
        if now < setting
        else events(local + timedelta(days=1))[0]
    )
    remaining = ceil((event - now).total_seconds() / 60)
    sub = 180 - (now.hour * 60 + now.minute + eq) / 4
    return SimpleNamespace(**locals())


from language import t


def clock(p, now=None):
    zone = ZoneInfo(zones[int(p.name[:2]) - 1])
    return (now or datetime.now(UTC)).astimezone(zone).strftime("%H:%M") + " local"


def fact(p):
    return t("fact" + str(int(p.name[:2])))


def ink(c, color, a=1):
    c.set_source_rgba(*(i / 255 for i in bytes.fromhex(color[1:])), a)


# Natural Earth, land 1:110m (public domain).
from functools import lru_cache


@lru_cache(maxsize=1)
def land():
    return json.loads((base / "land.json").read_text())["features"]


def sky(p, tone):
    s = sun(p)
    colors = palette(tone)
    acc = colors["accent"]
    fg = colors["foreground"]
    bg = colors["darker_background"]
    img = cairo.ImageSurface(cairo.FORMAT_ARGB32, 480, 112)
    c = cairo.Context(img)
    ink(c, bg)
    c.paint()
    c.save()
    c.rectangle(0, 0, 224, 112)
    c.clip()
    ink(c, acc, 0.62)
    for feature in land():
        for ring in feature["geometry"]["coordinates"]:
            for x, y in ring:
                c.line_to(112 + x * 112 / 180, 56 - y * 56 / 90)
            c.close_path()
        c.fill()
    for i in range(224):
        h = (
            56
            - atan(-cos(radians(i * 360 / 224 - 180 - s.sub)) / tan(s.dec)) * 112 / pi
        )
        c.rectangle(i, 0 if s.dec < 0 else h, 1, h if s.dec < 0 else 112 - h)
    ink(c, bg, 0.72)
    c.fill()
    ink(c, fg, 0.7)
    c.set_line_width(1)
    for i in range(224):
        c.line_to(
            i,
            56
            - atan(-cos(radians(i * 360 / 224 - 180 - s.sub)) / tan(s.dec)) * 112 / pi,
        )
    c.stroke()
    c.restore()

    def dot(x, y):
        c.arc(x, y, 4.5, 0, tau)
        ink(c, "#ffcb64")
        c.fill_preserve()
        ink(c, bg)
        c.set_line_width(1.5)
        c.stroke()

    dot(112 + s.x * 112 / 180, 56 - s.y * 56 / 90)

    def text(x, y, t, col=fg):
        ink(c, col)
        c.set_font_size(12)
        c.move_to(x, y)
        c.show_text(t)

    text(240, 20, f"{s.local:%H:%M}", acc)
    ink(c, fg, 0.35)
    c.move_to(245, 72)
    c.line_to(458, 72)
    c.stroke()

    def point(f):
        return 245 + 213 * f, 72 - 36 * sin(pi * f)

    for i in range(101):
        c.line_to(*point(i / 100))
    ink(c, acc, 0.75)
    c.stroke()
    if 0 <= s.f <= 1:
        dot(*point(s.f))
    for x, d in [(238, s.rise), (334, s.noon), (423, s.setting)]:
        text(x, 92, d.astimezone(s.zone).strftime("%H:%M"))
    return img


# The localized card is now a separate Wayland layer.
def card(p, tone):
    from paleta import render

    return render(p, tone)
