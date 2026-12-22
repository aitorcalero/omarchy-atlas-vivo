from datetime import datetime, UTC
from mundo import places
import vivo

for p in places:
    for month in (1, 7):
        now = datetime(2026, month, 1, 12, 0, tzinfo=UTC)
        assert vivo.clock(p, now) == vivo.sun(p, now).local.strftime("%H:%M") + " local"
assert vivo.clock(list(places)[20], now) == "17:45 local"
print("26 zonas, invierno y verano")
