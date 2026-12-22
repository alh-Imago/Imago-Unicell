# run_vivado_wfk7_fused_v11.tcl (ledger #2215): v10 (left as it ran, #2214) for the TIME-CODE build (wfk7_fused_top_v11, rtl/wf_hexn_gps_v3.v + rtl/hexn_l1/*.v). Same SAFETY rule: .bit only if WNS >= 0, WHS >= 0 and no unrouted nets.
# run_vivado_wfk7_fused_v10.tcl (ledger #2211): v9 (left as is) for the GPS CHAIN build (wfk7_fused_top_v10, rtl/wf_hexn_gps_v2.v + rtl/hexn_l1/*.v). Same SAFETY rule: .bit only if WNS >= 0, WHS >= 0 and no unrouted nets.
# run_vivado_wfk7_fused_v9.tcl (ledger #2201): v8 (left as is) for the HEX-N DETECTOR build (wfk7_fused_top_v9, wf_hexn_adapter_v2 + rtl/hexn_l1/*.v, grid from gen_grid_v53 --ram10 --rsel 4). Same SAFETY rule: .bit only if WNS >= 0, WHS >= 0, no unrouted nets.
# run_vivado_wfk7_fused_v8.tcl (ledger #2191): v7 (left as is) for the ROUTE MEMORY build (wfk7_fused_top_v8, wf_det_adapter_v4, grid from gen_grid_v51). Same SAFETY rule: .bit only if WNS >= 0, WHS >= 0, no unrouted nets.
# run_vivado_wfk7_fused_v7.tcl (ledger #2182): run_vivado_wfk7_fused_v6.tcl (left as is) for the GRID-SIDE STREAM LOOP build (wfk7_fused_top_v8, wf_det_adapter_v4, grid from gen_grid_v49 --loop 0). Same SAFETY rule: .bit only if WNS >= 0, WHS >= 0, no unrouted nets.
# run_vivado_wfk7_fused_v6.tcl (ledger #2173): run_vivado_wfk7_fused_v5.tcl (left as is) for the RUN-TIME BANK build (wfk7_fused_top_v8, wf_det_adapter_v4; the grid is the one of v5). Same SAFETY rule: .bit only if WNS >= 0, WHS >= 0, no unrouted nets.
# run_vivado_wfk7_fused_v5.tcl (ledger #2171): run_vivado_wfk7_fused_v4.tcl (left as is) for the DETECTOR-IN-FRONT build (wfk7_fused_top_v8, grid from gen_grid_v48 --ports2, wf_det_adapter_v4). Same SAFETY rule: .bit only if WNS >= 0, WHS >= 0, no unrouted nets.
# run_vivado_wfk7_fused_v4.tcl (ledger #2157): run_vivado_wfk7_fused_v3.tcl (left as is) for the JOB SEQUENCING build (wfk7_fused_top_v8, grid from gen_grid_v44 --auto, sc_top_k7_fused_v4, wf_sc_adapter_v3). Same SAFETY rule: .bit only if WNS >= 0, WHS >= 0, no unrouted nets.
# run_vivado_wfk7_fused_v4.tcl (ledger #2151): run_vivado_wfk7_fused_v2.tcl (left as is) for the AUTONOMOUS RETURN build (wfk7_fused_top_v8, grid from gen_grid_v42 --auto). Same SAFETY rule: .bit only if WNS >= 0, WHS >= 0, no unrouted nets.
# run_vivado_wfk7_fused_v4.tcl (ledger #2149): run_vivado_wfk7_fused_v1.tcl (left as is) for the STREAM build (wfk7_fused_top_v8, grid from gen_grid_v41 --stream --sharedbuf, sc_top_k7_fused_v3, wf_sc_adapter_v2). Same SAFETY rule: the .bit is written only if WNS >= 0, WHS >= 0 and no unrouted nets.
# run_vivado_wfk7_fused_v4.tcl (ledger #2146): run_vivado_wfk7_v4.tcl (left as is) for the FIRST FUSED BUILD (wfk7_fused_top_v8: wirefab grid made with gen_grid_v40 --ports + the S-Core ht2s8u32n2i1024 recipe + the adapter). Same SAFETY rule: the bitstream is written ONLY if timing is met (WNS >= 0, WHS >= 0, no unrouted nets); otherwise NO .bit and nothing may be loaded.
# Run from s-core/wirefab/k7:   vivado -mode batch -source run_vivado_wfk7_fused_v4.tcl -tclargs GRIDDIR NAME
# run_vivado_wfk7_v4.tcl (ledger #2136): run_vivado_wfk7_v3.tcl (left as is) that also reads rtl/wf_ram_v2.v (the 1024-word RAM of gen_grid_v39 --ram10).
# run_vivado_wfk7_v4.tcl (ledger #2125): v2 (left as it is) with wfk7_bridge_v2 / wfk7_top_v2 (grid -> PC FIFO).
# run_vivado_wfk7_v2.tcl (ledger #2123): v1 (left as it is) with the sources copied into the output folder with the line "`default_nettype none" turned into "`default_nettype wire":
# Vivado refuses the port macro of the cells (input clk, ... without "wire") under that directive; yosys and iverilog accept it.  The originals are not touched.
# run_vivado_wfk7_v1.tcl (ledger #2122) - Vivado batch build of the wirefab on the Kintex card.  UNTESTED (written without a Vivado here).
# Run from s-core/wirefab/k7:   vivado -mode batch -source run_vivado_wfk7_v1.tcl -tclargs GRIDDIR NAME 2>&1 | tee vivado_NAME.log
#   GRIDDIR = a folder made by tang/gen_grid_v36.py (holds board_top_wfgrid.v and the wf_ports*.vh); NAME = the build name (output goes to vivado_out_NAME/).
# SAFETY: the bitstream is written ONLY if routing finished with no unrouted nets and WNS >= 0 and WHS >= 0 (timing met).  Otherwise the script stops WITHOUT a .bit file
# (a bitstream that failed timing must never be loaded: it damaged the card before).  The .bit is loaded into SRAM only, never into the flash.
set griddir [file normalize [lindex $argv 0]]
set name [lindex $argv 1]
set rtl [file normalize ../rtl]
set out vivado_out_$name
file mkdir $out
set part xc7k480tffg1156-1
set cp $out/src
file mkdir $cp
proc wfcopy {src dstdir} {
    set fh [open $src]; set txt [read $fh]; close $fh
    regsub -all {`default_nettype none} $txt {`default_nettype wire} txt
    set dst $dstdir/[file tail $src]
    set fo [open $dst w]; puts -nonewline $fo $txt; close $fo
    return $dst
}
foreach f [glob $rtl/*.vh $griddir/*.vh] { wfcopy $f $cp }
set_property include_dirs [list $cp] [current_fileset]
foreach f {wf_ram_v1.v wf_ram_v2.v wf_hdr_eng_v1.v wf_mut2_v10.v wf_mut2_v12.v wf_mut2_v13.v wf_bram_v1.v wf_mut2_v21.v wf_mut2_v22.v wf_mut2_v23.v wf_mut2_v24.v wf_mut2_v25.v wf_mut2_v26.v wf_mut2_v27.v wf_cell_v12.v wf_srcp_v3.v wf_sinkp_v5.v wf_mut2_v20.v wf_cell_v9.v wf_srcp_v2.v wf_sinkp_v4.v wf_sinkp_v2.v wf_mut2_v11.v wf_cell_v7.v wf_func_v5.v wf_cell_v5.v wf_cell_v4.v wf_func_v4.v wf_nodes_v4.v } { read_verilog -sv [wfcopy $rtl/$f $cp] }
read_verilog -sv [wfcopy $griddir/board_top_wfgrid.v $cp]
read_verilog -sv [wfcopy $griddir/board_uart_rx.v $cp]
read_verilog -sv [wfcopy $griddir/board_uart_tx.v $cp]
read_verilog -sv [wfcopy [file normalize ../../fpga/jtag_link_v2.v] $cp]
read_verilog -sv [wfcopy wfk7_bridge_v2.v $cp]
foreach f {uc_core_v2w.v sc_sys_v30.v fit_search_tree_v2.v uc_unity32.v uc_unitm32.v} { read_verilog -sv [wfcopy [file normalize ../../$f] $cp] }
foreach f {host_bridge_v13.v blk_rd_v2.v blk_cmd_v1.v farram_bram_v2.v far_copy.v batch_seq_v2.v far_arb.v sc_block_v11.v sc_top_k7_fused_v4.v} { read_verilog -sv [wfcopy [file normalize ../../fpga/$f] $cp] }
read_verilog -sv [wfcopy $rtl/wf_sc_adapter_v3.v $cp]
foreach f [lsort [glob $rtl/hexn_l1/*.v]] { read_verilog -sv [wfcopy $f $cp] }
read_verilog -sv [wfcopy $rtl/wf_hexn_gps_v3.v $cp]
read_verilog -sv [wfcopy wfk7_fused_top_v11.v $cp]
read_xdc wfk7_v1.xdc
synth_design -top wfk7_fused_top_v11 -part $part -include_dirs [list $cp]
report_utilization -file $out/utilization_synth.txt
opt_design
place_design
report_utilization -file $out/utilization_placed.txt
route_design
report_utilization -file $out/utilization_routed.txt
report_timing_summary -file $out/timing_summary.txt
report_route_status -file $out/route_status.txt
write_checkpoint -force $out/routed.dcp
set wns [get_property SLACK [get_timing_paths -max_paths 1 -setup]]
set whs [get_property SLACK [get_timing_paths -max_paths 1 -hold]]
set unrouted [llength [get_nets -hier -filter {ROUTE_STATUS == UNROUTED}]]
puts "wfk7: WNS $wns  WHS $whs  unrouted nets $unrouted"
if {$wns eq "" || $whs eq "" || $wns < 0 || $whs < 0 || $unrouted > 0} {
    puts "wfk7: TIMING NOT MET (or nets unrouted): NO BITSTREAM WRITTEN.  Do not load anything."
    exit 2
}
write_bitstream -force $out/$name.bit
puts "wfk7: timing met, safe to load (SRAM only): $out/$name.bit"
