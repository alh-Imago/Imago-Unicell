# The import guide (v1, 8 Dec 2026)

For Alan and for anyone who gets an S-Core card from him. It explains how to take a data file (a CSV, an `.xy` scan, a plain text file, or any file's raw bytes) and turn it into numbers the S-Core flows and jobs can use, without writing code.

**How to read the labels.** *Measured* = seen on a real run (the ledger number is given). *Read* = read from the code, not measured. Anything else is a plan. If this guide and the code disagree, the code is right: tell Alan.

Run everything from the `s-core` folder of your checkout (for example `~/Imago-Unicell-score/s-core`).

---

## 1. What the import does, in one minute

A data file arrives as a table: columns of numbers, or rows, or just bytes. A job on the card wants a plain list of whole numbers. In between there is usually some work: cut the scan to the range you care about, remove the background, scale it, turn it into whole numbers. The import is a way to write that work down once, as a **recipe**, and then apply it to a file, a whole folder of files, or a single column.

There are three parts, and you can use any of them without the others:

| part | what it is | file |
|---|---|---|
| the **recipe** | a small saved description of the steps (four blocks, section 2) | `recipes/NAME.json` |
| the **shell command** `import` | applies a recipe to a file or folder, or applies a batch of job commands to one column or row of a file (section 3) | `score_shell_v49.py` |
| the **import editor** | a web page where you build and test a recipe by clicking, then download it (section 4) | `editor/import_editor_v1.html` |

The engine under all of them is `import_engine_v1.py` (ledger #1901). Nothing in the import touches the card by itself: the card only gets involved when a recipe's output is a list of commands and you ask the shell to run them (section 3.1).

---

## 2. The recipe: four blocks

A recipe is a JSON file with the format name `import_recipe_v1` and a name. It has four blocks, in the order Alan sketched them on 7 Dec 2026.

**1. Input — how to read the file.** *Layout* is `columns` (each column is a variable; headings, if there are any, are in row 1), `rows` (each row is a variable; headings in column 1) or `bytes` (the file's bytes read as 32-bit words, least significant byte first, the way the card reads text). *Headings* is yes or no. If there are no headings you give the variables names (for example `C1`, `C2`). A recipe's own name uses a to z, 0 to 9 and `_` only, starts with a letter and has at most 24 characters (read, `import_engine_v1.py`).

**2. Actions — the action library.** An action has a label (a name you choose, for example `Clean`) and a chain of steps to do. Each step is an action word with its values (a number, or the name of a column). A label may use other labels (written `@label`). There are three kinds of words:

- *Import actions* (real numbers, done on the PC): `cover lo hi` (leave the scan out if it does not reach `lo` to `hi`), `resample n lo hi`, `baseline window`, `normalise`, `scale01`, `signature nd`, `quantise posmax wtot`, `fadd fsub fmul fdiv` (by a number or a second column), `to_words scale`, `to_float`.
- *Byte actions* (whole words, as the card's programs treat them): `byte N` (byte N of each word, 0 is the least significant), `unpack4` (a word into its four bytes), `pack4`, `bswap`, `hswap`, `crc32` (the standard CRC-32 of the words taken as bytes, the same as `programs/crc32.s`).
- *Job-designer words* (the same words as the job editor: `add 5`, `shl 2`, `xor arg`, `diff`, `prefix`, `pair add`, `... then sum`): they use the card's 32-bit arithmetic exactly. A function saved in the designer's library can be used as `func:NAME`.

**3. Steps — the data entry.** A numbered list. Each step says which columns it reads (*from*), which action label to apply, and the names of the columns it makes (*result*). Later steps may read the results of earlier ones.

**4. Output — what comes out.** One of three kinds:

- `mixture`: a position column and a weight column (for example the 64 equal-mass points of a PXRD scan);
- `table`: named columns;
- `commands`: a text template filled in once per row, giving a listing of shell commands. It is only a listing: nothing runs until you say so (section 3.1).

**A saved recipe is never changed under its name.** Saving a different recipe under an old name is refused; a new version gets a new name (for example `pxrd_4_21_v2`).

### The recipe that exists today

`recipes/pxrd_4_21_v1.json` turns a powder X-ray diffraction scan (an `.xy` file: position, counts) into 64 equal-mass points, as `unmix_import_v1.py` does (ledger #1896). In plain words: leave the scan out if it does not cover 4.0 to 21.5; resample to 2048 points over that range; remove the background (a rolling minimum over 1.5 units); scale to unit mass; cut into 64 slices of equal mass. The output is a `mixture`.

---

## 3. The shell command `import`

Start the shell (no card is needed for `preview`, `dry`, or `save`):

```
python3 score_shell_v49.py
```

Type `help import` for the short form of what follows. There are two forms.

### 3.1 Form one: a recipe and a data file or folder

```
import RECIPE SOURCE [preview] [save FILE] [run]
```

- `RECIPE` is a `.json` file, or just the name of one in `recipes/` (for example `pxrd_4_21_v1`).
- `SOURCE` is one file or a folder. A folder is read **below** as well: every file in it and in its sub-folders whose ending is `.xy`, `.csv`, `.dat` or `.tsv` goes through the recipe; other files are ignored. (Read, `import_engine_v1.py`.)
- If a path has spaces in it, put it in double quotes.
- `preview` prints, for the first file, the values after every step, so you can see what each step did.
- `save FILE.npz` keeps a `mixture` or `table` result; `save FILE.score` writes a `commands` result as a batch file.
- `run` runs a `commands` result as a batch. **`run` only works for a recipe whose output is commands.** For a `mixture` or a `table` the shell refuses it, with a sentence saying so (#1916).
- A file whose scan does not cover the range (the `cover` step) is left out and the shell says which one and why; it is not an error.

Example (measured on Alan's own PXRD set, #1916 and #1917):

```
import pxrd_4_21_v1 "/path/to/Adam Tollitt 1" save /tmp/pxrd_recipe.npz
```

Result: `31 files read, 1 left out` (the left-out scan, `AT027-36_...`, covers 4.00 to 10.83 only), 31 mixtures of 64 points, saved.

### 3.2 Form two: a batch of job commands applied to one column or row

```
import BATCH.score DATAFILE (column C | row R | bytes) [headings yes|no] [dry]
```

You write a batch file of ordinary shell commands once, using placeholders, and the shell fills them with the numbers of one series from a data file:

| placeholder | replaced by |
|---|---|
| `{data}` | the numbers of the series, as a list |
| `{n}` | how many numbers there are |
| `{name}` | the name of the series (its heading, or `C1`...) |

`column C` takes column C (a number, or its heading), `row R` takes a row, `bytes` takes the file's bytes as 32-bit words. The numbers must be whole numbers from 0 to 4,294,967,295 (the card's 32-bit words). `dry` shows the lines the batch would run and runs nothing, so try it first.

The example batch `batches/import_sum_v1.score` adds, takes the maximum and takes the xor of `{data}` and shows the answers. Measured on Alan's machine (#1903): a column holding `7 5 12` gave `24` for the sum and `12` for the maximum.

If the data file is not there, the shell now says so by name ("cannot read FILE.csv: no such file or folder"). A heading or a name written in capitals in an example (`FILE.csv`, `NAME`) is a placeholder: replace it with a real name.

---

## 4. The import editor

A single web page: `editor/import_editor_v1.html`. Open it from the S-Core window with the **Import editor** button in the header (it opens at `/editor/import` in a second window; measured on the card machine, window v38, #1910), or double-click the file. It needs nothing installed: the page contains no network calls (read: no `fetch`, no `XMLHttpRequest`, no `WebSocket` in `import_editor_v1.html`).

It has four sections, top to bottom:

1. **Input.** Choose a data file, say how to read it (columns, rows, bytes; headings or not) and see the first lines of the file.
2. **Actions.** The action library (section 2): pick words, give values, name the labels.
3. **Steps.** The data entry table: which columns, which action, which result names.
4. **Output.** The kind (mixture, table or commands), the recipe as JSON, and buttons to download it, copy the shell command (`import NAME FOLDER`), save or open a whole project, and **Keep in this browser** (it refuses to keep a *different* recipe under a name that is already kept, the same rule as section 2).

The page checks the recipe as you build it and tells you in plain words what is missing. Its example recipe is the PXRD one and equals `recipes/pxrd_4_21_v1.json` except for the `about` text (tested by `test_import_editor_v1.py`, 16 checks pass).

Not done yet: reading the job designer's saved functions (`func:NAME`) inside the editor, a "send to the shell window" link, and showing the values after every step in the editor itself (the shell's `preview` does that).

---

## 5. Two small checking tools

Both run on the PC, no card, from the `s-core` folder.

- `python3 compare_import_v1.py FILE.npz FOLDER` checks that the recipe import gives the same patterns as `unmix_import_v1.py`, scan by scan. **Measured on all 31 usable PXRD scans: largest difference 0 in positions and 0 in weights (#1917).**
- `python3 scan_distance_v1.py FILE.npz FRAGMENT [FRAGMENT ...]` shows how alike scans are (mean absolute difference of the 64 positions), with the smallest, median and largest distance over all pairs for comparison. It shows similarity only, never proof that two scans are a repeat of one sample (#1918).

---

## 6. What is and is not joined up

- The import tests are `test_import_engine_v1.py`, `test_import_editor_v1.py` and the import checks in `test_score_shell_v49_2.py`; all pass (#1903, #1904, #1909).
- **The recipe import and the blind-unmixing card flow are two separate paths today.** `unmix_blind_flow_v4.py --xy FOLDER` loads the `.xy` files with `unmix_import_v1.py` itself and does not read a saved recipe or its `.npz`. The patterns are identical (section 5), so nothing is lost, but the two are not yet connected. A version of the flow that reads the `.npz` from `import ... save` would join them (not made).
- `import ... run` of a `commands` recipe has not been tried on the card; the batch form (section 3.2) has been run on the real card machine (#1903).
- The data itself (Alan's son's AT027 scans) is not in the repository; it stays on Alan's machine.

---

## 7. Where things are

| what | where |
|---|---|
| the engine | `import_engine_v1.py` |
| the shell side | `import_shell_v2.py` (used by `score_shell_v49.py`) |
| saved recipes | `recipes/` |
| example batch | `batches/import_sum_v1.score` |
| the editor | `editor/import_editor_v1.html` |
| the checking tools | `compare_import_v1.py`, `scan_distance_v1.py` |
| ledger entries | #1896 and #1897 (PXRD import and the blind runs), #1901 (engine), #1903 (shell command), #1904 (editor), #1908 (shell v49, missing-file message), #1916 to #1918 (real-data checks) |
