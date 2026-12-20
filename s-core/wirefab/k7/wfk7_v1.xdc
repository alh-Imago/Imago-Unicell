# wfk7_v1.xdc (ledger #2122): pins of the wirefab on the YPCB-00338-1P1 (XC7K480T-FFG1156), from docs/man/kintex7-ypcb00338.xdc, same as s-core/k7/sc_k7_v1.xdc.
# Clock port SYS_CLK (AA28, 50 MHz), three LEDs (active high).  No other pins: the host link is the JTAG user register inside the chip.
set_property PACKAGE_PIN AA28 [get_ports SYS_CLK]
set_property IOSTANDARD LVCMOS18 [get_ports SYS_CLK]
set_property PACKAGE_PIN P30 [get_ports {led[0]}]
set_property PACKAGE_PIN M30 [get_ports {led[1]}]
set_property PACKAGE_PIN N30 [get_ports {led[2]}]
set_property IOSTANDARD LVCMOS18 [get_ports {led[0]}]
set_property IOSTANDARD LVCMOS18 [get_ports {led[1]}]
set_property IOSTANDARD LVCMOS18 [get_ports {led[2]}]
create_clock -period 20.000 -name SYS_CLK [get_ports SYS_CLK]
