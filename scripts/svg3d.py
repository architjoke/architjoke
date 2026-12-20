"""
3D-style SVG renderers for the profile README.

All output is plain SVG with CSS / SMIL animation, so it renders inside
GitHub's <img> sandbox (no JavaScript, no external fonts or images).
"""
import math
from datetime import date

FONT = "'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', Consolas, 'Courier New', monospace"

# Teal ramp used everywhere (level 0 = empty day)
RAMP = ["#1a2a40", "#0f5e57", "#109b8b", "#22c9b4", "#7df9e6"]


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def shade(hex_color, k):
    """Multiply an #rrggbb colour by k (k<1 darker, k>1 lighter)."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    f = lambda v: max(0, min(255, round(v * k)))
    return f"#{f(r):02x}{f(g):02x}{f(b):02x}"


def fmt(n):
    return f"{n:,}" if isinstance(n, int) else str(n)


def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def pts(*p):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in p)


def prism(cx, cy, a, b, h, color):
    """Isometric box: base rhombus centred at (cx, cy) with half-sizes a, b, height h."""
    top = [(cx, cy - b - h), (cx + a, cy - h), (cx, cy + b - h), (cx - a, cy - h)]
    left = [(cx - a, cy - h), (cx, cy + b - h), (cx, cy + b), (cx - a, cy)]
    right = [(cx + a, cy - h), (cx, cy + b - h), (cx, cy + b), (cx + a, cy)]
    return (
        f'<polygon points="{pts(*left)}" fill="{shade(color, .72)}"/>'
        f'<polygon points="{pts(*right)}" fill="{shade(color, .5)}"/>'
        f'<polygon points="{pts(*top)}" fill="{color}"/>'
    )


# ---------------------------------------------------------------------------
# Contribution skyline
# ---------------------------------------------------------------------------

def calendar_stats(days):
    """days: list of (iso_date, count) in chronological order."""
    counts = [c for _, c in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    # Current streak: today may still be empty, so allow it to be skipped.
    current = 0
    i = len(counts) - 1
    if i >= 0 and counts[i] == 0:
        i -= 1
    while i >= 0 and counts[i]:
        current += 1
        i -= 1
    best_i = max(range(len(counts)), key=lambda k: counts[k]) if counts else 0
    weekday_tot = [0] * 7
    for d, c in days:
        weekday_tot[date.fromisoformat(d).weekday()] += c
    names = ["Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays", "Saturdays", "Sundays"]
    return {
        "total": sum(counts),
        "active_days": sum(1 for c in counts if c),
        "current": current,
        "longest": longest,
        "best_count": counts[best_i] if counts else 0,
        "best_date": days[best_i][0] if days else None,
        "busiest": names[max(range(7), key=lambda k: weekday_tot[k])],
    }


def levels(counts):
    """Map counts to 0-4 by quartiles of non-zero days (like GitHub's graph)."""
    nz = sorted(c for c in counts if c)
    if not nz:
        return lambda c: 0
    q = [nz[int(len(nz) * f)] for f in (0.25, 0.5, 0.75)]
    def lv(c):
        if not c:
            return 0
        return 1 + sum(c > t for t in q)
    return lv


def render_skyline(weeks, extra, updated, layout="desktop"):
    """
    weeks: list of weeks, each a list of (iso_date, count, weekday 0=Sun).
    extra: dict with year, year_total, all_time (optional).
    layout: "desktop" (900x440, wide) or "mobile" (480 wide, stacked, bigger text).
    """
    mobile = layout == "mobile"
    W, H = (480, 910) if mobile else (900, 440)
    a, b = 10.0, 5.6          # half tile width / height
    X0, Y0 = 118, 92          # screen position of week 0, Sunday
    MAXH = 64

    days = [(d, c) for wk in weeks for d, c, _ in wk]
    st = calendar_stats(days)
    lv = levels([c for _, c in days])
    peak = max([c for _, c in days] + [1])

    cells = []
    for col, wk in enumerate(weeks):
        for d, c, row in wk:
            cells.append((col, row, d, c))
    cells.sort(key=lambda t: (t[0] + t[1], t[0]))   # painter's order: back to front

    towers = []
    best = None
    for col, row, d, c in cells:
        cx = X0 + (col - row) * a
        cy = Y0 + (col + row) * b
        h = 1.6 if not c else 3 + (MAXH - 3) * (c / peak) ** 0.6
        color = RAMP[lv(c)]
        delay = col * 0.028 + row * 0.03
        towers.append(
            f'<g class="t" style="animation-delay:{delay:.2f}s">{prism(cx, cy, a - .6, b - .35, h, color)}</g>'
        )
        if d == st["best_date"]:
            best = (cx, cy - b - h, c, d)

    # Month labels along the front (Saturday) edge
    months = []
    last_m = None
    for col, wk in enumerate(weeks):
        m = date.fromisoformat(wk[0][0]).strftime("%b")
        if m != last_m and col < len(weeks) - 1:
            nxt = next((k for k in range(col + 1, len(weeks))
                        if date.fromisoformat(weeks[k][0][0]).strftime("%b") != m), len(weeks))
            if nxt - col >= 3:
                x = X0 + (col - 7) * a - 2
                y = Y0 + (col + 7) * b + 10
                months.append(
                    f'<text x="{x:.1f}" y="{y:.1f}" class="m" transform="rotate(29 {x:.1f} {y:.1f})">{m}</text>'
                )
            last_m = m

    pin = ""
    if best and best[2]:
        bx, by, bc, bd = best
        label = f"{bc} on {date.fromisoformat(bd).strftime('%b %d')}"
        tw = 9 + len(label) * 6.6
        lift = min(30, by - 34)
        pin = f'''<g class="pin">
      <line x1="{bx:.1f}" y1="{by - 4:.1f}" x2="{bx:.1f}" y2="{by - lift:.1f}" stroke="#7df9e6" stroke-width="1.2" stroke-dasharray="2 2"/>
      <rect x="{bx - tw / 2:.1f}" y="{by - lift - 20:.1f}" width="{tw:.1f}" height="20" rx="10" fill="#0b1626" stroke="#2dd4bf"/>
      <text x="{bx:.1f}" y="{by - lift - 6:.1f}" text-anchor="middle" class="pl">{esc(label)}</text>
      <circle cx="{bx:.1f}" cy="{by - 3:.1f}" r="3" fill="#7df9e6" class="glow"/>
    </g>'''

    year = extra.get("year")
    year_total = extra.get("year_total", st["total"])
    all_time = extra.get("all_time")

    def stat(x, y, value, label):
        return (f'<text x="{x}" y="{y}" class="sv">{esc(value)}</text>'
                f'<text x="{x}" y="{y + 17}" class="sl">{esc(label)}</text>')

    best_lbl = "—"
    if st["best_date"] and st["best_count"]:
        best_lbl = f'{st["best_count"]}'
    px, py, pw = (20, 400, 440) if mobile else (575, 26, 300)
    c2 = px + pw // 2 + 10
    panel = f'''<g class="panel">
    <rect x="{px + 8}" y="{py + 8}" width="{pw}" height="214" rx="18" fill="#000" opacity=".35"/>
    <rect x="{px}" y="{py}" width="{pw}" height="214" rx="18" fill="url(#glass)" stroke="#1f4152"/>
    <rect x="{px + 24}" y="{py}" width="120" height="3" rx="1.5" fill="url(#bar)"/>
    <text x="{px + 24}" y="{py + 32}" class="cap">CONTRIBUTIONS IN {esc(year or "")}</text>
    <text x="{px + 24}" y="{py + 78}" class="big" filter="url(#soft)">{fmt(year_total)}</text>
    <text x="{px + pw - 24}" y="{py + 78}" text-anchor="end" class="sl">{"all-time " + fmt(all_time) if all_time else ""}</text>
    <line x1="{px + 24}" y1="{py + 98}" x2="{px + pw - 24}" y2="{py + 98}" stroke="#1f4152"/>
    {stat(px + 24, py + 128, plural(st["current"], "day"), "current streak")}
    {stat(c2, py + 128, plural(st["longest"], "day"), "longest streak")}
    {stat(px + 24, py + 178, best_lbl, "best single day")}
    {stat(c2, py + 178, st["busiest"], "most active on")}
  </g>'''

    bd = extra.get("breakdown") or {}
    breakdown = ""
    items = [("Commits", bd.get("commits", 0)), ("Pull requests", bd.get("prs", 0)),
             ("Code reviews", bd.get("reviews", 0)), ("Issues", bd.get("issues", 0)),
             ("Private repos", bd.get("private", 0))]
    items = [t for t in items if t[1] or t[0] in ("Commits", "Pull requests")]
    if any(v for _, v in items):
        top = max(v for _, v in items) or 1
        bx, by, bw = (20, 634, 440) if mobile else (650, 250, 226)
        step = 31 if mobile else 25
        rows = []
        for i, (lbl, v) in enumerate(items):
            y = by + 44 + i * step
            wbar = 4 + (bw - 106) * v / top
            rows.append(
                f'<text x="{bx + 20}" y="{y}" class="sl">{lbl}</text>'
                f'<rect x="{bx + 20}" y="{y + 5}" width="{bw - 102}" height="5" rx="2.5" fill="#132638"/>'
                f'<rect x="{bx + 20}" y="{y + 5}" width="{wbar:.1f}" height="5" rx="2.5" fill="url(#bar)" class="fillbar" style="animation-delay:{.6 + i * .15:.2f}s"/>'
                f'<text x="{bx + bw - 20}" y="{y + 9}" text-anchor="end" class="bv">{fmt(v)}</text>'
            )
        breakdown = f'''<g class="panel" style="animation-delay:.6s">
    <rect x="{bx}" y="{by}" width="{bw}" height="{38 + len(items) * step}" rx="16" fill="url(#glass)" stroke="#1f4152"/>
    <text x="{bx + 20}" y="{by + 26}" class="cap">{esc(year or "")} BREAKDOWN</text>
    {"".join(rows)}
  </g>'''

    city_tf = "translate(-8,62) scale(.75)" if mobile else "translate(0,0)"
    tx, ty = (24, 36) if mobile else (40, H - 104)
    mobile_css = (".h{font-size:24px}.s{font-size:14px}.sl{font-size:14px}.cap{font-size:13px}"
                  ".sv{font-size:24px}.big{font-size:54px}.bv{font-size:16px}.m{font-size:12px}") if mobile else ""
    legend = "".join(
        f'<g transform="translate({60 + i * 22},{H - 34})">{prism(0, 0, 8, 4.5, 3 + i * 3, c)}</g>'
        for i, c in enumerate(RAMP)
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#060c18"/><stop offset="1" stop-color="#0a1d29"/></linearGradient>
    <radialGradient id="floor" cx="45%" cy="62%" r="55%"><stop offset="0" stop-color="#00c2a8" stop-opacity=".22"/><stop offset="1" stop-color="#00c2a8" stop-opacity="0"/></radialGradient>
    <radialGradient id="g2" cx="95%" cy="0%" r="60%"><stop offset="0" stop-color="#3b82f6" stop-opacity=".22"/><stop offset="1" stop-color="#3b82f6" stop-opacity="0"/></radialGradient>
    <linearGradient id="glass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#14263d" stop-opacity=".95"/><stop offset="1" stop-color="#0a1422" stop-opacity=".95"/></linearGradient>
    <linearGradient id="num" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#2dd4bf"/></linearGradient>
    <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0f766e"/><stop offset="1" stop-color="#5eead4"/></linearGradient>
    <filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    <clipPath id="clip"><rect width="{W}" height="{H}" rx="22"/></clipPath>
  </defs>
  <style>
    .t{{transform-box:fill-box;transform-origin:50% 100%;animation:grow 1s cubic-bezier(.2,.9,.25,1) both}}
    @keyframes grow{{from{{transform:scaleY(0);opacity:0}}to{{transform:scaleY(1);opacity:1}}}}
    .pin{{animation:bob 3s ease-in-out 2.2s infinite both}}
    @keyframes bob{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-5px)}}}}
    .glow{{animation:pu 1.6s ease-in-out infinite}}
    @keyframes pu{{0%,100%{{opacity:.35}}50%{{opacity:1}}}}
    .panel{{animation:in .9s ease-out .3s both}}
    @keyframes in{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:none}}}}
    .m{{font-size:10px;fill:#4b6478;letter-spacing:.5px}}
    .pl{{font-size:11px;font-weight:700;fill:#ccfbf1}}
    .cap{{font-size:11px;font-weight:700;fill:#5eead4;letter-spacing:1.6px}}
    .dim{{fill:#64748b}}
    .big{{font-size:46px;font-weight:800;fill:url(#num)}}
    .sv{{font-size:20px;font-weight:800;fill:#e2e8f0}}
    .sl{{font-size:11px;fill:#7b8ea3;letter-spacing:.3px}}
    .bv{{font-size:13px;font-weight:800;fill:#e2e8f0}}
    .fillbar{{transform-box:fill-box;transform-origin:0 50%;animation:fillx 1.2s cubic-bezier(.2,.9,.25,1) both}}
    @keyframes fillx{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
    .h{{font-size:20px;font-weight:800;fill:#e2e8f0}}
    .s{{font-size:12px;fill:#7b8ea3}}
    .mono{{font-family:{MONO}}}
    {mobile_css}
  </style>
  <g clip-path="url(#clip)">
    <rect width="{W}" height="{H}" fill="url(#bg)"/>
    <rect width="{W}" height="{H}" fill="url(#floor)"/>
    <rect width="{W}" height="{H}" fill="url(#g2)"/>
    <g transform="{city_tf}">
    {"".join(towers)}
    {"".join(months)}
    {pin}
    </g>
    {panel}
    {breakdown}
    <text x="{tx}" y="{ty}" class="h">Contribution skyline</text>
    <text x="{tx}" y="{ty + 22}" class="s">{fmt(st["total"])} contributions · {st["active_days"]} active days · last 12 months</text>
    <text x="40" y="{H - 52}" class="s">less</text>
    {legend}
    <text x="174" y="{H - 52}" class="s">more</text>
    <circle cx="44" cy="{H - 20}" r="3" fill="#22c55e" class="glow"/>
    <text x="54" y="{H - 16}" class="s mono" font-size="10">auto-updated {esc(updated)}</text>
  </g>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="none" stroke="#1e3a4a" stroke-width="2"/>
</svg>
'''


# ---------------------------------------------------------------------------
# 3D stat tiles
# ---------------------------------------------------------------------------

def render_stats_strip(tiles, updated, layout="desktop"):
    mobile = layout == "mobile"
    W, H = (480, 350) if mobile else (900, 186)
    w, h, d, gap = 128, 120, 11, 20
    cols = 3 if mobile else 6
    parts = []
    for i, (value, l1, l2) in enumerate(tiles):
        x = (14 + (i % cols) * (w + 22)) if mobile else (4 + i * (w + gap))
        y = 32 + (i // cols) * (h + 34)
        cx = x + w / 2
        top = pts((x, y), (x + d, y - d), (x + w + d, y - d), (x + w, y))
        side = pts((x + w, y), (x + w + d, y - d), (x + w + d, y + h - d), (x + w, y + h))
        parts.append(f'''  <g class="f" style="animation-delay:{-i * .55:.2f}s"><g class="t" style="animation-delay:{i * .1:.1f}s">
    <ellipse cx="{cx + 6}" cy="{y + h + 14}" rx="{w / 2 - 6}" ry="5" fill="#00c2a8" opacity=".14"/>
    <polygon points="{side}" fill="#0b3a3a"/>
    <polygon points="{top}" fill="#1b5b57"/>
    <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="url(#card)" stroke="#1f4a55"/>
    <rect x="{x + 14}" y="{y}" width="{w - 28}" height="3" rx="1.5" fill="url(#bar)"/>
    <text x="{cx}" y="{y + 62}" text-anchor="middle" class="n" filter="url(#glow)">{esc(value)}</text>
    <text x="{cx}" y="{y + 86}" text-anchor="middle" class="l">{esc(l1)}</text>
    <text x="{cx}" y="{y + 103}" text-anchor="middle" class="l">{esc(l2)}</text>
  </g></g>''')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#2dd4bf"/></linearGradient>
    <linearGradient id="card" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#15283f"/><stop offset="1" stop-color="#0a1320"/></linearGradient>
    <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0f766e"/><stop offset="1" stop-color="#5eead4"/></linearGradient>
    <filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  </defs>
  <style>
    .n{{font-size:34px;font-weight:800;fill:url(#g)}}
    .l{{font-size:{12 if mobile else 11.5}px;fill:#94a3b8;letter-spacing:.2px}}
    .t{{animation:rise .8s ease-out both}}
    @keyframes rise{{from{{opacity:0;transform:translateY(12px)}}to{{opacity:1;transform:none}}}}
    .f{{animation:fl 4.4s ease-in-out infinite}}
    @keyframes fl{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-4px)}}}}
    .live{{animation:pu 2s ease-in-out infinite}}
    @keyframes pu{{0%,100%{{opacity:.35}}50%{{opacity:1}}}}
  </style>
{chr(10).join(parts)}
  <circle class="live" cx="{W / 2 - 94}" cy="{H - 7}" r="3" fill="#22c55e"/>
  <text x="{W / 2 - 84}" y="{H - 3}" font-size="11" fill="#64748b">live stats · updated {esc(updated)}</text>
</svg>
'''


# ---------------------------------------------------------------------------
# 3D language bars
# ---------------------------------------------------------------------------

def render_languages(langs, updated):
    """langs: list of (name, percent, hex_color), already sorted, max ~7."""
    W, H = 900, 310
    n = max(1, len(langs))
    slot = 760 / n
    bw, d = min(70, slot * 0.52), 16
    base = 240
    peak = max([p for _, p, _ in langs] + [1])
    bars = []
    for i, (name, pct, color) in enumerate(langs):
        color = color or "#2dd4bf"
        x = 80 + i * slot + (slot - bw) / 2
        h = 14 + 124 * (pct / peak)
        y = base - h
        cx = x + bw / 2
        top = pts((x, y), (x + d, y - d), (x + bw + d, y - d), (x + bw, y))
        side = pts((x + bw, y), (x + bw + d, y - d), (x + bw + d, base - d), (x + bw, base))
        bars.append(f'''  <g class="b" style="animation-delay:{i * .12:.2f}s">
    <polygon points="{side}" fill="{shade(color, .45)}"/>
    <polygon points="{top}" fill="{shade(color, 1.25)}"/>
    <rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="url(#f{i})"/>
    <text x="{cx + d / 2:.1f}" y="{y - d - 9:.1f}" text-anchor="middle" class="p">{pct:.1f}%</text>
  </g>
  <text x="{cx:.1f}" y="{base + 26}" text-anchor="middle" class="nm">{esc(name)}</text>''')
    grads = "".join(
        f'<linearGradient id="f{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{shade(c or "#2dd4bf", 1.05)}"/>'
        f'<stop offset="1" stop-color="{shade(c or "#2dd4bf", .55)}"/></linearGradient>'
        for i, (_, _, c) in enumerate(langs)
    )
    if not langs:
        bars.append('<text x="450" y="160" text-anchor="middle" class="nm">Collecting language data on the next automatic run…</text>')
    platform = pts((60, base + 4), (60 + d + 6, base - d - 2), (860, base - d - 2), (842, base + 4))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#060c18"/><stop offset="1" stop-color="#0a1d29"/></linearGradient>
    <radialGradient id="spot" cx="50%" cy="80%" r="60%"><stop offset="0" stop-color="#00c2a8" stop-opacity=".18"/><stop offset="1" stop-color="#00c2a8" stop-opacity="0"/></radialGradient>
    {grads}
    <clipPath id="clip"><rect width="{W}" height="{H}" rx="22"/></clipPath>
  </defs>
  <style>
    .b{{transform-box:fill-box;transform-origin:50% 100%;animation:grow 1s cubic-bezier(.2,.9,.25,1) both}}
    @keyframes grow{{from{{transform:scaleY(0);opacity:0}}to{{transform:scaleY(1);opacity:1}}}}
    .p{{font-size:13px;font-weight:800;fill:#e2e8f0}}
    .nm{{font-size:12.5px;fill:#94a3b8}}
    .h{{font-size:13px;font-weight:700;fill:#5eead4;letter-spacing:1.6px}}
    .s{{font-size:11px;fill:#64748b}}
  </style>
  <g clip-path="url(#clip)">
    <rect width="{W}" height="{H}" fill="url(#bg)"/>
    <rect width="{W}" height="{H}" fill="url(#spot)"/>
    <text x="40" y="40" class="h">LANGUAGES I SHIP IN</text>
    <text x="860" y="40" text-anchor="end" class="s">by code size across my repositories · updated {esc(updated)}</text>
    <polygon points="{platform}" fill="#10202f" stroke="#1f4152"/>
{chr(10).join(bars)}
  </g>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="none" stroke="#1e3a4a" stroke-width="2"/>
</svg>
'''


# ---------------------------------------------------------------------------
# Hero with rotating wireframe solids and perspective floor
# ---------------------------------------------------------------------------

def _wire(verts, edges, cx, cy, scale, frames=36, tilt=0.42, dur=14, cls=""):
    """SMIL-animated wireframe rotating about the vertical axis."""
    ct, sn = math.cos(tilt), math.sin(tilt)
    paths, dots = [], [[] for _ in verts]
    for f in range(frames + 1):
        t = 2 * math.pi * f / frames
        c, s = math.cos(t), math.sin(t)
        proj = []
        for k, (x, y, z) in enumerate(verts):
            x1, z1 = x * c + z * s, -x * s + z * c          # yaw
            y2, z2 = y * ct - z1 * sn, y * sn + z1 * ct      # tilt
            p = 3.2 / (3.2 + z2)                            # perspective
            px, py = cx + x1 * scale * p, cy + y2 * scale * p
            proj.append((px, py))
            dots[k].append((px, py, p))
        paths.append(" ".join(f"M{proj[i][0]:.1f} {proj[i][1]:.1f}L{proj[j][0]:.1f} {proj[j][1]:.1f}" for i, j in edges))
    out = [f'<path d="{paths[0]}" fill="none" stroke="#2dd4bf" stroke-width="1.3" stroke-opacity=".75">'
           f'<animate attributeName="d" dur="{dur}s" repeatCount="indefinite" values="{";".join(paths)}"/></path>']
    for track in dots:
        out.append(
            f'<circle r="2.6" fill="#7df9e6">'
            f'<animate attributeName="cx" dur="{dur}s" repeatCount="indefinite" values="{";".join(f"{x:.1f}" for x, _, _ in track)}"/>'
            f'<animate attributeName="cy" dur="{dur}s" repeatCount="indefinite" values="{";".join(f"{y:.1f}" for _, y, _ in track)}"/>'
            f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" values="{";".join(f"{min(1, max(.25, (p - .7) * 2.2)):.2f}" for _, _, p in track)}"/>'
            f'</circle>'
        )
    return f'<g class="{cls}">' + "".join(out) + "</g>"


def render_hero(name, tagline, stack_line):
    W, H = 900, 300
    hz = 232                                   # horizon of the floor
    cube_v = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    cube_e = [(i, j) for i in range(8) for j in range(i + 1, 8)
              if sum(a != b for a, b in zip(cube_v[i], cube_v[j])) == 1]
    octa_v = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    octa_e = [(i, j) for i in range(6) for j in range(i + 1, 6) if i // 2 != j // 2]
    cube = _wire(cube_v, cube_e, 118, 128, 34, dur=16, cls="fl")
    octa = _wire(octa_v, octa_e, 784, 118, 50, dur=12, tilt=.25, cls="fl2")

    # perspective floor
    vx = W / 2
    lines = []
    for k in range(-14, 15):
        x_bottom = vx + k * 70
        lines.append(f'<line x1="{vx + k * 10:.1f}" y1="{hz}" x2="{x_bottom:.1f}" y2="{H}"/>')
    for k in range(1, 9):
        y = hz + (H - hz) * (k / 8) ** 1.9
        lines.append(f'<line x1="0" y1="{y:.1f}" x2="{W}" y2="{y:.1f}"/>')

    extrude = "".join(
        f'<text x="{450 + i * .9:.1f}" y="{134 + i * 1.1:.1f}" text-anchor="middle" class="nm" fill="{shade("#0f766e", 1 - i * .08)}">{esc(name)}</text>'
        for i in range(7, 0, -1)
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#050a16"/><stop offset=".75" stop-color="#0a1b2a"/><stop offset="1" stop-color="#062a2a"/></linearGradient>
    <radialGradient id="sun" cx="50%" cy="{hz / H * 100:.0f}%" r="45%"><stop offset="0" stop-color="#00c2a8" stop-opacity=".45"/><stop offset="1" stop-color="#00c2a8" stop-opacity="0"/></radialGradient>
    <radialGradient id="g2" cx="92%" cy="5%" r="50%"><stop offset="0" stop-color="#3b82f6" stop-opacity=".25"/><stop offset="1" stop-color="#3b82f6" stop-opacity="0"/></radialGradient>
    <linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity=".9"/></linearGradient>
    <mask id="fm"><rect y="{hz}" width="{W}" height="{H - hz}" fill="url(#fade)"/></mask>
    <linearGradient id="name" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset=".6" stop-color="#ccfbf1"/><stop offset="1" stop-color="#5eead4"/></linearGradient>
    <linearGradient id="line" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#00c2a8" stop-opacity="0"/><stop offset=".5" stop-color="#5eead4"/><stop offset="1" stop-color="#00c2a8" stop-opacity="0"/></linearGradient>
    <filter id="glow" x="-20%" y="-40%" width="140%" height="180%"><feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    <clipPath id="clip"><rect width="{W}" height="{H}" rx="22"/></clipPath>
  </defs>
  <style>
    .mono{{font-family:{MONO}}}
    .nm{{font-size:60px;font-weight:900;letter-spacing:5px}}
    .fl{{animation:fl 6s ease-in-out infinite}}
    .fl2{{animation:fl 7s ease-in-out infinite reverse}}
    @keyframes fl{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-10px)}}}}
    .sh{{animation:sh 6s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}
    .sh2{{animation:sh 7s ease-in-out infinite reverse;transform-box:fill-box;transform-origin:center}}
    @keyframes sh{{0%,100%{{transform:scale(1);opacity:.5}}50%{{transform:scale(.8);opacity:.25}}}}
    .blink{{animation:bl 1s steps(2) infinite}}
    @keyframes bl{{50%{{opacity:0}}}}
    .pulse{{animation:pu 3s ease-in-out infinite}}
    @keyframes pu{{0%,100%{{opacity:.35}}50%{{opacity:1}}}}
    .rise{{animation:rise 1s cubic-bezier(.2,.9,.25,1) both}}
    @keyframes rise{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}
    .floor{{animation:pu 5s ease-in-out infinite}}
  </style>
  <g clip-path="url(#clip)">
    <rect width="{W}" height="{H}" fill="url(#bg)"/>
    <rect width="{W}" height="{H}" fill="url(#sun)"/>
    <rect width="{W}" height="{H}" fill="url(#g2)"/>
    <g fill="#5eead4">
      <circle cx="60" cy="40" r="1.6" class="pulse"/><circle cx="300" cy="28" r="1.2" class="pulse" style="animation-delay:1s"/>
      <circle cx="610" cy="34" r="1.8" class="pulse" style="animation-delay:2s"/><circle cx="880" cy="190" r="1.4" class="pulse" style="animation-delay:.5s"/>
      <circle cx="230" cy="196" r="1.3" class="pulse" style="animation-delay:1.5s"/><circle cx="680" cy="200" r="1.5" class="pulse" style="animation-delay:2.5s"/>
    </g>
    <g mask="url(#fm)" stroke="#2dd4bf" stroke-width="1" class="floor">{"".join(lines)}</g>
    <rect x="0" y="{hz - 1}" width="{W}" height="2" fill="url(#line)"/>
    <ellipse cx="118" cy="{hz + 20}" rx="46" ry="7" fill="#00c2a8" class="sh"/>
    <ellipse cx="784" cy="{hz + 18}" rx="52" ry="7" fill="#00c2a8" class="sh2"/>
    {cube}
    {octa}
    <g class="rise">
      <text x="450" y="62" text-anchor="middle" class="mono" font-size="15" fill="#2dd4bf">&gt; hello, world</text>
      <rect class="blink" x="519" y="50" width="8" height="14" fill="#2dd4bf"/>
      {extrude}
      <text x="450" y="134" text-anchor="middle" class="nm" fill="url(#name)" filter="url(#glow)">{esc(name)}</text>
      <rect x="250" y="160" width="400" height="2" fill="url(#line)" class="pulse"/>
      <text x="450" y="190" text-anchor="middle" font-size="16" fill="#cbd5e1" letter-spacing="5">{esc(tagline)}</text>
      <text x="450" y="216" text-anchor="middle" class="mono" font-size="12.5" fill="#64748b">{esc(stack_line)}</text>
    </g>
  </g>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="none" stroke="#1e3a4a" stroke-width="2"/>
</svg>
'''
