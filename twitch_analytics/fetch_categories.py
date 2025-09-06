import json
import os
from pathlib import Path
from typing import Any, Dict, List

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
OUTPUT_FILE = Path(Path(__file__).parent.parent, "data", "categories.json")


# ==========================
# AUTHENTICATION
# ==========================
def get_oauth_token() -> str:
    resp = requests.post(
        TOKEN_URL,
        {
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "grant_type": "client_credentials",
        },
    ).json()

    return resp["access_token"]


# ==========================
# FETCH CATEGORIES
# ==========================
def get_all_categories(headers: Dict[str, str], limit: int = 100) -> List[Dict[str, str]]:
    """Fetch all categories from Twitch API (paginated)."""
    url = f"{API_BASE}/games/top?first={limit}"
    all_categories: List[Dict[str, str]] = []
    cursor = None

    with tqdm(desc="Fetching categories", unit="cat") as pbar:
        while True:
            params: Dict[str, Any] = {"after": cursor} if cursor else {}
            resp: Dict[str, Any] = requests.get(url, headers=headers, params=params).json()

            if "data" not in resp:
                print("Error fetching categories:", resp)
                break

            categories: List[Dict[str, str]] = resp["data"]
            all_categories.extend(categories)
            pbar.update(len(categories))  # progress bar update

            cursor = resp.get("pagination", {}).get("cursor")
            if not cursor:
                break  # no more pages

    return all_categories


# ==========================
# MAIN
# ==========================
if __name__ == "__main__":
    token = get_oauth_token()
    headers = {"Client-ID": CLIENT_ID, "Authorization": f"Bearer {token}"}

    categories = get_all_categories(headers, limit=100)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_FILE.open("w", encoding="utf-8") as f:
        json.dump(categories, f, indent=2, ensure_ascii=False)

    print(f"Saved {len(categories)} categories to {OUTPUT_FILE}")
