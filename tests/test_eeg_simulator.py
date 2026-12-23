"""Checks that the simulator streams EEG the way Mind Monitor does"""
import sys
import threading
import time
from pathlib import Path

from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import BlockingOSCUDPServer

sys.path.insert(0, str(Path(__file__).parents[1] / "stimulus_app"))

from erpmuse.eeg_simulator import EEG_ADDRESS, MAX_UV, MIN_UV, SAMPLE_RATE, EEGSimulator


def test_stream_format_and_rate():
    samples = []
    dispatcher = Dispatcher()
    dispatcher.map(EEG_ADDRESS, lambda address, *values: samples.append(values))
    server = BlockingOSCUDPServer(("127.0.0.1", 0), dispatcher)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    simulator = EEGSimulator(port=server.server_address[1], seed=1)
    simulator.start()
    time.sleep(2)
    simulator.stop()
    server.shutdown()
    server.server_close()

    assert abs(len(samples) - 2 * SAMPLE_RATE) < 0.1 * 2 * SAMPLE_RATE
    assert all(len(sample) == 4 for sample in samples)
    assert all(MIN_UV <= value <= MAX_UV for sample in samples for value in sample)
