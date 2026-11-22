# standards_bank_extraction

Extraction of a reference standards bank (MS1, multi-energy MS2, UV/DAD, RT/RI)
from LC-MS/MS acquisitions of pure compounds, for the identification of
molecules in complex chromatograms (metabolomics / natural products).

Developed at the **MetabolomicS and Natural product chemistry facility (MSN)**
of the **Institut Mediterraneen de Biodiversite et d'Ecologie marine et
continentale (IMBE, Aix-Marseille Universite)** in the frame of the
[BEEMED](https://www.anses.fr/fr/system/files/APR2022-Recueil-des-resumes-projets-retenus.pdf)
project.

## What it does

Given a folder of acquisitions, the script amends a compound bank
(`standards_bank_master.csv`) with, for each pure reference standard
injected:

- **MS1**: exact mass, measured m/z, error in ppm, detected adducts
  (the script scans the full list of adducts supported by the instrument
  and only keeps those that really exist, by decreasing intensity,
  obligatorily co-eluting within +/- 0.1 min);
- **MS2**: spectra at multiple collision energies (MGF export +
  top fragments in the master), chimeric ions above the precursor removed;
- **UV/DAD**: chromatograms and spectra, purity, lambda max, anchor-based
  RT (system peaks / solvent front excluded from detection);
- **RT / RI**: retention times, retention indices from parabens RI
  standards, mean values across injections and polarities in a synthesis
  workbook (`standards_bank_summary.xlsx`).

Quality safeguards include automatic mass recalibration on the calibrant
cluster zone (with calibration borrowing between files of the same mode,
wrong-mode detection), UV->MS offset measured once per folder, solvent-front
and blank handling, and an amendment preview before any write to the bank.

Supported inputs: **Bruker .d folders natively** (auto-installed pyBaf2Sql,
with local-copy acceleration for network drives), **mzXML exports** and
**indexed mzML**, with UV chromatograms (UV/chrom) and DAD cubes
(.u2 / xlsx). An optional `standards_provenance.csv` file documents the
commercial origin of the standards (provider, reference, lot purity).

Mixtures are supported: files named like `NEG_MX_014_STD_1_28994.d`
(polarity + mixture code) are resolved through a `melanges.csv` table
(columns `melange;cas;ph_code`): every compound of the mixture is measured,
ions of compounds outside the mixture are ignored as impurities.

## Requirements

- Python 3.8+, **pure standard library** (no third-party package to install);
  the optional pyBaf2Sql reader for native Bruker .d folders is installed
  automatically at first launch (internet required once).

## Usage

```
python standards_bank_extraction.py <folder_with_acquisitions>
```

The master bank CSV, MGF spectra, summary workbook and run report are
written / amended at the end of the run (a preview is shown first).

## Tests

`test_e2e_en.py` is a self-contained end-to-end harness (more than
2000 checks): it generates synthetic mzXML/mzML/UV fixtures on the fly
and validates the complete pipeline. To run it outside the original
development machine, place both files in the same folder and adjust the
`RACINE` constant at the top of the harness. A handful of environment
checks require pyBaf2Sql installation rights (internet at first launch).

Current version: `2026-11-22ba` - md5 `d5eb8912f9c800d21af24afb9a516784`.

## Funding / Acknowledgements

This work is part of the **BEEMED** project (coordinated by the Centre
d'Ecologie Fonctionnelle et Evolutive, CNRS / Universite de Montpellier),
funded by the French Agency for Food, Environmental and Occupational
Health & Safety (Anses) under the 2022 call for research projects of the
PNR EST programme (Programme national de recherches
Environnement-Sante-Travail), grant reference **BeeMed - 22-EST-063**,
and carried out at the Institut Mediterraneen de Biodiversite et d'Ecologie
marine et continentale (IMBE, Aix-Marseille Universite).

## License

GPL-3.0 - see [LICENSE](LICENSE). Everyone (academics, students, industry)
may use and modify this software freely; the only constraint is that any
product redistributing it or a derivative of it must be published under
GPL-3.0 with its source code: the code may not be embedded into a closed
proprietary product.
