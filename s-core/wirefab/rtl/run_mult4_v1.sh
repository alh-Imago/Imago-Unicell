#!/bin/sh
# ledger #1972: 4 x 4 multiplier (all 256 products) one plane (tb_mult4_v1) and two banks (tb_mult4_v2), sink stall 0 and 1, plus a negative control; writes rtl_results_v10.txt
cd "$(dirname "$0")" || exit 1
python3 gen_mult4_v1.py
M1="wf_mut_v2.v wf_cell_v4.v wf_func_v4.v wf_nodes_v4.v"; M2="wf_mut2_v4.v wf_cell_v5.v wf_cell_v4.v wf_func_v4.v wf_nodes_v4.v"
{
echo "# ledger #1972: serial-parallel multiplier S = X * Y, 4 x 4 bit, all 256 products per run (reset, tables, seven headers, data), every connection between touching cells"
for s in 0 1; do iverilog -g2012 -P tb.STALL=$s -o /tmp/m1.vvp -I. tb_mult4_v1.v $M1 && vvp /tmp/m1.vvp | grep RESULT; done
for s in 0 1; do iverilog -g2012 -P tb.STALL=$s -o /tmp/m2.vvp -I. tb_mult4_v2.v $M2 && vvp /tmp/m2.vvp | grep RESULT; done
echo "# negative control: expected value + 1 in the check, products 0..2, must FAIL"
sed 's/word_s !== xx \* yy/word_s !== xx * yy + 1/' tb_mult4_v2.v > /tmp/neg.v; iverilog -g2012 -P tb.XE=2 -P tb.YE=2 -o /tmp/neg.vvp -I. /tmp/neg.v $M2 && vvp /tmp/neg.vvp | grep RESULT
} | tee rtl_results_v10.txt
