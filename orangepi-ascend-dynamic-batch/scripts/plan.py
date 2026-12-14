"""Measurement design shared by the board and the offline checker."""
SIZES = (1, 16, 17, 32, 33, 64, 128)
GEARS = (1, 16, 32, 128)
SPLITS = {17: (16, 1), 33: (32, 1), 64: (32, 32)}
INPUT_BYTES, OUTPUT_BYTES = 256 * 4, 128 * 4
SEED, POOL = 3101, 8
FIELDS = ('round', 'repeat', 'order', 'pool', 'rows', 'policy', 'executions',
          'sent_rows', 'pack_ns', 'copy_ns', 'set_ns', 'execute_ns', 'read_ns',
          'other_ns', 'total_ns')


def cases():
    for n in SIZES:
        gear = next(g for g in GEARS if g >= n)
        yield (n, 'dynamic'), (gear,)
        yield (n, 'static'), (gear,)
        if gear < max(GEARS):
            yield (n, 'max128'), (128,)
        if n in SPLITS:
            yield (n, 'split'), SPLITS[n]
