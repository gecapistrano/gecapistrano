#!/usr/bin/env python3
"""Builds assets/languages.svg, the "Most used languages" bar chart in README.md.

    python tools/build_languages.py      (needs the GitHub CLI, `gh`, signed in)

How the numbers are counted: GitHub reports how many bytes of each language a repo
holds. One big repo would drown out the rest, so every public, non-fork project counts
equally: each repo's languages are turned into shares of that repo, and the shares are
averaged. The profile repo itself is skipped. Languages under 1% are grouped as "Other"
(and left out if even the group is under 1%). Re-run it after adding or changing projects.
"""
import json
import os
import random
import subprocess

from build_svgs import CYAN, MUTED, SANS, MONO, defs_common, stars, svg, OUT, f1


USER = "gecapistrano"
SKIP = {USER}                      # repos left out of the count
RENAME = {"PLpgSQL": "SQL"}        # friendlier names for a few GitHub language labels
MIN_SHARE = 0.01                   # languages below 1% are grouped as "Other"


def gh(path):
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def shares():
    repos = [r for r in gh(f"users/{USER}/repos?per_page=100&type=owner")
             if not r["fork"] and not r["private"] and r["name"] not in SKIP]
    total = {}
    for r in repos:
        langs = gh(f"repos/{USER}/{r['name']}/languages")
        size = sum(langs.values())
        for lang, b in langs.items():
            name = RENAME.get(lang, lang)
            total[name] = total.get(name, 0) + b / size / len(repos)
    ranked = sorted(total.items(), key=lambda kv: -kv[1])
    top = [kv for kv in ranked if kv[1] >= MIN_SHARE]
    rest = sum(v for _, v in ranked if v < MIN_SHARE)
    return top + ([("Other", rest)] if rest >= MIN_SHARE else []), len(repos)


def chart(rows, n_repos):
    W, ROW, TOP_Y = 1200, 46, 92
    H = TOP_Y + ROW * len(rows) + 34
    LABEL_X, BAR_X, BAR_MAX = 48, 220, 820        # bar track runs 220 -> 1040, value sits after the bar
    peak = rows[0][1]
    rng = random.Random(11)
    parts = [f"<defs>{defs_common(W, H)}"
             f'<linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="{CYAN}" stop-opacity=".55"/>'
             f'<stop offset="1" stop-color="{CYAN}"/></linearGradient></defs>'
             f'<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="url(#bg)"/>{stars(rng, 30, W, H - 8)}',
             f'<text x="{LABEL_X}" y="52" font-family="{MONO}" font-size="16" fill="{MUTED}">'
             f'// share of code per project, averaged across {n_repos} public projects</text>']
    for i, (name, v) in enumerate(rows):
        y = TOP_Y + i * ROW
        w = max(6, BAR_MAX * v / peak)
        delay = f1(0.2 + 0.15 * i)
        parts.append(
            f'<text x="{LABEL_X}" y="{y + 19}" font-family="{SANS}" font-weight="700" font-size="19" fill="#eef1ff">{name}</text>'
            f'<rect x="{BAR_X}" y="{y + 3}" width="{BAR_MAX}" height="22" rx="4" fill="#ffffff" fill-opacity=".05"/>'
            f'<rect x="{BAR_X}" y="{y + 3}" width="{f1(w)}" height="22" rx="4" fill="url(#bar)">'
            f'<animate attributeName="width" from="0" to="{f1(w)}" begin="{delay}s" dur="1.2s" fill="freeze" '
            f'calcMode="spline" keySplines=".2 .8 .2 1" keyTimes="0;1"/></rect>'
            f'<text x="{f1(BAR_X + w + 12)}" y="{y + 20}" font-family="{MONO}" font-size="17" fill="{MUTED}">{v * 100:.1f}%</text>')
    parts.append(f'</g><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" fill="none" stroke="{CYAN}" stroke-opacity=".25"/>')
    label = "Most used languages: " + ", ".join(f"{n} {v * 100:.1f}%" for n, v in rows)
    return svg(W, H, label, "".join(parts))


if __name__ == "__main__":
    rows, n = shares()
    open(os.path.join(OUT, "languages.svg"), "w", encoding="utf-8").write(chart(rows, n))
    for name, v in rows:
        print(f"{name:12s} {v * 100:5.1f}%")
