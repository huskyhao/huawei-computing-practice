"""Verify the phrases with an independent ASR model, outside the benchmark."""
import argparse
import json
from pathlib import Path
from plan import TEXT, THREADS, normalize, distance
from voice import recognizer, recognize, synthesizer, synthesize


def check(directory, smoke):
    asr = recognizer()
    if smoke:
        engine, _ = synthesizer(1)
        for key in TEXT:
            row, blob = synthesize(engine, key)
            print(row, flush=True)
            (directory / f"{key}.wav").write_bytes(blob)
    results = []
    for wav in sorted(directory.glob("*.wav")):
        import hashlib
        key = wav.stem.split("-")[-1]
        ref = normalize(TEXT[key])
        blob = wav.read_bytes()
        hyp = recognize(asr, blob)
        d = distance(ref, normalize(hyp))
        r = dict(file=wav.name, digest=hashlib.sha256(blob).hexdigest(),
                 chars=len(ref), hypothesis=hyp, edits=d)
        print(r, flush=True)
        results.append(r)
    with (directory / "asr.json").open("x", encoding="utf-8") as out:
        json.dump(results, out, ensure_ascii=False, indent=2)
    if not results or any(r["edits"] / r["chars"] > 0.25 for r in results):
        raise ValueError("Check pronunciation and ASR output")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path)
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args()
    if args.smoke:
        args.directory.mkdir(parents=True)
    check(args.directory, args.smoke)
