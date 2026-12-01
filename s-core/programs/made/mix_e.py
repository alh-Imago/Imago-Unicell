"""reference answer for the job kind 'mix_e' made by jobmaker_v2 (recipe: mul arg add 3 mul arg add 3 mul arg add 3 mul arg add 3 mul arg add 3 mul arg add 3 then or).  Generated; do not edit."""
import jobmaker_v2
WORDS = ['mul', 'arg', 'add', '3', 'mul', 'arg', 'add', '3', 'mul', 'arg', 'add', '3', 'mul', 'arg', 'add', '3', 'mul', 'arg', 'add', '3', 'mul', 'arg', 'add', '3', 'then', 'or']
_steps, _red = jobmaker_v2.parse(WORDS)
def ref(inputs, arg, out_len): return jobmaker_v2.reference(_steps, _red, inputs, arg)
