#!/usr/bin/env bash
# Non-root download and extraction. Does not install RPMs or execute package scriptlets.
set -euo pipefail
umask 077
mkdir -p downloads logs measurements private/rpmdb
base=https://repo.oepkgs.net/openeuler/rpm/openEuler-22.03-LTS/extras/aarch64
pkg=BiShengCompiler-4.2.0-1.aarch64.rpm
primary=84acd61384f614578e9898b4fc40c82a02b9e338c93f29f37078a6219439ee0d
rpmsha=65f11a45d346967ca48514a496bdfeadc77c0346a0db96fc12d9040d0a4027aa
fetch_one() {
    local url=$1 dest=downloads/$2 sha=$3
    if [[ ! -f $dest ]]; then
        for attempt in 1 2 3 4 5; do
            if curl -fLsS --connect-timeout 25 --max-time 1800 -C - -o "$dest.part" "$url"; then break; fi
        done
        echo "$sha  $dest.part" | sha256sum -c -
        mv -- "$dest.part" "$dest"
    fi
    echo "$sha  $dest" | sha256sum -c -
}
fetch_one "https://github.com/facebook/zstd/releases/download/v1.5.7/zstd-1.5.7.tar.gz" zstd-1.5.7.tar.gz eb33e51f49a15e023950cd7825ca74a4a2b43db8354825ac24fc1b7ee09e6fa3
fetch_one "https://www.python.org/ftp/python/3.13.5/Python-3.13.5.tar.xz" Python-3.13.5.tar.xz 93e583f243454e6e9e4588ca2c2662206ad961659863277afcdb96801647d640
fetch_one "$base/repodata/$primary-primary.xml.gz" primary.xml.gz "$primary"
gzip -dc downloads/primary.xml.gz | grep -A16 '<name>BiShengCompiler</name>' > logs/package-records.txt
grep -A10 "$rpmsha" logs/package-records.txt | grep -F '<rpm:license>MIT</rpm:license>'
fetch_one "$base/Packages/b/$pkg" "$pkg" "$rpmsha"
LC_ALL=C rpm -qpi downloads/"$pkg" | tee logs/rpm-info.txt
grep -Eq '^License[[:space:]]*:[[:space:]]*MIT[[:space:]]*$' logs/rpm-info.txt
if [[ ! -e toolchain/usr/local/bin/clang ]]; then
    mkdir -p toolchain
    (cd toolchain && rpm2cpio "../downloads/$pkg" | cpio --quiet --no-absolute-filenames -id)
fi
test -d downloads/zstd-1.5.7 || tar -C downloads -xzf downloads/zstd-1.5.7.tar.gz
test -d downloads/Python-3.13.5 || tar -C downloads -xJf downloads/Python-3.13.5.tar.xz
