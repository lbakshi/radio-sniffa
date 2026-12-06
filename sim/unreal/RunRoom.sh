#!/bin/bash
set -euo pipefail

project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
engine_dir="${UNREAL_ENGINE_ROOT:-/Users/Shared/Epic Games/UE_5.8}"
editor="$engine_dir/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
builder="$engine_dir/Engine/Build/BatchFiles/Mac/Build.sh"
project="$project_dir/RoomScentSim.uproject"

pilot_args=()
while [[ ${1:-} == --* ]]; do
    case "$1" in
        --vision) pilot_args+=(-RoomVision); shift ;;
        --bluetooth-pins) pilot_args+=(-RoomVision -RoomBluetoothPins); shift ;;
        --moving-ble) pilot_args+=(-RoomMovingBLE -RoomMovingBLEOverview); shift ;;
        --fly-axes) pilot_args+=(-RoomMovingBLE -RoomMovingBLEOverview -RoomFlyAxes); shift ;;
        --layers)
            if [[ ! -f ${2:-} ]]; then
                printf 'Supply a .roomgauss file with --layers.\n' >&2
                exit 2
            fi
            gaussians="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
            pilot_args+=("-RoomLayers=$gaussians")
            shift 2 ;;
        --walkthrough)
            if [[ ! -f ${2:-} ]]; then
                printf 'Supply a Walkthrough.json file with --walkthrough.\n' >&2
                exit 2
            fi
            walkthrough="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
            pilot_args+=("-RoomWalkthrough=$walkthrough")
            shift 2 ;;
        --scent)
            if [[ ! ${2:-} =~ ^[1-9][0-9]*$ ]]; then
                printf 'Supply a numeric BLE signal with --scent.\n' >&2
                exit 2
            fi
            pilot_args+=("-RoomScentSignal=$2")
            shift 2 ;;
        --lidar-collision)
            if [[ ! -f ${2:-} ]]; then
                printf 'Supply a measured .roommesh file with --lidar-collision.\n' >&2
                exit 2
            fi
            collision="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
            pilot_args+=("-RoomLidarCollision=$collision")
            shift 2 ;;
        --mesh)
            if [[ ! -f ${2:-} ]]; then
                printf 'Supply a .roommesh file with --mesh.\n' >&2
                exit 2
            fi
            mesh="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
            pilot_args+=("-RoomRebuiltMesh=$mesh")
            shift 2 ;;
        --people)
            if [[ ! -f ${2:-} ]]; then
                printf 'Supply a projected people JSON file with --people.\n' >&2
                exit 2
            fi
            people="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
            pilot_args+=("-RoomPeople=$people")
            shift 2 ;;
        *) printf 'Unknown option: %s\n' "$1" >&2; exit 2 ;;
    esac
done
if [[ $# -gt 1 ]]; then
    printf 'Usage: %s [--layers Room.roomgauss|--vision|--bluetooth-pins|--scent ID|--moving-ble|--fly-axes|--walkthrough Walkthrough.json] [--mesh RebuiltRoom.roommesh] [--lidar-collision LidarCollision.roommesh] [--people People.json] [Signals.json]\n' "$0" >&2
    exit 2
fi
scan="${1:-$project_dir/Samples/Signals.json}"
if [[ ! -f "$scan" ]]; then
    printf 'Scan not found: %s\n' "$scan" >&2
    exit 2
fi
scan="$(cd "$(dirname "$scan")" && pwd)/$(basename "$scan")"

if [[ ! -x "$editor" || ! -x "$builder" ]]; then
    printf 'Set UNREAL_ENGINE_ROOT to your Unreal Engine installation directory.\n' >&2
    exit 2
fi

"$builder" RoomScentSimEditor Mac Development "-Project=$project" -WaitMutex -NoUBA -NoHotReloadFromIDE
exec "$editor" "$project" /Engine/Maps/Entry -game "-RoomScan=$scan" -windowed -ResX=1280 -ResY=800 "${pilot_args[@]}"
