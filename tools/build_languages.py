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
import subprocess

from build_svgs import MONO, svg, OUT, f1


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
    """A small, transparent chart that sits under the Toolkit badges and reads on
    GitHub's light and dark themes (one bar color, gray text, no background)."""
    BAR, INK = "#1f8fc4", "#6e7781"               # both pass 3:1 on white and on GitHub dark
    W, ROW, TOP_Y = 640, 24, 34
    H = TOP_Y + ROW * len(rows)
    LABEL_X, BAR_X, BAR_MAX = 0, 104, 456
    peak = rows[0][1]
    parts = [f'<text x="{W / 2:g}" y="14" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{INK}">'
             f'most used languages · across {n_repos} public projects</text>']
    for i, (name, v) in enumerate(rows):
        y = TOP_Y + i * ROW
        w = max(4, BAR_MAX * v / peak)
        parts.append(
            f'<text x="{LABEL_X}" y="{y + 9}" font-family="{MONO}" font-size="13" fill="{INK}">{name}</text>'
            f'<rect x="{BAR_X}" y="{y}" width="{BAR_MAX}" height="8" rx="4" fill="{INK}" fill-opacity=".15"/>'
            f'<rect x="{BAR_X}" y="{y}" width="{f1(w)}" height="8" rx="4" fill="{BAR}">'
            f'<animate attributeName="width" from="0" to="{f1(w)}" begin="{f1(0.2 + 0.12 * i)}s" dur="1s" fill="freeze" '
            f'calcMode="spline" keySplines=".2 .8 .2 1" keyTimes="0;1"/></rect>'
            f'<text x="{W}" y="{y + 9}" text-anchor="end" font-family="{MONO}" font-size="13" fill="{INK}">{v * 100:.1f}%</text>')
    label = "Most used languages: " + ", ".join(f"{n} {v * 100:.1f}%" for n, v in rows)
    return svg(W, H, label, "".join(parts))


if __name__ == "__main__":
    rows, n = shares()
    open(os.path.join(OUT, "languages.svg"), "w", encoding="utf-8").write(chart(rows, n))
    for name, v in rows:
        print(f"{name:12s} {v * 100:5.1f}%")
