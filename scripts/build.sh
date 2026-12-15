#!/usr/bin/env bash
# usage: scripts/build.sh src/src      (folder containing the program's Makefile)
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$REPO/scripts/env.sh"
make -C "${1:?usage: $0 <program folder>}" ARCH="${ARCH:-rv32im_zicsr}" "${@:2}"
