"""
PollMath - Election and Poll Simulator (Python version)

Run:
    pip install flask numpy scipy
    python app.py
Then open http://127.0.0.1:5000

All parties are fictional. This is a learning tool, not a forecast.
Everything (simulation, statistics, charts) is computed in Python on the server.
"""
import csv
import html
import io
import math
import os
import random
import urllib.request
from collections import Counter
from datetime import datetime

import numpy as np
from flask import Flask, Response, redirect, request
from scipy import stats as st

app = Flask(__name__)

# ----------------------------------------------------------------- constants
PARTIES = ["Comet Party", "River Party", "Mountain Party"]
CHOICES = PARTIES + ["Undecided"]
COLORS = ["#d6457f", "#1f77d0", "#c98500", "#8b8ea0"]
SEATS, MAJORITY, VOTERS = 101, 51, 1000
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "responses.csv")
LABEL = {"interest": "Interest score", "news": "News hours per week", "age": "Age"}
FIELDS = ["time", "party", "area", "age", "news_hours", "interest"]

# ----------------------------------------------------------------- state
# One shared state: this app is meant to run on your own computer.
S = {
    "s": [40, 35, 15, 10], "swing": 8, "tilt": 8,
    "src": "practice", "practice": [], "live": [], "imported": [],
    "night": None, "mc": None, "polls": None, "msg": "", "link": "",
}


def esc(x):
    return html.escape(str(x))


def pct(v):
    return f"{100 * v:.1f}%"


def fmt(v, d=3):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "not defined"
    if v in (math.inf, -math.inf):
        return "∞" if v > 0 else "−∞"
    return str(round(float(v), d)).rstrip("0").rstrip(".") if "." in str(round(float(v), d)) else str(round(float(v), d))


def fmtp(p):
    return "< 0.0001" if p < 0.0001 else f"{p:.4f}"


def color_of(name):
    return COLORS[CHOICES.index(name)] if name in CHOICES else COLORS[3]


def shares():
    v = S["s"]
    t = sum(v)
    return [x / t for x in v] if t else [0.25] * 4


# ----------------------------------------------------------------- data records
def clean(o):
    """Validate one record, return a clean dict or None."""
    try:
        age = float(o.get("age", ""))
        news = float(o.get("news", ""))
        interest = float(o.get("interest", ""))
    except (TypeError, ValueError):
        return None
    area = next((a for a in ("Urban", "Rural") if a.lower() == str(o.get("area") or "").strip().lower()), None)
    choice = str(o.get("choice") or "").strip()[:40]
    choice = next((c for c in CHOICES if c.lower() == choice.lower()), choice)
    if not choice or not area or not (18 <= age <= 120) or not (0 <= news <= 168) or not (1 <= interest <= 10):
        return None
    return {"time": str(o.get("time") or "")[:40], "choice": choice, "area": area,
            "age": age, "news": news, "interest": interest}


def fake_response(rng):
    area = "Urban" if rng.random() < 0.5 else "Rural"
    p = shares()
    gap = min(S["tilt"] / 100, p[0], p[1])
    move = gap if area == "Urban" else -gap
    p[0] += move
    p[1] -= move
    u, acc, i = rng.random(), 0, 0
    for i, v in enumerate(p):
        acc += v
        if u < acc:
            break
    news = int(rng.random() * 21)
    interest = round(2.5 + 0.3 * news + (rng.random() + rng.random() + rng.random() - 1.5) * 3)
    return {"time": datetime.now().isoformat(timespec="seconds"), "choice": CHOICES[i], "area": area,
            "age": 18 + int(rng.random() * 58), "news": news, "interest": max(1, min(10, interest))}


def make_practice(n=200, seed=2026):
    rng = random.Random(seed)
    S["practice"] = [fake_response(rng) for _ in range(n)]


def load_live():
    S["live"] = []
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, newline="", encoding="utf-8") as f:
            S["live"] = [r for r in map(row_from_dict, csv.DictReader(f)) if r]


