"""Test a moving synthetic BLE target and aversive sources, with a FlyWire sensory ablation."""
from pathlib import Path
import heapq
import json
import math
import sys
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw
from scipy import sparse
from scipy.ndimage import gaussian_filter

STEP = .25
DT = .2
W, H = 41, 33
X, Y = np.indices((W, H))
GRID = np.stack((X, Y), axis=-1)
WALL = np.zeros((W, H), dtype=bool)
WALL[[0, -1], :] = True
WALL[:, [0, -1]] = True
WALL[19, 6:22] = True
WALL[26:34, 13:17] = True
WALL[8:14, 21:25] = True
FREE = ~WALL
NEIGHBORS = ((-1, 0), (1, 0), (0, -1), (0, 1))
BAD = np.array([[22, 24], [9, 11]])
PATH = np.array([[31, 24], [36, 26], [36, 6], [28, 6], [25, 9], [25, 21], [28, 24], [31, 24]], float)


def dbm(distance):
    return -45 - 19 * np.log10(np.maximum(0.35, distance))


def location(t):
    index = int(t / 11) % (len(PATH) - 1)
    return PATH[index] + ((t % 11) / 11) * (PATH[index + 1] - PATH[index])


def badness(reading):
    return np.clip((reading + 76) / 30, 0, 1)


