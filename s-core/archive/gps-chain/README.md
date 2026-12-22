# GPS chain (archived)

The GPS cleaning chain (front ends v1 to v3, S-Core filter jobs v1 to v3, the models, benches, build files and card tests) moved to its own repository, **[alh-Imago/Imago-FPGA-Explorations](https://github.com/alh-Imago/Imago-FPGA-Explorations)**, folder `gps-chain/`, one folder per build with its own ledger. Copies there were made at ledger #2216 to #2217 and are the versions used for each build.

Moved here at ledger #2219 with `git mv` (nothing deleted, history kept): 37 files, the same ones that were copied. The ledger entries #2203 to #2218 stay in this repository's ledger.

These files import their siblings by plain name and expect the old folders, so they do not run from here. To run one, copy it back to where it was: `wf_hexn_gps_v*.v` to `s-core/wirefab/rtl/`, `gps_filter_v*.s` to `s-core/programs/`, `fused_image_v*.py` and `test_gps_filter_v*.py` to `s-core/`, `wfk7_fused_top_v1*.v` and `run_vivado_wfk7_fused_v1*.tcl` to `s-core/wirefab/k7/`, everything else to `s-core/wirefab/tang/`.

Not moved, because other work uses it: the grid generator `gen_grid_v53.py`, the Hex-N layer clones, the S-Core adapters, the simulator and the card host code.
