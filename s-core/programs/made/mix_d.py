"""reference answer for the job kind 'mix_d' made by jobmaker_v2 (recipe: mul arg mul arg mul arg mul arg mul arg mul arg then min).  Generated; do not edit."""
import jobmaker_v2
WORDS = ['mul', 'arg', 'mul', 'arg', 'mul', 'arg', 'mul', 'arg', 'mul', 'arg', 'mul', 'arg', 'then', 'min']
_steps, _red = jobmaker_v2.parse(WORDS)
def ref(inputs, arg, out_len): return jobmaker_v2.reference(_steps, _red, inputs, arg)
