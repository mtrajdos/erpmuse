"""Runs the analysis on simulated data, where the true onsets and responses are known"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pytest

ROOT = Path(__file__).parents[1]
sys.path[:0] = [str(ROOT / "analysis"), str(ROOT / "example_data")]

import generate_example_data as example
from muse_trial_analysis import MuseTrialProcessor


def analyse(folder):
    processor = MuseTrialProcessor()
    processor.load_muse_data(str(folder / example.RECORDING_NAME))
    processor.create_trials()
    return processor


@pytest.fixture
def data(tmp_path, monkeypatch):
    """Generate the example data in a temporary folder, where the analysis also writes its output"""
    monkeypatch.chdir(tmp_path)
    trials = example.main(tmp_path)
    return tmp_path, trials


def test_trials_start_at_photodiode_onset(data):
    folder, trials = data
    processor = analyse(folder)
    detected = processor.trials.events[:, 0] / example.SAMPLE_RATE
    true_onsets = np.array([true_onset for _, _, true_onset, _ in trials])
    assert len(detected) == len(trials)
    assert np.all(np.abs(detected - true_onsets) <= 1 / example.SAMPLE_RATE)


def test_conditions_are_read_from_log_with_info_header(data):
    folder, trials = data
    processor = analyse(folder)
    names = {code: name for name, code in processor.trials.event_id.items()}
    assigned = [names[code] for code in processor.trials.events[:, 2]]
    assert assigned == [stim_file.split("_")[0] for stim_file, *_ in trials]


def test_log_without_info_header_and_with_breaks(data):
    folder, trials = data
    log = folder / example.LOG_NAME
    lines = [line for line in log.read_text().splitlines() if not line.startswith("#")]
    lines.insert(3, "BREAK,1767225610.000000,CONNECTION_LOST,EEG_stream_interrupted")
    lines.insert(4, "BREAK,1767225611.000000,CONNECTION_RESTORED,pause_duration=1.000000")
    log.write_text("\n".join(lines))
    processor = analyse(folder)
    assert list(processor.trial_info["StimFile"]) == [stim_file for stim_file, *_ in trials]


def test_average_recovers_simulated_effect(data):
    folder, _ = data
    epochs = analyse(folder).trials
    window = (epochs.times >= 0.35) & (epochs.times <= 0.55)

    def late_response(condition):
        frontal = epochs[condition].get_data(picks=["AF7", "AF8"])
        return frontal[:, :, window].mean()

    assert late_response("highneg") > late_response("neutral") + 3
    assert late_response("highpos") > late_response("neutral") + 3
