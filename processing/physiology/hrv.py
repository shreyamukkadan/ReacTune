
import numpy as np
from typing import Sequence, Optional

def rmssd(rr: Sequence[float], min_len: int = 3) -> Optional[float]:
    rr = np.asarray(rr, dtype=float)
    rr = rr[rr > 0]   # safety
    if rr.size < min_len:
        return None
    diff = np.diff(rr)
    return float(np.sqrt(np.mean(diff * diff)))