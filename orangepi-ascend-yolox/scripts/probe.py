"""Print unconstrained raw output ranges on the two test images, before any score gating."""

from contextlib import ExitStack
from engine import initialize, CPU, NPU
from detector import decode, prepare
from fetch import ROOT
from plan import VARIANTS, SAMPLES, store
from pathlib import Path
import sys

if __name__ == "__main__":
    rows = []
    with ExitStack() as stack:
        initialize(stack)
        for variant in VARIANTS:
            for engine in [CPU(variant, 3), NPU(stack, variant)]:
                for name in SAMPLES:
                    x, _ = prepare(decode((ROOT / f"samples/{name}.png").read_bytes()))
                    y = engine.infer(x)[0]
                    for key, z in (("objectness", y[..., 4]), ("class", y[..., 5:])):
                        row = dict(
                            model=variant,
                            backend=engine.info["backend"],
                            image=name,
                            head=key,
                            low=float(z.min()),
                            high=float(z.max()),
                            negative=int((z < 0).sum()),
                            above_one=int((z > 1).sum()),
                        )
                        print(row)
                        rows.append(row)
    store(Path(sys.argv[1]), rows)
