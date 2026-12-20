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
set_property include_dirs [list $griddir $rtl] [current_fileset]
foreach f {wf_ram_v1.v wf_hdr_eng_v1.v wf_mut2_v10.v wf_mut2_v12.v wf_mut2_v13.v wf_bram_v1.v wf_mut2_v21.v wf_mut2_v22.v wf_mut2_v23.v wf_mut2_v24.v wf_mut2_v25.v wf_mut2_v26.v wf_mut2_v27.v wf_cell_v12.v wf_srcp_v3.v wf_sinkp_v5.v wf_mut2_v20.v wf_cell_v9.v wf_srcp_v2.v wf_sinkp_v4.v wf_sinkp_v2.v wf_mut2_v11.v wf_cell_v7.v wf_func_v5.v wf_cell_v5.v wf_cell_v4.v wf_func_v4.v wf_nodes_v4.v } { read_verilog -sv $rtl/$f }
read_verilog -sv $griddir/board_top_wfgrid.v
read_verilog -sv $griddir/board_uart_rx.v
read_verilog -sv $griddir/board_uart_tx.v
read_verilog -sv [file normalize ../../fpga/jtag_link_v2.v]
read_verilog -sv wfk7_bridge_v1.v
read_verilog -sv wfk7_top_v1.v
read_xdc wfk7_v1.xdc
synth_design -top wfk7_top_v1 -part $part -include_dirs [list $griddir $rtl]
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
