# job kind 'd3_pmax', made by jobmaker_v2 from this recipe:  pair max
# in plain words: pairs (first half max second half) (one word out per pair)
# RV32I only, lw/sw only, shape of programs/template.s.  Do not edit: make a new name (make d3_pmax2 ...) to change it.
main:
  push ra
  call lib_io_in
  mv t2,a0
  mv t3,a1
  srli t3,a1,1
  slli t1,t3,2
  add a7,t2,t1
  mv t4,t3
  call lib_io_out
  bltu a1,t4,bad           # output area too small: refuse (status 2)
loop:
  beqz t3,done
  lw t0,0(t2)
  lw t1,0(a7)
  bgeu t0,t1,L1
  mv t0,t1
L1:
  sw t0,0(a0)
  addi t2,t2,4
  addi a7,a7,4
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
