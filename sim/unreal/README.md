# Room Scent in Unreal

Open the simulated room on this Mac with Unreal Engine 5.8. From this directory, run:

```sh
./RunRoom.sh
```

That builds and opens the included synthetic example. To open an iPhone scan, share **Room and signal data JSON** from the app’s preview to the Mac, then run:

```sh
./RunRoom.sh "/path/to/Signals.json"
```

Click the game window to capture the mouse. Use **WASD** to fly horizontally, **Q/E** to descend or climb, and the **mouse** to look around. Walls, the floor, and recognized furniture block a 30 cm diameter drone body. This pawn uses direct motion for inspection and has no flight dynamics yet.

## Replay the iPhone walk

```sh
./RunRoom.sh --walkthrough ../Exports/scan-1337/Walkthrough.json \
  --mesh ../Exports/scan-1337/RoomCameraColor.roommesh \
  --lidar-collision ../Exports/scan-1337/LidarCollision.roommesh \
  ../Exports/scan-1337/Signals.json
```

Unreal follows the recorded iPhone positions at 5× speed. The playback removes camera roll and limits steep tilt for viewing. The counters and orange horizontal BLE positions use the provisional estimates saved during the scan, with a fixed display height for the markers. The scene uses the camera-colored LiDAR mesh.

The game reads the room geometry and radio observations from the same export. It reconstructs walls, floor, and furniture as collision boxes and converts the scan from ARKit meters to Unreal centimeters. The room’s USDZ export can also be opened through Unreal’s USD Stage for visual inspection. The running simulation builds its own geometry from the JSON.

Open **Open Unreal Layers.command** in the `scan-1337` folder to explore Carbon pillars, LiDAR and Gaussian splats. Press **Esc** for the menu and cursor, or **1 / 2 / 3** to switch layers while walking. Type any captured BLE ID in the menu and apply it to change the friendly target. In Carbon mode all other IDs receive a fixed-radius 0.45 m pillar. An ID without a fitted origin uses the strongest recorded receiver location as a proxy. BLE 25 starts selected and has one observation. Its mint radius contracts and fades in repeated visual pulses. LiDAR provides collision in all three layers. The Gaussian layer renders a camera-colored, LiDAR-seeded point cloud with depth-sorted Gaussian footprints.

Markers show estimated horizontal BLE source positions. Their floor rings show the range of locations compatible with the phone’s approximate signal fit. Neither the marker height nor the fit radius is a measured position error. The display estimates signal strength from readings within 1.25 m of the pawn’s 3D position, so areas and heights you did not survey usually report no coverage. An autonomous controller can use `ARoomSurveyMode::SampleRadio` to query that same model.

The scan is a simplified rectangular reconstruction. Walls are solid boxes across their captured extent, including openings. Door and window cutouts, ceiling collision, RF reflection and wall attenuation are outside this prototype. Use it as a single-room simulator with fixed radio sources.

## Visual pilot

Run `./RunRoom.sh --vision "/path/to/Signals.json"` to start the autonomous depth pilot. It samples forward-facing depth rays in left, center and right sectors. It slows as the center closes and turns toward the clearer side. Altitude is fixed and Unreal sweeps the drone body for collision. The pilot does not use radio observations, target coordinates, rendered RGB frames, or a neural model.

The cabin view displays the depth estimates in meters. Use the default launch command to fly manually. See [fly vision circuits](../../docs/FLY-VISION-CIRCUITS.md) for the evidence and the proposed camera-only neural reflex.

A 14-second headless run traveled 13.99 m with zero blocking contacts from the recorded scan start. A matched-duration run in the included synthetic room traveled 12.14 m with zero blocking contacts. These are single-start checks of autonomous movement and turning. Route completion and staying within a room boundary were outside the check.

Run `./RunRoom.sh --bluetooth-pins "/path/to/Signals.json"` to fly the same depth-controlled run with cyan Bluetooth position estimates overlaid. Each point is a fitted horizontal position placed at a common display height. Radio stays out of the steering loop.

