"""Generate a Chinese announcement with preset voice 3. Never overwrite a WAV."""
import argparse
from pathlib import Path
import wave

import numpy as np
from plan import SID, SPEED, SR
from voice import synthesizer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("text", help="Chinese text. Write numbers as words.")
    parser.add_argument("output", type=Path)
    parser.add_argument("--threads", type=int, default=2, choices=[1, 2, 4, 8])
    args = parser.parse_args()
    if not args.text.strip() or args.output.suffix.lower() != ".wav":
        parser.error("Provide text and a .wav destination")
    if args.output.exists():
        parser.error("Choose a new WAV filename")
    engine, _ = synthesizer(args.threads)
    audio = engine.generate(args.text.strip(), sid=SID, speed=SPEED)
    x = np.asarray(audio.samples, dtype=np.float32)
    if not (x.size and np.isfinite(x).all() and audio.sample_rate == SR and np.any(x)):
        raise ValueError("Invalid output audio")
    stream = np.rint(np.clip(x, -1, 1) * 32767).astype("<i2")
    with args.output.open("xb") as out, wave.open(out, "wb") as wav:
        wav.setparams((1, 2, SR, 0, "NONE", ""))
        wav.writeframes(stream.tobytes())
    print(f"{args.output}  {len(x)/SR:.3f} s  {SR} Hz")


if __name__ == "__main__":
    main()
