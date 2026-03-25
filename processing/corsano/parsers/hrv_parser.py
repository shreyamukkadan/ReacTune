from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional
import struct

@dataclass
class HRVRecord:
    timestamp: datetime
    rr_ms: int
    quality: int

class HRVParser:
    """
    Heuristic format (very likely from your bytes):
      uint32 timestamp (LE)
      uint16 rr_ms (LE)
      uint8  quality/flags
    record_size = 7 bytes
    """

    REC_FMT = "<IHB"
    REC_SIZE = struct.calcsize(REC_FMT)

    MIN_UNIX = 1_600_000_000  # ~2020
    MAX_UNIX = 2_000_000_000  # ~2033

    @classmethod
    def _ok_ts(cls, ts: int) -> bool:
        return cls.MIN_UNIX <= ts <= cls.MAX_UNIX

    @classmethod
    def parse_chunk(cls, data: bytes) -> List[HRVRecord]:
        if not data:
            return []

        # Find best alignment (sometimes there's a header)
        print(data)
        best_start: Optional[int] = None
        best_score = -1

        for start in range(min(32, len(data))):
            score = 0
            i = start
            for _ in range(6):
                if i + cls.REC_SIZE > len(data):
                    break
                ts, rr_ms, q = struct.unpack_from(cls.REC_FMT, data, i)
                if cls._ok_ts(ts) and 250 <= rr_ms <= 2000:
                    score += 1
                i += cls.REC_SIZE
            if score > best_score:
                best_score = score
                best_start = start

        if best_start is None or best_score <= 0:
            return []

        out: List[HRVRecord] = []
        i = best_start
        while i + cls.REC_SIZE <= len(data):
            ts, rr_ms, q = struct.unpack_from(cls.REC_FMT, data, i)
            if cls._ok_ts(ts) and 250 <= rr_ms <= 2000:
                out.append(HRVRecord(datetime.fromtimestamp(ts), rr_ms, q))
            i += cls.REC_SIZE

        return out