# C = A x B for a ROW PANEL A (r rows of m words) and a COLUMN PANEL B (m rows of c words), 32-bit words (products and sums wrap at 2^32).  Written for the on-card matrix (ledger #1866).
# The job's arg word packs the three sizes: arg = r + 256*m + 65536*c (each 0 to 255).  Inputs: A (r*m words, row by row) then B (m*c words, row by row).  Output: C, r*c words, row by row.
# Needs out_len >= r*c (else status 2).  Returns r*c in a0.  arg 0 gives 0 words (the registry's trial run uses arg 0).
# Why a panel and not a tile: a whole row panel of A is one run of the full matrix A (row by row), so it can be loaded from far RAM with ONE copy; with a column panel of B written
# out panel by panel, the same.  The sum over all the tiles of a C tile is then one plain product of the two panels (inner length m = N), so the card adds the tile products itself.
# The input sizes are NOT checked against the number of input words: a wrong arg reads outside the window (a trap on the board, as the template says).
# Registers: t2 = c, t6 = m, t4 = rows left, t5 = columns left, t3 = C pointer, a2 = A row pointer, a3 = B column pointer, a7 = start of B, a4 / a5 = A / B pointers for one sum,
# a6 = sum, a1 = inner count; t0, t1, a0 are the temporaries (the helper mulr uses a0, a1 as its answer and input and t0 as its counter; no library call is made inside the loops).
main:
  push ra
  call lib_io_in
  mv a2,a0
  call lib_io_out
  mv t3,a0
  mv a6,a1
  li t0,0x10000
  lw t1,24(t0)
  andi t4,t1,255
  srli t1,t1,8
  andi t6,t1,255
  srli t1,t1,8
  andi t2,t1,255
  mv a1,t6
  call mulr
  slli a0,a0,2
  add a7,a2,a0
  mv a1,t2
  call mulr
  bltu a6,a0,bad
rowl:
  beqz t4,done
  mv t5,t2
  mv a3,a7
coll:
  beqz t5,rowend
  li a6,0
  mv a4,a2
  mv a5,a3
  mv a1,t6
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
  slli a0,t6,2
  add a2,a2,a0
  addi t4,t4,-1
  j rowl
done:
  call lib_io_out
  sub a0,t3,a0
  srli t6,a0,2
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
mulr:
  li a0,0
  mv t0,t4
mrl:
  beqz t0,mrd
  add a0,a0,a1
  addi t0,t0,-1
  j mrl
mrd:
  ret
