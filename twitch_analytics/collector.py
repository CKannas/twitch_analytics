import datetime
import os
from pathlib import Path
from typing import Dict

import pandas as pd
import requests
from dotenv import load_dotenv
from tqdm.auto import tqdm

# ==========================
# LOAD SECRETS
# ==========================
load_dotenv()

CLIENT_ID = os.getenv("TWITCH_CLIENT_ID")
CLIENT_SECRET = os.getenv("TWITCH_CLIENT_SECRET")

if not CLIENT_ID or not CLIENT_SECRET:
    raise ValueError("Missing Twitch API credentials. Check your .env file.")

TOKEN_URL = "https://id.twitch.tv/oauth2/token"
API_BASE = "https://api.twitch.tv/helix"
CSV_FILE = Path(Path(__file__).parent.parent, "data", "twitch_stats.csv")

EXCLUDE_CATEGORIES = {
    "Just Chatting",
    "Music",
    "Talk Shows & Podcasts",
    "Special Events",
    "Sports",
    "IRL",
}


# ==========================
# AUTHENTICATION
# ==========================
def get_oauth_token() -> str:
    resp = requests.post(
        TOKEN_URL, {"client_id": CLIENT_ID, "client_secret": CLIENT_SECRET, "grant_type": "client_credentials"}
    ).json()

    return resp["access_token"]


# ==========================
# DATA FETCH
# ==========================
def get_top_categories(headers: Dict[str, str], limit: int = 20):
    """Get top N categories, excluding unwanted ones."""
    url = f"{API_BASE}/games/top?first={limit}"
    resp = requests.get(url, headers=headers).json()
    categories = resp.get("data", [])

    return [cat for cat in categories if cat["name"] not in EXCLUDE_CATEGORIES]


def get_streams_for_category(game_id: str, headers: Dict[str, str], language: str = "en", limit: int = 100):
    """Get live stream stats for a category."""
    url = f"{API_BASE}/streams?game_id={game_id}&first={limit}&type=live&language={language}"
    resp = requests.get(url, headers=headers).json()
    streams = resp.get("data", [])
    viewers = sum(stream["viewer_count"] for stream in streams)
    streamers = len(streams)

    return viewers, streamers


def collect_slot_data(headers: Dict[str, str], top_n_cat: int = 20):
    """Collect stats for the current hour and 3-hour slot."""
    now = datetime.datetime.now()
    slot_start = (now.hour // 3) * 3
    slot_end = slot_start + 3
    slot = f"{slot_start:02d}-{slot_end:02d}"

    print(f"Collecting top {top_n_cat} categories...")
    categories = get_top_categories(headers, limit=top_n_cat)
    records = []

    for cat in tqdm(categories, desc="Collecting Streams"):
        viewers, streamers = get_streams_for_category(cat["id"], headers)
        avg_viewers = viewers // streamers if streamers else 0
        records.append(
            {
                "date": now.date(),
                "hour": now.hour,
                "slot": slot,
                "category_id": cat["id"],
                "category_name": cat["name"],
                "viewers": viewers,
                "streamers": streamers,
                "avg_viewers": avg_viewers,
            }
        )

    return records


# ==========================
# SAVE DATA
# ==========================
def save_data(records, filename):
    df = pd.DataFrame(records)
    df.to_csv(filename, mode="a", index=False, header=not CSV_FILE.exists())
    print(f"Collected data saved in: {filename}")


# ==========================
# MAIN
# ==========================
if __name__ == "__main__":
    token = get_oauth_token()
    headers = {"Client-ID": CLIENT_ID, "Authorization": f"Bearer {token}"}

    data = collect_slot_data(headers, top_n_cat=50)
    save_data(data, CSV_FILE)
    print(f"Collected {len(data)} records at hour {data[0]['hour']}")
