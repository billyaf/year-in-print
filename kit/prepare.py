"""Turns data.csv + content.json + theme.json into one checked book.json for InDesign."""
import calendar
import csv
import datetime as dt
import json
import re
from pathlib import Path

MONTHS = {
    "en": "January February March April May June July August September October November December".split(),
    "id": "Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember".split(),
}
FIELDS = {"language": str, "thresholds": list, "pattern": str, "publisher": str, "title": str, "kind": str, "gap_label": str,
          "contents_title": str, "contents": list, "about": str, "opener_title": str, "opener_text": str,
          "finding_title": str, "finding_text": str, "numbers": list, "chart_label": str, "days_title": str, "days_text": str,
          "groups_title": str, "groups": list, "closing": str, "colophon": str}
COLOURS = ["paper", "ink", "muted", "primary", "primary_dark", "primary_light", "accent", "accent_dark", "accent_light"]


class BookError(ValueError):
    pass


def read_days(path):
    rows = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        if not r.fieldnames or not {"date", "value"} <= set(r.fieldnames):
            raise BookError("data.csv needs two columns named date and value.")
        for row in r:
            try:
                day, value = dt.date.fromisoformat((row["date"] or "").strip()), float(row["value"])
            except (ValueError, TypeError):
                raise BookError(f"data.csv line {r.line_num}: expected a date like 2026-01-31 and a number, got {row['date']!r}, {row['value']!r}.")
            if not 0 <= value < float("inf"):
                raise BookError(f"data.csv line {r.line_num}: values must be 0 or more.")
            if day in rows:
                raise BookError(f"data.csv line {r.line_num}: {day} appears twice.")
            rows[day] = value
    if not rows or not any(rows.values()):
        raise BookError("data.csv has no value above 0.")
    years = {d.year for d in rows}
    if len(years) > 1:
        raise BookError(f"data.csv covers more than one year: {sorted(years)}.")
    year = years.pop()
    days = [dt.date(year, 1, 1) + dt.timedelta(i) for i in range(366 if calendar.isleap(year) else 365)]
    missing = [d for d in days if d not in rows]
    if missing:
        raise BookError(f"data.csv misses {len(missing)} day(s), the first is {missing[0]}. Write 0 only if the value really was 0.")
    return year, [(d, rows[d]) for d in days]


def longest_gap(values):
    best, start, i = 0, 0, 0
    while i < len(values):
        j = i
        while j < len(values) and values[j] == 0:
            j += 1
        if j - i > best:
            best, start = j - i, i
        i = max(j, i + 1)
    return best, start


def half_up(x):
    return int(x + .5 + 1e-9)


def number(x, lang):
    s = f"{x:,.0f}" if x >= 1000 or float(x).is_integer() else f"{x:,.1f}"
    return s.translate(str.maketrans(",.", ".,")) if lang == "id" else s


def facts(year, days, thresholds, lang):
    names, values = MONTHS[lang], [v for _, v in days]
    months = [sum(v for d, v in days if d.month == m + 1) for m in range(12)]
    order = sorted(range(12), key=lambda m: -months[m])
    total, peak = sum(values), max(range(len(values)), key=values.__getitem__)
    gap, gap_start = longest_gap(values)
    a, b = thresholds
    top6 = round(100 * sum(months[m] for m in order[:6]) / total)
    n = lambda x: number(x, lang)
    whole = lambda x: n(half_up(x)) if x >= 10 else n(x)
    words = dict(year=year, days_in_year=len(days), total=n(half_up(total)), active_days=sum(v > 0 for v in values),
                 zero_days=sum(v == 0 for v in values), gap=gap, peak=n(values[peak]), peak_date=f"{days[peak][0].day} {names[days[peak][0].month - 1]}",
                 top_month=names[order[0]], top_month_total=whole(months[order[0]]), low_month=names[order[-1]], low_month_total=whole(months[order[-1]]),
                 top6=top6, rest6=100 - top6, low_days=sum(0 < v < a for v in values), mid_days=sum(a <= v < b for v in values), high_days=sum(v >= b for v in values),
                 threshold_1=n(a), threshold_2=n(b))
    shape = dict(days=[[d.month - 1, d.day, v] for d, v in days], months=months, month_labels=[whole(m) if m < 1 else n(half_up(m)) for m in months],
                 quiet=sorted(order[6:]), peak=values[peak], gap=gap, gap_start=gap_start, month_names=[x[:3] for x in names])
    return {k: str(v) for k, v in words.items()}, shape


def fill(x, words, where="content.json"):
    if isinstance(x, list):
        return [fill(v, words, where) for v in x]
    if isinstance(x, dict):
        return {k: fill(v, words, f"{where}: {k}") for k, v in x.items()}
    if not isinstance(x, str):
        return x

    def word(m):
        if m[1] not in words:
            raise BookError(f"{where}: unknown word {{{m[1]}}}. Known words: {', '.join(sorted(words))}.")
        return words[m[1]]
    return re.sub(r"\{(\w+)\}", word, x)


def luminance(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]
    return .2126 * r + .7152 * g + .0722 * b


def contrast(a, b):
    a, b = sorted((luminance(a), luminance(b)))
    return (b + .05) / (a + .05)


def load(folder):
    folder = Path(folder)
    for n in ("data.csv", "content.json", "theme.json"):
        if not (folder / n).exists():
            raise BookError(f"{folder / n} is missing.")
    try:
        content, theme = (json.loads((folder / n).read_text("utf-8")) for n in ("content.json", "theme.json"))
    except json.JSONDecodeError as e:
        raise BookError(f"A JSON file in {folder} has a typing mistake: {e}")
    for k, t in FIELDS.items():
        if not isinstance(content.get(k), t):
            raise BookError(f"content.json: {k} is missing or is not a {t.__name__}.")
    if content["language"] not in MONTHS:
        raise BookError(f"content.json: language must be one of {', '.join(MONTHS)}.")
    if content["pattern"] not in ("ripple", "contour"):
        raise BookError("content.json: pattern must be ripple or contour.")
    t = content["thresholds"]
    if len(t) != 2 or not 0 < t[0] < t[1]:
        raise BookError("content.json: thresholds needs two rising numbers above 0.")
    for k, size in (("numbers", 2), ("groups", 3)):
        if len(content[k]) != 3 or any(len(x) != size for x in content[k]):
            raise BookError(f"content.json: {k} needs 3 rows of {size} texts.")
    if not 1 <= len(content["contents"]) <= 4 or any(len(x) != 2 for x in content["contents"]):
        raise BookError("content.json: contents needs 1 to 4 rows of 2 texts.")
    for k in COLOURS:
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(theme.get(k, ""))):
            raise BookError(f"theme.json: {k} must be a colour like #1c49c4.")
    year, days = read_days(folder / "data.csv")
    words, shape = facts(year, days, t, content["language"])
    warnings = [f"White text on {k} has a contrast of only {contrast('#ffffff', theme[k]):.1f}. Pick a darker {k}."
                for k in ("primary", "accent") if contrast("#ffffff", theme[k]) < 3]
    small = "white" if contrast("#ffffff", theme["accent"]) >= 4.5 else "ink"
    colours = {k: [int(theme[k][i:i + 2], 16) for i in (1, 3, 5)] for k in COLOURS} | {"white": [255, 255, 255]}
    return dict(content=fill(content, words), colours=colours, small_on_accent=small, **shape), theme, words, warnings
