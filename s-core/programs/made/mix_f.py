"""reference answer for the job kind 'mix_f' made by jobmaker_v2 (recipe: mul arg shl 1 mul arg shl 1 mul arg shl 1 mul arg shl 1 mul arg shl 1 mul arg shl 1 then and).  Generated; do not edit."""
import jobmaker_v2
WORDS = ['mul', 'arg', 'shl', '1', 'mul', 'arg', 'shl', '1', 'mul', 'arg', 'shl', '1', 'mul', 'arg', 'shl', '1', 'mul', 'arg', 'shl', '1', 'mul', 'arg', 'shl', '1', 'then', 'and']
_steps, _red = jobmaker_v2.parse(WORDS)
def ref(inputs, arg, out_len): return jobmaker_v2.reference(_steps, _red, inputs, arg)
