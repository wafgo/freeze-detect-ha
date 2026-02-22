# freeze-detect-ha

Detects if an Android tablet running [Fully Kiosk Browser](https://www.fully-kiosk.com/) is frozen, and automatically restarts the app via ADB.

It works by periodically taking a screenshot via ADB, cropping the clock region, and comparing its hash to the previous one. If the hash doesn't change for a configurable number of runs, the app is force-stopped and relaunched.

## Requirements

- Python 3
- ADB installed and in `$PATH`
- ADB connection to the tablet (USB or TCP/IP)

## Installation

```bash
# Clone the repo
git clone https://github.com/wafgo/freeze-detect-ha.git
cd freeze-detect-ha

# Create a virtualenv and install dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python detect_freeze.py [--device IP:PORT] [--interval SECONDS] [--max-frozen N] [--image PATH]
```

| Option | Default | Description |
|---|---|---|
| `--device` | *(auto)* | ADB device identifier (e.g. `192.168.1.100:5555`) |
| `--interval` | `10` | Seconds between screenshots |
| `--max-frozen` | `3` | Consecutive unchanged hashes before restart |
| `--image` | `/tmp/tablet.png` | Path to save the screenshot |

## Running as a systemd user service

A ready-to-use unit file is included: [`detect-freeze.service`](detect-freeze.service)

1. Edit the file and replace `YOUR_USER` and `YOUR_DEVICE_IP` with your actual values.

2. Install and start the service:

```bash
mkdir -p ~/.config/systemd/user/
cp detect-freeze.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now detect-freeze.service
```

3. Check status and logs:

```bash
systemctl --user status detect-freeze.service
journalctl --user -u detect-freeze.service -f
```

Freeze events are additionally logged to `/tmp/freeze_detected.txt`.
