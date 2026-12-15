#!/usr/bin/env python3
"""Build the animated SVGs shown on the GitHub profile README.

Each card comes in two widths and two themes:
  <name>-<theme>.svg      880 px wide, for desktop
  <name>-<theme>-sm.svg   440 px wide, for phones (larger text once scaled down)

Cards:
  header   - terminal that compiles and runs about.tpr (static text)
  stats    - contributions, merged pull requests, flagship releases, languages
  releases - latest releases across public repositories

Live data comes from the GitHub GraphQL API, authenticated with GITHUB_TOKEN,
and counts public activity only, so the numbers do not depend on the token.
Animations are plain CSS inside the SVG, so they play inside <img> on GitHub
(no scripts, no external fonts). Every animated element's resting style is its
final state, so prefers-reduced-motion simply switches animations off.

Standard library only.
"""

import argparse
import datetime as dt
import json
import os
import sys
import urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("PROFILE_USER", "hamer1818")
FLAGSHIP = os.environ.get("PROFILE_FLAGSHIP", "TulparLang")

THEMES = {
    "dark": {
        "bg": "#0d1117", "border": "#30363d", "text": "#e6edf3", "muted": "#8b949e",
        "accent": "#7aa2f7", "green": "#9ece6a", "track": "#21262d",
    },
    "light": {
        "bg": "#ffffff", "border": "#d0d7de", "text": "#1f2328", "muted": "#59636e",
        "accent": "#0969da", "green": "#1a7f37", "track": "#eaeef2",
    },
}

MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"

# Markup and config languages that would drown out the real ones in the bar.
SKIP_LANGUAGES = {
    "HTML", "CSS", "SCSS", "MDX", "Makefile", "Dockerfile", "CMake", "Batchfile",
    "PowerShell", "Roff", "M4", "NSIS", "Inno Setup", "GLSL", "Procfile", "Jinja",
}

QUERY = """
query($login: String!, $flagship: String!, $prs: String!) {
  user(login: $login) {
    contributionsCollection { contributionCalendar { totalContributions } }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      nodes {
        name isArchived
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
        releases(first: 3, orderBy: {field: CREATED_AT, direction: DESC}) {
          nodes { tagName publishedAt isDraft isPrerelease }
        }
      }
    }
  }
  repository(owner: $login, name: $flagship) {
    releases { totalCount }
    latestRelease { tagName }
  }
  merged: search(query: $prs, type: ISSUE) { issueCount }
}
"""


# ---------------------------------------------------------------- data

def fetch(token, now):
    since = (now - dt.timedelta(days=365)).date().isoformat()
    variables = {
        "login": USER,
        "flagship": FLAGSHIP,
        "prs": f"author:{USER} type:pr is:public is:merged created:>={since}",
    }
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-builder"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        sys.exit(f"GraphQL errors: {payload['errors']}")
    return payload["data"]


def summarize(data, now):
    user = data["user"]
    repos = user["repositories"]["nodes"]
    flagship = data.get("repository") or {}

    langs = {}
    for repo in repos:
        if repo["isArchived"]:
            continue
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            if name in SKIP_LANGUAGES:
                continue
            size, color = langs.get(name, (0, edge["node"]["color"]))
            langs[name] = (size + edge["size"], color or "#8b949e")
    total = sum(size for size, _ in langs.values()) or 1
    ranked = sorted(langs.items(), key=lambda kv: -kv[1][0])
    top = [(name, size / total, color) for name, (size, color) in ranked[:5]]
    rest = 1 - sum(share for _, share, _ in top)
    if rest > 0.005:
        top.append(("Other", rest, "#8b949e"))

    releases = []
    for repo in repos:
        if repo["isArchived"] or repo["name"] == USER:
            continue
        for rel in repo["releases"]["nodes"]:
            if rel["isDraft"] or rel["isPrerelease"] or not rel["publishedAt"]:
                continue
            when = dt.datetime.fromisoformat(rel["publishedAt"].replace("Z", "+00:00"))
            releases.append((when, repo["name"], rel["tagName"]))
            break
    releases.sort(reverse=True)

    return {
        "contributions": user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "merged_prs": data["merged"]["issueCount"],
        "flagship_releases": (flagship.get("releases") or {}).get("totalCount", 0),
        "flagship_tag": (flagship.get("latestRelease") or {}).get("tagName", "—"),
        "languages": top,
        "releases": [(name, tag, when, age(when, now)) for when, name, tag in releases[:5]],
    }


