#!/opt/plex-venv/bin/python3

import os
import requests
import sys
import time
import xml.etree.ElementTree as ET
from plexapi.exceptions import Unauthorized
from plexapi.myplex import MyPlexAccount
from plexapi.server import PlexServer

url = os.environ.get("PLEX_URL")
if not url:
    print("Error: PLEX_URL environment variable not set.", file=sys.stderr)
    sys.exit(1)

automation_token = os.environ.get("PLEX_AUTOMATION_TOKEN")
if not automation_token:
    print("Error: PLEX_AUTOMATION_TOKEN environment variable not set.", file=sys.stderr)
    sys.exit(1)

preferences_file = os.environ.get("PLEX_PREFERENCES_FILE")
if not preferences_file:
    print("Error: PLEX_PREFERENCES_FILE environment variable not set.", file=sys.stderr)
    sys.exit(1)

#
# Wait for Plex to finish startup maintenance (503) _before_ making any API
# calls. This is especially important to wait before creating the temporary
# 4-minute claim token below (i.e. account.claimToken).
#

for _ in range(24):  # up to 2 minutes
    try:
        id_resp = requests.get(f"{url}/identity", timeout=5)
        if id_resp.status_code == 200:
            break
    except requests.RequestException:
        pass
    time.sleep(5)
else:
    print(f"Error: Plex at {url} did not become ready (200 on /identity) in time.", file=sys.stderr)
    sys.exit(1)

#
# Check to see if this server has already been claimed.
#

local_token = None
if os.path.exists(preferences_file):
    tree = ET.parse(preferences_file)
    local_token = tree.getroot().attrib.get("PlexOnlineToken")

attempts = 5
if local_token:
    # Already claimed... verify the token.
    for attempt in range(attempts):
        try:
            plex = PlexServer(url, local_token)
            if plex.myPlexUsername:
                sys.exit(0)
            print("Warning: Local token is valid, but server reports no claimed username; will attempt to re-claim...", file=sys.stderr)
            break
        except Unauthorized:
            if attempt < attempts - 1:
                time.sleep(5)
                continue
            print(f"Warning: Local token was rejected after {attempts} attempts; will attempt to re-claim...", file=sys.stderr)
        except Exception as e:
            print(f"Error: Could not reach local server at {url}: {e}", file=sys.stderr)
            sys.exit(1)

# Claim directly via HTTP API (works for both unclaimed servers and stale tokens)
account = MyPlexAccount(token=automation_token)
claim_token = account.claimToken()

resp = requests.post(
    f"{url}/myplex/claim",
    params={"token": claim_token},
    headers={"X-Plex-Client-Identifier": "plex-ansible-claimer"},
    timeout=60,
)
resp.raise_for_status()
sys.exit(2)

