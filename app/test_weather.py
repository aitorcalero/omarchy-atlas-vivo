from weather import parse

c = {
    "current": {"time": 1000, "temperature_2m": -2.6},
    "current_units": {"temperature_2m": "°C"},
}
assert parse(c, 1100) == "-3 °C"
assert parse(c, 2901) == ""
for v in [None, "<img>", 150, True]:
    c["current"]["temperature_2m"] = v
    assert not parse(c, 1100)
