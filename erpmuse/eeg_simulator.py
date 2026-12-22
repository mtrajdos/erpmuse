"""Simulates the raw EEG stream that Mind Monitor sends from a Muse headset

Format (https://mind-monitor.com/FAQ.php#oscspec): one OSC message per sample to
/muse/eeg, with four floats (TP9, AF7, AF8, TP10) in microvolts, at 256 Hz.
"""
import threading
import time

import numpy as np
from pythonosc.udp_client import SimpleUDPClient

EEG_ADDRESS = "/muse/eeg"
SAMPLE_RATE = 256
MIN_UV = 0.0
MAX_UV = 1682.815
BASELINE_UV = 800.0

# Per-channel amplitudes, in the order TP9, AF7, AF8, TP10
ALPHA_UV = np.array([15.0, 6.0, 6.0, 15.0])
BLINK_UV = np.array([10.0, 150.0, 150.0, 10.0])
NOISE_UV = 8.0

BLINK_INTERVAL = 5.0  # seconds between blinks
BLINK_WIDTH = 0.08  # seconds (standard deviation of the blink shape)


class EEGSimulator:
    def __init__(self, ip="127.0.0.1", port=5000, seed=None):
        self.client = SimpleUDPClient(ip, port)
        self.rng = np.random.default_rng(seed)
        self.stop_event = threading.Event()
        self.thread = None

    def generate_sample(self, t):
        """Return one sample (TP9, AF7, AF8, TP10) in microvolts at time t"""
        alpha = ALPHA_UV * np.sin(2 * np.pi * 10 * t)
        time_from_blink = t % BLINK_INTERVAL - BLINK_INTERVAL / 2
        blink = BLINK_UV * np.exp(-0.5 * (time_from_blink / BLINK_WIDTH) ** 2)
        noise = self.rng.normal(0, NOISE_UV, 4)
        sample = np.clip(BASELINE_UV + alpha + blink + noise, MIN_UV, MAX_UV)
        return sample.tolist()

    def start(self):
        """Start streaming in a background thread"""
        if self.thread is None:
            self.stop_event.clear()
            self.thread = threading.Thread(target=self._stream, daemon=True)
            self.thread.start()

    def stop(self):
        """Stop streaming"""
        if self.thread is not None:
            self.stop_event.set()
            self.thread.join()
            self.thread = None

    def _stream(self):
        # Sleep is too coarse for 256 Hz, so send every sample that is due by now
        start_time = time.perf_counter()
        samples_sent = 0
        while not self.stop_event.wait(1 / SAMPLE_RATE):
            samples_due = int((time.perf_counter() - start_time) * SAMPLE_RATE)
            while samples_sent < samples_due:
                sample = self.generate_sample(samples_sent / SAMPLE_RATE)
                self.client.send_message(EEG_ADDRESS, sample)
                samples_sent += 1
