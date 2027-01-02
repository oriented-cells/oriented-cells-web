# Exact Integer Metabolic Topology Auditing: 45,081 FBA-Blind Cofactor Pools Across 108 BiGG Models and Non-Paralog Convergence in `Human-GEM v2.2.0`

> **MANDATORY SAFETY NOTICE — COMPUTATIONAL RESEARCH ONLY — NOT MEDICAL ADVICE:** All metabolic topology results, double-knockout (`2-KO`) gene pairs, and database-curation reports in this paper are static computational and data-hygiene analyses over public genome-scale models. They are **not medical, clinical, diagnostic, or therapeutic advice**, make zero clinical claims, and every predicted gene pair requires independent wet-lab `CRISPR dKO` validation.

- **Author:** OrientedCells Research
- **Date:** 2027-01-01
- **License:** CC-BY-4.0
- **Status:** Open Working Paper / Preprint (CC-BY-4.0) · Permanent Zenodo DOI archival planned
- **Classification:** Zone 1–2 Open Technical Report & Reproducible Database Curation
- **Open MIT Tool Repository:** `raf-crnt-audit` (`v1.6.1`, zero external runtime dependencies, exact rational/integer `Q/Z` arithmetic, root `action.yml`)
- **Public Reproducible Report:** `/demo-k13.html` (SHA-256 verified HTML5/SVG artifact)

---

## Abstract

Steady-state Flux Balance Analysis (`FBA`) relies on floating-point linear programming (`float64`) optimizing a chosen biomass objective. As a result, conventional pipelines can silently absorb extreme stoichiometric denominators (`10^7–10^21`) within solver tolerances, miss conserved topological cofactor pools in `ker(S^T)` that remain invisible to a single biomass objective, and inherit curated gene-protein-reaction (`GPR`) annotation artifacts without flagging them.

Using our open-source, zero-dependency, exact rational/integer (`Q/Z`) auditor **`RAF-CRNT-Audit v1.6.1`** (MIT license, zero floating-point arithmetic, zero RNG), we report four reproducible empirical findings across public metabolic and synthetic-lethality resources:

1. **108/108 BiGG Genome-Scale Models (`45,081` FBA-Blind Cofactor Pools):** Exact `Q/Z` reduced row-echelon conservation analysis runs across all 108 public BiGG models — auditing human `Recon3D` (`5,835 x 10,600`) in `< 0.5 s` — uncovering **45,081 FBA-blind topological `2-KO` cofactor pools** and **129 structural synthetic-lethality candidates**.
2. **Non-Paralog Convergence Blind Spot in `Human-GEM v2.2.0`:** Across **44** structural enzymatic `2-KO` gene pairs on `Human-GEM v2.2.0` (`8,349 x 12,677`, `DOI: 10.1126/scisignal.aaz1482`), **88.6% (`39/44`) are non-paralogs (`0%` sequence identity)** — systematically missed by both steady-state FBA and sequence-paralog `CRISPR dKO` screening libraries — yet show **`31.82x` functional enrichment** in `STRING >= 0.4` (`p = 4.34e-20`, e.g., `FASN+OXSM [ACP]`, `ECI2+EHHADH`).
3. **Four Reproducible `Human-GEM v2.2.0` SBML3-FBC Curation Findings:** Exact rational arithmetic and our monomeric paralog-`AND` filter (zero false positives on genuine obligate heterodimers such as `HADHA/HADHB`) identified four concrete curation items prepared as a reproducible report for `SysBioChalmers/Human-GEM` maintainers:
   - `GBGT1` (evolutionarily inactivated human Forssman synthase pseudogene, `R_MAR08198`, `PMID:23255552`),
   - monomeric Class II PI3K `AND`-clauses across 5 reactions (`PIK3C2A and PIK3C2B`, `PMID:34857952`),
   - monomeric `CYP4F2 and CYP4F3` in `R_MAR05427`,
   - exact rational denominator `max_den = 25,000,000` in biomass stoichiometry `R_MAR12140`.
