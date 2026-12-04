#!/bin/sh
# stage_mb_v19.sh - stage_mb_v18.sh plus sc_top_k7_v25 (the same top with the link FIFO size FAW passed on, for a scan window other than 32 bytes; ledger #1825).  Cloned from stage_mb_v18.sh (left as proven): every earlier file is still staged, a build uses the ones its Makefile names.
S_CORE=${S_CORE:-$HOME/Imago-Unicell-score/s-core}
cd "$(dirname "$0")" || exit 1
sh stage_mb_v18.sh > /dev/null || exit 1
cp "$S_CORE/fpga/sc_top_k7_v25.v" rtl/sc_top_k7_v25.sv || exit 1
ls rtl
