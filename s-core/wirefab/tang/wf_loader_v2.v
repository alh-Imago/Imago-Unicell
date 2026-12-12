// wf_loader_v2 - the wirefab LOADER as a small state machine: the only thing that starts a
// header, so two headers can never collide. One run = reset the fabric, write the compute cell's
// two truth tables, then work through a header sequence (the "sequencing value" hi = 0, 1, 2:
// A -> F.a, B -> F.b, F -> S); for each header: arm the destination port, launch the source,
// wait for the destination to answer (got), raise halt, wait for the lock, pulse clr_all.
// Then start the data and wait for the sink. Header and data time-outs are counted here.
module wf_loader_v2 #(parameter LIM = 200, DLIM = 3000)
  (input clk, input run_go,
   output cell_rst, output halt, output clr_all, output cfg_we, output start,
   output go_a, output go_b, output go_f, output ab_a, output ab_b, output ab_f,
   output arm_fa, output arm_fb, output arm_s,
   input got_fa, input got_fb, input hdr_s, input lk_a, input lk_b, input lk_f, input dn_s,
   output reg busy, output reg fin, output reg setup_ok, output reg data_ok,
   output reg [15:0] t_setup, output reg [15:0] t_data);
  localparam S_IDLE = 0, S_RST = 1, S_RGAP = 2, S_CFG = 3, S_ARM = 4, S_GO = 5, S_GOT = 6, S_LOCK = 7,
             S_ABRT = 8, S_CLR1 = 9, S_CLR2 = 10, S_GAP = 11, S_START = 12, S_DATA = 13, S_SETTLE = 14;
  reg [3:0] st; reg [1:0] hi; reg [11:0] tc; reg hdr_fail;
  wire in_hdr = (st == S_ARM) | (st == S_GO) | (st == S_GOT) | (st == S_LOCK) | (st == S_ABRT) | (st == S_CLR1);
  wire got  = (hi == 0) ? got_fa : (hi == 1) ? got_fb : hdr_s;
  wire lkd  = (hi == 0) ? lk_a   : (hi == 1) ? lk_b   : lk_f;
  assign cell_rst = (st == S_RST);
  assign cfg_we   = (st == S_CFG);
  assign arm_fa = in_hdr & (hi == 0);
  assign arm_fb = in_hdr & (hi == 1);
  assign arm_s  = in_hdr & (hi == 2);
  assign go_a = (st == S_GO) & (hi == 0);
  assign go_b = (st == S_GO) & (hi == 1);
  assign go_f = (st == S_GO) & (hi == 2);
  assign ab_a = (st == S_ABRT) & (hi == 0);
  assign ab_b = (st == S_ABRT) & (hi == 1);
  assign ab_f = (st == S_ABRT) & (hi == 2);
  assign halt    = (st == S_LOCK) | (st == S_ABRT) | (st == S_CLR1);
  assign clr_all = (st == S_CLR1);
  assign start   = (st == S_START);

  always @(posedge clk) begin
    fin <= 1'b0;
    case (st)
      S_IDLE: begin busy <= 1'b0; if (run_go) begin busy <= 1'b1; tc <= 12'd0; st <= S_RST; setup_ok <= 1'b0; data_ok <= 1'b0; end end
      S_RST:  begin tc <= tc + 1'b1; if (tc == 12'd3) begin tc <= 12'd0; st <= S_RGAP; end end
      S_RGAP: begin tc <= tc + 1'b1; if (tc == 12'd1) begin tc <= 12'd0; st <= S_CFG; end end
      S_CFG:  begin st <= S_ARM; hi <= 2'd0; hdr_fail <= 1'b0; t_setup <= 16'd0; end
      S_ARM:  begin t_setup <= t_setup + 1'b1; st <= S_GO; end
      S_GO:   begin t_setup <= t_setup + 1'b1; tc <= 12'd0; st <= S_GOT; end
      S_GOT:  begin
        t_setup <= t_setup + 1'b1; tc <= tc + 1'b1;
        if (got) begin tc <= 12'd0; st <= S_LOCK; end
        else if (tc >= LIM) begin hdr_fail <= 1'b1; tc <= 12'd0; st <= S_ABRT; end
      end
      S_LOCK: begin
        t_setup <= t_setup + 1'b1; tc <= tc + 1'b1;
        if (lkd) st <= S_CLR1;
        else if (tc >= LIM) begin hdr_fail <= 1'b1; st <= S_ABRT; end
      end
      S_ABRT: begin t_setup <= t_setup + 1'b1; st <= S_CLR1; end
      S_CLR1: begin t_setup <= t_setup + 1'b1; st <= S_CLR2; end
      S_CLR2: begin t_setup <= t_setup + 1'b1; tc <= 12'd0; st <= S_GAP; end
      S_GAP:  begin
        t_setup <= t_setup + 1'b1; tc <= tc + 1'b1;
        if (tc == 12'd1) begin
          tc <= 12'd0;
          if (hdr_fail) begin fin <= 1'b1; st <= S_IDLE; end          // setup failed: report
          else if (hi == 2'd2) begin st <= S_START; t_data <= 16'd0; setup_ok <= 1'b1; end
          else begin hi <= hi + 1'b1; st <= S_ARM; end
        end
      end
      S_START: begin tc <= 12'd0; st <= S_DATA; end
      S_DATA: begin
        t_data <= t_data + 1'b1; tc <= tc + 1'b1;
        if (dn_s) begin tc <= 12'd0; data_ok <= 1'b1; st <= S_SETTLE; end
        else if (tc >= DLIM) begin tc <= 12'd0; st <= S_SETTLE; end
      end
      S_SETTLE: begin tc <= tc + 1'b1; if (tc == 12'd60) begin fin <= 1'b1; st <= S_IDLE; end end
      default: st <= S_IDLE;
    endcase
  end
  initial begin st = S_IDLE; hi = 0; tc = 0; busy = 0; fin = 0; setup_ok = 0; data_ok = 0; t_setup = 0; t_data = 0; hdr_fail = 0; end
endmodule
