# erpmuse

Tools for running event-related potential (ERP) experiments with a Muse EEG headset, and for analysing the recordings:

- **`stimulus_app/`**: a Kivy app that shows emotional images, logs their timing, and pauses if the EEG stream drops.
- **`analysis/`**: an MNE-based script that finds each image onset from a photodiode signal, then plots and exports ERP averages.
- **`example_data/`**: a simulated recording with its log, so you can try the analysis without a headset.
- **`tests/`**: checks of the analysis and the EEG simulator.

I built this during my internship for the MSc Neurosciences at VU Amsterdam, supervised by Dr. Markus Junghöfer.

## Setup

```
git clone https://github.com/mtrajdos/erpmuse.git
cd erpmuse
python -m venv venv
venv\Scripts\python -m pip install -r stimulus_app/requirements.txt -r analysis/requirements.txt
```

On macOS/Linux, use `venv/bin/python` instead of `venv\Scripts\python` here and below. Tested with Python 3.13 on Windows.

## Run the analysis

```
venv\Scripts\python analysis/muse_trial_analysis.py
```

1. Select `example_data/simulated_recording.csv`. The log in the same folder is loaded automatically.
2. Browse the trials with the left and right arrow keys.
3. Click **Show Averages** to see the ERP for each image category.

The example responses are invented to demonstrate the analysis, and are not experimental results.

**Timing:** trials are aligned only to the onsets detected in the photodiode signal, because they show when each image actually appeared. The log supplies the image category of each trial, in order.

**Your own recordings:** keep each recording in its own folder with its log. Results are saved in that folder: trials as EDF, onset times as CSV, and averages as CSV if you export them.

## Run the experiment

```
venv\Scripts\python stimulus_app/main.py --simulate
```

`--simulate` replaces the headset with artificial EEG in the format of the [Mind Monitor](https://mind-monitor.com/FAQ.php#oscspec) app. Click once to start, and double-click or press Esc to quit.

- **Trials:** each image is shown for 600 ms, followed by a random 1–3 s gap.
- **Onset marker:** a white square appears in the bottom-right corner with each image, for the photodiode.
- **EEG connection:** the app listens for OSC messages on `/muse/eeg` (UDP `127.0.0.1:5000`), and pauses if none arrive for 200 ms.
- **Output:** image timing and pauses are saved in `logs/`. The EEG itself is recorded separately.

**With a real Muse:** run the app and Mind Monitor on the same Android device, and set Mind Monitor's OSC target to `127.0.0.1`, port `5000`. `stimulus_app/buildozer.spec` contains the Android build settings.

## Original images and Android app

The images in this repository are placeholders. The study used images from the International Affective Picture System (IAPS), which may not be shared publicly, and the original Android app (APK) contains them.

I can share the APK on request with researchers who have their own permission to use IAPS. To ask, contact me through [my GitHub profile](https://github.com/mtrajdos).

To use your own images, put 1024x768 px `.jpg` files in `stimulus_app/erpmuse/stimuli/`, with at least one per category, named like `highneg_01.jpg`. The categories are `highneg`, `lowneg`, `neutral`, `lowpos` and `highpos`.

## Run the tests

```
venv\Scripts\python -m pip install pytest
venv\Scripts\python -m pytest tests
```

## License

The code is available under the [MIT License](LICENSE). It does not cover the IAPS images, which are not included.
