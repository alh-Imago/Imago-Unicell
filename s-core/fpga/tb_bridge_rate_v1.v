// tb_bridge_rate_v1.v (ledger #1824): jtag_link_v2 (window K, pacing RXGAP, FIFO FAW) feeding the real host_bridge_v13, with a host that follows jtagport.py's rules and sends a stream of
// 'M' word writes (7 bytes each).  The shared data RAM is a stub: after every 'M' it holds dh_busy high for DHB clocks (the bridge waits in EXEC for it and ignores bytes meanwhile).
// Counts the 'M' commands the bridge passes on (c_v) and checks each one's address and data against what was sent.  Loss or corruption shows as missing or wrong commands.
`timescale 1ns/1ps
module tb;
    parameter K = 32, RXGAP = 512, FAW = 9, DHB = 0, NCMD = 2000, GAP = 0;
    localparam W = 16 + 8*K;
    reg clk = 0; always #10 clk = ~clk;
    reg rst = 1;
    reg j_drck = 0, j_capture = 0, j_shift = 0, j_sel = 0, j_tdi = 0; wire j_tdo;
    wire [7:0] rb_data; wire rb_valid; wire [7:0] tb_data; wire tb_send, tb_busy; wire act;
    jtag_link_v2 #(.K(K), .RXGAP(RXGAP), .FAW(FAW)) lk(.clk(clk), .rst(rst), .j_drck(j_drck), .j_capture(j_capture), .j_shift(j_shift), .j_sel(j_sel), .j_tdi(j_tdi), .j_tdo(j_tdo),
        .rb_data(rb_data), .rb_valid(rb_valid), .tb_data(tb_data), .tb_send(tb_send), .tb_busy(tb_busy), .act(act));
    reg dh_busy = 0; integer hold = 0;
    wire c_v; wire [7:0] c_cmd; wire [63:0] c_a;
    host_bridge_v13 #(.NB(1)) br(.clk(clk), .rb_data(rb_data), .rb_valid(rb_valid), .tb_data(tb_data), .tb_send(tb_send), .tb_busy(tb_busy),
        .soft_rst(), .hold_o(), .blk(), .dh_q(32'd0), .dh_qv(1'b0), .dh_busy(dh_busy), .f_busy(1'b0), .f_init(1'b1), .f_cl(), .f_dly(), .f_inv(),
        .f_reinit(), .fh_acc(1'b1), .fh_ackv(1'b1), .fh_ackd(32'd0), .act_rx(), .act_tx(), .rd_byte(8'd0), .rd_cmd(), .rd_idx(), .rd_snap(), .rd_lat(),
        .c_v(c_v), .c_cmd(c_cmd), .c_a(c_a));
    // the stub RAM: busy for DHB clocks after each M that gets through
    always @(posedge clk) begin
        if (c_v && c_cmd == "M" && DHB > 0) begin dh_busy <= 1'b1; hold <= DHB; end
        else if (hold > 0) begin hold <= hold - 1; if (hold == 1) dh_busy <= 1'b0; end
    end
    integer ok = 0, wrong = 0;
    function [7:0] sbyte; input integer idx; integer n, f; reg [31:0] d; begin
        n = idx / 7; f = idx % 7; d = n * 32'h9E3779B1;
        case (f) 0: sbyte = "M"; 1: sbyte = n[7:0]; 2: sbyte = n[15:8]; 3: sbyte = d[7:0]; 4: sbyte = d[15:8]; 5: sbyte = d[23:16]; default: sbyte = d[31:24]; endcase end endfunction
    reg [31:0] dexp; integer nexp;
    always @(posedge clk) if (c_v && c_cmd == "M") begin
        nexp = ok + wrong; dexp = nexp * 32'h9E3779B1;
        if (c_a[15:0] == nexp[15:0] && c_a[47:16] == dexp) ok <= ok + 1; else wrong <= wrong + 1;
    end
    reg [W-1:0] wordout, rv; reg ready = 1; integer i, n, r, sent = 0, total, nscan = 0;
    task scan; input [W-1:0] w; begin
        j_sel = 1; repeat (6) @(posedge clk);
        j_capture = 1; repeat (4) @(posedge clk); j_capture = 0; repeat (4) @(posedge clk);
        j_shift = 1; repeat (4) @(posedge clk);
        for (i = 0; i < W; i = i + 1) begin
            j_tdi = w[i]; rv[i] = j_tdo; repeat (2) @(posedge clk); j_drck = 1; repeat (4) @(posedge clk); j_drck = 0; repeat (2) @(posedge clk);
        end
        j_shift = 0; repeat (6) @(posedge clk); j_sel = 0; repeat (GAP) @(posedge clk);
    end endtask
    initial begin
        total = NCMD * 7;
        repeat (20) @(posedge clk); rst = 0; repeat (20) @(posedge clk);
        scan({W{1'b0}} | (4'hA << 12)); scan({W{1'b0}} | (4'hA << 12));
        while (sent < total) begin
            n = ready ? ((total - sent) > K ? K : (total - sent)) : 0;
            wordout = (4'hA << 12) | n;
            for (r = 0; r < n; r = r + 1) wordout[16 + 8*r +: 8] = sbyte(sent + r);
            scan(wordout); nscan = nscan + 1;
            sent = sent + n; ready = rv[8];
        end
        repeat (4) scan((4'hA << 12));
        repeat (total * (RXGAP + 8 + DHB) + 4000) @(posedge clk);
        $display("K=%0d RXGAP=%0d FAW=%0d DHB=%0d: scans=%0d sent_cmds=%0d passed_on_ok=%0d wrong_or_misplaced=%0d missing=%0d", K, RXGAP, FAW, DHB, nscan, NCMD, ok, wrong, NCMD - ok - wrong);
        $finish;
    end
endmodule