4. **`SynLethDB 3.0` Citation & Label Hygiene Audit (`985` Rows):** Live verification against NCBI PubMed `esummary` on `Human.SL.detailed.tsv` (`Zenodo 22843223`) uncovered a double ETL error on all **985 standalone `Decipher` (`A549;MDA468;PC3`) rows**: they store `pubmed_id = 3965078` (an unrelated 1985 *Cancer* paper) from truncating `PMC3965078` (`PMID:24150940`, the unrelated Sanger DECIPHER CNV database), whereas `SynLethDB 1.0` (`PMID:26516187`) identifies the `Decipher` source as the unpublished Cellecta bi-specific shRNA DECIPHER Project (so `pubmed_id` should be cleared to `""` or cite `PMID:26516187`, not `24150940`). We also quantified **38.8% (`14,708 / 37,943`)** non-experimental rows still mixed inside `Human.SL.detailed.tsv` alongside wet-lab screens.

---

## Quantitative Summary Table

| Public Dataset / Resource | Exact `Q/Z` Measurement (`RAF-CRNT-Audit v1.6.1`) | Primary Reference / Source |
| :--- | :--- | :--- |
| **BiGG Models (`108` models)** | `45,081` FBA-blind topological `2-KO` cofactor pools; `129` SL candidates; `Recon3D` audited in `< 0.5 s` | BiGG Models Database |
| **`Human-GEM v2.2.0` (`8,349 x 12,677`)** | `44` enzymatic `2-KO` gene pairs (`39/44 = 88.6%` non-paralogs, `31.82x` `STRING >= 0.4`, `p = 4.34e-20`) | `DOI: 10.1126/scisignal.aaz1482` |
| **`Human-GEM v2.2.0` Curation** | `4` reproducible SBML3-FBC curation issues (`GBGT1`, `PIK3C2A/B`, `CYP4F2/3`, `max_den = 25,000,000`) | `PMID:23255552`, `PMID:34857952` |
| **`SynLethDB 3.0` (`37,943` rows)** | `985` standalone `Decipher` rows with double ETL error (`3965078` ← `PMC3965078` Sanger CNV vs. Cellecta shRNA `PMID:26516187`); `38.8%` non-experimental rows in `Human.SL.detailed.tsv` | `Zenodo 22843223`, `PMID:26516187`, NCBI `esummary` |

---

## Honest Modeling & Safety Boundaries (Rulebook #8)

- **COMPUTATIONAL RESEARCH ONLY — NOT MEDICAL ADVICE:** Nothing in this report recommends medical interventions, drug targets, or clinical actions.
- **Static stoichiometry only:** `RAF-CRNT-Audit` certifies exact stoichiometric conservation (`ker(S^T)`), Feinberg CRNT deficiency, Hordijk–Steel `maxRAF` vs. `maxCAF`, and Boolean `GPR` knockout cascades. It does **not** solve dynamic enzyme kinetics (`ODE`), Gibbs free-energy thermodynamics (`Delta G`), metabolic regulation, or tissue-specific gene expression.
- **Mandatory experimental validation:** Every computationally predicted `2-KO` pair is a structural hypothesis requiring independent wet-lab `CRISPR dKO` / `DepMap` confirmation.

---

## BibTeX Citation

```bibtex
@misc{orientedcells2027metabolic,
  title        = {Exact Integer Metabolic Topology Auditing: 45,081 FBA-Blind Cofactor Pools Across 108 BiGG Models and Non-Paralog Convergence in Human-GEM v2.2.0},
  author       = {{OrientedCells Research}},
  year         = {2027},
  month        = {jan},
  howpublished = {Open Technical Report (CC-BY-4.0), OrientedCells},
  note         = {Status: Open Working Paper / Preprint (CC-BY-4.0); Permanent Zenodo DOI archival planned. Computational research only -- not medical advice}
}
```
