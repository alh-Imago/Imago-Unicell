"""reference answer for the job kind 'mix_g' made by jobmaker_v2 (recipe: pair mul mul arg mul arg mul arg mul arg mul arg mul arg mul arg mul arg then sum).  Generated; do not edit."""
import jobmaker_v2
WORDS = ['pair', 'mul', 'mul', 'arg', 'mul', 'arg', 'mul', 'arg', 'mul', 'arg', 'mul', 'arg', 'mul', 'arg', 'mul', 'arg', 'mul', 'arg', 'then', 'sum']
_steps, _red = jobmaker_v2.parse(WORDS)
def ref(inputs, arg, out_len): return jobmaker_v2.reference(_steps, _red, inputs, arg)
