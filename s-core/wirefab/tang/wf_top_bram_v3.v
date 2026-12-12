// wf_top_bram_v3 - clone of wf_top_bram_v2 (unchanged) with LAYOUT 2 = node positions given by the parameters PAQ..PSR (any placement, for simulation and builds). Was: wf_top_bram_v2 - clone of wf_top_bram (unchanged) with the any-face fabric and a LAYOUT parameter. Was: wf_top_bram - chain fabric driven from a block-RAM script over the UART (Tang Nano 20K).
// Host protocol (115200 8N1, binary), every command answers:
//   'P'                  -> 'P'
//   'W' addr n d0..dn-1  -> '.'          write n bytes into the RAM from addr
//   'R' addr n           -> n bytes      read n bytes from addr
//   'G'                  -> 'G' status   run the script once; status bit0 setup ok, bit1 data ok, bit2 a cell left locked/marked
// RAM map (bytes): 00..0F script, one header index per byte (0..4, 7 = end; launched in this order):
//   0 A->F1.a  1 B->F1.b  2 F1->F2.a  3 C->F2.b  4 F2->S
// 10 F1 output table, 11 F1 next-state table, 12 F2 output table, 13 F2 next-state table (XOR 3C 00, adder 96 E8)
// 20..24 word A, 28..2C word B, 30..34 word C (33 bits, little endian, bit 32 = bit 0 of the fifth byte)
// results, written by the run: 40..44 sink word, 48 status, 4A..4B setup clocks, 4C..4D data clocks (little endian)
module wf_top_bram_v3 #(parameter W = 12, H = 8, N = 33, CLKDIV = 234, LAYOUT = 0,
   PAQ = 1, PAR = 2, PBQ = 1, PBR = 5, PCQ = 5, PCR = 6, PF1Q = 4, PF1R = 3, PF2Q = 7, PF2R = 3, PSQ = 10, PSR = 3)
  (input BOARD_CLK, input UART_RX, output UART_TX,
   output LED0_N, output LED1_N, output LED2_N, output LED3_N, output LED4_N, output LED5_N);
  wire clk = BOARD_CLK;
  reg [7:0] por = 8'd0; wire por_done = &por;
  always @(posedge clk) if (!por_done) por <= por + 1'b1;

  // ---- single-port RAM (block RAM: synchronous read) ----
`ifdef WF_BLOCK_RAM
  (* ram_style = "block" *) reg [7:0] mem [0:255];
`else
  reg [7:0] mem [0:255];
