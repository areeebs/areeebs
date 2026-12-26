"""Draws assets/languages.svg: the most used languages across the public repositories of one account.

Runs inside GitHub Actions with the built in token. It uses only GitHub's own API and the Python standard library,
so no outside service can break the card.
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from html import escape

USER = os.environ.get("CARD_USER", "areeebs")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
COLORS = {"Python": "#3572A5", "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "HTML": "#e34c26", "CSS": "#563d7c", "Go": "#00ADD8",
          "Shell": "#89e051", "Rust": "#dea584", "Java": "#b07219", "C": "#555555", "C++": "#f34b7d", "PowerShell": "#012456",
          "Dockerfile": "#384d54", "Jupyter Notebook": "#DA5B0B", "Ruby": "#701516", "PHP": "#4F5D95", "Makefile": "#427819"}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-language-card", "Accept": "application/vnd.github+json",
                                               **({"Authorization": "Bearer " + TOKEN} if TOKEN else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def collect():
    repos, page = [], 1
    while True:
        chunk = get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&page={page}")
        repos += chunk
        if len(chunk) < 100:
            break
        page += 1
    repos = [r for r in repos if not r.get("fork")]
    totals = {}
    for r in repos:
        for lang, n in get(r["languages_url"]).items():
            totals[lang] = totals.get(lang, 0) + n
    return len(repos), totals


def svg(count, totals):
    total = sum(totals.values()) or 1
    rows = sorted(totals.items(), key=lambda kv: -kv[1])
    top, rest = rows[:6], sum(n for _, n in rows[6:])
    if rest:
        top.append(("Other", rest))
    W, H, PAD = 480, 215, 24
    x, bar = PAD, []
    for i, (lang, n) in enumerate(top):
        w = (W - 2 * PAD) * n / total
        bar.append(f'<rect x="{x:.1f}" y="62" width="{max(w, 1.5):.1f}" height="10" fill="{COLORS.get(lang, "#8b949e")}"/>')
        x += w
    legend = []
    for i, (lang, n) in enumerate(top):
        cx, cy = PAD + (i % 2) * 220, 104 + (i // 2) * 24
        legend.append(f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{COLORS.get(lang, "#8b949e")}"/>'
                      f'<text x="{cx + 18}" y="{cy}" fill="#c9d1d9" font-size="13">{escape(lang)} <tspan fill="#8b949e">{100 * n / total:.1f}%</tspan></text>')
    today = dt.date.today().isoformat()
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Most used languages for {escape(USER)}">
<rect width="{W}" height="{H}" rx="10" fill="#0d1117" stroke="#30363d"/>
<g font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">
<text x="{PAD}" y="38" fill="#e6edf3" font-size="18" font-weight="600">Most used languages</text>
<clipPath id="r"><rect x="{PAD}" y="62" width="{W - 2 * PAD}" height="10" rx="5"/></clipPath>
<g clip-path="url(#r)"><rect x="{PAD}" y="62" width="{W - 2 * PAD}" height="10" fill="#21262d"/>{"".join(bar)}</g>
{"".join(legend)}
<text x="{PAD}" y="{H - 14}" fill="#6e7681" font-size="11">Across {count} public repositories, by bytes of code. Updated {today}.</text>
</g></svg>
'''


if __name__ == "__main__":
    count, totals = collect()
    if not totals:
        sys.exit("no language data, leaving the card as it is")
    os.makedirs("assets", exist_ok=True)
    open("assets/languages.svg", "w", encoding="utf-8").write(svg(count, totals))
    print(f"wrote assets/languages.svg from {count} repositories")
