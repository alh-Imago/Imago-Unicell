#!/bin/sh
# stage_mb_v17.sh - stage_mb_v16.sh plus sc_sys_v30, sc_block_v11, sc_top_k7_v23 (the ht line: fusion wider than the block; ledger #1690).  Cloned from stage_mb_v16.sh (left as proven).
S_CORE=${S_CORE:-$HOME/Imago-Unicell-score/s-core}
cd "$(dirname "$0")" || exit 1
sh stage_mb_v16.sh > /dev/null || exit 1
for f in sc_sys_v30; do cp "$S_CORE/$f.v" "rtl/$f.sv" || exit 1; done
for f in sc_block_v11 sc_top_k7_v23; do cp "$S_CORE/fpga/$f.v" "rtl/$f.sv" || exit 1; done
ls rtl