def save_live():
    with open(DATA_FILE, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for r in S["live"]:
            w.writerow([r["time"], r["choice"], r["area"], r["age"], r["news"], r["interest"]])


def row_from_dict(d):
    d = {(k or "").strip().lower().replace(" ", "_"): (v or "").strip() for k, v in d.items()}
    return clean({"choice": d.get("party") or d.get("choice"), "area": d.get("area"), "age": d.get("age"),
                  "news": d.get("news_hours") or d.get("news"), "interest": d.get("interest"),
                  "time": d.get("time") or d.get("timestamp")})


def read_csv_text(text):
    rows = [r for r in map(row_from_dict, csv.DictReader(io.StringIO(text.strip()))) if r]
    return rows


def rows_now():
    return S[S["src"]]


def choices_now(rows):
    extra = sorted({r["choice"] for r in rows} - set(CHOICES))
    base = [c for c in CHOICES if any(r["choice"] == c for r in rows)] if S["src"] == "imported" and rows else CHOICES
    return base + extra


# ----------------------------------------------------------------- simulation
def election(support, swing, rng=None):
    """Simulate 101 seats. Returns (votes[101,3], winners[101])."""
    rng = rng or np.random.default_rng()
    base = np.array(support, float)
    base /= base.sum()
    national = 0.02 * rng.standard_normal(3)                 # a swing shared by every seat
    P = base + national + swing * rng.standard_normal((SEATS, 3))   # plus local swing
    P = np.where(base > 0, np.clip(P, 0, None), 0)
    tot = P.sum(1, keepdims=True)
    P = np.where(tot > 0, P / np.where(tot > 0, tot, 1), base)
    votes = np.array([rng.multinomial(VOTERS, p) for p in P])
    top = votes.max(1)
    winners = np.array([rng.choice(np.flatnonzero(v == m)) for v, m in zip(votes, top)])
    return votes, winners


def won_counts(winners):
    return [int(x) for x in np.bincount(winners, minlength=3)]


def headline(won):
    i = max(range(3), key=lambda k: won[k])
    if won[i] >= MAJORITY:
        return f"{PARTIES[i]} wins a majority with {won[i]} seats"
    if sum(1 for v in won if v == won[i]) > 1:
        return f"Hung assembly: tie for the most seats at {won[i]}"
    return f"Hung assembly: {PARTIES[i]} leads with {won[i]} seats, short of {MAJORITY}"


def voting_support():
    p = S["s"][:3]
    return p if sum(p) > 0 else None


# ----------------------------------------------------------------- statistics
def describe(a):
    a = np.asarray(a, float)
    n = len(a)
    mean = a.mean()
    sum_abs = np.abs(a - mean).sum()
    sum_sq = ((a - mean) ** 2).sum()
    vals, counts = np.unique(a, return_counts=True)
    modes = [] if (len(vals) > 1 and (counts == counts.max()).all()) else list(vals[counts == counts.max()])
    return {"n": n, "sum": a.sum(), "mean": mean, "median": float(np.median(a)), "modes": modes,
            "min": a.min(), "max": a.max(), "sum_abs": sum_abs, "sum_sq": sum_sq,
            "mean_dev": sum_abs / n, "pop_var": sum_sq / n, "pop_sd": math.sqrt(sum_sq / n),
            "s_var": sum_sq / (n - 1) if n > 1 else math.nan,
            "s_sd": math.sqrt(sum_sq / (n - 1)) if n > 1 else math.nan}


def bivariate(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    n = len(x)
    mx, my = x.mean(), y.mean()
    sxx, syy, sxy = ((x - mx) ** 2).sum(), ((y - my) ** 2).sum(), ((x - mx) * (y - my)).sum()
    if n < 2 or sxx == 0 or syy == 0:
        return None
    r = max(-1, min(1, sxy / math.sqrt(sxx * syy)))
    b = sxy / sxx
    return {"n": n, "mx": mx, "my": my, "sxx": sxx, "syy": syy, "sxy": sxy, "cov": sxy / (n - 1),
            "r": r, "r2": r * r, "b": b, "a": my - b * mx}


def pvalue(stat, tail, cdf):
    if tail == "greater":
        return cdf(-stat)
    if tail == "less":
        return cdf(stat)
    return min(1.0, 2 * cdf(-abs(stat)))


def one_prop(x, n, p0, tail):
    p = x / n
    se = math.sqrt(p0 * (1 - p0) / n)
    z = (p - p0) / se
    return {"p": p, "se": se, "stat": z, "pvalue": pvalue(z, tail, st.norm.cdf)}


def two_prop(x1, n1, x2, n2, tail):
    p1, p2, pooled = x1 / n1, x2 / n2, (x1 + x2) / (n1 + n2)
    se = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    if se == 0:
        return None
    z = (p1 - p2) / se
    return {"p1": p1, "p2": p2, "pooled": pooled, "se": se, "stat": z, "pvalue": pvalue(z, tail, st.norm.cdf)}


def mean_test(a, mu0, tail):
    d = describe(a)
    if not d["s_sd"] > 0:
        return None
    se = d["s_sd"] / math.sqrt(d["n"])
    t = (d["mean"] - mu0) / se
    df = d["n"] - 1
    return {"d": d, "se": se, "stat": t, "df": df, "pvalue": pvalue(t, tail, lambda v: st.t.cdf(v, df))}


def strength(r):
    a = abs(r)
    word = "almost no" if a < 0.1 else "a weak" if a < 0.3 else "a moderate" if a < 0.5 else "a strong" if a < 0.8 else "a very strong"
    return word + (" " + ("positive" if r > 0 else "negative") if a >= 0.1 else "") + " linear relationship"


# ----------------------------------------------------------------- SVG helpers
def seats_svg(won, centre, caption):
    spots = []
    for row, count in enumerate([13, 17, 20, 24, 27]):
        for k in range(count):
            ang = math.pi * (1 - k / (count - 1))
            rad = 100 + row * 25
            spots.append((ang, rad, 210 + rad * math.cos(ang), 210 - rad * math.sin(ang)))
    spots.sort(key=lambda s: (-s[0], s[1]))
    owner = [-1] * SEATS
    left = [0] * won[0] + [2] * won[2]
    for i, p in enumerate(left):
        owner[i] = p
    for i in range(won[1]):
        owner[SEATS - 1 - i] = 1
    circles = "".join(
        f'<circle cx="{s[2]:.1f}" cy="{s[3]:.1f}" r="8.4" fill="{COLORS[o] if o >= 0 else "#4a3f86"}">'
        f'<title>{PARTIES[o] if o >= 0 else "Not yet won"}</title></circle>' for s, o in zip(spots, owner))
    return (f'<svg viewBox="0 0 420 222" role="img" aria-label="Seats: '
            + ", ".join(f"{PARTIES[i]} {won[i]}" for i in range(3)) + f'" style="width:100%;height:auto">{circles}'
            f'<text x="210" y="188" text-anchor="middle" font-size="29" font-weight="800" fill="#fff">{esc(centre)}</text>'
            f'<text x="210" y="208" text-anchor="middle" font-size="12" fill="#c9c1f2">{esc(caption)}</text></svg>')


def hbars(groups, maxv=None):
    """groups = [(label, [(value, colour), ...])]; values are percentages."""
    maxv = maxv or max([v for _, s in groups for v, _ in s] + [1]) * 1.15
    left, W, bh, gap = 130, 640, 16, 14
    y, out = 8, []
    for label, series in groups:
        gh = bh * len(series)
        out.append(f'<text x="{left - 8}" y="{y + gh / 2 + 4}" text-anchor="end" font-size="13" fill="currentColor">{esc(label)}</text>')
        for v, c in series:
            w = max(0, (W - left - 60) * v / maxv)
            out.append(f'<rect x="{left}" y="{y}" width="{w:.1f}" height="{bh - 3}" rx="4" fill="{c}"/>'
                       f'<text x="{left + w + 6:.1f}" y="{y + bh - 5}" font-size="12" fill="currentColor">{v:.1f}%</text>')
            y += bh
        y += gap
    return f'<svg viewBox="0 0 {W} {y}" style="width:100%;height:auto" role="img">{"".join(out)}</svg>'


def histogram(values, var=None, xlabel="", mean=None, median=None):
    vals = np.asarray(values, float)
    if var == "interest":
        edges = np.arange(0.5, 11, 1.0)
    else:
        lo, hi = vals.min(), vals.max()
        if hi == lo:
            lo, hi = lo - 0.5, hi + 0.5
        edges = np.linspace(lo, hi, 13)
    counts, _ = np.histogram(vals, bins=edges)
    W, H, ml, mr, mt, mb = 640, 270, 46, 14, 14, 46
    pw, ph = W - ml - mr, H - mt - mb
    top = max(counts.max(), 1)
    xs = lambda v: ml + (v - edges[0]) / (edges[-1] - edges[0]) * pw
    o = []
    for t in np.linspace(0, top, 5):
        y = mt + ph - ph * t / top
        o.append(f'<line x1="{ml}" x2="{W - mr}" y1="{y:.1f}" y2="{y:.1f}" stroke="currentColor" opacity=".15"/>'
                 f'<text x="{ml - 6}" y="{y + 4:.1f}" text-anchor="end" font-size="11" fill="currentColor">{t:.0f}</text>')
    for i, c in enumerate(counts):
        x0, x1 = xs(edges[i]), xs(edges[i + 1])
        h = ph * c / top
        o.append(f'<rect x="{x0 + 1:.1f}" y="{mt + ph - h:.1f}" width="{max(1, x1 - x0 - 2):.1f}" height="{h:.1f}" rx="3" fill="#6a4ce2">'
                 f'<title>{edges[i]:.1f} to {edges[i + 1]:.1f}: {c}</title></rect>')
    step = 1 if var == "interest" else 2
    for i in range(0, len(edges), step):
        label = f"{(edges[i] + 0.5):.0f}" if var == "interest" and i < len(edges) - 1 else f"{edges[i]:.1f}".rstrip("0").rstrip(".")
        xpos = xs(edges[i] + 0.5) if var == "interest" else xs(edges[i])
        if var == "interest" and i == len(edges) - 1:
            continue
        o.append(f'<text x="{xpos:.1f}" y="{mt + ph + 16}" text-anchor="middle" font-size="11" fill="currentColor">{label}</text>')
    if mean is not None:
        o.append(f'<line x1="{xs(mean):.1f}" x2="{xs(mean):.1f}" y1="{mt}" y2="{mt + ph}" stroke="#0f9f80" stroke-width="2.5"/>')
    if median is not None:
        o.append(f'<line x1="{xs(median):.1f}" x2="{xs(median):.1f}" y1="{mt}" y2="{mt + ph}" stroke="currentColor" stroke-width="2" stroke-dasharray="6 4"/>')
    o.append(f'<text x="{ml + pw / 2}" y="{H - 8}" text-anchor="middle" font-size="12" fill="currentColor">{esc(xlabel)}</text>')
    return f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" role="img">{"".join(o)}</svg>'


def scatter(x, y, fit, xl, yl):
    x, y = np.asarray(x, float), np.asarray(y, float)
    W, H, ml, mr, mt, mb = 640, 320, 50, 14, 14, 46
    pw, ph = W - ml - mr, H - mt - mb
    pad = lambda lo, hi: (lo - 0.5, hi + 0.5) if hi == lo else (lo - (hi - lo) * .05, hi + (hi - lo) * .05)
    x0, x1 = pad(x.min(), x.max())
    y0, y1 = pad(y.min(), y.max())
    px = lambda v: ml + (v - x0) / (x1 - x0) * pw
    py = lambda v: mt + ph - (v - y0) / (y1 - y0) * ph
    o = []
    for t in np.linspace(y0, y1, 5):
        o.append(f'<line x1="{ml}" x2="{W - mr}" y1="{py(t):.1f}" y2="{py(t):.1f}" stroke="currentColor" opacity=".15"/>'
                 f'<text x="{ml - 6}" y="{py(t) + 4:.1f}" text-anchor="end" font-size="11" fill="currentColor">{t:.1f}</text>')
    for t in np.linspace(x0, x1, 6):
        o.append(f'<text x="{px(t):.1f}" y="{mt + ph + 16}" text-anchor="middle" font-size="11" fill="currentColor">{t:.1f}</text>')
    o += [f'<circle cx="{px(a):.1f}" cy="{py(b):.1f}" r="4.5" fill="#6a4ce2" fill-opacity=".35"/>' for a, b in zip(x, y)]
    ya, yb = fit["a"] + fit["b"] * x0, fit["a"] + fit["b"] * x1
    o.append(f'<line x1="{px(x0):.1f}" y1="{py(ya):.1f}" x2="{px(x1):.1f}" y2="{py(yb):.1f}" stroke="#0f9f80" stroke-width="3" clip-path="url(#c)"/>')
    o.append(f'<defs><clipPath id="c"><rect x="{ml}" y="{mt}" width="{pw}" height="{ph}"/></clipPath></defs>')
    o.append(f'<text x="{ml + pw / 2}" y="{H - 8}" text-anchor="middle" font-size="12" fill="currentColor">{esc(xl)}</text>'
             f'<text x="14" y="{mt + ph / 2}" font-size="12" fill="currentColor" transform="rotate(-90 14 {mt + ph / 2})" text-anchor="middle">{esc(yl)}</text>')
    return f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto" role="img">{"".join(o)}</svg>'


# ----------------------------------------------------------------- HTML helpers
def table(head, rows):
    th = "".join(f"<th>{esc(h)}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="scroll"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def tiles(items):
    return '<div class="tiles">' + "".join(f"<div><small>{esc(k)}</small><b>{esc(v)}</b></div>" for k, v in items) + "</div>"


def select(name, options, current):
    o = "".join(f'<option value="{esc(v)}"{" selected" if str(v) == str(current) else ""}>{esc(l)}</option>' for v, l in options)
    return f'<select name="{name}">{o}</select>'


def party_cards(items, lead=None):
    return '<div class="parties">' + "".join(
        f'<div class="party{" lead" if c == lead else ""}" style="--c:{color_of(c)}"><b>{big}</b><span>{esc(c)}</span><small>{esc(small)}</small></div>'
        for c, big, small in items) + "</div>"


def steps(lines):
    return '<ol class="work">' + "".join(f"<li>{l}</li>" for l in lines) + "</ol>"


CSS = """
:root{--bg:#f3f3fa;--card:#fff;--ink:#1c1a3a;--muted:#575573;--line:#dddcec;--accent:#4b2fb3;--accent-ink:#fff;--soft:#eeeafd;--hero:#251a5e;--warnbg:#fff2cf;--warnink:#664600}
@media(prefers-color-scheme:dark){:root{--bg:#12111d;--card:#1b1a29;--ink:#efeefa;--muted:#aeabc9;--line:#34324a;--accent:#b3a2ff;--accent-ink:#1a1238;--soft:#2a2547;--hero:#221a4f;--warnbg:#3a2f12;--warnink:#f4d88a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 "Trebuchet MS",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:1120px;margin:0 auto;padding:0 20px}h1,h2,h3{font-family:Georgia,"Trebuchet MS",serif;line-height:1.15}
h1{font-size:clamp(2.2rem,5.4vw,3.8rem);margin:0;letter-spacing:-.02em}h2{font-size:1.35rem;margin:0 0 12px}h3{font-size:1.08rem;margin:6px 0 10px}
p{margin:8px 0;max-width:72ch}.muted{color:var(--muted);font-size:.92rem}
.top{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--line)}
.top .wrap{display:flex;align-items:center;gap:20px;min-height:64px}.logo{font:800 1.3rem Georgia,serif;white-space:nowrap}
nav{display:flex;gap:4px;margin-left:auto;overflow-x:auto;padding:8px 0}
nav a{padding:8px 15px;border-radius:999px;color:var(--muted);text-decoration:none;white-space:nowrap}
nav a:hover{background:var(--soft);color:var(--ink)}nav a[aria-current]{background:var(--accent);color:var(--accent-ink)}
.hero{background:var(--hero);color:#fff;padding:52px 0 44px}.hero .wrap{display:grid;grid-template-columns:1fr 1.05fr;gap:40px;align-items:center}
.hero p{color:#c9c1f2;font-size:1.12rem;max-width:44ch;margin:18px 0 26px}.hero figcaption{text-align:center;color:#c9c1f2;font-size:.9rem}.hero figure{margin:0}
@media(max-width:800px){.hero .wrap{grid-template-columns:1fr}}
.btn,button{font:inherit;cursor:pointer;border-radius:999px;padding:10px 20px;border:2px solid var(--accent);background:transparent;color:var(--accent);text-decoration:none;display:inline-block}
button.primary,.btn.primary{background:var(--accent);color:var(--accent-ink)}.hero .btn{border-color:#fff;color:#fff}.hero .btn.primary{background:#fff;color:#251a5e}
.row{display:flex;flex-wrap:wrap;gap:12px;align-items:end;margin:10px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:22px;margin-top:18px;min-width:0}
.stage{background:var(--hero);color:#fff;border-radius:18px;padding:22px;margin-top:18px}.stage .party{color:var(--ink)}.stage p{color:#c9c1f2}
.steps{list-style:none;padding:0;margin:34px 0;display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:28px}
.steps li{border-top:4px solid var(--accent);padding-top:14px}
.split{display:grid;grid-template-columns:minmax(0,340px) minmax(0,1fr);gap:18px;align-items:start}@media(max-width:800px){.split{grid-template-columns:1fr}}
.parties{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;margin-top:14px}
.party{background:var(--card);border:1px solid var(--line);border-left:8px solid var(--c);border-radius:12px;padding:14px 16px}
.party b{display:block;font:800 2rem/1.2 Georgia,serif}.party span{font-weight:700}.party small{display:block;color:var(--muted)}
.party.lead{background:var(--soft);border-color:var(--c);border-width:2px 2px 2px 8px}
.slider{display:block;margin:14px 0}.slider span{display:flex;justify-content:space-between;font-weight:600}input[type=range]{width:100%;accent-color:var(--c,var(--accent))}
label{display:flex;flex-direction:column;gap:4px;font-weight:600;font-size:.92rem}
input,select,textarea{font:inherit;padding:8px 10px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--ink)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:12px 0}
.tiles div{background:var(--soft);border-radius:12px;padding:10px 14px}.tiles small{display:block;color:var(--muted)}.tiles b{font:800 1.4rem Georgia,serif}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.93rem}th,td{padding:7px 10px;border-bottom:1px solid var(--line);text-align:left}
.explain,.banner{background:var(--soft);border-radius:12px;padding:12px 16px;margin-top:12px}.banner.warn{background:var(--warnbg);color:var(--warnink)}
.legend{display:flex;flex-wrap:wrap;gap:16px;font-size:.9rem;color:var(--muted)}.legend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px}
.seg{display:flex;gap:4px;flex-wrap:wrap}.seg a{padding:8px 15px;border-radius:999px;border:1px solid var(--line);text-decoration:none;color:var(--ink)}.seg a[aria-current]{background:var(--ink);color:var(--card)}
.jump a{padding:6px 12px;border:1px solid var(--line);border-radius:999px;text-decoration:none;color:var(--ink);background:var(--card)}
.work{padding-left:20px}.work li{margin:4px 0}.topic{padding-top:28px}.verdict{font:700 1.5rem Georgia,serif;margin:10px 0}
details summary{cursor:pointer;font-weight:700}footer{padding:30px 0;color:var(--muted)}
.ballot{display:flex;gap:10px;flex-wrap:wrap;margin:8px 0}.ballot label{flex-direction:row;align-items:center;border:2px solid var(--c);border-radius:12px;padding:8px 14px}
"""

JS = """
document.querySelectorAll('input[type=range]').forEach(r=>r.addEventListener('input',()=>{const o=document.getElementById('o_'+r.name);if(o)o.textContent=r.value}));
document.querySelectorAll('form.auto').forEach(f=>f.querySelectorAll('select,input').forEach(e=>e.addEventListener('change',()=>{sessionStorage.setItem('y',scrollY);f.submit()})));
const y=sessionStorage.getItem('y');if(y){scrollTo(0,+y);sessionStorage.removeItem('y')}
"""


def layout(body, tab, hero=""):
    links = [("home", "/", "Home"), ("sim", "/simulator", "Simulator"), ("data", "/data", "Vote and data"), ("results", "/results", "Results"), ("assignment", "/assignment", "Assignment Lab")]
    nav = "".join(f'<a href="{u}"{" aria-current=page" if k == tab else ""}>{t}</a>' for k, u, t in links)
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>PollMath: Election and Poll Simulator</title><style>{CSS}</style></head><body>'
            f'<header class="top"><div class="wrap"><div class="logo">PollMath</div><nav>{nav}</nav></div></header>'
            f'{hero}<div class="wrap">{body}<footer><p class="muted">PollMath is a learning simulator with fictional parties. '
            f'It is not connected to official election data and does not forecast real elections.</p></footer></div>'
            f'<script>{JS}</script></body></html>')


def source_bar(tab_url):
    names = [("practice", "Simulated poll"), ("live", "Live votes"), ("imported", "CSV file or link")]
    seg = "".join(f'<a href="{tab_url}?src={k}"{" aria-current=page" if S["src"] == k else ""}>{n}</a>' for k, n in names)
    rows = rows_now()
    note = ""
    if S["src"] != "practice":
        note = '<div class="banner warn">This is not a random sample. People who answer a poll are self-selected, so treat results as a lesson, not a forecast.</div>'
    return (f'<section class="card"><div class="row" style="justify-content:space-between;align-items:center"><div class="seg">{seg}</div>'
            f'<div class="muted">{len(rows)} responses · updated {datetime.now():%H:%M:%S}</div></div>{note}</section>')


# ----------------------------------------------------------------- pages
@app.route("/")
def home():
    rng = np.random.default_rng(7)
    _, w = election([0.45, 0.39, 0.16], 0.08, rng)
    won = won_counts(w)
    hero = (f'<div class="hero"><div class="wrap"><div><h1>Hold an election in your browser</h1>'
            f'<p>Set the support for three fictional parties, count 101 seats, poll the voters, and check every result with statistics.</p>'
            f'<div class="row"><a class="btn primary" href="/simulator">Open the simulator</a><a class="btn" href="/data">Cast a vote</a></div></div>'
            f'<figure>{seats_svg(won, SEATS, "seats counted")}<figcaption>Sample simulated result. {esc(headline(won))}.</figcaption></figure></div></div>')
    body = ('<ol class="steps">'
            '<li><h2>1. Run the election</h2><p>Move the support sliders and watch seats being counted. Repeat it 500 times to find the chance of a majority.</p><a class="btn" href="/simulator">Run an election</a></li>'
            '<li><h2>2. Poll the voters</h2><p>See how much polls differ from the truth, or collect real answers with the voting form.</p><a class="btn" href="/data">Collect votes</a></li>'
            '<li><h2>3. Study the numbers</h2><p>The results page uses probability, averages, deviation, correlation, regression and hypothesis testing to explain the poll.</p><a class="btn" href="/results">See the results</a></li></ol>')
    return layout(body, "home", hero)


@app.route("/simulator", methods=["GET", "POST"])
def simulator():
    if request.method == "POST":
        f = request.form
        old = (list(S["s"]), S["swing"], S["tilt"])
        try:
            S["s"] = [max(0, min(100, int(f.get(f"s{i}", S["s"][i])))) for i in range(4)]
            S["swing"] = max(0, min(20, int(f.get("swing", S["swing"]))))
            S["tilt"] = max(0, min(20, int(f.get("tilt", S["tilt"]))))
        except ValueError:
            pass
        if old != (S["s"], S["swing"], S["tilt"]):
            S["night"] = S["mc"] = S["polls"] = None
            make_practice()
        act, p = f.get("run"), voting_support()
        S["msg"] = ""
        if act in ("election", "mc") and not p:
            S["msg"] = "Give at least one party some support first."
        elif act == "election":
            votes, w = election(p, S["swing"] / 100)
            S["night"] = {"won": won_counts(w), "votes": [int(v) for v in votes.sum(0)]}
        elif act == "mc":
            res = np.array([won_counts(election(p, S["swing"] / 100)[1]) for _ in range(500)])
            S["mc"] = {"res": res, "p": p, "swing": S["swing"]}
        elif act in ("polls", "onepoll"):
            n, party = int(f.get("pollN", 500)), int(f.get("pollParty", 0))
            sh = shares()
            if act == "polls":
                counts = np.random.default_rng().multinomial(n, sh, size=1000)
                top = max(sh[:3])
                first = [i for i in range(3) if abs(sh[i] - top) < 1e-9]
                ahead = None
                if len(first) == 1:
                    L = first[0]
                    ahead = float(np.mean([all(c[L] > c[i] for i in range(3) if i != L) for c in counts]))
                S["polls"] = {"values": 100 * counts[:, party] / n, "p": sh[party], "n": n, "party": party, "ahead": ahead,
                              "leader": PARTIES[first[0]] if len(first) == 1 else None}
            else:
                rng = random.Random()
                S["practice"] = [fake_response(rng) for _ in range(n)]
                S["src"] = "practice"
                return redirect("/results")
        return redirect("/simulator")

    sh, f = shares(), S["s"]
    sliders = "".join(
        f'<label class="slider" style="--c:{COLORS[i]}"><span>{CHOICES[i]}<output id="o_s{i}">{f[i]}</output></span>'
        f'<input type="range" name="s{i}" min="0" max="100" value="{f[i]}"></label>' for i in range(4))
    shown = " · ".join(f"{CHOICES[i]} {pct(sh[i])}" for i in range(4))
    left = (f'<form method="post" class="card"><h2>Set the voters’ mood</h2>{sliders}'
            f'<p class="muted">The four numbers are scaled to total 100% (now: {shown}). Undecided voters do not vote on election day.</p>'
            f'<label class="slider"><span>Local swing between seats<output id="o_swing">{S["swing"]}</output></span><input type="range" name="swing" min="0" max="20" value="{S["swing"]}"></label>'
            f'<label class="slider"><span>Urban and rural gap<output id="o_tilt">{S["tilt"]}</output></span><input type="range" name="tilt" min="0" max="20" value="{S["tilt"]}"></label>'
            f'<p class="muted">The gap is used in polls: it moves support from River to Comet in urban areas, and the other way in rural areas.</p>'
            f'<div class="row"><button class="primary" name="run" value="election">Hold the election</button>'
            f'<button name="run" value="mc">Run 500 elections</button><button name="run" value="save">Save settings</button></div></form>')

    night = S["night"]
    if night:
        won, vt = night["won"], night["votes"]
        tot = sum(vt) or 1
        top = max(won)
        cards = party_cards([(PARTIES[i], won[i], f"{pct(vt[i] / tot)} of votes") for i in range(3)], None)
        cards = cards.replace('class="party"', 'class="party"')
        stage = (f'{seats_svg(won, f"{sum(won)} / {SEATS}", "seats counted")}<div class="verdict">{esc(headline(won))}</div>'
                 f'<p>{tot:,} simulated votes counted.</p>{cards}')
    else:
        stage = (f'{seats_svg([0, 0, 0], SEATS, f"seats, {MAJORITY} for a majority")}'
                 f'<div class="verdict">{esc(S["msg"]) or "Press “Hold the election” to start counting."}</div>')
    right = f'<div class="stage"><h2>Election night</h2>{stage}</div>'
    msg = f'<div class="banner warn">{esc(S["msg"])}</div>' if S["msg"] and not night else ""

    mc = ""
    if S["mc"]:
        res, p = S["mc"]["res"], S["mc"]["p"]
        maj = [(res[:, i] >= MAJORITY).sum() for i in range(3)]
        hung = 500 - sum(maj)
        ds = [describe(res[:, i]) for i in range(3)]
        t = sum(p)
        mc = (party_cards([(PARTIES[i], pct(maj[i] / 500), f"chance of a majority ({maj[i]} of 500)") for i in range(3)])
              + f'<p><b>{pct(hung / 500)}</b> of elections ended in a hung assembly.</p>'
              + table(["Party", "Mean seats", "Median", "Mean deviation", "SD", "Fewest", "Most"],
                      [[PARTIES[i], fmt(ds[i]["mean"], 1), fmt(ds[i]["median"], 1), fmt(ds[i]["mean_dev"], 2), fmt(ds[i]["pop_sd"], 2),
                        int(ds[i]["min"]), int(ds[i]["max"])] for i in range(3)])
              + f'<p class="muted">Based on support of {", ".join(f"{PARTIES[i]} {pct(p[i] / t)}" for i in range(3))} among decided voters, with {S["mc"]["swing"]} points of local swing.</p>')
    mcbox = (f'<div class="card"><h2>What are the chances? Run 500 elections</h2><p>One election can be lucky. Repeating it many times '
             f'estimates probability. Use the “Run 500 elections” button above.</p>{mc}</div>')

    P = S["polls"]
    polls = ""
    if P:
        v, d = P["values"], describe(P["values"])
        se = 100 * math.sqrt(P["p"] * (1 - P["p"]) / P["n"])
        inside = float(np.mean(np.abs(v - 100 * P["p"]) <= 1.96 * se + 1e-9))
        items = [("True support", pct(P["p"])), ("Mean of the polls", fmt(d["mean"], 2) + "%"), ("Median", fmt(d["median"], 2) + "%"),
                 ("SD of the polls", fmt(d["pop_sd"], 2) + " pts"), ("Theory: SE", fmt(se, 2) + " pts"), ("Within ±1.96 SE", pct(inside))]
        if P["ahead"] is not None:
            items.append((f'{P["leader"]} shown ahead', pct(P["ahead"])))
        polls = (tiles(items) + '<div class="legend"><span><i style="background:#0f9f80"></i>Mean (solid line)</span>'
                 '<span><i style="background:currentColor"></i>Median (dashed line)</span><span>Bar height: number of polls</span></div>'
                 + histogram(v, None, f'{CHOICES[P["party"]]}: share found in each poll (%)', d["mean"], d["median"])
                 + f'<div class="explain"><b>Interpretation:</b> With {P["n"]} voters per poll, results for {esc(CHOICES[P["party"]])} ranged from '
                   f'{fmt(d["min"], 1)}% to {fmt(d["max"], 1)}%. {pct(inside)} of polls landed inside the 95% margin of error. '
                   f'Bigger polls cluster more tightly around the truth.</div>')
    pollform = (f'<form method="post" class="card"><h2>Poll lab: can we trust a poll?</h2><p>Take 1,000 separate polls from the same voters and compare '
                f'their answers with the true support set above.</p><div class="row">'
                f'<label>Voters in each poll{select("pollN", [(x, x) for x in (50, 100, 500, 1000, 2000)], (S["polls"] or {}).get("n", 500))}</label>'
                f'<label>Party to watch{select("pollParty", [(i, CHOICES[i]) for i in range(4)], (S["polls"] or {}).get("party", 0))}</label>'
                f'<button class="primary" name="run" value="polls">Run 1,000 polls</button>'
                f'<button name="run" value="onepoll">Analyse one poll of this size</button></div>{polls}</form>')
    body = (f'<div style="margin:30px 0 4px"><h1 style="font-size:2.3rem">Election simulator</h1>'
            f'<p class="muted">Everything here is simulated. The parties are fictional.</p></div>{msg}'
            f'<div class="split">{left}{right}</div>{mcbox}{pollform}')
    return layout(body, "sim")


@app.route("/data", methods=["GET", "POST"])
def data_page():
    if request.args.get("src") in ("practice", "live", "imported"):
        S["src"] = request.args["src"]
    if request.method == "POST":
        f, act = request.form, request.form.get("act")
        S["msg"] = ""
        if act == "vote":
            r = clean({"choice": f.get("choice"), "area": f.get("area"), "age": f.get("age"), "news": f.get("news"),
                       "interest": f.get("interest"), "time": datetime.now().isoformat(timespec="seconds")})
            if r:
                S["live"].append(r)
                save_live()
                S["msg"] = "Response added."
            else:
                S["msg"] = "Please check the values."
            S["src"] = "live"
        elif act == "del_last" and S["live"]:
            S["live"].pop()
            save_live()
        elif act == "del_all":
            S["live"] = []
            save_live()
        elif act == "sim_add":
            rng = random.Random()
            S["practice"] += [fake_response(rng) for _ in range(10)]
            S["practice"] = S["practice"][-1000:]
            S["src"] = "practice"
        elif act == "sim_new":
            make_practice(200, random.randrange(10 ** 6))
            S["src"] = "practice"
        elif act in ("csv_file", "csv_text", "csv_link"):
            try:
                if act == "csv_file":
                    text = request.files["csvfile"].read().decode("utf-8-sig")
                elif act == "csv_text":
                    text = f.get("csvtext", "")
                else:
                    url = f.get("csvurl", "").strip()
                    if not url.lower().startswith(("http://", "https://")):
                        raise ValueError("The link must start with http:// or https://")
                    S["link"] = url
                    with urllib.request.urlopen(url, timeout=10) as resp:
                        text = resp.read(2_000_000).decode("utf-8-sig")
                rows = read_csv_text(text)
                if not rows:
                    raise ValueError("No valid rows. Columns needed: party, area, age, news_hours, interest.")
                S["imported"], S["src"] = rows, "imported"
                S["msg"] = f"Loaded {len(rows)} valid responses."
            except Exception as e:  # show any problem to the user
                S["msg"] = f"Could not load data: {e}"
        return redirect("/data")

    src = S["src"]
    rows = rows_now()
    parts = []
    if src == "practice":
        parts.append('<section class="card"><h2>Simulated poll (made up by the computer)</h2><p>These voters follow the party support you set in the '
                     'Simulator. A link between news hours and interest is built into these numbers on purpose.</p><form method="post" class="row">'
                     '<input type="hidden" name="act" value="sim_add"><button class="primary">Add 10 more simulated voters</button>'
                     '<button name="act" value="sim_new">Make a new poll of 200 voters</button></form></section>')
    if src == "live":
        parts.append(
            '<section class="card"><h2>Cast a vote</h2><form method="post"><input type="hidden" name="act" value="vote">'
            '<fieldset style="border:0;padding:0"><legend><b>Which party do you prefer?</b></legend><div class="ballot">'
            + "".join(f'<label style="--c:{COLORS[i]}"><input type="radio" name="choice" value="{CHOICES[i]}" required>{CHOICES[i]}</label>' for i in range(4))
            + '</div></fieldset><div class="row"><label>Where do you live?<select name="area" required><option value="">Choose</option><option>Urban</option><option>Rural</option></select></label>'
              '<label>Age (18 to 120)<input type="number" name="age" min="18" max="120" step="1" required></label>'
              '<label>Election news (hours per week)<input type="number" name="news" min="0" max="168" step="0.5" required></label>'
              '<label>Interest in election (1 to 10)<input type="number" name="interest" min="1" max="10" step="1" required></label>'
              '<button class="primary">Cast vote</button></div></form>'
              f'<p class="muted">{esc(S["msg"])}</p><form method="post" class="row"><button name="act" value="del_last">Delete latest response</button>'
              '<button name="act" value="del_all">Delete all responses</button></form></section>')
    if src == "imported":
        parts.append(
            '<section class="card"><h2>Load a CSV file</h2><p>The first row must have these column names: <b>party, area, age, news_hours, interest</b>. '
            'Area must be Urban or Rural.</p><form method="post" enctype="multipart/form-data" class="row"><input type="hidden" name="act" value="csv_file">'
            '<input type="file" name="csvfile" accept=".csv,text/csv" required><button class="primary">Load file</button></form>'
            '<p class="muted">Or paste CSV text here:</p><form method="post"><input type="hidden" name="act" value="csv_text">'
            '<textarea name="csvtext" rows="5" style="width:100%"></textarea><div class="row"><button class="primary">Load pasted text</button></div></form>'
            f'<p>{esc(S["msg"])}</p></section>'
            '<section class="card"><h2>Fetch a CSV link</h2><p>Example: a Google Sheet that collects form answers, published to the web as CSV. '
            'Python downloads the link each time you press the button.</p><p class="muted">Anyone with a published link can read that sheet, so do not collect names, phone numbers or emails.</p>'
            f'<form method="post" class="row"><input type="hidden" name="act" value="csv_link"><label style="flex:1;min-width:240px">CSV link'
            f'<input type="url" name="csvurl" value="{esc(S["link"])}" placeholder="https://..."></label><button class="primary">Fetch / refresh</button></form></section>')
    parts.append('<section class="card"><h2>Export</h2><div class="row"><a class="btn primary" href="/export.csv">Export data (CSV for Excel)</a>'
                 '<a class="btn" href="/report.txt">Export statistics report (TXT)</a></div></section>')
    last = rows[-20:][::-1]
    parts.append('<section class="card"><h2>Latest responses</h2>' + (table(["Time", "Party", "Area", "Age", "News h/wk", "Interest"],
                 [[r["time"][11:19] or "-", r["choice"], r["area"], fmt(r["age"], 0), fmt(r["news"], 1), fmt(r["interest"], 0)] for r in last])
                 if last else "<p>No responses yet.</p>") + "</section>")
    body = ('<div style="margin:30px 0 4px"><h1 style="font-size:2.3rem">Vote and data</h1><p class="muted">Collect real answers, load a file, and export your data.</p></div>'
            + source_bar("/data") + "".join(parts))
    return layout(body, "data")


# ----------------------------------------------------------------- results
def results_text(rows, ch):
    n = len(rows)
    cnt = Counter(r["choice"] for r in rows)
    order = sorted(ch, key=lambda c: -cnt[c])
    lines = [f"PollMath report ({n} responses, source: {S['src']})", ""]
    for c in order:
        lines.append(f"{c}: {cnt[c]} ({pct(cnt[c] / n)})")
    for var in ("interest", "news", "age"):
        d = describe([r[var] for r in rows])
        lines.append(f"{LABEL[var]}: mean {fmt(d['mean'], 2)}, median {fmt(d['median'], 2)}, SD {fmt(d['s_sd'], 2)}")
    b = bivariate([r["news"] for r in rows], [r["interest"] for r in rows])
    if b:
        lines.append(f"News hours vs interest: r = {fmt(b['r'], 3)}, interest = {fmt(b['a'], 2)} + {fmt(b['b'], 3)} x news")
    return "\n".join(lines)


@app.route("/results")
def results():
    if request.args.get("src") in ("practice", "live", "imported"):
        S["src"] = request.args["src"]
    rows = rows_now()
    head = ('<div style="margin:30px 0 4px"><h1 style="font-size:2.3rem">Results and analysis</h1>'
            '<p class="muted">Six questions about the poll, each answered with maths.</p></div>' + source_bar("/results"))
    if len(rows) < 3:
        return layout(head + '<div class="card"><p>Add at least 3 responses first (see “Vote and data”).</p></div>', "results")
    A = request.args.get
    n = len(rows)
    ch = choices_now(rows)
    cnt = Counter(r["choice"] for r in rows)
    order = sorted(ch, key=lambda c: -cnt[c])
    alpha_all = [("Urban", [r for r in rows if r["area"] == "Urban"]), ("Rural", [r for r in rows if r["area"] == "Rural"])]
    out = ['<div class="row jump">' + "".join(f'<a href="#{i}">{t}</a>' for i, t in [
        ("part-results", "1. Leader"), ("part-prob", "2. Probability"), ("part-stats", "3. Average and spread"),
        ("part-corr", "4. Correlation and regression"), ("part-hypo", "5. Hypothesis"), ("part-end", "6. Conclusion")]) + "</div>"]

    # 1 - who is ahead
    lead = order[0]
    p1 = cnt[lead] / n
    margin = 1.96 * math.sqrt(p1 * (1 - p1) / n) * 100
    gap = 100 * (cnt[order[0]] - cnt[order[1]]) / n
    verdict = (f"<b>{esc(lead)}</b> is ahead with {pct(p1)} ({cnt[lead]} of {n}); the next is {esc(order[1])} with {pct(cnt[order[1]] / n)}. The gap is {gap:.1f} points. "
               + ("That gap is small compared with the margin of error (about ±" + f"{margin:.1f} points), so the order could change with another sample." if gap < 2 * margin
                  else "That gap is large compared with the margin of error, so the lead looks real in this data."))
    area_groups = []
    for c in order:
        area_groups.append((c, [(100 * sum(1 for r in rs if r["choice"] == c) / max(1, len(rs)), col) for (_, rs), col in zip(alpha_all, ("#6a4ce2", "#0f9f80"))]))
    out.append('<div class="topic" id="part-results"><h2>1. Who is ahead?</h2><p class="muted">Maths used: Counting, percentages and interpretation.</p>'
               '<section class="card"><h3>Who is ahead in this data?</h3>'
               + party_cards([(c, cnt[c], pct(cnt[c] / n)) for c in order], lead)
               + hbars([(c, [(100 * cnt[c] / n, color_of(c))]) for c in order])
               + table(["Choice", "Count", "Percent"], [[c, cnt[c], pct(cnt[c] / n)] for c in order])
               + f'<div class="explain">{verdict}</div></section>'
               '<section class="card"><h3>Urban compared with rural (percentage within each area)</h3>'
               '<div class="legend"><span><i style="background:#6a4ce2"></i>Urban</span><span><i style="background:#0f9f80"></i>Rural</span></div>'
               + hbars(area_groups) + table(["Choice", "Urban", "Rural"], [[c, f"{g[1][0][0]:.1f}%", f"{g[1][1][0]:.1f}%"] for c, g in zip(order, area_groups)])
               + f'<p class="muted">Urban n = {len(alpha_all[0][1])}, Rural n = {len(alpha_all[1][1])}.</p></section></div>')

    # 2 - probability
    pc, pa = A("probChoice", lead), A("probArea", "Urban")
    if pc not in ch:
        pc = lead
    ar = dict(alpha_all)[pa if pa in ("Urban", "Rural") else "Urban"]
    k_both = sum(1 for r in ar if r["choice"] == pc)
    P_c, P_a, P_both = cnt[pc] / n, len(ar) / n, k_both / n
    cond = k_both / len(ar) if ar else math.nan
    cond2 = k_both / cnt[pc] if cnt[pc] else math.nan
    ci_rows = []
    for c in order:
        p = cnt[c] / n
        m = 1.96 * math.sqrt(p * (1 - p) / n)
        ci_rows.append([c, pct(p), f"±{100 * m:.1f} pts", f"{100 * max(0, p - m):.1f}% to {100 * min(1, p + m):.1f}%"])
    bn, bk = max(1, min(500, int(A("binN", 10) or 10))), int(A("binK", 5) or 5)
    bk = max(0, min(bn, bk))
    pb = st.binom(bn, P_c)
    out.append('<div class="topic" id="part-prob"><h2>2. What is the chance a voter supports a party?</h2>'
               '<p class="muted">Maths used: Probability, conditional probability, binomial probability and confidence interval.</p>'
               f'<section class="card"><h3>Probability for one randomly picked respondent</h3><div class="row"><label>Party{select("probChoice", [(c, c) for c in ch], pc)}</label>'
               f'<label>Area{select("probArea", [("Urban", "Urban"), ("Rural", "Rural")], pa)}</label></div>'
               + tiles([(f"P({pc})", fmt(P_c)), (f"P({pa})", fmt(P_a)), ("P(both)", fmt(P_both)), (f"P({pc} | {pa})", fmt(cond)), (f"P({pa} | {pc})", fmt(cond2))])
               + f'<div class="explain">Picking one respondent at random, the chance they back {esc(pc)} is {pct(P_c)}. Among {esc(pa)} respondents only, it is {pct(cond) if ar else "not defined"}: '
                 f'that is the conditional probability P(party | area) = P(both) ÷ P(area) = {fmt(P_both)} ÷ {fmt(P_a)}.</div></section>'
               '<section class="card"><h3>How sure can we be? (95% confidence interval)</h3>'
               + table(["Choice", "Share in data", "Margin of error", "95% confidence interval"], ci_rows)
               + '<p class="muted">Formula: p ± 1.96 × √( p(1−p) / n ). With a bigger sample the interval gets narrower.</p></section>'
               f'<section class="card"><h3>Binomial probability</h3><p>If we pick <i>n</i> new voters at random, and each supports {esc(pc)} with probability {fmt(P_c)}, what is the chance that exactly <i>k</i> support it?</p>'
               f'<div class="row"><label>n (voters picked)<input type="number" name="binN" value="{bn}" min="1" max="500"></label>'
               f'<label>k (supporters)<input type="number" name="binK" value="{bk}" min="0" max="500"></label></div>'
               + tiles([(f"P(X = {bk})", fmt(pb.pmf(bk), 5)), (f"P(X ≤ {bk})", fmt(pb.cdf(bk), 5)), (f"P(X ≥ {bk})", fmt(pb.sf(bk - 1), 5)),
                        ("Expected np", fmt(bn * P_c, 2)), ("SD √(npq)", fmt(math.sqrt(bn * P_c * (1 - P_c)), 2))])
               + '</section></div>')

    # 3 - average and spread
    sv, sa = A("statVar", "interest"), A("statArea", "All")
    sv = sv if sv in LABEL else "interest"
    srows = rows if sa not in ("Urban", "Rural") else [r for r in rows if r["area"] == sa]
    if len(srows) >= 2:
        vals = [r[sv] for r in srows]
        d = describe(vals)
        fr = Counter(vals)
        mode_txt = ", ".join(fmt(m, 2) for m in d["modes"][:3]) if d["modes"] else "none"
        stat_html = (tiles([("n", d["n"]), ("Mean", fmt(d["mean"], 2)), ("Median", fmt(d["median"], 2)), ("Mode", mode_txt), ("Mean deviation", fmt(d["mean_dev"], 2)),
                            ("Standard deviation (sample)", fmt(d["s_sd"], 2)), ("Smallest", fmt(d["min"], 1)), ("Largest", fmt(d["max"], 1))])
                     + f'<div class="explain">The typical {LABEL[sv].lower()} is about {fmt(d["mean"], 2)} (median {fmt(d["median"], 2)}). '
                       f'Values are on average {fmt(d["mean_dev"], 2)} away from the mean; the standard deviation is {fmt(d["s_sd"], 2)}. '
                       + ("Mean above median suggests a few high values pull the average up." if d["mean"] > d["median"] + 0.1 * (d["s_sd"] or 1)
                          else "Mean below median suggests a few low values pull the average down." if d["mean"] < d["median"] - 0.1 * (d["s_sd"] or 1)
                          else "Mean and median are close, so the data is fairly balanced.") + "</div>")
        work = steps([f"n = {d['n']}, sum of values = {fmt(d['sum'], 2)}",
                      f"Mean = sum ÷ n = {fmt(d['sum'], 2)} ÷ {d['n']} = <b>{fmt(d['mean'], 3)}</b>",
                      f"Σ|x − mean| = {fmt(d['sum_abs'], 3)}, so mean deviation = {fmt(d['sum_abs'], 3)} ÷ {d['n']} = <b>{fmt(d['mean_dev'], 3)}</b>",
                      f"Σ(x − mean)² = {fmt(d['sum_sq'], 3)}",
                      f"Population SD = √({fmt(d['sum_sq'], 3)} ÷ {d['n']}) = <b>{fmt(d['pop_sd'], 3)}</b>",
                      f"Sample SD = √({fmt(d['sum_sq'], 3)} ÷ {d['n'] - 1}) = <b>{fmt(d['s_sd'], 3)}</b>"])
        freq = table([LABEL[sv], "Count", "Relative frequency"], [[fmt(v, 2), c, pct(c / d["n"])] for v, c in sorted(fr.items())][:60])
        chart = ('<div class="legend"><span><i style="background:#0f9f80"></i>Mean (solid line)</span><span><i style="background:currentColor"></i>Median (dashed line)</span></div>'
                 + histogram(vals, sv, LABEL[sv], d["mean"], d["median"]))
    else:
        stat_html = work = freq = chart = "<p>Not enough data in this group.</p>"
    out.append('<div class="topic" id="part-stats"><h2>3. How interested are the voters?</h2><p class="muted">Maths used: Mean, median, mode, mean deviation and standard deviation.</p>'
               f'<section class="card"><div class="row"><label>Measure{select("statVar", list(LABEL.items()), sv)}</label>'
               f'<label>Group{select("statArea", [("All", "Everyone"), ("Urban", "Urban"), ("Rural", "Rural")], sa)}</label></div></section>'
               f'<section class="card"><h3>Summary</h3>{stat_html}</section><section class="card"><h3>Distribution</h3>{chart}</section>'
               f'<section class="card"><h3>Step-by-step working</h3>{work}</section><section class="card"><details><summary>Show the frequency table</summary>{freq}</details></section></div>')

    # 4 - correlation and regression
    cx, cy = A("corrX", "news"), A("corrY", "interest")
    cx, cy = (cx if cx in LABEL else "news"), (cy if cy in LABEL else "interest")
    X, Y = [r[cx] for r in rows], [r[cy] for r in rows]
    b = bivariate(X, Y) if cx != cy else None
    if b:
        t = b["r"] * math.sqrt((b["n"] - 2) / (1 - b["r"] ** 2)) if abs(b["r"]) < 1 - 1e-12 and b["n"] > 2 else math.inf
        pr = fmtp(2 * st.t.sf(abs(t), b["n"] - 2)) if b["n"] > 2 else "n/a"
        px = float(A("predX", 10) or 10)
        pred = b["a"] + b["b"] * px
        extrap = px < min(X) or px > max(X)
        corr_html = (f'<div class="legend"><span><i style="background:#6a4ce2"></i>Respondents (stronger colour means several overlap)</span><span><i style="background:#0f9f80"></i>Regression line of Y on X</span></div>'
                     + scatter(X, Y, b, LABEL[cx], LABEL[cy])
                     + tiles([("n", b["n"]), ("Correlation r", fmt(b["r"], 3)), ("r²", fmt(b["r2"], 3)), ("Slope b", fmt(b["b"], 3)), ("Intercept a", fmt(b["a"], 3)), ("p-value for r", pr)])
                     + f'<div class="explain">r = {fmt(b["r"], 3)} shows {strength(b["r"])}. The line is {esc(LABEL[cy])} = {fmt(b["a"], 2)} + {fmt(b["b"], 3)} × {esc(LABEL[cx])}: '
                       f'each extra unit of {esc(LABEL[cx]).lower()} goes with {fmt(b["b"], 3)} units of {esc(LABEL[cy]).lower()}, and the line explains {pct(b["r2"])} of the variation (r²). '
                       f'<b>Correlation is not causation:</b> a link does not prove that one thing causes the other.</div>')
        work4 = steps([f"x̄ = {fmt(b['mx'], 3)}, ȳ = {fmt(b['my'], 3)}", f"Sxx = Σ(x − x̄)² = {fmt(b['sxx'], 3)}", f"Syy = Σ(y − ȳ)² = {fmt(b['syy'], 3)}",
                       f"Sxy = Σ(x − x̄)(y − ȳ) = {fmt(b['sxy'], 3)}", f"r = Sxy ÷ √(Sxx·Syy) = <b>{fmt(b['r'], 4)}</b>",
                       f"b = Sxy ÷ Sxx = <b>{fmt(b['b'], 4)}</b>", f"a = ȳ − b·x̄ = <b>{fmt(b['a'], 4)}</b>"])
        pred_html = (f'<div class="row"><label>Value of X<input type="number" name="predX" value="{px}" step="any"></label></div>'
                     + f'<div class="explain">Predicted {esc(LABEL[cy])} at {esc(LABEL[cx])} = {fmt(px, 2)} is <b>{fmt(pred, 2)}</b>.'
                     + (" This X is outside the data range, so the prediction is an extrapolation and may be unreliable." if extrap else "") + "</div>")
    else:
        corr_html = work4 = pred_html = "<p>Choose two different measures that both vary.</p>"
    out.append('<div class="topic" id="part-corr"><h2>4. Does following the news go with more interest?</h2><p class="muted">Maths used: Bivariate correlation analysis and linear regression.</p>'
               f'<section class="card"><div class="row"><label>X (input){select("corrX", list(LABEL.items()), cx)}</label><label>Y (outcome){select("corrY", list(LABEL.items()), cy)}</label></div></section>'
               f'<section class="card"><h3>Scatter plot with regression line</h3>{corr_html}</section><section class="card"><h3>Step-by-step working</h3>{work4}</section>'
               f'<section class="card"><h3>Predict with the regression line</h3>{pred_html}</section></div>')

    # 5 - hypothesis test
    tt, tc, tv = A("testType", "prop"), A("testChoice", lead), A("testVar", "interest")
    tail, alpha = A("testTail", "two"), float(A("testAlpha", 0.05))
    tc = tc if tc in ch else lead
    tv = tv if tv in LABEL else "interest"
    p0 = float(A("testP0", 50) or 50)
    mu0 = float(A("testMu", 5) or 5)
    sym = {"two": "≠", "greater": ">", "less": "<"}[tail if tail in ("two", "greater", "less") else "two"]
    tail = tail if tail in ("two", "greater", "less") else "two"
    controls = [f'<label>Test{select("testType", [("prop", "Is support for a party different from a claimed %?"), ("two", "Is support different in urban and rural areas?"), ("mean", "Is the average different from a claimed value?")], tt)}</label>']
    res = None
    if tt in ("prop", "two"):
        controls.append(f'<label>Party{select("testChoice", [(c, c) for c in ch], tc)}</label>')
    if tt == "prop":
        controls.append(f'<label>Claimed support (%)<input type="number" name="testP0" value="{p0}" min="1" max="99" step="any"></label>')
        if 0 < p0 < 100:
            x = cnt[tc]
            res = ("one", one_prop(x, n, p0 / 100, tail), f"H₀: true support for {tc} = {p0:g}%", f"H₁: true support {sym} {p0:g}%",
                   f"Sample share = {x}/{n} = {pct(x / n)}", "z")
    elif tt == "two":
        u, ru = alpha_all[0][1], alpha_all[1][1]
        x1, x2 = sum(1 for r in u if r["choice"] == tc), sum(1 for r in ru if r["choice"] == tc)
        if u and ru:
            r2 = two_prop(x1, len(u), x2, len(ru), tail)
            if r2:
                res = ("two", r2, f"H₀: support for {tc} is the same in urban and rural areas", f"H₁: urban support {sym} rural support",
                       f"Urban {x1}/{len(u)} = {pct(x1 / len(u))}, rural {x2}/{len(ru)} = {pct(x2 / len(ru))}, pooled = {pct(r2['pooled'])}", "z")
    else:
        controls.append(f'<label>Measure{select("testVar", list(LABEL.items()), tv)}</label><label>Claimed average<input type="number" name="testMu" value="{mu0}" step="any"></label>')
        r3 = mean_test([r[tv] for r in rows], mu0, tail)
        if r3:
            res = ("mean", r3, f"H₀: true average {LABEL[tv].lower()} = {mu0:g}", f"H₁: true average {sym} {mu0:g}",
                   f"Sample mean = {fmt(r3['d']['mean'], 3)}, sample SD = {fmt(r3['d']['s_sd'], 3)}, n = {n}, df = {r3['df']}", "t")
    controls.append(f'<label>Alternative{select("testTail", [("two", "is different (≠)"), ("greater", "is greater (>)"), ("less", "is smaller (<)")], tail)}</label>')
    controls.append(f'<label>Significance level α{select("testAlpha", [("0.05", "0.05 (5%)"), ("0.01", "0.01 (1%)")], A("testAlpha", "0.05"))}</label>')
    if res:
        _, r, h0, h1, sample, kind = res
        pv, reject = r["pvalue"], r["pvalue"] < alpha
        hyp_out = (f'<h2>Result</h2><p><b>{esc(h0)}</b><br><b>{esc(h1)}</b></p><p>{esc(sample)}</p>'
                   + tiles([(f"Test statistic ({kind})", fmt(r["stat"], 3)), ("p-value", fmtp(pv)), ("α", fmt(alpha, 2)), ("Decision", "Reject H₀" if reject else "Do not reject H₀")])
                   + f'<div class="explain">{"The p-value is below α, so a result this far from H₀ would be rare if H₀ were true. We <b>reject H₀</b>: there is evidence for H₁." if reject else "The p-value is not below α, so this result could easily happen by chance if H₀ were true. We <b>do not reject H₀</b>. This does not prove H₀ is true; the sample may simply be too small to show a difference."}</div>')
    else:
        hyp_out = "<p>This test cannot be calculated with the current data or settings.</p>"
    out.append('<div class="topic" id="part-hypo"><h2>5. Could this result be just chance?</h2><p class="muted">Maths used: Hypothesis testing.</p>'
               f'<section class="card"><div class="row">{"".join(controls)}</div><p class="muted">Choose the test, the alternative and α before looking at the result. '
               f'Re-testing again and again while data arrives makes false "significant" results more likely.</p></section><section class="card">{hyp_out}</section></div>')

    # 6 - conclusion
    di = describe([r["interest"] for r in rows])
    b0 = bivariate([r["news"] for r in rows], [r["interest"] for r in rows])
    concl = [("Who is ahead?", f"{lead} has the most support in this data ({pct(p1)}), with a margin of error of about ±{margin:.1f} points."),
             ("How reliable is it?", f"With n = {n} the 95% interval for {lead} is {pct(max(0, p1 - margin / 100))} to {pct(min(1, p1 + margin / 100))}.")
             if True else ("", ""),
             ("How interested are voters?", f"Average interest is {fmt(di['mean'], 2)} out of 10 (SD {fmt(di['s_sd'], 2)}).")]
    if b0:
        concl.append(("Do news hours and interest go together?", f"r = {fmt(b0['r'], 3)}: {strength(b0['r'])}. This shows association, not cause."))
    concl.append(("Remember", "Samples are never perfect. Bigger, random samples give narrower intervals; self-selected samples can be biased."))
    out.append('<div class="topic" id="part-end"><h2>6. What does it all mean?</h2><p class="muted">Interpretation of every result above, in plain words.</p><div class="card"><dl>'
               + "".join(f"<dt><b>{esc(q)}</b></dt><dd>{esc(a)}</dd>" for q, a in concl)
               + '</dl><a class="btn primary" href="/report.txt">Export this report (TXT)</a></div></div>')

    return layout(head + '<form class="auto" method="get" action="/results">' + "".join(out) + "</form>", "results")




# ----------------------------------------------------------------- assignment lab additions
# SQLite is used for the DBMS requirement. The generated population is fictional
# and has a known party preference, so sampling estimates can be compared to truth.
DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pollmath_assignment.db")
POPULATION_SIZE = 10000

def db_connect():
    import sqlite3
    con = sqlite3.connect(DB_FILE)
    con.row_factory = sqlite3.Row
    return con

def init_assignment_db():
    """Create a fixed, known-preference population and a sample-history table."""
    con = db_connect()
    con.execute("""CREATE TABLE IF NOT EXISTS population (
        person_id INTEGER PRIMARY KEY, party TEXT NOT NULL,
        area TEXT NOT NULL, phone_owner INTEGER NOT NULL
    )""")
    con.execute("""CREATE TABLE IF NOT EXISTS sample_records (
        sample_id INTEGER PRIMARY KEY AUTOINCREMENT,
        method TEXT NOT NULL, person_id INTEGER NOT NULL,
        sampled_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    count = con.execute("SELECT COUNT(*) FROM population").fetchone()[0]
    if count == 0:
        rng = random.Random(20261126)
        # The exact population truth is fixed by the rows inserted below.
        # Phone ownership differs by party on purpose to create a measurable
        # phone-only sampling bias.
        phone_rates = {
            "Comet Party": 0.90, "River Party": 0.45,
            "Mountain Party": 0.35, "Undecided": 0.60
        }
        probs = [0.40, 0.35, 0.15, 0.10]
        batch = []
        for person_id in range(1, POPULATION_SIZE + 1):
            u = rng.random()
            acc = 0.0
            party = CHOICES[-1]
            for name, prob in zip(CHOICES, probs):
                acc += prob
                if u < acc:
                    party = name
                    break
            area = "Urban" if rng.random() < 0.52 else "Rural"
            phone = 1 if rng.random() < phone_rates[party] else 0
            batch.append((person_id, party, area, phone))
        con.executemany(
            "INSERT INTO population(person_id, party, area, phone_owner) VALUES (?, ?, ?, ?)",
            batch
        )
    con.commit()
    con.close()

def population_truth():
    con = db_connect()
    rows = con.execute(
        "SELECT party, COUNT(*) AS n FROM population GROUP BY party"
    ).fetchall()
    total = sum(r["n"] for r in rows)
    result = {r["party"]: r["n"] / total for r in rows}
    con.close()
    return result, total

def sql_random_sample(n):
    """Simple random sample without replacement using SQLite."""
    con = db_connect()
    rows = con.execute(
        "SELECT person_id, party, area, phone_owner FROM population ORDER BY RANDOM() LIMIT ?",
        (int(n),)
    ).fetchall()
    con.executemany(
        "INSERT INTO sample_records(method, person_id) VALUES ('SQL random', ?)",
        [(r["person_id"],) for r in rows]
    )
    con.commit()
    con.close()
    return [dict(r) for r in rows]

def sql_stratified_sample(n):
    """Proportional stratified sample: sample separately within Urban/Rural."""
    con = db_connect()
    sizes = dict(con.execute(
        "SELECT area, COUNT(*) FROM population GROUP BY area"
    ).fetchall())
    total = sum(sizes.values())
    allocation = {a: int(n * count / total) for a, count in sizes.items()}
    # Distribute any rounding remainder to the largest stratum.
    if allocation:
        allocation[max(sizes, key=sizes.get)] += n - sum(allocation.values())
    result = []
    for area, take in allocation.items():
        rows = con.execute(
            "SELECT person_id, party, area, phone_owner FROM population "
            "WHERE area = ? ORDER BY RANDOM() LIMIT ?",
            (area, take)
        ).fetchall()
        result.extend(dict(r) for r in rows)
    con.executemany(
        "INSERT INTO sample_records(method, person_id) VALUES ('SQL stratified', ?)",
        [(r["person_id"],) for r in result]
    )
    con.commit()
    con.close()
    return result

def reservoir_sample(n, seed=None):
    """Algorithm R: choose n records uniformly from a stream in one pass."""
    rng = random.Random(seed)
    con = db_connect()
    cursor = con.execute(
        "SELECT person_id, party, area, phone_owner FROM population ORDER BY person_id"
    )
    reservoir = []
    for i, row in enumerate(cursor):
        item = dict(row)
        if i < n:
            reservoir.append(item)
        else:
            j = rng.randrange(i + 1)
            if j < n:
                reservoir[j] = item
    con.executemany(
        "INSERT INTO sample_records(method, person_id) VALUES ('Reservoir', ?)",
        [(r["person_id"],) for r in reservoir]
    )
    con.commit()
    con.close()
    return reservoir

def sample_share(rows, party):
    if not rows:
        return 0.0
    return sum(1 for r in rows if r["party"] == party) / len(rows)

def weighted_poll_average(lines):
    """Each non-empty line is estimate_percent,sample_size."""
    estimates = []
    for line in lines.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [x.strip() for x in line.replace(";", ",").split(",")]
        if len(parts) != 2:
            raise ValueError("Use one poll per line: percentage,sample size")
        estimate, size = float(parts[0]), int(parts[1])
        if not (0 <= estimate <= 100 and size > 0):
            raise ValueError("Percentages must be 0–100 and sample sizes must be positive.")
        estimates.append((estimate, size))
    if not estimates:
        raise ValueError("Enter at least one poll.")
    total_n = sum(n for _, n in estimates)
    weighted = sum(p * n for p, n in estimates) / total_n
    simple = sum(p for p, _ in estimates) / len(estimates)
    return weighted, simple, total_n, estimates

def assignment_card(title, body):
    return f'<section class="card"><h2>{title}</h2>{body}</section>'

@app.route("/assignment", methods=["GET", "POST"])
def assignment_lab():
    init_assignment_db()
    truth, pop_n = population_truth()
    target = request.values.get("target", "Comet Party")
    if target not in CHOICES:
        target = CHOICES[0]
    sample_n = max(30, min(2000, int(request.values.get("sample_n", 400) or 400)))
    action = request.form.get("action", "")
    result_html = ""

    if request.method == "POST":
        try:
            if action == "coverage":
                # 10,000 independent polls. Each poll is a fresh random sample
                # from the known population model; binomial sampling is the
                # exact count model for one party's support.
                p_true = truth[target]
                rng = np.random.default_rng()
                true_count = int(round(p_true * pop_n))
                counts = rng.hypergeometric(true_count, pop_n - true_count, sample_n, size=10000)
                estimates = counts / sample_n
                fpc = (pop_n - sample_n) / (pop_n - 1)
                se = np.sqrt(estimates * (1 - estimates) / sample_n * fpc)
                lower = np.maximum(0, estimates - 1.96 * se)
                upper = np.minimum(1, estimates + 1.96 * se)
                covered = (lower <= p_true) & (p_true <= upper)
                coverage = float(covered.mean())
                result_html = assignment_card(
                    "10,000-poll confidence-interval experiment",
                    tiles([
                        ("True population support", pct(p_true)),
                        ("Polls run", "10,000"),
                        ("Intervals containing truth", pct(coverage)),
                        ("Intervals missing truth", pct(1 - coverage))
                    ]) +
                    f'<div class="explain">Each simulated poll creates its own 95% interval. '
                    f'{coverage*100:.2f}% of the intervals contained the known population value. '
                    f'Across many repetitions, a correctly constructed 95% method should cover the truth about 95% of the time. '
                    f'The 95% does not mean there is a 95% chance that this one fixed interval contains the truth; it describes the long-run success rate of the method.</div>'
                )
            elif action == "bias":
                random_rows = sql_random_sample(sample_n)
                phone_rows = []
                con = db_connect()
                phone_rows = [dict(r) for r in con.execute(
                    "SELECT person_id, party, area, phone_owner FROM population "
                    "WHERE phone_owner = 1 ORDER BY RANDOM() LIMIT ?", (sample_n,)
                ).fetchall()]
                con.close()
                true_p = truth[target]
                random_p = sample_share(random_rows, target)
                biased_p = sample_share(phone_rows, target)
                result_html = assignment_card(
                    "Random sample versus phone-owner-only sample",
                    table(
                        ["Method", "Sample size", f"{target} support", "Difference from truth"],
                        [
                            ["Known population", pop_n, pct(true_p), "0.0 points"],
                            ["Random sample", len(random_rows), pct(random_p), f"{(random_p-true_p)*100:+.1f} points"],
                            ["Phone owners only (biased)", len(phone_rows), pct(biased_p), f"{(biased_p-true_p)*100:+.1f} points"]
                        ]
                    ) +
                    f'<div class="explain">The phone-owner sample excludes people without phones. Phone ownership was deliberately made different across party groups in this teaching population. A large sample reduces random error, but it does not automatically remove selection bias.</div>'
                )
            elif action == "sampling":
                method = request.form.get("method", "random")
                if method == "stratified":
                    rows = sql_stratified_sample(sample_n)
                    label = "Proportional stratified SQL sample"
                elif method == "reservoir":
                    rows = reservoir_sample(sample_n)
                    label = "Reservoir sample (Algorithm R)"
                else:
                    rows = sql_random_sample(sample_n)
                    label = "Simple random SQL sample"
                counts = Counter(r["party"] for r in rows)
                body = table(
                    ["Party", "Population truth", "Sample estimate"],
                    [[c, pct(truth.get(c, 0)), pct(counts[c] / len(rows))] for c in CHOICES]
                )
                body += f'<div class="explain">{label}: selected {len(rows)} people from the {pop_n}-person SQLite population. '
                if method == "stratified":
                    body += "The query samples Urban and Rural separately, with sample counts proportional to their population sizes."
                elif method == "reservoir":
                    body += "Algorithm R reads the stream once. It fills the reservoir first, then gives each later record a decreasing chance of replacing an existing item."
                else:
                    body += "SQL uses ORDER BY RANDOM() LIMIT ? to select records without replacement."
                body += "</div>"
                result_html = assignment_card("Database sampling result", body)
            elif action == "aggregate":
                weighted, simple, total_n, estimates = weighted_poll_average(request.form.get("poll_lines", ""))
                body = tiles([
                    ("Weighted average", f"{weighted:.2f}%"),
                    ("Simple average", f"{simple:.2f}%"),
                    ("Total sample size", str(total_n)),
                    ("Polls combined", str(len(estimates)))
                ])
                body += '<p>Polls used:</p>' + table(
                    ["Poll estimate", "Sample size", "Weighted contribution"],
                    [[f"{p:.2f}%", n, f"{p*n/total_n:.2f} points"] for p, n in estimates]
                )
                body += '<div class="explain">Weighted average = sum(estimate × sample size) ÷ sum(sample sizes). '
                body += "Larger polls receive more weight. This basic aggregator assumes the polls measure the same population and have comparable methods; weighting by sample size alone does not fix bias or differences in poll quality.</div>"
                result_html = assignment_card("Poll aggregator", body)
        except Exception as e:
            result_html = assignment_card("Please check your inputs", f'<div class="banner warn">{esc(e)}</div>')

    # Central Limit Theorem / sampling distribution demonstration:
    # precomputed theoretical SEs for several sample sizes, plus one empirical
    # sampling distribution histogram generated when requested.
    clt_html = ""
    if request.args.get("clt") == "1":
        p_true = truth[target]
        rng = np.random.default_rng(42)
        sizes = [30, 100, 500, 1000]
        parts = []
        distribution_plots = []
        for size in sizes:
            true_count = int(round(p_true * pop_n))
            counts = rng.hypergeometric(true_count, pop_n - true_count, size, size=5000)
            estimates = counts / size
            sd = float(estimates.std())
            fpc = (pop_n - size) / (pop_n - 1)
            se = math.sqrt(p_true * (1 - p_true) / size * fpc)
            parts.append([size, f"{estimates.mean()*100:.2f}%", f"{sd*100:.2f} pts", f"{se*100:.2f} pts", f"{1.96*se*100:.2f} pts"])
            distribution_plots.append(
                f'<div class="card"><h3>Sampling distribution — n = {size}</h3>'
                + histogram(estimates * 100, None, f'{target} sample support (%)')
                + '</div>'
            )
        clt_html = assignment_card(
            "Central Limit Theorem: 5,000 samples at each sample size",
            table(["Sample size", "Mean sample estimate", "Observed SD", "Theoretical SE", "95% margin of error"], parts) +
            ''.join(distribution_plots) +
            '<div class="explain">As the sample size increases, sample proportions cluster more tightly around the true support. '
            'The sampling distribution of a proportion becomes approximately normal when the sample is sufficiently large and observations are independent. '
            'The standard deviation of the sampling distribution is the standard error.</div>'
        )

    truth_rows = [[c, truth.get(c, 0) and pct(truth[c]) or "0.0%", int(round(truth.get(c, 0)*pop_n))] for c in CHOICES]
    intro = assignment_card(
        "Known simulated population",
        f'<p>The database contains <b>{pop_n:,}</b> fictional people. Their preferences are fixed, so the true answer is known.</p>' +
        table(["Party", "True support", "People"], truth_rows) +
        '<div class="explain">The population is stored in SQLite in the <b>population</b> table. Samples are recorded in <b>sample_records</b>.</div>'
    )
    selector = f'<label>Party to study{select("target", [(c,c) for c in CHOICES], target)}</label>'
    size_control = f'<label>Sample size (30–2,000)<input type="number" name="sample_n" min="30" max="2000" value="{sample_n}"></label>'
    coverage_form = f'<form method="post" class="card"><h2>1. 10,000 polls and 95% confidence coverage</h2><p>Run 10,000 independent polls and check how many 95% confidence intervals contain the known population support.</p><div class="row">{selector}{size_control}<button class="primary" name="action" value="coverage">Run 10,000 polls</button></div></form>'
    bias_form = f'<form method="post" class="card"><h2>2. Sampling bias experiment</h2><p>Compare a random sample with a sample containing phone owners only. The phone-only method is intentionally biased in this generated population.</p><div class="row">{selector}{size_control}<button class="primary" name="action" value="bias">Compare samples</button></div></form>'
    sampling_form = f'<form method="post" class="card"><h2>3. DBMS: random, stratified and reservoir sampling</h2><p>Choose a sampling method. SQL methods query the SQLite population table. Reservoir sampling processes the records as a stream.</p><div class="row">{selector}{size_control}{select("method", [("random","SQL random sample"),("stratified","SQL stratified sample"),("reservoir","Reservoir sampling")], request.values.get("method","random"))}<button class="primary" name="action" value="sampling">Take sample</button></div><p class="muted">SQL idea: SELECT ... FROM population ORDER BY RANDOM() LIMIT n. Stratified sampling runs a separate query for each area.</p></form>'
    aggregate_form = (
        '<form method="post" class="card"><h2>4. Combine multiple polls (weighted average)</h2>'
        '<p>Enter one poll per line in the format <b>percentage,sample size</b>.</p>'
        '<textarea name="poll_lines" rows="4" style="width:100%">40,500\n42,1000\n38,250</textarea>'
        '<div class="row"><button class="primary" name="action" value="aggregate">Combine polls</button></div></form>'
    )
    clt_form = f'<section class="card"><h2>5. Central Limit Theorem</h2><p>Compare 5,000 simulated sample proportions at several sample sizes and see how the sampling distribution becomes narrower.</p><div class="row">{selector}<a class="btn primary" href="/assignment?clt=1&amp;target={esc(target)}">Show CLT experiment</a></div>{clt_html}</section>'
    body = (
        '<div style="margin:30px 0 4px"><h1 style="font-size:2.3rem">Assignment Lab</h1>'
        '<p class="muted">Complete the Project 20 requirements using the same PollMath theme.</p></div>'
        + intro + coverage_form + bias_form + sampling_form + aggregate_form + clt_form + result_html
        + assignment_card("Statistics and DBMS concepts used",
            '<ul><li>Sampling distribution and Central Limit Theorem</li><li>Standard error, confidence interval and margin of error</li>'
            '<li>Selection bias and weighted averages</li><li>SQLite population and sample tables</li>'
            '<li>SQL random sampling and proportional stratified sampling</li><li>Reservoir sampling (Algorithm R)</li></ul>')
        + assignment_card("What 95% confidence really means",
            '<p>If we repeated the same random-sampling process many times and built a 95% confidence interval each time, about 95% of those intervals would contain the fixed true population proportion. '
            'It does not mean that 95% of people support the party, or that there is a 95% probability that one already-calculated interval contains the fixed truth.</p>')
    )
    return layout(body, "assignment")

# Build the SQLite population when the application starts.
init_assignment_db()


# ----------------------------------------------------------------- exports
@app.route("/export.csv")
def export_csv():
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(FIELDS)
    for r in rows_now():
        w.writerow([r["time"], r["choice"], r["area"], r["age"], r["news"], r["interest"]])
    return Response(buf.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=poll-data.csv"})


@app.route("/report.txt")
def report():
    rows = rows_now()
    if not rows:
        return Response("Add some responses first.", mimetype="text/plain")
    return Response(results_text(rows, choices_now(rows)), mimetype="text/plain",
                    headers={"Content-Disposition": "attachment; filename=poll-report.txt"})


make_practice()
load_live()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)