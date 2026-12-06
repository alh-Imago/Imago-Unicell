"""examples_v10.py (ledger #1866): the Python answer for programs/matmul_rect.s: arg = r + 256*m + 65536*c; inputs are A (r*m words, row by row) then B (m*c words, row by row); output C (r*c words, row by row), words wrap at 2^32."""
M32 = 0xFFFFFFFF
def sizes(arg): return arg & 255, (arg >> 8) & 255, (arg >> 16) & 255
def pack(r, m, c): return r + 256 * m + 65536 * c
def matmul_rect_ref(inputs, arg, out_len):
    r, m, c = sizes(arg); a = inputs[:r * m]; b = inputs[r * m:r * m + m * c]
    return [sum(a[i * m + k] * b[k * c + j] for k in range(m)) & M32 for i in range(r) for j in range(c)]
