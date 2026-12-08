# The design map: every design in this repository (v1, 8 Dec 2026)

Written because the repository has grown wide: four design branches (and four housekeeping ones), several hardware lines, two projects that share a card, a large ledger and a lot of archived work. This page says what each design is, how it computes, where it stands and what evidence there is, how the designs relate, and where to read more. It is a map, not a replacement for the documents it points to.

**How to read the labels.** *Measured* = seen in a git command or a tool run while writing this page (the command is named). *Stated* = taken from the project's own documents (the file is named); I have not re-checked it against the code or the hardware. *Not known* = no document or measurement says. If this page and a design's own documents disagree, the design's documents (and the code) are right: fix this page and log it.

**Status words** follow [`STATUS_MAP.md`](STATUS_MAP.md): **LIVE** (in the current line, tested, proven on a board or labelled sim-only), **EXPERIMENTAL** (works in a model or a prototype, unproven on hardware or on a side branch), **ARCHIVED** (superseded, kept). That page was last updated on 9 and 20 Oct 2026 and has no row for S-Core; the states below for the parts it covers are its words, and the S-Core row is new here (also added to that page).

---

## 1. The repository at a glance

### 1.1 Branches (measured with `git rev-list`, `git merge-base`, `git log`, 8 Dec 2026; the kit branch is remote-only, `origin/kintex-timing-repeat-kit`)

| branch | commits | first to last commit | how it relates | what it is |
|---|---|---|---|---|
| `main` | 2,771 | 17 Apr to 29 Oct 2026 | the base; nothing added since 29 Oct | the UniCell line up to ledger #1337 |
| `S-Core_go` | 3,499 | 17 Apr to 8 Dec 2026 | forked from the tip of `main` (`e63366d9`); 728 commits ahead, 0 behind | everything in `main` plus the S-Core line (the S-Core README was added 12 Nov); **the branch the work has been done on since 29 Oct** |
| `Hex-N` | 3,407 at 8 Dec before the update; 3,782 after | 17 Apr to 20 Nov 2026 (the update adds 8 Dec) | forked from `main` on 8 Oct 2026 (`98336cbd`, "Ledger: Hex-N cell v1"); was 1,010 ahead and 374 behind `main`; since #1925 it contains all of `main` and is 1,011 ahead | a separate project that shares lineage and some ideas with UniCell; its own README says it is not meant to be merged into `main` |
| `kintex-timing-repeat-kit` | 2,772 | to 17 Nov 2026 | 1 commit ahead of `main` | a small kit for repeating Kintex timing runs over JTAG, "prepared, not run on the card" (its commit message) |

