#!/bin/sh
# Simulate the v2 (one header at a time, no ids) testbench. Writes rtl_results_v2.txt.
cd "$(dirname "$0")" || exit 1
run() { iverilog -g2012 "$@" -o /tmp/wf_tb2.vvp -I. tb_wirefab_v2.v wf_cell_v2.v wf_nodes_v2.v && vvp /tmp/wf_tb2.vvp | grep -E "RESULT|ERROR"; }
{
echo "# v2: XOR (mode 0) and 33-bit serial adder (mode 1), loader launches one header at a time, 5 data seeds"
for s in 1 2 3 4 5; do run -P tb.MODE=0 -P tb.SEED=$s; run -P tb.MODE=1 -P tb.SEED=$s; done
echo "# backpressure: sink accepts every other clock"
run -P tb.MODE=0 -P tb.STALL=1; run -P tb.MODE=1 -P tb.STALL=1
} | tee rtl_results_v2.txt
