
import json
from pathlib import Path

def load_rules(path="rules_config.json"):
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(path)

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def triangular(x, a, b, c):
    x, a, b, c = map(float, (x, a, b, c))

    if x < a or x > c:
        return 0.0

    if x == b:
        return 1.0

    if x < b:
        return 1.0 if b == a else max(0.0, (x-a)/(b-a))

    return 1.0 if c == b else max(0.0, (c-x)/(c-b))


def trapezoidal(x, a, b, c, d):
    x, a, b, c, d = map(float, (x, a, b, c, d))

    if x < a or x > d:
        return 0.0

    if b <= x <= c:
        return 1.0

    if a <= x < b:
        return 1.0 if a == b else max(0.0, (x-a)/(b-a))

    if c < x <= d:
        return 1.0 if c == d else max(0.0, (d-x)/(d-c))

    return 0.0


def membership(x, konfigurasi):
    tipe = str(konfigurasi.get("type", "")).lower()
    params = konfigurasi.get("params", [])

    if tipe == "triangle" and len(params) == 3:
        return triangular(x, *params)

    if tipe == "trapezoid" and len(params) == 4:
        return trapezoidal(x, *params)

    raise ValueError("Konfigurasi membership tidak valid.")
