# job kind 'mix_g', made by jobmaker_v2 from this recipe:  pair mul mul arg mul arg mul arg mul arg mul arg mul arg mul arg mul arg then sum
# in plain words: pairs (first half mul second half): multiply by the job arg, then multiply by the job arg, then multiply by the job arg, then multiply by the job arg, then multiply by the job arg, then multiply by the job arg, then multiply by the job arg, then multiply by the job arg; then sum of all the results (one word out)
# RV32I only, lw/sw only, shape of programs/template.s.  Do not edit: make a new name (make mix_g2 ...) to change it.
main:
  push ra
  call lib_io_in
  mv t2,a0
  mv t3,a1
  li t0,0x10000
  lw t5,24(t0)             # t5 = the job arg
  srli t3,a1,1
  slli t1,t3,2
  add a7,t2,t1
  li t4,0                 # the running result
  beqz t3,none             # no inputs: the answer is 0
loop:
  beqz t3,fin
  lw t0,0(t2)
  lw t1,0(a7)
  mv t6,t0
  li t0,0
L1:
  beqz t1,L2
  andi a6,t1,1
  beqz a6,L3
  add t0,t0,t6
L3:
  slli t6,t6,1
  srli t1,t1,1
  j L1
L2:
  mv t1,t0
  mv t6,t5
  li t0,0
L4:
  beqz t6,L5
  andi a6,t6,1
  beqz a6,L6
  add t0,t0,t1
L6:
  slli t1,t1,1
  srli t6,t6,1
  j L4
L5:
  mv t1,t0
  mv t6,t5
  li t0,0
L7:
  beqz t6,L8
  andi a6,t6,1
  beqz a6,L9
  add t0,t0,t1
L9:
  slli t1,t1,1
  srli t6,t6,1
  j L7
L8:
  mv t1,t0
  mv t6,t5
  li t0,0
L10:
  beqz t6,L11
  andi a6,t6,1
  beqz a6,L12
  add t0,t0,t1
L12:
  slli t1,t1,1
  srli t6,t6,1
  j L10
L11:
  mv t1,t0
  mv t6,t5
  li t0,0
L13:
  beqz t6,L14
  andi a6,t6,1
  beqz a6,L15
  add t0,t0,t1
L15:
  slli t1,t1,1
  srli t6,t6,1
  j L13
L14:
  mv t1,t0
  mv t6,t5
  li t0,0
L16:
  beqz t6,L17
  andi a6,t6,1
  beqz a6,L18
  add t0,t0,t1
L18:
  slli t1,t1,1
  srli t6,t6,1
  j L16
L17:
  mv t1,t0
  mv t6,t5
  li t0,0
L19:
  beqz t6,L20
  andi a6,t6,1
  beqz a6,L21
  add t0,t0,t1
L21:
  slli t1,t1,1
  srli t6,t6,1
  j L19
L20:
  mv t1,t0
  mv t6,t5
  li t0,0
L22:
  beqz t6,L23
  andi a6,t6,1
  beqz a6,L24
  add t0,t0,t1
L24:
  slli t1,t1,1
  srli t6,t6,1
  j L22
L23:
  mv t1,t0
  mv t6,t5
  li t0,0
L25:
  beqz t6,L26
  andi a6,t6,1
  beqz a6,L27
  add t0,t0,t1
L27:
  slli t1,t1,1
  srli t6,t6,1
  j L25
L26:
  add t4,t4,t0
  addi t2,t2,4
  addi a7,a7,4
  addi t3,t3,-1
  j loop
none:
  li t4,0
fin:
  call lib_io_out
  beqz a1,bad
  sw t4,0(a0)
  li a0,1
  call lib_io_done
  li a0,1
  j end
bad:
  li a0,2
  call lib_io_fail
  li a0,0
end:
  pop ra
  ret
