#!/bin/sh
# ledger #1970/#1971: nodes in TOUCHING cells (tb_mut_grid_v2.v with pins next to the compute cell F at (6,3)); writes rtl_results_v9.txt
cd "$(dirname "$0")" || exit 1
run() { iverilog -g2012 "$@" -o /tmp/tt.vvp -I. tb_mut_grid_v2.v wf_mut_v2.v wf_cell_v4.v wf_func_v4.v wf_nodes_v4.v && vvp /tmp/tt.vvp | grep -E "RESULT|ERROR"; }
P() { echo "## $1"; shift; for m in 0 1; do for s in 0 1; do run -P tb.MODE=$m -P tb.STALL=$s "$@"; done; done; }
{
echo "# ledger #1971: pins in cells TOUCHING the compute cell F (6,3); A, B, S are each a neighbour of F (face directions 3/1/5, 0/2/4, 2/4/0); A, B, S not touching each other"
P "A(5,3) B(7,2) S(6,4)" -P tb.AQ=5 -P tb.AR=3 -P tb.BQ=7 -P tb.BR=2 -P tb.SQ=6 -P tb.SR=4
P "A(7,3) B(6,2) S(5,4)" -P tb.AQ=7 -P tb.AR=3 -P tb.BQ=6 -P tb.BR=2 -P tb.SQ=5 -P tb.SR=4
P "A(6,2) B(5,4) S(7,3)" -P tb.AQ=6 -P tb.AR=2 -P tb.BQ=5 -P tb.BR=4 -P tb.SQ=7 -P tb.SR=3
P "A(6,4) B(5,3) S(7,2)" -P tb.AQ=6 -P tb.AR=4 -P tb.BQ=5 -P tb.BR=3 -P tb.SQ=7 -P tb.SR=2
echo "# sources A and B touch each other as well as F: A(5,3) B(6,2), S(7,3)"
P "A(5,3) B(6,2) S(7,3)" -P tb.AQ=5 -P tb.AR=3 -P tb.BQ=6 -P tb.BR=2 -P tb.SQ=7 -P tb.SR=3
echo "# compute cell F touching compute cell G (tb_mut_touch_v1.v): S = (A op B) op C, A(5,3) B(6,4) F(6,3) G(7,3) C(7,2) S(8,3), all five headers lock; sum/xor is symmetric in A,B,C so this shows every edge locks, not which operand reached which cell"
runt() { iverilog -g2012 "$@" -o /tmp/tt2.vvp -I. tb_mut_touch_v1.v wf_mut_v2.v wf_cell_v4.v wf_func_v4.v wf_nodes_v4.v && vvp /tmp/tt2.vvp | grep -E "RESULT|ERROR"; }
for m in 0 1; do for s in 0 1; do runt -P tb.MODE=$m -P tb.STALL=$s; done; done
} | tee rtl_results_v9.txt
