# GPS cleaning filter, v3 (ledger #2215): v2 (left as it ran on the card, #2214) plus the GAP FLAG.  Was: GPS cleaning filter, v2 layout (ledger #2211): ONE fix per job, state kept in the window between jobs.  Same arithmetic as v1 (programs/gps_filter_v1.s, left as it is) and as wirefab/tang/gps_chain_model_v8.py step().
# Inputs: word 0 = the fix {class[31:28], north offset signed 14 bits [27:14], east offset signed 14 bits [13:0]} (the nibble is {gap flag [31], 0, class [29:28]}: class 0 plausible, 1 suspect, 2 garbage, 3 none or unverified; a gap flag on a fix after the first sets the reject count to at least 8 so the re-acquire rule holds the position until the track is verified; model gps_chain_model_v9.step9); words 1..21 = the 21 state words (fresh start = all zero).
# The program does NOT use the header's input and output counts (the stream adapter needs them to be 1 and 1; the window really holds 22 input and 22 output words).
# Output: word 0 = the ANSWER {q[31:28], north14 [27:14], east14 [13:0]}: the filtered position in units of 1e-5 degree from the host's base (rounded, clamped to 14 bits signed) and q = rate buckets of the last 32 fixes:
#   q[1:0] garbage count 0 / 1-2 / 3-5 / 6 or more, q[2] any suspect, q[3] any NONE.  Words 1..21 = the new state (the batch script copies them back to the input words 1..21 for the next job).  Returns 1.
# State: 0 xl 1 xo 2 vl 3 vo 4 nrej 5 n 6..9 counts of class 0..3 10 H0 11 H1 12 nwin 13..20 recent (l,o) x4.
main:
  push ra
  call lib_io_in
  mv a7,a0
  call lib_io_out
  addi t6,a0,4
  li t4,21
  addi t2,a7,4
  mv t3,t6
cp:
  lw t5,0(t2)
  sw t5,0(t3)
  addi t2,t2,4
  addi t3,t3,4
  addi t4,t4,-1
  bnez t4,cp
  lw a2,0(a7)
  slli a3,a2,4
  srai a3,a3,18
  slli a4,a2,18
  srai a4,a4,18
  srli a5,a2,28
  andi a5,a5,7
  li t0,3
  bgeu t0,a5,cok
  li a5,3
cok:
  lw t0,20(t6)
  bnez t0,general
  slli t0,a3,4
  sw t0,0(t6)
  slli t0,a4,4
  sw t0,4(t6)
  sw zero,8(t6)
  sw zero,12(t6)
  sw zero,16(t6)
  li a5,0
  j hist
general:
  lw a6,0(t6)
  lw t0,8(t6)
  add a6,a6,t0
  lw a7,4(t6)
  lw t0,12(t6)
  add a7,a7,t0
  slli t0,a3,4
  sub t0,t0,a6
  slli t1,a4,4
  sub t1,t1,a7
  lw t5,16(t6)
  srli a0,a2,31
  beqz a0,nogap
  li a1,8
  bgeu t5,a1,nogap
  li t5,8
  sw t5,16(t6)
nogap:
  lw t2,60(t6)
  sw t2,52(t6)
  lw t2,64(t6)
  sw t2,56(t6)
  lw t2,68(t6)
  sw t2,60(t6)
  lw t2,72(t6)
  sw t2,64(t6)
  lw t2,76(t6)
  sw t2,68(t6)
  lw t2,80(t6)
  sw t2,72(t6)
  sw a3,76(t6)
  sw a4,80(t6)
  li t2,8
  bltu t5,t2,noreacq
  addi t2,t6,52
  li t3,3
rloop:
  lw a0,8(t2)
  lw a1,0(t2)
  sub t4,a0,a1
  srai a0,t4,3
  add a0,a0,t4
  srai a1,t4,7
  sub a0,a0,a1
  srai a1,a0,31
  xor a0,a0,a1
  sub a2,a0,a1
  lw a0,12(t2)
  lw a1,4(t2)
  sub t4,a0,a1
  srai a0,t4,1
  srai a1,t4,3
  add a0,a0,a1
  srai a1,t4,5
  add a0,a0,a1
  srai a1,t4,6
  add a0,a0,a1
  srai a1,a0,31
  xor a0,a0,a1
  sub a0,a0,a1
  add a2,a2,a0
  li a1,35
  blt a1,a2,noreacq
  addi t2,t2,8
  addi t3,t3,-1
  bnez t3,rloop
  slli t2,a3,4
  sw t2,0(t6)
  slli t2,a4,4
  sw t2,4(t6)
  lw t2,76(t6)
  lw t3,52(t6)
  sub t2,t2,t3
  slli t2,t2,4
  slli t3,t2,5
  slli t4,t2,3
  add t3,t3,t4
  slli t4,t2,1
  add t3,t3,t4
  add t3,t3,t2
  srai t3,t3,7
  sw t3,8(t6)
  lw t2,80(t6)
  lw t3,56(t6)
  sub t2,t2,t3
  slli t2,t2,4
  slli t3,t2,5
  slli t4,t2,3
  add t3,t3,t4
  slli t4,t2,1
  add t3,t3,t4
  add t3,t3,t2
  srai t3,t3,7
  sw t3,12(t6)
  sw zero,16(t6)
  j hist
