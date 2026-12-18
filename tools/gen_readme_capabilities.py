#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Jubair Hasan (DarthDemono)
# ruff: noqa: E501  (the capability text is long prose, kept on single lines)
"""Rebuild the "What it can do" section of README.md from the real plugin and script tables.

The tables come from the code (every job summary), so the README cannot drift from what ships. Run after adding a
job: `uv run python tools/gen_readme_capabilities.py`. `--check` fails when the README is stale.
"""

import re
import sys
from pathlib import Path

from homelab.registry import discover

ROOT = Path(__file__).resolve().parent.parent
BEGIN, END = "<!-- capabilities:begin -->", "<!-- capabilities:end -->"

INTRO = """\
homelab-automation is the merge of two large toolsets that grew inside one homelab, made universal and modular: **jellyFix** (the video library and download stack: renaming, Jellyfin, Sonarr, Radarr, Prowlarr, qBittorrent) and **musicFix** (the music library: inventory, merging, tags, casing, covers, analysis, playlists), plus the generic Docker, Nextcloud and monitoring scripts. Every tool of both kept its logic and its safety checks; what changed is that nothing is hardcoded any more (library folders, service URLs, containers and quarantine are options), each domain is its own plugin, and every change goes through one contract: **plan, review, apply exactly what was reviewed, undo**. Nothing is ever deleted: removals are moves into a quarantine folder.
"""

GROUPS = [
    (
        "Music library",
        "musicfix",
        "Keep a large library clean for Navidrome, Jellyfin and phone players. The stages run in a fixed order for a downloads batch: `scan`, `merge`, `casing`, `fixtags`, `albums`, `editions`, `discs`, `genres`, then `analyze_*`, `artwork` and `nfo`; `pipeline` plans the whole sequence. Tag writes and renames keep their own journals and are undone with `homelab undo`.",
    ),
    (
        "Video library and Jellyfin",
        "jellyfix",
        "Rename and verify libraries against TVDB and TMDB with TRaSH naming (`rename`, `verify`, `prune`), then repair what a rename sweep leaves behind: orphan sidecars, duplicate series folders, specials, films filed under series, collection folders, loose archives, season names.",
    ),
    (
        "Jellyfin metadata",
        "jellyfin",
        "Give libraries their metadata sources back, make TV libraries use one provider, and fix season display names.",
    ),
    (
        "Sonarr, Radarr, Prowlarr and Jackett",
        "arr",
        "Wire the *arr stack to the downloader, hand naming authority to the library tool, route downloads into per-library folders, repoint series and movies at renamed folders, block low-quality releases, and expose indexers through Prowlarr. Every change is idempotent.",
    ),
    (
        "qBittorrent",
        "qbittorrent",
        "Add torrents already placed and named, file completed downloads into libraries, relink torrents after a rename, retitle them, strip tracker spam, cross-seed what no torrent seeds, and import a finished archive.",
    ),
    (
        "Nextcloud",
        "nextcloud",
        "Upload and remove files, calendar events and contact cards over DAV. A copy is saved first, so undo restores what was there.",
    ),
]


def table(rows: list[tuple[str, str]]) -> str:
    lines = ["| Job | What it does |", "| --- | --- |"]
    lines += [f"| `{name}` | {summary.replace('|', '/')} |" for name, summary in rows]
    return "\n".join(lines)


def build() -> str:
    found = discover(ROOT / "no-private-plugins", [ROOT / "src" / "homelab" / "scripts"])
    out = [BEGIN, "", INTRO]
    for title, name, blurb in GROUPS:
        plugin = found.plugins.get(name)
        if plugin is None or not plugin.jobs:
            continue
        rows = sorted((j, job.summary) for j, job in plugin.jobs.items())
        out += [f"### {title}", "", f"Plugin `{name}`, {len(rows)} jobs. {blurb}", "", table(rows), ""]
    scripts = sorted((n, p.manifest.summary) for n, p in found.plugins.items() if found.origin[n] == "script")
    out += [
        "### Docker, services and housekeeping",
        "",
        f"Scripts, {len(scripts)} of them: one decorated function each, with a nudge that tells an agent when to use it and what to check.",
        "",
        table(scripts),
        "",
        "Each of these is also a one-liner an agent can find by words: `homelab scripts <words>`. For anything else, describe the job and write the script with `homelab script-new`.",
        "",
        "### The guarantees behind every job",
        "",
        "- A plan is stored before anything runs; `apply` refuses if files changed since, and `undo` reverses the run from its journal.",
        "- A plugin declares what it may touch (paths, hosts, commands); the engine refuses a plan outside that.",
        "- Secrets are placeholders in plans and never reach a file or a printout.",
        "- Policy levels (`deny`, `plan`, `ask`, `auto`) decide what an agent may apply alone; a pause switch stops all changes.",
        "- Your own tools plug in the same way: a plugin in a gitignored folder, or its own repository that registers through an entry point ([docs/PLUGIN_REPOS.md](docs/PLUGIN_REPOS.md)).",
        "",
        END,
    ]
    return "\n".join(out)


def main() -> int:
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = build()
    if BEGIN in text:
        new = re.sub(f"{re.escape(BEGIN)}.*?{re.escape(END)}", lambda _m: block, text, flags=re.S)
    else:
        new = re.sub(
            r"## What it can do\n.*?(?=\n## What you get)",
            lambda _m: f"## What it can do\n\n{block}\n",
            text,
            flags=re.S,
        )
    if "--check" in sys.argv:
        return 0 if new == text else 1
    readme.write_text(new)
    return 0


if __name__ == "__main__":
    sys.exit(main())
