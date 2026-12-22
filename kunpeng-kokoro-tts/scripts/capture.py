"""Record Kokoro's debug token IDs for a separate ORT profile of the short phrase."""
import json
from pathlib import Path
import re
import subprocess
import sys

from plan import SID, SPEED, TTS, TEXT


def debug_short():
    import sherpa_onnx as so
    cfg = so.OfflineTtsConfig(
        model=so.OfflineTtsModelConfig(
            kokoro=so.OfflineTtsKokoroModelConfig(
                model=TTS+"model.int8.onnx", voices=TTS+"voices.bin",
                tokens=TTS+"tokens.txt", data_dir=TTS+"espeak-ng-data",
                lexicon=TTS+"lexicon-zh.txt,"+TTS+"lexicon-us-en.txt"),
            provider="cpu", num_threads=1, debug=True),
        silence_scale=1.0, max_num_sentences=1)
    if not cfg.validate():
        raise ValueError("Kokoro config")
    tts = so.OfflineTts(cfg)
    audio = tts.generate(TEXT["short"], sid=SID, speed=SPEED)
    print(len(audio.samples))


def capture(folder):
    folder.mkdir(parents=True)
    proc = subprocess.run([sys.executable, __file__, "--debug-short"],
                          capture_output=True, check=True, text=True, encoding="utf-8")
    (folder/"debug.log").write_text(proc.stderr, encoding="utf-8")
    # ConvertChineseToTokenIDs prints intermediate chunks without punctuation.
    # Only take the final batches that ConvertTextToTokenIds passes to Process.
    rows = re.findall(r"ConvertTextToTokenIds:\d+ *\n(0(?: [0-9]+){8,} 0) *\n", proc.stderr)
    if not rows or f"Split it into {len(rows)} batches" not in proc.stderr:
        raise ValueError(f"Inspect the debug token format in {folder}/debug.log")
    data = dict(text=TEXT["short"], sid=SID, speed=SPEED, tokens=[list(map(int, r.split())) for r in rows],
                untrimmed_frames=int(proc.stdout.strip().splitlines()[-1]))
    (folder/"input.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(data)


if __name__ == "__main__":
    if sys.argv[1] == "--debug-short":
        debug_short()
    else:
        capture(Path(sys.argv[1]))
