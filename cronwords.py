"""Explain a 5-field cron expression in plain English."""
import re, sys, argparse

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
ALIAS_M = {m[:3].upper(): i + 1 for i, m in enumerate(MONTHS)}
ALIAS_D = {d[:3].upper(): i for i, d in enumerate(DAYS)}
SPECIAL = {"@yearly": "0 0 1 1 *", "@annually": "0 0 1 1 *", "@monthly": "0 0 1 * *", "@weekly": "0 0 * * 0", "@daily": "0 0 * * *", "@midnight": "0 0 * * *", "@hourly": "0 * * * *"}

def _num(tok, alias):
    t = tok.upper()
    if t in alias:
        return alias[t]
    if not re.fullmatch(r"[0-9]{1,4}", tok):
        raise ValueError(f"bad cron value: {tok[:20]}")
    return int(tok)

def _ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

def _join(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]

def _field(f, lo, hi, alias, name_fn, unit):
    """Return a phrase for one field, or None when it is '*'."""
    if f in ("*", "?"):
        return None
    parts = []
    for p in f.split(","):
        m = re.fullmatch(r"(\*|[A-Za-z0-9]+(?:-[A-Za-z0-9]+)?)(?:/([0-9]{1,4}))?", p, re.ASCII)
        if not m:
            raise ValueError(f"bad cron field: {f}")
        base, step = m.groups()
        if step is not None and int(step) < 1:
            raise ValueError(f"step must be at least 1: {f[:30]}")
        if base == "*":
            if not step:
                return None
            si = int(step)
            parts.append(f"every {si} {unit}s" if si != 1 else f"every {unit}")
            continue
        if "-" in base:
            a, b = (_num(x, alias) for x in base.split("-"))
            top = 7 if alias is ALIAS_D else hi
            if not (lo <= a <= top and lo <= b <= top):
                raise ValueError(f"range {base} out of range {lo}-{hi}")
            if a > b:
                raise ValueError(f"range start is after end: {base}")
            rng = f"{name_fn(a)} through {name_fn(b)}"
            parts.append(f"every {int(step)} {unit}s from {rng}" if step else rng)
        else:
            v = _num(base, alias)
            if not lo <= v <= hi and not (alias is ALIAS_D and v == 7):
                raise ValueError(f"value {v} out of range {lo}-{hi}")
            parts.append(f"every {step} {unit}s starting at {name_fn(v)}" if step else name_fn(v))
    return _join(parts)

def explain(expr):
    expr = SPECIAL.get(expr.strip().lower(), expr.strip())
    if len(expr) > 200:
        raise ValueError("expression too long")
    f = expr.split()
    if len(f) != 5:
        raise ValueError("expected 5 fields: minute hour day-of-month month day-of-week")
    mi, ho, dom, mon, dow = f
    if re.fullmatch(r"[0-9]+", mi) and re.fullmatch(r"[0-9]+", ho):
        h, m = int(ho), int(mi)
        if not (0 <= h <= 23 and 0 <= m <= 59):
            raise ValueError("hour or minute out of range")
        when = f"at {h:02d}:{m:02d}"
    else:
        pm = _field(mi, 0, 59, {}, str, "minute")
        ph = _field(ho, 0, 23, {}, str, "hour")
        if pm is None and ph is None: when = "every minute"
        elif ph is None and mi.isdigit(): when = f"at minute {int(mi)} of every hour"
        elif ph is None: when = pm
        elif pm is None: when = f"every minute during hour {ph}" if not ho.isdigit() else f"every minute from {int(ho):02d}:00 to {int(ho):02d}:59"
        else: when = (pm if pm.startswith("every") else f"at minute {pm}") + (f", {ph}" if ph.startswith("every") else f", during hour {ph}")
    out = [when]
    d = _field(dom, 1, 31, {}, _ordinal_wrap, "day")
    w = _field(dow, 0, 7, ALIAS_D, lambda v: DAYS[v % 7], "day")
    mo = _field(mon, 1, 12, ALIAS_M, lambda v: MONTHS[v - 1], "month")
    if d: out.append(f"on the {d} of the month" if re.fullmatch(r"[\d,]+", dom) else f"on {d} of the month")
    if w: out.append(f"on {w}" if not d else f"and on {w}")
    if mo: out.append(f"in {mo}")
    if not (d or w or mo) and ho not in ("*", "?"):
        out.append("every day")
    return " ".join(out)

def _ordinal_wrap(v):
    return _ordinal(v)

def main(argv=None):
    ap = argparse.ArgumentParser(prog="cronwords")
    ap.add_argument("expr", nargs="+", help='cron expression, quoted: "*/15 9-17 * * MON-FRI"')
    a = ap.parse_args(argv)
    try:
        print(explain(" ".join(a.expr)))
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
