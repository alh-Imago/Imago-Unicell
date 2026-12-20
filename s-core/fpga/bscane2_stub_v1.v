// bscane2_stub_v1.v: an idle BSCANE2 for simulations in which the JTAG host link is not used (the S-Core far RAM is loaded through the back door).
module BSCANE2 #(parameter JTAG_CHAIN = 1) (output CAPTURE, DRCK, RESET, RUNTEST, SEL, SHIFT, TCK, TDI, TMS, UPDATE, input TDO);
    assign CAPTURE = 0; assign DRCK = 0; assign SEL = 0; assign SHIFT = 0; assign TDI = 0; assign UPDATE = 0; assign RESET = 0; assign RUNTEST = 0; assign TCK = 0; assign TMS = 0;
endmodule
