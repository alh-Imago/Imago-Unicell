# Narrow loads of the device window (ledger #1620): the program is MEANT TO TRAP (register it with `traps`).  arg 0: lb of byte 8 of the device window (0x20008, the multiply unit's result);
# arg 1: lh of the same address; arg 2: lbu of it.  On hs (sc_sys_v29) the trap is cause 7; on hp / hr (sc_sys_v27, v28) any narrow device load is cause 2.  The job never finishes: expect `status 0 n_out 0`.
# Needs a build with the multiply unit (a device window): hp, hr, hs.  Needs out_len >= 1.
main:
  push ra
  call lib_io_in
  mv t2,a0
  mv t3,a1
  mv t4,a1
  li t0,0x10000
  lw t5,24(t0)
  call lib_io_out
  bltu a1,t4,bad
  mv a2,a0
  lui t0,0x20
  bnez t5,second
  lb a4,8(t0)
  j store
second:
  li t6,1
  bne t5,t6,third
  lh a4,8(t0)
  j store
third:
  lbu a4,8(t0)
store:
  sw a4,0(a2)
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