`endif
  reg [7:0] rdata;
  reg [7:0] addr_h, wd_h, n_h; reg we_h;
  reg [7:0] addr_e, wd_e; reg we_e; reg eng_busy;
  wire [7:0] ra = eng_busy ? addr_e : addr_h;
  wire [7:0] rw = eng_busy ? wd_e : wd_h;
  wire       rwe = eng_busy ? we_e : we_h;
  always @(posedge clk) begin if (rwe) mem[ra] <= rw; rdata <= mem[ra]; end

  // ---- UART ----
  wire rx_valid; wire [7:0] rx_data; wire tx_busy; reg send = 1'b0; reg [7:0] tx_d = 8'd0;
  wf_uart_rx #(.CLKDIV(CLKDIV)) urx (.clk(clk), .rx(UART_RX), .valid(rx_valid), .data(rx_data));
  wf_uart_tx #(.CLKDIV(CLKDIV)) utx (.clk(clk), .data(tx_d), .send(send), .busy(tx_busy), .tx(UART_TX));
  reg tx_req = 1'b0; reg [7:0] tx_byte = 8'd0;
  wire tx_free = ~tx_req & ~tx_busy & ~send;

  // ---- fabric and loader ----
  reg [47:0] scr = {16{3'd7}}; reg [7:0] c1_tto = 8'd0, c1_ttn = 8'd0, c2_tto = 8'd0, c2_ttn = 8'd0;
  reg [N-1:0] word_a = 0, word_b = 0, word_c = 0;
  reg run_go = 1'b0;
  wire fin, busy, setup_ok, data_ok; wire [15:0] t_setup, t_data;
  wire cell_rst, halt, clr_all, cfg_we, start, dn_s, leak_any;
  wire [4:0] go, ab, arm, got, lk; wire [N-1:0] word_s;
  wf_loader_v4 loader (.clk(clk), .run_go(run_go), .script(scr), .cell_rst(cell_rst), .halt(halt), .clr_all(clr_all),
     .cfg_we(cfg_we), .start(start), .go(go), .ab(ab), .arm(arm), .got(got), .lk(lk), .dn_s(dn_s),
     .busy(busy), .fin(fin), .setup_ok(setup_ok), .data_ok(data_ok), .t_setup(t_setup), .t_data(t_data));
  // LAYOUT 0: the layout that ran on the card (sources west, sink east). LAYOUT 1: operands arrive from other sides, the sink is in the far
  // west; not possible with the fixed faces of wf_func_v2. Positions: A B C F1 F2 S as (q, r).
  localparam AQ = (LAYOUT == 2) ? PAQ : LAYOUT ? 7 : 1,  AR = (LAYOUT == 2) ? PAR : LAYOUT ? 6 : 2,  BQ = (LAYOUT == 2) ? PBQ : LAYOUT ? 5 : 1,  BR = (LAYOUT == 2) ? PBR : LAYOUT ? 0 : 5,  CQ = (LAYOUT == 2) ? PCQ : LAYOUT ? 10 : 5, CR = (LAYOUT == 2) ? PCR : 6;
  localparam F1Q = (LAYOUT == 2) ? PF1Q : LAYOUT ? 5 : 4, F1R = (LAYOUT == 2) ? PF1R : 3, F2Q = (LAYOUT == 2) ? PF2Q : LAYOUT ? 8 : 7, F2R = (LAYOUT == 2) ? PF2R : 3, SQ = (LAYOUT == 2) ? PSQ : LAYOUT ? 1 : 10, SR = (LAYOUT == 2) ? PSR : 3;
  wf_fabric_v4 #(.W(W), .H(H), .N(N), .AQ(AQ), .AR(AR), .BQ(BQ), .BR(BR), .CQ(CQ), .CR(CR),
                 .F1Q(F1Q), .F1R(F1R), .F2Q(F2Q), .F2R(F2R), .SQ(SQ), .SR(SR)) fabric (.clk(clk), .rst(cell_rst | ~por_done), .halt(halt), .clr_all(clr_all),
     .start(start), .go(go), .ab(ab), .arm(arm), .cfg_we(cfg_we),
     .word_a(word_a), .word_b(word_b), .word_c(word_c),
     .cfg1_tto(c1_tto), .cfg1_ttn(c1_ttn), .cfg2_tto(c2_tto), .cfg2_ttn(c2_ttn),
     .got(got), .lk(lk), .dn_s(dn_s), .word_s(word_s), .leak_any(leak_any));

  // ---- run engine: copy RAM into the registers, run, write the results back ----
  localparam E_IDLE = 0, E_ING = 1, E_RUN = 2, E_EGR = 3, E_DONE = 4;
  reg [2:0] es = E_IDLE; reg [5:0] ia = 6'd0; reg [2:0] ph = 3'd0; reg [3:0] ek = 4'd0;
  reg eng_go = 1'b0, eng_done = 1'b0, started = 1'b0;
  reg [N-1:0] res_w; reg [7:0] res_st; reg [15:0] res_ts, res_td;
  reg ok_last = 1'b0, bad_last = 1'b0, leak_last = 1'b0;
  reg [7:0] eaddr, edata;
  always @* begin
    eaddr = 8'h00; edata = 8'h00;
    case (ek)
      0: begin eaddr = 8'h40; edata = res_w[7:0]; end
      1: begin eaddr = 8'h41; edata = res_w[15:8]; end
      2: begin eaddr = 8'h42; edata = res_w[23:16]; end
      3: begin eaddr = 8'h43; edata = res_w[31:24]; end
      4: begin eaddr = 8'h44; edata = {7'd0, res_w[32]}; end
      5: begin eaddr = 8'h48; edata = res_st; end
      6: begin eaddr = 8'h4A; edata = res_ts[7:0]; end
      7: begin eaddr = 8'h4B; edata = res_ts[15:8]; end
      8: begin eaddr = 8'h4C; edata = res_td[7:0]; end
      default: begin eaddr = 8'h4D; edata = res_td[15:8]; end
    endcase
  end

  // ---- host command state machine (same always block as the engine, so tx_req has one driver) ----
  localparam H_CMD = 0, H_WA = 1, H_WN = 2, H_WD = 3, H_WW = 4, H_RA = 5, H_RN = 6, H_R1 = 7, H_R2 = 8,
             H_RS = 9, H_RW = 10, H_ACK = 11, H_GO = 12, H_GW = 13, H_G2 = 14, H_TXW = 15, H_R3 = 16, H_R4 = 17;
  reg [4:0] hs = H_CMD;
  reg [23:0] act = 24'd0;
  always @(posedge clk) begin
    send <= 1'b0; we_h <= 1'b0; we_e <= 1'b0; run_go <= 1'b0; eng_done <= 1'b0; eng_go <= 1'b0;
    if (rx_valid) act <= 24'd1500000; else if (act != 0) act <= act - 1'b1;
    // sender
    if (tx_req && !tx_busy && !send) begin tx_d <= tx_byte; send <= 1'b1; tx_req <= 1'b0; end
    // engine
    case (es)
      E_IDLE: begin eng_busy <= 1'b0; if (eng_go) begin eng_busy <= 1'b1; es <= E_ING; ia <= 6'd0; ph <= 3'd0; end end
      E_ING: begin
        case (ph)
          3'd0: begin addr_e <= {2'b00, ia}; ph <= 3'd1; end
          3'd1: ph <= 3'd2;
          3'd2: ph <= 3'd3;      // extra wait states: the block RAM may answer later than the simulation model
          3'd3: ph <= 3'd4;
          default: begin
            if (ia < 6'd16) scr[3*ia +: 3] <= rdata[2:0];
            else case (ia)
              6'd16: c1_tto <= rdata;  6'd17: c1_ttn <= rdata;  6'd18: c2_tto <= rdata;  6'd19: c2_ttn <= rdata;
              6'd32: word_a[7:0] <= rdata;   6'd33: word_a[15:8] <= rdata;   6'd34: word_a[23:16] <= rdata;
              6'd35: word_a[31:24] <= rdata; 6'd36: word_a[32] <= rdata[0];
              6'd40: word_b[7:0] <= rdata;   6'd41: word_b[15:8] <= rdata;   6'd42: word_b[23:16] <= rdata;
              6'd43: word_b[31:24] <= rdata; 6'd44: word_b[32] <= rdata[0];
              6'd48: word_c[7:0] <= rdata;   6'd49: word_c[15:8] <= rdata;   6'd50: word_c[23:16] <= rdata;
              6'd51: word_c[31:24] <= rdata; 6'd52: word_c[32] <= rdata[0];
              default: ;
            endcase
            ph <= 3'd0;
            if (ia == 6'd52) begin es <= E_RUN; started <= 1'b0; end else ia <= ia + 1'b1;
          end
        endcase
      end
      E_RUN: begin
        if (!started) begin run_go <= 1'b1; started <= 1'b1; end
        else if (fin) begin
          res_w <= word_s; res_st <= {5'd0, leak_any, data_ok, setup_ok}; res_ts <= t_setup; res_td <= t_data;
          ok_last <= setup_ok & data_ok; bad_last <= ~(setup_ok & data_ok); leak_last <= leak_any;
          es <= E_EGR; ek <= 4'd0; ph <= 3'd0;
        end
      end
      E_EGR: begin
        if (ph == 3'd0) begin addr_e <= eaddr; wd_e <= edata; we_e <= 1'b1; ph <= 3'd1; end
        else begin if (ek == 4'd9) es <= E_DONE; else ek <= ek + 1'b1; ph <= 3'd0; end
      end
      E_DONE: begin eng_done <= 1'b1; es <= E_IDLE; end
      default: es <= E_IDLE;
    endcase
    // host
    case (hs)
      H_CMD: if (rx_valid) case (rx_data)
        "W": hs <= H_WA;  "R": hs <= H_RA;  "G": hs <= H_GO;
        "P": begin tx_byte <= "P"; tx_req <= 1'b1; hs <= H_TXW; end
        default: ;
      endcase
      H_WA: if (rx_valid) begin addr_h <= rx_data; hs <= H_WN; end
      H_WN: if (rx_valid) begin n_h <= rx_data; hs <= (rx_data == 8'd0) ? H_ACK : H_WD; end
      H_WD: if (rx_valid) begin wd_h <= rx_data; we_h <= 1'b1; hs <= H_WW; end
      H_WW: begin addr_h <= addr_h + 1'b1; n_h <= n_h - 1'b1; hs <= (n_h == 8'd1) ? H_ACK : H_WD; end
      H_RA: if (rx_valid) begin addr_h <= rx_data; hs <= H_RN; end
      H_RN: if (rx_valid) begin n_h <= rx_data; hs <= (rx_data == 8'd0) ? H_CMD : H_R1; end
      H_R1: hs <= H_R2;
      H_R2: hs <= H_R3;
      H_R3: hs <= H_R4;
      H_R4: hs <= H_RS;
      H_RS: begin tx_byte <= rdata; tx_req <= 1'b1; hs <= H_RW; end
      H_RW: if (tx_free) begin addr_h <= addr_h + 1'b1; n_h <= n_h - 1'b1; hs <= (n_h == 8'd1) ? H_CMD : H_R1; end
      H_ACK: begin tx_byte <= "."; tx_req <= 1'b1; hs <= H_TXW; end
      H_GO: begin eng_go <= 1'b1; hs <= H_GW; end
      H_GW: if (eng_done) begin tx_byte <= "G"; tx_req <= 1'b1; hs <= H_G2; end
      H_G2: if (tx_free) begin tx_byte <= res_st; tx_req <= 1'b1; hs <= H_TXW; end
      H_TXW: if (tx_free) hs <= H_CMD;
      default: hs <= H_CMD;
    endcase
  end
  reg [24:0] hb = 25'd0; always @(posedge clk) hb <= hb + 1'b1;
  assign LED0_N = ~(es != E_IDLE);
  assign LED1_N = ~ok_last;
  assign LED2_N = ~bad_last;
  assign LED3_N = ~(act != 0);
  assign LED4_N = ~leak_last;
  assign LED5_N = ~hb[24];
endmodule
