# job kind 'd3_dot', made by jobmaker_v2 from this recipe:  pair mul then sum
# in plain words: pairs (first half mul second half); then sum of all the results (one word out)
# RV32I only, lw/sw only, shape of programs/template.s.  Do not edit: make a new name (make d3_dot2 ...) to change it.
main:
  push ra
  call lib_io_in
  mv t2,a0
  mv t3,a1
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
