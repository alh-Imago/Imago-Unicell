# Optimal-transport unmixing of ONE mixture against K = 3 known basis patterns (ledger #1872; method: D. Mirauta's thesis, Liverpool 2025; reference unmix_ref_v1.py).
# It finds the mixing counts c0 + c1 + c2 = ASTEP that make the squared 1-D transport distance between the count-weighted pile of basis points and the mixture's points smallest,
# by a step-halving pattern search: from the start counts, try moving STEP units from one count to another (all 6 ways, in the order i = 0..2, j = 0..2, i != j, a move is skipped
# when count i < STEP); a move that gives a strictly smaller cost is kept at once; when a whole round improves nothing the step is halved; stop when the step is 0.
# The core has no multiply, so every product is a shift-and-add loop over the bits of the multiplier (helper mul).  All numbers are unsigned 32-bit; the cost must stay below 2^32
# (positions 0..255, basis weight total 512 per pattern, mixture weights scaled by ASTEP: cost <= ASTEP * 512 * 255 * 255, below 2^32 for ASTEP <= 128).
# arg = the first STEP (a power of two, 1..255) + 256 * CAP, where CAP is the most cost sweeps allowed (0 = no limit; the search stops at once when the count reaches CAP, with the best found so far).  A move that exactly undoes the last accepted move (same step) is never tried: it cannot improve.  Fixed shape: 16 points a pattern, 3 patterns, so every offset below is a constant (bytes).
# Inputs (words): xs[48] the 48 basis positions sorted ascending | ws[48] their weights | ow[48] their pattern as 4*index (0, 4, 8) | cx[16] mixture positions sorted | cw[16] mixture
#   weights, already times ASTEP | start counts [3].  179 words.   byte offsets: xs 0, ws 192, ow 384, cx 576, cw 640, start 704.
# Output (words): best counts [3], best cost, number of cost sweeps.  Returns 5.  Needs out_len >= 270 (words 5..13 are scratch: step 5, trial counts 6..8, improved 9, i 10, j 11, CAP 12, the move to skip 13 (1 + 3*i + j, 0 none); words 14..269 hold the table of squares 0..255 that the program builds at the start: d*d is one load, not a multiply), else status 2.  Fewer than 179 input words: arg 0 gives 0 words (the registry's trial run), any other arg is status 2.
# Registers: a7 = start of the inputs, t6 = start of the output area, everything else is free between calls (state lives in the output area).
main:
  push ra
  call lib_io_in
  mv a2,a0
  mv a3,a1
  call lib_io_out
  mv t6,a0
  mv a7,a2
  li t0,179
  bltu a3,t0,short
  li t0,270
  bltu a1,t0,bad
  li t0,0x10000
  lw t1,24(t0)
  andi t2,t1,255
  sw t2,20(t6)
  srli t2,t1,8
  sw t2,48(t6)
  sw zero,52(t6)
  lw t1,704(a7)
  sw t1,0(t6)
  sw t1,24(t6)
  lw t1,708(a7)
  sw t1,4(t6)
  sw t1,28(t6)
  lw t1,712(a7)
  sw t1,8(t6)
  sw t1,32(t6)
  addi t0,t6,56
  li t1,0
  li t2,1
  addi t3,t6,1080
tl:
  sw t1,0(t0)
  add t1,t1,t2
  addi t2,t2,2
  addi t0,t0,4
  bne t0,t3,tl
  call evalc
  sw a0,12(t6)
  li t1,1
  sw t1,16(t6)
loop:
  lw t0,20(t6)
  beqz t0,fin
  sw zero,36(t6)
  sw zero,40(t6)
iloop:
  sw zero,44(t6)
jloop:
  lw t0,40(t6)
  lw t1,44(t6)
  beq t0,t1,jnext
  slli t3,t0,1
  add t3,t3,t0
  add t3,t3,t1
  addi t3,t3,1
  lw t5,52(t6)
  beq t3,t5,jnext
  lw t5,48(t6)
  beqz t5,nocap
  lw t3,16(t6)
  bgeu t3,t5,fin
