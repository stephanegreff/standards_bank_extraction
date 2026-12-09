# standards_bank_extraction

Automated extraction of a curated LC-MS(/MS), UV-DAD and retention-index spectral bank from
Bruker `.d` folders of commercial pure standards, for compound identification in complex
chromatograms (pollen and bee-product metabolomics).

This repository ships **both** the extraction software and the bank produced with it:
31 flavonoid standards (2 injections each, positive and negative ion mode, 62 LC-MS runs)
acquired on a Bruker impact II qTOF in DDA with 6 collision-energy windows
(50-10 / 10-20 / 20-40 / 30-60 / 40-80 eV ramps).

## Contents

| File | Description |
| --- | --- |
| `standards_bank_extraction.py` | Extraction software, version **2026-12-09i** (single file, Python 3, no external dependencies). md5 `f1c538b4f511a6a142cb12d8192bc37a` |
| `standards_bank_master.csv` | The bank: **249 entries** (adduct-level), 27 fields: identity (name, formula, exact mass, InChIKey, SMILES, CAS), measured m/z, ppm error, retention time, retention index (paraben scale), UV λmax, MS/MS energies & top fragments, acquisition date, chromatographic method, quality grade |
| `standards_bank_ms.mgf` | MS/MS spectral library (MGF, one spectrum per precursor/adduct/energy window) |
| `standards_bank_uv.mgf` | UV-DAD spectral library (MGF, λmax-annotated UV spectra) |
| `standards_bank_methods.csv` | LC method registry (column, flow, gradient, oven temperature, solvents, acquisition dates) |
| `standards_bank_report.md` | Full run report of the 2026-12-04 production run (62 files, 31 compounds) |
| `standards_bank_summary.xlsx` | Per-compound summary (Excel) |
| `fiche_standards_bank_extraction.pdf` | Software datasheet (validation harness: 2050 of 2068 tests PASS; the 18 remaining failures are pre-existing harness scenarios unrelated to the bank data) |

Raw mzML files (62 runs, converted from `.d` with
[d2mz](https://github.com/stephanegreff/d2mz), lock-mass corrected) are
deposited on GNPS2 (MSMS-Chooser reference-library workflow) rather than on GitHub.

## Method highlights

- Quadratic ppm calibration (3-parameter model `ppm(m) = a + b/m + c*m`), with automatic
  per-file/polarity drift correction when needed (production run: 23 corrections,
  drift from -49.1 to +13.6 ppm).
- Retention times anchored on UV/DAD peaks when available; retention indices on the
  homologous paraben scale (9 paraben + p-hydroxybenzoic acid standards, RI 600-1400).
- MS/MS collected per collision-energy window; quality grade A/B/C per entry
  (A = 3+ energies merged across analyses).
- Acquisition date and chromatographic method parsed automatically from the native
  Bruker `SampleInfo.xml` / `.method` files (never from file copy dates).

## What is new in version 2026-12-09i

- A calibrant zone is declared in the wrong mode only if its own-mode references have
  also failed (fixes about 380 false WRONG MODE verdicts on sodium formate calibrant
  zones whose dense early-matrix peaks matched the longer opposite-mode reference list
  on raw counts).
- A compound's own injections are identified by the CAS anywhere in the file name (fixes
  the HighEnergyCollision campaign whose file names start with the compound name).
- One RT and one RI per injection in the synthesis statistics, since all adduct rows of
  an injection share the same UV-anchored peak (RT_n_analyses now counts real injections).
- Retention-index anchors are guarded against non-monotonic tables: an anchor that
  breaks the RT/RI elution order is dropped with a console warning (false match or
  missing standard in the acquisition).
- The DAD cube database is now closed once per file at the end of the scan loop (fixes
  "Cannot operate on a closed database" crashes on files carrying several targets).
- The interactive launch menu is removed: a double-click without argument runs the
  normal bank-amendment flow directly (the targets RT/RI scan stays reachable via the
  `--scan` flag for automated callers).

## Funding / acknowledgement

This work was carried out within the **BEEMED** project, funded by the French
Agence Nationale de Sécurité Sanitaire de l'Alimentation, de l'Environnement et du Travail
(ANSES) through the PNR EST programme (grant **n° 22-EST-063**), with partners including
the IMBE (Mediterranean Institute of Biodiversity and Ecology), MSN facility, Marseille.

## License

- Software (`standards_bank_extraction.py`): **PolyForm Noncommercial License 1.0.0**, the same license as the [d2mz](https://github.com/stephanegreff/d2mz) releases. Everyone may use, modify and redistribute the code freely for any **noncommercial** purpose, charitable, educational and public research organizations are expressly covered regardless of funding. **Commercial use requires prior written permission from the author.** See [LICENSE](LICENSE).
- Bank data (all CSV, MGF, XLSX, MD and PDF files): **Creative Commons Attribution 4.0 International (CC BY 4.0)**.

## References

- Script deposition: HAL hal-05897572.
- d2mz converter: HAL hal-05875902 / https://github.com/stephanegreff/d2mz
