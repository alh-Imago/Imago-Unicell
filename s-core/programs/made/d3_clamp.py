"""reference answer for the job kind 'd3_clamp' made by jobmaker_v2 (recipe: max 10 min 100).  Generated; do not edit."""
import jobmaker_v2
WORDS = ['max', '10', 'min', '100']
_steps, _red = jobmaker_v2.parse(WORDS)
def ref(inputs, arg, out_len): return jobmaker_v2.reference(_steps, _red, inputs, arg)
