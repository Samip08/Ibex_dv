# source this in every new terminal:  source scripts/env.sh
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export REPO
[ -f "$REPO/venv/bin/activate" ] && source "$REPO/venv/bin/activate"
export PATH="$REPO/tools/bin:$PATH"
export SPIKE_PATH="$REPO/tools/bin"
export SPIKE_PATH="$REPO/tools/bin"
