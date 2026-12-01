"""reference answer for the job kind 'd3_pmax' made by jobmaker_v2 (recipe: pair max).  Generated; do not edit."""
import jobmaker_v2
WORDS = ['pair', 'max']
_steps, _red = jobmaker_v2.parse(WORDS)
def ref(inputs, arg, out_len): return jobmaker_v2.reference(_steps, _red, inputs, arg)
