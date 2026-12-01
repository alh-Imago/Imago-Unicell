# job kind 'd3_cmp', made by jobmaker_v2 from this recipe:  gt 9
# in plain words: each word: 1 if it is greater than 9 else 0 (one word out per word in)
# RV32I only, lw/sw only, shape of programs/template.s.  Do not edit: make a new name (make d3_cmp2 ...) to change it.
main:
  push ra
  call lib_io_in
  mv t2,a0
  mv t3,a1
  mv t4,a1
  call lib_io_out
  bltu a1,t4,bad           # output area too small: refuse (status 2)
  li a2,9
loop:
  beqz t3,done
  lw t0,0(t2)
  sltu t0,a2,t0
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
