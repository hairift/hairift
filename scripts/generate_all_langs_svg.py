import json
import os
import urllib.request
from xml.sax.saxutils import escape

USERNAME = os.environ.get("GITHUB_USERNAME", "hairift")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = os.environ.get("OUT_SVG", "assets/all-languages.svg")

# Official GitHub Linguist palette for detected & common languages
LANG_COLORS = {
    "C": "#7f8ea3",
    "C++": "#f34b7d",
    "Python": "#3572A5",
    "JavaScript": "#f1e05a",
    "PHP": "#4F5D95",
    "TypeScript": "#3178c6",
    "Java": "#b07219",
    "Vue": "#41b883",
    "Dart": "#00B4AB",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Elixir": "#6e4a7e",
    "C#": "#178600",
    "Rust": "#dea584",
    "Go": "#00ADD8",
    "Kotlin": "#A97BFF",
    "Blade": "#f7523f",
    "Astro": "#ff5a03",
    "CMake": "#DA3434",
    "QML": "#44a51c",
    "Assembly": "#6E4C13",
    "Ruby": "#701516",
    "Jupyter Notebook": "#DA5B0B",
    "Roff": "#ecdebe",
    "Hack": "#878787",
    "Shell": "#89e051",
    "Svelte": "#ff3e00",
    "Dockerfile": "#384d54",
    "PowerShell": "#012456",
    "Swift": "#F05138",
    "Batchfile": "#C1F12E",
    "SCSS": "#c6538c",
    "Inno Setup": "#264b99",
    "Makefile": "#427819",
    "Lua": "#000080",
    "Objective-C": "#438eff",
}

def gh_get(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "hairift-profile-stats",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))

def fetch_all_languages(username: str):
    repos = []
    page = 1
    while True:
        batch = gh_get(f"https://api.github.com/users/{username}/repos?per_page=100&page={page}&type=owner")
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    totals = {}
    repo_counts = {}
    scanned_repos = 0
    for r in repos:
        name = r.get("name", "")
        if r.get("fork") or name == username:
            continue
        scanned_repos += 1
        langs = gh_get(f"https://api.github.com/repos/{username}/{name}/languages")
        for lang, b in langs.items():
            totals[lang] = totals.get(lang, 0) + int(b)
            repo_counts[lang] = repo_counts.get(lang, 0) + 1

    ordered = sorted(totals.items(), key=lambda kv: -kv[1])
    total_bytes = sum(v for _, v in ordered) or 1
    return ordered, repo_counts, total_bytes, scanned_repos

def format_pct(val: float) -> str:
    if val >= 10:
        return f"{val:.1f}%"
    if val >= 0.1:
        return f"{val:.2f}%"
    if val >= 0.01:
        return f"{val:.2f}%"
    return "&lt;0.01%"

def build_svg(ordered, repo_counts, total_bytes, scanned_repos):
    cols = 3
    rows = (len(ordered) + cols - 1) // cols
    width = 880
    row_h = 26
    header_h = 84
    footer_h = 22
    height = header_h + rows * row_h + footer_h

    bar_x = 28
    bar_w = width - 56
    bar_y = 56
    bar_h = 10

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Semua Bahasa Pemrograman across GitHub Repositories">',
        '<defs>',
        '  <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">',
        '    <stop offset="0%" stop-color="#1a1b27"/>',
        '    <stop offset="100%" stop-color="#141622"/>',
        '  </linearGradient>',
        f'  <clipPath id="barClip"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5" ry="5"/></clipPath>',
        '</defs>',
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" ry="12" fill="url(#bgGrad)" stroke="#292e42" stroke-width="1"/>',
        f'<text x="28" y="34" fill="#70a5fd" font-family="Segoe UI, Ubuntu, Helvetica, Arial, sans-serif" font-size="17" font-weight="700">Semua Bahasa &amp; Teknologi ({len(ordered)} Bahasa di {scanned_repos} Repo)</text>',
        f'<text x="{width - 28}" y="34" text-anchor="end" fill="#a9b1d6" font-family="Segoe UI, Ubuntu, Helvetica, Arial, sans-serif" font-size="12" font-weight="600">@{escape(USERNAME)} | Auto-Updated</text>',
        '<g clip-path="url(#barClip)">',
    ]

    raw_widths = [max(2.0, (b / total_bytes) * bar_w) for _, b in ordered]
    scale = bar_w / sum(raw_widths)
    cur_x = float(bar_x)
    for idx, (lang, _) in enumerate(ordered):
        seg_w = raw_widths[idx] * scale
        if idx == len(ordered) - 1:
            seg_w = max(1.0, (bar_x + bar_w) - cur_x)
        col = LANG_COLORS.get(lang, "#7aa2f7")
        parts.append(f'  <rect x="{cur_x:.2f}" y="{bar_y}" width="{seg_w:.2f}" height="{bar_h}" fill="{col}"/>')
        cur_x += seg_w
    parts.append('</g>')

    col_w = (width - 56) / cols
    start_y = header_h + 10
    for idx, (lang, b) in enumerate(ordered):
        c = idx % cols
        r = idx // cols
        x = 28 + c * col_w
        y = start_y + r * row_h
        col = LANG_COLORS.get(lang, "#7aa2f7")
        pct_str = format_pct((b / total_bytes) * 100.0)
        rc = repo_counts.get(lang, 1)
        parts.append(f'<circle cx="{x + 6:.1f}" cy="{y - 4:.1f}" r="5" fill="{col}"/>')
        parts.append(f'<text x="{x + 17:.1f}" y="{y:.1f}" fill="#c0caf5" font-family="Segoe UI, Ubuntu, Helvetica, Arial, sans-serif" font-size="12.5" font-weight="600">{escape(lang)}</text>')
        parts.append(f'<text x="{x + col_w - 16:.1f}" y="{y:.1f}" text-anchor="end" fill="#7aa2f7" font-family="Consolas, Monaco, monospace" font-size="11.5">{pct_str} ({rc}r)</text>')

    parts.append('</svg>')
    return "\n".join(parts)

def main():
    ordered, repo_counts, total_bytes, scanned_repos = fetch_all_languages(USERNAME)
    svg = build_svg(ordered, repo_counts, total_bytes, scanned_repos)
    os.makedirs(os.path.dirname(OUT_PATH) or ".", exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {OUT_PATH} with {len(ordered)} languages across {scanned_repos} repos.")

if __name__ == "__main__":
    main()
