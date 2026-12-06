# Radio Sniffa

Radio Sniffa turns a Seeed BLE beacon into an experimental scent target. A LiDAR iPhone pairs radio readings with its motion, displays estimated emitters in AR, and uses a reduced FlyWire flight-circuit readout to suggest a heading. The repo also includes the desktop survey experiments and the Unreal replay.

## Quick start

1. Flash the Seeed using the steps below.
2. On a Mac with Xcode, open `ios/RoomScent.xcodeproj`. Select the **RoomScent** target, enable **Automatically manage signing**, choose your Apple development team, and set a unique bundle identifier. Select a physical LiDAR iPhone, such as an iPhone 13 Pro Max, and run. Enable Developer Mode if the phone prompts for it.
3. Grant Camera and Bluetooth permissions. Power the Seeed and wait for **Seeed identified**. Tap **Build world**, then walk an arc around the stationary beacon. Translating the phone through several positions gives the estimator more information than rotating in place.
4. The blue flag shows the current accepted position, red pins show other fitted BLE sources, and the chevron shows the suggested direction. **Camera** hides the displayed feed for filming, while AR and recording continue during a scan. **Stop world build** saves the survey.

The stock beacon and iPhone workflow run locally and require no API keys. A simulator can compile the app. Room capture requires a physical LiDAR device.

## Set up the Seeed Studio XIAO ESP32-S3

### Hardware

Use a **Seeed Studio XIAO ESP32-S3** or **XIAO ESP32-S3 Sense**, the board's antenna, and a USB-C **data** cable. Attach the antenna as shown in [Seeed's board guide](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/). The Sense camera is unused. Flashing replaces the board's existing sketch. Once flashed, a power bank or USB charger can power the beacon untethered.

### Flash with Arduino CLI

Install [Arduino CLI](https://arduino.github.io/arduino-cli/latest/installation/), then run from the clone:

```sh
./tools/seeed setup
arduino-cli board list
./tools/seeed flash /dev/cu.usbmodemXXXX
```

Replace the example port with your own. Linux commonly uses `/dev/ttyACM0` and Windows uses a `COM` port. The helper pins Espressif's **esp32 3.3.10** core and targets `esp32:esp32:XIAO_ESP32S3`. `./tools/seeed compile` checks the sketch without writing to hardware.

### Flash with Arduino IDE

In Preferences, add the Espressif board index:

```text
https://espressif.github.io/arduino-esp32/package_esp32_index.json
```

In Boards Manager, install **esp32 by Espressif Systems**, version **3.3.10**. Select **XIAO_ESP32S3** and the device port. Open `firmware/SeeedBeacon/SeeedBeacon.ino` and click **Upload**.

If no port appears, try a known data cable, then hold **BOOT** while plugging the board in. Recheck the port, flash, and press **RESET** afterward. Flashed firmware may enumerate on a different port.

### Verify the beacon

The sketch sends non-connectable BLE advertisements roughly every 100 ms with service UUID `7B6864FA-8ED7-4D7B-A2F3-A729EAC0293A`. Keep that UUID in sync with `seeedService` in the iPhone app if you change it. The expected end-to-end check is **Seeed identified** in the app. You can also inspect advertisements with a BLE scanner. No Bluetooth Settings pairing, Wi-Fi configuration, or serial connection to the phone is needed.

If the app misses the beacon, confirm power and Bluetooth permission, check the antenna, put the board closer, reset it, and tap **Find Seeed**. Long-press the Seeed status for a 10-second reception check.

The optional [desktop scanner](experiments/scanner_async/scanner_async.ino) is a separate sketch. Use another board if you want it and the friendly beacon running simultaneously.

## Reproduce the software

| Directory | Purpose |
| --- | --- |
| `ios/` | iPhone app, source, and bundled FlyWire model |
| `firmware/SeeedBeacon/` | Plug-and-play BLE beacon sketch |
| `experiments/` | Desktop survey tools, browser demos, and experimental controllers |
| `sim/unreal/` | Unreal project, synthetic room fixture, import/export and replay scripts |
| `docs/` | Runtime notes and circuit background |

### Desktop demo and simulation

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python experiments/server.py
```

Open **http://127.0.0.1:8766** for the synthetic browser demo. The local servers bind to loopback. See the [experiment index](experiments/README.md) for other entry points and experiment-specific dependencies. Some historical analyses need their original input captures, FlyWire tables or separate physics libraries.

### Unreal

Install Unreal Engine 5.8 and the required Xcode toolchain. On macOS, run:

```sh
cd sim/unreal
UNREAL_ENGINE_ROOT="/path/to/UE_5.8" ./RunRoom.sh
```

The launcher defaults to the bundled synthetic room. Pass your own exported `Signals.json` to load a capture. [Unreal replay and reconstruction](sim/unreal/README.md) covers the extra mesh, visual and walkthrough inputs. World Labs is optional and uses your own API credentials. Its scripts can upload selected capture images when explicitly run.

### Build checks

```sh
xcodebuild -project ios/RoomScent.xcodeproj -scheme RoomScent \
  -destination 'generic/platform=iOS' CODE_SIGNING_ALLOWED=NO build
./tools/seeed compile
python -m compileall -q experiments sim/unreal
```

Verified build targets include the Seeed beacon with ESP32 core 3.3.10, the unsigned iPhone app with Xcode 27.2, and the Unreal Engine 5.8 Mac editor target. The browser experiment tests cover graph inference, sampling, and synthetic demo replay.

## Data and scope

The packaged room fixture is synthetic. Real room captures, device IDs, raw survey logs, and generated videos remain local. Camera frames may contain people and private spaces. Share a scan only if you intend to share that data.

The [FlyWire FAFB v783 dataset](https://zenodo.org/records/10676866) underlies the bundled graph and weights. See [model provenance and regeneration](sim/unreal/FLY-AXES.md) and [FlyWire Codex](https://codex.flywire.ai/faq?dataset=fafb). Radio Sniffa assigns the Seeed to DL5 and background BLE to V as experiment inputs. The DNg02-derived output is a weighted prototype readout. RSSI gives approximate locations and may be distorted by people, obstructions, and multipath.

To run the optional desktop scanner, flash `experiments/scanner_async` with the same Arduino board target. Then start the local USB bridge on macOS or Linux:

```sh
arduino-cli compile --upload --port /dev/cu.usbmodemXXXX \
  --fqbn esp32:esp32:XIAO_ESP32S3 experiments/scanner_async
SEEED_SERIAL_PORT=/dev/cu.usbmodemXXXX python3 experiments/monitor.py
```

The scanner grid is at **http://127.0.0.1:8765/**. Reflash the friendly beacon sketch when you want to use that board as the iPhone's target again.
