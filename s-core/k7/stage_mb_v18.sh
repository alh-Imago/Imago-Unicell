#!/bin/sh
# stage_mb_v18.sh - stage_mb_v17.sh plus sc_sys_v31, sc_block_v12, sc_top_k7_v24 (shared RAM up to 8192 words; ledger #1814).  Cloned from stage_mb_v17.sh (left as proven): the v30 / v11 / v23 files are still staged, a build uses the ones its Makefile names.
S_CORE=${S_CORE:-$HOME/Imago-Unicell-score/s-core}
cd "$(dirname "$0")" || exit 1
sh stage_mb_v17.sh > /dev/null || exit 1
for f in sc_sys_v31; do cp "$S_CORE/$f.v" "rtl/$f.sv" || exit 1; done
for f in sc_block_v12 sc_top_k7_v24; do cp "$S_CORE/fpga/$f.v" "rtl/$f.sv" || exit 1; done
ls rtl