def age(when, now):
    days = (now.date() - when.date()).days
    if days <= 0:
        return "today"
    if days == 1:
        return "yesterday"
    if days < 14:
        return f"{days} days ago"
    if days < 60:
        return f"{days // 7} weeks ago"
    if days < 365:
        return f"{days // 30} months ago"
    return f"{days // 365} year{'s' if days >= 730 else ''} ago"


# ---------------------------------------------------------------- animation

class Timeline:
    """Collects one @keyframes rule per element on a shared clock."""

    def __init__(self, total):
        self.total = total
        self.rules = []

    def _pct(self, t):
        return f"{max(0.0, min(t, self.total)) / self.total * 100:.3f}%"

    def keyframes(self, frames):
        """frames: (time, declarations[, timing function for the next segment])"""
        name = f"k{len(self.rules)}"
        parts = []
        for frame in frames:
            t, decl = frame[0], frame[1]
            if len(frame) > 2:
                decl += f";animation-timing-function:{frame[2]}"
            parts.append(f"{self._pct(t)}{{{decl}}}")
        self.rules.append(
            f"@keyframes {name}{{{''.join(parts)}}}"
            f".{name}{{animation:{name} {self.total}s linear both}}"
        )
        return name

    def appear(self, t, dx=0, dy=4, dur=0.3):
        hidden = f"opacity:0;transform:translate({dx}px,{dy}px)"
        shown = "opacity:1;transform:translate(0,0)"
        return self.keyframes([(0, hidden), (t, hidden, "ease-out"), (t + dur, shown), (self.total, shown)])

    def window(self, start, end):
        """Visible only in [start, end): used for count-up frames."""
        off, on = "opacity:0", "opacity:1"
        return self.keyframes([(0, off), (start, off, "steps(1,end)"), (start + 0.001, on),
                               (end, on, "steps(1,end)"), (end + 0.001, off), (self.total, off)])

    def from_time(self, start):
        off, on = "opacity:0", "opacity:1"
        return self.keyframes([(0, off), (start, off, "steps(1,end)"), (start + 0.001, on), (self.total, on)])

    def css(self):
        return "".join(self.rules)


def svg(width, height, theme, timeline, body, extra_css="", title=""):
    c = THEMES[theme]
    css = (
        f"svg{{fill:{c['text']}}}text{{font-family:{SANS}}}"
        f".mono{{font-family:{MONO}}}"
        f".muted{{fill:{c['muted']}}}"
        f".accent{{fill:{c['accent']}}}"
        f".grow{{transform-box:fill-box;transform-origin:left center}}"
        f"{timeline.css()}{extra_css}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">'
        f"<title>{escape(title)}</title><style>{css}</style>"
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="10" '
        f'fill="{c["bg"]}" stroke="{c["border"]}"/>'
        f"{body}</svg>\n"
    )


def count_up(tl, out, value, x, y, attrs, start):
    """Stack of texts that tick from 0 to value; only the final one stays."""
    steps, step = 14, 0.06
    if not isinstance(value, int) or value <= 0:
        out.append(f'<text x="{x}" y="{y}" {attrs}>{escape(str(value))}</text>')
        return
    for k in range(1, steps):
        frac = 1 - (1 - k / steps) ** 3
        cls = tl.window(start + (k - 1) * step, start + k * step)
        out.append(f'<text x="{x}" y="{y}" {attrs} class="{cls}" style="opacity:0">{int(value * frac):,}</text>')
    out.append(f'<text x="{x}" y="{y}" {attrs} class="{tl.from_time(start + (steps - 1) * step)}">{value:,}</text>')


# ---------------------------------------------------------------- header

