#!/usr/bin/env python3
"""Render minimal, theme-aware contribution-activity cards for the profile README."""

import json
import math
import os
import sys
import urllib.request
from pathlib import Path

USER = os.environ.get("GH_USER", "jazzz2507")
TOKEN = os.environ["GITHUB_TOKEN"]
WEEKS = 26
CELL, GAP = 12, 3
PITCH = CELL + GAP
W, H, PAD = 840, 184, 32

THEMES = {
    "dark": {
        "bg": "#0D1117",
        "border": "#30363D",
        "fg": "#E6EDF3",
        "muted": "#8B949E",
        "accent": "#10B981",
        "levels": ["#161B22", "#064E3B", "#047857", "#10B981", "#6EE7B7"],
    },
    "light": {
        "bg": "#FFFFFF",
        "border": "#D0D7DE",
        "fg": "#1F2328",
        "muted": "#57606A",
        "accent": "#059669",
        "levels": ["#EBEDF0", "#A7F3D0", "#6EE7B7", "#10B981", "#047857"],
    },
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount date weekday } }
      }
    }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) { totalCount }
  }
}
"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "profile-activity-generator",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if "errors" in payload:
        sys.exit(json.dumps(payload["errors"], indent=2))
    return payload["data"]["user"]


def current_streak(days):
    streak = 0
    for i, day in enumerate(reversed(days)):
        if day["contributionCount"] > 0:
            streak += 1
        elif i == 0:
            continue
        else:
            break
    return streak


def render(theme, stats, weeks):
    t = THEMES[theme]
    grid_w = WEEKS * PITCH - GAP
    x0 = W - PAD - grid_w
    y0 = 40
    peak = max(
        (d["contributionCount"] for w in weeks for d in w["contributionDays"]),
        default=0,
    )

    def level(n):
        if n <= 0 or peak == 0:
            return 0
        return min(4, math.ceil(n / peak * 4))

    cells = []
    for wi, week in enumerate(weeks):
        for d in week["contributionDays"]:
            x = x0 + wi * PITCH
            y = y0 + d["weekday"] * PITCH
            fill = t["levels"][level(d["contributionCount"])]
            cells.append(
                f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{fill}"/>'
            )

    blocks = [
        (f'{stats["year_total"]:,}', "contributions in the last year"),
        (str(stats["streak"]), "day current streak"),
        (str(stats["repos"]), "public repositories"),
    ]
    stat_svg = []
    for i, (num, label) in enumerate(blocks):
        y = 52 + i * 46
        stat_svg.append(f'<text class="num" x="{PAD}" y="{y}">{num}</text>')
        stat_svg.append(f'<text class="lbl" x="{PAD}" y="{y + 17}">{label}</text>')

    leg_x = W - PAD - 100
    legend = [
        f'<rect x="{leg_x + i * 13}" y="156" width="10" height="10" rx="2" fill="{c}"/>'
        for i, c in enumerate(t["levels"])
    ]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub contribution activity for {USER}">
<style>
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace}}
.num{{font-size:28px;font-weight:700;fill:{t["fg"]};font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}}
.lbl,.cap{{font-size:12px;fill:{t["muted"]}}}
</style>
<rect width="{W}" height="{H}" rx="12" fill="{t["bg"]}"/>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="{t["border"]}"/>
<rect x="{PAD}" y="0" width="48" height="3" fill="{t["accent"]}"/>
{chr(10).join(stat_svg)}
<text class="cap" x="{x0}" y="28">Last {WEEKS} weeks</text>
{chr(10).join(cells)}
<text class="cap" x="{leg_x - 6}" y="165" text-anchor="end">Less</text>
{chr(10).join(legend)}
<text class="cap" x="{leg_x + 5 * 13 + 3}" y="165">More</text>
</svg>'''


def main():
    user = fetch()
    cal = user["contributionsCollection"]["contributionCalendar"]
    all_weeks = cal["weeks"]
    days = [d for w in all_weeks for d in w["contributionDays"]]
    stats = {
        "year_total": cal["totalContributions"],
        "streak": current_streak(days),
        "repos": user["repositories"]["totalCount"],
    }
    out = Path("assets")
    out.mkdir(exist_ok=True)
    for theme in THEMES:
        (out / f"activity-{theme}.svg").write_text(
            render(theme, stats, all_weeks[-WEEKS:]), encoding="utf-8"
        )
    print(f"Wrote activity SVGs for {USER}: {stats}")


if __name__ == "__main__":
    main()

    