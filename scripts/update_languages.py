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
columns = 3
rows = math.ceil(len(ranked) / columns)
height = 16 + rows * 23
parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="480" height="{height}" viewBox="0 0 480 {height}" role="img" aria-label="Language distribution across owned repositories">',
         '<defs><clipPath id="bar"><rect x="0" y="3" width="480" height="8" rx="4"/></clipPath></defs>',
         '<g clip-path="url(#bar)">']
x = 0.0
for i, (name, size) in enumerate(ranked):
    w = 480 * size / total
    parts.append(f'<rect x="{x:.2f}" y="3" width="{w+0.1:.2f}" height="8" fill="{COLORS[i]}"/>')
    x += w
parts.append('</g><g font-family="Segoe UI,Arial,sans-serif" font-size="12" fill="#8b949e">')
for i, (name, size) in enumerate(ranked):
    x = (i % columns) * 160
    y = 30 + (i // columns) * 23
    parts.append(f'<circle cx="{x+5}" cy="{y-4}" r="5" fill="{COLORS[i]}"/><text x="{x+16}" y="{y}">{escape(name)} {size/total*100:.1f}%</text>')
parts.append('</g></svg>')
Path("assets/languages.svg").write_text("".join(parts), encoding="utf-8")
print("Generated aggregate language graphic.")