nocap:
  slli t2,t0,2
  add t2,t2,t6
  lw t3,0(t2)
  lw t4,20(t6)
  bltu t3,t4,jnext
  lw t5,0(t6)
  sw t5,24(t6)
  lw t5,4(t6)
  sw t5,28(t6)
  lw t5,8(t6)
  sw t5,32(t6)
  sub t3,t3,t4
  sw t3,24(t2)
  slli t5,t1,2
  add t5,t5,t6
  lw t3,24(t5)
  add t3,t3,t4
  sw t3,24(t5)
  call evalc
  lw t1,16(t6)
  addi t1,t1,1
  sw t1,16(t6)
  lw t1,12(t6)
  bgeu a0,t1,jnext
  sw a0,12(t6)
  lw t5,24(t6)
  sw t5,0(t6)
  lw t5,28(t6)
  sw t5,4(t6)
  lw t5,32(t6)
  sw t5,8(t6)
  li t1,1
  sw t1,36(t6)
  lw t2,40(t6)
  lw t3,44(t6)
  slli t4,t3,1
  add t4,t4,t3
  add t4,t4,t2
  addi t4,t4,1
  sw t4,52(t6)
jnext:
  lw t1,44(t6)
  addi t1,t1,1
  sw t1,44(t6)
  li t2,3
  blt t1,t2,jloop
  lw t0,40(t6)
  addi t0,t0,1
  sw t0,40(t6)
  li t2,3
  blt t0,t2,iloop
  lw t0,36(t6)
  bnez t0,loop
  lw t0,20(t6)
  srli t0,t0,1
  sw t0,20(t6)
  sw zero,52(t6)
  j loop
fin:
  li a0,5
  call lib_io_done
  li a0,5
  j end
short:
  li t0,0x10000
  lw t1,24(t0)
  bnez t1,bad
  li a0,0
  call lib_io_done
  li a0,0
  j end
bad:
  li a0,2
  call lib_io_fail
  li a0,0
end:
  pop ra
  ret
# evalc: the squared transport cost of the trial counts (output words 6..8); answer in a0.  One merge sweep over the sorted basis points (a1, end a2) and mixture points (a3, end a4).
# t0 = cost, t1 = rest of the basis point's weight (ws * count), t2 = rest of the mixture point's weight, t3 = the mass m moved in this step.
evalc:
  push ra
  li t0,0
  mv a1,a7
  addi a2,a7,192
  addi a3,a7,576
  addi a4,a7,640
  lw a5,192(a1)
  lw a6,384(a1)
  add a6,a6,t6
  lw a6,24(a6)
  call mul
  mv t1,a0
  lw t2,64(a3)
sweep:
  mv t3,t1
  bltu t1,t2,mk
  mv t3,t2
mk:
  lw t4,0(a1)
  lw t5,0(a3)
  sub t4,t4,t5
  srai t5,t4,31
  xor t4,t4,t5
  sub t4,t4,t5
  slli t4,t4,2
  add t4,t4,t6
  lw a5,56(t4)
  mv a6,t3
  call mul
  add t0,t0,a0
  sub t1,t1,t3
  sub t2,t2,t3
  bnez t1,noi
  addi a1,a1,4
  beq a1,a2,efin
  lw a5,192(a1)
  lw a6,384(a1)
  add a6,a6,t6
  lw a6,24(a6)
  call mul
  mv t1,a0
noi:
  bnez t2,sweep
  addi a3,a3,4
  beq a3,a4,efin
  lw t2,64(a3)
  j sweep
efin:
  mv a0,t0
  pop ra
  ret
# mul: a0 = a5 * a6 (wraps at 2^32), shift-and-add over the bits of a6; uses t5.
mul:
  li a0,0
mlp:
  beqz a6,mdn
  andi t5,a6,1
  beqz t5,msk
  add a0,a0,a5
msk:
  slli a5,a5,1
  srli a6,a6,1
  j mlp
mdn:
  ret
