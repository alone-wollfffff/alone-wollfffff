"""Generate a public aggregate of language bytes across owned GitHub repositories."""
import json
import math
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

OWNER = "alone-wollfffff"
COLORS = ["#8b5cf6", "#6366f1", "#a855f7", "#0ea5e9", "#ec4899", "#14b8a6", "#f59e0b", "#64748b", "#94a3b8"]

def api(endpoint, *args):
    result = subprocess.run(["gh", "api", endpoint, *args], capture_output=True, text=True)
    if result.returncode:
        raise SystemExit("GitHub API request failed. Check repository read access and rate limits.")
    return json.loads(result.stdout)

pages = api("user/repos?affiliation=owner&visibility=all&per_page=100", "--paginate", "--slurp")
repos = [r for page in pages for r in page if r["owner"]["login"].lower() == OWNER.lower()]
if not repos:
    raise SystemExit("No owned repositories found. Check the authenticated account.")

def languages(repo):
    return api("repos/" + OWNER + "/" + repo["name"] + "/languages")

totals = Counter()
with ThreadPoolExecutor(max_workers=4) as pool:
    for langs in pool.map(languages, repos):
        totals.update(langs)
total = sum(totals.values())
if not total:
    raise SystemExit("No language data found.")

ranked = totals.most_common()
if len(ranked) > 8:
    ranked = ranked[:8] + [("Other", sum(v for _, v in ranked[8:]))]
height = 96 + math.ceil(len(ranked) / 2) * 27
parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 {height}" role="img" aria-label="Language distribution across owned repositories">',
         f'<rect x="2" y="2" width="636" height="{height-4}" rx="13" fill="#19172b" stroke="#8055d6" stroke-width="2"/>',
         '<g font-family="Segoe UI,Arial,sans-serif">',
         '<text x="22" y="32" fill="#f1eaff" font-size="18" font-weight="700">Most used languages</text>',
         '<text x="22" y="52" fill="#a5a0bd" font-size="11">All owned repositories &#183; share of code bytes</text>',
         f'<defs><clipPath id="bar"><rect x="22" y="66" width="596" height="12" rx="6"/></clipPath></defs><g clip-path="url(#bar)">']
x = 22.0
for i, (name, size) in enumerate(ranked):
    w = 596 * size / total
    parts.append(f'<rect x="{x:.2f}" y="66" width="{w+0.2:.2f}" height="12" fill="{COLORS[i]}"/>')
    x += w
parts.append('</g>')
for i, (name, size) in enumerate(ranked):
    x = 22 + (i % 2) * 300
    y = 102 + (i // 2) * 27
    parts.append(f'<circle cx="{x+5}" cy="{y-4}" r="5" fill="{COLORS[i]}"/><text x="{x+17}" y="{y}" font-size="12" fill="#e2e8f0">{escape(name)} &#183; {size/total*100:.1f}%</text>')
parts.append('</g></svg>')
Path("assets/language-card-v2.svg").write_text("".join(parts), encoding="ascii", errors="xmlcharrefreplace")
print("Generated aggregate language graphic.")
