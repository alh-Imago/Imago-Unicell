"""reference answer for the job kind 'mix_c' made by jobmaker_v2 (recipe: mul arg xor 85 mul arg xor 85 mul arg xor 85 mul arg xor 85 mul arg xor 85 mul arg xor 85 then xor).  Generated; do not edit."""
import jobmaker_v2
WORDS = ['mul', 'arg', 'xor', '85', 'mul', 'arg', 'xor', '85', 'mul', 'arg', 'xor', '85', 'mul', 'arg', 'xor', '85', 'mul', 'arg', 'xor', '85', 'mul', 'arg', 'xor', '85', 'then', 'xor']
_steps, _red = jobmaker_v2.parse(WORDS)
def ref(inputs, arg, out_len): return jobmaker_v2.reference(_steps, _red, inputs, arg)
