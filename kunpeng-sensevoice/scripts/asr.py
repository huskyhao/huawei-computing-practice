"""16 kHz mono audio -> FBank/LFR/CMVN -> SenseVoiceSmall -> greedy CTC."""

import argparse
import json
from pathlib import Path
import re
from time import perf_counter_ns as clock, process_time_ns
import kaldi_native_fbank as knf
import numpy as np
import onnxruntime as ort
import soundfile as sf
from common import ROOT, MODELS, RATE


def read_wave(path):
    wave, rate = sf.read(path, dtype="float32")
    if rate != RATE or wave.ndim != 1 or len(wave) < 400 or not np.isfinite(wave).all():
        raise ValueError("Expected finite mono 16 kHz audio of at least 25 ms")
    return wave


def options():
    f = knf.FbankOptions()
    f.frame_opts.samp_freq = RATE
    f.frame_opts.window_type = "hamming"
    f.frame_opts.frame_length_ms = 25
    f.frame_opts.frame_shift_ms = 10
    f.frame_opts.snip_edges = True
    f.frame_opts.dither = 0.0
    f.mel_opts.num_bins = 80
    return f


def lfr(x, width, step):
    frames = np.arange(0, len(x), step)[:, None] + np.arange(width) - (width - 1) // 2
    return x[frames.clip(0, len(x) - 1)].reshape(1, len(frames), -1)


def collapse(ids):
    return [int(v) for i, v in enumerate(ids) if v and (i == 0 or v != ids[i - 1])]


class Recognizer:
    def __init__(self, model, threads):
        t0 = clock()
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = threads
        opts.inter_op_num_threads = 1
        opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
        opts.add_session_config_entry("session.inter_op.allow_spinning", "0")
        self.session = ort.InferenceSession(
            str(ROOT / "models" / MODELS[model]), sess_options=opts, providers=["CPUExecutionProvider"]
        )
        assert self.session.get_providers() == ["CPUExecutionProvider"]
        self.session_ns = clock() - t0
        meta = self.session.get_modelmeta().custom_metadata_map
        assert meta["normalize_samples"] == "0" and meta["model_type"] == "sense_voice_ctc"
        self.width, self.step = int(meta["lfr_window_size"]), int(meta["lfr_window_shift"])
        self.offset = np.fromstring(meta["neg_mean"], dtype=np.float32, sep=",")
        self.inv = np.fromstring(meta["inv_stddev"], dtype=np.float32, sep=",")
        assert self.offset.shape == self.inv.shape == (560,)
        self.zh = np.array([int(meta["lang_zh"])], np.int32)
        self.norm = np.array([int(meta["with_itn"])], np.int32)
        self.opts = options()
        self.vocab = {}
        for line in (ROOT / "models/tokens.txt").read_text(encoding="utf-8").splitlines():
            symbol, index = line.rsplit(" ", 1)
            self.vocab[int(index)] = symbol
        assert len(self.vocab) == int(meta["vocab_size"]) == 25055
        self.load_ns = clock() - t0

    def features(self, wave):
        bank = knf.OnlineFbank(self.opts)
        bank.accept_waveform(RATE, (wave * 32768.0).tolist())
        bank.input_finished()
        bins = np.stack([bank.get_frame(i) for i in range(bank.num_frames_ready)])
        x = lfr(bins, self.width, self.step)
        x = np.ascontiguousarray((x + self.offset) * self.inv, dtype=np.float32)
        return {
            "x": x,
            "x_length": np.array([x.shape[1]], np.int32),
            "language": self.zh,
            "text_norm": self.norm,
        }

    def decode(self, logits):
        best = logits[0].argmax(-1)
        ids = collapse(best)
        tokens = "".join(self.vocab[i] for i in ids).replace("▁", " ")
        return re.sub(r"<\|[^|]*\|>", "", tokens).strip(), ids

    def run(self, wave):
        cpu = process_time_ns()
        start = clock()
        inputs = self.features(wave)
        a = clock()
        (y,) = self.session.run(["logits"], inputs)
        b = clock()
        text, ids = self.decode(y)
        end = clock()
        used = process_time_ns() - cpu
        frames = inputs["x"].shape[1]
        assert y.shape == (1, frames + 4, len(self.vocab))
        return dict(
            text=text,
            ids=ids,
            frames=frames,
            pre_ns=a - start,
            ort_ns=b - a,
            ctc_ns=end - b,
            total_ns=end - start,
            cpu_ns=used,
        )


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("wave", type=Path, nargs="+")
    cli.add_argument("--model", choices=MODELS, default="int8")
    cli.add_argument("--threads", type=int, default=4)
    opt = cli.parse_args()
    if opt.threads < 1:
        cli.error("threads must be positive")
    asr = Recognizer(opt.model, opt.threads)
    for path in opt.wave:
        x = read_wave(path)
        y = asr.run(x)
        print(
            json.dumps(
                dict(
                    text=y["text"],
                    audio_s=len(x) / RATE,
                    load_ms=asr.load_ns / 1e6,
                    latency_ms=y["total_ns"] / 1e6,
                ),
                ensure_ascii=False,
            )
        )
