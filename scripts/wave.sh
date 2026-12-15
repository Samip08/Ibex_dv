#!/usr/bin/env bash
# usage: scripts/wave.sh out/sim.fst   -- opens GTKWave with the saved layout and the disassembly filter
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$REPO/scripts/env.sh"
tmp="$(mktemp --suffix=.gtkw)"
# the saved layout stores an absolute path to the filter; rewrite it for this machine
sed -E "s#[^[:space:]\"]*dasm_filter\.py#$REPO/scripts/dasm_filter.py#g" "$REPO/scripts/ibex_view.gtkw" > "$tmp"
gtkwave "${1:?usage: $0 waveform.fst}" "$tmp"
