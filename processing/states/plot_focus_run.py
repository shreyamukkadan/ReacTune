# plot_focus_run.py
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from processing.states.focus_logging import FocusRunLogger



def main(path="focus_run.npz"):
    logger = FocusRunLogger.load_npz(path)
    segs = logger.segments
    if not segs:
        print("No segments found.")
        return

    # Build a summary dataframe
    rows = []
    for s in segs:
        rows.append({
            "segment": s["segment"],
            "track_id": s.get("track_id"),
            "track_name": s.get("track_name"),
            "progress_ms": s.get("progress_ms"),
            "duration_ms": s.get("duration_ms"),
            "progress_frac": s.get("progress_frac"),
            "t_wall": s.get("t_wall"),
            "x": s["x"],
            "slope": s["slope"],
            "dx": s["dx"] if s["dx"] is not None else np.nan,
            "ds": s["ds"] if s["ds"] is not None else np.nan,
            "rmssd": s["rmssd"] if s["rmssd"] is not None else np.nan,
            "rmssd_delta": s["rmssd_delta"],
            "score": s["score"],
            "focused": int(s["focused"]),
            "n_samples": len(s["log_ta"]),
        })

    df = pd.DataFrame(rows).sort_values("segment")


    #PLOT A
    # time axis
    if df["t_wall"].notna().any():
        t0 = df["t_wall"].dropna().iloc[0]
        df["t_s"] = df["t_wall"] - t0
    else:
        df["t_s"] = df["segment"].astype(float)  # fallback

    # track change points
    track_change = df["track_id"].ne(df["track_id"].shift()) & df["track_id"].notna()
    change_rows = df[track_change]

    plt.figure(figsize=(10, 3))
    plt.plot(df["t_s"], df["score"], marker="o", label="score")
    # If you know thresh, draw it; otherwise comment it out or pass it in
    # plt.axhline(thresh, linestyle="--", alpha=0.6, label="threshold")

    for _, r in change_rows.iterrows():
        plt.axvline(r["t_s"], linestyle="--", alpha=0.25)
        if isinstance(r.get("track_name"), str):
            plt.text(r["t_s"], df["score"].min(), r["track_name"], rotation=90, fontsize=8, va="bottom")

    plt.title("Score over time (track boundaries + names)")
    plt.xlabel("Time (s since start)")
    plt.ylabel("Score")
    plt.legend()
    plt.tight_layout()
    plt.show()

    #PLOT B
    dfp = df.dropna(subset=["progress_frac", "track_id"]).copy()

    plt.figure(figsize=(7, 3))
    plt.scatter(dfp["progress_frac"], dfp["score"], s=25)
    plt.axhline(0, linestyle="--", alpha=0.3)
    plt.title("Score vs track progress")
    plt.xlabel("progress_ms / duration_ms")
    plt.ylabel("Score")
    plt.tight_layout()
    plt.show()


    #PLOT C
    for tid, g in dfp.groupby("track_id"):
        name = g["track_name"].dropna().iloc[0] if g["track_name"].notna().any() else tid
        plt.figure(figsize=(7, 3))
        plt.plot(g["progress_frac"], g["score"], marker="o")
        plt.title(f"{name} — score vs progress")
        plt.xlabel("progress fraction")
        plt.ylabel("Score")
        plt.tight_layout()
        plt.show()



    # === Plot 1: theta/alpha/log(theta/alpha) time series (concatenated) ===
    A = np.concatenate([s["a"] for s in segs])
    T = np.concatenate([s["t"] for s in segs])
    R = np.concatenate([s["log_ta"] for s in segs])

    # Create segment boundary markers
    boundaries = np.cumsum([len(s["log_ta"]) for s in segs])
    boundaries = boundaries[:-1]  # exclude last

    plt.figure()
    plt.plot(T, label="theta (t)")
    plt.plot(A, label="alpha (a)")
    for b in boundaries:
        plt.axvline(b, linestyle="--", alpha=0.2)
    plt.title("Alpha/Theta (concatenated across segments)")
    plt.xlabel("Sample index (concatenated)")
    plt.ylabel("Band power")
    plt.legend()
    plt.tight_layout()
    plt.show()

    plt.figure()
    plt.plot(R, label="log(theta/alpha)")
    plt.axhline(0, linestyle="--", alpha=0.5)
    for b in boundaries:
        plt.axvline(b, linestyle="--", alpha=0.2)
    plt.title("Per-sample log(theta/alpha) (concatenated)")
    plt.xlabel("Sample index (concatenated)")
    plt.ylabel("log(theta/alpha)")
    plt.legend()
    plt.tight_layout()
    plt.show()

    # === Plot 2: segment-level x and slope ===
    plt.figure()
    plt.plot(df["segment"], df["x"], marker="o", label="x = median log(theta/alpha)")
    plt.title("Segment feature x")
    plt.xlabel("Segment")
    plt.ylabel("x")
    plt.legend()
    plt.tight_layout()
    plt.show()

    plt.figure()
    plt.plot(df["segment"], df["slope"], marker="o", label="slope(log(theta/alpha))")
    plt.title("Segment slope")
    plt.xlabel("Segment")
    plt.ylabel("slope")
    plt.legend()
    plt.tight_layout()
    plt.show()

    # === Plot 3: deltas + score + focused markers ===
    plt.figure()
    plt.plot(df["segment"], df["dx"], marker="o", label="dx = x_k - x_{k-1}")
    plt.plot(df["segment"], df["ds"], marker="o", label="ds = s_k - s_{k-1}")
    plt.title("Segment-to-segment deltas")
    plt.xlabel("Segment")
    plt.ylabel("delta")
    plt.legend()
    plt.tight_layout()
    plt.show()

    plt.figure()
    plt.plot(df["segment"], df["score"], marker="o", label="score")
    # mark focused segments
    focused_idx = df.index[df["focused"] == 1]
    plt.scatter(df.loc[focused_idx, "segment"], df.loc[focused_idx, "score"], label="focused")
    plt.title("Score (focused marked)")
    plt.xlabel("Segment")
    plt.ylabel("score")
    plt.legend()
    plt.tight_layout()
    plt.show()

    # === Plot 4: RMSSD & delta (if present) ===
    if np.isfinite(df["rmssd"]).any():
        plt.figure()
        plt.plot(df["segment"], df["rmssd"], marker="o", label="RMSSD")
        plt.title("RMSSD over segments")
        plt.xlabel("Segment")
        plt.ylabel("RMSSD (ms)")
        plt.legend()
        plt.tight_layout()
        plt.show()

        plt.figure()
        plt.plot(df["segment"], df["rmssd_delta"], marker="o", label="RMSSD delta")
        plt.axhline(0, linestyle="--", alpha=0.5)
        plt.title("RMSSD delta over segments")
        plt.xlabel("Segment")
        plt.ylabel("ΔRMSSD (ms)")
        plt.legend()
        plt.tight_layout()
        plt.show()

    # === Plot 5: per-segment small multiples (optional) ===
    # Show the first few segments individually (good for debugging)
    K = min(6, len(segs))
    for i in range(K):
        s = segs[i]
        plt.figure()
        plt.plot(s["log_ta"], label=f"log(theta/alpha) seg {s['segment']}")
        plt.axhline(0, linestyle="--", alpha=0.5)
        plt.title(f"Segment {s['segment']}  track_id={s.get('track_id')}")
        plt.xlabel("Sample index")
        plt.ylabel("log(theta/alpha)")
        plt.legend()
        plt.tight_layout()
        plt.show()

    print("Done. Summary head:")
    print(df.head())


if __name__ == "__main__":
    main("focus_run.npz")
