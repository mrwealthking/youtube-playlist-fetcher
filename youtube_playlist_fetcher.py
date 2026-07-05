"""
YouTube Playlist Fetcher
========================

Fetches real playlist and video titles from the YouTube Data API v3.
No JavaScript rendering needed - this talks directly to Google's API.

SETUP (one-time, ~5 minutes):
1. Go to https://console.cloud.google.com/
2. Create a new project (or use an existing one).
3. In the search bar, find "YouTube Data API v3" and click "Enable".
4. Go to "Credentials" (left sidebar) -> "Create Credentials" -> "API key".
5. Copy that key and paste it into API_KEY below.
   (Free tier: 10,000 "units" per day. Listing playlists/videos costs
   1 unit per page of ~50 results - plenty for this task.)

USAGE:
    python3 youtube_playlist_fetcher.py

Edit the CONFIG section below before running.
"""

import requests

# ----------------------- CONFIG -----------------------
API_KEY = "PASTE_YOUR_API_KEY_HERE"

# The Zcash Foundation channel handle is @zcashfoundation.
# We resolve the handle to a channel ID automatically below.
CHANNEL_HANDLE = "zcashfoundation"

# If you already know a specific playlist ID (from a URL like
# https://www.youtube.com/playlist?list=PLxxxxxxxx), put it here to
# skip straight to listing that playlist's videos. Leave as None to
# first list all playlists on the channel and choose one.
PLAYLIST_ID = None
# --------------------------------------------------------

BASE = "https://www.googleapis.com/youtube/v3"


def get_channel_id_from_handle(handle):
    """Resolve a @handle to a channel ID."""
    resp = requests.get(
        f"{BASE}/channels",
        params={"part": "id,snippet", "forHandle": handle, "key": API_KEY},
    )
    resp.raise_for_status()
    data = resp.json()
    items = data.get("items", [])
    if not items:
        raise ValueError(f"No channel found for handle @{handle}")
    return items[0]["id"], items[0]["snippet"]["title"]


def list_channel_playlists(channel_id):
    """List every playlist on a channel, with pagination."""
    playlists = []
    page_token = None
    while True:
        params = {
            "part": "snippet,contentDetails",
            "channelId": channel_id,
            "maxResults": 50,
            "key": API_KEY,
        }
        if page_token:
            params["pageToken"] = page_token
        resp = requests.get(f"{BASE}/playlists", params=params)
        resp.raise_for_status()
        data = resp.json()
        for item in data.get("items", []):
            playlists.append(
                {
                    "id": item["id"],
                    "title": item["snippet"]["title"],
                    "video_count": item["contentDetails"]["itemCount"],
                }
            )
        page_token = data.get("nextPageToken")
        if not page_token:
            break
    return playlists


def list_playlist_videos(playlist_id):
    """List every video in a playlist, in order, with pagination."""
    videos = []
    page_token = None
    while True:
        params = {
            "part": "snippet,contentDetails",
            "playlistId": playlist_id,
            "maxResults": 50,
            "key": API_KEY,
        }
        if page_token:
            params["pageToken"] = page_token
        resp = requests.get(f"{BASE}/playlistItems", params=params)
        resp.raise_for_status()
        data = resp.json()
        for item in data.get("items", []):
            snippet = item["snippet"]
            video_id = item["contentDetails"]["videoId"]
            videos.append(
                {
                    "position": snippet["position"] + 1,
                    "title": snippet["title"],
                    "video_id": video_id,
                    "url": f"https://www.youtube.com/watch?v={video_id}",
                }
            )
        page_token = data.get("nextPageToken")
        if not page_token:
            break
    return videos


def main():
    if API_KEY == "PASTE_YOUR_API_KEY_HERE":
        print("Please edit this script and paste your API key into API_KEY.")
        return

    if PLAYLIST_ID:
        print(f"Fetching videos for playlist {PLAYLIST_ID} ...\n")
        videos = list_playlist_videos(PLAYLIST_ID)
        for v in videos:
            print(f"{v['position']:>3}. {v['title']}  ({v['url']})")
        print(f"\nTotal videos: {len(videos)}")
        return

    print(f"Resolving channel handle @{CHANNEL_HANDLE} ...")
    channel_id, channel_title = get_channel_id_from_handle(CHANNEL_HANDLE)
    print(f"Found channel: {channel_title} ({channel_id})\n")

    print("Fetching all playlists on this channel ...\n")
    playlists = list_channel_playlists(channel_id)
    for p in playlists:
        print(f"- {p['title']}  [{p['video_count']} videos]  id={p['id']}")

    print(
        "\nCopy the id= value of the playlist you want (e.g. a specific Zcon), "
        "paste it into PLAYLIST_ID above, and re-run this script to list its videos."
    )


if __name__ == "__main__":
    main()