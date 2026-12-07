# The S-Core shell (`score_shell_v48.py`): commands

Start: `python3 score_shell_v48.py` (plan and check need no card), or with the card: `nix shell nixpkgs#openocd --command python3 score_shell_v48.py`.
Type `help` inside for this list, `help COMMAND` for one command. Tab completes commands, kinds, settings and file names. With the optional package
`prompt_toolkit` the line is coloured as you type (known command green, unknown red, kinds cyan, numbers yellow, options magenta). `NO_COLOR=1` or `--plain` turns colour off.
Several commands on one line are separated by `;`. A line starting with `#` is a comment. Files of commands: `python3 score_shell_v39.py -f FILE.score`.

*This file is generated: `python3 score_shell_v39.py --write-help`. A test checks it matches the shell.*

## Jobs

### `add KIND DATA [arg=N] [lw=N|auto] [crit] [from=J] [argfrom=J]`

add a job. DATA is numbers (hex ok) or `seq START COUNT STEP`. The expected answer is shown at once.
Examples:  add vsum 1 2 3 4     add vmax seq 5 80 3     add vxor 1 2 3 arg=255
Kinds: built in vsum vscale vstress; library crc32 vgain vmax vprefix vmin vxor vcount (brought in by themselves); or your own (register).

### `many N KIND seq START COUNT STEP [stride=K] [arg=N] [lw=N|auto] [crit]`

add N jobs of one kind at once (a big design in one line): job i has COUNT words starting at START + i*K (K defaults to COUNT, so the data does not repeat). Checked once for all N.
Example: many 500 vsum seq 1 40 1

### `addbig KIND DATA [arg=N] [chunk=N] [lw=N] [crit] [combine=RULE]`

add a job whose data is longer than one job can hold (about 247 words at 256 shared words): the data is cut into pieces, each piece is an ordinary job, and run puts the answers back together and compares them with the answer for the whole data.
Examples:  addbig vsum seq 1 1000 1     addbig vgain seq 1 500 1 arg=128 chunk=60     addbig mymax seq 5 800 7 combine=max
For per-word kinds the answers are joined; for totals (sum min max xor or and) the totals of the pieces are totalled again; vprefix carries the running sum across. crc32 and recipes with diff / prefix cannot be split.

### `list`

the jobs typed so far, numbered.

### `show`

the jobs with the answers they should give (computed on this computer).

### `remove N`

delete job number N.

### `dup N [TIMES]`

copy job N (once or TIMES times) at the end of the list.

### `clear`

delete all jobs (registered programs stay).

### `new`

start again: no jobs, no registered programs.

### `save FILE.json`

write the jobs as a job file (the same format scblocks.py reads). Checks everything first.

### `open FILE.json`

read a job file (checks it) and replace the current jobs.

### `loop KIND DATA [arg=N] [lw=N] (rounds=N | until=same) max=N [keep=all|last] [quick] [dry]`

run one job again and again: the whole answer of a round becomes the data of the next. Stops after N rounds, or when a round gives the same answer as the one before; max=N is always needed so it ends. Each round runs on the card and is checked against the expected answer; `quick` does the link check and the card check in round 1 only. After the loop it says where the time went. `dry` works the loop out in Python with no card.
Examples:  loop vgain 1000 77 5 1 arg=128 until=same max=50 dry     loop vgain 4096 1000 256 arg=192 rounds=4 max=10

## Programs

### `programs`

the kinds you can use: built in, library, yours.

### `make NAME STEP... [then ENDING]`

build a NEW job kind from a recipe, no program to write. Steps: add sub xor and or shl shr sra rol ror min max gt lt eq ne mul (each with a number or arg) and not diff prefix. Start (optional): pair OP, so the data is two halves a and b and each step starts from a[i] OP b[i]. Ending (optional): then sum|xor|or|and|min|max.
Examples:  make bump add 5 xor arg shl 1 then sum     make flip not     make top16 shr 16 then max
It writes the program and the right answer, checks both on the interpreter, and keeps the kind (programs/made/) for later sessions. A made kind is never changed: use a new name.

### `code KIND`

show the program (assembly) of a made, library or registered kind.

### `register NAME FILE.s [expect=module:function|iss] [out=N|same] [traps]`

