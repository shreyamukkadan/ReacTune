import collections
from typing import Any, Optional

import pandas as pd
import requests
from requests import Response

from backend.utils.api_logger import log_api_call
from backend.utils.consts import QUEUE_CACHE_SIZE

LIMIT = 50


class Spotify:
    API_URL = "https://api.spotify.com/v1"

    def __init__(self, token):
        self.token = token
        self.headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(token),
        }
        self.queue = collections.deque([], QUEUE_CACHE_SIZE)

    @log_api_call
    def get_saved_tracks(self) -> Response:
        response = requests.get(
            self.API_URL + "/me/tracks",
            headers=self.headers,
            params={"limit": 50},
        )

        return response

    @log_api_call
    def get_recent_tracks(self) -> Response:
        response = requests.get(
            self.API_URL + "/me/player/recently-played",
            headers=self.headers,
            params={"limit": 10},
        )

        return response

    @log_api_call
    def get_user_data(self):
        response = requests.get(
            self.API_URL + "/me",
            headers=self.headers,
        )

        return response

    @log_api_call
    def get_audio_features(self, uris) -> Response:
        response = requests.get(
            self.API_URL + "/audio-features",
            headers=self.headers,
            params={"ids": uris},
        )

        return response

    @log_api_call
    def search(self, search_term, search_type) -> Response:
        response = requests.get(
            self.API_URL + "/search",
            headers=self.headers,
            params={"q": search_term, "type": search_type},
        )

        return response

    @log_api_call
    def play_track(self, body) -> Response:
        response = requests.put(
            self.API_URL + "/me/player/play",
            headers=self.headers,
            json=body,
        )

        return response

    @log_api_call
    def skip_track(self) -> Response:
        response = requests.post(
            self.API_URL + "/me/player/next",
            headers=self.headers,
        )

        return response

    @log_api_call
    def pause_playback(self) -> Response:
        response = requests.put(
            self.API_URL + "/me/player/pause",
            headers=self.headers,
        )

        return response

    @log_api_call
    def add_to_queue(self, params) -> Response:
        response = requests.post(self.API_URL + "/me/player/queue", headers=self.headers, params=params)

        return response

    @log_api_call
    def get_queue(self):
        response = requests.get(
            self.API_URL + "/me/player/queue",
            headers=self.headers,
        )

        return response
    
    @log_api_call
    def get_current_track(self):
        response = requests.get(self.API_URL + "/me/player/currently_playing", 
            headers=self.headers
        )

        return response
    

    def get_current_track_id(self):

        playback = self.get_current_track()

        if not playback:
            return None
        
        data = playback.json()
        item = data.get("item")

        if not item:
            return None
        return item.get("id")

    @staticmethod
    def _matches_markets(track: dict[str, Any], markets: Optional[list[str]]) -> bool:
        if not markets:
            return True

        available_markets = set(track.get("available_markets") or [])
        return bool(available_markets.intersection(markets))

    @log_api_call
    def get_tracks(self, ids: str) -> Response:
        response = requests.get(
            self.API_URL + "/tracks",
            headers=self.headers,
            params={"ids": ids},
        )

        return response
    
    #@log_api_call
    def get_next_track(self, params, markets: Optional[list[str]] = None) -> Optional[str]:
        """
        Fetches the next recommended track using ReccoBeats.
        Uses Spotify audio features for tuning the recommendations.
        """
        try:
            seed_id = params.get("seed_tracks")
            if not seed_id:
                return None

            # 1. Get ReccoBeats internal track ID from Spotify track ID
            rb_track_resp = requests.get(
                "https://api.reccobeats.com/v1/track",
                params={"ids": seed_id}
            )
            if rb_track_resp.status_code != 200:
                return None

            rb_track_data = rb_track_resp.json()
            reccobeats_id = None
            if isinstance(rb_track_data, dict):
                if "content" in rb_track_data and isinstance(rb_track_data["content"], list) and rb_track_data["content"]:
                    reccobeats_id = rb_track_data["content"][0].get("id")
                else:
                    reccobeats_id = rb_track_data.get("id")
            elif isinstance(rb_track_data, list) and rb_track_data:
                reccobeats_id = rb_track_data[0].get("id")
            if not reccobeats_id:
                return None

            # 2. Fetch Spotify audio features
            feat_resp = requests.get(f"{self.API_URL}/audio-features/{seed_id}", headers=self.headers)
            if feat_resp.status_code != 200:
                return None
            features = feat_resp.json()

            # 3. Request ReccoBeats recommendations
            recco_params = {
                "seeds": reccobeats_id,
                "size": 5,  # number of recommendations you want
                "energy": features.get("energy"),
                "valence": features.get("valence"),
                "danceability": features.get("danceability"),
                "tempo": features.get("tempo"),
                "liveness": features.get("liveness"),
                "speechiness": features.get("speechiness"),
                "instrumentalness": features.get("instrumentalness"),
                "acousticness": features.get("acousticness"),
            }
            rb_resp = requests.get("https://api.reccobeats.com/v1/track/recommendation", params=recco_params)
            if rb_resp.status_code != 200:
                return None

            rb_data = rb_resp.json()
            results = rb_data.get("content") if isinstance(rb_data, dict) else rb_data
            if not results or not isinstance(results, list):
                return None

            candidate_ids = []
            for rec in results:
                href = rec.get("href")
                if href and "track/" in href:
                    candidate_ids.append(href.split("track/")[-1])

            if not candidate_ids:
                return None

            tracks_resp = self.get_tracks(",".join(candidate_ids))
            if tracks_resp.status_code != 200:
                return None

            tracks = tracks_resp.json().get("tracks") or []
            tracks_by_id = {
                track["id"]: track for track in tracks if track and track.get("id")
            }

            for spotify_id in candidate_ids:
                track = tracks_by_id.get(spotify_id)
                if not track or not self._matches_markets(track, markets):
                    continue

                uri = f"spotify:track:{spotify_id}"
                if uri not in self.queue:
                    self.queue.append(uri)
                    return uri
            return None

        except Exception:
            return None

    def get_filtered_queue(self) -> dict[str, Any]:
        def _filter(element: dict[str, Any]) -> dict[str, Any]:
            return {
                "id": element["id"],
                "name": element["name"],
                "artists": [{"name": artist["name"]} for artist in element["artists"]],
                "album_name": element["album"]["name"],
                "album_image_url": element["album"]["images"][1]["url"],
                "link": element["external_urls"]["spotify"],
                "available_markets": element.get("available_markets") or [],
            }

        queue = self.get_queue()
        data = queue.json()
        concatenated = [data["currently_playing"]] + data["queue"]
        seen_id = set()
        filtered = []

        for element in concatenated:
            if element["id"] not in seen_id:
                filtered.append(_filter(element))
                seen_id.add(element["id"])

        res = {
            "currently_playing": filtered[0],
            "queue": [] if len(filtered) == 1 else filtered[1:],

        }
        return res

    def get_df_from_tracks(self, tracks: list[dict[str, Any]]) -> pd.DataFrame:
        song_names, song_artists, ids, available_markets = [], [], [], []
        for item in tracks:
            track = item["track"] if item.get("track") else item
            ids.append(track["id"])
            song_names.append(track["name"])
            song_artists.append([artist["name"] for artist in track["artists"]])
            available_markets.append(track.get("available_markets") or [])

        uris = ",".join(ids)
        audio_features = self.get_audio_features(uris).json()["audio_features"]

        df_features = pd.DataFrame(audio_features)
        df_artists = pd.DataFrame({"artists": song_artists})
        df_song_names = pd.DataFrame({"tracks": song_names})
        df_markets = pd.DataFrame({"available_markets": available_markets})

        return pd.concat([df_artists, df_song_names, df_markets, df_features], axis=1)
