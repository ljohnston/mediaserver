#!/opt/plex-venv/bin/python3

import json
import os
import sys
from plexapi.server import PlexServer
from plexapi.exceptions import NotFound

PLEX_URL = os.environ.get('PLEX_URL', 'http://localhost:32400')
PLEX_TOKEN = os.environ.get('PLEX_TOKEN')

if not PLEX_TOKEN:
    print("Error: PLEX_TOKEN environment variable not set.", file=sys.stderr)
    sys.exit(1)

try:
    config = json.load(sys.stdin)
except json.JSONDecodeError as e:
    print(f"Error parsing JSON input: {e}", file=sys.stderr)
    sys.exit(1)

plex = PlexServer(PLEX_URL, PLEX_TOKEN)

changes = {
    "settings": {},
    "libraries": [],
    "playlists": []
}

# --- 1. Configure Server Settings ---
settings_changed = False
for key, desired_val in config.get("settings", {}).items():
    try:
        setting = plex.settings.get(key)
        if setting.value != desired_val:
            changes["settings"][key] = {"old": setting.value, "new": desired_val}
            setting.set(desired_val)
            settings_changed = True
    except NotFound:
        print(f"Warning: Plex setting '{key}' not found.", file=sys.stderr)

if settings_changed:
    plex.settings.save()

# --- 2. Create Missing Libraries ---
existing_sections = {section.title: section for section in plex.library.sections()}

for lib in config.get("libraries", []):
    name = lib["name"]
    if name not in existing_sections:
        plex.library.add(
            name=name,
            type=lib["type"],
            agent=lib["agent"],
            scanner=lib["scanner"],
            location=lib["location"]
        )
        changes["libraries"].append(name)

# --- 3. Create Missing Playlists ---
for pl in config.get("playlists", []):
    name = pl["name"]
    try:
        plex.playlist(name)
    except NotFound:
        section = plex.library.section(pl["library"])
        items = section.search(**pl.get("search_filters", {}))
        if items:
            plex.createPlaylist(name, items=items)
            changes["playlists"].append(name)

has_changed = bool(changes["settings"] or changes["libraries"] or changes["playlists"])

print(json.dumps({"changed": has_changed, "changes": changes}, indent=2))
sys.exit(2 if has_changed else 0)