class FlyInput:
    def __init__(self):
        folder = Path(__file__).resolve().parents[2] / "pherom-prototype" / "flywire"
        layers = []
        for name in ("pn_kc", "kc_mbon"):
            matrix = sparse.load_npz(folder / (name + ".npz")).tocsr()
            total = np.asarray(matrix.sum(axis=0)).ravel()
            layers.append((matrix @ sparse.diags(1 / np.maximum(total, 1))).tocsr())
        self.pn, self.kc = layers
        grid = np.linspace(-92, -35, 22)
        data = np.array([(t, b) for t in grid for b in grid])
        states = self.transform(data)
        self.coeff = np.linalg.solve(states.T @ states + .06 * np.eye(states.shape[1]), states.T @ data)

    def transform(self, data):
        centers = np.linspace(-92, -35, self.pn.shape[0] // 2)
        sensors = np.concatenate([np.exp(-((field[:, None] - centers) / 9) ** 2) for field in data.T], axis=1)
        if sensors.shape[1] < self.pn.shape[0]:
            sensors = np.pad(sensors, ((0, 0), (0, 1)))
        active = np.asarray(self.pn.T @ sensors.T).T
        k = max(1, active.shape[1] // 20)
        threshold = np.partition(active, -k, axis=1)[:, -k, None]
        active = np.where(active >= threshold, active, 0)
        output = np.asarray(self.kc.T @ active.T).T
        return np.column_stack((np.ones(len(data)), output))

    def encode(self, target, aversion):
        estimate = self.transform(np.array([[target, aversion]])) @ self.coeff
        return tuple(estimate[0])


def replan(start, goal, costs):
    queue = [(0., 0., start)]
    score = {start: 0.}
    parent = {}
    while queue:
        _, cost, point = heapq.heappop(queue)
        if cost != score[point]:
            continue
        if point == goal:
            while point in parent and parent[point] != start:
                point = parent[point]
            return point
        for dx, dy in NEIGHBORS:
            nx, ny = point[0] + dx, point[1] + dy
            if not (0 <= nx < W and 0 <= ny < H and FREE[nx, ny]):
                continue
            nxt = nx, ny
            updated = cost + 1 + costs[nxt]
            if updated < score.get(nxt, math.inf):
                score[nxt], parent[nxt] = updated, point
                h = abs(nx - goal[0]) + abs(ny - goal[1])
                heapq.heappush(queue, (updated + h, updated, nxt))
    return start


def run(seed, start, aversion, fly=None):
    rng = np.random.default_rng(seed)
    belief = FREE.astype(float)
    belief /= belief.sum()
    exposure_memory = np.zeros(WALL.shape)
    pos = tuple(start)
    track = []
    distances = []
    exposures = []
    tick_costs = []
    invalid = 0
    for tick in range(190):
        tick_start = perf_counter()
        t = tick * DT
        target = location(t)
        offset = np.linalg.norm(np.asarray(pos) - target) * STEP
        danger = float(np.max(dbm(np.linalg.norm(BAD - np.asarray(pos), axis=1) * STEP)))
        exposure = float(badness(danger))
        current = float(dbm(offset) + rng.normal(0, 1.4))
        heard = rng.random() > .08
        signal, bad = (current, danger) if fly is None else fly.encode(current, danger)
        # Moving-source model: diffuse the previous location belief, then update from local RSSI.
        belief = (.985 * gaussian_filter(belief, .42) + .015 * FREE / FREE.sum()) * FREE
        if heard:
            expected = dbm(np.linalg.norm(GRID - pos, axis=-1) * STEP)
            belief *= np.exp(-.5 * ((expected - signal) / 3.2)**2) + 1e-10
        else:
            invalid += 1
        belief /= belief.sum()
        # Aversive locations are learned from current and past receiver positions.
        local = np.exp(-np.sum((GRID - pos)**2, axis=-1) / 12)
        exposure_memory = np.maximum(.993 * exposure_memory, float(badness(bad)) * local)
        desirability = belief / (1 + aversion * exposure_memory)
        if tick < 8 or np.max(desirability) < .008:
            # Early motion breaks the symmetry of a single RSSI observation.
            goal = (min(W - 2, pos[0] + 3), min(H - 2, pos[1] + 2))
            if not FREE[goal]:
                goal = tuple(np.unravel_index(np.argmax(desirability), belief.shape))
        else:
            goal = tuple(np.unravel_index(np.argmax(desirability), belief.shape))
        if goal == pos:
            goal = tuple(np.unravel_index(np.argmax(desirability * (np.linalg.norm(GRID - pos, axis=-1) >= 2)), belief.shape))
        next_pos = replan(pos, goal, aversion * exposure_memory ** 2)
        tick_costs.append((perf_counter() - tick_start) * 1000)
        track.append((list(map(int, pos)), target.tolist(), list(map(int, goal))))
        distances.append(offset)
        exposures.append(exposure)
        pos = next_pos
    return {"mean_distance_m": float(np.mean(distances)), "final_distance_m": distances[-1],
            "seconds_within_1m": DT * sum(x < 1 for x in distances),
            "mean_bad_exposure": float(np.mean(exposures)), "missing_count": invalid,
            "p99_tick_ms": float(np.percentile(tick_costs, 99)), "track": track}


def render(output, trials):
    frames = []
    scale = 9
    cw, ch = W * scale, H * scale
    for i in range(0, len(trials[0]["track"]), 4):
        picture = Image.new("RGB", (len(trials)*(cw+14)+10, ch+64), (21,28,35))
        draw = ImageDraw.Draw(picture)
        for side, trial in enumerate(trials):
            left = 12 + side*(cw+14)
            def pixel(p):
                return left + p[0]*scale + scale/2, 36 + (H-1-p[1])*scale + scale/2
            draw.text((left, 12), ("Attraction only", "Attraction + avoidance", "FlyWire input + avoidance")[side], fill="#e8eff2")
            for x, y in np.argwhere(WALL):
                a, b = pixel([x,y])
                draw.rectangle((a-scale/2,b-scale/2,a+scale/2,b+scale/2), fill="#657786")
            for point in BAD:
                a,b=pixel(point)
                draw.ellipse((a-23,b-23,a+23,b+23), fill="#5d2539",outline="#df6f86")
            tail=[pixel(row[0]) for row in trial["track"][max(0,i-36):i+1]]
            if len(tail)>1:
                draw.line(tail, fill="#57bce2", width=2)
            for p,c in ((trial["track"][i][0],"#73e2ff"),(trial["track"][i][1],"#bfff88")):
                a,b=pixel(p)
                draw.ellipse((a-4,b-4,a+4,b+4),fill=c)
        draw.text((12,ch+44),f"t = {i * DT:4.1f} s    Cyan: fly     Green: moving beacon     Red: aversive sources",fill="#d3dbe0")
        frames.append(picture)
    frames[0].save(output,save_all=True,append_images=frames[1:],duration=110,loop=0,optimize=True)


def main():
    output = Path(sys.argv[1])
    fly = FlyInput()
    starts = [(5,7),(6,17),(15,28),(22,4),(35,20),(14,12),(11,28),(24,27)]
    cases = (("raw_target",0,None),("raw_aversion",6,None),("fly_aversion",6,fly))
    runs = {}
    for name, weight, model in cases:
        runs[name] = [run(1820+i, start, weight, model) for i,start in enumerate(starts)]
    for trials in runs.values():
        for trial in trials:
            previous = trial["track"][0][0]
            for position, target, _ in trial["track"]:
                assert FREE[tuple(position)] and FREE[tuple(np.rint(target).astype(int))]
                assert sum(abs(a - b) for a, b in zip(position, previous)) <= 1
                previous = position
    keys = ["mean_distance_m","final_distance_m","seconds_within_1m","mean_bad_exposure"]
    summary = {name:{key:round(float(np.mean([r[key] for r in trials])),4) for key in keys}
               for name,trials in runs.items()}
    for name, trials in runs.items():
        summary[name]["worst_run_p99_tick_ms"] = round(max(r["p99_tick_ms"] for r in trials), 3)
    output.mkdir(parents=True,exist_ok=True)
    render(output/"moving-ble.gif",[runs[name][0] for name, _, _ in cases])
    (output/"moving-ble-results.json").write_text(json.dumps({"starts":len(starts),"seconds":38,
        "replan_seconds":DT,"summary":summary,"sample":{k:v[0] for k,v in runs.items()}},indent=2)+"\n")
    print(json.dumps(summary,indent=2))


if __name__ == "__main__":
    main()
