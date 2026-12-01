# job kind 'd3_cnt', made by jobmaker_v2 from this recipe:  gt arg then sum
# in plain words: each word: 1 if it is greater than the job arg else 0; then sum of all the results (one word out)
# RV32I only, lw/sw only, shape of programs/template.s.  Do not edit: make a new name (make d3_cnt2 ...) to change it.
main:
  push ra
  call lib_io_in
  mv t2,a0
  mv t3,a1
  li t0,0x10000
  lw t5,24(t0)             # t5 = the job arg
  li t4,0                 # the running result
  beqz t3,none             # no inputs: the answer is 0
loop:
  beqz t3,fin
  lw t0,0(t2)
  sltu t0,t5,t0
  add t4,t4,t0
  addi t2,t2,4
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
