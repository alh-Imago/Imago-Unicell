"""reference answer for the job kind 'd3_mula' made by jobmaker_v2 (recipe: mul arg).  Generated; do not edit."""
import jobmaker_v2
WORDS = ['mul', 'arg']
_steps, _red = jobmaker_v2.parse(WORDS)
def ref(inputs, arg, out_len): return jobmaker_v2.reference(_steps, _red, inputs, arg)
