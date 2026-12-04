"""test_dsh_harness_v2.py (ledger #1814): test_dsh_harness_v1.py (left as proven) for the v24 chain (sc_top_k7_v24, sc_block_v12, sc_sys_v31).  Original: Harness for test_dsh_sim_v1.py (ledger #1794): builds fpga/tb_k7mb_v3.v with the level-6 top (sc_top_k7_v23, sc_block_v11, sc_sys_v30, far_arb,
host_bridge_v13, jtag_link_v2, two-bank far RAM farram_bram_v2) for NB blocks of S slices with the shared RAM DSH words (and SHL).  Needs iverilog."""
import os, sys, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
FPGA = os.path.join(HERE, 'fpga')
import test_k7_harness as K
Script = K.Script
def build(tag='dsh', NB=1, S=4, DSH=256, IMW=128, ULW=2, NU=1, SHL=14, FAR_AW=16):
    if not shutil.which('iverilog'): print('SKIP: iverilog not installed'); sys.exit(1)
    exe = os.path.join(HERE, '%s_nb%d_s%d_d%d.vvp' % (tag, NB, S, DSH))
    files = ['tb_k7mb_v3.v', 'sc_top_k7_v24.v', 'sc_block_v12.v', 'far_arb.v', 'jtag_link_v2.v', 'host_bridge_v13.v', 'blk_rd_v2.v', 'blk_cmd_v1.v', 'farram_bram_v2.v', 'batch_seq_v2.v', 'far_copy.v']
    srcs = [os.path.join(FPGA, f) for f in files] + [os.path.join(HERE, f) for f in ('sc_sys_v31.v', 'fit_search_tree_v2.v', 'uc_core_v2w.v', 'uc_unity%d.v' % (1 << ULW), 'uc_unitm%d.v' % (1 << ULW))]
    subprocess.run(['iverilog', '-g2012', '-Ptb_k7mb_v3.NB=%d' % NB, '-Ptb_k7mb_v3.S=%d' % S, '-Ptb_k7mb_v3.DSH=%d' % DSH, '-Ptb_k7mb_v3.IMW=%d' % IMW, '-Ptb_k7mb_v3.ULW=%d' % ULW,
                    '-Ptb_k7mb_v3.NU=%d' % NU, '-Ptb_k7mb_v3.SHL=%d' % SHL, '-Ptb_k7mb_v3.FAR_AW=%d' % FAR_AW, '-o', exe] + srcs, check=True)
    return exe
def run(exe, sc, tag='dsh', maxcyc=400_000_000): return K.run(exe, sc, tag=tag, maxcyc=maxcyc)
