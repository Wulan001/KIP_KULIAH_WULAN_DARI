
import json
from pathlib import Path

def load_rules(path="rules_config.json"):
    p = Path(path)

    if not p.exists():
        raise FileNotFoundError(
            f"Konfigurasi tidak ditemukan: {p}"
        )

    return json.loads(
        p.read_text(encoding="utf-8")
    )

def triangular(x, a, b, c):
    x, a, b, c = map(float, (x, a, b, c))

    if x < a or x > c:
        return 0.0

    if x == b:
        return 1.0

    if x < b:
        return 1.0 if b == a else max(
            0.0, min(1.0, (x-a)/(b-a))
        )

    return 1.0 if c == b else max(
        0.0, min(1.0, (c-x)/(c-b))
    )

def trapezoidal(x, a, b, c, d):
    x, a, b, c, d = map(float, (x, a, b, c, d))

    if x < a or x > d:
        return 0.0

    if b <= x <= c:
        return 1.0

    if x < b:
        return 1.0 if b == a else max(
            0.0, min(1.0, (x-a)/(b-a))
        )

    return 1.0 if d == c else max(
        0.0, min(1.0, (d-x)/(d-c))
    )

def membership(x, shape):
    t = str(shape.get("type", "")).lower()
    p = shape.get("params", [])

    if t == "triangle" and len(p) == 3:
        return triangular(x, *p)

    if t == "trapezoid" and len(p) == 4:
        return trapezoidal(x, *p)

    raise ValueError(
        f"Konfigurasi membership tidak valid: {shape}"
    )
