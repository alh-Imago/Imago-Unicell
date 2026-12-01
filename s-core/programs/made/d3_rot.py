"""reference answer for the job kind 'd3_rot' made by jobmaker_v2 (recipe: rol 8 xor arg ror 3).  Generated; do not edit."""
import jobmaker_v2
WORDS = ['rol', '8', 'xor', 'arg', 'ror', '3']
_steps, _red = jobmaker_v2.parse(WORDS)
def ref(inputs, arg, out_len): return jobmaker_v2.reference(_steps, _red, inputs, arg)