def header(theme, compact):
    c = THEMES[theme]
    W, H = (440, 300) if compact else (880, 330)
    tl = Timeline(5.6)
    char = 9.0     # advance per character; textLength pins the typed lines to it
    x0 = 24 if compact else 28
    out = []

    out.append(f'<line x1="1" y1="40" x2="{W - 1}" y2="40" stroke="{c["border"]}"/>')
    for i, dot in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")):
        out.append(f'<circle cx="{24 + i * 20}" cy="20" r="6" fill="{dot}"/>')
    out.append(f'<text x="{W / 2}" y="25" text-anchor="middle" class="mono muted" font-size="13">'
               f"hamza@tulpar: ~</text>")

    def prompt(y, t):
        cls = "mono " + tl.appear(t, dy=0, dur=0.05) if t else "mono"
        out.append(f'<text x="{x0}" y="{y}" class="{cls}" font-size="15" fill="{c["green"]}" '
                   f'font-weight="700">❯</text>')

    def typed(y, cmd, t_show, t0, t_hide):
        n = len(cmd)
        width = n * char
        tx = x0 + 2 * char
        t1 = t0 + n * 0.045
        out.append(f'<text x="{tx}" y="{y}" class="mono" font-size="15" textLength="{width}" '
                   f'lengthAdjust="spacingAndGlyphs" xml:space="preserve">{escape(cmd)}</text>')
        cover = tl.keyframes([(0, "transform:translateX(0)"),
                              (t0, "transform:translateX(0)", f"steps({n},end)"),
                              (t1, f"transform:translateX({width}px)"),
                              (tl.total, f"transform:translateX({width}px)")])
        out.append(f'<rect x="{tx - 1}" y="{y - 15}" width="{width + 12}" height="21" fill="{c["bg"]}" '
                   f'class="{cover}" style="transform:translateX({width}px)"/>')
        cursor = tl.keyframes([(0, "opacity:0;transform:translateX(0)"),
                               (t_show, "opacity:0;transform:translateX(0)", "steps(1,end)"),
                               (t_show + 0.01, "opacity:1;transform:translateX(0)"),
                               (t0, "opacity:1;transform:translateX(0)", f"steps({n},end)"),
                               (t1, f"opacity:1;transform:translateX({width}px)"),
                               (t_hide, f"opacity:1;transform:translateX({width}px)", "steps(1,end)"),
                               (t_hide + 0.01, f"opacity:0;transform:translateX({width}px)"),
                               (tl.total, f"opacity:0;transform:translateX({width}px)")])
        out.append(f'<rect x="{tx}" y="{y - 13}" width="{char}" height="17" fill="{c["accent"]}" '
                   f'class="{cursor}" style="opacity:0"/>')
        return t1

    def line(y, t, content, size=15, cls="mono", fill=None, weight=None):
        attrs = f' fill="{fill}"' if fill else ""
        attrs += f' font-weight="{weight}"' if weight else ""
        out.append(f'<text x="{x0}" y="{y}" class="{cls} {tl.appear(t)}" font-size="{size}"{attrs} '
                   f'xml:space="preserve">{content}</text>')

    check = f'<tspan fill="{c["green"]}">✓</tspan>'
    y = 76
    prompt(y, 0)
    if compact:
        done = typed(y, "tulpar build about.tpr", 0, 0.5, 1.7)
        line(y + 28, done + 0.35, f"  {check} native binary, no runtime")
        y2 = y + 66
    else:
        done = typed(y, "tulpar build about.tpr -o hamza", 0, 0.5, 2.0)
        line(y + 28, done + 0.35, f"  {check} parsed · type-checked · lowered to LLVM IR · linked")
        line(y + 54, done + 0.7, f'  {check} <tspan fill="{c["accent"]}">./hamza</tspan>'
                                 f'<tspan fill="{c["muted"]}">  native · single binary · no runtime</tspan>')
        y2 = y + 92
    t_run = done + (0.8 if compact else 1.1)
    prompt(y2, t_run)
    done2 = typed(y2, "./hamza", t_run, t_run + 0.4, t_run + 0.9)
    t = done2 + 0.35
    if compact:
        line(y2 + 40, t, "Hamza Ortatepe", size=24, cls="", weight="700")
        line(y2 + 66, t + 0.25, "Backend &amp; systems developer", size=15, cls="", fill=c["accent"])
        line(y2 + 88, t + 0.4, "creator of TulparLang", size=15, cls="", fill=c["accent"])
        line(y2 + 112, t + 0.55, "C · C++ · Python · Linux", size=13, fill=c["muted"])
    else:
        line(y2 + 42, t, "Hamza Ortatepe", size=26, cls="", weight="700")
        line(y2 + 72, t + 0.25, "Backend &amp; systems developer  ·  creator of TulparLang", size=16, cls="",
             fill=c["accent"])
        line(y2 + 98, t + 0.5, "C · C++ · Python   —   compilers, native tools, Linux", size=14,
             fill=c["muted"])

    y3 = H - 22
    t_end = t + 0.9
    prompt(y3, t_end)
    blink = "@keyframes blink{50%{opacity:0}}.blink{animation:blink 1.1s steps(1,end) infinite;" \
            f"animation-delay:{t_end:.2f}s}}"
    out.append(f'<g class="blink"><rect x="{x0 + 2 * char}" y="{y3 - 13}" width="{char}" height="17" '
               f'fill="{c["accent"]}" class="{tl.appear(t_end, dy=0, dur=0.05)}"/></g>')

    title = "Terminal: TulparLang compiles about.tpr; running it prints Hamza Ortatepe, " \
            "backend and systems developer, creator of TulparLang"
    return svg(W, H, theme, tl, "".join(out), blink, title)


