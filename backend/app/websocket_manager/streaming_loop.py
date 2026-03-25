import asyncio
import pandas as pd
import time

from backend.spotify.spotify import Spotify
from backend.utils.consts import ANALYSIS_SEGMENT_LENGTH
from processing.states.attention import FocusDetector


def filter_tracks_by_markets(df, markets: list[str] | None):
    if not markets or "available_markets" not in df.columns:
        return df
    sel = set(markets)
    mask = df["available_markets"].apply(lambda m: bool(set(m or []) & sel))
    out = df[mask].copy()
    if len(out) == 0:
        print("No tracks match selected markets; using full list.")
        return df
    return out


async def stream_loop(manager, client_data: dict):

    ws = manager.websocket
    mood = manager.mood_processor
    get_feedback_df = manager.get_feedback_df
    send_queue = manager.send_queue_data
    send_audio = manager.send_audio_feature_data
    send_brain = manager.send_brain_data

    spotify = Spotify(client_data["accessToken"])
    selected_markets = client_data.get("markets")
    df_eeg = pd.DataFrame(columns=["alpha", "beta", "theta"])
    focus_lock_track_id = None
    last_affected = None
    WARMUP_SEGMENTS = 3
    try:
        # Initial track selection
        recent = spotify.get_saved_tracks().json()["items"]
        df = spotify.get_df_from_tracks(recent)
        #rank tracks
        df = get_feedback_df(client_data["checked"], df)
        df = filter_tracks_by_markets(df, selected_markets)

        if client_data["tempo"] is not None:
            top3 = df.head(3)
            top_match = top3.iloc[
                (top3["tempo"] - client_data["tempo"]).abs().argsort()[:1]
            ].iloc[0]
        else:
            top_match = df.iloc[0]

        spotify.play_track({"uris": [f"spotify:track:{top_match['id']}"]})

        for _, row in df.iloc[1:4].iterrows():
            spotify.add_to_queue({"uri": f"spotify:track:{row['id']}"})

        await asyncio.sleep(1)
        await send_queue(spotify.get_filtered_queue())
        await send_audio(df)
        focus_Detector = FocusDetector()
        # MAIN LOOP
        while True:

            # Playback control
            if client_data["stopPlayback"] is not None:
                if client_data["stopPlayback"]:
                    spotify.pause_playback()
                else:
                    spotify.play_track(None)
                client_data["stopPlayback"] = None

            # EEG
            bands = mood.get_latest_bci()
            if bands:
               #print("got bands:", bands) 
                alpha = bands.get("Alpha", 0.0)
                beta = bands.get("Beta", 0.0)
                theta = bands.get("Theta", 0.0)
            else:
                alpha = beta = theta = 0.0

            df_eeg.loc[len(df_eeg)] = {
                "alpha": alpha,
                "beta": beta,
                "theta": theta,
            }
           #print(len(df_eeg))
            # Every N samples do analysis
            if len(df_eeg) % ANALYSIS_SEGMENT_LENGTH == 0:
                current_track_id = spotify.get_current_track_id()

                track_name = None
                duration_ms = None
                progress_ms = None

                playback = spotify.get_current_track()
                if playback.status_code == 200:
                    data = playback.json()
                    item = data.get("item")
                    progress_ms = data.get("progress_ms")
                    if item:
                        track_name = item.get("name")
                        duration_ms = item.get("duration_ms")


                rmssd_value = mood.get_latest_rmssd(window_s =25.0,min_beats=7)
                print("RMSSD:", rmssd_value)
                t_wall = time.time()
                print(t_wall)

                is_affected, score, details = focus_Detector.update_segment(
                                                                            df_eeg,
                                                                            rmssd_value,
                                                                            track_id=current_track_id,
                                                                            track_name=track_name,
                                                                            progress_ms = progress_ms,  duration_ms=duration_ms, t_wall = t_wall)

                last_affected = is_affected

                in_warmup = focus_Detector.segment_count <= WARMUP_SEGMENTS 

                print("Score:", score)
                print("Details:",details)


                if is_affected:
                    print("isaffected")
                    if current_track_id is not None:
                        focus_lock_track_id = current_track_id
                    next_uri = spotify.get_next_track(
                        {"seed_tracks": current_track_id, "limit": 50},
                        markets=selected_markets,
                    )
                    if next_uri:
                        spotify.add_to_queue({"uri": next_uri})

                else:
                    print("isnotaffected")
                    # skip logic

                    if in_warmup:
                        print(f"Warmup phase ({focus_Detector.segment_count}/{WARMUP_SEGMENTS}): not skipping yet")

                        # optional: still keep queue topped up a bit
                        current_queue = spotify.get_filtered_queue()
                        if len(current_queue.get("queue", [])) < 3:
                            seed = current_track_id  # or top_match["id"] fallback
                            fallback = spotify.get_next_track(
                                {"seed_tracks": seed, "limit": 1},
                                markets=selected_markets,
                            )
                            if fallback:
                                spotify.add_to_queue({"uri": fallback})  # only if get_next_track is return-only
                        # DO NOT skip

                    else:
                            # If we previously detected focus during THIS track, do not skip it.
                        if focus_lock_track_id is not None and current_track_id == focus_lock_track_id:
                            print("Focus-locked: not skipping current track")
                        else:
                            current_queue = spotify.get_filtered_queue()
                            #print(current_queue)
                            if len(current_queue.get("queue", [])) < 3:
                                print("Adding fallback track to queue")
                                fallback = spotify.get_next_track(
                                    {"seed_tracks": top_match["id"], "limit": 1},
                                    markets=selected_markets,
                                )
                                if fallback:
                                    spotify.add_to_queue({"uri": fallback})

                            await asyncio.sleep(1)
                            spotify.skip_track()
                            focus_lock_track_id = None


                await send_queue(spotify.get_filtered_queue())

                df2 = spotify.get_df_from_tracks(
                    spotify.get_filtered_queue()["queue"]
                )
                df2 = get_feedback_df(client_data["checked"], df2)
                df2 = filter_tracks_by_markets(df2, selected_markets)
                await send_audio(df2)

                df_eeg = pd.DataFrame(columns=["alpha", "beta", "theta"])

            await send_brain(alpha, beta, theta, last_affected, mood.get_sensor_health())
            await asyncio.sleep(0.5)

    except asyncio.CancelledError:
        print("❌ Streaming task cancelled — cleaning up.")
        raise
    except KeyboardInterrupt:
        print("⌛ KeyboardInterrupt — shutting down.")
        # (don’t re-raise if you want a clean shutdown)
    except Exception as e:
        print("❌ Stream loop crashed:", repr(e))
        raise
    finally:
        # always try to save whatever you have
        try:
            path = "focus_run.npz"
            focus_Detector.logger.save_npz(path)
            print("✅ Saved focus log to:", path)
        except Exception as e:
            print("⚠️ Could not save focus log:", repr(e))
