from mundo import places, link, source
from datetime import datetime, UTC
import vivo

p = list(places)[2]
assert [
    vivo.sun(p, datetime(2026, 12, 22, h, tzinfo=UTC)).tone for h in (1, 8, 10, 12, 16)
] == ["Atlas", "Rojos", "Verdes", "Azules", "Ocres"]
for q in places:
    s = vivo.sun(q)
    assert s.rise < s.noon < s.setting and s.remaining > 0
print(len(places), vivo.sun(p).tone)
for q in places:
    assert vivo.fact(q)
assert source(vivo.card(p, "Azules")) == p
import mapas

assert (
    mapas.choose(p, "Ocres", True) == vivo.sun(p).tone
    and mapas.choose(p, "Ocres", False) == "Ocres"
)
assert vivo.sky(p, "Azules").get_width() == 480
import mundo

assert "source" not in mundo.renew.__code__.co_varnames
