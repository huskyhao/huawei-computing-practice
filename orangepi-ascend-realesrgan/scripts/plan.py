"""Block randomization. Same file order within a CPU/NPU pair."""
import random
SEED = 731042
PADS = (0, 8, 16, 32)
PHOTOS = [f"photo{i:02d}" for i in range(1, 25)]
SAMPLES = ["board", *PHOTOS]
ROUNDS = 8
BORDER = 36 * 4
BAND = 4 * 4


def plan(mode):
    rng = random.Random(SEED)
    keys = list(PADS)
    pilot = mode == "pilot"
    if mode in ("quality", "pilot"):
        keys.extend(["board", "photos"])
    for r in range(ROUNDS if mode == "formal" else 1):
        rng.shuffle(keys)
        for slot, key in enumerate(keys):
            samples = ["board"] if key == "board" else PHOTOS.copy() if key == "photos" else SAMPLES.copy()
            if pilot:
                samples = [s for s in samples if s in {"board","photo05","photo19"}]
            if mode == "formal":
                samples.extend(["board","board"])
            rng.shuffle(samples)
            # Exact counterbalance on the formal rounds, randomize the order of pads.
            order = ["cpu","npu"]
            if (r + (PADS.index(key) if key in PADS else slot)) % 2:
                order.reverse()
            for position, backend in enumerate(order):
                yield dict(round=r, slot=slot, position=position, key=key, backend=backend, samples=samples)
