"""Normalize tar metadata. Keep private input bytes and a public, order-sensitive manifest."""
import hashlib
import json
from pathlib import Path
import tarfile


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def release_files(tarball, prefix):
    """Hash each ordinary file in the upstream distribution itself, in stream order."""
    keys = {}
    with tarfile.open(tarball, "r|*") as bundle:
        for member in bundle:
            if not member.isfile():
                continue
            assert member.name.startswith(prefix + "/")
            rel = member.name[len(prefix)+1:]
            assert rel not in keys and not rel.startswith("/") and ".." not in rel.split("/")
            with bundle.extractfile(member) as f:
                keys[rel] = (member.size, hashlib.sha256(f.read()).hexdigest())
    return keys


def source_archive(downloads):
    # The out-of-tree build may have written bytecode into Lib. Never glob this tree.
    release = downloads/"Python-3.13.5.tar.xz"
    assert sha(release)=="93e583f243454e6e9e4588ca2c2662206ad961659863277afcdb96801647d640"
    expected = release_files(release, "Python-3.13.5")
    assert len(expected)==4808 and not any(p.endswith(".pyc") for p in expected)
    return archive(downloads/"Python-3.13.5", None, "source", expected)


def archive(root, pattern, name, expected=None):
    entries = []
    target = Path(f"corpus/{name}.tar")
    with tarfile.open(target, mode="x:", format=tarfile.GNU_FORMAT) as tar:
        paths = (root/key for key in expected) if expected is not None else root.rglob(pattern)
        for p in sorted(paths, key=lambda x: x.relative_to(root).as_posix()):
            if not p.is_file() or p.is_symlink():
                continue
            rel = p.relative_to(root).as_posix()
            info = tarfile.TarInfo(rel)
            info.size = p.stat().st_size
            info.mtime = info.uid = info.gid = 0
            info.mode = 0o644
            info.uname = info.gname = ""
            with p.open("rb") as file:
                if name == "objects":
                    head = file.read(20)
                    if not (head[:4] == b"\x7fELF" and head[16:20] == b"\x01\x00\xb7\x00"):
                        raise ValueError(rel)
                    file.seek(0)
                tar.addfile(info, file)
            checksum = sha(p)
            if expected is not None:
                assert expected[rel] == (info.size,checksum)
            entries.append([rel, info.size, checksum])
    if expected is not None:
        assert len(entries)==len(expected)
    if len(entries) < 100:
        raise ValueError("too few files")
    manifest = Path(f"measurements/{name}.jsonl")
    with manifest.open("x", encoding="utf8") as f:
        for e in entries:
            print(json.dumps(e, ensure_ascii=True, separators=(",", ":")), file=f)
    return dict(tar=target.name, files=len(entries), raw_bytes=sum(x[1] for x in entries),
                bytes=target.stat().st_size, sha256=sha(target), manifest_sha256=sha(manifest))


if __name__ == "__main__":
    Path("measurements").mkdir(exist_ok=True)
    info = {"source": source_archive(Path("downloads")),
            "objects": archive(Path("corpus/obj"), "*.o", "objects")}
    print(json.dumps(info, indent=2))
    with open("measurements/corpus.json", "x") as out:
        print(json.dumps(info, indent=2), file=out)
