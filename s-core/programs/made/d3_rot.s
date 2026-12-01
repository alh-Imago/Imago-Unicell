# job kind 'd3_rot', made by jobmaker_v2 from this recipe:  rol 8 xor arg ror 3
# in plain words: each word: rotate left by 8, then xor with the job arg, then rotate right by 3 (one word out per word in)
# RV32I only, lw/sw only, shape of programs/template.s.  Do not edit: make a new name (make d3_rot2 ...) to change it.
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
  slli t1,t0,8
  srli t0,t0,24
  or t0,t0,t1
  xor t0,t0,t5
  srli t1,t0,3
  slli t0,t0,29
  or t0,t0,t1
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
