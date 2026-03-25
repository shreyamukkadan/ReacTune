from dataclasses import dataclass
from datetime import datetime, timedelta
from threading import Thread
from logging import info, error, debug, warning
import threading
import time
from processing.corsano.driver import CorsanoDriver
from processing.corsano.parsers.activity_parser import ActivityData
from processing.corsano.parsers.hrv_parser import HRVParser
from processing.corsano.retrieve_data import get_last_activity_data, get_last_hrv_bytes
from processing.bci_stream import OpenBCIDriver
from typing import List
from .neurosity_crown import NeurosityCrownDriver
from enum import Enum
from processing.physiology.hrv import rmssd

@dataclass
class HRStamped:
    timestamp: datetime
    hr: int 

class EEGCaps(Enum):
    NeurosityCrown = "NeurosityCrown"
    OpenBCI = "OpenBCI"

class MoodProcessor:
    def __init__(self, eeg_cap: EEGCaps):
        self.corsano_activity_buffer = []
        self.bci_buffer = []
        self._stop_event = threading.Event()
        self._threads = []
        self.corsano = None
        self.bci = None
        self._lock = threading.Lock()   # protect hr_buffer
        self.keep_going = True
        self.eeg_cap = eeg_cap
        self.corsano_hrv_buffer = []
        self.corsano_hrv_records = []
        self._last_hrv_ts = None
        self.debug = False
        # Wall-clock times of last good samples (for UI / link health)
        self._last_eeg_wall_ts = 0.0
        self._last_activity_wall_ts = 0.0
        self._last_hrv_wall_ts = 0.0

    def __enter__(self):

        self.corsano = CorsanoDriver("C4:8D:E7:96:BD:AD", "00:1A:7D:DA:71:11")
        self.corsano.__enter__()

        self.bci = OpenBCIDriver() if self.eeg_cap is EEGCaps.OpenBCI else NeurosityCrownDriver()
        self.bci.__enter__()


        # Start the corsano readings in 1 thread
        type_to_command = {type(v).__name__: v for v in self.corsano.commands.values()}
        self.cmd_get_file_size = type_to_command.get("CMD_GET_FILE_SIZE")
        self.cmd_stream_file_with_size = type_to_command.get(
            "CMD_START_STREAMING_FILE_WITH_SIZE"
        )
        self.cmd_stream_file_with_size_offset = type_to_command.get(
            "CMD_START_STREAMING_FILE_WITH_SIZE_OFFSET"
        )

        t1 = threading.Thread(target=self._corsano_reader_thread, daemon=True)
        t2 = threading.Thread(target=self._bci_reader_thread, daemon=True)

        t1.start()
        t2.start()

        self._threads.append(t1)
        self._threads.append(t2)

        return self

    def __exit__(self, exc_type, exc, tb):
        self._stop_event.set()
        self.keep_going = False

        self.bci.__exit__(exc_type, exc, tb)

        for t in self._threads:
            t.join(timeout=1.0)
        return False


    # def _corsano_reader_thread(self):
    #     while not self._stop_event.is_set():
    #         value = get_last_activity_data(self.corsano,
    #             self.cmd_get_file_size,
    #             self.cmd_stream_file_with_size,
    #             self.cmd_stream_file_with_size_offset)
            
    #         hrv_bytes = get_last_hrv_bytes(self.corsano,
    #             self.cmd_get_file_size,
    #             self.cmd_stream_file_with_size,
    #             self.cmd_stream_file_with_size_offset)
    #         with self._lock:
    #             self.corsano_activity_buffer.append(value)

    #             self.corsano_hrv_buffer.append(hrv_bytes)
    #         if hrv_bytes:
    #             print("HRV bytes len:", len(hrv_bytes))
    #             print("HRV Bytes head:", hrv_bytes[:32].hex())
    #         time.sleep(1)  # 25 Hz
    def _corsano_reader_thread(self):
        while not self._stop_event.is_set():
            activity = get_last_activity_data(
                self.corsano,
                self.cmd_get_file_size,
                self.cmd_stream_file_with_size,
                self.cmd_stream_file_with_size_offset
            )

            hrv_bytes = get_last_hrv_bytes(
                self.corsano,
                self.cmd_get_file_size,
                self.cmd_stream_file_with_size,
                self.cmd_stream_file_with_size_offset
            )

            # Parse HRV bytes -> records
            records_raw =  HRVParser.parse_chunk(hrv_bytes) if hrv_bytes else []
            records = [r for r in records_raw  if _is_sane_ts(r.timestamp)]
            if records:
                # keep only new records
                if self._last_hrv_ts is not None:
                    records = [r for r in records if r.timestamp > self._last_hrv_ts]

                if records:
                    self._last_hrv_ts = records[-1].timestamp

                   
            #   # if records:
                    # print("HRV records parsed:", len(records), "ts range:", records[0].timestamp, "->", records[-1].timestamp)
            with self._lock:
                if activity is not None:
                    self.corsano_activity_buffer.append(activity)
                    self._last_activity_wall_ts = time.time()

                if hrv_bytes:
                    self.corsano_hrv_buffer.append(hrv_bytes)
                    self._last_hrv_wall_ts = time.time()

                if records:
                    self.corsano_hrv_records.extend(records)
                    self._last_hrv_wall_ts = time.time()

            # Debug (outside lock is fine)
            if self.debug:
                if records:
                    r = records[-1]
                    approx_hr = 60000 / r.rr_ms if r.rr_ms else None
                    print(f"HRV last: ts={r.timestamp} rr_ms={r.rr_ms} q={r.quality} approx_hr={approx_hr:.1f}")
                else:
                    if hrv_bytes:
                        print("HRV bytes len:", len(hrv_bytes), "head:", hrv_bytes[:32].hex())

            time.sleep(1.0)  # 1 Hz polling (matches your "wait for file stream" style)

    def _bci_reader_thread(self):
        # Thread should exit IMMEDIATELY when driver stops.

        while not self._stop_event.is_set():
            if not self.bci.running:
                break

            bands = self.bci.read_signal()
            # print(bands)
            if bands:
                self.bci_buffer.append(bands)
                self._last_eeg_wall_ts = time.time()
                if len(self.bci_buffer) > 500:
                    self.bci_buffer = self.bci_buffer[-250:]

            time.sleep(0.05)

    def retrieve_last_n_activity_values(self, n: int) -> List[ActivityData]:
        with self._lock:
            if not self.corsano_activity_buffer or len(self.corsano_activity_buffer) < n:
                return []
            # TODO: Retrieve HR data, not the full activity 
            return self.corsano_activity_buffer[-n:]
        
    def get_latest_bci(self):
        return self.bci_buffer[-1] if self.bci_buffer else None

    def get_sensor_health(
        self,
        eeg_max_age_s: float = 4.0,
        corsano_max_age_s: float = 8.0,
    ) -> dict[str, bool]:
        """Whether each sensor stream has received data recently (for UI indicators)."""
        now = time.time()
        return {
            "eeg": (now - self._last_eeg_wall_ts) < eeg_max_age_s,
            "activity": (now - self._last_activity_wall_ts) < corsano_max_age_s,
            "hrv": (now - self._last_hrv_wall_ts) < corsano_max_age_s,
        }

    def get_latest_rmssd(self, window_s: float = 60.0, min_beats: int = 15) -> float | None:
        """
        RMSSD from HRV RR intervals over last `window_s` seconds.
        Returns None if not enough valid RR samples.
        """
        now = datetime.now().timestamp()
        cutoff = now - window_s

        with self._lock:
            recs = list(self.corsano_hrv_records)

        # Keep last window
        rr_ms = []
        for r in recs:
            ts = getattr(r, "timestamp", None)
            if ts is None:
                continue
            if ts.timestamp() < cutoff:
                continue

            x = getattr(r, "rr_ms", None)
            if x is None:
                continue

            # sanity range
            if 300 <= x <= 2000:
                rr_ms.append(float(x))

        # optional: de-dup identical consecutive rr_ms (helps if you re-add same records)
        rr_ms_dedup = []
        last = None
        for x in rr_ms:
            if last is None or x != last:
                rr_ms_dedup.append(x)
            last = x
        print(rr_ms_dedup)
        if len(rr_ms_dedup) < min_beats:
            return None

        return rmssd(rr_ms_dedup)
    


def _is_sane_ts(ts: datetime) -> bool:
    # allow some clock drift, but not "years in future"
    now = datetime.now(tz=ts.tzinfo) if ts.tzinfo else datetime.now()
    return (now - timedelta(days=2)) <= ts <= (now + timedelta(minutes=5))