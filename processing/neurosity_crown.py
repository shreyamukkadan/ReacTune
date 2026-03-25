import os
from neurosity.neurosity import NeurositySDK
from dotenv import load_dotenv
from .eeg_cap_base import EEGCapBase
import numpy as np
import threading
from collections import deque

load_dotenv()


class NeurosityCrownDriver(EEGCapBase):
    def __init__(self):
        super().__init__()
        self.neurosity = NeurositySDK({
            "device_id": os.getenv("NEUROSITY_DEVICE_ID"),
        })

        self.neurosity.login({
            "email": os.getenv("NEUROSITY_EMAIL"),
            "password": os.getenv("NEUROSITY_PASSWORD")
        })
        self.data = []
        self.unsubscribe = None
        self.latest_sample = None
        self.running = True

    def start_data_stream(self):
        # Subscribe to Neurosity's processed bandpower stream
        self.unsubscribe = self.neurosity.brainwaves_power_by_band(self._callback)

    def stop_data_stream(self):
        if self.unsubscribe:
            self.unsubscribe()
        self.running = False
        self.unsubscribe = None

    def read_signal(self):
        # MoodProcessor will call this repeatedly
        return self.latest_sample
    
    def _callback(self, data):
        def avg_valid(key):
            values = data.get('data', {}).get(key, [])
            return float(np.mean(values)) if values else None

        self.latest_sample = {
            "Alpha": avg_valid("alpha"),
            "Beta":  avg_valid("beta"),
            "Theta": avg_valid("theta"),
            "Delta": avg_valid("delta"),
            "Gamma": avg_valid("gamma"),
        }
