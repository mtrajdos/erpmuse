"""Generates a simulated Muse recording and the matching stimulus log

The data are artificial: the brain responses below are invented to demonstrate the
analysis, and are not results from participants.

Recording: one line per sample, as "time, /muse/eeg, TP9, AF7, AF8, TP10, AUX_L, AUX_R"
in microvolts at 256 Hz, with the photodiode on AUX_R.
Log: the format written by stimulus_app.
"""
from pathlib import Path

import numpy as np

OUTPUT_DIR = Path(__file__).parent
RECORDING_NAME = "simulated_recording.csv"
LOG_NAME = "simulated_log.txt"

SEED = 1
SAMPLE_RATE = 256
START_TIME = 1767225600.0  # 2026-01-01 00:00 UTC
CATEGORIES = ["highneg", "lowneg", "neutral", "lowpos", "highpos"]
IMAGES_PER_CATEGORY = 2
BLOCKS = 6

STIM_DURATION = 0.6
ISI_RANGE = (1.0, 3.0)
LEAD_IN = 2.0  # seconds before the first image and after the last
DISPLAY_DELAY = (0.010, 0.030)  # the image appears this long after it is logged

# Channel order: TP9, AF7, AF8, TP10
BASELINE_UV = 800.0
ALPHA_UV = np.array([10.0, 5.0, 5.0, 10.0])
NOISE_UV = 5.0
BLINK_UV = np.array([10.0, 150.0, 150.0, 10.0])
BLINK_DELAY = 0.4  # blinks follow each image, outside the analysed time window
BLINK_WIDTH = 0.07

PHOTODIODE_OFF_UV = 800.0
PHOTODIODE_ON_UV = 1650.0  # the channel saturates while the white square is shown

# Simulated responses: (peak time in s, width in s, amplitude per channel in uV)
EARLY_RESPONSE = (0.17, 0.03, np.array([-6.0, 4.0, 4.0, -6.0]))
LATE_RESPONSE = (0.45, 0.09, np.array([6.0, 10.0, 10.0, 6.0]))
LATE_SCALE = {"highneg": 1.0, "highpos": 0.9, "lowneg": 0.55, "lowpos": 0.5, "neutral": 0.15}


def gaussian(t, peak, width):
    return np.exp(-0.5 * ((t - peak) / width) ** 2)


def create_trials(rng):
    """Return a list of (file name, logged onset, true onset, ISI before the image)"""
    trials = []
    time = LEAD_IN
    for _ in range(BLOCKS):
        block = [
            f"{category}_{i:02d}.jpg"
            for category in CATEGORIES
            for i in range(1, IMAGES_PER_CATEGORY + 1)
        ]
        rng.shuffle(block)
        for stim_file in block:
            isi = rng.uniform(*ISI_RANGE)
            time += isi
            trials.append((stim_file, time, time + rng.uniform(*DISPLAY_DELAY), isi))
            time += STIM_DURATION
    return trials


def create_recording(trials, rng):
    """Return sample times and an array of samples (4 EEG channels, AUX_L, AUX_R)"""
    duration = trials[-1][1] + STIM_DURATION + LEAD_IN
    t = np.arange(int(duration * SAMPLE_RATE)) / SAMPLE_RATE
    eeg = BASELINE_UV + rng.normal(0, NOISE_UV, (len(t), 4))
    eeg += np.outer(np.sin(2 * np.pi * 10 * t), ALPHA_UV)
    photodiode = PHOTODIODE_OFF_UV + rng.normal(0, 3, len(t))

    for stim_file, _, onset, _ in trials:
        since_onset = t - onset
        category = stim_file.split("_")[0]
        for (peak, width, amplitude), scale in (
            (EARLY_RESPONSE, 1.0),
            (LATE_RESPONSE, LATE_SCALE[category]),
        ):
            eeg += np.outer(gaussian(since_onset, peak, width), amplitude * scale)
        eeg += np.outer(gaussian(since_onset, STIM_DURATION + BLINK_DELAY, BLINK_WIDTH), BLINK_UV)
        photodiode[(since_onset >= 0) & (since_onset < STIM_DURATION)] = PHOTODIODE_ON_UV

    aux_left = BASELINE_UV + rng.normal(0, NOISE_UV, len(t))
    return t, np.column_stack([eeg, aux_left, photodiode])


def write_recording(path, t, samples):
    with open(path, "w", newline="\n") as f:
        for time, values in zip(t, samples):
            f.write(f"{START_TIME + time:.6f}, /muse/eeg, " + ", ".join(f"{v:.2f}" for v in values) + "\n")


def write_log(path, trials):
    with open(path, "w", newline="\n") as f:
        f.write(
            "# Experiment Info:\n"
            f"# POSIX_Start: {START_TIME:.6f}\n"
            "# Platform: Simulated\n"
            f"# ISI_Range: {ISI_RANGE[0]:.6f} - {ISI_RANGE[1]:.6f}\n"
            f"# Images_N: {len(CATEGORIES) * IMAGES_PER_CATEGORY}\n"
            f"# Target_Stim_Duration: {STIM_DURATION:.6f}\n"
            "#\n"
            "Timestamp,BlockTrial,StimFile,StimON,StimOFF,Stim_Duration,Target_ISI,Actual_ISI,ISI_Error\n"
        )
        for i, (stim_file, logged_onset, _, isi) in enumerate(trials, start=1):
            stim_on = START_TIME + logged_onset
            stim_off = stim_on + STIM_DURATION
            f.write(
                f"{stim_off:.6f},t{i:03d},{stim_file},{stim_on:.6f},{stim_off:.6f},"
                f"{STIM_DURATION:.6f},{isi:.6f},{isi:.6f},{0:.6f}\n"
            )


def main(output_dir=OUTPUT_DIR):
    rng = np.random.default_rng(SEED)
    trials = create_trials(rng)
    t, samples = create_recording(trials, rng)
    write_recording(Path(output_dir) / RECORDING_NAME, t, samples)
    write_log(Path(output_dir) / LOG_NAME, trials)
    return trials


if __name__ == "__main__":
    main()
