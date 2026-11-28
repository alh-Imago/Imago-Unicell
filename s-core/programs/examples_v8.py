"""Python answer for programs/vmis.s (ledger #1615): what the INTERPRETER and builds WITHOUT the misalignment traps give (the odd address is aligned down); a build with the traps (line hs) must not finish the job at all."""
M32 = 0xFFFFFFFF
def vmis_ref(inputs, arg, out_len):
    a = arg & M32
    if a == 0: return [((w & 0xFFFF) | (0xFFFF0000 if w & 0x8000 else 0)) & M32 for w in inputs]
    if a == 1: return [(w >> 16) & M32 for w in inputs]
    return [w & 0xFFFF for w in inputs]       # arg 2: sh at the odd offset 1, aligned down to offset 0 (the output word was cleared first)
