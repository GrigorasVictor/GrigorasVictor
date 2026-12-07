import json
import os
import urllib.request
from datetime import datetime

USER = os.environ.get("GITHUB_USER", "GrigorasVictor")
TOKEN = os.environ["GITHUB_TOKEN"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
            contributionLevel
          }
        }
      }
    }
  }
}
"""

COLORS = {
    "NONE": "#111111",
    "FIRST_QUARTILE": "#0e4429",
    "SECOND_QUARTILE": "#006d32",
    "THIRD_QUARTILE": "#26a641",
    "FOURTH_QUARTILE": "#39d353",
}

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fetch_calendar():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode("utf-8"),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "unix-heatmap-generator",
        },
    )
    with urllib.request.urlopen(req) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def compute_streaks(weeks):
    days = [d for w in weeks for d in w["contributionDays"]]
    if not days:
        return 0, 0

    longest = 0
    run = 0
    for d in days:
        if d["contributionCount"] > 0:
            run += 1
            if run > longest:
                longest = run
        else:
            run = 0

    current = 0
    idx = len(days) - 1
    if days[idx]["contributionCount"] == 0 and idx > 0:
        idx -= 1
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        current += 1
        idx -= 1

    return current, longest


def plural(n):
    return f"{n} day" if n == 1 else f"{n} days"


def build_svg(calendar):
    weeks = calendar["weeks"]
    total = calendar["totalContributions"]
    current_streak, longest_streak = compute_streaks(weeks)

    recent_weeks = weeks[-26:]
    x_start, y_start = 64, 74
    cell, gap = 14, 4
    step = cell + gap

    cells_svg = []
    months_svg = []
    last_month = None
    last_label_col = -3

    for col, week in enumerate(recent_weeks):
        days = week["contributionDays"]
        if days:
            month_idx = int(days[0]["date"][5:7]) - 1
            if month_idx != last_month and (col - last_label_col >= 2):
                mx = x_start + col * step
                months_svg.append(
                    f'  <text x="{mx}" y="62" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5">{MONTHS[month_idx]}</text>'
                )
                last_month = month_idx
                last_label_col = col

        for row, day in enumerate(days):
            cx = x_start + col * step
            cy = y_start + row * step
            fill = COLORS.get(day["contributionLevel"], "#111111")
            stroke = "#1c1c1c" if day["contributionLevel"] == "NONE" else "none"
            cells_svg.append(
                f'  <rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="0" fill="{fill}" stroke="{stroke}" stroke-width="0.75">'
                f'<title>{day["date"]}: {day["contributionCount"]} contributions</title></rect>'
            )

    day_labels = []
    for row, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        ly = y_start + row * step + 11
        day_labels.append(
            f'  <text x="28" y="{ly}" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5">{label}</text>'
        )

    legend_colors = ["#111111", "#0e4429", "#006d32", "#26a641", "#39d353"]
    legend_svg = [
        '  <text x="64" y="217" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5">less</text>'
    ]
    for i, c in enumerate(legend_colors):
        lx = 98 + i * 14
        st = "#1c1c1c" if i == 0 else "none"
        legend_svg.append(
            f'  <rect x="{lx}" y="208" width="10" height="10" rx="0" fill="{c}" stroke="{st}" stroke-width="0.75"/>'
        )
    legend_svg.append(
        '  <text x="172" y="217" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5">more</text>'
    )

    updated = datetime.utcnow().strftime("%Y-%m-%d")

    return "\n".join([
        '<svg width="840" height="236" viewBox="0 0 840 236" xmlns="http://www.w3.org/2000/svg">',
        '  <rect x="0.5" y="0.5" width="839" height="235" rx="0" fill="#000000" stroke="#2b2b2b" stroke-width="1"/>',
        '  <text x="28" y="34" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13">',
        '    <tspan fill="#3fb950" font-weight="bold">$</tspan><tspan fill="#e6edf3" font-weight="bold"> git log --since=26.weeks</tspan>',
        '  </text>',
        f'  <text x="812" y="34" fill="#484f58" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" text-anchor="end">updated {updated}</text>',
        *months_svg,
        *day_labels,
        *cells_svg,
        *legend_svg,
        '  <line x1="562" y1="60" x2="562" y2="218" stroke="#1c1c1c" stroke-width="1"/>',
        '  <text x="594" y="82" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" letter-spacing="1">STREAK</text>',
        f'  <text x="594" y="106" fill="#3fb950" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="21" font-weight="bold">{plural(current_streak)}</text>',
        '  <text x="594" y="138" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" letter-spacing="1">LONGEST</text>',
        f'  <text x="594" y="162" fill="#e6edf3" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="21" font-weight="bold">{plural(longest_streak)}</text>',
        '  <text x="594" y="194" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" letter-spacing="1">COMMITS (1Y)</text>',
        f'  <text x="594" y="218" fill="#e6edf3" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="21" font-weight="bold">{total:,}</text>',
        '</svg>',
    ])


if __name__ == "__main__":
    cal = fetch_calendar()
    svg = build_svg(cal)
    with open("heatmap.svg", "w", encoding="utf-8") as f:
        f.write(svg + "\n")