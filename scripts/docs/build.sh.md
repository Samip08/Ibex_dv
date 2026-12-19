* #!/usr/bin/env bash, tells the shell to run this script using bash

* usage: scripts/build.sh src/src      (folder containing the program's Makefile)
converts Test_source.S to a .elf file that can be run directly

* REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
for finding the entire path for the repo root

* source "$REPO/scripts/env.sh" sources the env so it has idea about location of the file to be built

make -C "${1:?usage: $0 <program folder>}" ARCH="${ARCH:-rv32im_zicsr}" "${@:2}"
- C dir flag just tells you to go into that directory which is here $REPO/src which holds the makefile, that has the gcc commands and flags. the 1:?usage :$0 checks into the program folder if missing if not prints the directory which it cd into, further it runs ARCH="${ARCH:-rv32im_zicsr}" "${@:2}" which is the build command for converting .S to .elf
