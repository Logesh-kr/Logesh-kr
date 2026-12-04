import html
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "Logesh-kr")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
PINNED_REPOS = []

LANG_COLORS = {
    "C++": "#FF4D00",
    "Python": "#38BDF8",
    "TypeScript": "#818CF8",
    "JavaScript": "#FACC15",
    "HTML": "#FB7185",
    "CSS": "#34D399",
    "Go": "#22D3EE",
    "Rust": "#F97316",
}


def github_get(url: str):
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "Logesh-kr-Portfolio-Sync")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_smooth_path(points):
    if not points:
        return ""
    if len(points) == 1:
        return f"M {points[0][0]} {points[0][1]}"
    d = [f"M {points[0][0]:.1f} {points[0][1]:.1f}"]
    for i in range(len(points) - 1):
        x0, y0 = points[i]
        x1, y1 = points[i + 1]
        cx = (x0 + x1) / 2.0
        d.append(f"C {cx:.1f} {y0:.1f}, {cx:.1f} {y1:.1f}, {x1:.1f} {y1:.1f}")
    return " ".join(d)


def wrap_svg(width: int, height: int, inner: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" height="100%">
  <style>
    .card-frame {{ transition: stroke 0.25s ease, fill 0.25s ease; }}
    .arrow-icon {{ transition: fill 0.25s ease; }}
    svg:hover .card-frame {{ stroke: #FF4D00; fill: #0C0C0F; }}
    svg:hover .arrow-icon {{ fill: #FF4D00; }}
  </style>
  <rect class="card-frame" x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="14" fill="#09090B" stroke="#27272A" stroke-width="1.5" />
  {inner}
</svg>
"""


def main():
    user = github_get(f"https://api.github.com/users/{USERNAME}")
    repos = github_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=pushed")
    events = github_get(f"https://api.github.com/users/{USERNAME}/events/public?per_page=100")

    public_repos = user.get("public_repos", 0)
    followers = user.get("followers", 0)
    own_repos = [r for r in repos if not r.get("fork")]
    total_stars = sum(r.get("stargazers_count", 0) for r in own_repos)

    lang_bytes = {}
    latest_repo = "—"
    latest_date = "—"
    for r in own_repos:
        if latest_repo == "—":
            latest_repo = r.get("name", "—")
            pushed = r.get("pushed_at", "")
            if pushed:
                latest_date = pushed[:10]
        lang = r.get("language")
        size = max(r.get("size", 1), 1)
        if lang:
            lang_bytes[lang] = lang_bytes.get(lang, 0) + size

    total_size = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:4]
    if not sorted_langs:
        sorted_langs = [("C++", 50), ("Python", 30), ("TypeScript", 20)]
        total_size = 100

    now = datetime.now(timezone.utc)
    days = [(now - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(13, -1, -1)]
    day_counts = {d: 0 for d in days}

    for ev in events:
        if ev.get("type") == "PushEvent":
            ev_day = ev.get("created_at", "")[:10]
            if ev_day in day_counts:
                commits = ev.get("payload", {}).get("size", 1)
                day_counts[ev_day] += max(commits, 1)

    counts = [day_counts[d] for d in days]
    max_c = max(counts) if max(counts) > 0 else 1
    total_14d = sum(counts)

    chart_x0, chart_w = 24, 340
    chart_y_top, chart_y_bot = 78, 174
    points = []
    for idx, c in enumerate(counts):
        x = chart_x0 + (idx / 13.0) * chart_w
        ratio = c / max_c if max(counts) > 0 else 0.08
        y = chart_y_bot - ratio * (chart_y_bot - chart_y_top)
        points.append((x, y))

    line_path = build_smooth_path(points)
    area_path = f"{line_path} L {points[-1][0]:.1f} {chart_y_bot} L {points[0][0]:.1f} {chart_y_bot} Z"
    last_x, last_y = points[-1]

    os.makedirs("assets", exist_ok=True)

    safe_repo = html.escape(latest_repo[:22])
    overview_inner = f"""
    <text x="24" y="34" fill="#71717A" font-family="'JetBrains Mono', ui-monospace, monospace" font-size="11" letter-spacing="1.2">OVERVIEW</text>
    <text class="arrow-icon" x="364" y="35" text-anchor="end" fill="#52525B" font-family="'Inter', sans-serif" font-size="14">↗</text>

    <g transform="translate(24, 74)">
      <text x="0" y="0" fill="#71717A" font-family="'Inter', -apple-system, sans-serif" font-size="12">Repositories</text>
      <text x="0" y="30" fill="#FAFAFA" font-family="'Inter', -apple-system, sans-serif" font-size="28" font-weight="700">{public_repos}</text>

      <text x="122" y="0" fill="#71717A" font-family="'Inter', -apple-system, sans-serif" font-size="12">Stars</text>
      <text x="122" y="30" fill="#FAFAFA" font-family="'Inter', -apple-system, sans-serif" font-size="28" font-weight="700">{total_stars}</text>

      <text x="234" y="0" fill="#71717A" font-family="'Inter', -apple-system, sans-serif" font-size="12">Followers</text>
      <text x="234" y="30" fill="#FAFAFA" font-family="'Inter', -apple-system, sans-serif" font-size="28" font-weight="700">{followers}</text>
    </g>

    <line x1="24" y1="130" x2="364" y2="130" stroke="#18181B" stroke-width="1" />

    <g transform="translate(24, 156)">
      <text x="0" y="0" fill="#71717A" font-family="'Inter', -apple-system, sans-serif" font-size="12">Latest Active Target</text>
      <text x="0" y="25" fill="#FAFAFA" font-family="'JetBrains Mono', ui-monospace, monospace" font-size="13.5" font-weight="600">{safe_repo}</text>
      <text x="340" y="25" text-anchor="end" fill="#71717A" font-family="'JetBrains Mono', ui-monospace, monospace" font-size="11.5">{latest_date}</text>
    </g>
    """
    with open("assets/card-overview.svg", "w", encoding="utf-8") as f:
        f.write(wrap_svg(388, 215, overview_inner))

    activity_inner = f"""
    <defs>
      <linearGradient id="areaFill" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="#FF4D00" stop-opacity="0.28" />
        <stop offset="100%" stop-color="#FF4D00" stop-opacity="0.0" />
      </linearGradient>
    </defs>

    <text x="24" y="34" fill="#71717A" font-family="'JetBrains Mono', ui-monospace, monospace" font-size="11" letter-spacing="1.2">14-DAY ACTIVITY</text>
    <text x="344" y="34" text-anchor="end" fill="#FF4D00" font-family="'JetBrains Mono', ui-monospace, monospace" font-size="11" font-weight="600">{total_14d} commits</text>
    <text class="arrow-icon" x="366" y="35" text-anchor="end" fill="#52525B" font-family="'Inter', sans-serif" font-size="14">↗</text>

    <line x1="24" y1="78" x2="364" y2="78" stroke="#18181B" stroke-width="1" stroke-dasharray="3 3" />
    <line x1="24" y1="126" x2="364" y2="126" stroke="#18181B" stroke-width="1" stroke-dasharray="3 3" />
    <line x1="24" y1="174" x2="364" y2="174" stroke="#27272A" stroke-width="1" />

    <path d="{area_path}" fill="url(#areaFill)" />
    <path d="{line_path}" fill="none" stroke="#FF4D00" stroke-width="2.2" stroke-linecap="round" />

    <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="4" fill="#FF4D00" />
    <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="4" fill="none" stroke="#FF4D00" stroke-width="1.5">
      <animate attributeName="r" from="4" to="14" dur="2.2s" repeatCount="indefinite" />
      <animate attributeName="opacity" from="0.85" to="0" dur="2.2s" repeatCount="indefinite" />
    </circle>

    <text x="24" y="196" fill="#52525B" font-family="'JetBrains Mono', ui-monospace, monospace" font-size="10">-14d</text>
    <text x="364" y="196" text-anchor="end" fill="#52525B" font-family="'JetBrains Mono', ui-monospace, monospace" font-size="10">today</text>
    """
    with open("assets/card-activity.svg", "w", encoding="utf-8") as f:
        f.write(wrap_svg(388, 215, activity_inner))

    palette = ["#FF4D00", "#FAFAFA", "#71717A", "#3F3F46"]
    bar_x = 0
    total_bar_w = 340
    bar_segments = []
    legend_items = []

    for idx, (lang, val) in enumerate(sorted_langs):
        pct = round((val / total_size) * 100, 1)
        seg_w = max(int((val / total_size) * total_bar_w), 4)
        if idx == len(sorted_langs) - 1:
            seg_w = max(total_bar_w - bar_x, 4)
        color = palette[idx % len(palette)]
        safe_lang = html.escape(lang)

        bar_segments.append(f'<rect x="{bar_x}" y="0" width="{seg_w}" height="10" fill="{color}" />')
        bar_x += seg_w + 2

        col = idx % 2
        row = idx // 2
        lx = col * 174
        ly = 42 + row * 36
        legend_items.append(f"""
        <g transform="translate({lx}, {ly})">
          <circle cx="5" cy="-4" r="4" fill="{color}" />
          <text x="16" y="0" fill="#E4E4E7" font-family="'Inter', -apple-system, sans-serif" font-size="12.5" font-weight="500">{safe_lang}</text>
          <text x="162" y="0" text-anchor="end" fill="#71717A" font-family="'JetBrains Mono', ui-monospace, monospace" font-size="11.5">{pct}%</text>
        </g>
        """)

    languages_inner = f"""
    <defs>
      <clipPath id="barClip">
        <rect x="0" y="0" width="340" height="10" rx="5" />
      </clipPath>
    </defs>

    <text x="24" y="34" fill="#71717A" font-family="'JetBrains Mono', ui-monospace, monospace" font-size="11" letter-spacing="1.2">CODEBASE MIX</text>
    <text class="arrow-icon" x="364" y="35" text-anchor="end" fill="#52525B" font-family="'Inter', sans-serif" font-size="14">↗</text>

    <g transform="translate(24, 68)">
      <g clip-path="url(#barClip)">
        {''.join(bar_segments)}
      </g>
      {''.join(legend_items)}
    </g>
    """
    with open("assets/card-languages.svg", "w", encoding="utf-8") as f:
        f.write(wrap_svg(388, 215, languages_inner))

    repo_map = {r["name"].lower(): r for r in own_repos}
    selected = []
    if PINNED_REPOS:
        for name in PINNED_REPOS:
            if name.lower() in repo_map:
                selected.append(repo_map[name.lower()])
    if len(selected) < 3:
        for r in own_repos:
            if r["name"].lower() == USERNAME.lower():
                continue
            if r not in selected:
                selected.append(r)
            if len(selected) == 3:
                break

    while len(selected) < 3:
        selected.append({
            "name": f"module-0{len(selected) + 1}",
            "description": "Algorithmic & full-stack systems repository.",
            "language": "C++",
            "stargazers_count": 0,
            "forks_count": 0,
        })

    for idx, repo in enumerate(selected[:3], start=1):
        r_name = html.escape(repo.get("name", "repository")[:24])
        raw_desc = repo.get("description") or "Systems & algorithmic engineering implementation."
        line1 = html.escape(raw_desc[:46])
        line2 = html.escape(raw_desc[46:90] + ("…" if len(raw_desc) > 90 else ""))
        r_lang = html.escape(repo.get("language") or "Code")
        dot_color = LANG_COLORS.get(repo.get("language"), "#FF4D00")
        stars = repo.get("stargazers_count", 0)
        forks = repo.get("forks_count", 0)

        proj_inner = f"""
        <text x="24" y="34" fill="#FAFAFA" font-family="'JetBrains Mono', ui-monospace, monospace" font-size="14" font-weight="700">{r_name}</text>
        <text class="arrow-icon" x="364" y="35" text-anchor="end" fill="#52525B" font-family="'Inter', sans-serif" font-size="14">↗</text>

        <text x="24" y="66" fill="#A1A1AA" font-family="'Inter', -apple-system, sans-serif" font-size="12.5">{line1}</text>
        <text x="24" y="85" fill="#A1A1AA" font-family="'Inter', -apple-system, sans-serif" font-size="12.5">{line2}</text>

        <line x1="24" y1="114" x2="364" y2="114" stroke="#18181B" stroke-width="1" />

        <circle cx="29" cy="136" r="4.5" fill="{dot_color}" />
        <text x="41" y="140" fill="#E4E4E7" font-family="'Inter', -apple-system, sans-serif" font-size="12" font-weight="500">{r_lang}</text>

        <text x="364" y="140" text-anchor="end" fill="#71717A" font-family="'JetBrains Mono', ui-monospace, monospace" font-size="11.5">★ {stars}   ⑂ {forks}</text>
        """
        with open(f"assets/project-{idx}.svg", "w", encoding="utf-8") as f:
            f.write(wrap_svg(388, 164, proj_inner))


if __name__ == "__main__":
    main()
