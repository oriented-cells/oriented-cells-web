# Asymptotic Separation of 4-Point ETG Tensors: Exact UDCP vs. Erasure-Mask Code Pairs (EMCP), Non-Monomial `Z[epsilon]` Degenerations, and Zero-Mathlib Lean 4 Verification

- **Author:** OrientedCells Research
- **Date:** 2027-01-01
- **License:** CC-BY-4.0
- **Status:** Open Working Paper / Preprint (CC-BY-4.0) · Permanent Zenodo DOI archival planned
- **Classification:** Zone 1–2 Pure Mathematics & Machine-Checked Verification (Standalone)
- **Full LaTeX Source:** `etg-emcp-separation-2026.tex` (1:1 SHA-256 verified preprint manuscript)
- **Related Open Repositories (MIT):** `exact-rank-cert` (`83` publicly verifiable Lean 4 theorems), `cubical-dec` (`135` theorems), `toric-loop-cert` (`36` theorems); `ETG-PortAudit` (pre-release)

---

## Abstract

We establish a sharp asymptotic separation between two explicit 4-point integer tensors central to the square-geometry problem of Entanglement-Assisted Tensor Geometry (M. Eto, `arXiv:2612.39031v1`, App. C): Eto's transpose-symmetric tensor `W'_2 = X_2 + 2e_{0101} + 2e_{1010}` and the unimodular transpose-asymmetric tensor `U_* = X_2 + 2e_{0010} + 2e_{0101} + 2e_{1000}` (`det K_{U_*} = +1`, `rk_diag(U_*) = 4`).

1. **All-Powers Kronecker Spectral Non-Squareness:** Extending Eto's Remark C.14 from `N = 1` to every finite tensor power `N >= 1`, we prove that `charpoly((K^{\otimes N})^\sharp K^{\otimes N})` is never a square over `Q` for either `K_{W'_2}` or `K_{U_*}`, and characterize the `Q`-irreducible cubic factor `x^3 - 3x^2 + 35x - 1` of `K_{U_*}^\sharp K_{U_*}` together with the 9-point Crofton blindness barrier.
2. **Exact Binary UDCP Ceiling on `(W'_2)^{\otimes N}`:** Every coordinate restriction — including diagonally asymmetric `(A, A', B, B')` cuts with arbitrary nonzero diagonal scaling — and every monomial `Z[epsilon]`-degeneration of `(W'_2)^{\otimes N}` reduces one-to-one to a binary Uniquely Decodable Code Pair `UDCP(A, complement(B))`. By Lei Yu's upper bound (`arXiv:2609.33625v1`), every monomial `Z[epsilon]`-degeneration of `(W'_2)^{\otimes N}` is trapped strictly below `C_Sigma < 1.4800634` bits/copy. Furthermore, over any strictly ordered commutative ring, no diagonally symmetric restriction `(A, A', A, A')` can extract `X_k <= (W'_2)^{\otimes N}` for any `N >= 1` and `k >= 2`.
3. **Full Ternary EMCP Capacity `log_2 3` on `(U_*)^{\otimes N}`:** In sharp contrast, every Erasure-Mask Code Pair (`EMCP`) with constant-weight masks `B` induces a pure-integer coordinate restriction `X_{|A|, |B|} <= (U_*)^{\otimes N}` with zero `epsilon`-degeneration and zero auxiliary EPR pairs (and an exact equivalence for every `F_2`-linear codebook `A`). Elementary double counting over `F_2^{w x N}` via `4|GL_w(F_2)| > 2^{w^2}` proves `4(N+1)|A||B| > 3^N` for all `N >= 1` alongside the tight ceiling `|A||B| <= 3^N`, pinning the pure-`Z` coordinate `EMCP` capacity of `U_*` to the full ternary limit `log_2 3 ≈ 1.5849625` bits/copy (`F(U_*; y_square) >= 2 log 3 > 3 log 2`).
4. **General Non-Monomial `Z[epsilon]` Degenerations & Asymmetric Obstructions:** Extending to non-monomial polynomial degenerations of arbitrary degree `d >= 0`, we prove: (a) no diagonally symmetric non-monomial degeneration of any degree extracts `c * X_k` (`k >= 2`) from `(W'_2)^{\otimes N}`; (b) a universal flattening ceiling `M_1 M_2 <= 4^N` for any 4-qubit tensor power; (c) an all-`N` degree-2 family yielding `X_{42,42} <=_4 (U_*)^{\otimes 8}` with `42^3 = 74,088 > 65,536 = 2^16`, beating the degree-1 symmetric rate `2/3` purely over `N`; and (d) five sharp asymmetric obstructions closing `N = 1` all-`d`, all-`N` polynomial-scaled asymmetric degenerations, all `N = 2, d = 0` entangled linear restrictions (`max M_1 M_2 = 6`), all-`N` Hadamard-basis monomial degenerations (`< 1.4800634`), and all `N = 2, d = 1` unscaled entangled asymmetric non-monomial degenerations to `X_{M_1, M_2}` (`M_1, M_2 >= 3`).

---

## Finite-`N` Milestone Benchmarks on `(U_*)^{\otimes N}` vs. Literature

| Tensor / Milestone | Method Class | Sum-Rate `C_Sigma` (bits/copy) | Significance vs. Prior Bounds |
| :--- | :--- | :---: | :--- |
| Eto (App. C, 2-pt bound) | Asymptotic ETG | `sqrt(2) ≈ 1.41421` | Reference lower bound |
| Eto (Thm. C.4 / C.8) | Algebraic ETG | `1.44064` / `1.4389` | Reference algebraic bounds |
| Yu (`arXiv:2609.33625v1`) | All binary UDCP | `< 1.4800634` | Upper bound trapping all monomial `(W'_2)^{\otimes N}` |
| Lindstrom (1969) | Linear binary UDCP | `<= 1.50000` | Classical linear UDCP threshold |
| `U_*` pure-`Z` EMCP (`N = 28`) | Pure-`Z` coordinate cut | `> 1.41421` | Surpasses Eto's `sqrt(2)` two-point bound |
| `U_*` pure-`Z` EMCP (`N = 34`) | Pure-`Z` coordinate cut | `> 1.44064` | Surpasses Eto's Theorems C.4 and C.8 |
| `U_*` pure-`Z` EMCP (`N = 50`) | Pure-`Z` coordinate cut | `>= 1.4832` | Strictly surpasses Yu's binary UDCP ceiling `1.4800634` |
| `U_*` pure-`Z` EMCP (`N = 62`) | Pure-`Z` coordinate cut | `>= 1.5005` | Strictly surpasses Lindstrom's `3/2` threshold |
| `U_*` asymptotic limit (`N -> inf`) | Pure-`Z` coordinate EMCP | `= log_2 3 ≈ 1.5849625` | Full ternary capacity ceiling |

---

## Verification Standard & Explicit Scope Boundary

- **Machine-checked formalization:** Every theorem in the accompanying LaTeX preprint (`etg-emcp-separation-2026.tex`) is machine-verified in Lean 4 (`v4.38.0-rc2`) with `0 sorry`, `0 admit`, `0 native_decide`, `0` custom axioms, and `0` floating-point arithmetic; all four core separation, non-monomial, and asymmetric obstruction modules compile strictly on `prelude + Init` (`<= 450 MB` peak RSS, zero Mathlib dependencies).
- **Honest open frontier (Boundary #8):** This paper is 100% self-contained pure mathematics and makes zero physical claims. We explicitly do **not** claim an unconditional upper bound on general unscaled diagonally asymmetric non-monomial `Z[epsilon]`-degenerations of degree `d >= 2` at `N >= 2` (or the rectangular `X_{4,2}/X_{2,4}` slice at `N = 2, d = 1`); that sharply narrowed algebraic frontier remains open.

---

## BibTeX Citation

```bibtex
@misc{orientedcells2027etgemcp,
  title        = {Asymptotic Separation of 4-Point ETG Tensors: Exact UDCP vs. Erasure-Mask Code Pairs (EMCP), Non-Monomial Z[epsilon] Degenerations, and Zero-Mathlib Lean 4 Verification},
  author       = {{OrientedCells Research}},
  year         = {2027},
  month        = {jan},
  howpublished = {Open Working Paper / Preprint (CC-BY-4.0), OrientedCells},
  note         = {Status: Open Working Paper / Preprint (CC-BY-4.0); Permanent Zenodo DOI archival planned}
}
```
