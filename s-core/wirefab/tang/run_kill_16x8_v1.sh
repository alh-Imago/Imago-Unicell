#!/bin/bash
# run_kill_16x8_v1.sh (ledger #2134): the six kill suites on the 16 x 8 full-feature card, ONE AT A TIME.
# Stops at the first suite that does not PASS. Waits for Enter between suites so you can paste the output.
# Use:  bash run_kill_16x8_v1.sh /dev/pts/3      (the port the proxy printed)
PORT="$1"
if [ -z "$PORT" ] || [ ! -e "$PORT" ]; then echo "port '$PORT' does not exist: start the proxy and use the port it printed"; exit 2; fi
cd "$(dirname "$0")" || exit 2
for S in wfcellstate_card_16x8_v1 wfretry_card_16x8_v1 wffailmap_card_16x8_v1 wffail_card_16x8_v1 wfreseq_card_16x8_v1 wfreseq_card_v2_16x8_v1; do
  echo; echo "######## $S"
  python3 $S.py "$PORT"; rc=$?
  if [ $rc -ne 0 ]; then echo "######## $S did NOT pass (exit $rc): stopping here, paste the output"; exit $rc; fi
  echo "######## $S passed. Press Enter for the next suite (Ctrl-C to stop)"; read -r _
done
echo; echo "######## all six passed"
