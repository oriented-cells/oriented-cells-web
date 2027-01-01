# Machine-Checked Formal Libraries Below 450 MB RAM: Five Zero-Mathlib Lean 4 Packages (`405` Theorems) and Empirical Memory Pitfalls in Lean `v4.38`

- **Author:** OrientedCells Research
- **Date:** 2027-01-01
- **License:** CC-BY-4.0
- **Status:** Open Working Paper / Preprint (CC-BY-4.0) · Permanent Zenodo DOI archival planned
- **Classification:** Zone 1–2 Open Formal-Verification Engineering & Empirical Lean `v4.38` Profiling
- **Open MIT Repositories:** `exact-rank-cert`, `exact-knot-z`, `cubical-dec`, `period-schur-z`, `toric-loop-cert`, and `lean-kernel-fasttrack` (`v1.2.1`, root `action.yml`)
- **Public Reproducible Report:** `/demo-k04.html` (SHA-256 verified HTML5/SVG artifact)

---

## Abstract

Formal verification in Lean 4 often assumes heavy monolithic dependencies (`Mathlib`) and high-memory CI runners (`64–256 GiB` RAM), placing independent machine-checked certificate libraries out of reach for ordinary laptops. We demonstrate that complete, adversarial-hardened Lean 4 verification libraries can run strictly on `prelude + Init` (**zero Mathlib dependencies**), building in **under 2 seconds** and **under 450 MiB peak RSS** on a `16 GiB` consumer workstation.

We summarize two open-source engineering contributions available today under the MIT license:
1. **Five Standalone Zero-Mathlib Lean 4 Libraries (`405` publicly verifiable theorems across `17` modules, `0 sorry`, `0 native_decide`, standard axioms only):** `ExactRankCert` (`83`), `ExactKnotZ` (`112`), `CubicalDEC v0.2.0` (`135`, including 4D Hodge star `Hodge4D.lean`), `PeriodSchurZ` (`39`), and `ToricLoopCert v0.1.0` (`36`), rejecting **52/52** adversarially forged certificates (`exit code 1`).
2. **Empirical Low-RAM Profiling of Lean `v4.38.0-rc2` & Static Linter (`LeanKernel-FastTrack`):** Four self-contained `Init`-only (`<= 34`-line) A/B reproducers directly measured on `Lean v4.38.0-rc2` (`15.34 GiB` RAM in WSL 2, `-j 1 -M 2500`, `empty.lean` baseline `367.6 MiB` RSS) quantifying elaboration, linter, and kernel proof-checking overheads invisible on large servers — paired with 13 deterministic static linter rules (`LK01..LK13`) in MIT `LeanKernel-FastTrack`.

---

## 1. Five Open Zero-Mathlib Lean 4 Certificate Libraries (MIT)

| Library (MIT) | Publicly Verifiable Theorems | Modules | Tamper Rejection | Mathematical Scope |
| :--- | :---: | :---: | :---: | :--- |
| **`ExactRankCert v0.1.0`** | `83` | `3` | Pass (`rc=1`) | Exact rational matrix rank (`rk_Q`) & single-knockout (`KO-1`) certificates |
| **`ExactKnotZ v0.1.0`** | `112` | `4` | Pass (`rc=1`) | Integer Kauffman bracket / Jones polynomial & `Q_56` mutant separation |
| **`CubicalDEC v0.2.0`** | `135` | `5` | Pass (`rc=1`) | 3D/4D cubical discrete exterior calculus, Poincare lemma, square-root-free Huang, 4D Hodge star `Hodge4D.lean` |
| **`PeriodSchurZ v0.1.0`** | `39` | `3` | Pass (`rc=1`) | Periodic identifiability, Pisano period `pi(N)`, integer Block Schur certification |
| **`ToricLoopCert v0.1.0`** | `36` | `2` | `11/11` (`rc=1`) | Discrete toric loop homology `H_1(T^3; Z)`, division-free Haven ratio & Nyquist unwrapping |
| **Total Open MIT Surface** | **`405`** | **`17`** | **`52/52` rejected** | **All `0 sorry`, `0 native_decide`, standard Lean 4 axioms only, `< 2 s` build** |

---

## 2. Four Directly Measured `Init`-Only Low-RAM Pitfalls in Lean `v4.38.0-rc2`

