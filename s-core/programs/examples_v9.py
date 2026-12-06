"""examples_v9.py (ledger #1855): the Python answers for the matrix test (programs/matmul.s): n is the job's arg, the inputs are A then B (n*n words each, row by row)."""
M32 = 0xFFFFFFFF
def matmul_ref(inputs, arg, out_len):
    n = arg; a = inputs[:n * n]; b = inputs[n * n:2 * n * n]
    return [sum(a[i * n + k] * b[k * n + j] for k in range(n)) & M32 for i in range(n) for j in range(n)]
