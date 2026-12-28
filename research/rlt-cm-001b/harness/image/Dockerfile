# RLT-CM-001B sandbox image. Built with no network from files checked against context.lock.
FROM ubuntu@sha256:2cdbdced2e493da98397988c0b9d4da21e8d4e4294a9bda51ee17d2df95e246a
RUN --network=none --mount=type=bind,target=/ctx set -eu; export DEBIAN_FRONTEND=noninteractive; \
 cd /ctx/debs; dpkg -i libexpat1_* libpython3.12-minimal_* python3.12-minimal_* >/dev/null; dpkg -i python3-minimal_* >/dev/null; \
 dpkg --unpack *.deb >/dev/null; dpkg --configure -a >/dev/null; test -z "$(dpkg --audit)"; cd /; \
 python3 -c "import tarfile,glob,shutil; [tarfile.open(f).extractall('/tmp/x',filter='tar') for f in sorted(glob.glob('/ctx/rust/*.tar.xz'))]"; \
 mkdir -p /opt/rust /opt/py /opt/shim /opt/probe /work; \
 cp -a /tmp/x/rustc-nightly-x86_64-unknown-linux-gnu/rustc/. /tmp/x/rust-std-nightly-x86_64-unknown-linux-gnu/rust-std-x86_64-unknown-linux-gnu/. /opt/rust/; \
 rm -rf /opt/rust/share /opt/rust/manifest.in; \
 python3 -c "import zipfile,glob; [zipfile.ZipFile(f).extractall('/opt/py') for f in sorted(glob.glob('/ctx/wheels/*.whl'))]"; \
 ln -s /opt/rust/bin/rustc /usr/local/bin/rustc; ln -s /usr/bin/gcc-13 /usr/local/bin/cc; ln -s /usr/bin/gcc-13 /usr/local/bin/gcc; ln -s /usr/bin/clang-18 /usr/local/bin/clang; \
 printf '#!/bin/sh\nexec /usr/bin/clang-18 "$@" -L"$(dirname "$(gcc-13 -print-file-name=libatomic.so)")" -latomic\n' > /opt/shim/gcc; chmod 755 /opt/shim/gcc; \
 cp /usr/bin/id /opt/probe/suid-id; chmod 4755 /opt/probe/suid-id; \
 dpkg-query -W -f '${Package}\t${Version}\t${Architecture}\n' > /opt/packages.tsv; \
 rm -rf /tmp/x /var/log/* /var/cache/ldconfig/* /var/cache/debconf/*-old /var/lib/dpkg/*-old /tmp/*
ENV PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 HOME=/scratch TMPDIR=/scratch PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
WORKDIR /