All measurements below were collected across `3` warm runs on `Lean v4.38.0-rc2` (`x86_64-unknown-linux-gnu`, `15.34 GiB` RAM, `-j 1 -M 2500`, baseline `empty.lean` = `0.198 s` wall, `367.6 MiB` Peak RSS; Working RSS = `Peak RSS - 367.6 MiB`):

| `Init`-Only Reproducer (`<= 34` LOC) | Before (Wall / Peak RSS / Working RSS) | After Fix (Wall / Peak RSS / Working RSS) | Measured Reduction |
| :--- | :---: | :---: | :--- |
| **1. Unused `deriving DecidableEq, Repr, BEq`** (`24` structs) | `2.481 s` / `428.1 MiB` (`+60.5 MiB`) | `0.447 s` / `395.0 MiB` (`+27.4 MiB`) | **`-82.0%` wall (`5.55x`), `-33.1 MiB` peak RSS (`-54.7%` working)** |
| **2A. Nested `min` in `omega`** (`1` theorem, 7-stage cascade) | `0.648 s` / `414.9 MiB` (`+47.3 MiB`) | `0.324 s` / `387.3 MiB` (`+19.7 MiB`) | **`-50.0%` wall, `-27.6 MiB` peak RSS (`-58.4%` working)** via `Nat.min_le_left` + `generalize` |
| **2B. `ac_rfl` on 16-term `Nat` sums** (`24` theorems) | `1.045 s` / `399.0 MiB` (`+31.4 MiB`, kernel `468 ms`) | `0.541 s` / `392.5 MiB` (`+24.9 MiB`, kernel `7.1 ms`) | **`-48.2%` wall, `65.9x` faster kernel checking, `-6.5 MiB` peak RSS** via direct `Nat.add_comm` |
| **3. Local nested `exists` + `and` `have` blocks** (`16` theorems) | `1.514 s` / `433.8 MiB` (`+66.2 MiB`) | `0.366 s` / `384.6 MiB` (`+17.0 MiB`) | **`-75.8%` wall (`4.14x`), `-49.2 MiB` peak RSS (`-74.3%` working)** via flat top-level helpers |
| **4. Term-mode `fun h =>` vs. `abbrev` combinator** (`24` theorems) | `0.867 s` / `412.9 MiB` (`+45.3 MiB`, lint `46.9 ms`) | `0.519 s` / `392.4 MiB` (`+24.8 MiB`, lint `16.6 ms`) | **`-40.1%` wall, `-64.6%` linting, `-20.5 MiB` peak RSS (`-45.3%` working)** |

Alongside these four patterns, static rule checks in **`LeanKernel-FastTrack`** (`LK01..LK13`, MIT) catch multi-use `let` zeta-duplication (`O(2^6)` blow-ups), operand-reversed `Nat` arithmetic in kernel reduction, and unsafe axioms (`sorry`, `native_decide`) in `< 0.2 s` before CI builds run (live demo at `/demo-k04.html`).

---

## 3. Honest Empirical Boundaries (Rulebook #8)

- **Toolchain specificity:** Memory and timing figures were measured directly on `Lean v4.38.0-rc2` (`Linux x86_64`, `15.34 GiB` RAM); exact elaboration and kernel footprints can change across future upstream Lean 4 releases.
- **Linter scope:** `LeanKernel-FastTrack` is a deterministic static lexical/structural linter for known pure-kernel reduction traps (`LK01..LK13`) and lock-free axiom-purity checks — it complements, and never replaces, Lean's own kernel typechecker.
- **Verification transparency:** The `405` theorems above are 100% publicly downloadable and verifiable today under MIT; additional internal research modules remain private during early-stage development and are excluded from this engineering paper.

---

## BibTeX Citation

```bibtex
@misc{orientedcells2027lean4ram,
  title        = {Machine-Checked Formal Libraries Below 450 MB RAM: Five Zero-Mathlib Lean 4 Packages (405 Theorems) and Empirical Memory Pitfalls in Lean v4.38},
  author       = {{OrientedCells Research}},
  year         = {2027},
  month        = {jan},
  howpublished = {Open Technical Report (CC-BY-4.0), OrientedCells},
  note         = {Status: Open Working Paper / Preprint (CC-BY-4.0); Permanent Zenodo DOI archival planned}
}
```
