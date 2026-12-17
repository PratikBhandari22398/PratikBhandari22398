#!/usr/bin/env python3
"""
Generate self-updating SVGs for PratikBhandari22398 GitHub profile README.
Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = "PratikBhandari22398"
REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "assets"

# Crisp 46x22 ASCII art derived from Pratik's current GitHub Detective Octocat avatar
ASCII_OCTOCAT = [
    "                          -+                  ",
    "                         -M*                  ",
    "                         -MM+                 ",
    "                          -%%*                ",
    "                           +*+                ",
    "                 +****+ :: %+                 ",
    "              -*%MMM%M%*:::*+::               ",
    "            --%MMMM%%MM-:::**:::              ",
    "           @@MMMMMMMMMM+::*@-:::-++           ",
    "           %M*%%MMMMMMM+:+@*:::: ++           ",
    "         *%M%*++++****+::: *+M-:: ::          ",
    "          -+*%%%%%%**+:::::-*%:: :            ",
    "    --------+%*- -+++--:::-@M :               ",
    "    ---------+%M%***M@M ::%MM:                ",
    "               +%@@@@@%: ++++                 ",
    "                 +*****:: --                  ",
    "                 -%%%%*  :                    ",
    "                **%-***   -:                  ",
    "              ++++*+%+*-                      ",
    "             -MMM*MMM%M:::::                  ",
    "             -%%%+%%%MM:::::::                ",
    "              :::::::::::::::::               ",
]

THEMES = {
    "dark": {
        "bg": "#0d1117",
        "card_bg": "#161b22",
        "border": "#30363d",
        "ascii": "#c9d1d9",
        "ascii_accent": "#58a6ff",
        "title": "#e6edf3",
        "key": "#ffa657",
        "dots": "#484f58",
        "val": "#79c0ff",
        "muted": "#8b949e",
        "green": "#3fb950",
        "cyan": "#39c5cf",
        "purple": "#bc8cff",
        "ring_track": "#21262d",
    },
    "light": {
        "bg": "#ffffff",
        "card_bg": "#f6f8fa",
        "border": "#d0d7de",
        "ascii": "#24292f",
        "ascii_accent": "#0969da",
        "title": "#1f2328",
        "key": "#bc4c00",
        "dots": "#afb8c1",
        "val": "#0969da",
        "muted": "#656d76",
        "green": "#1a7f37",
        "cyan": "#0550ae",
        "purple": "#8250df",
        "ring_track": "#eaeef2",
    },
}


def fetch_github_stats(token: str | None, fallback_json: Path | None) -> dict:
    """Fetch live GitHub metrics via GraphQL API, with safe local snapshot fallback."""
    now_year = dt.datetime.now(dt.timezone.utc).year
    year_blocks = "\n".join(
        f"""
        c{y}: contributionsCollection(from: "{y}-01-01T00:00:00Z", to: "{y}-12-31T23:59:59Z") {{
          totalCommitContributions
          totalIssueContributions
          totalPullRequestContributions
          totalPullRequestReviewContributions
          restrictedContributionsCount
          contributionCalendar {{ totalContributions }}
        }}"""
        for y in range(2025, now_year + 1)
    )
    query = f"""
    query($login: String!) {{
      user(login: $login) {{
        name
        login
        createdAt
        followers {{ totalCount }}
        following {{ totalCount }}
        repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER) {{
          totalCount
          nodes {{
            name
            stargazerCount
            forkCount
            languages(first: 10, orderBy: {{field: SIZE, direction: DESC}}) {{
              edges {{
                size
                node {{ name color }}
              }}
            }}
            defaultBranchRef {{
              target {{
                ... on Commit {{
                  history {{ totalCount }}
                }}
              }}
            }}
          }}
        }}
        {year_blocks}
      }}
    }}
    """

    if token:
        payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": f"{USERNAME}-profile-updater",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                if body.get("data", {}).get("user"):
                    return body["data"]["user"]
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            print(f"Warning: GraphQL request failed ({exc}); checking fallback.", file=sys.stderr)

    if fallback_json and fallback_json.exists():
        raw = json.loads(fallback_json.read_text(encoding="utf-8-sig"))
        if "data" in raw and "user" in raw["data"]:
            return raw["data"]["user"]
        return raw

    raise RuntimeError("No GitHub token provided and no fallback stats JSON available.")


def compute_uptime(created_at_iso: str) -> str:
    """Format account age cleanly as Xy Ym Zd (or readable years/months/days)."""
    created = dt.datetime.fromisoformat(created_at_iso.replace("Z", "+00:00")).date()
    today = dt.datetime.now(dt.timezone.utc).date()

    years = today.year - created.year
    months = today.month - created.month
    days = today.day - created.day

    if days < 0:
        months -= 1
        prev_month_end = today.replace(day=1) - dt.timedelta(days=1)
        days += prev_month_end.day
    if months < 0:
        years -= 1
        months += 12

    parts = []
    if years:
        parts.append(f"{years} year" + ("s" if years != 1 else ""))
    if months:
        parts.append(f"{months} month" + ("s" if months != 1 else ""))
    parts.append(f"{days} day" + ("s" if days != 1 else ""))
    return ", ".join(parts)


def aggregate_metrics(user: dict) -> dict:
    """Aggregate public repos, stars, commits, contributions, and languages."""
    repos = user.get("repositories", {}).get("nodes", [])
    public_repos = user.get("repositories", {}).get("totalCount", len(repos))
    stars = sum(r.get("stargazerCount", 0) for r in repos)
    followers = user.get("followers", {}).get("totalCount", 0)
    branch_commits = sum(
        (r.get("defaultBranchRef") or {}).get("target", {}).get("history", {}).get("totalCount", 0)
        for r in repos
    )

    total_contribs = 0
    total_prs = 0
    total_issues = 0
    yearly_contribs: dict[str, int] = {}
    for k, v in user.items():
        if k.startswith("c20") and isinstance(v, dict):
            yr = k[1:]
            c_yr = v.get("contributionCalendar", {}).get("totalContributions", 0)
            yearly_contribs[yr] = c_yr
            total_contribs += c_yr
            total_prs += v.get("totalPullRequestContributions", 0)
            total_issues += v.get("totalIssueContributions", 0)

    lang_bytes: dict[str, int] = {}
    lang_colors: dict[str, str] = {}
    for r in repos:
        for edge in r.get("languages", {}).get("edges", []):
            node = edge.get("node", {})
            name = node.get("name")
            if not name:
                continue
            lang_bytes[name] = lang_bytes.get(name, 0) + edge.get("size", 0)
            lang_colors[name] = node.get("color") or "#8b949e"

    total_bytes = max(1, sum(lang_bytes.values()))
    langs_sorted = [
        {
            "name": name,
            "bytes": size,
            "pct": (size * 100.0) / total_bytes,
            "color": lang_colors[name],
        }
        for name, size in sorted(lang_bytes.items(), key=lambda item: -item[1])
    ]

    uptime = compute_uptime(user.get("createdAt", "2025-02-23T08:59:21Z"))
    updated_date = dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y")

    return {
        "public_repos": public_repos,
        "stars": stars,
        "followers": followers,
        "branch_commits": branch_commits,
        "total_contribs": total_contribs,
        "total_prs": total_prs,
        "total_issues": total_issues,
        "yearly_contribs": dict(sorted(yearly_contribs.items())),
        "languages": langs_sorted,
        "uptime": uptime,
        "updated_date": updated_date,
    }


def make_banner_svg() -> str:
    """Create a sleek cyber/synthwave hero banner inspired by Image 2."""
    stars = [
        (85, 42, 1.5, 0.7), (140, 88, 1.1, 0.5), (225, 34, 1.8, 0.8),
        (315, 62, 1.2, 0.5), (420, 26, 1.4, 0.6), (780, 30, 1.3, 0.6),
        (895, 58, 1.8, 0.85), (975, 28, 1.2, 0.5), (1080, 74, 1.6, 0.75),
        (1135, 38, 1.2, 0.6), (260, 145, 1.1, 0.45), (940, 138, 1.3, 0.55),
    ]
    star_elems = "\n    ".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="#e2e8f0" opacity="{op}"/>'
        for x, y, r, op in stars
    )

    # Perspective synthwave grid lines at bottom
    v_lines = []
    for i in range(-8, 9):
        top_x = 600 + i * 48
        bot_x = 600 + i * 135
        v_lines.append(
            f'<line x1="{top_x}" y1="210" x2="{bot_x}" y2="300" stroke="#7c3aed" stroke-width="1" opacity="0.32"/>'
        )
    h_lines = []
    for y, op in [(210, 0.35), (224, 0.30), (242, 0.28), (264, 0.25), (288, 0.22)]:
        h_lines.append(
            f'<line x1="0" y1="{y}" x2="1200" y2="{y}" stroke="#22d3ee" stroke-width="1" opacity="{op}"/>'
        )

    grid_svg = "\n    ".join(v_lines + h_lines)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="300" viewBox="0 0 1200 300" role="img" aria-label="Pratik Bhandari - Full Stack Developer and AI Engineer">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070919"/>
      <stop offset="48%" stop-color="#141136"/>
      <stop offset="100%" stop-color="#210e3d"/>
    </linearGradient>
    <radialGradient id="glowLeft" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#22d3ee" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#22d3ee" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowRight" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ec4899" stop-opacity="0.36"/>
      <stop offset="100%" stop-color="#ec4899" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="planet1" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#67e8f9"/>
      <stop offset="55%" stop-color="#6366f1"/>
      <stop offset="100%" stop-color="#312e81"/>
    </linearGradient>
    <linearGradient id="planet2" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#f472b6"/>
      <stop offset="55%" stop-color="#9333ea"/>
      <stop offset="100%" stop-color="#3b0764"/>
    </linearGradient>
    <linearGradient id="titleGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="55%" stop-color="#e0f2fe"/>
      <stop offset="100%" stop-color="#c4b5fd"/>
    </linearGradient>
    <clipPath id="clipBanner">
      <rect width="1200" height="300" rx="16"/>
    </clipPath>
  </defs>

  <g clip-path="url(#clipBanner)">
    <rect width="1200" height="300" fill="url(#bgGrad)"/>

    <!-- Ambient nebula glows -->
    <circle cx="195" cy="185" r="190" fill="url(#glowLeft)"/>
    <circle cx="1015" cy="115" r="195" fill="url(#glowRight)"/>

    <!-- Starfield -->
    {star_elems}

    <!-- Perspective Cyber Horizon Grid -->
    <rect x="0" y="210" width="1200" height="90" fill="#09081b" opacity="0.55"/>
    {grid_svg}
    <line x1="0" y1="210" x2="1200" y2="210" stroke="#38bdf8" stroke-width="1.5" opacity="0.45"/>

    <!-- Left Glowing Planet -->
    <circle cx="170" cy="178" r="56" fill="url(#planet1)" opacity="0.92"/>
    <ellipse cx="170" cy="178" rx="88" ry="18" fill="none" stroke="#a5f3fc" stroke-width="2.5" opacity="0.65" transform="rotate(-14 170 178)"/>
    <path d="M 102 198 Q 170 218 238 158" fill="none" stroke="#67e8f9" stroke-width="2" opacity="0.75"/>

    <!-- Right Ringed Planet -->
    <circle cx="1030" cy="118" r="46" fill="url(#planet2)" opacity="0.92"/>
    <ellipse cx="1030" cy="118" rx="76" ry="16" fill="none" stroke="#f9a8d4" stroke-width="2.5" opacity="0.7" transform="rotate(16 1030 118)"/>

    <!-- Floating Code Accents -->
    <g fill="none" stroke="#38bdf8" stroke-width="2.2" opacity="0.7" stroke-linecap="round" stroke-linejoin="round">
      <polyline points="82,92 68,104 82,116"/>
      <line x1="94" y1="89" x2="88" y2="119"/>
      <polyline points="100,92 114,104 100,116"/>
    </g>
    <g fill="none" stroke="#f472b6" stroke-width="2" opacity="0.7" stroke-linecap="round">
      <path d="M 1090 198 Q 1104 184 1118 198 T 1146 198"/>
      <circle cx="1116" cy="52" r="5" fill="#22d3ee" stroke="none" opacity="0.75"/>
    </g>

    <!-- Status Pill -->
    <g transform="translate(462, 42)">
      <rect width="276" height="28" rx="14" fill="#0f172a" fill-opacity="0.78" stroke="#38bdf8" stroke-opacity="0.45" stroke-width="1"/>
      <circle cx="20" cy="14" r="4.5" fill="#34d399"/>
      <text x="34" y="18.5" font-family="'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif" font-size="11.5" font-weight="600" letter-spacing="1.4" fill="#e2e8f0">OPEN TO WORK &amp; CLIENT PROJECTS</text>
    </g>

    <!-- Main Name & Role -->
    <text x="600" y="138" text-anchor="middle" font-family="'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif" font-size="56" font-weight="900" letter-spacing="3.5" fill="url(#titleGrad)">PRATIK BHANDARI</text>
    <text x="600" y="176" text-anchor="middle" font-family="'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif" font-size="21.5" font-weight="600" letter-spacing="0.8" fill="#67e8f9">Full Stack Developer  •  AI Engineer  •  Freelancer</text>

    <!-- Core Pillars -->
    <text x="600" y="246" text-anchor="middle" font-family="'Cascadia Code', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="14.5" font-weight="600" letter-spacing="2.2" fill="#e2e8f0">NEXT.JS  •  TYPESCRIPT  •  NODE.JS  •  PYTHON  •  AGENTIC AI</text>
  </g>
  <rect x="0.5" y="0.5" width="1199" height="299" rx="16" fill="none" stroke="#6366f1" stroke-opacity="0.35"/>
</svg>
'''


def make_neofetch_svg(mode: str, m: dict) -> str:
    """Create Light/Dark Neofetch terminal card SVG (Andrew6rant style)."""
    t = THEMES[mode]
    lang_aliases = {"TypeScript": "TS", "JavaScript": "JS"}
    top_langs = ", ".join(
        f"{lang_aliases.get(l['name'], l['name'])} ({l['pct']:.1f}%)"
        for l in m["languages"][:3]
    )

    # Build right-side lines: tuple of (kind, key, val)
    rows = [
        ("header", "pratik@bhandari", ""),
        ("kv", "OS", "Windows 11, Linux, Android"),
        ("kv", "Uptime", m["uptime"]),
        ("kv", "Location", "Pune, Maharashtra, India (IST)"),
        ("kv", "Role", "Full Stack Developer, AI Engineer & Freelancer"),
        ("kv", "B.Tech", "Computer Engg @ Nutan College (NCER), Talegaon"),
        ("kv", "Diploma", "Computer Engg @ RMDIT, Pune (2023-2026)"),
        ("kv", "Experience", "Freelancer & Ex-Intern @ RbTech Services"),
        ("kv", "IDE", "VS Code, Cursor, Android Studio"),
        ("blank", "", ""),
        ("kv", "Languages.Code", "TypeScript, JavaScript, Python, Java, C++"),
        ("kv", "Stack.Web", "React, Next.js, Node.js, Express, FastAPI"),
        ("kv", "Stack.Database", "PostgreSQL, Supabase, MongoDB, MySQL"),
        ("kv", "Focus.AI", "Gemini AI, Agentic Workflows, OCR, ML"),
        ("blank", "", ""),
        ("header", "- Contact", ""),
        ("kv", "Email", "pratikbhandarisb517@gmail.com"),
        ("kv", "LinkedIn", "in/pratik-bhandari-b76456280"),
        ("kv", "Instagram", "@pratik_bhandari223988"),
        ("kv", "GitHub", "github.com/PratikBhandari22398"),
        ("blank", "", ""),
        ("header", "- GitHub Stats", ""),
        ("kv", "Repos & Stars", f"{m['public_repos']} Public Repos | {m['stars']} Stars | {m['followers']} Followers"),
        ("kv", "Activity", f"{m['total_contribs']} Contribs | {m['branch_commits']} Commits | {m['total_prs']} PRs"),
        ("kv", "Top Languages", top_langs),
    ]

    total_cols = 68
    line_height = 20
    start_y = 54
    right_x = 408

    ascii_elems = []
    ascii_start_y = start_y + 30
    for idx, line in enumerate(ASCII_OCTOCAT):
        y = ascii_start_y + idx * line_height
        escaped = html.escape(line)
        ascii_elems.append(
            f'<text x="24" y="{y}" xml:space="preserve" fill="{t["ascii"]}">{escaped}</text>'
        )

    info_elems = []
    for idx, (kind, key, val) in enumerate(rows):
        y = start_y + idx * line_height
        if kind == "blank":
            continue
        if kind == "header":
            dashes = "-" * max(3, total_cols - len(key) - 1)
            info_elems.append(
                f'<text x="{right_x}" y="{y}" xml:space="preserve">'
                f'<tspan fill="{t["title"]}" font-weight="700">{html.escape(key)}</tspan> '
                f'<tspan fill="{t["dots"]}">{dashes}</tspan></text>'
            )
        elif kind == "kv":
            prefix = f". {key}:"
            dot_count = max(2, total_cols - len(prefix) - len(val) - 2)
            dots = "." * dot_count
            info_elems.append(
                f'<text x="{right_x}" y="{y}" xml:space="preserve">'
                f'<tspan fill="{t["dots"]}">. </tspan>'
                f'<tspan fill="{t["key"]}" font-weight="600">{html.escape(key)}:</tspan> '
                f'<tspan fill="{t["dots"]}">{dots}</tspan> '
                f'<tspan fill="{t["val"]}">{html.escape(val)}</tspan></text>'
            )

    ascii_block = "\n    ".join(ascii_elems)
    info_block = "\n    ".join(info_elems)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1020" height="572" viewBox="0 0 1020 572" role="img" aria-label="Pratik Bhandari Neofetch Profile Card">
  <rect x="0.5" y="0.5" width="1019" height="571" rx="14" fill="{t["card_bg"]}" stroke="{t["border"]}"/>

  <!-- Terminal titlebar -->
  <circle cx="24" cy="22" r="5.5" fill="#ff5f56"/>
  <circle cx="42" cy="22" r="5.5" fill="#ffbd2e"/>
  <circle cx="60" cy="22" r="5.5" fill="#27c93f"/>
  <text x="510" y="26" text-anchor="middle" font-family="'Cascadia Code', 'Fira Code', 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" fill="{t["muted"]}">pratik@bhandari — zsh — neofetch --github</text>
  <line x1="1" y1="36" x2="1019" y2="36" stroke="{t["border"]}" opacity="0.65"/>

  <g font-family="'Cascadia Code', 'Fira Code', 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13.5">
    {ascii_block}
    {info_block}
  </g>
</svg>
'''


def make_stats_svg(mode: str, m: dict) -> str:
    """Create GitHub Stats card SVG matching dark/light mode."""
    t = THEMES[mode]
    recent_years = list(m["yearly_contribs"].items())[-2:]
    years_label = "  •  ".join(f"{yr}: {cnt}" for yr, cnt in recent_years)

    # Progress ring calculation (r=38 -> circumference ~238.76)
    circ = 238.76
    fill_ratio = 0.84
    dash_offset = circ * (1 - fill_ratio)

    rows = [
        ("Total Contributions", str(m["total_contribs"]), t["green"]),
        ("Public Commits (Main)", str(m["branch_commits"]), t["val"]),
        ("Public Repositories", str(m["public_repos"]), t["cyan"]),
        ("Total Stars Earned", str(m["stars"]), t["key"]),
        ("Pull Requests", str(m["total_prs"]), t["purple"]),
        ("GitHub Followers", str(m["followers"]), t["val"]),
    ]

    row_svg = []
    for i, (label, val, color) in enumerate(rows):
        y = 76 + i * 28
        row_svg.append(
            f'<circle cx="28" cy="{y - 4}" r="3.5" fill="{color}"/>'
            f'<text x="42" y="{y}" font-size="13.5" fill="{t["muted"]}">{html.escape(label)}:</text>'
            f'<text x="305" y="{y}" text-anchor="end" font-size="14" font-weight="700" fill="{t["title"]}">{html.escape(val)}</text>'
        )
    rows_block = "\n    ".join(row_svg)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="480" height="260" viewBox="0 0 480 260" role="img" aria-label="Pratik Bhandari GitHub Statistics">
  <rect x="0.5" y="0.5" width="479" height="259" rx="12" fill="{t["card_bg"]}" stroke="{t["border"]}"/>

  <g font-family="'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif">
    <text x="24" y="38" font-size="17" font-weight="700" fill="{t["val"]}">GitHub Activity &amp; Impact</text>
    <text x="456" y="38" text-anchor="end" font-size="11.5" fill="{t["muted"]}">Updated {html.escape(m["updated_date"])}</text>
    <line x1="24" y1="50" x2="456" y2="50" stroke="{t["border"]}" opacity="0.7"/>

    {rows_block}

    <!-- Activity Ring -->
    <g transform="translate(392, 134)">
      <circle cx="0" cy="0" r="38" fill="none" stroke="{t["ring_track"]}" stroke-width="8"/>
      <circle cx="0" cy="0" r="38" fill="none" stroke="{t["val"]}" stroke-width="8" stroke-linecap="round"
        stroke-dasharray="{circ:.2f}" stroke-dashoffset="{dash_offset:.2f}" transform="rotate(-90)"/>
      <text x="0" y="-2" text-anchor="middle" font-size="22" font-weight="800" fill="{t["title"]}">{m["total_contribs"]}</text>
      <text x="0" y="16" text-anchor="middle" font-size="10.5" font-weight="600" fill="{t["muted"]}">CONTRIBS</text>
    </g>

    <text x="392" y="210" text-anchor="middle" font-size="11" fill="{t["muted"]}">{html.escape(years_label)}</text>
  </g>
</svg>
'''


def make_langs_svg(mode: str, m: dict) -> str:
    """Create Most Used Languages SVG card from actual repository byte counts."""
    t = THEMES[mode]
    langs = m["languages"][:6]
    other_pct = max(0.0, 100.0 - sum(l["pct"] for l in langs))
    if other_pct >= 0.05:
        langs.append({"name": "Other", "pct": other_pct, "color": t["muted"]})

    # Stacked bar width = 432 (x=24 to x=456)
    bar_w = 432.0
    cur_x = 0.0
    bar_rects = []
    for l in langs:
        seg_w = max(2.0, bar_w * (l["pct"] / 100.0))
        if cur_x + seg_w > bar_w:
            seg_w = bar_w - cur_x
        bar_rects.append(
            f'<rect x="{cur_x:.2f}" y="0" width="{seg_w:.2f}" height="10" fill="{l["color"]}"/>'
        )
        cur_x += seg_w
    bars_block = "\n      ".join(bar_rects)

    legend_items = []
    for i, l in enumerate(langs):
        col = i % 2
        row = i // 2
        lx = 28 + col * 220
        ly = 114 + row * 34
        legend_items.append(
            f'<circle cx="{lx}" cy="{ly - 4}" r="5" fill="{l["color"]}"/>'
            f'<text x="{lx + 12}" y="{ly}" font-size="13.5" font-weight="600" fill="{t["title"]}">{html.escape(l["name"])}</text>'
            f'<text x="{lx + 190}" y="{ly}" text-anchor="end" font-size="13" fill="{t["muted"]}">{l["pct"]:.1f}%</text>'
        )
    legend_block = "\n    ".join(legend_items)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="480" height="260" viewBox="0 0 480 260" role="img" aria-label="Most Used Languages">
  <defs>
    <clipPath id="barClip">
      <rect x="0" y="0" width="432" height="10" rx="5"/>
    </clipPath>
  </defs>
  <rect x="0.5" y="0.5" width="479" height="259" rx="12" fill="{t["card_bg"]}" stroke="{t["border"]}"/>

  <g font-family="'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif">
    <text x="24" y="38" font-size="17" font-weight="700" fill="{t["val"]}">Most Used Languages</text>
    <text x="456" y="38" text-anchor="end" font-size="11.5" fill="{t["muted"]}">Across {m["public_repos"]} Public Repos</text>
    <line x1="24" y1="50" x2="456" y2="50" stroke="{t["border"]}" opacity="0.7"/>

    <g transform="translate(24, 68)" clip-path="url(#barClip)">
      {bars_block}
    </g>

    {legend_block}
  </g>
</svg>
'''


def make_footer_svg() -> str:
    """Create sleek gradient wave footer inspired by Image 2."""
    return '''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="120" viewBox="0 0 1200 120" role="img" aria-label="Profile Footer Wave">
  <defs>
    <linearGradient id="footGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#06b6d4"/>
      <stop offset="50%" stop-color="#6366f1"/>
      <stop offset="100%" stop-color="#ec4899"/>
    </linearGradient>
    <clipPath id="clipFoot">
      <rect width="1200" height="120" rx="12"/>
    </clipPath>
  </defs>
  <g clip-path="url(#clipFoot)">
    <path d="M0,48 C220,104 420,4 660,52 C880,96 1040,20 1200,56 L1200,120 L0,120 Z" fill="url(#footGrad)" opacity="0.92"/>
    <path d="M0,72 C260,26 480,108 760,64 C960,32 1080,82 1200,66 L1200,120 L0,120 Z" fill="#0f172a" opacity="0.35"/>
    <text x="600" y="96" text-anchor="middle" font-family="'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif" font-size="14" font-weight="600" letter-spacing="0.8" fill="#ffffff">Thanks for visiting! Star a repo or reach out to build something great together.</text>
  </g>
</svg>
'''


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    token = os.environ.get("ACCESS_TOKEN") or os.environ.get("GITHUB_TOKEN")

    fallback_arg = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    user = fetch_github_stats(token, fallback_arg)
    metrics = aggregate_metrics(user)

    (ASSETS_DIR / "banner.svg").write_text(make_banner_svg(), encoding="utf-8")
    (ASSETS_DIR / "neofetch_dark.svg").write_text(make_neofetch_svg("dark", metrics), encoding="utf-8")
    (ASSETS_DIR / "neofetch_light.svg").write_text(make_neofetch_svg("light", metrics), encoding="utf-8")
    (ASSETS_DIR / "stats_dark.svg").write_text(make_stats_svg("dark", metrics), encoding="utf-8")
    (ASSETS_DIR / "stats_light.svg").write_text(make_stats_svg("light", metrics), encoding="utf-8")
    (ASSETS_DIR / "langs_dark.svg").write_text(make_langs_svg("dark", metrics), encoding="utf-8")
    (ASSETS_DIR / "langs_light.svg").write_text(make_langs_svg("light", metrics), encoding="utf-8")
    (ASSETS_DIR / "footer.svg").write_text(make_footer_svg(), encoding="utf-8")

    print("Generated SVGs successfully:")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
