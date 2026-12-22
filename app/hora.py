from mundo import source, link, places
from vivo import clock, flag, palette, fact
from paleta import saved
from language import name, t
from weather import temperature
import json

path = link.resolve()
p = source(path)
if flag.exists() and p in places:
    c = palette(saved())

    def display(temp):
        details = (
            t("local")
            + "  "
            + clock(p)[:5]
            + ("    ·    " + temp + "  ·  Open-Meteo" if temp else "")
        )
        print(
            json.dumps(
                dict(
                    title=name(p),
                    details=details,
                    accent=c["accent"],
                    bg="#e8" + c["background"][1:],
                    fg=c["foreground"],
                    fact=fact(p),
                )
            ),
            flush=True,
        )

    display("")
    temp = temperature(p)
    if link.resolve() != path:
        print("{}")
    elif temp:
        display(temp)
else:
    print("{}")