noreacq:
  li a2,0
  beqz a5,sh1
  li t2,1
  bne a5,t2,apply
  slli t2,t5,3
  addi t2,t2,15
  srli t3,t2,1
  add t2,t2,t3
  srai t3,t0,4
  srai t4,t3,3
  add t3,t3,t4
  srai t4,t0,11
  sub t3,t3,t4
  srai a0,t3,31
  xor t3,t3,a0
  sub t3,t3,a0
  srai t4,t1,4
  srai a0,t4,1
  srai a1,t4,3
  add a0,a0,a1
  srai a1,t4,5
  add a0,a0,a1
  srai a1,t4,6
  add a0,a0,a1
  srai a1,a0,31
  xor a0,a0,a1
  sub a0,a0,a1
  add t3,t3,a0
  blt t2,t3,apply
  li a2,2
  j apply
sh1:
  li a2,1
apply:
  beqz a2,reject
  sra t2,t0,a2
  add t2,a6,t2
  sw t2,0(t6)
  sra t2,t1,a2
  add t2,a7,t2
  sw t2,4(t6)
  addi a1,a2,2
  sra t2,t0,a1
  lw t3,8(t6)
  add t3,t3,t2
  sw t3,8(t6)
  sra t2,t1,a1
  lw t3,12(t6)
  add t3,t3,t2
  sw t3,12(t6)
  sw zero,16(t6)
  j hist
reject:
  sw a6,0(t6)
  sw a7,4(t6)
  addi t5,t5,1
  sw t5,16(t6)
hist:
  lw t0,48(t6)
  li t1,32
  bne t0,t1,grow
  lw t2,44(t6)
  srli t2,t2,30
  slli t2,t2,2
  add t2,t2,t6
  lw t3,24(t2)
  addi t3,t3,-1
  sw t3,24(t2)
  j hdone
grow:
  addi t0,t0,1
  sw t0,48(t6)
hdone:
  lw t2,44(t6)
  slli t2,t2,2
  lw t3,40(t6)
  srli t4,t3,30
  or t2,t2,t4
  sw t2,44(t6)
  slli t3,t3,2
  or t3,t3,a5
  sw t3,40(t6)
  slli t2,a5,2
  add t2,t2,t6
  lw t3,24(t2)
  addi t3,t3,1
  sw t3,24(t2)
  lw t0,20(t6)
  li t1,255
  bgeu t0,t1,nodone
  addi t0,t0,1
  sw t0,20(t6)
nodone:
  lw t0,0(t6)
  addi t0,t0,8
  srai t0,t0,4
  li t1,8191
  bge t1,t0,c1
  mv t0,t1
c1:
  li t1,-8192
  bge t0,t1,c2
  mv t0,t1
c2:
  li t2,0x3FFF
  and t0,t0,t2
  slli t0,t0,14
  lw t1,4(t6)
  addi t1,t1,8
  srai t1,t1,4
  li t3,8191
  bge t3,t1,c3
  mv t1,t3
c3:
  li t3,-8192
  bge t1,t3,c4
  mv t1,t3
c4:
  and t1,t1,t2
  or t0,t0,t1
  lw t1,32(t6)
  li t2,3
  bltu t1,t2,g0
  li t3,3
  li t2,6
  bgeu t1,t2,gdone
  li t3,2
  li t2,3
  bgeu t1,t2,gdone
g0:
  li t3,0
  beqz t1,gdone
  li t3,1
gdone:
  lw t1,28(t6)
  beqz t1,sflag
  ori t3,t3,4
sflag:
  lw t1,36(t6)
  beqz t1,nflag
  ori t3,t3,8
nflag:
  slli t3,t3,28
  or t0,t0,t3
  sw t0,-4(t6)
  li a0,1
  call lib_io_done
  li a0,1
  j end
end:
  pop ra
  ret
