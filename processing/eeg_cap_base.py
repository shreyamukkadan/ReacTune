from abc import abstractmethod
from typing import List
from dataclasses import dataclass
from datetime import datetime

@dataclass
class EEGReading():
    timestamp: datetime
    eeg_reading: List[float]

class EEGCapBase():
    def __init__(self):
        # Make a moving list/buffer --> Otherwise it will overflow very fast.
        self.readings = []

    def __enter__(self):
        self.start_data_stream()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.stop_data_stream()
        return False
    @abstractmethod
    def start_data_stream(self):
        pass
    @abstractmethod
    def stop_data_stream(self):
        pass
    @abstractmethod
    def read_signal(self) -> EEGReading:
        pass
    #unifier of the readings
    def get_last_n_readings(self, n: int) -> List[EEGReading]:
        if len(self.readings) < n:
            raise EEGOutOfRange(
                 f"Not enough EEG samples: requested {n}, but buffer has {len(self.readings)}"
                )
        return self.readings[-n:]

class EEGOutOfRange(Exception):
    pass