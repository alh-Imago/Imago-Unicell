# Optimal-transport unmixing of ONE mixture against K = 3 known basis patterns of 64 POINTS each, RESUMABLE (ledger #1882; v4 of unmix_pat.s: v3 (unmix_pat_v3.s, 64 points, left as it is) with ONE change: mul uses the build's hardware multiply unit instead of a shift-and-add loop; the method, the state, the units and every answer are the same as v3).  Method: D. Mirauta's thesis (Liverpool 2025); see unmix_ref_v1.py.
# It finds the mixing counts c0 + c1 + c2 = ASTEP that make the squared 1-D transport distance between the count-weighted pile of basis points and the mixture's points smallest, by a step-halving pattern search
# (all 6 moves of STEP units from count i to count j in the order i = 0..2, j = 0..2, i != j; a move is skipped when count i < STEP or when it exactly undoes the last accepted move; a strictly better move is kept at once;
# when a whole round improves nothing the step is halved; the search is finished when the step is 0).  Every product goes through the helper mul, which uses the build's multiply unit (v3: a shift-and-add loop).  Unsigned 32-bit; the cost must stay
# below 2^32 (positions 0..POSMAX, basis weight total WTOT a pattern, mixture weights times ASTEP: cost <= ASTEP * WTOT * POSMAX^2; the table of squares has 256 entries, so POSMAX <= 255; ASTEP 128, WTOT 2048, POSMAX 127 gives 4.23e9, below 2^32 = 4.29e9).
# THE WHOLE STATE OF THE SEARCH IS 14 WORDS, so one job is a UNIT of at most CAP cost sweeps: it reads the state, works, and leaves the state in the output words 0..13; the card saves it to far RAM and the next unit loads it
# (there is no other difference between the first unit and the later ones: the host writes a fresh start state whose best cost is 0xFFFFFFFF, "not evaluated yet", and the first unit evaluates the start counts itself).
# State words (the input block at words 704..717 and the output words 0..13, the same layout):
#   0..2 counts, 3 best cost (0xFFFFFFFF = start not evaluated), 4 sweeps so far, 5 step (0 = finished), 6..8 trial counts (scratch), 9 improved in this round, 10 i, 11 j (the next move to try), 12 sweep limit of this unit (set by the
#   unit: sweeps so far at entry + CAP, 0 = none), 13 the move to skip (1 + 3*i + j, 0 = none).  Fresh start state: [c0, c1, c2, 0xFFFFFFFF, 0, step0, c0, c1, c2, 0, 0, 0, 0, 0].
# arg = CAP, the most cost sweeps of this unit (0..255; 0 = no limit: runs to the end).  A unit whose state has step 0 does nothing (a finished mixture costs about 60 steps).
# Inputs (words): xs[192] the 192 basis positions sorted ascending | ws[192] their weights | ow[192] their pattern as 4*index (0, 4, 8) | cx[64] mixture positions sorted | cw[64] mixture weights times ASTEP | state[14].  718 words.
#   byte offsets: xs 0, ws 768, ow 1536, cx 2304, cw 2560, state 2816.
# Output (words): the state, 14 words, returns 14; needs out_len >= 270 (words 14..269 hold the table of squares 0..255 that the unit builds when it works: d*d is one load, not a multiply), else status 2.
# Fewer than 718 input words: arg 0 gives 0 words (the registry's trial run), any other arg is status 2.
# Registers: a7 = start of the inputs, t6 = start of the output area, everything else is free between calls (all state lives in the output area).
main:
  push ra
  call lib_io_in
  mv a2,a0
  mv a3,a1
  call lib_io_out
  mv t6,a0
  mv a7,a2
  li t0,718
  bltu a3,t0,short
  li t0,270
  bltu a1,t0,bad
  li t3,2816
  add t3,t3,a7
  mv t4,t6
  addi t2,t6,56
cl:
  lw t5,0(t3)
  sw t5,0(t4)
  addi t3,t3,4
  addi t4,t4,4
  bne t4,t2,cl
  lw t0,20(t6)
  beqz t0,fin
  li t0,0x10000
  lw t1,24(t0)
  andi t1,t1,255
  beqz t1,nc
  lw t2,16(t6)
  add t1,t1,t2
nc:
  sw t1,48(t6)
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
  lw t0,12(t6)
  li t1,-1
  bne t0,t1,jloop
  lw t5,0(t6)
  sw t5,24(t6)
  lw t5,4(t6)
  sw t5,28(t6)
  lw t5,8(t6)
  sw t5,32(t6)
  call evalc
  sw a0,12(t6)
  lw t1,16(t6)
  addi t1,t1,1
  sw t1,16(t6)
  j jloop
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
  li a0,14
  call lib_io_done
  li a0,14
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
  addi a2,a7,768
  li a3,2304
  add a3,a3,a7
  addi a4,a3,256
  lw a5,768(a1)
  lw a6,1536(a1)
  add a6,a6,t6
  lw a6,24(a6)
  call mul
  mv t1,a0
  lw t2,256(a3)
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
  lw a5,768(a1)
  lw a6,1536(a1)
  add a6,a6,t6
  lw a6,24(a6)
  call mul
  mv t1,a0
noi:
  bnez t2,sweep
  addi a3,a3,4
  beq a3,a4,efin
  lw t2,256(a3)
  j sweep
efin:
  mv a0,t0
  pop ra
  ret
# mul: a0 = a5 * a6 (low 32 bits, wraps at 2^32 like the shift-and-add version it replaces), by the build's memory-mapped MULTIPLY UNIT (device window at byte 0x20000: store A at +0, B at +4, load the product at +8; ledger #1584, MUL_UNIT_BUILD_v1.md); uses t5 only.
# Needs a build with multiply units (hm, hq, hp, hr, hs, ht ...): on a build without them the window traps (cause 2) and the job fails.
mul:
  lui t5,0x20
  sw a5,0(t5)
  sw a6,4(t5)
  lw a0,8(t5)
  ret