Four more branches exist on GitHub (found with `git ls-remote`, 8 Dec; I had missed them in the first version of this page). Three are old working branches whose work is already inside `main` (each has no commits of its own that `main` lacks): `claude/cross-tile-router` (last 20 Oct), `claude/ecstatic-galileo-gch2bo` (last 8 Oct, the Wasserstein-2 engine) and `flexsub-assembler-step1` (last 4 Oct, the Flex-Sub assembler's first step). The fourth, `gh-pages`, is the project's web site (last change 8 Oct, "the small unit"); it has its own 11 commits and is not a design.

Tags: `v1.2` (25 Apr 2026, "Claudette v1.2 -- edge separation and bridge handshake") and `composer-v2.0` (5 May 2026), the earliest named points. The project's first commit is 17 Apr 2026.

**Two facts worth knowing.** (1) `main` has not received any S-Core work: S-Core exists only on `S-Core_go`. (2) `Hex-N` is 374 commits behind `main` and has not been brought up to date. Whether either should change is Alan's decision; nothing here proposes it.

### 1.2 Folders on `S-Core_go` (measured with `ls`)

| folder | what is in it |
|---|---|
| `s-core/` | the S-Core line (section 3) |
| `sub/` | the sub (v4s) and flex (v4sa) cell families: Verilog, build files, a README of 85 KB (section 2.3) |
| `nano/` | the Python side of UniCell: the ICM format, the DSL, Python AST, LLVM IR and LaTeX front ends, the composer, tile libraries, the VM (`FlexGrid`), the Workbench (section 2.4) |
| `tools/` | the assembler, project builders, card runners and measurement scripts; `tools/onion` is the Onion submodule (section 5); `tools/experimental/` holds one-off scripts |
| `fpga/`, `hardware/` | RTL of the Arria 10 era and the Tang smoke tests, Quartus projects, board notes; `fpga/archive/` has the retired Arria 10 super line (293 files, stated in `STATUS_MAP.md`) and the Kintex PCIe bring-up |
| `tests/` | the flex/sub script suites and `tests/vm` (over 2,000 tests, stated in `CLAUDE.md`) |
| `docs/` | the documents; this page; `STATUS_MAP.md`; the generated field manual `manual.html` |
| `points/`, `current/` | the ledger (numbered, append-only; 1,923 entries by #1923) and the live state (`START.md`, `latest.md`, `PLAN.md`) |
| `archeology/` | the full-cell line and other retired material, including `archeology/onion/*.onion` archives |
| `experiments/`, `experimental/` | early automaton experiments; the 3D grids and a shared-buffer prototype (section 2.5) |

---

## 2. UniCell: "topology is computation"

The first and largest line. Stated in the root `README.md`: there is no CPU, no instruction fetch and no shared bus; a program is a *wiring*, a set of small fixed cores joined to their neighbours; a cell fires when its operands have arrived; a freeze line lets a cell be reprogrammed or its state saved and restored.

### 2.1 The full cell (the "dream" line) -- ARCHIVED

*Stated* (`current/START.md`, `fpga/README_FPGA.md`, `STATUS_MAP.md`): the original design, an addressed shared-bus cell (`unicell64_v3.v`), first built in May 2026 on an iCEBreaker with a wired-OR bus. Superseded; untouched since 31 Jul 2026; moved to `archeology/full-cell/` on 4 Aug 2026 and kept. Its field map and ideas are still useful as grounding. Its old VM/compiler/OS stack and the Trix family are archived with it (`archeology/`, `tests/vm/legacy_full_cell/`).

### 2.2 The stripped (nano) cell and the Arria 10 super carrier -- LIVE target card, bring-up stalled

*Stated* (`current/START.md`, `STATUS_MAP.md`, root `README.md`): from 1 Aug 2026 the stripped cell (`unicell_stripped_v1.v`) became the active line, "the reality fork": simple fixed cores (nano gate, adder, multiplier, divider, comparator, accumulator, latch, sequencer, RAM, branch, priority and more) wired to N/S/E/W neighbours, two-arrival firing, an acknowledge handshake. On the Arria 10 (IEI Mustang-F100-A10) the "super carrier shell" ran every core over JTAG (Aug to Sep 2026); a measured ceiling of about 200 to 250 cells closed hardware work there. It remains the reference for the VM's *standard* mode. Its PCIe/BAR0 bring-up is stalled (`STATUS_MAP.md`, 9 Oct). Older core versions (293 files) were moved to `fpga/archive/arria10_super_line/` (`STATUS_MAP.md`, ruling 2).

### 2.3 The sub and flex families on the Tang Nano 20K -- LIVE (on hardware)

*Stated* (`sub/README.md`, `docs/README.md`): started 29 Sep 2026. The idea: strip each cell back to its bare compute function so that a small card (the Tang Nano 20K, Gowin GW2AR-LV18, 27 MHz) can hold useful designs. **Sub** (v4s) cells are fixed, one-cycle, timed statically, no handshake: "computing through physics" instead of through control. **Flex** (v4sa) cells use a valid-and-acknowledge handshake with the width set at build time (18 bits on the Tang). The same ICM program describes a design for flex, sub or the original standard/carrier cells; the ICM never names a target, and a target either provides what the design needs or refuses it (root `README.md`).

*Evidence on the board* (`README.md` table, ledger #896, #1024, #1087 to #1187): a sequencer on the LEDs; ten self-checking flex-cell tests (10 of 10); mixed flex, standard, carrier and sub designs equal to simulation; loops; back-pressure, freeze, and save and restore in flight with an identical end state; faults injected during capture and restore all caught; a LaTeX formula carried to a bitstream; cross and corner tiles; "no interrupts" tests (131 clocks, equal to simulation).

**The small unit** (Tang Nano 20K + SD card + ESP32, `docs/unit_bringup_guide.md`): a CORDIC design confirmed on the board with SPI results and an SD round trip; relay and 4-input reduction-tree designs; direct sensor input into the design (no ESP32); an HW-262 button/display shield (`STATUS_MAP.md`, 9 Oct).

### 2.4 The tool side of UniCell -- LIVE

*Stated* (`STATUS_MAP.md`, `docs/README.md`, root `README.md`): `nano/` holds the compiler and composer stack (a DSL, Python AST, LLVM IR and LaTeX front ends, tile libraries) and the VM. **The VM is held to the hardware**: the flex VM (`FlexGrid`) was built using the generated RTL as the oracle and compared cycle by cycle. The **Workbench** (`nano/workbench_v7.py`) shows a design running and can read a card's own SHAPE and show the difference; the **Walker** and the card wire witnesses check, on the card, that every connection of a design is really there.

*Evidence on the Kintex-7* (`README.md` table, #1264 to #1318): an ICM picked in the front end, built with the open openXC7 flow and fed and read over JTAG: a relay chain, two 4-input reduction trees, a 36-cell CORDIC and a 61-cell looped CORDIC, each equal to the VM; wire witnesses saw every connection (39 of 39 and 40 of 40 for the CORDIC, 60 of 60 and 61 of 61 for the 61-cell design). *Not shown* (same table): a design larger than 61 cells on any card, or any 3D hardware.

### 2.5 Experiments and prototypes -- EXPERIMENTAL

- `experimental/three_d/`: 3D toy grids, VM only (moved 20 Oct 2026, #1308); no 3D hardware.
- `experimental/shared_buffer_v1/`: a shared union-buffer design for the super carrier shell; VM logic proven for all 8 cores, "real RTL not yet started" (its README, 31 Aug 2026).
- `experiments/`: the early adder automaton scripts. `tools/experimental/`: nine one-off scripts with no test (`STATUS_MAP.md`).

---

## 3. S-Core: fusable 1-bit slices (branch `S-Core_go`) -- LIVE on the Kintex card over JTAG

*Stated* (`s-core/README.md`, `s-core/S_CORE_MANUAL_v4.md`): a different approach. One RISC-V ISA (RV32I) at every width: a pool of 1-bit slices in blocks; a job that asks for width `lw` gets an aligned group of 2**lw slices run as one wider core by a **fusion unit** (up to 32 lanes). There are no interrupts: a core runs its own instruction stream to the end. A hardware dispatcher places each job; the host plans jobs into batches, loads the card, starts it, reads the answers and checks each against its own computation. The shape of the hardware (blocks, slices, units) is a build-time parameter; the work adapts to it at run time.

*Evidence (measured on Alan's card, ledger numbers in the manual):* builds `hk` to `ht` on a Kintex-7 XC7K480T (YPCB-00338-1P1); widths 1 to 32 lanes; hundreds of jobs correct (500 of 500 in #1718); a 4-block build `ht4s8u32n2i1024d8192j128` with scale tests T1 to T10 passed (#1905 to #1907) and a one-hour soak with no wrong answer in 32,544 jobs (#1912). The soak lost 5 of 889 runs to the USB adapter dropping off the PC; the cause is not known (#1913 to #1915). On top: a shell and browser window, a job editor, an import (recipes, shell command, editor; #1901 to #1904) and a blind-unmixing flow run on real data on the card (#1897, #1902). Documents: `s-core/S_CORE_MANUAL_v4.md`, `IMPORT_GUIDE_v1.md`, `UNMIX_FLOW_GUIDE_v1.md`, and `s-core/score_manual_v1.html` (one page of them all).

*An older S-Core line* on the Tang Nano 20K (UART, 8 slices, designs v5 to v17) still works but is no longer developed (`s-core/archive/README_s-core_2026-11-16.md`).

---

## 4. Hex-N: pattern recognition from counting and adding (branch `Hex-N`) -- EXPERIMENTAL, on hardware

*Stated* (`docs/hex-n/README.md` on the `Hex-N` branch, rewritten 12 Nov 2026): "a set of small hardware designs for recognising patterns in streams of events, built from counting and adding only (no multipliers), taught on the PC and run on an FPGA". It began in Oct 2026 as a hex-cell neuron idea on the Tang Nano 20K and now runs on the Kintex-7 card. Four models: (1) a layered model (detectors, history and prediction, a strategist, a batch judge; played Connect Four and draughts); (2) a detector system and a speech chain for spoken digits, **on the Kintex card on real data: 936 of 1,079 recordings right (86.7 %), every digit equal to the Python reference**; (3) a neural bus network (works on made-up patterns, at chance on real speech); (4) an "upper logic" (Python models on test patterns only). It keeps its own ledger (`docs/hex-n/HEXN_DESIGN.md`) and a direction document. A real data port (PCIe) "waits for another card and PC" (its README).

*I read this from the branch's documents only; I did not run anything from it.* Its README says it is not meant to be merged into `main`.

---

## 5. Onion and other pieces

- **Onion** (`tools/onion`, a git submodule; also its own repository `alh-Imago/Onion`): "a local metadata and search system built on a compressed, self-describing archive format" (its README). In this repository it is the tool that archives superseded material into `archeology/onion/*.onion` (`current/START.md`). The `.onion` files there are archives and are not to be modified.
- **`kintex-timing-repeat-kit`**: see section 1.1; prepared, not run.
- **Ideas outside the repository** (not described here because they are not in it): the cloud-phone front end and the "history-path cells" idea are in Alan's notes, not on these branches.

---

## 6. How the designs relate

```
17 Apr 2026   first commit
   |
   |  May   FULL cell (addressed bus, iCEBreaker)  ------------------> archived (archeology/full-cell)
   |  Aug   STRIPPED (nano) cell, Arria 10 super carrier -------------> Arria 10 = target card, reference for the VM
   |  29 Sep  sub (v4s) and flex (v4sa) families, Tang Nano 20K -----> LIVE: small unit, tools, VM, Workbench, ICM
   |  Oct   same ICM through openXC7 onto the Kintex-7 over JTAG -----> 5 designs, up to 61 cells
   |
   +-- 8 Oct  branch Hex-N forks ---------------------------------------> separate project (counting/adding pattern recognition),
   |                                                                       Tang first, then the same Kintex card
   |
   +-- 29 Oct  tip of main (#1337); S-Core_go forks here
          |
          +-- 12 Nov  S-Core (fusable RV32I slices) on the Kintex card over JTAG -> LIVE on S-Core_go
```

| | UniCell (flex/sub/carrier) | S-Core | Hex-N |
|---|---|---|---|
| what computes | a wiring of small fixed cores; a cell fires when its operands arrive | RISC-V jobs on 1-bit slices fused to 2 to 32 lanes | counting and adding detectors and cell networks |
| what is the "program" | an ICM file (the wiring) | a program plus data; the host plans jobs | taught on the PC, loaded as tables and wiring |
| what changes the hardware's shape | the wiring, at load (reprogram by freeze); the cell family at build | blocks, slices and units at build; width per job at run time | the model at build (four models) |
| scheduling | the handshake or fixed timing in the fabric | a hardware dispatcher; the host plans batches | not stated in the documents read |
| cards used | Tang Nano 20K, Kintex-7 (JTAG), Arria 10 | Kintex-7 (JTAG); older line on the Tang | Tang Nano 20K, Kintex-7 |
| strongest measured result | cycle-exact VM against RTL; 61-cell design on the Kintex; save and restore in flight | 1-hour soak, 32,544 jobs correct; scale tests T1 to T10 | speech chain 936 of 1,079 on the card |

**What they share (stated or measured):** the ledger discipline (numbered, append-only, clone and increment, measurements beat claims); the Kintex-7 card and the open openXC7 flow over JTAG (S-Core and Hex-N both); the VM held to the RTL as the oracle (UniCell); the plan to move to PCIe when a new PC and cards are there (S-Core and Hex-N each say so). **What is not written down:** which S-Core ideas came from UniCell or Hex-N (`S_CORE_TODO.md` section D lists a short lineage note as offered, not asked for).

---

## 6a. How each design led to the others

Only what the documents or Alan's own statements support is written here. Where the record is silent it says so.

**UniCell leads to Hex-N** (documented).
- Hex-N forked from `main` on 8 Oct 2026, the commit "Ledger: Hex-N cell v1" (measured).
- Its design document (20 Oct, section 1) says it "shares its roots" with UniCell: topology is computation, cells wired point to point with their neighbours, no central processor, and building from small proven pieces. It differs in the cell (six faces with lanes, summing, against a register file and NOR gates), in the program (a pattern of settings that is *trained*, against a wiring that is *written*) and in timing (two-phase windows, against clocked dataflow).
- It began on the Tang Nano 20K, the card the UniCell flex and sub cells already ran on, and its Verilog lives in the shared `sub/verilog/` folder (the Kintex base picture lists `sub/verilog/hexn_frame_v7.v`). Later it reached the Kintex card over JTAG, which UniCell had reached in Oct 2026 (#1264 to #1318). The order in time is measured; whether Hex-N's Kintex work reused UniCell's is not stated in what I read.

**UniCell leads to S-Core** (partly documented, partly Alan's account).
- Alan introduced S-Core as a new CPU style *separate from the UniCell cell grid*: one RISC-V instruction set, 1-bit slices that fuse into wider cores, no interrupts. The S-Core README says the same ("separate from the UniCell cell grid"). It is not a development of the cell design.
- What it took over from UniCell is working practice and kit: the numbered, append-only ledger; "clone and increment, never edit"; the MAN file as the record of what each card is (S-Core's picker and shell refer to it); the Tang Nano 20K as the first target and then the Kintex card with the open flow over JTAG; and archiving the superseded versions in an archive folder with Onion files, not deleting them.
- Alan's own statement of the difference (1 Dec 2026, #1746): UniCell is adapted by *programming*, but does not adapt itself; S-Core adapts the work to the hardware at run time, with the host and the dispatcher working together, and its shape is a build-time parameter. That is the one point he gives as part of what S-Core *is*.

**Hex-N and S-Core** (not recorded as one leading to the other).
- I found no document saying a Hex-N result shaped the S-Core design, or the reverse. What they share is the card (Kintex-7, over JTAG), the habits above, and the same limit: both are waiting for a PC with PCIe, and Alan expects every design (UniCell, Hex-N and S-Core) to need redoing for it.
- One planned link, not started: a MAN-style card database serving UniCell, Hex-N and S-Core alike (#1923 and earlier).

**Reading the three together.** UniCell is the root: an idea (computation as wiring), a toolchain (ICM, compilers, VM held to the RTL, Walker, Workbench) and a way of working. Hex-N keeps the root idea and changes what a cell is and how it is programmed (training). S-Core keeps the way of working and the cards and changes the idea: a conventional instruction set made adaptable, in place of a wiring. If this reading is wrong or too neat, Alan is the one to correct it; the facts above it are sourced, the framing is mine.

---

## 7. Hardware, as the documents state it

| card | used by | state (stated) |
|---|---|---|
| Tang Nano 20K (Gowin GW2AR-LV18, 27 MHz) | UniCell flex/sub; the small unit; Hex-N's first detectors; the older S-Core line | LIVE; the current UniCell target |
| Kintex-7 YPCB-00338-1P1 (XC7K480T) | UniCell designs via openXC7; S-Core; Hex-N | LIVE over JTAG; its PCIe (brought up in June 2026) failed later and JTAG still works (`STATUS_MAP.md`, 9 Oct); Alan says this card is partly broken; the USB adapter drops (#1913 to #1915) |
| Arria 10 IEI Mustang-F100-A10 | the stripped-cell super carrier | target card; PCIe/BAR0 bring-up stalled; Alan has two identical cards and plans them for a new PC with PCIe and DDR (#1911, #1923) |
| ESP32, SD, HW-262 shield | the small unit | LIVE on the board (`STATUS_MAP.md`) |

---

## 8. Where to start

| you are | read |
|---|---|
| new to the project | root `README.md`, then `docs/PROJECT_PHILOSOPHY.md` |
| working on the UniCell cells | `sub/README.md`, `docs/README.md`, `docs/STATUS_MAP.md` |
| using the S-Core card | `s-core/S_CORE_MANUAL_v4.md`, `s-core/IMPORT_GUIDE_v1.md` (or open `s-core/score_manual_v1.html`) |
| looking at Hex-N | the `Hex-N` branch, `docs/hex-n/README.md` |
| catching up on the current state | `current/START.md`, `current/latest.md`, the end of `points/points_active.md` |

---

## 9. What this page has not checked, and open questions

- Every design's own claims are *stated* here, taken from its documents. I re-measured only the git facts in section 1.1. The hardware results are not re-run.
- `STATUS_MAP.md` is from 9 and 20 Oct 2026; UniCell states after that are as the later ledger and the root README (24 Oct) say, which I have not compared line by line.
- The `Hex-N` branch was read only through its README and file lists; it is 374 commits behind `main`, so some of `main`'s later changes are not on it.
- Decided by Alan on 8 Dec: update `Hex-N` (done, #1925: merged `main` into it) and write the lineage (section 6a). Still open: whether `main` should receive `S-Core_go` (728 commits ahead).
- Not read: the full contents of `sub/README.md` (85 KB), `tools/README.md` (39 KB) and the archived full-cell documents beyond their headings.
