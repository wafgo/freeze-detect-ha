#!/usr/bin/env python3
"""Freeze detector: compares xxhash of the clock region between consecutive screenshots."""

import subprocess
import xxhash
import time
import argparse
import os
import numpy as np
from PIL import Image

SCREENSHOT_PATH = "/tmp/tablet.png"
TIME_BOX = (385, 57, 480, 91)   # clock region in the screenshot
INTERVAL = 10                    # seconds between captures
MAX_FROZEN_RUNS = 3              # restart app after this many unchanged hashes
FULLY_PACKAGE = "de.ozerov.fully"
RESTART_WAIT = 20                # seconds to wait after restarting the app


def get_foreground_package(device=None):
    cmd = ['adb']
    if device:
        cmd += ['-s', device]
    cmd += ['shell', 'dumpsys', 'activity', 'activities']
    result = subprocess.run(cmd, capture_output=True, text=True)
    for line in result.stdout.splitlines():
        if 'mResumedActivity' in line:
            try:
                return line.split()[3].split('/')[0]
            except IndexError:
                pass
    return None


def grab_screenshot(save_path=SCREENSHOT_PATH, device=None):
    cmd = ['adb']
    if device:
        cmd += ['-s', device]
    cmd += ['exec-out', 'screencap', '-p']
    tmp = save_path + ".tmp"
    with open(tmp, 'wb') as f:
        subprocess.run(cmd, stdout=f, check=True)
    os.replace(tmp, save_path)


def crop_hash(image_path):
    img = Image.open(image_path)
    crop = img.crop(TIME_BOX)
    data = np.array(crop).tobytes()
    return xxhash.xxh64(data).hexdigest()


def restart_app(device=None):
    cmds = [
        ['adb'] + (['-s', device] if device else []) + ['shell', 'am', 'force-stop', FULLY_PACKAGE],
        ['adb'] + (['-s', device] if device else []) + ['shell', 'monkey', '-p', FULLY_PACKAGE,
                                                         '-c', 'android.intent.category.LAUNCHER', '1'],
    ]
    for cmd in cmds:
        subprocess.run(cmd)


def main():
    parser = argparse.ArgumentParser(description="Detect if the Android tablet is frozen.")
    parser.add_argument('--device', default=None, help='ADB device (IP:port or serial)')
    parser.add_argument('--interval', type=int, default=INTERVAL, help='interval in seconds')
    parser.add_argument('--max-frozen', type=int, default=MAX_FROZEN_RUNS,
                        help='number of unchanged hashes before restart')
    parser.add_argument('--image', default=SCREENSHOT_PATH, help='path for screenshot')
    args = parser.parse_args()

    print(f"Starting freeze detector (interval: {args.interval}s, max frozen runs: {args.max_frozen})")
    last_hash = None
    frozen_count = 0

    while True:
        # check that Fully Kiosk Browser is in the foreground
        fg = get_foreground_package(device=args.device)
        if fg != FULLY_PACKAGE:
            print(f"[WAIT] foreground app is '{fg}', waiting for {FULLY_PACKAGE} ...")
            last_hash = None
            frozen_count = 0
            time.sleep(args.interval)
            continue

        try:
            grab_screenshot(save_path=args.image, device=args.device)
            current_hash = crop_hash(args.image)
        except Exception as e:
            print(f"[ERROR] {e}")
            time.sleep(args.interval)
            continue

        if last_hash is None:
            print(f"[START] hash: {current_hash}")
            frozen_count = 0
        elif current_hash == last_hash:
            frozen_count += 1
            print(f"[FREEZE] hash unchanged ({frozen_count}/{args.max_frozen}): {current_hash}")
            if frozen_count >= args.max_frozen:
                print(f"[RESTART] restarting {FULLY_PACKAGE} ...")
                # write to file when freeze happened
                with open("/tmp/freeze_detected.txt", "a") as f:
                    f.write(f"{time.ctime()}: freeze detected with hash {current_hash}\n")
                restart_app(device=args.device)
                frozen_count = 0
                last_hash = None
                print(f"[RESTART] waiting {RESTART_WAIT}s ...")
                time.sleep(RESTART_WAIT)
                continue
        else:
            print(f"[OK] hash changed: {current_hash}")
            frozen_count = 0

        last_hash = current_hash
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
