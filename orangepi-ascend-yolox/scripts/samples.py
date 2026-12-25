"""Copy the CC0 test images with only essential PNG chunks. The IDAT bytes stay unchanged."""

from hashlib import sha256
from pathlib import Path
import struct
from fetch import ROOT

SOURCE = {
    "chelsea": "596aa1e7cb875eb79f437e310381d26b338a81c2da23439704a73c4651e8c4bb",
    "coffee": "cc02f8ca188b167c775a7101b5d767d1e71792cf762c33d6fa15a4599b5a8de7",
}


def minimal(png):
    pos = 8
    chunks = [png[:8]]
    while pos < len(png):
        length = struct.unpack_from(">I", png, pos)[0]
        end = pos + length + 12
        if png[pos + 4 : pos + 8] in (b"IHDR", b"IDAT", b"IEND"):
            chunks.append(png[pos:end])
        pos = end
    assert pos == len(png)
    return b"".join(chunks)


if __name__ == "__main__":
    from skimage import data
    from PIL import Image
    from io import BytesIO

    (ROOT / "samples").mkdir(exist_ok=True)
    for name, checksum in SOURCE.items():
        src = Path(data.data_dir) / (name + ".png")
        raw = src.read_bytes()
        assert sha256(raw).hexdigest() == checksum
        clean = minimal(raw)
        assert Image.open(BytesIO(clean)).tobytes() == Image.open(BytesIO(raw)).tobytes()
        dest = ROOT / "samples" / src.name
        if dest.exists() and dest.read_bytes() not in (raw, clean):
            raise FileExistsError(dest)
        dest.write_bytes(clean)
        print(name, sha256(clean).hexdigest())
