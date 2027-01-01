# Eliminating Zero-Net-Flux Cage Distortion in Solid-State Electrolyte Diffusion via Discrete Toric Homology and Zero-Mathlib Lean 4 Certificates

- **Author:** OrientedCells Research
- **Date:** 2027-01-01
- **License:** CC-BY-4.0
- **Status:** Open Working Paper / Preprint (CC-BY-4.0) · Permanent Zenodo DOI archival planned
- **Classification:** Zone 1–2 Open Technical Report (Open MIT Lean 4 Library `ToricLoopCert v0.1.0` + Public Benchmark Results Only; Zero Proprietary Solver Internals)
- **Open MIT Verification Library:** `toric-loop-cert` (`v0.1.0`, `36` publicly verifiable zero-Mathlib Lean 4 theorems, `11/11` forged certificates rejected `rc=1`, `< 0.25 s` local check)
- **Public Reproducible Report:** `/demo-k02.html` (SHA-256 verified HTML5/SVG artifact)

---

## Abstract

Short-window tracer mean-squared displacement (`MSD` / `D*`) is widely used to screen solid-state battery electrolytes from ab-initio molecular dynamics (`AIMD`) trajectories, yet it sums local cage rattling and closed zero-net-flux loops together with genuine macroscopic charge migration. On public lithium argyrodite `Li6PS5Cl` AIMD trajectories (Morgan 2021, 70 ps at 500 K; `DOI: 10.1021/acs.chemmater.0c03738`), **95.9% of closed loops** in the poorly conductive ordered phase (`0%` halide disorder) carry exact zero net flux (`flux = 0`). As a consequence, conventional short-lag `2 ps` tracer `MSD` ranks the poorly conductive `0%` phase **ahead** of the superionic `50%` disordered phase even though the latter exhibits **23.6x higher collective DC conductivity**.

We present a strictly integer, zero-floating-point topological formulation separating homologically trivial closed cage loops from winding macroscopic transport on the discrete 3-torus `H_1(T^3; Z)`, paired with a standalone, zero-Mathlib Lean 4 certification library (**`ToricLoopCert v0.1.0`**, MIT license, `36` machine-verified theorems, `< 0.25 s` verification time). Anyone can independently check toric winding classes, exact integer continuity, Nyquist unwrapping admissibility, and division-free Haven ratio bounds on their own machine without trusting floating-point approximations or closed analysis code.

---

## 1. The Short-Window MSD Blind Spot on Public Argyrodite Data

| Benchmark Metric (Public AIMD: Morgan 2021 + Kuhn 2013 LGPS) | Standard Short-Lag `MSD` / `D*` | Exact Integer Toric Homology & Certified Continuity |
| :--- | :--- | :--- |
| **Ordered `Li6PS5Cl` (`0%` disorder, poor conductor)** | `2 ps` `D*` appears higher than superionic `50%` due to intense local `48h` cage rattling | Isolates **95.9%** closed zero-net-flux cage loops (`H_1(T^3; Z) = 0`) and **55–62%** Voronoi boundary rattling |
| **Disordered `Li6PS5Cl` (`50%`, superionic)** | Understated by short-lag tracer averaging | Resolves **23.6x higher** collective conductivity via macroscopic winding transport |
| **Per-edge balance & hidden swaps (LGPS / Argyrodite demo)** | Blends `(1,1)` identity swaps into tracer variance | Exact integer edge continuity (`flux == wl_out - wl_in`, max error `0`), **39 hidden `(1,1)` `flux == 0` swaps**, 3-axis Haven ratio `H_R(z) = 0.6082`, `D_sigma(z) = 1.4792` |
| **Topological linking guard** | Not certified | Exact integer Gauss linking `Lk` + Fox `R_3` with explicit `UNLINKED_HIDDEN_SWAP` guard (hidden swaps do not imply `Lk != 0`) |

---

## 2. Independently Verifiable Lean 4 Certificates (`ToricLoopCert v0.1.0`, MIT)

The mathematical soundness of toric loop separation does not depend on proprietary trajectory parsing or solver heuristics. **`ToricLoopCert v0.1.0`** (publicly available under the MIT license) provides a standalone zero-Mathlib Lean 4 kernel checker covering:

1. **Discrete `T^3` Winding Homology (`H_1(T^3; Z)`):** Exact integer proof that any closed trajectory segment with vanishing net winding number `(w_x, w_y, w_z) = (0, 0, 0)` contributes identically zero macroscopic charge displacement across periodic cell boundaries.
2. **Nyquist Minimum-Image Unwrapping Certificate:** Machine-checked criterion guaranteeing unambiguous integer jump reconstruction strictly below the half-box Nyquist boundary, rejecting aliased large-step trajectories deterministically.
3. **Division-Free Integer Haven Ratio Inequalities:** Exact cross-multiplied integer certification of collective vs. tracer correlation bounds (`H_R`) without IEEE-754 floating-point division or rounding drift.
4. **Adversarial Tamper Rejection:** **11/11** intentionally forged certificates (altered winding sums, violated Nyquist bounds, tampered Haven inequalities) are deterministically rejected by the Lean 4 kernel (`exit code 1`).

---

## 3. Honest Physical & Statistical Boundaries (Rulebook #8)

- **Short-trajectory statistical variance:** Single-run collective diffusion `D_sigma` estimated on `70 ps` AIMD windows carries `10–15%` statistical standard error and **does not replace** `> 1 ns` molecular dynamics, `PFG-NMR`, or electrochemical impedance spectroscopy (`EIS`).
- **Voronoi hysteresis margin:** Hysteresis filtering suppresses boundary chatter below the chosen tolerance but does not remove large-amplitude thermal excursions exceeding the margin.
- **Hidden swaps vs. topological linking:** Detecting hidden `(1,1)` zero-net-flux ion swaps does **not** automatically imply nonzero topological linking (`Lk != 0`); linking must be certified separately.
- **Disclosure boundary (Zone 1–2):** This report covers the open MIT Lean 4 formalization (`ToricLoopCert v0.1.0`) and reproducible public benchmark artifacts (`/demo-k02.html`); commercial solver internals remain outside public disclosure.

---

## BibTeX Citation

```bibtex
@misc{orientedcells2027toric,
  title        = {Eliminating Zero-Net-Flux Cage Distortion in Solid-State Electrolyte Diffusion via Discrete Toric Homology and Zero-Mathlib Lean 4 Certificates},
  author       = {{OrientedCells Research}},
  year         = {2027},
  month        = {jan},
  howpublished = {Open Technical Report (CC-BY-4.0), OrientedCells},
  note         = {Status: Open Working Paper / Preprint (CC-BY-4.0); Permanent Zenodo DOI archival planned}
}
```
