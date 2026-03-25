import datetime
import pandas as pd


async def send_audio_feature_data(ws, df: pd.DataFrame) -> None:
    data = (
        df[
            [
                "danceability",
                "energy",
                "speechiness",
                "acousticness",
                "instrumentalness",
                "liveness",
                "valence",
                "tempo",
            ]
        ]
        .mean()
        .round(2)
        .to_dict()
    )
    tempo = data.pop("tempo")

    await ws.send_json(
        {
            "type": "audioFeatures",
            "data": {"radarChart": data, "tempo": tempo},
        }
    )


async def send_queue_data(ws, data: dict) -> None:
    await ws.send_json({"type": "queueData", "data": data})


async def send_brain_data(
    ws,
    alpha: float,
    beta: float,
    theta: float,
    affected: bool | None = None,
    sensors: dict[str, bool] | None = None,
) -> None:
    timestamp = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S.%f%zZ")

    await ws.send_json(
        {
            "type": "brainStream",
            "data": {
                "timestamp": timestamp,
                "data": {"alpha": alpha, "beta": beta, "theta": theta},
                "affected": affected,
                "sensors": sensors or {},
            },
        }
    )
