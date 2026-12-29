# Download the exact Ubuntu packages from a dated snapshot. Runs inside the base image.
set -e
SNAP=20261215T000000Z
export DEBIAN_FRONTEND=noninteractive
rm -f /etc/apt/sources.list.d/*
for s in noble noble-updates noble-security; do echo "deb [signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] https://snapshot.ubuntu.com/ubuntu/$SNAP $s main universe"; done > /etc/apt/sources.list
O="${https_proxy:+-o Acquire::https::Proxy=$https_proxy} -o Acquire::https::CAInfo=/ca.crt -o Acquire::Check-Valid-Until=false -o Acquire::Retries=3"
apt-get $O update 2>&1 | tail -5
apt-get $O install -y --no-install-recommends --download-only -o Dir::Cache::archives=/out \
 gcc-13=13.3.0-6ubuntu2~24.04.2 clang-18=1:18.1.3-1ubuntu1 libclang-rt-18-dev=1:18.1.3-1ubuntu1 binutils=2.42-4ubuntu2.12 libc6=2.39-0ubuntu8.13 libc6-dev=2.39-0ubuntu8.13 libatomic1=14.2.0-4ubuntu2~24.04.2 python3 2>&1 | tail -5
ls /out/*.deb | wc -l