# ---------------------------------------------------------------- stats

def stats(theme, s, compact):
    c = THEMES[theme]
    W = 440 if compact else 880
    pad, gap = (16, 10) if compact else (24, 16)
    tl = Timeline(3.2)
    out = []

    tiles = [
        (s["contributions"], "contributions", "in the last year"),
        (s["merged_prs"], "merged pull requests", "in the last year"),
        (s["flagship_releases"], f"{FLAGSHIP} releases", f"latest {s['flagship_tag']}"),
    ]
    tw = (W - 2 * pad - 2 * gap) / 3
    th = 104 if compact else 118
    num_size, num_y = (26, 54) if compact else (32, 62)
    lab_size, lab_y = (11.5, 76) if compact else (13, 86)
    for i, (value, label, sub) in enumerate(tiles):
        x = pad + i * (tw + gap)
        t = 0.1 + i * 0.15
        g = tl.appear(t, dy=8, dur=0.4)
        out.append(f'<g class="{g}"><rect x="{x:.1f}" y="18" width="{tw:.1f}" height="{th}" rx="8" fill="none" '
                   f'stroke="{c["border"]}"/>')
        tx = x + (12 if compact else 16)
        out.append(f'<text x="{tx:.1f}" y="{18 + lab_y}" font-size="{lab_size}">{escape(label)}</text>')
        out.append(f'<text x="{tx:.1f}" y="{18 + lab_y + lab_size + 5}" class="muted" '
                   f'font-size="{lab_size}">{escape(sub)}</text></g>')
        fill = c["accent"] if i == 2 else c["text"]
        count_up(tl, out, value, f"{tx:.1f}", 18 + num_y,
                 f'font-size="{num_size}" font-weight="700" fill="{fill}"', t + 0.25)

    # language bar
    y = 18 + th + 30
    out.append(f'<text x="{pad}" y="{y}" class="muted" font-size="11.5" font-weight="600" '
               f'letter-spacing="1">MOST USED LANGUAGES · BY CODE SIZE</text>')
    bx, by, bw, bh = pad, y + 12, W - 2 * pad, 10
    out.append(f'<defs><clipPath id="bar"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="5"/></clipPath></defs>')
    out.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="5" fill="{c["track"]}"/>')
    out.append('<g clip-path="url(#bar)">')
    x, t = bx, 0.8
    for name, share, color in s["languages"]:
        w = bw * share
        dur = max(0.12, 0.9 * share)
        grow = tl.keyframes([(0, "transform:scaleX(0)"), (t, "transform:scaleX(0)", "ease-out"),
                             (t + dur, "transform:scaleX(1)"), (tl.total, "transform:scaleX(1)")])
        out.append(f'<rect x="{x:.2f}" y="{by}" width="{w + 0.5:.2f}" height="{bh}" fill="{color}" class="grow {grow}"/>')
        x += w
        t += dur * 0.8
    out.append("</g>")

    lx, ly = pad, by + bh + 26
    for i, (name, share, color) in enumerate(s["languages"]):
        width = 16 + len(f"{name} {share * 100:.1f}%") * 7.2 + 18
        if lx + width > W - pad + 18:
            lx, ly = pad, ly + 22
        g = tl.appear(1.0 + i * 0.1, dy=4)
        out.append(f'<g class="{g}"><circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{color}"/>'
                   f'<text x="{lx + 16}" y="{ly}" font-size="13">{escape(name)} '
                   f'<tspan class="muted">{share * 100:.1f}%</tspan></text></g>')
        lx += width
    H = ly + 20

    title = (f"{s['contributions']:,} contributions and {s['merged_prs']:,} merged pull requests in the last year; "
             f"{s['flagship_releases']} {FLAGSHIP} releases, latest {s['flagship_tag']}. Languages by code size: "
             + ", ".join(f"{n} {sh * 100:.0f}%" for n, sh, _ in s["languages"]))
    return svg(W, H, theme, tl, "".join(out), title=title)


