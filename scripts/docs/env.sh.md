REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)" finds the absolute path of the root regardless of whatever directory it was run in
${BASH_SOURCE[0]} finds the name of the script file itself , if you ran source scripts/env.sh, it catches scripts/env.sh
dirname "..." removes the name of the file and finds the parent folder, here its scripts
"$(dirname ...)/.." appends with /.. that makes it the root, scripts/..
cd "   " &&pwd moves into that directory, pwd pastes full forward path users/home/you/ibex-ml-dv, pwd runs only if the cd operation was successful
"$( ... )" means run everything inside and use the printed path as value, it is assigned to REPO so $REPO gives the root directory of folder

export REPO ensures that all child processes run by shell has access to the repo root location

[ -f "$REPO/venv/bin/activate" ] && source "$REPO/venv/bin/activate" first command checks the availability of activate script at location $REPO/venv/bin/activate, if found only does it run the source location to run the activate script 

export PATH="$REPO/tools/bin:$PATH", again $path gets the path to the bin, and it holds the, spike, spike disassembler, spike-log-parser etc, bunch of spike tools so its used enxtensively exclusively in external environments which needs an export

export SPIKE_PATH="$REPO/tools/bin" basically same stuff, spike is inside bin so its path is made global for use by other files calling spike