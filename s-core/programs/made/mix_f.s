# job kind 'mix_f', made by jobmaker_v2 from this recipe:  mul arg shl 1 mul arg shl 1 mul arg shl 1 mul arg shl 1 mul arg shl 1 mul arg shl 1 then and
# in plain words: each word: multiply by the job arg, then shift left by 1, then multiply by the job arg, then shift left by 1, then multiply by the job arg, then shift left by 1, then multiply by the job arg, then shift left by 1, then multiply by the job arg, then shift left by 1, then multiply by the job arg, then shift left by 1; then and of all the results (one word out)
# RV32I only, lw/sw only, shape of programs/template.s.  Do not edit: make a new name (make mix_f2 ...) to change it.
main:
  push ra
  call lib_io_in
  mv t2,a0
  mv t3,a1
  li t0,0x10000
  lw t5,24(t0)             # t5 = the job arg
  li t4,-1                 # the running result
  beqz t3,none             # no inputs: the answer is 0
loop:
  beqz t3,fin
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
  slli t0,t0,1
  mv t1,t0
  mv t6,t5
  li t0,0
L4:
  beqz t6,L5
  andi a7,t6,1
  beqz a7,L6
  add t0,t0,t1
L6:
  slli t1,t1,1
  srli t6,t6,1
  j L4
L5:
  slli t0,t0,1
  mv t1,t0
  mv t6,t5
  li t0,0
L7:
  beqz t6,L8
  andi a7,t6,1
  beqz a7,L9
  add t0,t0,t1
L9:
  slli t1,t1,1
  srli t6,t6,1
  j L7
L8:
  slli t0,t0,1
  mv t1,t0
  mv t6,t5
  li t0,0
L10:
  beqz t6,L11
  andi a7,t6,1
  beqz a7,L12
  add t0,t0,t1
L12:
  slli t1,t1,1
  srli t6,t6,1
  j L10
L11:
  slli t0,t0,1
  mv t1,t0
  mv t6,t5
  li t0,0
L13:
  beqz t6,L14
  andi a7,t6,1
  beqz a7,L15
  add t0,t0,t1
L15:
  slli t1,t1,1
  srli t6,t6,1
  j L13
L14:
  slli t0,t0,1
  mv t1,t0
  mv t6,t5
  li t0,0
L16:
  beqz t6,L17
  andi a7,t6,1
  beqz a7,L18
  add t0,t0,t1
L18:
  slli t1,t1,1
  srli t6,t6,1
  j L16
L17:
  slli t0,t0,1
  and t4,t4,t0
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