# ---------------------------------------------------------------- releases

def releases(theme, s, compact):
    c = THEMES[theme]
    rows = s["releases"]
    W = 440 if compact else 880
    pad = 16 if compact else 24
    row_h = 44
    H = 16 + row_h * max(len(rows), 1) + 8
    tl = Timeline(2.4)
    out = []
    pulse = ("@keyframes pulse{0%{transform:scale(1);opacity:.6}100%{transform:scale(3.2);opacity:0}}"
             ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 1.8s ease-out infinite}")

    if not rows:
        out.append(f'<text x="{pad}" y="44" class="muted" font-size="14">No releases yet.</text>')
    name_x, pill_x = (pad + 20, 160) if compact else (50, 250)
    for i, (repo, tag, when, rel_age) in enumerate(rows):
        y = 16 + i * row_h
        cy = y + row_h / 2
        g = tl.appear(0.15 + i * 0.12, dx=-14, dy=0, dur=0.4)
        out.append(f'<g class="{g}">')
        if i > 0:
            out.append(f'<line x1="{pad}" y1="{y}" x2="{W - pad}" y2="{y}" stroke="{c["border"]}" stroke-dasharray="2 4"/>')
        dot = c["green"] if i == 0 else c["muted"]
        if i == 0:
            out.append(f'<circle cx="{pad + 8}" cy="{cy}" r="4" fill="{dot}" class="pulse"/>')
        out.append(f'<circle cx="{pad + 8}" cy="{cy}" r="4" fill="{dot}"/>')
        out.append(f'<text x="{name_x}" y="{cy + 5}" font-size="{14 if compact else 15}" '
                   f'font-weight="600">{escape(repo)}</text>')
        tw = len(tag) * 7.8
        out.append(f'<rect x="{pill_x}" y="{cy - 12}" width="{tw + 18}" height="24" rx="12" fill="none" '
                   f'stroke="{c["accent"]}"/>')
        out.append(f'<text x="{pill_x + 9}" y="{cy + 4.5}" class="mono accent" font-size="13" textLength="{tw}" '
                   f'lengthAdjust="spacingAndGlyphs">{escape(tag)}</text>')
        when_text = rel_age if compact else f"{rel_age}  ·  {when:%b %d, %Y}"
        out.append(f'<text x="{W - pad}" y="{cy + 5}" text-anchor="end" class="muted" font-size="13">'
                   f'{escape(when_text)}</text>')
        out.append("</g>")

    title = "Latest releases: " + "; ".join(f"{r} {t} ({a})" for r, t, _, a in rows)
    return svg(W, H, theme, tl, "".join(out), pulse, title)


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="dist")
    ap.add_argument("--data", help="read API data from this JSON file instead of calling GitHub")
    args = ap.parse_args()

    now = dt.datetime.now(dt.timezone.utc)
    if args.data:
        with open(args.data) as fh:
            data = json.load(fh)
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            sys.exit("GITHUB_TOKEN is not set")
        data = fetch(token, now)

    s = summarize(data, now)
    os.makedirs(args.out, exist_ok=True)
    for theme in THEMES:
        for compact in (False, True):
            suffix = f"-{theme}{'-sm' if compact else ''}.svg"
            for name, content in (("header", header(theme, compact)),
                                  ("stats", stats(theme, s, compact)),
                                  ("releases", releases(theme, s, compact))):
                with open(os.path.join(args.out, name + suffix), "w", encoding="utf-8") as fh:
                    fh.write(content)
    print(json.dumps({k: v for k, v in s.items() if k not in ("releases", "languages")}, indent=1))
    for name, share, _ in s["languages"]:
        print(f"  {name} {share * 100:.1f}%")
    for repo, tag, _, rel_age in s["releases"]:
        print(f"  {repo} {tag} ({rel_age})")


if __name__ == "__main__":
    main()