## Follow a recorded BLE signal

Run `./RunRoom.sh --scent 90 "/path/to/Signals.json"` to follow one session-local signal. The pilot samples an interpolation of that signal from survey readings within 1.25 m of its current position, every 0.2 simulated seconds. Recent strengths and relative motion drive the heading estimate. A sweeping search resumes when readings are missing or a slope is weak. Forward depth steers around obstacles and altitude is fixed. The target is a signal ID, and the fitted source dots are hidden. Neither a source coordinate nor the operator's route is given to the controller.

## Inspect moving BLE input channels

```sh
./RunRoom.sh --moving-ble \
  --mesh ../Exports/scan-1237/RoomCameraCutaway.roommesh \
  --lidar-collision ../Exports/scan-1237/LidarCollision.roommesh \
  ../Exports/scan-1237/Signals.json
```

Unreal places a synthetic moving target on a collision-checked segment and puts fixed comparison emitters beside it. Green marks the target, red marks the comparison emitters, and cyan marks the manually controlled receiver. At 5 Hz the view samples each emitter into a separate RSSI channel. Target and aversive are experiment labels. The signal monitor has no control connection to the pawn. Use WASD and Q/E to move the receiver.

The cutaway uses colors from the phone’s camera frames and leaves captured gaps visible. The separate full LiDAR mesh handles collision.

The input mapping uses the existing FlyWire input convention. A beacon occupies one fixed radio-strength slot and one presence slot among the 54 olfactory projection-neuron inputs. The assignment to specific neurons is experimental. When recording Unreal with `-RoomVisionTest`, run `python3 map_ble_inputs.py /path/to/engine.log /path/to/pn-inputs.json` to export the normalized values and their FlyWire neuron IDs. The export stops at the input layer.

For activity-controlled vertical and lateral movement, use `--fly-axes` in place of `--moving-ble`. See [flight axes and pheromone candidates](FLY-AXES.md) for the mapped neuron types and the limits of the experiment.

## Replay people from a visual scan

Install NumPy and Pillow in your Python environment and use the depth and person masks from a new automatic capture:

```sh
python3 project_people.py "/path/to/RoomSurfaces.json" "/path/to/People.json"
./RunRoom.sh --people "/path/to/People.json" "/path/to/Signals.json"
```

Both phone exports must come from the same scan. The converter uses the camera pose and calibrated image coordinates to project masked pixels at their measured depths into the scan frame. Missing depth, low confidence and empty masks leave gaps in the replay. Unreal draws the people as a separate moving layer of colored points. It plays the sampled frames without interpolating them. The dense mesh export is a separate asset. The room renderer still uses the existing room geometry and materials.

In the first recorded BLE 90 comparison, both 14-second runs started at a field value of −78.8 dBm and completed with zero blocking contacts. The pilot using spatial readings traveled 8.89 m, reached a best interpolated value of −75.0 dBm, then ended outside usable sample coverage. The frozen-input pilot traveled 8.01 m, reached −77.0 dBm in the evaluation field, and ended at −85.8 dBm. This single pair shows different steering and a brief improvement in intensity. It leaves repeatability and arrival at a physical transmitter unresolved.

## Open the camera-colored rebuild

The exports directory contains a camera-colored LiDAR mesh in GLB format for other viewers and a companion mesh for this Unreal simulator. Run from this directory:

```sh
./RunRoom.sh --mesh ../Exports/RebuiltRoom.roommesh --people ../Exports/People.json ../Exports/scan-1205/Signals.json
```

Use the latest scan's three matched files together. The rebuilt mesh preserves its captured heights and colors and replaces the simplified room's visual boxes. The RoomPlan boxes still handle collision, while the BLE readings and sampled people remain registered to the same capture. Dark gray surfaces have no accepted camera color, and unscanned surfaces may have holes. The people layer is a replay of colored depth points with gaps where detection or LiDAR failed.
