# focus_logging.py
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import numpy as np


@dataclass
class FocusRunLogger:
    """Collects per-segment signals + summary stats for offline plotting."""
    segments: List[Dict[str, Any]] = field(default_factory=list)

    def log_segment(
        self,
        segment_idx: int,
        a: np.ndarray,
        t: np.ndarray,
        log_ta: np.ndarray,
        x: float,
        slope: float,
        dx: Optional[float],
        ds: Optional[float],
        rmssd: Optional[float],
        rmssd_delta: float,
        score: float,
        focused: bool,
        track_id: Optional[str] = None,
        track_name: Optional[str] = None,
        progress_ms: Optional[float] = None,
        duration_ms: Optional[float] = None,
        t_wall: Optional[float] = None,
    ) -> None:

        # store arrays as float32 to reduce file size
        progress_frac = None
        if progress_ms is not None and duration_ms not in (None, 0):
            try:
                progress_frac = float(progress_ms) / float(duration_ms)
            except Exception:
                progress_frac = None

        self.segments.append({
            "segment": int(segment_idx),
            "track_id": track_id,
            "track_name": track_name,
            "progress_ms": None if progress_ms is None else float(progress_ms),
            "duration_ms": None if duration_ms is None else float(duration_ms),
            "progress_frac": progress_frac,
            "t_wall": None if t_wall is None else float(t_wall),

            "a": np.asarray(a, dtype=np.float32),
            "t": np.asarray(t, dtype=np.float32),
            "log_ta": np.asarray(log_ta, dtype=np.float32),
            "x": float(x),
            "slope": float(slope),
            "dx": None if dx is None else float(dx),
            "ds": None if ds is None else float(ds),
            "rmssd": None if rmssd is None else float(rmssd),
            "rmssd_delta": float(rmssd_delta),
            "score": float(score),
            "focused": bool(focused),
        })


    def save_npz(self, path: str) -> None:
        """Save everything into one compressed npz."""
        # np.savez_compressed works best with array-like structures.
        # We'll store the list of dicts as an object array.
        obj = np.array(self.segments, dtype=object)
        np.savez_compressed(path, segments=obj)

    @staticmethod
    def load_npz(path: str) -> "FocusRunLogger":
        data = np.load(path, allow_pickle=True)
        segs = list(data["segments"])
        logger = FocusRunLogger()
        logger.segments = segs
        return logger
