# erpmuse

A Kivy app that runs an event-related potential (ERP) experiment with a Muse EEG headset. It shows emotional images in random order, logs the timing of each one, and pauses automatically if the EEG stream drops.

## Try it without a headset

`--simulate` streams artificial EEG in the same format as the [Mind Monitor](https://mind-monitor.com/FAQ.php#oscspec) app.

```
git clone https://github.com/mtrajdos/erpmuse-sourceCodeDemo.git
cd erpmuse-sourceCodeDemo
python -m venv venv
```

Windows:

```
venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python main.py --simulate
```

macOS/Linux:

```
venv/bin/python -m pip install -r requirements.txt
venv/bin/python main.py --simulate
```

Click once to start. Double-click or press Esc to quit. Tested with Python 3.13 on Windows.

## How it works

- **Trials:** each image is shown for 600 ms, followed by a random 1–3 s gap.
- **Onset marker:** a white square in the bottom-right corner appears with each image, so a photodiode can check the display timing.
- **EEG connection:** the app listens for OSC messages on `/muse/eeg` (UDP `127.0.0.1:5000`). If none arrive for 200 ms, it pauses until the stream returns.
- **Output:** image onsets, offsets and pauses are saved with POSIX timestamps in `logs/`. The EEG itself is not saved by this app.

## Use a real Muse

Run the app and Mind Monitor on the same Android device, and set Mind Monitor's OSC stream target to `127.0.0.1`, port `5000`. `buildozer.spec` contains the Android build settings. Then start the app without `--simulate`.

## Images

The included images are placeholders; contact me for the original stimuli. To use your own, put 1024x768 px `.jpg` files in `erpmuse/stimuli/`, with at least one per category:

`highneg_01.jpg`, `lowneg_01.jpg`, `neutral_01.jpg`, `lowpos_01.jpg`, `highpos_01.jpg`
