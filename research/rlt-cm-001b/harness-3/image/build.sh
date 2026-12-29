#!/bin/sh
# Rebuild the sandbox image. usage: build.sh CONTEXT_DIR   (needs docker; the fetch steps need network, the build does not)
set -eu
here=$(cd "$(dirname "$0")" && pwd); C=$1; CA=${CA_BUNDLE:-/etc/ssl/certs/ca-certificates.crt}
mkdir -p "$C/debs" "$C/rust" "$C/wheels"; cd "$C"
if ! sha256sum -c --quiet "$here/context.lock" 2>/dev/null; then
  docker run --rm --network host -e https_proxy="${https_proxy:-}" -v "$CA:/ca.crt:ro" -v "$C/debs:/out" -v "$here/fetch-debs.sh:/f.sh:ro" \
    ubuntu@sha256:2cdbdced2e493da98397988c0b9d4da21e8d4e4294a9bda51ee17d2df95e246a bash /f.sh
  rm -rf debs/partial debs/lock
  for f in rustc rust-std; do curl -fsS -o "rust/$f-nightly-x86_64-unknown-linux-gnu.tar.xz" "https://static.rust-lang.org/dist/2025-09-10/$f-nightly-x86_64-unknown-linux-gnu.tar.xz"; done
  while read -r h f u; do curl -fsS -o "wheels/$f" "$u"; done < "$here/wheels.lock"
fi
sha256sum -c --quiet "$here/context.lock"
[ "$(find debs rust wheels -type f | wc -l)" = "$(wc -l < "$here/context.lock")" ] || { echo "unlisted file in context"; exit 1; }
docker buildx build --no-cache --provenance=false --build-arg SOURCE_DATE_EPOCH=1766800000 -f "$here/Dockerfile" \
  --output type=image,name=rlt-cm-001b:candidate,rewrite-timestamp=true,store=true .
docker image inspect --format '{{.Id}}' rlt-cm-001b:candidate
