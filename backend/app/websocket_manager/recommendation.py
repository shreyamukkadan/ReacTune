import pandas as pd

TARGETS_BY_MODE = {
 #  "Calm & Relaxing": {
 #       "danceability": 0.4,
 #       "energy": 0.4,
 #       "speechiness": 0.7,
 #       "acousticness": 0.7,
 #       "instrumentalness": 0.5,
 #       "liveness": 0.8,
 #       "valence": 0.8,
 #   },
 #   "High-Energy & Adventurous": {
 #       "danceability": 0.7,
 #       "energy": 0.7,
 #       "speechiness": 0.4,
 #       "acousticness": 0.4,
 #       "instrumentalness": 0.4,
 #       "liveness": 0.5,
 #       "valence": 0.8,
 #   },
    
    "Self-Exploration & Intellectual": {
        "instrumentalness": 0.7,
        # "danceability": 0.5, 
        "energy": 0.5,
        "speechiness": 0.6,
        "acousticness": 0.7,
        # "instrumentalness": 0.7,
        "danceability": 0.5,
        "liveness": 0.5,
        "valence": 0.9,
    },
}

def rank_tracks(feedback_type: list[str], tracks_df: pd.DataFrame) -> pd.DataFrame:
    mode = feedback_type[0]  # since you pass ["..."]
    if mode not in TARGETS_BY_MODE:
        raise Exception("unmatched feedback type")

    targets = TARGETS_BY_MODE[mode]

    tracks_df = tracks_df.copy()

    for key, target in targets.items():
        tracks_df[f"{key}_var"] = (target - tracks_df[key]) ** 2

    ordering = [f"{k}_var" for k in targets.keys()]
    return tracks_df.sort_values(ordering, ascending=True)