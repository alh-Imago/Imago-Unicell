# C = A x B for ONE n-by-n tile of 32-bit words (products and sums wrap at 2^32).  Written for the matrix test (ledger #1855).
# n is the job's arg word (add matmul8 DATA arg=8).  Inputs: A (n*n words, row by row) then B (n*n words, row by row).  Output: C, n*n words, row by row.
# Needs out_len >= n*n (else status 2).  Returns n*n in a0.  With n = 0 it returns 0 words (the registry's trial run uses arg 0).
# The core has no multiply, so n*n and each product are done by shift and add: the work is about (bit length of the B words) steps per product, so small B words are cheap.
# Registers in the loops: t2 = n, t3 = C pointer, t4 = rows left, t5 = columns left, t6 = n*n, a2 = A row pointer, a3 = B column pointer, a4 / a5 = A / B pointers for one sum,
# a6 = sum, a7 = start of B; t0, t1, a0, a1 are the temporaries of the loops (no library call is made inside them).
main:
  push ra
  call lib_io_in
  mv a2,a0
  li t0,0x10000
  lw t2,24(t0)
  li t6,0
  mv t4,t2
sq:
  beqz t4,sqd
  add t6,t6,t2
  addi t4,t4,-1
  j sq
sqd:
  slli t0,t6,2
  add a7,a2,t0
  call lib_io_out
  bltu a1,t6,bad
  mv t3,a0
  mv t4,t2
rowl:
  beqz t4,done
  mv t5,t2
  mv a3,a7
coll:
  beqz t5,rowend
  li a6,0
  mv a4,a2
  mv a5,a3
  mv a1,t2
kl:
  beqz a1,kend
  lw t0,0(a4)
  lw t1,0(a5)
ml:
  beqz t1,mend
  andi a0,t1,1
  beqz a0,mskip
  add a6,a6,t0
mskip:
  slli t0,t0,1
  srli t1,t1,1
  j ml
mend:
  addi a4,a4,4
  slli a0,t2,2
  add a5,a5,a0
  addi a1,a1,-1
  j kl
kend:
  sw a6,0(t3)
  addi t3,t3,4
  addi a3,a3,4
  addi t5,t5,-1
  j coll
rowend:
  slli a0,t2,2
  add a2,a2,a0
  addi t4,t4,-1
  j rowl
done:
  mv a0,t6
  call lib_io_done
  mv a0,t6
  j end
bad:
  li a0,2
  call lib_io_fail
  li a0,0
end:
  pop ra
  ret
