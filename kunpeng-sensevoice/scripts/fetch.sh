#!/usr/bin/env bash
set -eo pipefail
mkdir -p models
cd models
base="https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/resolve/2365baeacb507f821a0c8120fcee3d484dba7a07"
data="https://huggingface.co/datasets/google/fleurs/resolve/70bb2e84b976b7e960aa89f1c648e09c59f894dd/data/cmn_hans_cn"
get() {
    local path="$1" url="$2" sum="$3"
    if [[ ! -f "$path" ]]; then
        curl -fL --retry 4 --connect-timeout 30 --speed-limit 1024 --speed-time 120 "$url" -o "$path.part"
        echo "$sum  $path.part" | sha256sum -c -
        mv "$path.part" "$path"
    fi
    echo "$sum  $path" | sha256sum -c -
}
get tokens.txt "$base/tokens.txt" f449eb28dc567533d7fa59be34e2abca8784f771850c78a47fb731a31429a1dc
get model.int8.onnx "$base/model.int8.onnx" c71f0ce00bec95b07744e116345e33d8cbbe08cef896382cf907bf4b51a2cd51
get model.onnx "$base/model.onnx" 977016bd9c79f9eb343430b5cc305e07ab64d5212dff41b0dcfa1694bee9a8cb
if [[ "${1:-}" != "--models-only" ]]; then
    get test.tsv "$data/test.tsv" 5734461648f816181d7dab5fc79204b18c4b9bc2cd5138225b25c72d18385d21
    get test.tar.gz "$data/audio/test.tar.gz" 09d19ad18f5d7e91076880807e866cd16abd924c7052b55f71cdae91714fc166
fi
