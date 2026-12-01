# job kind 'd3_mula', made by jobmaker_v2 from this recipe:  mul arg
# in plain words: each word: multiply by the job arg (one word out per word in)
# RV32I only, lw/sw only, shape of programs/template.s.  Do not edit: make a new name (make d3_mula2 ...) to change it.
main:
  push ra
  call lib_io_in
  mv t2,a0
  mv t3,a1
  mv t4,a1
  li t0,0x10000
  lw t5,24(t0)             # t5 = the job arg
  call lib_io_out
  bltu a1,t4,bad           # output area too small: refuse (status 2)
loop:
  beqz t3,done
  lw t0,0(t2)
  mv t1,t0
  mv t6,t5
  li t0,0
L1:
  beqz t6,L2
  andi a7,t6,1
  beqz a7,L3
  add t0,t0,t1
L3:
  slli t1,t1,1
  srli t6,t6,1
  j L1
L2:
  sw t0,0(a0)
  addi t2,t2,4
  addi a0,a0,4
  addi t3,t3,-1
  j loop
done:
  mv a0,t4
  call lib_io_done
  mv a0,t4
  j end
bad:
  li a0,2
  call lib_io_fail
  li a0,0
end:
  pop ra
  ret
