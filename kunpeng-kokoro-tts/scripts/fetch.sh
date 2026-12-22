#!/usr/bin/env bash
# Restore the exact exported weights. Never overwrite a file on hash mismatch.
set -euo pipefail
mkdir -p models/zipformer
get() {
    local url=$1 dst=$2 hash=$3
    if [[ ! -e $dst ]]; then
        curl -fsSL --retry 2 --max-time 600 "$url" -o "$dst.part"
        echo "$hash  $dst.part" | sha256sum -c -
        mv -n "$dst.part" "$dst"
    fi
    echo "$hash  $dst" | sha256sum -c -
}
name=kokoro-int8-multi-lang-v1_1
get "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/$name.tar.bz2" \
    "models/$name.tar.bz2" 259c9c8bc906d6078e4e0570421885dabb68b539c2f970fcbb890a58eeaf3e9c
if [[ ! -e models/$name ]]; then
    tar --no-same-owner --no-same-permissions -C models -xjf "models/$name.tar.bz2"
fi
echo "05d793700b0b507f760c183c0e39bdd6a97b43d32fdc7bf7b54a5179f1b11222  models/$name/model.int8.onnx" | sha256sum -c -
echo "e64a5a581d8c2a350d848f51c3121657cd83aa07ed6109172177345874a7244c  models/$name/voices.bin" | sha256sum -c -

# ASR is a separate post-run audit. Neither its data nor timing enter TTS.
base=https://huggingface.co/k2-fsa/icefall-asr-zipformer-wenetspeech-small/resolve/fce700ecd587c46c5609bd77638f11dca2dcd16f
get "$base/data/lang_char/tokens.txt" models/zipformer/tokens.txt 8b294db9045d6e5f94647f4c1eec1af4da143a75053c399611444b378ff966ac
get "$base/exp/encoder-epoch-12-avg-2.int8.onnx" models/zipformer/encoder-epoch-12-avg-2.int8.onnx 261148003072c79482950bac26129d3bcb31f0cc6113509602d21a43d7600e58
get "$base/exp/decoder-epoch-12-avg-2.onnx" models/zipformer/decoder-epoch-12-avg-2.onnx 2b196974f82e1f419ed4f1084610e8bf314e640b83422668931e4a7e507c6ec5
get "$base/exp/joiner-epoch-12-avg-2.int8.onnx" models/zipformer/joiner-epoch-12-avg-2.int8.onnx de441adabecc1ec86661db13c9c9f7826bb3ac29544f9aedcd4499699b2a99c9
