# Misalignment test (ledger #1615).  arg 0: out[i] = lh of the ODD byte offset 1 of in[i]; arg 1: lhu of the odd offset 3; arg 2: sh of the word to the odd byte offset 1 of out[i] (the output word is cleared first).
# On a build WITHOUT the misalignment traps (hp, hr) the odd address is silently aligned down and the job finishes with the answers the interpreter gives; on a build WITH them (line hs, sc_sys_v29) the job must TRAP (status 0, n_out 0).  So a MATCH on hs is a failure.
# Needs a build with byte/half loads and (arg 2) the byte-store unit: line hp or later.  Needs out_len >= in_len (else status 2).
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
loop:
  beqz t3,done
  lw a3,0(t2)
  bnez t5,second
  lh a4,1(t2)
  sw a4,0(a2)
  j next
second:
  li t6,1
  bne t5,t6,third
  lhu a4,3(t2)
  sw a4,0(a2)
  j next
third:
  sw zero,0(a2)
  sh a3,1(a2)
next:
  addi t2,t2,4
  addi a2,a2,4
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
