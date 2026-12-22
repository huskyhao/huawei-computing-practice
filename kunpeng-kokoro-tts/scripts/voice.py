"""Create the two independent model sessions. Only Kokoro is timed."""
import hashlib
import io
import time
import wave

import numpy as np
import sherpa_onnx as so

from plan import ASR, SID, SPEED, SR, TEXT, TTS

clock = time.perf_counter_ns


def synthesizer(n):
    kokoro = so.OfflineTtsKokoroModelConfig(
        model=TTS+"model.int8.onnx", voices=TTS+"voices.bin",
        tokens=TTS+"tokens.txt", data_dir=TTS+"espeak-ng-data",
        lexicon=TTS+"lexicon-zh.txt,"+TTS+"lexicon-us-en.txt",
    )
    config = so.OfflineTtsConfig(
        model=so.OfflineTtsModelConfig(kokoro=kokoro, num_threads=n, provider="cpu"),
        max_num_sentences=1,
    )
    if not config.validate():
        raise ValueError("Invalid Kokoro config")
    start = clock()
    engine = so.OfflineTts(config)
    elapsed = clock() - start
    if engine.sample_rate != SR or engine.num_speakers != 103:
        raise ValueError("Unexpected model variant")
    return engine, elapsed


def recognizer():
    return so.OfflineRecognizer.from_transducer(
        encoder=ASR+"encoder-epoch-12-avg-2.int8.onnx",
        decoder=ASR+"decoder-epoch-12-avg-2.onnx",
        joiner=ASR+"joiner-epoch-12-avg-2.int8.onnx",
        tokens=ASR+"tokens.txt", num_threads=2, provider="cpu",
        sample_rate=16000, feature_dim=80, decoding_method="greedy_search",
    )


def recognize(asr, blob):
    with wave.open(io.BytesIO(blob), "rb") as src:
        data = np.frombuffer(src.readframes(src.getnframes()), dtype="<i2")
    s = asr.create_stream()
    s.accept_waveform(SR, data.astype(np.float32) / 32768)
    asr.decode_stream(s)
    return s.result.text


def synthesize(engine, key):
    request = TEXT[key].encode("utf-8")
    cpu = time.process_time_ns()
    start = clock()
    text = request.decode("utf-8").strip()
    prepared = clock()
    audio = engine.generate(text, sid=SID, speed=SPEED)
    generated = clock()
    x = np.asarray(audio.samples, dtype=np.float32)
    pcm = np.rint(np.clip(x, -1, 1) * 32767).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as dst:
        dst.setparams((1, 2, audio.sample_rate, 0, "NONE", ""))
        dst.writeframes(pcm.tobytes())
    blob = buf.getvalue()
    end = clock()
    cpu = time.process_time_ns() - cpu

    # Output checks and all disk I/O are excluded from the time measurements.
    rms = float(np.sqrt(np.mean(x.astype(np.float64)**2)))
    if (audio.sample_rate != SR or not np.isfinite(x).all() or rms < 0.005
            or not SR < len(x) < 30 * SR):
        raise ValueError("Empty, invalid or silent output")
    row = dict(key=key, frames=len(x), prep_ns=prepared-start, generate_ns=generated-prepared,
               wav_ns=end-generated, total_ns=end-start, process_ns=cpu,
               peak=float(np.abs(x).max()), rms=rms, outside=int((np.abs(x) > 1).sum()),
               digest=hashlib.sha256(blob).hexdigest())
    return row, blob
