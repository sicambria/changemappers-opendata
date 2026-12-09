# RDG source harmonization: decision record

**Date:** 2026-12-09
**Status:** Decided; implementation pending
**Scope:** the RDG AI Analysis Master Specification, the Changemappers app (`sicambria/changemappers`), this repository, the changemappers.org RDG pages, and the RDG notes on HackMD (`@jovokepzok`).

## Background

A cross-check of all RDG sources found two different 30-goal title sets under the same ids (`RDG01`–`RDG30`).

- **Published set:** the HackMD framework v0.3 and its Part III page (`rdg-30goals-short`), the visible Goals Explorer, the evaluation template, the app's cause content, seeds and locales, and the master specification.
- **Alternative set:** the hidden schema.org metadata (JSON-LD `ItemList`) of the Goals Explorer page. The app's taxonomy module (`src/lib/taxonomy/index.ts`) and product doc (`docs/product/rdg-taxonomy.md`) were built from it in May 2026, and this repository mirrors it. Nothing defines these goals: there are no descriptions, indicators or questions for them. The set drops three of the framework's five foundational goals (13, 19, 28), Bioregional Governance and Equality.

Options were scored 0–100 for fidelity to the RDG spirit (inner–outer integration, pluralism, implementation over rhetoric, anti-capture), coherence with the framework's own logic, and cost. The chosen option and its score are recorded below.

## Decisions

### 1. Canonical goal list (90)
The published set is canonical. The app taxonomy module, its product doc and the Explorer metadata are corrected to it, and this repository re-syncs. Ids stay unchanged; titles and slugs change. The drift report's current recommendation (rewrite content toward the module titles) is reversed.

### 2. Concepts unique to the alternative set (92)
The nine concepts with no published counterpart are kept as sub-themes of published goals and listed publicly as candidates for a future v0.4, open to community deliberation:

| Concept | Published goal(s) |
|---|---|
| Psychological Sovereignty | 5, 17 |
| Meaning & Purpose Infrastructure | 6, 15 |
| Relational Competence | 3 |
| Commons & Shared Wealth | 14, 15, 23 |
| Distributed Power & Anti-Capture | 19, 20 |
| Intercultural & Interspiritual Governance | 20, 22, 6 |
| Cultural Memory & Living Heritage | 6, 26, 30 |
| Epistemic Diversity | 5, 23 |
| Regenerative Finance | cross-cutting financing architecture (framework Part V), not a goal |

In this repository they are represented as SKOS concepts related to (or narrower than) the published goals.

### 3. Inner development: plurality instead of IDG-centrality
The Inner Development Goals (IDG) framework is useful but is one methodology among several, not the default. Its documented limits (Western-centred epistemology, individualism, the risk of "inner-washing", competency rather than maturation framing) are set out in the Changemappers analyses at `changemappers.org/gar/idg.html` and `hackmd.io/@jovokepzok/idg-and-beyond`.

- **3a. RDG 3 title (85):** "Inner Development Competencies" becomes **"Inner and Relational Maturation"**.
- **3b. Method (92):** a federated set of lenses with GHDF (the Global Human Development Framework from *Beyond the Inner Development Goals*: four orienting tensions, three stances, three conditions for growth) as the meta-frame that holds them side by side without ranking them. Rules for any analysis:
  - use at least two lenses, at least one of them non-Western;
  - where the affected community has its own tradition, that tradition leads;
  - Indigenous lenses are used only with the voice and governance of the community that holds them, never extracted;
  - the risk of inner-washing is named explicitly.
- **3c. Lenses:**
  - Western developmental psychology: **IDG**.
  - Eastern contemplative (88): **Buddhism with Zen method.** Buddhist content (dependent origination, the four immeasurables, the Middle Way). Zen method (not clinging to texts or frameworks, beginner's mind, practice over concept, koan-like friction fitted to the person), also applied reflexively to the analysis itself. Paired with a structural-accountability safeguard, because claimed transmission outside texts has historically shielded teachers' authority.
  - Indigenous and relational: **Buen Vivir / Sumak Kawsay** (Andean, including Ayni reciprocity), **Ubuntu**, **Haudenosaunee Seven Generations**, **Anishinaabe Seven Grandfather Teachings**. The Anishinaabe teachings require the most care against extraction.
- **3d. Risk 8 (85):** "IDG operationalization gap" becomes **"Inner-development operationalization gap"**, with a note on the original name, in both the specification and the HackMD v0.3 risk register.

### 4. RDG 4 title (85)
"Leadership Maturity Standards" becomes **"Developmental and Distributed Leadership"**, which avoids certification framing and reflects GHDF's Elder stance and distributed leadership.

### 5. Site evaluation template, RDG 9, 10, 15, 16 (90)
Restore the canonical titles. Move the misplaced questions to the goals they fit: post-growth and rebound (Jevons) to RDG 14; community wealth to RDG 15; planetary boundaries and novel pollutants to RDG 8 or 7. Keep the ocean questions under RDG 10, and note oceans as a v0.4 gap. Write new questions for RDG 9 (food and soil), 15 (livelihood quality) and 16 (resilient infrastructure).

### 6. Template source of truth (80)
The interactive site template is the master. The HackMD template becomes its readable mirror at v2.0.

### 7. Changemaker roles (82)
One unified role set on both the Transition page and the Goals Overview toolkit, adding Indigenous knowledge holders, educators and care workers, and funders.

### 8. Home of the master specification (88)
This repository is the primary home (`docs/rdg/`). HackMD carries a public copy that states clearly that it is a mirror, links back to the exact GitHub file and commit, and shows the specification version and the date of the last sync.

### 9. Specification format (70)
Domains II–V are converted to the bullet-list format of Domain I.

### 10. Small fixes (approved together)
- Replace the Explorer's hidden metadata list with the published goals; correct its author to Changemappers.
- CARE on the Transition page: "Collective Action" becomes "Collective Benefit".
- CC BY-SA 4.0 footer on the RDG HackMD notes.
- Full domain names on the project landing page.
- Align the Explorer's RDG 29 title with HackMD ("Civilization-Scale Transition Strategy").
- Link the whitepaper from the RDG project page.

### 11. Website deployment
Website changes are made in the local source (`~/git/web/sites/changemappers.org`), shown as before/after, and deployed only after explicit approval.

## Renames ripple

Decisions 3a and 4 rename two published goals. Every surface carrying goal titles is updated: the HackMD framework and Part III, the Explorer (visible and metadata), the Overview, the template, the app's cause content and es/hu locales (translation needed), this repository's taxonomy, and the specification.
