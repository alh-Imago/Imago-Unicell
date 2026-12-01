# job kind 'd3_mul10', made by jobmaker_v2 from this recipe:  mul 10
# in plain words: each word: multiply by 10 (one word out per word in)
# RV32I only, lw/sw only, shape of programs/template.s.  Do not edit: make a new name (make d3_mul102 ...) to change it.
main:
  push ra
  call lib_io_in
  mv t2,a0
  mv t3,a1
  mv t4,a1
  call lib_io_out
  bltu a1,t4,bad           # output area too small: refuse (status 2)
loop:
  beqz t3,done
  lw t0,0(t2)
  mv t1,t0
  slli t0,t0,2
  add t0,t0,t1
  slli t0,t0,1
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
