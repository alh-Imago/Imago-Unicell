// wf_loader_v4 - clone of wf_loader_v3 whose header order comes from a script (16 entries of 3 bits, value 7 = end,
// 5 or 6 = invalid and fails setup) instead of the fixed 0..4; v3 unchanged. Was: wf_loader_v3 - loader for the chain: NH headers (here 5), one at a time, indexed by hi (the sequencing
// value). Per header: arm the destination, launch the source, wait for got, halt, wait for lock,
// clr_all. Then start the data and wait for the sink. Same states and timeouts as wf_loader_v2.
module wf_loader_v4 #(parameter LIM = 200, DLIM = 3000)
  (input clk, input run_go, input [47:0] script,
   output cell_rst, output halt, output clr_all, output cfg_we, output start,
   output [4:0] go, output [4:0] ab, output [4:0] arm,
   input [4:0] got, input [4:0] lk, input dn_s,
   output reg busy, output reg fin, output reg setup_ok, output reg data_ok,
   output reg [15:0] t_setup, output reg [15:0] t_data);
  localparam S_IDLE = 0, S_RST = 1, S_RGAP = 2, S_CFG = 3, S_ARM = 4, S_GO = 5, S_GOT = 6, S_LOCK = 7,
             S_ABRT = 8, S_CLR1 = 9, S_CLR2 = 10, S_GAP = 11, S_START = 12, S_DATA = 13, S_SETTLE = 14, S_NEXT = 15;
  reg [3:0] st; reg [3:0] ptr; reg [11:0] tc; reg hdr_fail;
  wire [2:0] hi = script[3*ptr +: 3];                // the header index launched now
  wire bad_e = (hi == 3'd5) | (hi == 3'd6);
  wire end_e = (hi == 3'd7);
  wire in_hdr = (st == S_ARM) | (st == S_GO) | (st == S_GOT) | (st == S_LOCK) | (st == S_ABRT) | (st == S_CLR1);
  wire gotk = got[hi];
  wire lkd  = lk[hi];
  reg [4:0] hsel; always @* begin hsel = 5'd0; if (hi < 3'd5) hsel[hi] = 1'b1; end
  assign cell_rst = (st == S_RST);
  assign cfg_we   = (st == S_CFG);
  assign arm = in_hdr ? hsel : 5'd0;
  assign go  = (st == S_GO) ? hsel : 5'd0;
  assign ab  = (st == S_ABRT) ? hsel : 5'd0;
  assign halt    = (st == S_LOCK) | (st == S_ABRT) | (st == S_CLR1);
  assign clr_all = (st == S_CLR1);
  assign start   = (st == S_START);
  always @(posedge clk) begin
    fin <= 1'b0;
    case (st)
      S_IDLE: begin busy <= 1'b0; if (run_go) begin busy <= 1'b1; tc <= 12'd0; st <= S_RST; setup_ok <= 1'b0; data_ok <= 1'b0; end end
      S_RST:  begin tc <= tc + 1'b1; if (tc == 12'd3) begin tc <= 12'd0; st <= S_RGAP; end end
      S_RGAP: begin tc <= tc + 1'b1; if (tc == 12'd1) begin tc <= 12'd0; st <= S_CFG; end end
      S_CFG:  begin st <= S_NEXT; ptr <= 4'd0; hdr_fail <= 1'b0; t_setup <= 16'd0; end
      S_NEXT: begin
        if (bad_e) begin hdr_fail <= 1'b1; fin <= 1'b1; st <= S_IDLE; end
        else if (end_e) begin st <= S_START; t_data <= 16'd0; setup_ok <= 1'b1; end
        else st <= S_ARM;
      end
      S_ARM:  begin t_setup <= t_setup + 1'b1; st <= S_GO; end
      S_GO:   begin t_setup <= t_setup + 1'b1; tc <= 12'd0; st <= S_GOT; end
      S_GOT:  begin
        t_setup <= t_setup + 1'b1; tc <= tc + 1'b1;
        if (gotk) begin tc <= 12'd0; st <= S_LOCK; end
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
          if (hdr_fail) begin fin <= 1'b1; st <= S_IDLE; end
          else if (ptr == 4'd15) begin st <= S_START; t_data <= 16'd0; setup_ok <= 1'b1; end   // 16 entries, no end marker
          else begin ptr <= ptr + 1'b1; st <= S_NEXT; end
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
  initial begin st = S_IDLE; ptr = 0; tc = 0; busy = 0; fin = 0; setup_ok = 0; data_ok = 0; t_setup = 0; t_data = 0; hdr_fail = 0; end
endmodule
