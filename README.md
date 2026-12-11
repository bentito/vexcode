# VEX IQ (2nd Gen) Python Toolkit & 4th-Grade PI Control Lesson

Python tooling, telemetry diagnostics, and a closed-loop **Feedforward + PI** proportional approach controller for a **VEX IQ (2nd Gen) Brain** over USB on macOS — paired with an interactive 4th-grade classroom lesson explaining how PI control beats friction.

## Interactive 4th-Grade PI Control Lesson

- **Live Web App (GitHub Pages):** https://bentito.github.io/vexcode/
- **Local / Repo File:** [`docs/index.html`](docs/index.html) (completely self-contained HTML/CSS/JS — works offline)

Includes:
1. **Robot Stop-Line Lab:** Plain-English **P (Proportional)** & **I (Integral)** cards, an interactive 7-term **Jargon Decoder** (`PI Control`, `Gap (Error)`, `RPM`, `Friction`, `Overshoot & Windup`, `Closed-Loop`, `Telemetry`), and a live simulator comparing `On / Off`, `P Only (Proportional)`, `P + I (Smooth Team)`, and `Too Much I (Windup!)` with **Hold: Sticky Finger Drag** and `Normal` / `Heavy` / `Slippery` / `Light` presets matching [`src/approach.py`](src/approach.py).
2. **Real Robot Data:** Before/after telemetry charts comparing Open-Loop P Only vs. Closed-Loop P + I captured over USB from the Port 1 Smart Motor and Port 8 Distance Sensor.
3. **50-Minute Lesson Plan + Exit Ticket:** Printable Vocabulary Cheat Sheet, teacher pacing guide, classroom unplugged activity, click-to-reveal predictions, interactive Gap calculator, and print view.
4. **4th-Grade Quiz & Missions:** 6 multiple-choice questions (testing P, I, Gap math, friction, and windup) and 3 simulator missions.
5. **Kid-Friendly Glossary (36 Terms):** Searchable, categorized A–Z guide explaining robotics, physics, units (`cm`, `mm`, `RPM`, `degrees`, `%`), and VEX IQ hardware terms with pronunciation hints and analogies.

## Bench Wiring

| Brain Port | Device | Role |
|---|---|---|
| **Port 1** | VEX IQ Smart Motor + omni-wheel | Free-spinning bench drive wheel (`src/approach.py`, `src/wheel_test.py`) |
| **Port 8** | VEX IQ Distance Sensor (Gen 2) | Target distance measurement (`120 mm` stop margin, `132 mm` resume hysteresis) |
| **Ports 7–10** | Optical, Distance, Bumper, TouchLED | Probed by `src/sensors.py` |

## Quickstart (macOS)

1. Download VEX's official `vexcom` CLI and IQ2 Python SDK into the gitignored `.vex/` folder:
   ```bash
   ./vex setup
   ```
2. Plug in and power on your VEX IQ (2nd Gen) Brain via USB-C, then verify detection:
   ```bash
   ./vex status
   ```
3. (Once on a fresh Brain) Flash the Python VM if needed:
   ```bash
   ./vex vm
   ```
4. Upload, run, and capture live USB telemetry from the PI approach controller:
   ```bash
   ./vex run src/approach.py --slot 3
   ./vex monitor --seconds 10
   ```

## CLI Commands (`./vex`)

| Command | Description |
|---|---|
| `./vex setup [--force]` | Download VEX `vexcom` (1.0.2.2) and IQ2 Python SDK (1.0.0.21) into `.vex/` |
| `./vex status` | Detect USB Brain serial ports, VEXos/VM versions, battery, Smart Ports, and slots |
| `./vex run [file] --slot N` | Upload a Python script to slot `1–8` (default: `src/approach.py`) and start it |
| `./vex upload [file] --slot N` | Upload a Python script to slot `1–8` without auto-starting |
| `./vex monitor [--seconds N]` | Stream live User Port telemetry, log CSV to `logs/`, and print a summary digest |
| `./vex console [--timeout N]` | Stream raw `print()` output from the Brain User Port |
| `./vex stop` | Stop the currently running program |
| `./vex vm` | Flash `python_vm.bin` onto the Brain |

## Programs (`src/`)

- [`src/approach.py`](src/approach.py) — Closed-loop Feedforward + PI velocity/approach controller on Port 1 + Port 8 with conditional anti-windup, `Normal` / `Heavy` / `Slippery` / `Light` physics presets (cycle via Brain Left/Right buttons), LCD HUD, and 20-column CSV telemetry (`[TEL]`).
- [`src/sensors.py`](src/sensors.py) — Auto-detects connected Smart Port sensors across Ports 7–10 (`Optical`, `Distance`, `Bumper`, `TouchLED`) and prints live interactive readouts.
- [`src/wheel_test.py`](src/wheel_test.py) — Spins the Port 1 wheel 360° forward and back to `0°` with Brain screen output.
- [`src/motor_diag.py`](src/motor_diag.py) — Diagnostic motor test probing torque/velocity/spin behavior across VEXos 1.0.6.0.
