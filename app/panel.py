import vivo, weather, language
from language import t
from paleta import palette, source, render, saved, colors
from concurrent.futures import ThreadPoolExecutor
import gi
from mundo import places, link, fav, toggle, url, sp, base

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib
from mapas import change, interval, minutes, unit, ctl

unitname = "atlas-mundo.timer"


def build(app):
    if app.get_active_window():
        app.get_active_window().present()
        return
    if language.lang in ("ar", "he", "fa", "ur"):
        Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
    win = Gtk.ApplicationWindow(application=app, title="Atlas aéreo")
    css = Gtk.CssProvider()

    def tint(s):
        c = palette(s)
        css.load_from_data(
            (
                """window {background:%(background)s;color:%(foreground)s;}
        button,dropdown {background:%(lighter_background)s;color:%(light_foreground)s;border-radius:9px;}
        button:hover {background:%(selection)s;}
        button.primary,button.primary:hover {background:%(accent)s;color:%(dark_background)s;font-weight:bold;}
        .title {font-size:21px;font-weight:bold;color:%(accent)s;}
        .small {font-size:12px;color:%(foreground)s;}"""
                % c
            ).encode()
        )

    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 600)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    scroll = Gtk.ScrolledWindow(
        propagate_natural_height=True, max_content_height=945, min_content_width=560
    )
    scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scroll.set_child(box)
    win.set_child(scroll)
    for side in ["top", "bottom", "start", "end"]:
        getattr(box, "set_margin_" + side)(20)

    def add(w, parent=box, style=None):
        if style:
            w.add_css_class(style)
        parent.append(w)
        return w

    def row():
        return add(Gtk.Box(spacing=10))

    def label(t, style=None, parent=box):
        return add(Gtk.Label(label=t, xalign=0), parent, style)

    def btn(parent, text, fn, style=None):
        b = add(Gtk.Button(label=text, hexpand=True), parent, style)
        b.connect("clicked", lambda *_: fn())
        return b

    paths = [p for p in places if p.exists()]
    current = source(link.resolve())
    title = label("", "title")
    coords = label("")
    pic = add(Gtk.Picture(can_shrink=True))
    pic.set_size_request(480, 185)
    pic.set_content_fit(Gtk.ContentFit.CONTAIN)
    credit = label("", "small")
    bar = row()
    sel = add(Gtk.DropDown(hexpand=True), bar)

    def chosen():
        return paths[sel.get_selected()]

    def show(*_):
        if sel.get_selected() >= len(paths):
            return
        p = chosen()
        n, y, x, z, *m = places[p]
        title.set_text(
            language.name(p)
            + "  ·  "
            + (
                t("active")
                if p == source(link.resolve())
                and tone() == saved()
                and live.get_active() == vivo.flag.exists()
                else t("preview")
            )
        )
        coords.set_text(
            f"{abs(y):.3f}° {'N' if y >= 0 else 'S'}   {abs(x):.3f}° {'E' if x >= 0 else 'W'}    ·    ≈ {z} m    ·    WGS 84"
        )
        credit.set_text(
            ("NASA GIBS · Terra MODIS" if m else "IGN · PNOA MA")
            + "    /    Open-Meteo · Copernicus DEM"
        )
        solar()
        if live.get_active() and not buttons[tone()].get_active():
            buttons[tone()].set_active(True)
            return
        tint(tone())
        preview(p, tone())
        star.set_label("★ " + t("saved") if fav(p).exists() else "☆ " + t("favorite"))

    def populate(p):
        paths.sort(key=lambda i: (not fav(i).exists(), i.name))
        sel.set_model(
            Gtk.StringList.new(
                [("★  " if fav(i).exists() else "") + language.name(i) for i in paths]
            )
        )
        sel.set_selected(paths.index(p) if p in paths else 0)
        show()

    def save():
        p = chosen()
        toggle(p)
        populate(p)

    pool = ThreadPoolExecutor(2)

    def preview(p, s):
        def done(job):
            if p == chosen() and s == tone():
                if job.exception():
                    title.set_text(t("error"))
                else:
                    pic.set_filename(str(job.result()))
            return False

        pool.submit(render, p, s, True).add_done_callback(
            lambda job: GLib.idle_add(done, job)
        )

    live = add(Gtk.CheckButton(label="Atlas Vivo   ·   " + t("live")))
    live.set_active(vivo.flag.exists())
    sky = add(Gtk.DrawingArea(content_width=480, content_height=112))

    def draw(_, c, w, h):
        c.set_source_surface(vivo.sky(chosen(), tone()), (w - 480) / 2, 0)
        c.paint()

    sky.set_draw_func(draw)
    sky.set_tooltip_text(
        "Natural Earth   /   " + t("rise") + " · " + t("Mediodía") + " · " + t("set")
    )
    countdown = label("", "small")
    note = label("", "small")
    note.set_wrap(True)
    note.set_max_width_chars(55)
    meteo = add(Gtk.CheckButton(label=t("weather") + "   ·   Open-Meteo   /   °C"))
    meteo.set_active(weather.flag.exists())

    def toggle_weather(b):
        if b.get_active():
            weather.flag.touch()
        else:
            weather.flag.unlink(missing_ok=True)
        sp.Popen(
            ["qs", "ipc", "-p", str(base / "Atlas.qml"), "call", "atlas", "refresh"]
        )
        solar()

    meteo.connect("toggled", toggle_weather)
    request = 0

    def solar():
        nonlocal request
        request += 1
        token = request
        p = chosen()
        s = vivo.sun(p)
        h, m = divmod(s.remaining, 60)
        countdown.set_text(
            f"{t(s.phase)}   ·   {t('set') if s.event == s.setting else t('rise')}  −{h} h {m:02} min"
        )

        def display(temp):
            if token == request:
                note.set_text(
                    t("local")
                    + "  "
                    + vivo.clock(p)[:5]
                    + ("   ·   " + temp if temp else "")
                    + "   ·   "
                    + vivo.fact(p)
                )
            return False

        display("")
        note.set_visible(live.get_active())
        sky.queue_draw()
        if live.get_active() and meteo.get_active():

            def load():
                if token == request:
                    GLib.idle_add(display, weather.temperature(p))

            pool.submit(load)
        strip.set_sensitive(not live.get_active())

    def refresh():
        if not win.get_visible():
            return False
        if live.get_active() and not buttons[tone()].get_active():
            show()
        else:
            solar()
        return True

    GLib.timeout_add_seconds(30, refresh)

    strip = row()
    strip.set_homogeneous(False)
    buttons = {}

    def tone():
        return (
            vivo.sun(chosen()).tone
            if live.get_active()
            else next((k for k, b in buttons.items() if b.get_active()), saved())
        )

    for i, (name, shades) in enumerate(colors.items()):
        b = add(Gtk.ToggleButton(label=name if not i else t(name)), strip)
        b.set_name("tone" + str(i))
        if buttons:
            b.set_group(next(iter(buttons.values())))
        buttons[name] = b
    style = Gtk.CssProvider()
    style.load_from_data(
        (
            "".join(
                f"#tone{i} {{ background: linear-gradient(to right,{c[0]},{c[len(c) // 2]}); color:white; border-bottom: 5px solid {c[-2] if i else c[-1]}; padding:7px; }} #tone{i}:checked {{ outline: 2px solid white; outline-offset:1px; }}"
                for i, c in enumerate(colors.values())
            )
        ).encode()
    )
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), style, 610)
    buttons[saved()].set_active(True)
    for b in buttons.values():
        b.connect("toggled", lambda b: show() if b.get_active() else None)
    star = btn(bar, "☆ " + t("favorite"), save)
    populate(current)
    sel.connect("notify::selected", show)
    live.connect("toggled", show)
    actions = row()

    def apply():
        def finish(job):
            win.set_sensitive(True)
            if job.exception():
                title.set_text(t("error"))
            else:
                show()
            return False

        win.set_sensitive(False)
        title.set_text(t("busy"))
        pool.submit(change, chosen(), tone(), live.get_active()).add_done_callback(
            lambda job: GLib.idle_add(finish, job)
        )

    btn(actions, t("apply"), apply, "primary")
    btn(actions, t("open"), lambda: sp.Popen(["xdg-open", url(chosen())]))
    rot = row()
    label(t("rotate"), None, rot)
    opts = [0] + minutes
    active = ctl("list-units", "atlas-aereo@*.timer", "--state=active", "--no-legend")
    idx = next((i for i, n in enumerate(opts) if unit(n) in active), 0)
    choice = add(
        Gtk.DropDown.new_from_strings([t("paused")] + [f"{n} min" for n in minutes]),
        rot,
    )
    choice.set_hexpand(True)
    choice.set_selected(idx)
    choice.connect("notify::selected", lambda *_: interval(opts[choice.get_selected()]))
    check = add(Gtk.CheckButton(label=t("nasa")))
    check.set_active(
        sp.run(["systemctl", "--user", "is-enabled", "--quiet", unitname]).returncode
        == 0
    )
    check.connect(
        "toggled",
        lambda c: ctl("enable" if c.get_active() else "disable", "--now", unitname),
    )

    def back():
        choice.set_selected(0)
        change("original")
        win.close()

    btn(box, t("back"), back)
    win.present()


app = Gtk.Application(application_id="es.aitor.AtlasAereo")
app.connect("activate", build)
app.run([])
