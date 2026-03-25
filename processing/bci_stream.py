import threading
import time
import numpy as np
from scipy import signal
from pyOpenBCI import OpenBCICyton
from .eeg_cap_base import EEGCapBase
import serial.tools.list_ports

SCALE_FACTOR = (4500000)/24/(2**23-1)

#Prrocessing functions:


def notch_filter(data, freq=50, fs=250):
    bp_stop_Hz = np.array([freq - 3, freq + 3])
    b, a = signal.butter(3, bp_stop_Hz / (fs / 2.0), 'bandstop')
    return signal.lfilter(b, a, data)

def bandpass_filter(data, lowcut=1, highcut=60, fs=250):
    b, a = signal.butter(5, [lowcut, highcut], btype='bandpass', fs=fs)
    return signal.lfilter(b, a, data)

def compute_eeg_bands(data, fs=250):
    eeg_bands = {
        'Delta': (1, 4),
        'Theta': (4, 8),
        'Alpha': (8, 12),
        'Beta':  (12, 30),
        'Gamma': (30, 45),
    }
    sp = np.abs(np.fft.fft(data))
    freq = np.fft.fftfreq(len(data), 1.0/fs)

    band_power = {}
    for band, (low, high) in eeg_bands.items():
        idx = np.where((freq >= low) & (freq <= high))[0]
        band_power[band] = np.mean(sp[idx])
    return band_power

def find_cyton_port():
    ports = serial.tools.list_ports.comports()
    for port in ports:
        if "FTDI" in port.description or "FT231X" in port.description:
            return port.device
    return None


#-------------------------------------------------------------------------
#Initalize BCI Driver
#Gets EEG bands from OpenBCI Cyton board
#-------------------------------------------------------------------------
class OpenBCIDriver(EEGCapBase):
    def __init__(self, fs = 250):
        super().__init__()
        self.fs = fs
        self.thread = None
        self.running = True
        self.board = None
        self.data = []

    def save_data(self, sample):
        """Callback from OpenBCI board"""
        self.data.append([i * SCALE_FACTOR for i in sample.channels_data])
        if len(self.data) > 2500:  # limit memory use
            self.data = self.data[-1250:]

    def start_data_stream(self):
        port = find_cyton_port()
        self.board = OpenBCICyton(port=port, daisy=False)

        # self.board = OpenBCICyton(port=None, daisy=False)
        self.thread = threading.Thread(
            target=lambda: self.board.start_stream(self.save_data),
            daemon=True
        )
        self.thread.start()

    def stop_data_stream(self):
        self.running = False
        return False
    
    def get_latest_bands(self):
        if len(self.data) < self.fs * 2:
            return None

        t_data = np.array(self.data[-self.fs*5:]).T  # use last 5s
        channel = t_data[0]  # choose channel 1 for example

        filtered = notch_filter(channel, freq=50, fs=self.fs)
        filtered = bandpass_filter(filtered, lowcut=1, highcut=60, fs=self.fs)

        return compute_eeg_bands(filtered, fs=self.fs)
        
    def read_signal(self):
        return self.get_latest_bands()
    
    
    

# if __name__ == '__main__':
#     thread = threading.Thread(target=start_board, daemon=True)
#     thread.start()

#     while True:
#         bands = get_latest_bands()
#         if bands:
#             print(bands)
#         time.sleep(2)