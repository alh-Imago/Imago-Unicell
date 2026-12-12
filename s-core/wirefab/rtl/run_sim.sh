#!/bin/sh
# Simulate the wirefab hex-grid testbench (needs iverilog). Writes rtl_results_v1.txt.
cd "$(dirname "$0")" || exit 1
run() { iverilog -g2012 "$@" -o /tmp/wf_tb.vvp -I. tb_wirefab.v wf_cell.v wf_nodes.v && vvp /tmp/wf_tb.vvp | grep -E "RESULT|ERROR"; }
{
echo "# XOR (mode 0) and 33-bit serial adder (mode 1), headers launched one at a time by the loader, 5 data seeds"
for s in 1 2 3 4 5; do run -P tb.MODE=0 -P tb.SEED=$s; run -P tb.MODE=1 -P tb.SEED=$s; done
echo "# backpressure: sink accepts every other clock"
run -P tb.MODE=0 -P tb.STALL=1; run -P tb.MODE=1 -P tb.STALL=1
echo "# no scheduling: all three headers launched in the same clock"
for s in 1 2 3; do run -P tb.MODE=1 -P tb.SERIAL=0 -P tb.SEED=$s; done
} | tee rtl_results_v1.txt
