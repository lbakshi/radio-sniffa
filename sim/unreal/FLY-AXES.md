# FlyWire flight axes and pheromone candidates

## Sensory candidates

| Role | Fly circuit | Experimental evidence |
| --- | --- | --- |
| Follow a deposited trail | 9-tricosene → Or7a → DL5 | Food odor induces males to deposit this cue. Eliminating Or7a signaling eliminated aggregation on the deposited cue in the assay. [Lin et al.](https://elifesciences.org/articles/08688) |
| Approach an airborne source | (Z)-4-undecenal → Or69aB → D glomerulus | Wind-tunnel experiments found upwind flight attraction. [Borrero-Echeverry et al.](https://doi.org/10.1016/j.jinsphys.2022.104355) |
| Avoid a stress cue | CO₂ in fly stress odor → Gr21a/Gr63a → V | Activation of the sensory population drove avoidance in the assay. The V glomerulus has multiple output pathways and context matters. [Suh et al.](https://www.nature.com/articles/nature02980), [Bräcker et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC4197017/) |
| Suppress courtship at close range | (Z)-7-tricosene → Gr32a | A contact pheromone that suppresses male courtship and can promote aggression. Its demonstrated role is a poor match for long-range flight avoidance. [Wang et al.](https://pubmed.ncbi.nlm.nih.gov/21516101/) |
| Investigate context-dependent social responses | cVA → Or67d, with Or65a implicated after chronic exposure | Acute and chronic exposure can have different effects on aggression. This is a social-context probe, with no default turn-away interpretation. [Wang and Anderson](https://www.nature.com/articles/nature08678), [Liu et al.](https://www.nature.com/articles/nn.2836) |

DL5 and V are the experimental radio inputs in Unreal. The antenna analogy is a pair of simulated receivers 70 cm apart. Each side contributes the synthetic target’s strength to the corresponding DL5 projection neuron. Every captured BLE ID with replay coverage at that receiver contributes its interpolated strength to the corresponding V projection neuron. The stress channel adds normalized contributions and compresses the sum as it grows. The target has a separate synthetic identity, so its RSSI never enters either V channel. The map uses the FAFB v783 cell-type and anatomical-side annotations. RSSI conversion and those assignments are engineering choices. The model uses unsigned synapse counts, so it supplies no behavioral sign for either input.

## Flight output

The model reads two pools of DNg02 descending neurons. In flight experiments, DNg02 activation modulated wingbeat amplitude. Bilateral activity and left–right asymmetry give two useful quantities for an actuator interface. [Namiki et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC9206711/)

Unreal maps changes from the opening sample to point-mass motion. The sum of left and right activity maps to up/down velocity, and the right-minus-left difference maps to lateral velocity. These are simulator axis assignments. Collision uses the scanned LiDAR mesh. Manual keys override movement while held. The controller evaluates the live simulated RF inputs every 0.2 seconds, with no waypoints, trained readout, or flight planner.

The graph export traces anatomical paths backward from DNg02 to the four input neurons and stores the normalized synapse-count readout. This is a linear activity model using a subset of connections. It leaves cell dynamics, inhibitory signs, flight stabilization and wing physics outside the experiment. The source and threat paths also have no demonstrated approach or avoidance behavior in this model. The fan-shaped body’s hΔC pathway is a candidate for incorporating directional information in a separate experiment. [Currier et al.](https://www.nature.com/articles/s41467-022-32247-7)

From the Unreal project directory, run:

```sh
./RunRoom.sh --fly-axes \
  --mesh ../Exports/scan-1237/RoomCameraCutaway.roommesh \
  --lidar-collision ../Exports/scan-1237/LidarCollision.roommesh \
  ../Exports/scan-1237/Signals.json
```

## Gaussian room replay

The Gaussian replay shows the recorded Unreal simulation over a camera-colored cutaway built from the existing LiDAR scan. The Gaussian centers and orientations come from LiDAR surfaces. Their RGB values come from the posed phone photos. The PLY contains the full room in the original ARKit meter frame. In Unreal, the coordinate conversion is `(x, z, y) × 100`. The replay omits the top of the visual cloud to expose the motion. Unreal uses the separate full LiDAR mesh for collision. The Gaussian renderer runs offline and produces the video from `ROOM_SCENT_FRAME` samples logged by `-RoomVisionTest`.

The replay shows accumulated displacement and marks samples where a LiDAR collision blocks the commanded motion. The two activity axes can keep requesting movement into a surface after the collision sweep stops the body.

Run `python3 render_splat_flight.py FULL_CAMERA_COLORED_ROOMMESH UNREAL_LOG OUTPUT.mp4` with NumPy, SciPy, Pillow and ffmpeg installed to regenerate the video and full-room PLY.

## Regenerate the bundled data

Download `connections.csv.gz`, `classification.csv.gz`, and `consolidated_cell_types.csv.gz` for FAFB v783 from [FlyWire Codex](https://codex.flywire.ai/?dataset=fafb). Keep them together in a local directory. From the repo root:

```sh
python sim/unreal/export_fly_axes.py /path/to/v783 ios/RoomScent/FlyAxes.json
python tools/export-connectome-panel.py /path/to/v783 ios/RoomScent/FlyAxes.json ios/RoomScent/ConnectomeView.json
cp ios/RoomScent/FlyAxes.json sim/unreal/Samples/FlyAxes.json
```

The bundled artifacts summarize public FlyWire data. Their paths and normalized weights are derived for this prototype. The desktop extractors and their input table provenance are under `experiments/flywire/`.