make your own program a kind (see PROGRAMS.md). It is checked at once: assembles, fits, runs on the interpreter, agrees with your Python answer.
With the word traps the program is MEANT to trap (a test of the card's traps, for example programs/vdevnar.s): it is only checked to assemble and fit, and its expected answer is zeros, so a run that traps shows `status 0 n_out 0`.

## Settings

### `settings`

the settings and their values.

### `set NAME VALUE`

change a setting: blocks, lw (0..5 | auto | none), order, profile, estimate on|off, fused-split on|off, margin, slices, unit-lw, port, out.
Example: set lw auto   set profile example_2x8_nu3_v2   set estimate on

## Builds and card

### `store [FOLDER]`

the folder where your generated Verilog, manifests, bitstreams and timing reports live (kept between sessions). Without a folder: show it. The k7 folder of this checkout is always searched too.

### `builds [all]`

the builds known for the card of the CURRENT TARGET (the Kintex card when no target is registered): size, lanes, code words, LUTs (measured, or ~predicted), setup slack, whether it fits that card (recommended = within the 80 % working target, tight = over it, no = does not fit), whether the bitstream is in the store, and what the card showed.  `builds all` lists the builds of every kind of card, each against its own card.

### `target`

the boards known (Kintex card, Tang Nano 20K) with their size and working target; says which have S-Core builds measured.

### `fit BLOCKS SLICES ULW UNITS [IMEM]`

what a design size would cost and which boards it fits (no build needed). ULW = log2 of the lanes of a fusion unit (0 = none, 4 = 16 lanes, 5 = 32 lanes).
Example: fit 8 32 5 1 1024

### `pick BLOCKS SLICES LANES [UNITS [IMEM [LEVEL]]] [dsh=WORDS] [jk=BYTES] | pick largest SLICES LANES [...] [dsh=WORDS]`

the Kintex build picker: what a design of that size would take (LUTs, marked measured / scaled / unknown), whether it fits the 80 % working target, which files it uses, and the exact commands that make and build it (nothing is built or loaded).  `pick largest` gives the most blocks that fit.  `dsh=WORDS` is the shared RAM per block (a power of two from 32 to 8192; default 256): it sets how big the window of one job can be, adds a block RAM line, and the build is named with a d<WORDS> suffix (ht4s8u32n2i1024d4096).  LEVEL 0 to 6 says which extras the build has (multiply unit, byte loads and stores, misalignment traps, fusion wider than the block; 6 = ht; default 5).

### `build BLOCKS SLICES LANES [UNITS [IMEM [LEVEL]]] [dsh=WORDS] [jk=BYTES] [name=YOURS] [note=TEXT] [go] | build NAME [go] | build status NAME | build collect NAME | build label BUILD YOURS | build names`

make a Kintex build with Vivado: without `go` it makes the build files in a work folder under the store and checks them (nothing started, nothing in the repo); with `go` it starts Vivado in the background (about 20 to 30 minutes for a small build, one to two hours for a large one, measured; it keeps running if the shell is closed; refused if the design does not fit the 80 % target unless `force`); `name=YOURS` / `note=TEXT` (quote them if they hold spaces) are YOUR words for the build, kept in a row beside its bitstream with the date, the software and Vivado versions and the card part: the build keeps its shape name, and your name works in `use` and `load` too; `build label BUILD YOURS` gives an existing build your name; `build names` lists the rows; a rebuild of the same shape moves the old build to an archive folder, nothing is overwritten.  `status` says how far it is; `collect` also writes the test batches for the build into <store>/tests and prints the `batch` lines to run; `collect` copies the bitstream and reports into the store, adds the measured figures to builds_measured_v1.json and says whether it is safe to load.  It never loads a card.  Vivado is found on the path, or by VIVADO_SETTINGS.

### `use BUILD`

choose a build: sets blocks, slices, unit-lw and imem to the build's own, and shows its timing.

### `load BUILD [confirm]`

load the build's bitstream into the card SRAM (never the flash), then run the first-read test and check the board against the build. Refuses a build whose timing failed; a build whose timing is unknown needs the word confirm. Needs the shell started inside `nix shell nixpkgs#openocd`.

### `release`

close the OpenOCD links that earlier runs of this shell left open (`load` does it by itself first, so no `pkill openocd` is needed before a load).

### `card [ID | scan [all] | add ID TYPE [serial=S|usb=POS|port=DEV] | remove ID | stamp BUILD]`

read the card: what it reports (blocks counted, slices, code words) and the label the shell wrote there after a load; says whether it is the chosen build. With several cards on the machine: `card` first lists the registered targets (* = current, found or MISSING on USB), `card scan` shows what is plugged in and prints a ready `card add` line for each new adapter (`card scan all` lists every USB device, to read off an id this project does not know), `card add ID TYPE serial=S` registers a card (kept in ~/.score_shell.json; with no options it takes the one unregistered adapter of that type), `card ID` makes it the current target (its own adapter, OpenOCD port and card state; the prompt shows it), `card remove ID` forgets it. `card stamp BUILD` writes the label for a build loaded by hand, after checking that the board matches it. With no targets registered everything works as before.

## Run

### `plan`

what the host would do with these jobs and settings: batches, widths, submit order. No card needed.

### `waves`

show how the whole design would be run in waves on the build the settings describe (blocks, imem, dsh, far-words, slices, lw), without touching the card. A design that fits in one run is one wave. `run` does this by itself when the design does not fit far RAM in one run, or when a job reads the answers of earlier jobs.

### `run`

run the jobs on the card; a design too big for one run, or a pipeline (a job with from=J / argfrom=J reads the answers of job J), runs in waves by itself (needs the link; start the shell with `nix shell nixpkgs#openocd --command python3 score_shell_v48.py`), then compare with the right answers.

### `trap [BLOCKS [JOBS]]`

read the trap cause of the jobs from the card (run it right after the run): one line per job that trapped (jobs are numbered inside each block, from 0), with the cause number, what it means and the address. Causes: 1 code region, 2 private data limit or bad device access, 3 shared window, 4 shared access with no window, 5 other core trap, 6 misaligned halfword (lh, lhu, sh), 7 byte or halfword load of the device window. The cause is kept until the job number is used again or the block is reset. Needs the link.

### `usage [BLOCKS]`

read from the card which slices the last run held: for each block, the clocks every slice was marked busy since the block was reset (a run resets it) and the dispatcher's own status. A fused task holds 2**lw aligned slices, so after a fused run the size of the group shows as that many slices with a count and the rest at 0. Run it right after the run you want to look at; it only reads.

### `batch FILE [continue]`

run a file of shell commands in one go: design the jobs (make, add, open), choose the build (use, load), set options and run, as many times as you like. One command per line or separated by ;, # starts a comment. Stops at the first error unless you add continue; at the end it lists every run (jobs correct, slowest block, lw). A batch file may call another batch (up to 4 deep).

### `check RESULT.json`

compare a result file from the card with the right answers (run does this by itself).

### `profile [NAME]`

list the card profiles, or show one with its length model.

### `pause SECONDS`

wait (0 to 60 seconds): for a batch file, between runs, when the USB link needs a moment.

## Import

### `import RECIPE SOURCE [preview] [save FILE] [run]`

read a data file or a folder through an import RECIPE (a saved recipe, or its name in recipes/; import_engine_v1.py).
A recipe whose output is commands gives a listing: `save FILE.score` writes it as a batch file and `run` runs it as one. Mixtures and tables are summarised; `save FILE.npz` keeps them.
THE OTHER FORM applies a BATCH FILE to one series of numbers:  import BATCH.score DATAFILE (column C | row R | bytes) [headings yes|no] [dry]
Every {data} in the batch is replaced by the numbers of the series ({n}: how many, {name}: its name); `bytes` takes the file's bytes as 32-bit words; `dry` shows the lines and runs nothing.
Examples:  import pxrd_4_21_v1 pxrd preview     import sums.score readings.csv column 2     import sums.score notes.txt bytes dry

## Other

### `help [COMMAND]`

this list, or the help for one command.

### `version`

show which version of the shell this is.

### `quit`

leave (warns once if the jobs are not saved).

## Settings

| name | default | meaning |
|---|---|---|
| `blocks` | `1` | how many blocks of the card to use |
| `lw` | `none` | width for every job: 0..5 (2**lw slices fused), auto, or none (each job keeps its own) |
| `order` | `auto` | submit order inside a batch: auto, kind or width |
| `profile` | `none` | card profile (sc_calibrate_v1) for auto width, or none |
| `estimate` | `False` | on: choose a width per job from its length (needs profile and lw auto) |
| `margin` | `0.1` | the estimate keeps a mix of widths only if it beats the best single width by this much |
| `dsh` | `none` | shared RAM words per block of the build: none = ask the card on run (256 for plan); set it to plan for a bigger build |
| `far-words` | `none` | far RAM words (65536 on the block-RAM card build): set it to plan for a DDR3 build |
| `slices` | `none` | slices per block (only for plan with auto width; a real run asks the board) |
| `loader` | `none` | path of the openFPGALoader program; none = the nix one proven on this card, else the one on PATH |
| `imem` | `none` | code words per block of the build (the build store sets it with `use`; none = the planner assumes 128) |
| `fused-split` | `True` | on: a batch never holds more fused jobs than the build has fusion units per block (the n of its name), unless an unfused job in it is as costly as the extra fused job; the rest run in later batches. off: all start together as before (v25) |
| `unit-lw` | `none` | log2 of the lanes of a fusion unit on the loaded build (3 on the 2x8) |
| `narrow-loads` | `False` | on: the card has byte and halfword loads (lb lh lbu lhu); for a card with no build record, e.g. the Tang (ledger #1633). `use` / `load` of a build sets it from the build |
| `mul-units` | `0` | multiply units per block of the card (0 = none, jobs use the library); for a card with no build record. `use` / `load` sets it from the build |
| `linkcheck` | `True` | on: before run (and load, card) check the USB adapter and ping the card, and explain link failures in plain words; off: skip the checks |
| `openocd` | `none` | path of the openocd program to use (saved for next time); none = your saved path, SCORE_OPENOCD, the nix build proven on this card, then PATH |
| `port` | `jtag` | the link to the card: jtag, or a serial device |
| `out` | `shell_results.json` | where run writes the results |

## A first session

```
add vsum 1 2 3 4
add vmax seq 5 80 3
show
save first.json
set blocks 1
plan
run          # with the card
```
