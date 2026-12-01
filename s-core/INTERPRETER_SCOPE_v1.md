# The interpreter system: scoping (ledger #1725, 1 Dec 2026)

**Status: a scope, not a design.** Nothing here is built, and no code was written for it. Facts are read from the files named or measured (ledger number given); everything else is labelled **candidate** (a requirement I propose, for Alan to accept, change or drop) or **question**. If this note and the code disagree, the code is right.

**What Alan said (1 Dec, 10:56 to 11:00):** the system has so far been built around the maths jobs; over JTAG that is the limit; real program interaction needs the PCIe side; do the scoping first and spec the real requirements; this reflects on the other designs too, which will also need testing over PCIe, but that is for when it happens; for that he has two Arria 10 660 cards, "plenty of space to play in".

---

## 1. What exists today (the parts an interpreter would join)

| piece | where | what it does now |
|---|---|---|
| Host command set | `host_sc.py` | the bytes the host sends the card: `V` (version), `C` (counters), `R`, `H` (hold: queue tasks, start none), `G` (go), `O k` (select block), `W` / `M` / `L` (code word, shared-RAM word write / read), `B X Y` (regions, windows, library), `P` / `Q` (submit a task, ask its state), `Z`, `T`, `U`, `E` (sizes, status, per-slice usage, trap cause). It says nothing about how the bytes travel. |
| Link | `jtagport.py`, setting `port` | `jtag` (USB FT232H through openocd) or any serial device. The shell already has this as a replaceable layer. |
| On-card script runner | `batch.py`, `sc_block_v11.v` (batch sequencer), `far_copy` | each block runs a **script of 4-word steps from far RAM with no host involved**: LOAD_CODE, LOAD_DATA, SUBMIT (with a width per job), WAIT, SAVE, JUMP, END and the region steps (`BATCH_FORMAT.md` section 5). It is the nearest thing on the card to an interpreter: a fixed instruction set for moving data and starting jobs, no arithmetic and no branches except JUMP to the next script. |
| Job programs | `programs/*.s`, `register`, `make` | RV32I assembly per job kind; `make` turns a small recipe (`add 5 xor arg shl 1 then sum`, and `mul`) into assembly plus its Python answer. Every program runs on the host instruction-set simulator before the card, and every result is compared with the host's answer (project rule: no silent wrong answers). |
| Pipelines and big data | `from=` / `argfrom=`, `addbig`, `many`, waves (`scwaves`) | a job may read the answers of **one** earlier job (up to about 247 words); each stage is its own wave; data longer than one window is cut into piece-jobs and put back together on the host (#1548). |
| Width choice | `lw`, `lw auto`, profile and estimate settings | a job asks for 2**lw slices; the host can choose per job from a card profile; the width does not change the answer. |

*Read, not traced to the end:* the block's header comment says its copy engine and sequencer own the far-RAM port, and the cores work on the block's code store and shared RAM. **I did not check whether any core instruction can reach far RAM directly** (it matters for 4.3).

*Measured (JTAG, #1548, #1718, #1722):* a status read takes 3 to 9 ms; far-RAM load runs at about 4,800 to 9,800 words a second (not proportional to the words); a 100-job run computes in 0.55 s and takes 2.1 s to load; 500 jobs compute in 2.27 s and take 5.2 s to load. So the host time of a big design is mostly the cable, and every round trip costs seconds, not microseconds.

*Not found:* no S-Core file names an Arria 10 build, a PCIe endpoint or a PCIe host driver. The repository's Arria 10 material belongs to the UniCell line (`current/START.md`: IEI Mustang-F100-A10, JTAG-only so far, configuration is volatile SRAM that a host restart or PCIe re-enumeration wipes). Which exact part your two cards carry (you said 660; START.md mentions a GX660) I have not checked.

---

## 2. What "interpreter" could mean here (three different things)

| tier | what it is | needs | state |
|---|---|---|---|
| **T1 job-graph layer** | you write array-style work (map, reduce, prefix, pipelines); it compiles to jobs, dependencies, widths and scripts | host only; works over JTAG, in waves | seed exists: `make`, `from=`, waves, `lw auto` |
| **T2 host runtime with interaction** | a program loops, branches on card answers, keeps jobs flowing, reacts within milliseconds | a fast link (PCIe), so polling and loading cost microseconds not seconds | nothing; JTAG cannot do it usefully (each iteration is a wave, seconds) |
| **T3 on-card control** | the card runs a script or a small bytecode interpreter itself, so a loop needs no host trip | either richer sequencer steps (hardware change) or a bytecode interpreter written as a job program (fits the code store: 128 to 1024 words, and the 247-word window) | the sequencer exists in its minimal form (section 1); a bytecode job does not |

These are not alternatives to pick between: T1 is the language, T2 and T3 are where it runs when something has to react.

---

## 3. Requirements

Each line says where it comes from: **fact** (read or measured, it is a constraint), **Alan** (he said it), **candidate** (mine, to decide).

### A. The description of work (the language, whatever form it takes)
- **A1 candidate.** One neutral description of a piece of work: jobs, their data, dependencies, width intent. It must not depend on whether JTAG or PCIe carries it. (Why: Alan wants the other designs tested over PCIe too; the same test files should run on both.)
- **A2 fact.** It must produce what exists: job files and the 4-word scripts. Nothing in `jobcomp`, `scbatch`, `scwaves` is to be edited; new versions are clones (project rule).
- **A3 candidate.** Every construct has a **host reference answer** and runs on the instruction-set simulator before it reaches a card (what `make` and `register` already do). A construct without a reference is not allowed.
- **A4 candidate.** Widths: the language may say nothing (the planner chooses, as `lw auto` does) or say a width; the answer never depends on the width (fact: it does not today).
- **A5 candidate.** Limits are checked at compile time with the sizes in plain words, as the code-store check does (#1715): code words, 247-word window, far RAM, units per block.
- **A6 question.** What data does it work on: 32-bit integer words only (today), or also fixed point or floating point (section G of the to-do list is undecided)? This changes what the language must offer.

### B. Execution model
- **B1 fact.** No interrupts, no pre-emption: a job runs to its end; a core cannot call the host. Any interaction is the host (or the sequencer) polling and then starting more jobs.
- **B2 fact.** A block runs one batch at a time: jobs are submitted together, the next batch starts when the last finishes (`BATCH_FORMAT.md`). Fused jobs: blocks x units per block at once (measured, #1693 to #1712).
- **B3 question (the key one).** What does "program interaction" mean to you? Four candidates: (i) the next job depends on the last answer (loop until it settles); (ii) data is fed in while jobs run (a stream); (iii) answers must be seen within a stated time (how many milliseconds?); (iv) several host programs share one card. Each asks more of the link than the one before.
- **B4 candidate.** A program must be able to say what it needs of the card (blocks, units, code words, far RAM) and be refused with sizes if the loaded build cannot give it (the label already says what is on the card, #1722).

### C. The link (JTAG now, PCIe later)
- **C1 candidate.** A transport interface of a few calls: send command bytes, read the reply, bulk-write a far-RAM range, read a range, read status. `jtagport.JtagSerial` is one implementation; PCIe would be a second. Nothing above the interface knows which.
- **C2 candidate.** The interface must allow bulk movement of far RAM without the 4,800 to 9,800 words a second of JTAG (the PCIe design decides how; I have no PCIe number measured).
- **C3 fact, carried over.** The Arria 10 card loses its configuration when the host restarts or PCIe re-enumerates (START.md). The shell's link check and card label (#1722) are the pattern: before any run, check the card still holds the expected build, and say in plain words what to do if not.
- **C4 candidate.** The same test batches (`window_run_*.score`, the ladders) run unchanged over either link, so a PCIe build can be compared line by line with its JTAG result.

### D. Trust
- **D1 fact (project history).** The old failures were silent wrong answers. So: every result is compared with the host's answer; traps are read and shown (`trap`); a result is never reported correct without that comparison.
- **D2 candidate.** Anything the interpreter generates is shown on request (as `code KIND` shows assembly), so a result can be traced to instructions.

### E. The user
- **E1 Alan.** He is not a programmer and dictates by voice; a later primer is wanted that "takes the user by the hand" through each stage (said 1 Dec, 10:53; for later).
- **E2 candidate.** Error messages in plain words with what to check first, as the link check does.

### F. Not allowed
- **F1.** No edit of a proven file; no token, password or key in any file; ledger append-only; prediction written before a build or a run (project rules).

---

## 4. The other designs (what PCIe means for them)

- **4.1 (Alan, #1721).** The JTAG line, the older S-Core models and the Tang line are to be revisited when a working tower PC exists; all builds then move to PCIe for fuller testing. **Candidate requirement:** each build family needs a PCIe top (an endpoint block that carries the command bytes and bulk far-RAM traffic) and a host side that implements the transport interface of C1. The block, dispatcher and cores need not change: the host bridge is the only part that talks to the outside (read, `sc_top_k7_v23.v` and the block header).
- **4.2 Arria 10.** Two cards, per Alan's account plenty of room. Candidate use: the first place a PCIe S-Core top is tried, with a build much larger than the Kintex 80 % target allows (a size estimate for it does not exist: the picker has Kintex data only; nothing measured on Arria 10 for S-Core). Open: the exact part, its PCIe hard IP and the host driver route (not checked here).
- **4.3 Core reach.** If a core could read far RAM directly (not checked), T3 and streaming would need no sequencer change; if it cannot, T3 means richer sequencer steps (a hardware change on every line) or a bytecode job that works only from its window and code store.

---

## 5. Options for the language itself (reading, not a decision)

| option | what it is | for | against |
|---|---|---|---|
| **O1 grow `make`** | more steps, conditions, loops over a window; emit `from=` pipelines | smallest step; reuses the check chain (A3); fits T1 | steps are per-word; hard to say a whole pipeline |
| **O2 a small array language** | a few verbs (map, reduce, scan, zip) over arrays of words with an IR of jobs and dependencies; compiled to `make`-style programs and job files | matches the maths jobs; one IR for both links (A1) | a language to design and test; width choice and chunking rules to write |
| **O3 a bytecode job** | an interpreter in assembly running scripts in a core | T3 without hardware change | tiny code store and window; slow per operation (a core is one bit wide: one word of a multiply loop cost 31,700 clocks in software and 2,250 with the multiply unit on one slice, #1586) |

My reading, a reading only: O2 on top of O1, with the IR written down first (section 6, step 2), is the least risky, because the IR is the part that must survive the move to PCIe. O3 is worth a feasibility look only after the core-reach question (4.3) is answered.

---

## 6. What can be done now (no card), and what has to wait

1. **Alan answers the questions of section 7** (B3 above all).
2. **Write the IR on paper**: jobs, data, dependency edges, width intent, limits; with five worked examples taken from jobs that already run (`vsum`, `wb_heavy7`, a three-stage pipeline of #1548, a prefix over 1,000 words with `addbig`, a mixed-width batch). Check that the existing shell can express each one.
3. **Read the RTL** for core reach to far RAM (4.3) and for what the sequencer could take as a new step (read only).
4. **Draft the transport interface** (C1) from `jtagport.py` and the command set, and list which calls a PCIe design would have to serve.
5. Later, with the tower PC: a PCIe top on the Arria 10 (and Kintex), measure the real figures, then fix C2 and C3 against them.

Waits for the build queue (Alan, 1 Dec): the `ht4s8` builds, the shell text fixes, the cut-rule check and scale tests T3 and T4. None of the steps above touches them.

## 7. Questions for Alan

1. **What does interaction mean** (B3: i to iv)? And what response time matters, even roughly (10 ms, 1 s, a minute)?
2. **Data:** integer words only for now, or also fixed or floating point (A6)?
3. **First user:** you running maths jobs at scale (T1), or someone writing programs that talk to the card (T2)? That decides whether PCIe is a prerequisite or a later upgrade.
4. **Which designs get the PCIe treatment first:** Kintex `ht` or the Arria 10, and is a build for the Arria 10 a goal in itself (a much larger S-Core)?
5. **Language shape:** do you prefer something close to what you type now (more steps in `make`) or a separate array-style notation?
6. **The primer** (E1): written for the shell as it is, or after the language exists?
