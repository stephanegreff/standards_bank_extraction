#!/usr/bin/env python3
"""
Automatic extraction of a molecular standards bank.

Reads Bruker acquisitions (native .d via Baf2Sql, or mzXML exports)
and the associated UV data (DAD cube or ASCII chromatograms),
measures every standard of the master file (m/z and ppm error,
retention time taken from the UV peak, retention index interpolated
on the standards, UV purity, MS2 spectra per collision-energy
window), then writes the bank: MS2 spectra MGF (one block per adduct
and energy, plus the composite spectrum), UV spectra MGF, amended
master, colored Excel summary and text report. The constants below
control polarities, adducts, windows and thresholds.
"""

import base64
import csv
import glob
import json
import math
import os
import re
import shutil
import sqlite3
import stat
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zlib


DOSSIER_MZXML   = "."
MASTER_CSV      = 'standards_bank_master.csv'
PROVENANCE_CSV  = 'standards_provenance.csv'
MELANGES_CSV    = 'melanges.csv'
RI_CSV          = "ri_calibrations.csv"
MGF_SORTIE      = 'standards_bank_ms.mgf'
UV_MGF          = 'standards_bank_uv.mgf'
SYNTHESE_XLSX   = 'standards_bank_summary.xlsx'
RAPPORT_MD       = 'standards_bank_report.md'
METHODS_CSV     = 'standards_bank_methods.csv'
JOURNAL_TXT     = 'standards_bank_journal.txt'
LEGACY_MASTER   = "banque_MS_master.csv"
LEGACY_UV_MGF   = "banque_uv.mgf"
LEGACY_MS_MGF   = "standards_bank.mgf"

MZ_TOLERANCE_PPM   = 10.0
RT_FENETRE_MIN     = 60.0
RT_MIN_XIC         = 0.3
MIN_POINTS_PIC     = 3
FENETRE_MS_MIN     = 0.75

RESCAN_COMPLET    = True    # nothing in the UV windows ->
                           # COMPLETE MS RE-READING of the file (the
                           # compound may elute outside any
                           # detected UV window)

MS2_ADDUITS_EXCLUS = {"[M+Na]+"}

FENETRE_ADDUITS_MIN = 0.1
ADDUIT_BRUIT_REL    = 0.005
# 2026-11-25a: if the preferred adduct ([M-H]-/[M+H]+) is not
# retained by the strict co-elution rule (+/- FENETRE_ADDUITS_MIN,
# a sambubioside-like case: apex shifted by one peak width -> line
# [M-H]- lost whereas its MS2 exists), a SECOND pass re-measures it
# in an enlarged window around the apex of the OTHER REAL adducts of
# the same compound: the co-eluting reference remains the group, but
# a shift in the shape of the peak no longer ejects the main adduct
RESCUE_FENETRE_ADDUITS_MIN = 2 * FENETRE_ADDUITS_MIN

FENETRE_ANCRAGE_MIN = 0.5
# An MS apex elected farther than this from the MAJOR UV peak
# can never take its UV anchor on a distant minor peak: a
# single-standard file has ONE main compound (validated
# upstream) and its peak IS the major UV peak -> back to the
# major peak, contraindre() re-elects the real apex there
# (2026-11-22cb: five POS apexes at 12.7-15.9 min were
# self-validated on a late minor UV peak)
MAX_ELOIGNEMENT_MAJ_MIN = 2.0

# cc2: the DAD cube spectrum is anchored on the LOCAL apex of the
# reference trace within this many SECONDS of the expected time - the
# UV->MS offset varies run to run (20 s observed on 29029: DAD peak
# at 7.00 min, MS RT 7.33) and the fixed 6 s collapsed the window
FENETRE_ANCRAGE_DAD_SEC = 45.0

CALIBRANT_RT_DEBUT = 0.10
CALIBRANT_RT_FIN   = 0.25
CALIBRANT_TOL_PPM  = 10.0
DERIVE_ALERTE_PPM  = 5.0

RECALIBRER              = "auto"
RECALIBRER_SEUIL_PPM    = 5.0
RECALIBRER_MIN_CLUSTERS = 5
RECALIBRER_TOL_PPM      = 50.0

PARABEN_MOTIF    = "paraben"
ETALONS_RI = [
    ("acide_gallique",         170.02153,                   600),
    ("p_hydroxybenzoique",     138.03174,                   700),
    ("methyl_paraben",         152.04734,                   800),
    ("ethyl_paraben",          166.06299,                   900),
    ("propyl_paraben",         180.07864,                   1000),
    ("butyl_paraben",          194.09429,                   1100),
]
PARABEN_ADDUITS = {"NEG": "[M-H]-", "POS": "[M+H]+"}


def est_fichier_paraben(nom):
    """True if the file is a paraben RI standard - detection
    is CASE-INSENSITIVE: "parabens", "PARABENS",
    "Parabens"... are all recognised."""
    return PARABEN_MOTIF.lower() in os.path.basename(nom).lower()

DOSSIER_UV        = "UV"
UV_EXTENSIONS     = (".txt", ".asc", ".csv", ".uv", ".dat")
UV_LAMBDA_MIN     = 200.0
UV_LAMBDA_SOLVANT_MIN = 240.0
                            # solvent zone (lambda < 240 nm):
                            # MeOH/water/formic acid absorb everything
                            # there and the DAD is noisy -> EXCLUDED
                            # from the .u2 spectrum (the "maxima" there
                            # are solvent, not compound bands)
UV_SEUIL_REL      = 0.05
UV_PICS_FUSION_MIN = 0.05   # co-eluting peaks at several lambdas
UV_PICS_MAX       = 16      # TOTAL cap after the multi-lambda union
UV_FUSION_NM      = 5
UV_EPAULEMENT_PROM = 0.25   # prominence < 25 % of the peak height
                            # -> shoulder ("sh" in uv_lambda_max)
UV_CUBE_FIABILITE_SEUIL = 0.12
                            # .u2 cube: UNSTABLE channel (erratic gain of
                            # the real 2018 DAD, e.g. 343-364 nm) if its
                            # value deviates from the median of its
                            # kept neighbours by MORE THAN 12 % of the max
                            # of the spectrum -> EXCLUDED (a real band is
                            # SMOOTH along the wavelength axis)

DOSSIER_UV_CHROM  = "UV/chrom"
UV_OFFSET_SEC     = 6.0

OFFSET_UV_MAX_S   = 30.0
UV_FENETRE_ECART_MIN = 0.5
# RT final < 2.5 min = SOLVENT FRONT zone: the compound cannot
# be retained on the column that early; a "peak" measured there is
# almost always a failed injection or in-source fragmentation
# (real case isorhamnetin, 26/10: RT 1.97 min, quality C, no
# MS2) -> note in the master + console/journal warning.
# RUN REPORT thresholds (standards_bank_report.md): beyond these,
# the "Points to verify" section flags the compound.
RAPPORT_TR_VAR_CHECK = 0.15   # variation RT (min) -> CHECK
RAPPORT_TR_VAR_ALERT = 0.50   # variation RT (min) -> ALERT
RAPPORT_PPM_MAX      = 5.0    # max |error_ppm| -> CHECK
RAPPORT_PPM_MAX_BAS_MZ = 10.0 # max |error_ppm| for m/z < SEUIL_BAS_MZ
SEUIL_BAS_MZ         = 200.0
SEUIL_SOLVANT_MIN = 2.5
MS_SAT_PLATEAU    = 3
MS_SAT_TOLERANCE  = 0.001
PURETE_RSD_MAX    = 5.0
PURETE_MIN_PCT    = 95.0

UV_CHROM_LAMBDA  = 280
PURETE_LAMBDAS   = []
UV_CHROM_AUTO     = True
UV_CHROM_AUTO_PAS = 10
UV_CHROM_AUTO_MIN_NM = 210
UV_CHROM_AUTO_MAX_NM = 600
UV_CHROM_AUTO_MARGE = 3.0
UV_CHROM_AUTO_TOL_MIN = 0.5

DOSSIER_DAD      = ""
DAD_LAMBDAS      = [254, 280, 320, 360]
DAD_TOL_NM       = 2.0
DAD_PROFONDEUR   = 3
MSCONVERT        = ""

DOSSIER_BAF      = ""
BAF_PROFONDEUR   = 3
ZIP_PYBAF2SQL = ("https://github.com/gtluu/pyBaf2Sql/"
                 "archive/refs/heads/main.zip")
FENETRES_STEP = {10.0: "5-10", 20.0: "10-20", 40.0: "20-40",
                 60.0: "30-60", 80.0: "40-80",
                 100.0: "50-100", 120.0: "60-120", 140.0: "70-140",
                 160.0: "80-160", 180.0: "90-180", 200.0: "100-200"}

COMPLETER_IDENTITE = True
COMPLETER_STRUCTURES = False
DOSSIER_STRUCTURES = "structures"
PUBCHEM_BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
# Fallback sources when PubChem
# does not know the compound: ChEBI, then LIPID MAPS, then
# WIKIDATA - the AGGREGATOR, SPARQL query.wikidata.org,
# CAS P231 then name. ChEBI: API tested live on
# 27/10/2026 (es_search accepts the NAME or the CAS, everything is
# in the response: formula, monoisotopic mass,
# InChIKey, SMILES). LIPID MAPS: documented REST, USEFUL
# FOR LIPIDS (flavonoids are not there).
CHEBI_BASE = ("https://www.ebi.ac.uk/chebi/backend"
              "/api/public")
LIPIDMAPS_BASE = "https://www.lipidmaps.org/rest"
WIKIDATA_SPARQL = "https://query.wikidata.org/sparql"
CACHE_PUBCHEM = 'standards_bank_pubchem_cache.json'
MASSE_ECART_DA = 0.01

INTENSITE_MIN_MS2  = 8.0
TOP_FRAGMENTS_MS2  = 5
PRECURSEUR_FILTRE_DA = 0.02
MS2_REPLI_PRECURSEUR_DA = 0.5
TOP_FRAGMENTS      = 3
MASSES_DECIMALES   = 4
COMPOSITE          = True
# ANALYSES ALREADY PROCESSED (time saving: do not re-measure
# analyses already in the bank):
# True = a file whose (CAS, analysis number) pair is ALREADY
# in the master is NOT re-measured (its rows and spectra
# are kept as-is); False = re-measure everything and REPLACE.
SAUTER_ANALYSES_BANQUE = True

# LOCAL COPY OF .d FILES BEFORE READING (goal: speed up
# processing of data stored on the Z: server over WiFi.
# Reading a .d through Baf2Sql = THOUSANDS of small random
# accesses (read_double per spectrum and per peak + SQLite cache
# regenerated at every opening): on a network share each access
# pays a WiFi round-trip - 10 to 20x slower than a local
# folder. The script can therefore COPY the .d to %TEMP%
# (sequential copy = the optimal network transfer mode), read
# the MS locally, then DELETE the copy. Values:
#   "auto"    (default): copy ONLY if the .d is not on the same
#                        drive as %TEMP% (e.g. Z: server vs C:)
#                        - a local folder is never copied again;
#   "always" : always copy;
#   "never"  : direct reading (previous behaviour).
# The UV (.unt/.u2), the date and the LC method are still read
# at their original location (small/sequential accesses); the master
# keeps the ORIGINAL analysis name (the copy has the same name).
COPIE_LOCALE_D = "auto"


PUBCHEM_PAUSE = 0.15


# DEVIATION PREVIEW (version k): True = the run MEASURES the folder then DISPLAYS the
# RT and mass-error deviations (on average) between this folder
# and the CURRENT bank - to DECIDE whether to amend - WITHOUT
# WRITING anything (master, MGF, Excel and report are untouched;
# outputs go to a throwaway temporary folder).
# Set back to False (default) to actually amend.
PREVIEW = False

# DECISION AT THE END (amendment decision at the end of the
# process, without re-running the script): True (default) = in an
# INTERACTIVE session, the run MEASURES FIRST (nothing is
# written), shows the global RT overview, generates the DRAFT
# REPORT (temporary folder) and asks ONE question at the END -
# THE REPORT BEFORE THE DECISION (the user reads
# the report before answering) -
# A = amend the bank NOW (without re-running the script),
# [Enter] = write nothing; False = the PREVIEW constant alone decides
# (automated runs, harness).
DECISION_FIN = True

# PAUSE AND RESUME (storage link cut -> pause, then
# the script resumes on reconnection): if the data folder becomes UNREACHABLE
# while a file is being read (Z: server down, network drive
# unplugged...), the script PAUSES instead of stopping:
# console message, re-checked every REPRISE_STOCKAGE_S
# seconds, then RE-READS the file when THE LINK IS BACK - the run
# continues by itself (the bank is only written at the end of the
# run, it stays sound). Ctrl+C during the pause = clean stop.
REPRISE_STOCKAGE = True
REPRISE_STOCKAGE_S = 10
# bound of the STORAGE PAUSE - after
# REPRISE_STOCKAGE_MAX_S seconds of CONSECUTIVE unreachability
# on a file, the file is ABANDONED (console message +
# ALERT report) and the run CONTINUES (next file,
# next folder) instead of waiting forever (real case 28/10:
# unstable WiFi Z: server -> pause/re-copy/re-read without
# end on the 1st folder of a multi-folder run).
# 0 = unlimited wait (previous behaviour).
REPRISE_STOCKAGE_MAX_S = 900

# MANUAL LC PARAMETERS (the manual fallback is only a BACKUP;
# the Chromeleon programme ESCAPED from the
# Thermo hystar.method is now DECODED - oven temperature,
# flow and gradient extracted AUTOMATICALLY from the .m
# (real 21814.m: 45 C, 0.5 mL/min, 5 %B then 60 %B at 15 min);
# ONLY the column name is still missing from the file). Fill in
# THESE constants ONCE for the current
# method: they are used ONLY when the AUTOMATIC
# extraction from the .m fails (the day a .m contains
# the parameters, the automatic path takes over
# again). They fill the REGISTRY (standards_bank_methods.csv)
# and the REPORT (LC column / LC flow / Column temperature /
# LC gradient lines). Leave "" if you do not know yet.
COLONNE_LC_MANUELLE = "Acclaim C18 150 x 2.1 mm 2.2 um"  # default; the METHOD NAME DECODING takes priority
FLUX_LC_MANUEL = ""          # ex: "0.300 mL/min"
TEMPERATURE_LC_MANUELLE = ""  # e.g. "40 C"
GRADIENT_LC_MANUEL = ""      # ex: "0-20 min 5-95 %B"
SOLVANTS_LC = "Water / ACN"   # mobile phase A/B solvents

COL = {
    "feature_id": "feature_id", 'name': 'name', 'formula': 'formula',
    'mass': 'exact_mass', "inchikey": "inchikey", "smiles": "smiles",
    "cas": "cas", 'adduct': 'adduct', 'polarity': 'polarity',
    'measured_mz': 'measured_mz', 'error_ppm': 'error_ppm',
    "tr_min": 'RT_min', "ri": "RI", "ms2_energies": "ms2_energies_eV",
    "nb_frags": 'ms2_fragment_count', "top_frags": "ms2_top_fragments",
    'raw_file': 'raw_file', 'quality': 'quality',
    "uv_max": "uv_lambda_max",
    "RT_ms": 'RT_ms_min', 'RT_source': 'RT_source',
    "ms_sat": 'ms_saturated', "purete": 'uv_purity_pct',
    "iupac": 'iupac_name', "structure_png": "structure_png",
    "notes": "notes",
    "confiance": 'confidence_level',
    "date_acq": 'acquisition_date', 'method': 'method',
    "chromato": 'chromatographic_method',
# commercial provenance (standards_provenance.csv file,
# filled in manually or from the supplier inventory): the 3
# columns feed the master (amendable) then the Excel
# synthesis (RED cell when empty)
    "provider": 'provider', "provider_ref": 'provider_ref',
    "producer_lot_purity": 'producer_lot_purity',
}

PROTON = 1.007276466812
NA     = 22.989218
NH4    = 18.033823
CL     = 34.969402
HCOO   = 44.997655
FE     = 55.93494
CH3OH  = 32.026215
CH3CN  = 41.026549
CH3COO = 59.013304
ADDUITS = {
    "[M+H]+":    (1, PROTON),
    "[M+NH4]+":  (1, NH4),
    "[M+Na]+":   (1, NA),
    "[M+K]+":    (1, 38.963158),
    "[M+2Na-H]+":  (1, 2 * NA - PROTON),
    "[M+3Na-2H]+": (1, 3 * NA - 2 * PROTON),
    "[M+CH3OH+H]+": (1, CH3OH + PROTON),
    "[M+CH3CN+H]+": (1, CH3CN + PROTON),
    "[M+CH3OH+Na]+": (1, CH3OH + NA),
    "[M+CH3CN+Na]+": (1, CH3CN + NA),
    "[2M+H]+":   (2, PROTON),
    "[2M+Na]+":  (2, NA),
    "[2M+NH4]+": (2, NH4),
    "[M-H]-":         (1, -PROTON),
    "[M+Cl]-":        (1, CL),
    "[M+HCOO]-":      (1, HCOO),
    "[M+CH3COO]-":    (1, CH3COO),
    "[M+Na-2H]-":     (1, NA - 2 * PROTON),
    "[M+2Na-3H]-":    (1, 2 * NA - 3 * PROTON),
    "[M+NaCl-H]-":    (1, NA + CL - PROTON),
    "[M+NaHCOO-H]-":  (1, NA + HCOO - PROTON),
    "[M+2HCOONa-H]-":  (1, 2 * (NA + HCOO) - PROTON),
    "[M+Fe-4H]-":      (1, FE - 4 * PROTON),
    "[2M-H]-":        (2, -PROTON),
}


def adduits_pol(pol):
    """Every ion in the window is examined in decreasing
    intensity order and only the adducts REALLY PRESENT
    enter the master (the opposite of the a-priori adduct
    search list). The script scans ALL the adducts SUPPORTED
    for the line's polarity (the master's adduct column is
    NO LONGER the search list, it is the maximal scope
    migrated automatically); only the adducts that REALLY
    EXIST (co-eluting peak above the ADDUIT_BRUIT_REL noise
    threshold) enter the bank and the master."""
    pos = (pol or "POS").strip().upper() == "POS"
    return [a for a in ADDUITS if a.endswith("+") == pos]


def ancrer_chemin(nom):
    if not nom or os.path.isabs(nom):
        return nom
    try:
        base = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        base = os.getcwd()
    return os.path.join(base, nom)

# RAPPORT_MD TOO: real case 2026-10-27 06:44 - RAPPORT_MD
# was the ONLY output still using a RELATIVE name, hence written to
# the LAUNCH WORKING DIRECTORY (not writable on the user's
# machine -> Errno 13 Permission denied with the relative name
# in the message), whereas the anchored master/summary/mgf
# went through; %TEMP% worked because absolute. ALL outputs
# are anchored to the script's folder.
# DOSSIER_BAF RECOMPUTED at each run: remembers whether
# the user set the DOSSIER_BAF constant BY HAND in the
# script (it then keeps priority over the folders passed
# as arguments); empty by default -> per-folder detection.
_DOSSIER_BAF_UTILISATEUR = bool(DOSSIER_BAF)

for _c in ("DOSSIER_MZXML", "MASTER_CSV", "PROVENANCE_CSV", "RI_CSV",
           "MGF_SORTIE",
           "MASTER_CSV", "UV_MGF", "SYNTHESE_XLSX", "RAPPORT_MD",
           "METHODS_CSV",
           "DOSSIER_UV",
           "DOSSIER_UV_CHROM", "DOSSIER_STRUCTURES",
           "DOSSIER_DAD", "DOSSIER_BAF", "MSCONVERT"):
    globals()[_c] = ancrer_chemin(globals()[_c])
del _c

DOSSIER_CACHE = (os.environ.get("TEMP") or os.environ.get("TMP")
                 or tempfile.gettempdir())
JOURNAL_TXT   = os.path.join(DOSSIER_CACHE,
                             'standards_bank_journal.txt')
CACHE_PUBCHEM = os.path.join(DOSSIER_CACHE,
                             'standards_bank_pubchem_cache.json')
DOSSIER_HISTORIQUE = os.path.join(DOSSIER_CACHE,
                                   'standards_bank_history')
HISTORIQUE_INDEX = os.path.join(DOSSIER_HISTORIQUE,
                                'history.csv')
HISTORIQUE_MAX_VERSIONS = 20
# 2026-11-23cc2: DAD anchoring re-elected on the LOCAL apex
# (+/- FENETRE_ANCRAGE_DAD_SEC of the expected time, half-height of
# the LOCAL peak: five NEG files of the 23/11 lot averaged the
# baseline -> flat "218" spectra while DataAnalysis showed the real
# 209/255/353 bands 20 s away); without a DAD cube NO lambda_max is
# stored (the chrom pseudo-spectrum never enters the bank); a real
# single-band spectrum stays as measured + note.
# same, 2026-11-24a (cc3): the cc2 LOCAL MAX anchored on baseline
# bumps in NEG (rising gradient baseline overtops the compound apex
# at the window edge -> flat 218/219 spectra on ~10 acquisitions)
# -> anchor by PROMINENCE (value minus 10th percentile of the
# window, half-height = baseline + 0.5 x prominence, refusal if no
# prominence); console "CHECK" paragraph shortened to a count plus
# pointer to the report (31 compounds listed inline on the 24/11).
# 2026-11-25a: RESCUE of the preferred adduct [M-H]-/[M+H]+ (re-
# measured in an enlarged window +/- 0.2 min around the apex of
# the OTHER real adducts before any eviction is final: the
# sambubioside 29028 lost its [M-H]- line - by far the most
# intense, +1.0 ppm - on a co-elution/shape effect while its MS2
# 300.03/271.03/255.03 was present in the .d); evicted adducts now
# carry their raw XIC diagnosis (n points, elected apex) and are
# listed in a "Evicted adducts" section of the report.
# 2026-11-25b: rescue GENERALIZED to every dropped adduct of the
# group (29028: [M+Cl]-, [M+NaHCOO-H]-... whose MS2 exist and are
# good - loss of HCl -> [M-H]- then the same fragment cascade),
# same noise rule, same widened window; the preferred [M-H]-/
# [M+H]+ is tried first and its own failure alone feeds the
# diagnosis section.
# 2026-11-25c: a LINE beyond the report ppm threshold (seuil_ppm:
# 5 ppm, 10 for low m/z) is NEVER written - master, MGF, preview.
# Only THIS (polarity, adduct) line is dropped: the compound stays
# in the bank via its other adducts (29028: the [M+CH3COO]- at
# -5.13 ppm used to flag the WHOLE sambubioside in the O choice,
# drowning a [M-H]- at +1 ppm). Excluded lines are listed in the
# report (Global checks) for traceability.
VERSION_SCRIPT = "2026-12-09i"

# 2026-11-25c: session registry of the lines excluded at the ppm
# threshold (never written); ecrire_rapport filters it per folder.
LIGNES_EXCLUES_PPM = []

# 12/11/2026 - HighEnergies series exported by d2mz as
# mzML): MZML READER - iterer_scans_mzml (indexedmzML 1.1.0,
# cvParams ms level / scan start time (minute) / positive-negative
# scan / collision energy (top of the d2mz CollisionSweep ramp) /
# selected ion m/z / charge state / isolation window offsets,
# binaryDataArray base64 + zlib + 32-64-bit float), wired into
# analyser_source (.mzml extension), detecter_polarites
# (cvParams positive-negative scan), date_acquisition_fichier
# (startTimeStamp) and main(): the globs *.mzML/*.mzml are
# accepted EVERYWHERE mzXML ones are (config, interactive
# prompt, msconvert known list, run files -
# messages " mzXML/mzML files detected " and " No mzXML/mzML file
# found ").

# EXPLICIT RUN LINE ON ZEROS - feedback from the
# real run 210411: " 0 standard(s) " was ambiguous
# (nothing measured OR compound absent from the bank). The RUN line
# now DISTINGUISHES:
# " 0 standard DETECTED: N target(s) searched, none found -
# see the report " = the compound WAS searched, nothing found
# (UV window/detection to diagnose, cf. report ALERT);
# " CAS xxx not in the bank, standard not searched " =
# compound absent from the master (nothing was searched, no peak
# was looked at); files without a CAS produce
# NO RUN line at all (message " no CAS in the file name ").

# POLARITY DETECTED FROM THE SCANS when the name has
# none - required since the 210411 run: the 57
# files " 121-32-4_MS2_10e_BA5_01_17052.d " carry a VALID
# CAS but NO POS/NEG -> never integrated). The MEASUREMENT
# never uses the name's polarity anyway (targets are
# chosen by CAS alone, each target only looks at the scans
# of ITS polarity): the token is only useful to CREATE
# the line of an absent compound and for the MISMATCH alert.
# A name WITHOUT POS/NEG is no longer rejected: the
# scans' REAL polarity is DETECTED, the line is created,
# the identity completed by the web cascade, the compound measured.
# run capture: CAS already attempted by detection (dedup)
_CAS_DETECTES_RUN = []

# MANUAL EXCLUSION LIST (exclude a file that comes back in
# ALERT at every run: the 21772 named NEG but acquired in POS
# reappears at every run). A file listed in
# standards_bank_exclusions.txt, placed NEXT TO THE SCRIPT (same
# folder as the bank), is SKIPPED: neither measured, nor counted
# in " Files processed ", nor alerted. One exclusion per
# line (.d or mzXML file name, case-insensitive,
# the .d extension is optional, a full path is accepted
# up to the name); empty lines and " # " are ignored.
try:
    _ICI_SCRIPT = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _ICI_SCRIPT = os.getcwd()
FICHIER_EXCLUSIONS = os.path.join(_ICI_SCRIPT,
                                  "standards_bank_exclusions.txt")
# run capture: files excluded this run (report Global checks)
_EXCLUSIONS_RUN = []

# POLARITY MISMATCH ALERT (name vs acquisition)
# - hyperoside feedback on 28/10 evening: check in
# DataAnalysis of the 2 files " no standard in the UV window "
# shows the NAME lies: " 21771 is a POS, not a
# NEG ", 21772 carries " +MS " (positive spectra 465.1139 =
# [M+H]+ and 487.0967 = [M+Na]+) while its name says NEG. These
# files could NEVER be measured: the targets of the
# name's polarity only look at the scans of that polarity.
# The scans' REAL polarity is now compared against the
# NAME's: a file whose scans are ALL of the other polarity
# is flagged (journal + report ALERT " POLARITY MISMATCH ").
# Measurement is unchanged: the useful polarity is ALWAYS
# the data's; the name only selects the bank
# line and the energy label (the real energy comes from the
# scans, the " 10eV/20eV " of the name is NOT a filter).

# AUTOMATIC ADD BY (CAS, POLARITY) - feedback
# from the real multi-folder run of 28/10 (version u): the 30 POS
# files 22481-22515 (luteolin, acacetin, catechin, vitexin,
# vit-2-rham, lut-7-glucuronid) showed " 0 standard(s) " although
# the data existed (
# MS2 acacetin 22489 base peak 285.0686, vitexin 22508 precursor
# 433.1015): the compounds being already in NEG in the bank, the
# " cas in cas_banque " test (CAS ALONE) refused to add the POS
# lines -> no target -> nothing measured. Bank membership is
# now tested on the (CAS, polarity) pair: an absent polarity is
# added then identified via the web cascade.

# NATIVE MULTI-FOLDER MODE - DOSSIER_BAF
# (.d list) RECOMPUTED at EACH run from the requested folder
# (before: set only once -> folders 2, 3, 4 always remeasured
# folder 1); the constant set by hand in the
# script (_DOSSIER_BAF_UTILISATEUR) keeps priority.

# BOUNDED STORAGE PAUSE (file ABANDONED after
# REPRISE_STOCKAGE_MAX_S s of unreachability, the run
# CONTINUES) + the local copy of a .d is NEVER retried
# after a failure (ends the ping-pong pause -> re-copy -> cut
# on an unstable WiFi server) - see reprise_stockage,
# preparer_copie_d and the run capture _STOCKAGE_PASSES_RUN.

# SELECTIVE AMENDMENT - the final question
# accepts O = amend ONLY the compounds WITHOUT alert
# (RT ALERT verdict or mass error > RAPPORT_PPM_MAX);
# flagged compounds are SKIPPED: run measurements not written
# (master, MGF MS, MGF UV) and data already in the bank kept;
# preview tables ALIGNED to the console width ([ok] / [alert]
# verdicts readable without line wrap).
# TEMPORARY local copy of .d files located on another
# disk/server (WiFi) before MS reading - the small random
# Baf2Sql accesses then happen on the local disk, the copy is
# deleted after the file (server speedup).
# RI standards (" paraben " files) read in MS1
# ONLY - the MS2 spectra of KNOWN compounds are not decoded
# (no RT anchor depends on them, major time saving).
# UV spectrum line with NULL intensity
# (" lambda 0.0000 " ) - not stored in the UV MGF.
_UV_LIGNE_NULLE = re.compile(r"^\d+ 0\.0+$")


_JOURNAL_FH = None
_CONSOLE = None


def ouvrir_journal():
    global _JOURNAL_FH, _CONSOLE
    _CONSOLE = sys.stdout
    try:
        _JOURNAL_FH = open(JOURNAL_TXT, "w", encoding="utf-8",
                           buffering=1)
        print('(detailed log: %s)' % os.path.abspath(JOURNAL_TXT),
              file=_JOURNAL_FH)
    except OSError:
        _JOURNAL_FH = None


def taire_console():
    if _JOURNAL_FH is not None:
        sys.stdout = _JOURNAL_FH


def supprimer_journal():
    global _JOURNAL_FH
    restaurer_console()
    fh = _JOURNAL_FH
    _JOURNAL_FH = None
    if fh is not None:
        try:
            fh.close()
        except Exception:
            pass
    try:
        os.remove(JOURNAL_TXT)
    except OSError:
        pass


def restaurer_console():
    if _CONSOLE is not None:
        sys.stdout = _CONSOLE


def dire(msg, fin="\n"):
    # STREAMLINED DISPLAY (): during the measurement of an
    # interactive session, only the ESSENTIAL lines go to the
    # console - the full detail goes to the JOURNAL and
    # the essentials land in the end-of-run REPORT.
    if _CONSOLE is not None and _visible_console(msg):
        try:
            print(msg, end=fin, file=_CONSOLE)
            _CONSOLE.flush()
        except OSError:
            pass
    if _JOURNAL_FH is not None:
        print(msg, end=fin, file=_JOURNAL_FH)


def barre(k, n, largeur=22):
    pct = 100 if n <= 0 else int(100.0 * k / n)
    pct = max(0, min(100, pct))
    pleins = largeur * pct // 100
    return "[%s%s] %3d %%" % ("#" * pleins, "-" * (largeur - pleins), pct)


def formater_duree(secondes):
    s = max(0.0, float(secondes))
    if s < 60.0:
        return ("%.1f s" % s).replace(".", ",")
    h = int(s // 3600.0)
    m = int((s - 3600.0 * h) // 60.0)
    sec = int(s - 3600.0 * h - 60.0 * m)
    if h:
        return "%d h %02d min %02d s" % (h, m, sec)
    return "%d min %02d s" % (m, sec)


# Run state for the RUN REPORT (standards_bank_report.md):
# file currently being analysed (ties each auto recalibration
# to the right file) and applied recalibrations
# [(file, polarity, clusters, median ppm, rms)].
_FICHIER_COURANT = None

_OFFSET_UV_MESURE = None
_DOSSIER_OFFSET_MESURE = None
_OFFSET_UV_TENTE = False
_RECALIBRATIONS_RUN = []
_CALIBRATIONS_RUN = {}
_EMPRUNTS_CALIBRATION_RUN = []
# files where a standard was searched for but NONE
# measured (UV window / detection to diagnose): the
# streamlined console no longer shows them, the end-of-run REPORT
# lists them (Global checks + ALERT " Points to verify ").
_ZERO_STANDARDS_RUN = []
# files whose NAME POLARITY (POS/NEG) does
# NOT match the REAL polarity of the MS scans (real case
# hyperoside 28/10, 21771/21772: files acquired under the other
# polarity than their name announces;
# the targets of the name's polarity can NEVER match
# the scans of the other polarity -> misleading
# " 0 standard measured "). Listed in the report (Global checks + ALERT).
_POLARITE_MISMATCH_RUN = []
# files ABANDONED during the run (storage unreachable too
# long): listed in the report (Global checks + ALERT
# Points to verify), reset in main like the other
# captures (accumulated over a multi-folder session).
_STOCKAGE_PASSES_RUN = []


def _set_fichier_courant(fpath):
    global _FICHIER_COURANT
    _FICHIER_COURANT = fpath


_DERNIERE_LIGNE = ""

# VISUAL BAR POLLUTION (capture of the real paraben RI-standards run: each
# bar refresh left a stray line):
# a progress line LONGER than the console wraps and
# the carriage return only cleans the LAST displayed
# line - each tick left a residue.
# Progress lines are now CUT IN THE MIDDLE
# (start and end kept: the start identifies the file, the
# end carries the % bar) so they never exceed the console's
# real width, and the refresh step drops from
# ~40 to ~10 per file (RAFAICHISSEMENTS_FICHIER).
RAFAICHISSEMENTS_FICHIER = 10


def largeur_console():
    # Usable console width (fallback 78 when unknown) -
    # shutil queries the REAL console; on a redirected output it
# returns the default 80.
    try:
        n = shutil.get_terminal_size().columns
    except Exception:
        n = 0
    if not isinstance(n, int) or n < 40:
        return 78
    return n


def couper_ligne(msg):
    # Cuts ONE line in the middle (" ...") so it never
# exceeds the console width - the start (file)
# and the end (% bar) are kept.
    n = largeur_console()
    if len(msg) <= n:
        return msg
    demi = (n - 3) // 2
    return msg[:demi] + "..." + msg[len(msg) - (n - 3 - demi):]


def barre_adaptee(k, n, texte):
    # Bar of the DURABLE line (end of file): it SHRINKS
    # (22 -> 6) so that " [bar] text " fits the console
# width - the text (file name IN FULL, complete analysis
# number - a requirement of the full run) takes priority
# over the bar; if the name is very long the bar stays at 6
# and the line may overflow (ONE line per file, not a
# refresh per tick).
    dispo = largeur_console() - len(texte) - 9
    return barre(k, n, max(6, min(22, dispo)))


def progression(msg):
    global _DERNIERE_LIGNE
    if _CONSOLE is None:
        return
    msg = couper_ligne(msg)
    try:
        _CONSOLE.write("\r" + msg + " "
                       * max(0, len(_DERNIERE_LIGNE) - len(msg)))
        _CONSOLE.flush()
    except OSError:
        return
    _DERNIERE_LIGNE = msg


def effacer_progression():
    global _DERNIERE_LIGNE
    if _CONSOLE is None or not _DERNIERE_LIGNE:
        return
    try:
        _CONSOLE.write("\r" + " " * len(_DERNIERE_LIGNE) + "\r")
        _CONSOLE.flush()
    except OSError:
        pass
    _DERNIERE_LIGNE = ""


LARGEUR_ENTETE = 78


def entete_console(mode_natif, dossier, fichiers, fichiers_paraben,
                   master, master_existant):
    L = LARGEUR_ENTETE
    cible_lignes = [
        "",
        "=" * L,
        'MOLECULAR STANDARDS BANK'.center(L),
        ('Amending the bank: MS1/MS2 spectra,'
         ' UV spectra and RT/RI of compounds').center(L),
        "-" * L,
    ]
    if PREVIEW:
        cible_lignes.append(
            'PREVIEW MODE: nothing will be written '
            '(comparison only)'.center(L))
    n_std = len(fichiers)
    if mode_natif:
        src = 'Bruker .d file(s) (native MS reading)'
    else:
        src = 'mzXML file(s)'
    donnees = "%d %s" % (n_std, src)
    cible_lignes.append('  Data        : %s' % donnees)
    if fichiers_paraben:
        cible_lignes.append(
            '                + %d RI standard(s) (parabens) IN ADDITION'
            ' to the standards' % len(fichiers_paraben))
        cible_lignes.append(
            '                -> RI anchors measured on this run')
    mol = len({id_molecule(r) for r in master
               if not (r.get(COL["feature_id"]) or "")
               .startswith("LIB_")})
    if master_existant:
        cible_lignes.append(
            '  Master      : %s — %d molecule(s), %d line(s)'
            % (os.path.basename(MASTER_CSV), mol, len(master))
            + '\n                (read and amended on every run)')
    else:
        cible_lignes.append(
            '  Master      : AUTO-GENERATED — %d line(s)'
            % len(master)
            + '\n                identities via web sources (PubChem/\n'
              '                ChEBI/LIPID MAPS/Wikidata), to be'
              ' checked (a CAS may be wrong)')
    pols = sorted({(r.get(COL['polarity']) or "POS").strip().upper()
                   for r in master})
    if pols:
        cible_lignes.append('  Polarities  : %s' % ", ".join(pols))
    if not fichiers_paraben:
        cible_lignes.append("  RI anchors  : NO 'parabens' standard in"
                            ' the folder -> RI not calculated')
    lab_chrom = ("auto (%s)" % ('all' if not UV_CHROM_AUTO_PAS
                               else "1/%d" % UV_CHROM_AUTO_PAS)
                 if UV_CHROM_AUTO else
                 ("%d nm" % UV_CHROM_LAMBDA if UV_CHROM_LAMBDA
                  else 'sum of traces'))
    lab_purete = ("/".join(str(l) for l in PURETE_LAMBDAS)
                  if PURETE_LAMBDAS else "auto")
    cible_lignes.append('  UV/DAD      : reference chrom %s;'
                        ' purity: %s' % (lab_chrom, lab_purete))
    cible_lignes.append('  Log         : temporary (kept in case'
                        ' of error only)')
    cible_lignes.append('  Started on  : %s'
                        % time.strftime('%Y-%m-%d %H:%M'))
    cible_lignes.append("=" * L)
    return "\n".join(cible_lignes)


def dossier_non_inscripible(chemin):
    try:
        essai = os.path.join(chemin, ".test_ecriture")
        with open(essai, "w") as f:
            f.write("x")
        os.remove(essai)
        return False
    except OSError:
        return True


def decorreler_sorties():
    decales = []
    for nom in ("MGF_SORTIE", "UV_MGF", "SYNTHESE_XLSX",
                "CACHE_PUBCHEM", "JOURNAL_TXT"):
        chemin = globals()[nom]
        if not os.path.exists(chemin):
            continue
        try:
            f = open(chemin, "a")
            f.close()
        except OSError:
            racine, ext = os.path.splitext(chemin)
            k = 2
            while os.path.exists("%s_%d%s" % (racine, k, ext)):
                k += 1
            globals()[nom] = "%s_%d%s" % (racine, k, ext)
            decales.append("%s -> %s" % (os.path.basename(chemin),
                                         os.path.basename(globals()[nom])))
    return decales


def assurer_sorties_inscripibles():
    try:
        base = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        base = os.getcwd()
    if not dossier_non_inscripible(base):
        return None
    cands = []
    home = os.path.expanduser("~")
    for d in ("Documents", "Desktop", "Bureau"):
        p = os.path.join(home, d)
        if os.path.isdir(p):
            cands.append(p)
    cands.append(home)
    for p in cands:
        if not dossier_non_inscripible(p):
            for nom in ("MGF_SORTIE", "UV_MGF",
                        "SYNTHESE_XLSX",
                        "DOSSIER_UV_CHROM",
                        "DOSSIER_STRUCTURES"):
                globals()[nom] = os.path.join(
                    p, os.path.basename(globals()[nom]))
            return p
    print('  ! no writable folder found: outputs'
          ' may fail')
    return None


class SilenceBiblio:
    def __init__(self):
        self.sauve = None

    def __enter__(self):
        if _JOURNAL_FH is None:
            return self
        try:
            sys.stdout.flush()
            sys.stderr.flush()
            self.sauve = os.dup(1)
            os.dup2(_JOURNAL_FH.fileno(), 1)
            os.dup2(_JOURNAL_FH.fileno(), 2)
        except OSError:
            self.sauve = None
        return self

    def __exit__(self, *exc):
        if self.sauve is not None:
            try:
                sys.stdout.flush()
                sys.stderr.flush()
                os.dup2(self.sauve, 1)
                os.dup2(self.sauve, 2)
                os.close(self.sauve)
            except OSError:
                pass
        return False


def lire_csv(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


_TABLE_MELANGES = None


def table_melanges(dossier_courant="."):
    """Mixture table MX_xxx -> ordered list of CAS, read from
    melanges.csv (columns melange;cas[;ph_code]); the file is
    looked up in the mzXML folder, the current folder then the
    script's folder. Returns {} if no table is found."""
    global _TABLE_MELANGES
    if _TABLE_MELANGES is not None:
        return _TABLE_MELANGES
    table = {}
    candidats = [os.path.join(dossier_courant, MELANGES_CSV),
                 MELANGES_CSV,
                 os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              MELANGES_CSV)]
    for chemin in candidats:
        if os.path.exists(chemin):
            for row in lire_csv(chemin):
                mx = (row.get("melange") or "").strip().upper()
                cas_m = (row.get("cas") or "").strip()
                if mx and cas_m:
                    table.setdefault(mx, [])
                    if cas_m not in table[mx]:
                        table[mx].append(cas_m)
            if table:
                print("  mixture table %s read: %d mixture(s)"
                      % (chemin, len(table)))
            break
    _TABLE_MELANGES = table
    return table


ENTETES_FR_EN = {
    "nom": "name", "formule": "formula", "masse_exacte": "exact_mass",
    "adduit": "adduct", "polarite": "polarity", "mz_mesure": "measured_mz",
    "erreur_ppm": "error_ppm", "RT_min": "RT_min",
    "ms2_nb_fragments": "ms2_fragment_count", "fichier_brut": "raw_file",
    "qualite": "quality", "RT_ms_min": "RT_ms_min",
    "RT_source": "RT_source", "ms_sature": "ms_saturated",
    "purete_uv_pct": "uv_purity_pct", "nom_iupac": "iupac_name",
    "niveau_confiance": "confidence_level",
    "erreur_ppm_neg": "error_ppm_neg", "RT_min_neg": "RT_min_neg",
    "purete_uv_neg": "uv_purity_neg", "qualite_neg": "quality_neg",
    "erreur_ppm_pos": "error_ppm_pos", "RT_min_pos": "RT_min_pos",
    "purete_uv_pos": "uv_purity_pos", "qualite_pos": "quality_pos",
    "RI_moyen": "mean_RI", "variation_RI": "RI_variation",
    "date_acquisition": "acquisition_date", "methode": "method",
}
VALEURS_STATUT = {"mesure": "measured", "non détecté": "not detected"}
VALEURS_OUI_NON = {"oui": "yes", "non": "no"}
NOTES_FR_EN = (
    ("RI extrapolé (avant la plage des étalons)",
     "RI extrapolated (before the standards range)"),
    ("RI extrapolé (après la plage des étalons)",
     "RI extrapolated (after the standards range)"),
    ("introuvable sur PubChem", "not found on PubChem"),
    ("CAS douteux", "Questionable CAS"),
    ("masse master", "master mass"),
    (" -> identité NON complétée automatiquement",
     " -> identity NOT auto-completed"),
    ("(vérifier le CAS ", "(check CAS "),
    (" -> compléter à la main", " -> fill in manually"),
    (" : erreur ", ": error "),
    ("RI non calculé", "RI not calculated"),
    ("(hors plage des ancrages ?)", "(outside the anchor range?)"),
    ("pureté UV douteuse", "questionable UV purity"),
    ("(pureté ", "(purity "),
    ("qualité B", "quality B"),
    ("qualité", "quality"),
    ("MS2 ignorés pour", "MS2 skipped for"),
    ("(adduit sodium : spectres de faible qualité)",
     "(sodium adduct: low-quality spectra)"),
    ("détection MS1 conservée", "MS1 detection kept"),
)


def traduire_entetes(rows):
    out = []
    for row in rows:
        r = {}
        for k, v in row.items():
            if v is None:
                r[k] = v
                continue
            nk = ENTETES_FR_EN.get(k, k)
            if k == "statut":
                v = VALEURS_STATUT.get(v.strip(), v)
            elif k == "ms_sature":
                v = VALEURS_OUI_NON.get(v.strip(), v)
            elif k == "notes":
                for fr, en in NOTES_FR_EN:
                    v = v.replace(fr, en)
            r[nk] = v
        out.append(r)
    return out


def masse_theorique(masse_m, adduit):
    mult, delta = ADDUITS[adduit]
    return mult * masse_m + delta


def parse_nom_fichier(nom):
    base = os.path.splitext(os.path.basename(nom))[0]
    cas = re.match(r"^(\d{2,7}-\d{2,3}-\d)(?:-(\d+))?[_+-]", base)
    suffixe_injection = (cas.group(2) or "") if cas else ""
    if not cas:
        # " MoleculeName_CAS_... " naming convention (folder A of 26/10:
        # " Acacetin_480-44-4_POS10eV_RB3_01_22486 "): the CAS is not
        # at the start of the name -> it is searched as a FULL TOKEN
        # (surrounded by " _ " or at name start) anywhere in the name;
        # the MIDDLE SEGMENT accepts 2 OR 3 digits (real run
        # 26/10: " 209-430-5 " and " 208-322-5 " in the names -
        # without this the injected component was not recognised and the
        # file was scanned against ALL the master's compounds)
        m2 = re.search(r"(?<![\d-])(\d{2,7}-\d{2,3}-\d)(?:-(\d+))?[_+-]", base)
        if m2:
            cas = m2
            suffixe_injection = m2.group(2) or ""
    pol = re.search(r"(POS|NEG)", base)
    seq = re.search(r"(SEQ\d+)", base)
    analyse = re.search(r"_(\d+)$", base)
    mel = re.search(r"(MX_\d+)", base)
    return {
        "cas": cas.group(1) if cas else "",
        "suffixe_injection": suffixe_injection,
        "melange": mel.group(1).upper() if mel else "",
        'polarity': pol.group(1) if pol else "",
        "sequence": seq.group(1) if seq else "",
        "analyse": analyse.group(1) if analyse else "",
    }


def id_molecule(row):
    cas = (row.get(COL["cas"]) or "").strip()
    if cas_valide(cas):
        return cas
    fid = (row.get(COL["feature_id"]) or "").strip()
    m = re.match(r"^(.+?)_(?:POS|NEG)(?:_\d+)?"
                 r"(?:_\[M[^\]]*\][+-])?$", fid)
    return m.group(1) if m else fid


def feature_id_complet(row):
    fb = (row.get(COL['raw_file']) or "").strip()
    pol = (row.get(COL['polarity']) or "").strip().upper()
    if not fb or pol not in ("POS", "NEG"):
        return None
    base = id_molecule(row)
    if not base:
        return None
    ana = parse_nom_fichier(fb)["analyse"]
    adduit = adduit_mesure(row)
    return "_".join([base, pol] + ([ana] if ana else [])
                   + ([adduit] if adduit else []))


def cle_dedup(row):
    pol = (row.get(COL['polarity']) or "").strip().upper()
    fb = (row.get(COL['raw_file']) or "").strip()
    ana = parse_nom_fichier(fb)["analyse"] if fb else ""
    if not ana:
        fid = (row.get(COL["feature_id"]) or "").strip()
        m = re.search(r"_(?:POS|NEG)(?:_(\d+))?"
                      r"(?:_\[M[^\]]*\][+-])?$", fid)
        ana = (m.group(1) or "") if m else ""
    add = adduit_mesure(row) \
        or (row.get(COL['adduct']) or "").strip()
    return (id_molecule(row), pol, add, ana)


def dedupliquer_lignes(lignes):
    gardes, vues = [], set()
    for r in lignes:
        k = cle_dedup(r)
        if k in vues:
            continue
        vues.add(k)
        gardes.append(r)
    return gardes


def decoder_peaks(elem):
    brut = base64.b64decode(elem.text or "")
    if elem.get("compressionType") == "zlib":
        brut = zlib.decompress(brut)
    n = len(brut) // 8
    vals = struct.unpack(">%df" % (2 * n), brut)
    return [(vals[2 * i], vals[2 * i + 1]) for i in range(n)]


def rt_en_minutes(attr):
    m = re.match(r"^PT([\d.]+)S$", attr or "")
    return float(m.group(1)) / 60.0 if m else None


def dans_fenetre(rt_min, fenetre):
    if not fenetre:
        return True
    if rt_min is None:
        return True
    return any(a <= rt_min <= b for a, b in fenetre)


def compter_scans_mzxml(path_mzxml):
    total = 0
    with open(path_mzxml, "rb") as f:
        while True:
            bloc = f.read(1 << 20)
            if not bloc:
                break
            total += bloc.count(b"<scan ")
    return total


def compter_scans_mzml(path_mzml):
    """number of spectra in an mzML (binary count of
    the <spectrum tags, like compter_scans_mzxml)."""
    total = 0
    with open(path_mzml, "rb") as f:
        while True:
            bloc = f.read(1 << 20)
            if not bloc:
                break
            total += bloc.count(b"<spectrum ")
    return total


def _cv_valeur_direct(elem, nom):
    """value of the FIRST cvParam of the given name among the
    DIRECT children of elem (None if absent)."""
    for enfant in elem:
        if enfant.tag.endswith("cvParam") \
                and enfant.get("name") == nom:
            return enfant.get("value")
    return None


def _cv_present_direct(elem, nom):
    """is a cvParam of the given name a DIRECT child
    of elem?"""
    for enfant in elem:
        if enfant.tag.endswith("cvParam") \
                and enfant.get("name") == nom:
            return True
    return False


def _decoder_tableau_mzml(bda):
    """decodes ONE mzML binaryDataArray: base64, then zlib
    if compressed, then float32 or float64 per the cvParam (real
    d2mz exports are zlib + 32-bit float). Returns the
    list of the array's values (m/z OR intensities)."""
    texte = ""
    for enfant in bda:
        if enfant.tag.endswith("binary"):
            texte = (enfant.text or "").strip()
            break
    brut = base64.b64decode(texte)
    if _cv_present_direct(bda, "zlib compression"):
        brut = zlib.decompress(brut)
    if _cv_present_direct(bda, "32-bit float"):
        vals = struct.unpack("<%df" % (len(brut) // 4), brut)
    elif _cv_present_direct(bda, "64-bit float"):
        vals = struct.unpack("<%dd" % (len(brut) // 8), brut)
    else:
        raise RuntimeError(
            "unsupported mzML binaryDataArray (neither 32- "
            "nor 64-bit float)")
    return list(vals)


def iterer_scans_mzml(path_mzml, avancement=None, fenetre=None,
                      ms1_seul=False):
    """12/11/2026 - HighEnergies series
    exported by d2mz as indexedmzML 1.1.0 - no .d, no UV):
    mzML READER with the SAME contract as iterer_scans - yields a
    scan dict {num, ms_level, polarity, rt_min, collision_energy,
    activation, window, precursor_mz, precursor_charge, peaks}.
    cvParams read: ms level, scan start time (minute;
    converted to second), positive/negative scan; under the precursor:
    collision energy (the cvParam carries the TOP of the d2mz
    CollisionSweep ramp - ramps 10-20/20-40/.../100-200 eV;
    the d2mz:ce_window userParam is not read), selected ion m/z,
    charge state, isolation window offsets (sum = window);
    CID activation detected via the collision-induced
    dissociation cvParam. binaryDataArray: base64 + optional zlib,
    32- or 64-bit float. MS2 of the 100-200 eV folder checked on
    the real files (CE 120-200, selected ion m/z present)."""
    total = compter_scans_mzml(path_mzml) if avancement else 0
    pas = max(1, total // RAFAICHISSEMENTS_FICHIER)
    i = 0
    for event, elem in ET.iterparse(path_mzml, events=("end",)):
        if not elem.tag.endswith("spectrum"):
            continue
        i += 1
        if avancement and total and i % pas == 0:
            avancement(i, total)
        ms_level = 1
        rt = None
        polarity = None
        ce = None
        activation = None
        prec = None
        charge = None
        off_bas = off_haut = 0.0
        # NB: " scan start time " is a cvParam of the NESTED <scan>
        # inside scanList (NOT a direct child of spectrum) - the
        # other parameters are read in the SAME elem.iter pass
        for noeud in elem.iter():
            if not noeud.tag.endswith("cvParam"):
                continue
            nom = noeud.get("name")
            if nom == "ms level":
                try:
                    ms_level = int(float(noeud.get("value")))
                except (TypeError, ValueError):
                    ms_level = 1
            elif nom == "scan start time":
                try:
                    v = float(noeud.get("value"))
                except (TypeError, ValueError):
                    v = None
                if v is not None \
                        and "second" in (noeud.get("unitName")
                                         or "minute"):
                    v = v / 60.0
                rt = v
            elif nom == "positive scan":
                polarity = "POS"
            elif nom == "negative scan":
                polarity = "NEG"
            elif nom == "collision energy":
                try:
                    ce = abs(float(noeud.get("value")))
                except (TypeError, ValueError):
                    ce = None
            elif nom == "selected ion m/z":
                try:
                    prec = abs(float(noeud.get("value")))
                except (TypeError, ValueError):
                    prec = None
            elif nom == "charge state":
                try:
                    charge = int(float(noeud.get("value")))
                except (TypeError, ValueError):
                    charge = None
            elif nom == "isolation window lower offset":
                try:
                    off_bas = float(noeud.get("value"))
                except (TypeError, ValueError):
                    off_bas = 0.0
            elif nom == "isolation window upper offset":
                try:
                    off_haut = float(noeud.get("value"))
                except (TypeError, ValueError):
                    off_haut = 0.0
            elif nom in ("collision-induced dissociation",
                        "beam-type collision-induced "
                        "dissociation"):
                activation = "CID"
        if not dans_fenetre(rt, fenetre):
            elem.clear()
            continue
        if ms1_seul and ms_level != 1:
            elem.clear()
            continue
        mzs = None
        ints = None
        for noeud in elem.iter():
            if not noeud.tag.endswith("binaryDataArray"):
                continue
            tableau = _decoder_tableau_mzml(noeud)
            if _cv_present_direct(noeud, "m/z array"):
                mzs = tableau
            elif _cv_present_direct(noeud, "intensity array"):
                ints = tableau
        peaks = []
        if mzs and ints:
            n = min(len(mzs), len(ints))
            peaks = [(mzs[k], ints[k]) for k in range(n)]
        scan = {
            "num": i,
            "ms_level": ms_level,
            "polarity": polarity,
            "rt_min": rt,
            "collision_energy": ce,
            "activation": activation,
            "window": off_bas + off_haut,
            "precursor_mz": prec,
            "precursor_charge": charge or 1,
            "peaks": peaks,
        }
        yield scan
        elem.clear()
    if avancement and total:
        avancement(total, total)


def iterer_scans(path_mzxml, avancement=None, fenetre=None,
                 ms1_seul=False):
    total = compter_scans_mzxml(path_mzxml) if avancement else 0
    pas = max(1, total // RAFAICHISSEMENTS_FICHIER)
    i = 0
    for event, elem in ET.iterparse(path_mzxml, events=("end",)):
        if elem.tag.endswith("scan"):
            i += 1
            if avancement and total and i % pas == 0:
                avancement(i, total)
            rt = rt_en_minutes(elem.get("retentionTime"))
            if not dans_fenetre(rt, fenetre):
                elem.clear()
                continue
            # MS1-ONLY reading (RI standards,
            # known compounds) - MS2 scans are not decoded
            if ms1_seul and int(elem.get("msLevel")) != 1:
                elem.clear()
                continue
            scan = {
                "num": int(elem.get("num")),
                "ms_level": int(elem.get("msLevel")),
                'polarity': {"+": "POS", "-": "NEG"}.get(elem.get("polarity")),
                "rt_min": rt,
                "collision_energy": (abs(float(
                    elem.get("collisionEnergy")))
                    if elem.get("collisionEnergy") else None),
                "activation": None,
                "window": None,
                "precursor_mz": None,
                "precursor_charge": None,
                "peaks": [],
            }
            for enfant in elem:
                if enfant.tag.endswith("precursorMz"):
                    scan["precursor_mz"] = abs(float(
                        enfant.text.strip()))
                    scan["precursor_charge"] = int(
                        enfant.get("precursorCharge") or 1)
                    scan["activation"] = enfant.get("activationMethod")
                    scan["window"] = float(enfant.get("windowWideness") or 0)
                elif enfant.tag.endswith("peaks"):
                    scan["peaks"] = decoder_peaks(enfant)
            yield scan
            elem.clear()
    if avancement and total:
        avancement(total, total)


_BAF2SQL_DLL = None


def installer_pybaf2sql():
    try:
        import pyBaf2Sql
        return True
    except ImportError:
        pass
    print("  installation de pyBaf2Sql (internet requis,"
          " quelques minutes)...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install",
                               "--user", ZIP_PYBAF2SQL])
        return True
    except Exception as e:
        print("  ! installation impossible : %s" % e)
        print("    installation manuelle : python -m pip install"
              " --user %s" % ZIP_PYBAF2SQL)
        return False


def charger_baf2sql():
    global _BAF2SQL_DLL
    if _BAF2SQL_DLL is not None:
        return _BAF2SQL_DLL
    try:
        from pyBaf2Sql.init_baf2sql import init_baf2sql_api
    except ImportError as e:
        raise RuntimeError('pyBaf2Sql unavailable (%s)' % e)
    with SilenceBiblio():
        _BAF2SQL_DLL = init_baf2sql_api()
    return _BAF2SQL_DLL


def trouver_dossiers_baf(cible=None):
    if cible is None:
        cible = DOSSIER_BAF
    trouves = {}
    for dirpath, dirnames, _ in os.walk(cible):
        if os.path.relpath(dirpath, cible).count(os.sep) \
                > BAF_PROFONDEUR:
            dirnames[:] = []
            continue
        if not dirpath.lower().endswith(".d"):
            continue
        if os.path.isfile(os.path.join(dirpath, "analysis.baf")):
            nom = os.path.basename(dirpath)[:-2]
            trouves[nom.lower()] = dirpath
    return trouves


def detecter_polarites(fpath):
    """REAL polarities of a data file WITHOUT measuring it:
    mzXML = lazy reading of the XML polarity attributes
    (overlapping chunks: an attribute cut at a block edge is
    never missed); native .d = the FIRST scans via the
    pyBaf2Sql reader (the SQLite cache built here benefits
    the measurement that follows). Returns a set
    among {'POS', 'NEG'} - EMPTY if nothing is readable."""
    pols = set()
    if fpath.lower().endswith(".d"):
        # any read failure (pyBaf2Sql missing, incomplete
        # .d) -> NO polarity detected: the file falls back to
        # the earlier behaviour (not searched),
        # never a run exception
        try:
            dossier_a_nettoyer = None
            fpath_ms = fpath
            if _copie_locale_decide(fpath):
                fpath_ms, dossier_a_nettoyer = preparer_copie_d(
                    fpath)
            try:
                n_vus = 0
                for scan in iterer_scans_baf(fpath_ms):
                    pol = (scan.get("polarity") or ""
                           ).strip().upper()
                    if pol:
                        pols.add(pol)
                    n_vus += 1
                    if len(pols) >= 2 or n_vus >= 50:
                        break
            finally:
                nettoyer_copie_d(dossier_a_nettoyer)
        except Exception as e:
            dire('  ! %s: MS polarity detection FAILED (%s) -> '
                 'no standard searched'
                 % (os.path.basename(fpath), e))
            return set()
        return {p for p in pols if p in ("POS", "NEG")}
    motif = re.compile(r'polarity="([+-])"')
    correspond = {"+": "POS", "-": "NEG"}
    if fpath.lower().endswith(".mzml"):
        # mzML: polarities are cvParams
        # " positive scan " / " negative scan " (no value)
        motif = re.compile(r'name="(positive|negative) scan"')
        correspond = {"positive": "POS", "negative": "NEG"}
    n_attr = 0
    reste = ""
    with open(fpath, "r", encoding="utf-8",
              errors="replace") as f:
        while True:
            morceau = f.read(256 * 1024)
            if not morceau:
                break
            texte = reste + morceau
            for signe in motif.findall(texte):
                pols.add(correspond.get(signe, ""))
                n_attr += 1
            reste = texte[-32:]
            if len(pols) >= 2 or n_attr >= 50:
                break
    return {p for p in pols if p in ("POS", "NEG")}


def lire_exclusions_manuelles(chemin=None):
    """reads the manual exclusion list (one exclusion
    per line: .d or mzXML file name; empty lines and
    " # " comments ignored; case-insensitive; a full path is
    reduced to its file name). Returns a set of lowercase
    names - EMPTY if the file does not
    exist (behaviour unchanged without a list)."""
    if chemin is None:
        chemin = FICHIER_EXCLUSIONS
    exclus = set()
    if not chemin or not os.path.isfile(chemin):
        return exclus
    try:
        with open(chemin, "r", encoding="utf-8-sig") as f:
            for ligne in f:
                nom = ligne.strip().strip('"').strip("'").strip()
                if not nom or nom.startswith("#"):
                    continue
                # full path accepted: reduced to its
                # file name (both separators - the script runs
                # under Windows, the bank may be prepared elsewhere)
                exclus.add(os.path.basename(
                    nom.replace("\\", "/")).lower())
    except OSError:
        return set()
    return exclus


def _fichier_exclu(fpath, exclusions):
    """does a file match an entry of the exclusion
    list? (exact name OR name without extension -
    an entry " Hyperoside_..._21772 " covers " ..._21772.d " as
    " ..._28995 " covers " ..._28995.mzXML ")."""
    base = os.path.basename(fpath).lower()
    if base in exclusions:
        return True
    return os.path.splitext(base)[0] in exclusions


def _ouvrir_baf_direct(dossier_d):
    from pyBaf2Sql.baf import (open_storage,
                               get_sqlite_cache_filename_v2)
    dll = charger_baf2sql()
    with SilenceBiblio():
        handle = open_storage(dll, dossier_d)
        if not handle:
            raise RuntimeError("ouverture d'analysis.baf impossible")
        get_sqlite_cache_filename_v2(dll, dossier_d, True)
    chemin = os.path.join(dossier_d, "analysis.sqlite")
    if not os.path.isfile(chemin):
        raise RuntimeError("cache analysis.sqlite absent "
                           '(.d read-only?)')
    con = sqlite3.connect("file:%s?mode=ro" % chemin, uri=True)
    return dll, handle, con


def ouvrir_baf(dossier_d):
    try:
        return _ouvrir_baf_direct(dossier_d)
    except RuntimeError:
        pass
    tmp = os.path.join(tempfile.mkdtemp(prefix="baf_"),
                       os.path.basename(dossier_d))
    os.makedirs(tmp)
    shutil.copyfile(os.path.join(dossier_d, "analysis.baf"),
                    os.path.join(tmp, "analysis.baf"))
    print('  (.d read-only: temporary copy -> %s)' % tmp)
    return _ouvrir_baf_direct(tmp)


def iterer_scans_baf(dossier_d, avancement=None, fenetre=None,
                     ms1_seul=False):
    from pyBaf2Sql.baf import read_double, close_storage
    dll, handle, con = ouvrir_baf(dossier_d)
    try:
        cur = con.cursor()
        acq = {}
        for aid, pol, mode in cur.execute(
                "SELECT Id, Polarity, ScanMode FROM AcquisitionKeys"):
            acq[int(aid)] = ("NEG" if int(pol) == 1 else "POS",
                             int(mode))
        prec = {}
        for cible, masse in cur.execute(
                "SELECT TargetSpectrum, Mass FROM Steps"):
            prec.setdefault(int(cible), float(masse))
        ce_sp, ch_sp = {}, {}
        for sp, var, val in cur.execute(
                "SELECT Spectrum, Variable, Value FROM Variables"
                " WHERE Variable IN (5, 6)"):
            if int(var) == 5:
                ce_sp[int(sp)] = float(val)
            elif val is not None:
                ch_sp[int(sp)] = int(val)
        total = 0
        if avancement:
            cur.execute("SELECT COUNT(*) FROM Spectra"
                        " WHERE LineMzId IS NOT NULL")
            total = int(cur.fetchone()[0])
        pas = max(1, total // RAFAICHISSEMENTS_FICHIER)
        i = 0
        for sid, rt, aid, id_mz, id_it in cur.execute(
                "SELECT Id, Rt, AcquisitionKey, LineMzId,"
                " LineIntensityId FROM Spectra"
                " WHERE LineMzId IS NOT NULL ORDER BY Id"):
            i += 1
            pol, mode = acq.get(int(aid), (None, None))
            if pol is None:
                if avancement and total and i % pas == 0:
                    avancement(i, total)
                continue
            # MS1-ONLY reading (RI standards,
            # known compounds) - an MS2 spectrum is NOT decoded
            # (the MS2 read_double calls dominate the read time
            # of a full standard RI file)
            if ms1_seul and mode != 0:
                if avancement and total and i % pas == 0:
                    avancement(i, total)
                continue
            rt_min = float(rt) / 60.0
            if not dans_fenetre(rt_min, fenetre):
                if avancement and total and i % pas == 0:
                    avancement(i, total)
                continue
            mz = read_double(dll, handle, int(id_mz))
            it = read_double(dll, handle, int(id_it))
            scan = {
                "num": int(sid),
                "ms_level": 1 if mode == 0 else 2,
                'polarity': pol,
                "rt_min": rt_min,
                "collision_energy": None,
                "activation": None,
                "window": None,
                "precursor_mz": None,
                "precursor_charge": None,
                "peaks": [(float(m), float(v))
                          for m, v in zip(mz, it)],
            }
            if scan["ms_level"] == 2:
                p_m = prec.get(int(sid))
                scan["precursor_mz"] = (abs(p_m)
                                        if p_m is not None else None)
                scan["activation"] = "CID"
                charge = ch_sp.get(int(sid))
                scan["precursor_charge"] = charge if charge else 1
                ce = ce_sp.get(int(sid))
                if ce is not None:
                    scan["collision_energy"] = abs(ce)
            yield scan
            if avancement and total and i % pas == 0:
                avancement(i, total)
        if avancement and total:
            avancement(total, total)
    finally:
        try:
            con.close()
        except Exception:
            pass
        try:
            close_storage(dll, handle, None)
        except Exception:
            pass


def analyser_scans(scans, cibles, t_ref_uv=None, pics_uv=None,
                   calib_dossier=None, calib_fichier=None):
    """calib_dossier/calib_fichier: where to store THIS
    file's calibration and where to borrow from (same folder
    and same mode first, other folder as last resort) if
    its calibrant zone is missing or defective. The calibrant
    zone (CALIBRANT_RT_DEBUT..CALIBRANT_RT_FIN) is read
    for calibration ONLY: a compound is NEVER
    searched there, even if its peak lies there."""
    cibles_par_pol = {"POS": [], "NEG": []}
    for c in cibles:
        cibles_par_pol[c['polarity']].append(c)

    resultats = {c["cle"]: {"xic": [], "ms2": []} for c in cibles}
    ms2_libres = {}
    pics_calibrant = {"POS": [], "NEG": []}
    refs_cal = generer_masses_reference() if RECALIBRER else None
    corr = {"POS": None, "NEG": None}
    corr_vue = {"POS": False, "NEG": False}
    n_ms2_total = 0

    # REAL polarity of the scans vs the NAME's polarity: a
    # " NEG " file acquired in POS (hyperoside 21771/21772 of
    # the real run of 28/10) can NEVER be measured (NEG
    # targets only look at NEG scans); the mismatch is
    # reported to the JOURNAL + captured for the REPORT.
    _pol_scans_vus = {}
    for scan in scans:
        pol = scan['polarity']
        _pol_scans_vus[pol] = _pol_scans_vus.get(pol, 0) + 1
        if pol not in cibles_par_pol:
            continue
        rt_scan = scan["rt_min"]
        if (refs_cal is not None and not corr_vue[pol]
                and (rt_scan is None or rt_scan > CALIBRANT_RT_FIN)):
            corr_vue[pol] = True
            if mauvais_mode_zone(pics_calibrant[pol], refs_cal, pol,
                                 calib_fichier):
                pics_calibrant[pol][:] = []
            corr[pol] = decider_recalibration(pics_calibrant[pol],
                                              refs_cal[pol], pol)
            corr[pol] = gerer_calibration_run(
                corr[pol], pics_calibrant[pol], refs_cal[pol], pol,
                calib_dossier, calib_fichier)
        if corr[pol]:
            scan = appliquer_recalibration_scan(scan, corr[pol][0],
                                                corr[pol][1],
                                                corr[pol][2])

        if scan["ms_level"] == 1:
            if scan["rt_min"] is not None and \
                    CALIBRANT_RT_DEBUT <= scan["rt_min"] <= CALIBRANT_RT_FIN:
                pics_calibrant[pol].extend(scan["peaks"])
            if scan["rt_min"] is not None and (
                    scan["rt_min"] < RT_MIN_XIC
                    or (CALIBRANT_RT_DEBUT <= scan["rt_min"]
                        <= CALIBRANT_RT_FIN)):
                continue
            for c in cibles_par_pol[pol]:
                tol = c["mz_theo"] * MZ_TOLERANCE_PPM * 1e-6
                pics = [(mz, it) for mz, it in scan["peaks"]
                        if abs(mz - c["mz_theo"]) <= tol]
                if pics:
                    it_max = max(p[1] for p in pics)
                    resultats[c["cle"]]["xic"].append(
                        (scan["rt_min"], it_max, pics))

        elif scan["ms_level"] == 2 and scan["precursor_mz"]:
            if scan["rt_min"] is not None and (
                    scan["rt_min"] < RT_MIN_XIC
                    or (CALIBRANT_RT_DEBUT <= scan["rt_min"]
                        <= CALIBRANT_RT_FIN)):
                continue
            n_ms2_total += 1
            for c in cibles_par_pol[pol]:
                if c['adduct'] in MS2_ADDUITS_EXCLUS:
                    continue
                tol = c["mz_theo"] * MZ_TOLERANCE_PPM * 1e-6
                if abs(scan["precursor_mz"] - c["mz_theo"]) <= tol:
                    resultats[c["cle"]]["ms2"].append(scan)
                    break
            else:
                ms2_libres.setdefault(pol, []).append(scan)

    def elire_sommet(xic):
        for cand in sorted(xic, key=lambda x: -x[1]):
            t = cand[0]
            fen = [x for x in xic if abs(x[0] - t) <= 0.2]
            if len(fen) < MIN_POINTS_PIC:
                continue
            return (t, cand[1]), fen
        return None, []

    def mesurer_pic(r, c, sommet, fenetre):
        rt_sommet, intensite = sommet
        num = sum(mz * it for _, _, pics in fenetre
                  for mz, it in pics)
        den = sum(it for _, _, pics in fenetre
                  for _, it in pics)
        mz_mesure = num / den if den else fenetre[0][2][0][0]
        avant = [x[0] for x in fenetre
                 if x[0] <= rt_sommet and x[1] >= intensite / 2.0]
        apres = [x[0] for x in fenetre
                 if x[0] >= rt_sommet and x[1] >= intensite / 2.0]
        largeur = (apres[0] - avant[-1]) if (avant and apres
                                             and apres[0] > avant[-1]
                                             ) else None
        r["xic"] = fenetre
        r.update({
            "tr_min": rt_sommet,
            'measured_mz': mz_mesure,
            "intensite": intensite,
            "largeur_min": largeur,
            'error_ppm': (mz_mesure - c["mz_theo"])
                          / c["mz_theo"] * 1e6,
        })

    for c in cibles:
        r = resultats[c["cle"]]
        r["xic_brut"] = list(r["xic"])
        sommet, fenetre = elire_sommet(r["xic"])
        if sommet:
            mesurer_pic(r, c, sommet, fenetre)
        else:
            r["xic"] = []

    def contraindre(r, c, t_ref, ref_lab,
                    fenetre=FENETRE_ADDUITS_MIN):
        xic_fen = [x for x in r["xic_brut"]
                   if abs(x[0] - t_ref) <= fenetre]
        sommet, fen = elire_sommet(xic_fen)
        if sommet:
            mesurer_pic(r, c, sommet, fen)
            return
        if not r["xic_brut"]:
            r["xic"] = []
            for k in ("tr_min", 'measured_mz', "intensite",
                      "largeur_min", 'error_ppm'):
                r.pop(k, None)
            return
        # 2026-11-25a: the eviction print now carries the raw XIC
        # diagnosis (n points, elected apex + intensity): the
        # sambubioside case (29028) showed the reason but not the
        # evidence -> the report gains an "evicted adducts" list
        _xb = r.get("xic_brut") or []
        _top = max(_xb, key=lambda x: x[1]) if _xb else None
        _diag = ('XIC %d pt(s), raw apex %s min (int. %s)'
                 % (len(_xb),
                    '%.3f' % _top[0] if _top else 'NA',
                    '%.3g' % _top[1] if _top else 'NA'))
        print('  ! %s: %s NOT RETAINED (no true peak within ±%.2f min '
              'from %s at %.3f min -> adducts are OBLIGATORILY '
              'co-eluting: impurity, noise or wrong peak [%s, '
              '2026-11-25a]'
              % (c["feature_id"], c['adduct'], fenetre,
                 ref_lab, t_ref, _diag))
        globals().setdefault('_ADDUITS_EVICTES', []).append(
            "%s: %s dropped (no peak within ±%.2f min of %s at "
            "%.3f min; %s)"
            % (c["feature_id"], c['adduct'], fenetre, ref_lab,
               t_ref, _diag))
        r["xic"] = []
        for k in ("tr_min", 'measured_mz', "intensite",
                  "largeur_min", 'error_ppm'):
            r.pop(k, None)

    if t_ref_uv is not None:
        for c in cibles:
            r = resultats[c["cle"]]
            if "tr_min" in r:
                if pics_uv:
                    t_sel = pic_uv_cible(pics_uv, r["tr_min"], t_ref_uv)
                    contraindre(r, c, t_sel, 'closest UV peak',
                                fenetre=FENETRE_ANCRAGE_MIN)
                else:
                    contraindre(r, c, t_ref_uv, 'major UV peak',
                                fenetre=FENETRE_ANCRAGE_MIN)
    groupes = {}
    for c in cibles:
        if "tr_min" in resultats[c["cle"]]:
            groupes.setdefault((c["feature_id"], c['polarity']),
                               []).append(c)
    for (fid, pol), membres in groupes.items():
        ref = None
        for pref in ("[M-H]-", "[M+H]+"):
            for c in membres:
                if c['adduct'] == pref:
                    ref = c
                    break
            if ref:
                break
        if ref is None:
            ref = max(membres,
                      key=lambda c: resultats[c["cle"]]
                      ["intensite"])
        t_ref = resultats[ref["cle"]]["tr_min"]
        for c in membres:
            if c is ref:
                continue
            contraindre(resultats[c["cle"]], c, t_ref,
                        ref['adduct'])
        it_ref = resultats[ref["cle"]].get("intensite") or 0.0
        for c in membres:
            r = resultats[c["cle"]]
            if c is ref or "intensite" not in r:
                continue
            if it_ref <= 0 or \
                    r["intensite"] >= ADDUIT_BRUIT_REL * it_ref:
                continue
            msg = ('  ! %s: %s NOT a real adduct (%.2f %% of the '
                   '%s apex = background noise) -> dropped, only '
                   'adducts that REALLY exist enter the bank'
                   % (c["feature_id"], c['adduct'],
                      100.0 * r["intensite"] / it_ref,
                      ref['adduct']))
            print(msg)
            dire(msg)
            globals().setdefault('_ADDUITS_EVICTES', []).append(msg)
            r["xic"] = []
            r.pop("xic_brut", None)
            for k in ("tr_min", 'measured_mz', "intensite",
                      "largeur_min", 'error_ppm'):
                r.pop(k, None)
        # 2026-11-25b: RESCUE GENERALIZED to ANY adduct of the
        # group - the 29028 (sambubioside) lost not only [M-H]- but
        # also [M+Cl]-/[M+NaHCOO-H]- whose MS2 exist and are good
        # (MS2(631.108): loss of HCl -> [M-H]- then the classic
        # 300.03/271.03/255.03 cascade): any adduct dropped by the
        # strict co-elution (+/-0.1 min) or by the UV anchor is
        # re-measured in the ENLARGED window (+/-0.2 min) around
        # the apex of the OTHER REAL adducts of the group, with the
        # SAME noise rule as the first pass (>= ADDUIT_BRUIT_REL x
        # reference): an impurity peaking elsewhere in the run
        # still has NO point at the group's RT, it cannot pass; the
        # preferred adduct ([M-H]-/[M+H]+) is rescued FIRST and
        # its failure alone is reported to the evicted-adducts
        # diagnosis (its MS2 is the reference fragmentation)
        _pref = "[M+H]+" if pol == "POS" else "[M-H]-"
        _grp = [c for c in cibles
                if (c['feature_id'], c['polarity']) == (fid, pol)]
        _grp = sorted(_grp, key=lambda c: (c['adduct'] != _pref,
                                           c['adduct']))
        for _c in _grp:
            _rp = resultats[_c["cle"]]
            if _c is ref or "tr_min" in _rp:
                continue
            _dans = [p for p in (_rp.get("xic_brut") or [])
                     if abs(p[0] - t_ref) <= RESCUE_FENETRE_ADDUITS_MIN]
            _som, _fen2 = (None, [])
            if len(_dans) >= MIN_POINTS_PIC:
                _som, _fen2 = elire_sommet(_dans)
            if _som:
                mesurer_pic(_rp, _c, _som, _fen2)
                _it = _rp.get("intensite") or 0.0
                if it_ref > 0 and _it < ADDUIT_BRUIT_REL * it_ref:
                    _rp["xic"] = []
                    for _k in ("tr_min", 'measured_mz', "intensite",
                               "largeur_min", 'error_ppm'):
                        _rp.pop(_k, None)
                    globals().setdefault(
                        '_ADDUITS_EVICTES', []).append(
                        "%s: %s rescued THEN dropped as noise "
                        "(%.2f %% of %s)"
                        % (fid, _c['adduct'],
                           100.0 * _it / it_ref, ref['adduct']))
                    continue
                print('  ! %s: %s RESCUED (local apex re-measured '
                      'within ±%.2f min of the %s apex, 2026-11-25b)'
                      % (fid, _c['adduct'],
                         RESCUE_FENETRE_ADDUITS_MIN, ref['adduct']))
                # 2026-11-25b: the earlier eviction entry of THIS
                # adduct becomes false (it IS in the bank now) ->
                # removed from the diagnosis registry so the report
                # only lists the TRULY evicted adducts
                _pre = "%s: %s " % (fid, _c['adduct'])
                globals()['_ADDUITS_EVICTES'] = [
                    e for e in globals().get('_ADDUITS_EVICTES', [])
                    if not e.startswith(_pre)]
            elif _c['adduct'] == _pref:
                globals().setdefault('_ADDUITS_EVICTES', []).append(
                    "%s: %s (PREFERRED) NOT rescued (no XIC points "
                    "within ±%.2f min of %s at %.3f min)"
                    % (fid, _pref, RESCUE_FENETRE_ADDUITS_MIN,
                       ref['adduct'], t_ref))
        trouves = [c for c in membres
                   if "intensite" in resultats[c["cle"]]]
        if len(trouves) >= 2:
            trouves.sort(
                key=lambda c: -resultats[c["cle"]]["intensite"])
            it0 = resultats[trouves[0]["cle"]]["intensite"]
            msg = ('  ! %s [%s] adducts FOUND by decreasing '
                   'intensity: %s'
                   % (fid, pol, ", ".join(
                       "%s (%.0f%%)" % (
                           c['adduct'],
                           100.0 * resultats[c["cle"]]
                           ["intensite"] / it0)
                       for c in trouves)))
            print(msg)
            dire(msg)
    for c in cibles:
        r = resultats[c["cle"]]
        if (c['adduct'] not in MS2_ADDUITS_EXCLUS
                and "tr_min" in r and not r["ms2"]
                and ms2_libres.get(c['polarity'])):
            proches = [s for s in ms2_libres[c['polarity']]
                       if abs(s["precursor_mz"] - c["mz_theo"])
                       <= MS2_REPLI_PRECURSEUR_DA
                       and (s["rt_min"] is None
                            or abs(s["rt_min"] - r["tr_min"])
                            <= FENETRE_ANCRAGE_MIN)]
            if proches:
                r["ms2"].extend(proches)
                ppm = abs(proches[0]["precursor_mz"]
                          - c["mz_theo"]) / c["mz_theo"] * 1e6
                print('  ! MS2 %s [%s]: %d scan(s) attached to '
                      'the fallback (precursor %.4f != %s at %.0f ppm -> '
                      'tolerance widened to %.2f Da)'
                      % (c["feature_id"], c['adduct'], len(proches),
                         proches[0]["precursor_mz"], c['adduct'],
                         ppm, MS2_REPLI_PRECURSEUR_DA))
    for c in cibles:
        r = resultats[c["cle"]]
        if "tr_min" in r:
            t = r["tr_min"]
            r["ms2"] = [s for s in r["ms2"]
                        if s["rt_min"] is None
                        or abs(s["rt_min"] - t) <= FENETRE_ANCRAGE_MIN]
        par_energie = {}
        par_scans = {}
        for s in r["ms2"]:
            ce = s["collision_energy"]
            ce = float(ce) if ce is not None else -1.0
            par_energie.setdefault(ce, []).append(s["peaks"])
            par_scans.setdefault(ce, []).append(s.get("num"))
        r["energies"] = par_energie
        r["scans_par_energie"] = par_scans
        r["windows"] = {s["collision_energy"]: s["window"]
                        for s in r["ms2"]}
    # the NAME declares a polarity, the MS scans contain
    # ANOTHER one (and none of the name's): mismatch detected here
    # (once per file, the capture is deduplicated).
    # polarities ACTUALLY seen in the scans: exposed to
    # analyser_source (which knows the REAL path of the file
    # being read - NEVER use _FICHIER_COURANT here: while reading
    # the RI standards it still points to the last
    # STANDARD of the main loop -> false alert carrying
    # ANOTHER file's name, found by harness S17).
    analyser_scans.pols_vues = _pol_scans_vus
    return resultats, n_ms2_total, pics_calibrant


# .d names whose local copy FAILED once:
# NEVER copied again during this run (direct-reading fallback).
# Before the storage-pause bound, every resume after a pause
# re-launched a FULL .d copy from the network - the copy itself
# saturated the WiFi and caused the next cut: endless loop
# (copy -> failure -> direct read -> pause ->
# re-copy...) on the same file.
_COPIE_LOCALE_ECHECS = set()


def _copie_locale_decide(fpath, tmp=None):
    """True if this .d folder must be COPIED locally
    (%TEMP%) before the MS reading (data on another
    disk/server). See the COPIE_LOCALE_D constant."""
    if COPIE_LOCALE_D == "jamais":
        return False
    if COPIE_LOCALE_D == "toujours":
        return True
    if tmp is None:
        tmp = tempfile.gettempdir()
    return (os.path.splitdrive(os.path.abspath(fpath))[0]
            != os.path.splitdrive(os.path.abspath(tmp))[0])


def preparer_copie_d(dossier_d):
    """Copies the .d to %TEMP%/standards_bank_copies/<name>; returns
    (working_path_MS, folder_to_clean). A copy is
    NEVER copied again (recognised prefix). On failure (full disk,
    etc.) -> direct-reading fallback: (original folder, None),
    never an exception - the copy is an accelerator, not
    an obligation."""
    d_copies = os.path.join(tempfile.gettempdir(),
                            "standards_bank_copies")
    if os.path.abspath(dossier_d).startswith(
            os.path.abspath(d_copies) + os.sep):
        return dossier_d, None
    # a .d whose copy failed is NEVER copied again
    # this run (otherwise every resume after a pause re-saturates the link)
    nom_d = os.path.basename(os.path.normpath(dossier_d))
    if nom_d in _COPIE_LOCALE_ECHECS:
        return dossier_d, None
    try:
        cible = os.path.join(
            d_copies,
            os.path.basename(os.path.normpath(dossier_d)))
        shutil.rmtree(cible, ignore_errors=True)
        shutil.copytree(dossier_d, cible)
        tot = sum(os.path.getsize(os.path.join(rac, f))
                  for rac, _, fs in os.walk(cible) for f in fs)
        dire('  ! %s: .d copied to a LOCAL temporary folder '
             '(%.1f MB) — MS reads happen locally now '
             '(data folder on another drive/server)'
             % (os.path.basename(dossier_d), tot / 1e6))
        return cible, cible
    except OSError as e:
        _COPIE_LOCALE_ECHECS.add(nom_d)
        dire('  ! %s: local copy FAILED (%s) -> reading the '
             'original folder (slower)'
             % (os.path.basename(dossier_d), e))
        return dossier_d, None


def nettoyer_copie_d(dossier):
    """Deletes the .d's temporary local copy (end of file)."""
    if dossier:
        shutil.rmtree(dossier, ignore_errors=True)


def analyser_source(fpath, cibles, avancement=None, fenetre=None,
                    t_ref_uv=None, pics_uv=None, ms1_seul=False):
    if fpath.lower().endswith(".d"):
        # MS reading via a LOCAL COPY of the .d if
        # the data sit on another disk/server (WiFi) -
        # single sequential copy, then thousands of small
        # Baf2Sql accesses locally; the copy is deleted after the file.
        dossier_a_nettoyer = None
        fpath_ms = fpath
        if _copie_locale_decide(fpath):
            fpath_ms, dossier_a_nettoyer = preparer_copie_d(fpath)
        try:
            res_src = analyser_scans(
                iterer_scans_baf(fpath_ms, avancement, fenetre,
                                 ms1_seul),
                cibles, t_ref_uv, pics_uv,
                calib_dossier=os.path.dirname(fpath),
                calib_fichier=os.path.basename(fpath))
            _controler_polarite_nom(fpath)
            return res_src
        finally:
            nettoyer_copie_d(dossier_a_nettoyer)
    if fpath.lower().endswith(".mzml"):
        # mzML file (d2mz export): dedicated reader
        res_src = analyser_scans(
            iterer_scans_mzml(fpath, avancement, fenetre, ms1_seul),
            cibles, t_ref_uv, pics_uv,
            calib_dossier=os.path.dirname(fpath),
            calib_fichier=os.path.basename(fpath))
        _controler_polarite_nom(fpath)
        return res_src
    res_src = analyser_scans(iterer_scans(fpath, avancement, fenetre,
                                          ms1_seul),
                             cibles, t_ref_uv, pics_uv,
                             calib_dossier=os.path.dirname(fpath),
                             calib_fichier=os.path.basename(fpath))
    _controler_polarite_nom(fpath)
    return res_src


def _controler_polarite_nom(fpath):
    """POLARITY MISMATCH: the NAME's polarity (POS/NEG)
    against the REAL polarity of the scans just read.
    Called by analyser_source with the REAL path of the file read
    (NEVER _FICHIER_COURANT: while reading the RI standards
    it still points to the last standard of the main
    loop -> false alert bearing ANOTHER file's name,
    found by harness S17 after sc_mgf_bruit). A
    " NEG " file acquired in POS (hyperoside 21771/21772 of the real
    run of 28/10) can NEVER be measured: NEG targets only
    look at NEG scans. One capture per file
    (deduplicated), journal + report ALERT."""
    pols = getattr(analyser_scans, "pols_vues", None)
    if not pols:
        return
    pol_nom = (parse_nom_fichier(os.path.basename(fpath))
               .get("polarity") or "").strip().upper()
    if pol_nom not in ("POS", "NEG") or pol_nom in pols:
        return
    nom_mm = os.path.basename(fpath)
    vues = "/".join(sorted(pols))
    entree = "%s (name %s, MS scans %s)" % (nom_mm, pol_nom, vues)
    if entree in _POLARITE_MISMATCH_RUN:
        return
    _POLARITE_MISMATCH_RUN.append(entree)
    dire("  ! %s: POLARITY MISMATCH — the name says %s "
         "but the MS acquisition is %s (mislabeled name? "
         "rename or re-acquire)" % (nom_mm, pol_nom, vues))


class StockageInjoignable(Exception):
    """the data folder stayed UNREACHABLE longer
    than REPRISE_STOCKAGE_MAX_S: the current file is
    ABANDONED (the run continues with the next one)."""
    pass


def reprise_stockage(fpath, fonction, *args, **kwargs):
    """PAUSE AND RESUME (): wraps EVERY reading of a
    DATA file (acquisition date, LC method,
    UV/DAD, MS spectra). If the read fails AND the parent
    folder is UNREACHABLE (network link cut), the script
    PAUSES: console message, re-check every
    REPRISE_STOCKAGE_S seconds (still-waiting message every
    minute), then RE-READS the file on reconnection - the run
    resumes by itself. If the folder stays REACHABLE (software
    error) or if REPRISE_STOCKAGE = False, the error is raised
    IMMEDIATELY (earlier behaviour unchanged)."""
    dossier = os.path.dirname(os.path.abspath(fpath)) or os.sep
    while True:
        try:
            return fonction(*args, **kwargs)
        except (KeyboardInterrupt, SystemExit):
            raise
        except Exception as e:
            if not REPRISE_STOCKAGE or os.path.isdir(dossier):
                raise
            effacer_progression()
            dire('  ! %s: data storage UNREACHABLE (%s)'
                 % (os.path.basename(fpath), e))
            dire('    PAUSED — the run will CONTINUE by itself when'
                 ' the link comes back (Ctrl+C = stop safely,'
                 ' the bank stays sound)')
            n_controles = 0
            while not os.path.isdir(dossier):
                # BOUNDED pause: after
                # REPRISE_STOCKAGE_MAX_S of consecutive
                # unreachability, the file is ABANDONED and the run
                # CONTINUES (instead of waiting forever).
                if (REPRISE_STOCKAGE_MAX_S > 0
                        and (n_controles + 1) * REPRISE_STOCKAGE_S
                        >= REPRISE_STOCKAGE_MAX_S):
                    dire('  ! %s: data storage UNREACHABLE '
                         'since %s -> file GIVEN UP (the run '
                         'CONTINUES without it — re-run the '
                         'folder later to measure it)'
                         % (os.path.basename(fpath),
                            formater_duree(
                                REPRISE_STOCKAGE_MAX_S)))
                    raise StockageInjoignable(fpath)
                time.sleep(REPRISE_STOCKAGE_S)
                n_controles += 1
                if n_controles % 6 == 0:
                    dire('    still waiting (%s)...'
                         % formater_duree(
                             n_controles * REPRISE_STOCKAGE_S))
            dire('    storage back after %s -> file RE-READ'
                 % formater_duree(n_controles * REPRISE_STOCKAGE_S))


def etiquette_energie(ce):
    lab = FENETRES_STEP.get(float(ce))
    if lab:
        return lab
    return ("%.0f" % ce) if ce == int(ce) else str(ce)


def sommer_spectres(listes_peaks, precursor_mz=None):
    bins = {}
    for peaks in listes_peaks:
        for mz, it in peaks:
            if it <= INTENSITE_MIN_MS2:
                continue
            if (precursor_mz is not None
                    and mz > precursor_mz + PRECURSEUR_FILTRE_DA):
                continue
            k = round(mz, 2)
            bins[k] = bins.get(k, 0.0) + it
    return sorted(bins.items())


def fusionner_energies(par_energie, precursor_mz=None):
    return sommer_spectres([p for lst in par_energie.values()
                            for p in lst],
                           precursor_mz=precursor_mz)


def persiste_precurseur(mz, precursor_mz):
    return (abs(mz - precursor_mz) <= PRECURSEUR_FILTRE_DA
            or abs(mz - precursor_mz - 1.00336) <= 0.010
            or abs(mz - precursor_mz - 2.00671) <= 0.015)


def top_fragments_precis(listes_peaks, n=TOP_FRAGMENTS_MS2,
                         precursor_mz=None):
    bins = {}
    for peaks in listes_peaks:
        for mz, it in peaks:
            if it <= INTENSITE_MIN_MS2:
                continue
            if (precursor_mz is not None
                    and (persiste_precurseur(mz, precursor_mz)
                         or mz > precursor_mz
                         + PRECURSEUR_FILTRE_DA)):
                continue
            k = round(mz, 2)
            s, w = bins.get(k, (0.0, 0.0))
            bins[k] = (s + mz * it, w + it)
    agreg = [(s / w, w) for s, w in bins.values() if w > 0.0]
    agreg.sort(key=lambda p: -p[1])
    retenus = []
    for mz, it in agreg:
        if len(retenus) >= n:
            break
        if any(abs(mz - r - 1.00336) <= 0.006
               or abs(mz - r - 2.00671) <= 0.010 for r, _ in retenus):
            continue
        retenus.append((mz, it))
    retenus.sort()
    base = max((it for _, it in retenus), default=0.0)
    return [(mz, it, (100.0 * it / base) if base > 0.0 else 0.0)
            for mz, it in retenus]


def generer_masses_reference():
    NA_ION  = 22.989218
    HCOO_AN = 44.998203
    AC_AN   = 59.013852
    HCOONA  = 67.987423
    ACONA   = 82.003072
    refs = {"POS": [], "NEG": []}
    for n in range(1, 16):
        refs["POS"].append(NA_ION + n * HCOONA)
        refs["POS"].append(NA_ION + n * ACONA)
        refs["NEG"].append(HCOO_AN + n * HCOONA)
        refs["NEG"].append(AC_AN + n * HCOONA)
        refs["NEG"].append(AC_AN + n * ACONA)
    return {pol: sorted(set(round(m, 4) for m in v if 55.0 <= m <= 1200.0))
            for pol, v in refs.items()}


def controler_derive(pics_calibrant, refs, tolerance_ppm=CALIBRANT_TOL_PPM):
    if not pics_calibrant:
        return None
    erreurs = []
    for mz_ref in refs:
        tol = mz_ref * tolerance_ppm * 1e-6
        pics = [(mz, it) for mz, it in pics_calibrant
                if abs(mz - mz_ref) <= tol]
        if pics:
            mz_max = max(pics, key=lambda p: p[1])[0]
            erreurs.append((mz_max - mz_ref) / mz_ref * 1e6)
    if not erreurs:
        return None
    erreurs.sort()
    n = len(erreurs)
    med = (erreurs[n // 2] if n % 2
           else (erreurs[n // 2 - 1] + erreurs[n // 2]) / 2)
    return n, med, erreurs[0], erreurs[-1]


def appairer_clusters(pics_calibrant, refs,
                      tolerance_ppm=RECALIBRER_TOL_PPM):
    paires = []
    for mz_ref in refs:
        tol = mz_ref * tolerance_ppm * 1e-6
        pics = [(mz, it) for mz, it in pics_calibrant
                if abs(mz - mz_ref) <= tol]
        if pics:
            paires.append((max(pics, key=lambda p: p[1])[0], mz_ref))
    return paires


def ajuster_correction_ppm(paires):
    if len(paires) < RECALIBRER_MIN_CLUSTERS:
        return None
    pts = [((m_obs - m_ref) / m_ref * 1e6, m_ref)
           for m_obs, m_ref in paires]

    ppm_tri = sorted(ppm for ppm, _ in pts)
    med0 = ppm_tri[len(ppm_tri) // 2]
    ecarts = sorted(abs(ppm - med0) for ppm, _ in pts)
    mad0 = 1.4826 * ecarts[len(ecarts) // 2]
    garde0 = max(3.0 * mad0, 1.0)
    pts = [p for p in pts if abs(p[0] - med0) <= garde0]
    if len(pts) < RECALIBRER_MIN_CLUSTERS:
        return None

    def _fit(points):
        """3-param model ppm(m) = a + b/m + c*m (equivalent to a
        quadratic index->m/z calibration). Falls back to the
        legacy 2-param model (c = 0) when the 3x3 system is
        degenerate (e.g. too few distinct masses). [2026-12-03a]"""
        n = len(points)
        if n < 3:
            return _fit_2p(points)
        # base = [1, 1/m, m] ; equations normales 3x3
        S = [[0.0] * 3 for _ in range(3)]
        T = [0.0] * 3
        for ppm, m in points:
            phi = (1.0, 1.0 / m, m)
            for i in range(3):
                T[i] += ppm * phi[i]
                for j in range(3):
                    S[i][j] += phi[i] * phi[j]
        # elimination de Gauss avec pivot partiel
        M = [row[:] + [T[i]] for i, row in enumerate(S)]
        for col in range(3):
            piv = max(range(col, 3), key=lambda r: abs(M[r][col]))
            if abs(M[piv][col]) < 1e-12:
                return _fit_2p(points)
            M[col], M[piv] = M[piv], M[col]
            for r in range(col + 1, 3):
                f = M[r][col] / M[col][col]
                for k in range(col, 4):
                    M[r][k] -= f * M[col][k]
        x = [0.0] * 3
        for r in (2, 1, 0):
            s = M[r][3] - sum(M[r][k] * x[k] for k in range(r + 1, 3))
            x[r] = s / M[r][r]
        return (x[0], x[1], x[2])

    def _fit_2p(points):
        n = len(points)
        if n < 2:
            return None
        s0 = float(n)
        s1 = sum(1.0 / m for _ppm, m in points)
        s2 = sum((1.0 / m) ** 2 for _ppm, m in points)
        t0 = sum(ppm for ppm, _m in points)
        t1 = sum(ppm / m for ppm, m in points)
        det = s0 * s2 - s1 * s1
        if abs(det) < 1e-12:
            return (t0 / n, 0.0, 0.0)
        return ((t0 * s2 - t1 * s1) / det, (s0 * t1 - s1 * t0) / det, 0.0)

    fit = None
    for _ in range(4):
        fit = _fit(pts)
        if fit is None:
            return None
        residus = [ppm - (fit[0] + fit[1] / m + fit[2] * m)
                   for ppm, m in pts]
        tri = sorted(abs(r) for r in residus)
        mad = 1.4826 * tri[len(tri) // 2]
        garde = max(3.0 * mad, 0.5)
        i_pire = max(range(len(residus)), key=lambda i: abs(residus[i]))
        if (abs(residus[i_pire]) > garde
                and len(pts) > RECALIBRER_MIN_CLUSTERS):
            del pts[i_pire]
        else:
            break
    a, b, c = fit
    rms = math.sqrt(sum((ppm - (a + b / m + c * m)) ** 2
                        for ppm, m in pts) / len(pts))
    return a, b, c, len(pts), rms


def appliquer_recalibration_scan(scan, a, b, c=0.0):
    if scan.get("peaks"):
        scan["peaks"] = [(mz / (1.0 + (a + b / mz + c * mz) * 1e-6), it)
                         for mz, it in scan["peaks"]]
    pm = scan.get("precursor_mz")
    if pm:
        scan["precursor_mz"] = pm / (1.0 + (a + b / pm + c * pm) * 1e-6)
    return scan


def decider_recalibration(pics_calibrant, refs, pol=""):
    if not RECALIBRER or not pics_calibrant:
        return None
    paires = appairer_clusters(pics_calibrant, refs)
    if not paires:
        return None
    if len(paires) < RECALIBRER_MIN_CLUSTERS:
        print('  auto recalibration [%s]: only %d cluster(s) '
              'matched (< %d) -> NO correction possible (guard)'
              % (pol, len(paires), RECALIBRER_MIN_CLUSTERS))
        return None
    ajust = ajuster_correction_ppm(paires)
    if ajust is None:
        return None
    a, b, c, n, rms = ajust
    errs = sorted((m_obs - m_ref) / m_ref * 1e6
                  for m_obs, m_ref in paires)
    med = errs[len(errs) // 2]
    if RECALIBRER is not True and abs(med) <= RECALIBRER_SEUIL_PPM:
        print('  auto recalibration [%s]: %d clusters, median drift '
              '%+0.2f ppm <= threshold %.1f -> data already calibrated, '
              'no recalibration'
              % (pol, n, med, RECALIBRER_SEUIL_PPM))
        return None
    pics_calibrant[:] = [
        (mz / (1.0 + (a + b / mz + c * mz) * 1e-6), it)
        for mz, it in pics_calibrant]
    if _FICHIER_COURANT:
        _RECALIBRATIONS_RUN.append(
            (os.path.basename(_FICHIER_COURANT), pol, n, med,
             rms))
    dire('  AUTO RECALIBRATION [%s]: %d clusters, median drift '
         '%+0.1f ppm -> run m/z corrected (rms %.2f ppm)'
         % (pol, n, med, rms))
    return a, b, c


def etat_zone_calibrant(pics_calibrant, refs):
    """RAW state of a file's calibrant zone:
    (n_pairs, fit) with fit = ajuster_correction_ppm(pairs)
    when at least RECALIBRER_MIN_CLUSTERS pairs are
    matched, else None. Distinguishes a HEALTHY zone (fit
    not None: the drift is fittable, the file is already
    calibrated if decider_recalibration returns None) from a
    MISSING zone (too few matched clusters) or a DEFECTIVE
    one (enough pairs but NO fittable model)."""
    paires = appairer_clusters(pics_calibrant, refs)
    if len(paires) < RECALIBRER_MIN_CLUSTERS:
        return len(paires), None
    return len(paires), ajuster_correction_ppm(paires)


def mauvais_mode_zone(pics_calibrant, refs_cal, pol, fichier=None):
    """real case (kaempferol-3-O-rutinoside NEG GD7 29036:
    NEG acquisition but wrong
    reprocessing file, POS-mode calibration applied to a
    NEG acquisition). A file's calibrant zone must
    match the references of ITS acquisition mode; if
    it matches the OTHER mode's references BETTER (at least
    RECALIBRER_MIN_CLUSTERS clusters and STRICTLY more than
    in its own mode), the reprocessing method and
    calibration are in the WRONG MODE: the zone is EMPTIED (no
    home-grown model fitted on wrong masses will be applied
    and the post-run drift check does not measure this zone)
    and gerer_calibration_run BORROWS the calibration of another
    file from the same folder and same mode (last resort:
    another folder of the same mode, never the other
    polarity). Returns True if the zone is in the wrong mode."""
    if pol not in ("POS", "NEG") or not pics_calibrant:
        return False
    if not isinstance(refs_cal, dict):
        refs_cal = generer_masses_reference()
    autre = "NEG" if pol == "POS" else "POS"
    n_propre = len(appairer_clusters(pics_calibrant,
                                     refs_cal.get(pol, [])))
    n_autre = len(appairer_clusters(pics_calibrant,
                                    refs_cal.get(autre, [])))
    if not (n_autre >= RECALIBRER_MIN_CLUSTERS
            and n_autre > n_propre
            and n_propre < RECALIBRER_MIN_CLUSTERS):
        # [2026-12-09g] a WRONG MODE verdict now also requires the
        # OWN-mode references to have FAILED (< RECALIBRER_MIN_CLUSTERS
        # matches). Real case fixed: Prunus AE5/AE6 POS pollens,
        # calibrant sodium formate/acetate: the calibrant zone matched
        # 28-29 of the 29 POS references (own mode healthy) but the
        # dense early-matrix peaks also let all 43 NEG references find
        # a match at 50 ppm; the NEG list is simply LONGER (43 refs
        # vs 29), so the raw-count comparison n_autre > n_propre
        # fired ~380 false WRONG MODE verdicts and left those files
        # uncorrected. A zone whose own-mode references match is in
        # its own mode by definition. The original true positive
        # (kaempferol-3-O-rutinoside NEG GD7 29036, POS-mode
        # calibration applied to a NEG acquisition) is still caught:
        # there the own-mode match count collapses.
        return False
    msg = ('  auto recalibration [%s]: calibrant zone in the WRONG '
           'MODE in %s -> %d cluster(s) match the %s references '
           'better than the %s ones (%d) -> reprocessing method '
           'and calibration NOT in the acquisition mode, own zone '
           'REJECTED -> calibration borrowed from another file of '
           'the same folder, same mode'
           % (pol, fichier or '?', n_autre, autre, pol, n_propre))
    print(msg)
    dire(msg)
    return True


def gerer_calibration_run(corr, pics_calibrant, refs, pol,
                          dossier=None, fichier=None):
    """Missing or defective MS calibration -> borrow the
    calibration of a file from the same folder and same mode
    (last resort: another folder, same mode). corr is
    the return of
    decider_recalibration: (a, b, c) if a correction was
    applied to the file - the model is memorised for the
    (folder, polarity) pair. corr = None covers three
    cases, told apart by etat_zone_calibrant: HEALTHY zone
    (drift fittable under the threshold) -> the identity model
    (0, 0, 0) is memorised; MISSING or DEFECTIVE zone ->
    the calibration is BORROWED from another file of the SAME
    FOLDER and SAME MODE, last resort another
    folder of the same mode; no candidate this run -> m/z
    left uncorrected (earlier behaviour). The borrowed
    model is ALSO applied to the calibrant peaks (the
    post-run drift check measures the AFTER). Returns the
    the model (a, b, c) to apply to the file, or None."""
    if not RECALIBRER:
        return corr
    n_paires, ajust = etat_zone_calibrant(pics_calibrant, refs)
    if corr is not None:
        # tolerant to a 2-param legacy model (c = 0) [2026-12-03a]
        if len(corr) < 3:
            corr = tuple(corr) + (0.0,) * (3 - len(corr))
        if dossier is not None:
            _CALIBRATIONS_RUN[(dossier, pol)] = (corr[0], corr[1],
                                                 corr[2],
                                                 fichier or "")
        return corr
    if ajust is not None:
        if dossier is not None:
            _CALIBRATIONS_RUN[(dossier, pol)] = (0.0, 0.0, 0.0,
                                                 fichier or "")
        return None
    if dossier is None:
        return None
    modele = _CALIBRATIONS_RUN.get((dossier, pol))
    lieu = 'same folder, same mode'
    if modele is None:
        for (d, p), m in sorted(_CALIBRATIONS_RUN.items()):
            if p == pol:
                modele = m
                lieu = 'another folder, same mode'
                break
    if modele is None:
        msg = ('  auto recalibration [%s]: calibrant zone missing '
               'or defective in %s and NO calibration to borrow yet '
               'this run -> m/z left uncorrected'
               % (pol, fichier or '?'))
        print(msg)
        dire(msg)
        return None
    a, b, c, src = modele
    corrige = bool(a or b or c)
    msg = ('  auto recalibration [%s]: calibrant zone missing or '
           'defective in %s (%d cluster(s) matched) -> calibration '
           'BORROWED from %s (%s): %s'
           % (pol, fichier or '?', n_paires,
              src or 'an earlier file', lieu,
              'm/z corrected with its model' if corrige
              else 'no correction was needed there either '
                   '(already calibrated)'))
    print(msg)
    dire(msg)
    _EMPRUNTS_CALIBRATION_RUN.append((fichier or '', pol, lieu,
                                      src or '', corrige))
    if not corrige:
        return None
    pics_calibrant[:] = [
        (mz / (1.0 + (a + b / mz + c * mz) * 1e-6), it)
        for mz, it in pics_calibrant]
    return (a, b, c)


def lire_uv_ascii(path):
    pts = []
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        for ligne in f:
            ligne = ligne.strip()
            if not ligne:
                continue
            if ";" in ligne and "." not in ligne:
                morceaux = [m.strip().replace(",", ".")
                            for m in ligne.split(";")]
            else:
                morceaux = re.split(r"[\s,\t]+", ligne)
            if len(morceaux) >= 2:
                try:
                    lam, ab = float(morceaux[0]), float(morceaux[1])
                except ValueError:
                    continue
                pts.append((lam, ab))
    return pts


def col_prominence_uv(pts, i):
    'Prominence of the local maximum pts[i]: height above the\n    saddle, i.e. the lowest point between pts[i] and the next HIGHER\n    point on each side (minimum of the whole side if none, edge of\n    the spectrum).'
    a0 = pts[i][1]
    cols = []
    for bornes in (range(i - 1, -1, -1), range(i + 1, len(pts))):
        vallee = a0
        for k in bornes:
            if pts[k][1] > a0:
                break
            vallee = min(vallee, pts[k][1])
        cols.append(vallee)
    return a0 - max(cols)


def analyser_uv(pts):
    pts = sorted((l, a) for l, a in pts if l >= UV_LAMBDA_MIN)
    if not pts:
        return [], pts
    amax = max(a for _, a in pts)
    if amax <= 0:
        return [], pts
    maxima = []
    for i in range(1, len(pts) - 1):
        l, a = pts[i]
        if a >= pts[i - 1][1] and a >= pts[i + 1][1] \
                and a >= UV_SEUIL_REL * amax:
            if maxima and l - maxima[-1][0] <= UV_FUSION_NM \
                    and a <= maxima[-1][1]:
                continue
            maxima.append((l, a, i))
    maxima.sort(key=lambda x: -x[1])
    if not maxima:
        i_max = max(range(len(pts)), key=lambda k: pts[k][1])
        maxima = [(pts[i_max][0], pts[i_max][1], i_max)]
    # shoulder: secondary peak whose prominence (height above
    # the saddle towards a HIGHER peak) is small: a bump on
    # the flank of a more intense band, not a true maximum -> flagged " sh ";
    # the GLOBAL maximum of a spectrum is NEVER a shoulder.
    maxima = [(l, a, a < amax
               and col_prominence_uv(pts, i) < UV_EPAULEMENT_PROM * a)
              for l, a, i in maxima]
    norm = [(l, max(0.0, a) / amax) for l, a in pts]
    return maxima, norm


def trouver_fichier_uv(feature_id):
    if not os.path.isdir(DOSSIER_UV):
        return None
    for fn in os.listdir(DOSSIER_UV):
        base, ext = os.path.splitext(fn)
        if ext.lower() in UV_EXTENSIONS \
                and base.lower() == str(feature_id).lower():
            return os.path.join(DOSSIER_UV, fn)
    return None


def trouver_chrom_uv(base_mzxml):
    traces = {}
    offset_sec = UV_OFFSET_SEC
    if not os.path.isdir(DOSSIER_UV_CHROM):
        return traces, offset_sec
    base = base_mzxml.lower()
    for fn in os.listdir(DOSSIER_UV_CHROM):
        nom, ext = os.path.splitext(fn)
        if ext.lower() not in UV_EXTENSIONS:
            continue
        if not nom.lower().startswith(base):
            continue
        m = re.search(r"_(\d{2,3})\s?nm", nom, re.IGNORECASE)
        lam = int(m.group(1)) if m else 0
        pts = lire_uv_ascii(os.path.join(DOSSIER_UV_CHROM, fn))
        if len(pts) >= 10:
            traces[lam] = pts
    return traces, offset_sec


def _normaliser_temps(serie):
    if not serie:
        return []
    unite_s = max(t for t, _ in serie) > 200
    return sorted(((t / 60.0) if unite_s else t, a) for t, a in serie)


def sommet_uv(pts, RT_proche=None, offset_sec=None):
    if offset_sec is None:
        offset_sec = UV_OFFSET_SEC
    serie = _normaliser_temps(pts)
    if len(serie) < 5:
        return None
    maxima = [i for i in range(1, len(serie) - 1)
              if serie[i][1] >= serie[i - 1][1]
              and serie[i][1] >= serie[i + 1][1]
              and serie[i][1] > 0.0]
    if not maxima:
        return None
    if RT_proche is None:
        i = max(maxima, key=lambda i: serie[i][1])
    else:
        candidats = [i for i in maxima
                     if abs(serie[i][0] - RT_proche) <= 1.0]
        if not candidats:
            return None
        i = max(candidats, key=lambda j: serie[j][1])
    t, a = serie[i]
    return t + offset_sec / 60.0, a, serie


def _score_trace_uv(serie):
    if len(serie) < 10:
        return None
    vals = [a for _, a in serie]
    i_max = max(range(len(vals)), key=lambda i: vals[i])
    marge = max(2, len(vals) // 20)
    if i_max <= marge or i_max >= len(vals) - 1 - marge:
        return None
    tri = sorted(vals)
    med = tri[len(vals) // 2]
    mad = 1.4826 * sorted(abs(v - med) for v in tri)[len(vals) // 2]
    snr = (vals[i_max] - med) / (mad if mad > 1e-9 else 1e-9)
    return snr, serie[i_max][0]


def choisir_lambda_reference(traces):
    scores = {}
    for lam in traces:
        if not lam or lam <= 0:
            continue    # "sum" trace without a wavelength (.u2)
        try:
            serie = _normaliser_temps(traces[lam])
        except Exception:
            continue
        s = _score_trace_uv(serie)
        if s is not None:
            scores[lam] = s
    if not scores:
        return None, 0.0
    conf = None
    if UV_CHROM_LAMBDA:
        proches = [l for l in scores
                   if abs(l - UV_CHROM_LAMBDA) <= DAD_TOL_NM]
        if proches:
            conf = min(proches, key=lambda l: abs(l - UV_CHROM_LAMBDA))
    if conf is not None:
        autre = max((l for l in scores if l != conf),
                    key=lambda l: scores[l][0], default=None)
        if (autre is not None
                and scores[autre][0]
                >= UV_CHROM_AUTO_MARGE * scores[conf][0]
                and abs(scores[autre][1] - scores[conf][1])
                <= UV_CHROM_AUTO_TOL_MIN):
            return autre, scores[autre][0]
        return conf, scores[conf][0]
    lam = max(scores, key=lambda l: scores[l][0])
    return lam, scores[lam][0]


def trace_reference_uv(traces):
    if UV_CHROM_AUTO and traces:
        lam_auto, snr_auto = choisir_lambda_reference(traces)
        if lam_auto is not None:
            print('  AUTO reference chrom: %.0f nm '
                  "(SNR %.1f parmi %d trace(s))"
                  % (lam_auto, snr_auto, len(traces)))
            return lam_auto
    if not UV_CHROM_LAMBDA:
        return None
    proches = [l for l in traces
               if abs(l - UV_CHROM_LAMBDA) <= DAD_TOL_NM]
    if not proches:
        return None
    return min(proches, key=lambda l: abs(l - UV_CHROM_LAMBDA))


def meilleur_sommet_uv(traces, RT_proche=None, offset_sec=None):
    if RT_proche is None:
        total = {}
        for pts in traces.values():
            for t, a in pts:
                total[t] = total.get(t, 0.0) + a
        som = sommet_uv(sorted(total.items()), None, offset_sec)
        if som:
            return som
        meilleur = None
        for lam in traces:
            s = sommet_uv(traces[lam], None, offset_sec)
            if s and (meilleur is None or s[1] > meilleur[1]):
                meilleur = s
        return meilleur

    def abs_at(serie, t):
        serie_n = _normaliser_temps(serie)
        if t < serie_n[0][0] or t > serie_n[-1][0]:
            return -1.0
        j = next(i for i in range(1, len(serie_n))
                 if serie_n[i][0] >= t)
        (t1, a1), (t2, a2) = serie_n[j - 1], serie_n[j]
        return (a1 + (a2 - a1) * (t - t1) / (t2 - t1)
                if t2 != t1 else a1)

    lam = max(traces, key=lambda l: abs_at(traces[l], RT_proche))
    return sommet_uv(traces[lam], RT_proche, offset_sec)


def pics_uv_chrom(traces, offset_sec=None, zone_reeq=None):
    """MULTI-LAMBDA UNION: UV peaks are detected on ALL the
    chromatogram's traces (auto reference, other lambdas, sum
    trace of the .u2 cube), not only the reference
    wavelength. A standard invisible or crushed on the reference
    wavelength (myricetin RB8 case: major UV peak of a FOREIGN
    compound, the standard does not reach 5 % of the reference's
    max) still gets ITS MS reading window if
    its peak passes the threshold on another wavelength. Detection PER
    trace (UV_SEUIL_REL threshold of the trace's own max, cap
    12 per trace), merging of co-eluted peaks within +/- UV_PICS_FUSION_MIN
    (same compound seen at several lambdas, max height kept),
    cap UV_PICS_MAX peaks in total.
    THRESHOLD ON THE USEFUL ZONE: the solvent front
    (< SEUIL_SOLVANT_MIN) and the gradient re-equilibration
    zone (zone_reeq when known) are UV-only artefacts:
    their peaks must not crush the detection threshold.
    A compound far smaller than the front (GC7 29028 case:
    UV dominated by the front at 1.5 min) stayed
    UNDER 5 % of the max on every wavelength -> no window ->
    full re-read. Each trace's threshold is now
    the max of the USEFUL zone; system peaks are still
    detected then removed by the existing logic."""
    if not traces:
        return []
    if offset_sec is None:
        offset_sec = UV_OFFSET_SEC
    off = offset_sec / 60.0
    maxima = []
    sauves = set()
    ratio_max = 1.0
    for _lam, pts in traces.items():
        serie = _normaliser_temps(pts)
        if len(serie) < 5:
            continue
        loc = [(serie[i][0], serie[i][1])
               for i in range(1, len(serie) - 1)
               if serie[i][1] >= serie[i - 1][1]
               and serie[i][1] >= serie[i + 1][1]
               and serie[i][1] > 0.0]
        if not loc:
            continue
        h_glob = max(h for _, h in loc)
        h_utile = max((h for t, h in loc
                      if not pic_uv_systeme(t + off, zone_reeq)),
                      default=h_glob)
        seuil = UV_SEUIL_REL * h_utile
        loc = [(t, h) for t, h in loc if h >= seuil]
        for t, h in loc:
            if h < UV_SEUIL_REL * h_glob:
                sauves.add(round(t, 2))
        ratio_max = max(ratio_max, h_glob / max(h_utile, 1e-12))
        loc.sort(key=lambda x: -x[1])
        maxima.extend(loc[:12])
    if sauves:
        print('  UV detection: %d peak(s) saved by the USEFUL-zone'
              ' threshold (a system peak up to %.0f times taller'
              ' would have crushed them under %d%% of its max)'
              % (len(sauves), ratio_max,
                 int(round(100 * UV_SEUIL_REL))))
        dire('  ! seuil UV calculé sur la zone UTILE : %d pic(s) de'
             ' composé sauvé(s) (un pic système %.0f fois plus'
             ' intense les écrasait sous le seuil)'
             % (len(sauves), ratio_max))
    if not maxima:
        return []
    maxima.sort()
    fusionnes = []
    for t, h in maxima:
        if (fusionnes
                and abs(t - fusionnes[-1][0])
                <= UV_PICS_FUSION_MIN):
            if h > fusionnes[-1][1]:
                fusionnes[-1] = (t, h)
        else:
            fusionnes.append((t, h))
    fusionnes.sort(key=lambda x: -x[1])
    fusionnes = fusionnes[:UV_PICS_MAX]
    fusionnes.sort()
    if offset_sec is None:
        offset_sec = UV_OFFSET_SEC
    return [(t + offset_sec / 60.0, h) for t, h in fusionnes]


def xic_sature(xic):
    intensites = sorted((it for _, it, _ in xic), reverse=True)
    if len(intensites) < MS_SAT_PLATEAU:
        return False
    tops = intensites[:MS_SAT_PLATEAU]
    if tops[0] <= 0:
        return False
    return (tops[0] - tops[-1]) / tops[0] < MS_SAT_TOLERANCE


def purete_uv(traces, t_sommet_min, fenetre=0.5):
    if len(traces) < 2:
        return None
    lams = None
    if PURETE_LAMBDAS:
        lams = []
        for p in PURETE_LAMBDAS:
            proches = [k for k in traces if abs(k - p) <= DAD_TOL_NM]
            if proches:
                lams.append(min(proches, key=lambda k: abs(k - p)))
        lams = lams[:2]
        if len(lams) < 2:
            lams = None
    if lams is None:
        lams = sorted(traces,
                      key=lambda l: max(a for _, a in traces[l]),
                      reverse=True)[:2]
    series = [_normaliser_temps(traces[l]) for l in lams]
    prin = series[0]
    pres = [(t, a) for t, a in prin
            if abs(t - t_sommet_min) <= fenetre]
    if len(pres) < 5:
        return None
    apex = max(a for _, a in pres)
    fenetre_pts = [(t, a) for t, a in pres
                   if 0.1 * apex <= a <= 0.9 * apex]
    if len(fenetre_pts) < 5:
        return None
    s2 = series[1]
    ratios = []
    for t, a1 in fenetre_pts:
        if a1 <= 0 or t < s2[0][0] or t > s2[-1][0]:
            continue
        j = next(i for i in range(1, len(s2)) if s2[i][0] >= t)
        (t1, b1), (t2, b2) = s2[j - 1], s2[j]
        a2 = (b1 + (b2 - b1) * (t - t1) / (t2 - t1)
              if t2 != t1 else b1)
        if a2 > 0:
            ratios.append(a1 / a2)
    if len(ratios) < 5:
        return None
    moy = sum(ratios) / len(ratios)
    var = sum((r - moy) ** 2 for r in ratios) / len(ratios)
    return math.sqrt(var) / moy * 100.0


def purete_uv_pct(rsd):
    if rsd is None:
        return None
    return max(0.0, 100.0 - rsd)


def corriger_traces_uv(traces, t_sommet_min, fenetre=0.5):
    """defect of the real 2018 DAD: channels with an INVERTED GAIN
    GO DOWN at the peak apex (a negative absorbance at an
    apex is physically impossible - cf. spectre_uv_cube_u2,
    the SAME correction applied here to TRACES). For each wavelength:
    baseline = MEDIAN of the trace; if the AVERAGE deviation in
    the peak window (+/- window min) is NEGATIVE, the trace is
    FLIPPED (v -> base + |v - base|). Purity is then
    computed on usable traces - previously, the compound's
    rows were left with an EMPTY purity (catechin real case:
    20 rows, lambda max 270/249 in the inverted zone
    240-373 nm -> fewer than 5 valid points -> silent cell).
    Returns (corrected traces, number of flipped traces)."""
    if not traces:
        return traces, 0
    corrigees, n_inv = {}, 0
    for lam, tr in traces.items():
        serie = _normaliser_temps(tr)
        if len(serie) < 10:
            corrigees[lam] = tr
            continue
        vals = sorted(a for _, a in serie)
        base = vals[len(vals) // 2]
        pres = [a for t, a in serie
                if abs(t - t_sommet_min) <= fenetre]
        if not pres or sum(pres) / len(pres) >= base:
            corrigees[lam] = tr
            continue
        n_inv += 1
        corrigees[lam] = [(t, base + abs(a - base))
                          for t, a in serie]
    return corrigees, n_inv


def trouver_sqlite_dad(base_mzxml):
    if not DOSSIER_DAD or not os.path.isdir(DOSSIER_DAD):
        return None
    cible = (base_mzxml + ".d").lower()
    for dirpath, dirnames, _ in os.walk(DOSSIER_DAD):
        if os.path.relpath(dirpath, DOSSIER_DAD).count(os.sep) \
                > DAD_PROFONDEUR:
            dirnames[:] = []
            continue
        if os.path.basename(dirpath).lower() == cible:
            f = os.path.join(dirpath, "chromatography-data.sqlite")
            if os.path.isfile(f):
                return f
            dirnames[:] = []
    return None


def ouvrir_cube_dad(fichier_sqlite):
    try:
        con = sqlite3.connect("file:%s?mode=ro" % fichier_sqlite,
                              uri=True)
        sid, _desc, xaxis = con.execute(
            "SELECT Id, Description, XAxis FROM SpectrumSources"
        ).fetchone()
        lambdas = list(struct.unpack("<%dd" % (len(xaxis) // 8), xaxis))
        if not lambdas:
            con.close()
            return None
        return con, sid, lambdas
    except Exception as e:
        print('  ! unreadable DAD cube (%s): %s'
              % (os.path.basename(fichier_sqlite), e))
        return None


def lambdas_dad_demandees(lambdas_cube=None):
    demandees = list(DAD_LAMBDAS)
    if UV_CHROM_AUTO and lambdas_cube:
        bornes = [l for l in lambdas_cube
                  if UV_CHROM_AUTO_MIN_NM <= l <= UV_CHROM_AUTO_MAX_NM]
        if UV_CHROM_AUTO_PAS and UV_CHROM_AUTO_PAS > 1 and bornes:
            bornes = bornes[::UV_CHROM_AUTO_PAS]
        for l in bornes:
            if l not in demandees:
                demandees.append(l)
    for l in (([UV_CHROM_LAMBDA] if UV_CHROM_LAMBDA else [])
              + list(PURETE_LAMBDAS)):
        if l not in demandees:
            demandees.append(l)
    return demandees


def extraire_traces_dad(con, sid, lambdas_cube, lam_demandees):
    idx = {}
    for l in lam_demandees:
        if not (lambdas_cube[0] - DAD_TOL_NM
                <= l <= lambdas_cube[-1] + DAD_TOL_NM):
            continue
        i = min(range(len(lambdas_cube)),
                key=lambda k: abs(lambdas_cube[k] - l))
        if abs(lambdas_cube[i] - l) <= DAD_TOL_NM:
            idx[l] = i
    if not idx:
        return {}
    traces = {l: [] for l in idx}
    for t, blob in con.execute(
            "SELECT Time, Intensities FROM Spectra "
            "WHERE Source=? ORDER BY Time", (sid,)):
        n = len(blob) // 4
        for l, i in idx.items():
            if i < n:
                traces[l].append(
                    (t, struct.unpack_from("<f", blob, i * 4)[0]))
    return {l: tr for l, tr in traces.items() if len(tr) >= 10}


def charger_uv_fichier(fpath):
    global UV_SRC_HYSTAR
    UV_SRC_HYSTAR = None      # 1 file = 1 .u2 cube (no inheritance)
    traces_uv, offset_uv = trouver_chrom_uv(
        os.path.splitext(os.path.basename(fpath))[0])
    cube = None
    # 2026-11-23cc: the DAD cube of a native .d is now opened
    # ALWAYS - even when UV chrom traces exist: a sparse
    # single-wavelength trace set (210/254/280/310/360 nm...)
    # masked the full spectrum and the lambda_max fell to one
    # flat band ("218"/"220") - when the cube opens, its FULL
    # trace set replaces the sparse chrom traces (purity and
    # reference chromatogram are then computed on the cube's own
    # traces, same time unit as the Spectra table).
    f_sql = None
    if os.path.isdir(fpath) and fpath.lower().endswith(".d"):
        f_cand = os.path.join(fpath, "chromatography-data.sqlite")
        if os.path.isfile(f_cand):
            f_sql = f_cand
    if f_sql is None and not traces_uv:
        f_sql = trouver_sqlite_dad(
            os.path.splitext(os.path.basename(fpath))[0])
    if f_sql:
        ouvert = ouvrir_cube_dad(f_sql)
        if ouvert:
            con_dad, sid_dad, lams_dad = ouvert
            tr_dad = extraire_traces_dad(con_dad, sid_dad, lams_dad,
                                         lambdas_dad_demandees(lams_dad))
            if tr_dad:
                traces_uv = tr_dad
                offset_uv = UV_OFFSET_SEC
                cube = (con_dad, sid_dad, lams_dad)
                print('  DAD cube (%s): %d trace(s) @ %s nm'
                      % (os.path.basename(os.path.dirname(f_sql)),
                         len(tr_dad),
                         "/".join("%.0f" % l for l in tr_dad)))
            else:
                con_dad.close()
    if not traces_uv:
        hs = charger_uv_hystar(fpath)
        if hs:
            traces_uv, offset_uv = hs
    return traces_uv, offset_uv, cube


def spectre_uv_dad(con, sid, lambdas_cube, trace_ref, t_sommet_min,
                   offset_sec):
    if not trace_ref or len(lambdas_cube) < 10:
        return None
    serie = sorted(trace_ref)
    echelle_s = max(t for t, _ in serie) > 200
    t_but = t_sommet_min * (60.0 if echelle_s else 1.0) - offset_sec
    # cc2: LOCAL apex of the reference trace within +/-
    # FENETRE_ANCRAGE_DAD_S of the expected time; the half-height is
    # computed on THIS peak - before, "apex" was the GLOBAL maximum
    # of the trace and "half" its half: a dominant baseline event
    # (solvent front) stretched the window anywhere over the run and
    # the averaged spectra were the flat "218" mobile phase
    cible = [k for k, (t, a) in enumerate(serie)
             if abs(t - t_but) <= FENETRE_ANCRAGE_DAD_SEC and a > 0]
    if not cible:
        return None
    # 2026-11-24a: the anchor is the point of MAX PROMINENCE in the
    # window (value minus the 10th percentile of the window = its
    # local baseline). The cc2 LOCAL MAX failed on the NEG
    # acquisitions: on the ~218 nm reference trace the gradient
    # baseline RISES across the window, so a baseline bump at the
    # window edge overtopped the compound apex (a bump sitting on a
    # LOWER baseline) -> the half-height walk tightened around pure
    # baseline -> flat "218/219" spectra (Rutin NEG, 5041, 578...)
    # while the POS acquisitions, with a dominant compound apex,
    # were correct
    vals_c = sorted(serie[k][1] for k in cible)
    base_f = vals_c[int(round(0.1 * (len(vals_c) - 1)))]
    i_apex = max(cible, key=lambda k: serie[k][1] - base_f)
    if abs(serie[i_apex][0] - t_but) > 3.0:
        print('  ! DAD cube: compound UV apex re-anchored %.1f %s'
              ' from the expected time (max prominence in the'
              ' reference-trace window, 2026-11-24a)'
              % (abs(serie[i_apex][0] - t_but),
                 's' if echelle_s else 'min'))
    # cc2 addendum: the UV->MS offset ACTUALLY MEASURED on this
    # acquisition (RT_ms minus local DAD apex time) is exported to
    # the caller -> diagnostic -> master note: the applied constant
    # is 6 s, the offsets observed on the 23/11 lot reach 24 s (29029:
    # DAD apex 6.925 min, MS RT 7.33 min)
    _off_mesure = (t_but + offset_sec
                   - serie[i_apex][0]) * (1.0 if echelle_s else 60.0)
    globals()['_DAD_ANCRAGE_DIAG'] = {
        "offset_uv_ms_s": round(_off_mesure, 1)}
    apex = serie[i_apex][1]
    if apex - base_f <= 1e-9:
        # 2026-11-24a: NO prominence at all in the window (flat
        # baseline: no detectable compound bump) -> honest refusal:
        # no lambda_max stored for this acquisition rather than a
        # baseline "218"
        return None
    # 2026-11-24a: half-height of the PROMINENCE (baseline +
    # 0.5 x (apex - baseline)): half of the raw apex would cut
    # into the raised mobile-phase baseline and widen the average
    # window back into it
    half = base_f + 0.5 * (apex - base_f)
    lo = i_apex
    while lo > 0 and serie[lo][1] >= half:
        lo -= 1
    hi = i_apex
    while hi < len(serie) - 1 and serie[hi][1] >= half:
        hi += 1
    t1, t2 = serie[lo][0], serie[hi][0]
    # pathological window cap: never average more than 2 min of
    # cube around the expected time
    t_min = t_but - (120.0 if echelle_s else 2.0)
    t_max = t_but + (120.0 if echelle_s else 2.0)
    t1, t2 = max(t1, t_min), min(t2, t_max)
    if t2 - t1 < 1e-9:
        t1 = t2 = serie[i_apex][0]
    n_lam = len(lambdas_cube)
    rows = con.execute(
        "SELECT Time, Intensities FROM Spectra WHERE Source=? "
        "AND Time BETWEEN ? AND ? ORDER BY Time", (sid, t1, t2)).fetchall()
    if not rows:
        return None
    tot = None
    n = 0
    for _t, blob in rows:
        m = len(blob) // 4
        if m != n_lam:
            continue
        vals = struct.unpack("<%df" % m, blob)
        if tot is None:
            tot = list(vals)
        else:
            tot = [x + y for x, y in zip(tot, vals)]
        n += 1
    if not n:
        return None
    return [(lambdas_cube[k], tot[k] / n) for k in range(n_lam)]


def spectre_uv_chrom(traces_uv, t_apex_min, offset_sec):
    if not traces_uv or t_apex_min is None:
        return None
    series = {}
    for lam, pts in traces_uv.items():
        if lam <= 0 or len(pts) < 5:
            continue
        series[lam] = _normaliser_temps(pts)
    if len(series) < 2:
        return None
    t_uv_apex = t_apex_min - (offset_sec or 0.0) / 60.0
    val_apex = {}
    for lam, serie in series.items():
        i = min(range(len(serie)),
                key=lambda k: abs(serie[k][0] - t_uv_apex))
        val_apex[lam] = serie[i][1]
    lam_ref = max(val_apex, key=lambda l: val_apex[l])
    if val_apex[lam_ref] <= 0:
        return None
    serie_ref = series[lam_ref]
    i_apex = min(range(len(serie_ref)),
                 key=lambda k: abs(serie_ref[k][0] - t_uv_apex))
    half = val_apex[lam_ref] / 2.0
    lo = i_apex
    while lo > 0 and serie_ref[lo][1] >= half \
            and serie_ref[lo][0] >= t_uv_apex - 0.5:
        lo -= 1
    hi = i_apex
    while hi < len(serie_ref) - 1 and serie_ref[hi][1] >= half \
            and serie_ref[hi][0] <= t_uv_apex + 0.5:
        hi += 1
    t1, t2 = serie_ref[lo][0], serie_ref[hi][0]
    if t2 - t1 < 1e-9:
        t1 = t2 = t_uv_apex
    spectre = []
    for lam in sorted(series):
        serie = series[lam]
        fen = [a for t, a in serie if t1 <= t <= t2]
        if fen:
            spectre.append((lam, sum(fen) / len(fen)))
        else:
            pt = min(serie, key=lambda p: abs(p[0] - t_uv_apex))
            spectre.append((lam, pt[1]))
    return spectre


# ------------- lecteurs UV natifs HyStar (.unt / .u2) -------------
# Bruker/Dionex HyStar formats (magic #BFALCCHROM#), reverse-engineered
# on 26/10/2026 on the real myricetin exports then validated
# byte for byte: the .unt carries chromatograms at CALIBRATED
# wavelengths (260/340 nm...); the .u2 carries the full DAD CUBE
# (all channels, one record per scan). The .unt and
# the .u2 of the same run SHARE the same time scale WITHOUT
# offset (myricetin peak at 9.5833 / 9.5825 min on both).
MAGIC_HYSTAR = b"#BFALCCHROM#"


def _date_hystar(data, limite=65536):
    """Acquisition date (" AAAAMMJJhhmmss "): first run of
    14 ASCII digits in the file header, else None."""
    for m in re.finditer(rb"[0-9]{14}", data[:limite]):
        if (m.start() == 0 or not data[m.start() - 1:m.start()]
                .isdigit()) and (m.end() >= len(data)
                                 or not data[m.end():m.end() + 1]
                                 .isdigit()):
            return m.group().decode("ascii")
    return None


def _trailer_hystar_ok(data, t):
    """True if a HyStar table trailer sits at offset t:
    double 1.0 at +24 and double -1.0 at +32 (the float count of
    the previous table, uint32, is read at +20 by the caller)."""
    if t < 0 or t + 40 > len(data):
        return False
    return (data[t + 24:t + 32] == struct.pack("<d", 1.0)
            and data[t + 32:t + 40] == struct.pack("<d", -1.0))


def _nom_trace_uv_plausible(s):
    """True if s looks like a HyStar trace name: a
    wavelength (" 260.000000 ") or TIC/EIC/BPC/SIM."""
    if "," in s and any(m in s for m in ("TIC", "EIC", "BPC", "SIM")):
        return True
    chiffres = s.replace(".", "").replace(",", "")
    if not (chiffres.isdigit() and len(s) >= 5):
        return False
    tete = s.split(".")[0].split(",")[0]
    return 1 <= len(tete) <= 3


def _lambda_du_nom(nom):
    """Wavelength (float) if the trace name is one
    (e.g. " 260.000000 "), else None."""
    try:
        v = float(nom.split(",")[0])
    except ValueError:
        return None
    return v if 190.0 <= v <= 800.0 else None


def _axe_temps_uv(x):
    """True if x looks like a time axis in minutes: at least
    97 % of non-decreasing points, span > 1 min."""
    if len(x) < 3:
        return False
    nb_ok = sum(1 for i in range(1, len(x)) if x[i] >= x[i - 1])
    return (nb_ok >= 0.97 * (len(x) - 1)
            and x[-1] - x[0] > 1.0 and x[-1] > 0.0)


def lire_traces_unt(fichier):
    """Reads the UV traces of a HyStar .unt chromatogram.
    Returns (date, {lambda: [(t_min, value)...]}): only
    traces bearing a wavelength name are kept (TIC,
    EIC, ... channels ignored). Robust reading: walks BACKWARDS
    from the end of file - the trailers give EXACT counts,
    the sizes announced in the header are sometimes wrong.
    Structure: magic; metadata zone (date = 14 digits;
    descriptors: plausible name + linked double != 0 at
    name_off-24); then pairs of float32 LE arrays [x axis]
    [y values], each array followed by a 40-byte trailer
    ([+20] uint32 N of the previous table, [+24] double 1.0,
    [+32] double -1.0)."""
    with open(fichier, "rb") as f:
        data = f.read()
    if len(data) < 52 or data[:12] != MAGIC_HYSTAR:
        raise RuntimeError("%s : not a HyStar file (#BFALCCHROM#)"
                           % os.path.basename(fichier))
    n = len(data)
    tableaux = []
    t = n - 40
    while _trailer_hystar_ok(data, t):
        nb = struct.unpack_from("<I", data, t + 20)[0]
        if nb == 0 or t - 4 * nb < 0:
            break
        tableaux.append((t - 4 * nb, nb))
        t = t - 4 * nb - 40
    tableaux.reverse()
    if not tableaux:
        raise RuntimeError("%s : no point table found"
                           % os.path.basename(fichier))
    debut_tableaux = tableaux[0][0]
    declares = []
    k = 0
    while k < debut_tableaux:
        if 0x20 <= data[k] < 0x7f:
            j = k
            while j < debut_tableaux and 0x20 <= data[j] < 0x7f:
                j += 1
            s = data[k:j].decode("ascii", "replace")
            if 3 <= len(s) <= 64 and _nom_trace_uv_plausible(s):
                lie = (struct.unpack_from("<d", data, k - 24)[0] != 0.0
                       if k >= 24 else False)
                declares.append((s, lie))
            k = j
        else:
            k += 1
    lies = [s for (s, lie) in declares if lie]
    paires = []
    k = 0
    while k + 1 < len(tableaux):
        (ox, nx), (oy, ny) = tableaux[k], tableaux[k + 1]
        if nx == ny:
            paires.append((ox, oy, nx))
            k += 2
        else:
            k += 1
    traces = {}
    for idx, (ox, oy, nb) in enumerate(paires):
        x = struct.unpack_from("<%df" % nb, data, ox)
        y = struct.unpack_from("<%df" % nb, data, oy)
        if nb > 2 and x[0] > x[1]:   # residu d'horloge en x[0]
            x, y = x[1:], y[1:]
        if not _axe_temps_uv(x):
            continue
        nom = lies[idx] if idx < len(lies) else ""
        lam = _lambda_du_nom(nom)
        if lam is None:
            continue
        pts = [(x[i], float(y[i])) for i in range(len(x))]
        if len(pts) >= 10:
            traces[round(lam, 1)] = pts
    return _date_hystar(data), traces


def _verif_cube_u2(data, off, n_test=6):
    """Checks that a .u2 cube record starts at off:
    [u32 t_ms][u16 sz][u32 aux][int16 data], periodic (same
    sz, times in ms) over n_test records. GUARDS against
    false positives (header pointer tables, flat cube
    channels): the TIME STEP must be short (1 to 10000
    ms: a DAD scan), QUASI-UNIFORM (deviation of differences <=
    4 ms, firmware jitter) and start at t_ms ~ 0 (<= 2 steps).
    Returns (period, n_values) or None."""
    if off < 0 or off + 6 > len(data):
        return None
    sz = struct.unpack_from("<H", data, off + 4)[0]
    if sz < 8 or sz % 2 or off + 6 + sz > len(data):
        return None
    period = 4 + sz     # enregistrement = [u32 t_ms] + sz octets
    if off + n_test * period > len(data):
        return None
    ts = []
    for r in range(n_test):
        t_ms = struct.unpack_from("<I", data, off + r * period)[0]
        sz_r = struct.unpack_from("<H", data,
                                  off + r * period + 4)[0]
        if sz_r != sz:
            return None
        ts.append(t_ms)
    diffs = [ts[i + 1] - ts[i] for i in range(n_test - 1)]
    if (min(diffs) < 1 or max(diffs) > 10000
            or max(diffs) - min(diffs) > 4
            or ts[0] > 2 * max(diffs) + 2):
        return None
    return period, (sz - 6) // 2


def _chercher_cube_u2(data):
    """Finds the structure of the DAD cube records in
    data (cf. lire_cube_u2): returns (offset, period,
    n_values) or None. Same guards as the full reader."""
    n = len(data)
    for m in re.finditer(rb"\x00{4}", data[12:]):
        off = 12 + m.start()
        if data[off + 4:off + 6] == b"\x00\x00":
            continue
        v = _verif_cube_u2(data, off)
        if v:
            return (off,) + v
    for off in range(12, min(n, 262144), 2):
        v = _verif_cube_u2(data, off)
        if v:
            return (off,) + v
    return None


def lire_cube_u2(fichier):
    """Reads the DAD cube of a HyStar .u2 file: one record
    per scan [u32 t_ms][u16 sz][u32 aux][int16 values]. On real
    data the values are stored as DOUBLE PAIRS
    (v, v) -> the useful value is the 1st member of each pair
    (guard: if fewer than 80 % of equal pairs, everything is kept).
    LAMBDA SCALE VALIDATED on 26/10/2026 evening (see
    _lambda0_cube_u2): channel k (deduplicated pairs) = 190 + k nm,
    real 190-380 nm (the header's 210-400 table is the method's
    THEORETICAL range, NOT the channels'; the old chromatographic-
    correlation " calibration " was WRONG).
    This function only returns the SUM (used for the
    " UV-first " detection); the full SPECTRUM is extracted by
    spectre_uv_cube_u2. Returns (date, sum
    [(t_min, channel_sum)...], n_scans, n_channels, dedup)."""
    with open(fichier, "rb") as f:
        data = f.read()
    if len(data) < 12 + 5 * 16 or data[:12] != MAGIC_HYSTAR:
        raise RuntimeError("%s : not a HyStar file (#BFALCCHROM#)"
                           % os.path.basename(fichier))
    n = len(data)
    trouve = _chercher_cube_u2(data)
    if not trouve:
        raise RuntimeError("%s : no DAD record structure found"
                           % os.path.basename(fichier))
    off, period, nv = trouve
    nb_scans = (n - off) // period
    paires_eg = paires_tot = 0
    for r in range(min(nb_scans, 20)):
        o = off + r * period + 10
        vals = struct.unpack_from("<%dh" % nv, data, o)
        for i in range(0, nv - 1, 2):
            paires_tot += 1
            if vals[i] == vals[i + 1]:
                paires_eg += 1
    dedouble = (paires_tot > 0
                and paires_eg >= 0.8 * paires_tot)
    serie = []
    for r in range(nb_scans):
        o = off + r * period
        t_ms = struct.unpack_from("<I", data, o)[0]
        vals = struct.unpack_from("<%dh" % nv, data, o + 10)
        if dedouble:
            vals = vals[::2]
        serie.append((t_ms / 60000.0, float(sum(vals))))
    return (_date_hystar(data), serie, nb_scans,
            (nv // 2 if dedouble else nv), dedouble)


# Path of the .u2 cube companion to the file BEING analysed (None
# if none): set by charger_uv_hystar, used to extract the
# FULL UV SPECTRUM at the apex of each detected compound
# (spectre_uv_cube_u2) - the .unt (2 wavelengths only) stays
# authoritative for the chromatograms, but the .u2 carries the
# complete SPECTRUM: it is what fills uv_lambda_max (multiple
# bands) and the UV mgf.
UV_SRC_HYSTAR = None

_U2_BRUT = [None]   # single-file cache: path of the cube in memory

_U2_SPECTRE_DIAG = {}
                            # diagnostic of the LAST cube spectrum
                            # (.u2, spectre_uv_cube_u2): FLIPPED channels
                            # (inverted gain, sign corrected)
                            # and UNSTABLE ones (excluded from the spectrum) -
                            # (low lambda, high lambda, n) or None;
                            # feeds the journal and the master's note


def _lire_cube_brut(chemin):
    """Reading + structure detection of a .u2 cube, with a single-file
    cache: the spectrum of each compound of the same run
    re-reads the same cube (2 adducts = 2 reads otherwise). Returns
    (data, offset, period, n_values) or (None,)*4."""
    if _U2_BRUT[0] == chemin:
        return tuple(_U2_BRUT[1:5])
    try:
        with open(chemin, "rb") as f:
            data = f.read()
    except OSError:
        return None, None, None, None
    if data[:12] != MAGIC_HYSTAR:
        return None, None, None, None
    trouve = _chercher_cube_u2(data)
    if not trouve:
        return None, None, None, None
    off, period, nv = trouve
    _U2_BRUT[:] = [chemin, data, off, period, nv]
    return data, off, period, nv


def _lambda0_cube_u2(data):
    """REAL wavelength of the 1st channel of a .u2 cube.
    CALIBRATION VALIDATED on 26/10/2026 evening on the real myricetin
    run (Dionex DAD, displayed method 210-400 nm): the
    header's float32 table (210.0 ... 400.0, 1 nm step) is the
    method's THEORETICAL range, but the 190 channel pairs
    REALLY cover 190-380 nm. Proof by the physics of the
    run: the SOLVENT peak's spectrum (MeOH/water/formic acid)
    peaks around 205-208 nm and drops to zero around 236 nm - a
    cutoff at 256 nm as the table would want is IMPOSSIBLE -
    and the 2 bands of the myricetin spectrum land at 255 and
    374 nm (literature: 256 and 375 nm). The old calibration
    by cube-vs-.unt chromatographic correlation was a WRONG
    track: two traces of the same peak always correlate,
    whatever their wavelength. Recognised header (f64):
    +40 = 210.0 and +48 = 400.0 -> lambda channels = 190 + k. Unknown
    header -> fallback on the header's nominal range (the
    lambda_max must then be VALIDATED on a spectrum)."""
    deb = fin = None
    if len(data) >= 56:
        try:
            deb, fin = struct.unpack_from("<dd", data, 40)
        except struct.error:
            deb = fin = None
    if deb == 210.0 and fin == 400.0:
        return 190.0
    print('  ! .u2 header range %s-%s nm: unknown -> NOMINAL lambda'
          ' grid used (validate lambda_max on a spectrum)'
          % (deb if deb is not None else '?',
             fin if fin is not None else '?'))
    return deb if deb else 210.0


def _plage_diag(canaux, lam0, pas_lam):
    """Summary of a list of cube channels for diagnosis:
    (low_lambda, high_lambda, n_channels) or None if empty.
    Gaps between channels are not expanded - the master's
    note stays short, the detail lives in the journal."""
    if not canaux:
        return None
    ks = sorted(canaux)
    return (lam0 + ks[0] * pas_lam,
            lam0 + ks[-1] * pas_lam, len(ks))


def spectre_uv_cube_u2(chemin, t_min_cible, offset_sec):
    """FULL UV SPECTRUM of a HyStar .u2 cube at the compound's time
    (t_min_cible - UV offset): average of the 9 scans around the
    closest scan (DAD noise ~ +/-100 per channel), channels
    deduplicated into pairs (1 nm) or raw (0.5 nm), MEDIAN filter
    (7) + AVERAGE (3) - DAD noise removed without shifting the
    bands -, SOLVENT zone EXCLUDED (lambda < UV_LAMBDA_SOLVANT
    MIN = 240 nm), real wavelengths via _lambda0_cube_u2
    (190 + k). INVERTED-GAIN channels FLIPPED + UNSTABLE channels
    EXCLUDED (real 2018 DAD defect, cf.
    UV_CUBE_FIABILITE_SEUIL and _U2_SPECTRE_DIAG). Returns
    [(lambda, absorbance)...] (increasing lambda) or None.
    This answers the anti-isomer identification
    requirement: the full spectrum (not only
    lambda_max) enters the bank."""
    _U2_SPECTRE_DIAG.clear()
    data, off, period, nv = _lire_cube_brut(chemin)
    if data is None:
        return None
    nb_scans = (len(data) - off) // period
    if nb_scans < 10:
        return None
    # dedup: same guards as lire_cube_u2
    paires_eg = paires_tot = 0
    for r in range(min(nb_scans, 20)):
        o = off + r * period + 10
        vals = struct.unpack_from("<%dh" % nv, data, o)
        for i in range(0, nv - 1, 2):
            paires_tot += 1
            if vals[i] == vals[i + 1]:
                paires_eg += 1
    dedouble = (paires_tot > 0
                and paires_eg >= 0.8 * paires_tot)
    n_can = (nv // 2 if dedouble else nv)
    lam0 = _lambda0_cube_u2(data)
    # scan closest to the target time (cube's own time scale)
    t_cible_ms = (t_min_cible - (offset_sec or 0.0) / 60.0) * 60000.0
    i_best, d_best = 0, None
    for r in range(nb_scans):
        t_ms = struct.unpack_from("<I", data, off + r * period)[0]
        d = abs(t_ms - t_cible_ms)
        if d_best is None or d < d_best:
            i_best, d_best = r, d
    # average of the 9 scans around the chosen scan
    lo = max(0, i_best - 4)
    hi = min(nb_scans - 1, i_best + 4)
    acc = [0] * n_can
    n_moy = 0
    for r in range(lo, hi + 1):
        vals = struct.unpack_from("<%dh" % nv,
                                  data, off + r * period + 10)
        if dedouble:
            vals = vals[::2]
        for k in range(n_can):
            acc[k] += vals[k]
        n_moy += 1
    spec = [a / n_moy for a in acc]
    pas_lam = 1.0 if dedouble else 0.5
    # REAL 2018 DAD DEFECT (discovered 27/10/2026 on the myricetin
    # cube, proven by the calibrated .unt: unt 340 nm =
    # -0.79 x cube channel 340 nm, r = -0.999, amplitude preserved
    # within 2 %): channels in the middle of the spectrum have a
    # PER-CHANNEL gain inverted (267-345 nm: they GO DOWN when the
    # compound elutes - a negative absorbance at a peak's
    # apex is physically impossible) or erratic (343-364 nm:
    # they follow the peak in time but their amplitude jumps
    # from channel to channel). CORRECTION: per-channel baseline
    # (median of the run - the peak occupies only a small fraction
    # of the scans), FLIPPED inverted channels (value = baseline
    # + |deviation|), UNSTABLE channels EXCLUDED from the spectrum (a
    # real band is SMOOTH in wavelength: a channel deviating
    # from the median of its kept neighbours by more than
    # UV_CUBE_FIABILITE_SEUIL of the maximum is a failing channel,
    # not a band). The diagnostic goes into _U2_SPECTRE_DIAG.
    pas_scan = max(1, nb_scans // 600)
    echant = []
    for r in range(0, nb_scans, pas_scan):
        vv = struct.unpack_from("<%dh" % nv,
                                data, off + r * period + 10)
        if dedouble:
            vv = vv[::2]
        echant.append(vv)
    base = []
    for k in range(n_can):
        col = sorted(echant[s][k] for s in range(len(echant)))
        base.append(col[len(col) // 2])
    spec2 = [base[k] + abs(spec[k] - base[k])
             for k in range(n_can)]
    k_min = 0
    while (k_min < n_can
           and lam0 + k_min * pas_lam < UV_LAMBDA_SOLVANT_MIN):
        k_min += 1
    fiable = [True] * n_can
    def _mediane(vv):
        vv = sorted(vv)
        m = len(vv) // 2
        return vv[m] if len(vv) % 2 else (vv[m - 1] + vv[m]) / 2.0
    # the instability test runs on ALL channels (the flank
    # of a band continues below 240 nm: truncating the window at the
    # solvent edge would create an ARTIFICIAL jump eating the
    # flank in a cascade) - only channels >= 240 nm get
    # flipped
    for _ in range(4):
        # SNAPSHOT iteration: the deviations of a pass are all
        # measured against the PREVIOUS pass's kept set
        # then applied at once (excluding
        # on the fly de-symmetrised the window and let
        # mutually failing channels survive)
        amax = max([spec2[k] for k in range(n_can) if fiable[k]],
                   default=0.0)
        if amax <= 0.0:
            break
        seuil = UV_CUBE_FIABILITE_SEUIL * amax
        mauvais = []
        for k in range(n_can):
            if not fiable[k]:
                continue
            if k < 3 or k >= n_can - 3:
                # array edge: the neighbour window is
                # one-sided - the median drifts on the
                # flank of a REAL band (false " unstable " in a
                # cascade, the 370 nm band of a healthy cube was losing
                # its 373-379 flank); an edge channel is not
                # testable, it stays in the spectrum as is
                continue
            vois = [spec2[j] for j in range(max(0, k - 3), k)
                    if fiable[j]]
            vois += [spec2[j]
                     for j in range(k + 1, min(n_can, k + 4))
                     if fiable[j]]
            if len(vois) < 2:
                continue
            if abs(spec2[k] - _mediane(vois)) > seuil:
                mauvais.append(k)
        if not mauvais:
            break
        for k in mauvais:
            fiable[k] = False
    # unstable channels -> INTERPOLATED between the kept channels that
    # bracket them: a HOLEY spectrum makes spurious maxima
    # at the edge of each excluded zone (the healthy
    # neighbour becomes a " summit "), and a linear interpolation can
    # NEVER exceed its anchors -> a lambda_max can no
    # longer land in a failing zone; a hole at the
    # SPECTRUM EDGE (no anchor on one side) stays excluded.
    interp = [False] * n_can
    remplis = list(spec2)
    k = 0
    while k < n_can:
        if fiable[k]:
            k += 1
            continue
        k0 = k
        while k < n_can and not fiable[k]:
            k += 1
        g, k1 = k0 - 1, k
        if g >= 0 and k1 < n_can:
            v0, v1 = spec2[g], spec2[k1]
            for j in range(k0, k1):
                remplis[j] = (v0 + (v1 - v0) * (j - g)
                              / (k1 - g))
                interp[j] = True
    valides = [fiable[k] or interp[k] for k in range(n_can)]
    # DAD noise (it alternates strongly from one channel to the next):
    # MEDIAN filter over 7 channels (removes stray spikes) then
    # AVERAGE over 3 (restores the bands' real summit) - validated
    # on the real myricetin run: bands 254/374 nm, zero
    # spurious maximum (the plain average left noise shoulders at
    # 352-367 nm). Windows on VALID channels only
    # (kept or interpolated): excluded values
    # no longer contaminate their neighbours.
    med = []
    for k in range(n_can):
        fen = [remplis[j]
               for j in range(max(0, k - 3), min(n_can, k + 4))
               if valides[j]]
        med.append(_mediane(fen) if len(fen) >= 3
                   else remplis[k])
    lis = []
    for k in range(n_can):
        fen = [med[j]
               for j in range(max(0, k - 1), min(n_can, k + 2))
               if valides[j]]
        lis.append(sum(fen) / len(fen) if len(fen) >= 2
                   else med[k])
    pts = [(lam0 + k * pas_lam, lis[k]) for k in range(n_can)
           if valides[k] and lam0 + k * pas_lam
           >= UV_LAMBDA_SOLVANT_MIN]
    _U2_SPECTRE_DIAG["retournes"] = _plage_diag(
        [k for k in range(k_min, n_can) if spec[k] < base[k] - 3.0],
        lam0, pas_lam)
    _U2_SPECTRE_DIAG["exclus"] = _plage_diag(
        [k for k in range(k_min, n_can) if not fiable[k]],
        lam0, pas_lam)
    if len(pts) < 5:
        return None
    return pts


def _base_uv_hystar(nom_fichier):
    """Name base of a HyStar export: successive extensions
    " .txt ", " .unt ", " .u2 " stripped (" run.txt.u2 " ->
    " run ")."""
    base = nom_fichier
    while True:
        racine, ext = os.path.splitext(base)
        if ext.lower() in (".txt", ".unt", ".u2") and racine:
            base = racine
        else:
            return base


def trouver_uv_hystar(fpath):
    """Finds the HyStar UV exports companion to the analysed
    file (same name base): INSIDE the .d folder itself
    (HyStar writes the UV there: same-name .unt/.u2, nothing to move -
    inside a .d the .unt/.u2
    stays accepted EVEN IF THE NAME DIFFERS: luteolin real case
    27/10, " Luteolin_481-78-3_...unt " inside " Luteolin_491-70-3_...d "
    - acquisition-time error, .d renamed afterwards), then in
    the file's
    folder, then UV/chrom then UV. A companion .d of the same name is
    also searched (mzXML mode: toto.mzXML + toto.d/). Returns
    [(path, is_u2_cube)] sorted .unt first (calibrated
    wavelengths), .u2 next (cube)."""
    base = _base_uv_hystar(
        os.path.splitext(os.path.basename(fpath))[0]).lower()
    candidats = []
    d = os.path.dirname(os.path.abspath(fpath))
    dossiers, dossiers_d = [], set()
    # HyStar UV INSIDE the analysed .d folder (HyStar acquisitions:
    # HyStar writes the companion .unt/.u2 inside the .d)
    if os.path.isdir(fpath):
        dossiers.append(os.path.abspath(fpath))
        dossiers_d.add(dossiers[0])
    # companion .d with the same name (mzXML mode: toto.mzXML + toto.d/)
    d_comp = os.path.join(d, os.path.splitext(
        os.path.basename(fpath))[0] + ".d")
    if os.path.isdir(d_comp):
        dossiers.append(d_comp)
        dossiers_d.add(d_comp)
    for sous in (d, DOSSIER_UV_CHROM, DOSSIER_UV):
        cible = sous if os.path.isabs(sous) else os.path.join(d, sous)
        if os.path.isdir(cible) and cible not in dossiers:
            dossiers.append(cible)
    for dossier in dossiers:
        # INSIDE a .d folder, the HyStar UV belongs to THE .d's ANALYSIS
        # even if the name does not match (luteolin real case
        # 27/10: " Luteolin_481-78-3_...22481.unt " inside
        # " Luteolin_491-70-3_...22481.d " - acquisition-time
        # error, the .d renamed afterwards) -> the differently-named
        # .unt/.u2 is accepted; NOT the .txt files (LCParms.txt,
        # NuGenesisTemplate.txt also live in the .d).
        # ELSEWHERE, the name must match: a .unt from an
        # OTHER analysis sitting at the same level must never be
        # confused with the analysed file.
        relache = dossier in dossiers_d
        for fn in sorted(os.listdir(dossier)):
            racine, ext = os.path.splitext(fn)
            if ext.lower() not in (".unt", ".u2", ".txt"):
                continue
            if _base_uv_hystar(fn).lower() != base:
                if not relache:
                    continue
                if ext.lower() == ".txt":
                    continue
            est_u2 = ".u2" in fn.lower()
            rang = (2 if est_u2
                    else (0 if ext.lower() == ".unt" else 1))
            candidats.append((rang, os.path.join(dossier, fn), est_u2))
    candidats.sort()
    return [(p, u) for _r, p, u in candidats]


def charger_uv_hystar(fpath):
    """Loads the HyStar native UV companion to the analysed file:
    .unt -> {260.0: pts, ...} (calibrated wavelengths);
    .u2  -> {0: channel sum} (trace WITHOUT a wavelength:
    key 0, the pipeline uses it via " sum of traces "; the
    cube's channels have no reliable lambda scale). The .u2
    cube's path is ALSO stored in UV_SRC_HYSTAR (even if the
    .unt is authoritative for the chromatograms): the FULL UV
    SPECTRUM of each compound will be extracted from the cube (190-380 nm,
    calibration validated on 26/10/2026). Returns
    (traces, offset_sec) or None."""
    global UV_SRC_HYSTAR
    UV_SRC_HYSTAR = None
    candidats = trouver_uv_hystar(fpath)
    # .u2 path known BEFORE looping: the .unt (authoritative)
    # is tested first and would exit before the .u2 has been seen
    chemin_u2 = next((p for p, u in candidats if u), None)
    for chemin, est_u2 in candidats:
        try:
            with open(chemin, "rb") as f:
                if f.read(12) != MAGIC_HYSTAR:
                    continue
            if not est_u2:
                try:
                    _date_hs, traces = lire_traces_unt(chemin)
                    if traces:
                        print('  UV HyStar .unt (%s): %d trace(s) @ %s nm'
                              % (os.path.basename(chemin), len(traces),
                                 "/".join("%.0f" % l
                                          for l in sorted(traces))))
                        UV_SRC_HYSTAR = chemin_u2
                        return traces, UV_OFFSET_SEC
                except (RuntimeError, struct.error, OSError):
                    pass
            date_u2, serie, n_scans, n_can, dedouble = \
                lire_cube_u2(chemin)
            if serie and len(serie) >= 10:
                print('  UV HyStar .u2 (%s): DAD cube %d scan(s) x %d '
                      'channel(s)%s -> UV sum trace (UV-first detection)'
                      % (os.path.basename(chemin), n_scans, n_can,
                         ', doubled pairs' if dedouble else ''))
                UV_SRC_HYSTAR = chemin
                return {0: serie}, UV_OFFSET_SEC
        except (RuntimeError, struct.error, OSError):
            continue
    return None


def pic_uv_cible(pics_uv, RT_ms, t_uv_maj, tolerance_min=None):
    """UV-FIRST: UV peak retained for a target's RT - the DETECTED
    UV peak closest to the MS XIC if it lies within tolerance_min
    (default FENETRE_ANCRAGE_MIN), else the MAJOR peak
    (historical behaviour)."""
    if pics_uv:
        if tolerance_min is None:
            tolerance_min = FENETRE_ANCRAGE_MIN
        if (t_uv_maj is not None
                and abs(RT_ms - t_uv_maj) > MAX_ELOIGNEMENT_MAJ_MIN):
            return t_uv_maj
        proche = min(pics_uv, key=lambda p: abs(p[0] - RT_ms))
        if abs(proche[0] - RT_ms) <= tolerance_min:
            return proche[0]
    return t_uv_maj


MOTIFS_COLONNE = ("C18", "C8", "C12", "Phenyl", "HILIC", "PFP",
                  "HSS", "BEH", "Kinetex", "Acquity", "XBridge",
                  "XSelect", "Zorbax", "Luna", "Hypersil", "SunFire",
                  "Symmetry", "Chromolith", "Acclaim")
MOTIF_DIMENSION_COLONNE = "\\d+\\s*[x%s]\\s*\\d" % chr(215)


def date_acquisition_mzxml(path):
    try:
        with open(path, "rb") as f:
            tete = f.read(65536)
    except OSError:
        return None
    texte = tete.decode("utf-8", "replace")
    m = re.search(r'(?:startTimeStamp|startDate)="(\d{4}-\d{2}-\d{2})',
                  texte)
    return m.group(1) if m else None


def dossier_d_de_fichier(fpath):
    """.d folder of a data file: itself if it IS a .d folder, else
    <base>.d next to the file (native mode). None if absent.
    [2026-12-03b]"""
    if os.path.isdir(fpath):
        return fpath if fpath.lower().endswith(".d") else None
    base = os.path.basename(fpath)
    if base.lower().endswith(".d"):
        cand = fpath
    else:
        cand = os.path.join(os.path.dirname(fpath) or ".",
                            os.path.splitext(base)[0] + ".d")
    return cand if os.path.isdir(cand) else None


def lire_sample_info_d(fpath):
    """SampleInfo.xml of a native Bruker .d [2026-12-03b]: written by
    HyStar AT INJECTION TIME (UTF-8 or UTF-16 depending on the
    otoControl version - same source as d2mz, validated on real
    runs). Returns (date_acq, lc_method_name, ms_method_name),
    empty strings if the file or a field is missing. Real 29041.d:
    CreationDateTime="2026-01-25T11:31:38+01:00" (the TRUE
    injection date, NOT the copy date of the .d) and
    HyStar_LC_Method_Name="240219B_LCMS_Phenomenex_XBC18_BEEMED_
    150-21-17_40_ACN045.m" (the chromatographic method name as
    recorded by HyStar for THIS injection)."""
    dd = dossier_d_de_fichier(fpath)
    if not dd:
        return "", "", ""
    sinfo = os.path.join(dd, "SampleInfo.xml")
    if not os.path.exists(sinfo):
        return "", "", ""
    try:
        with open(sinfo, "rb") as f:
            brut = f.read()
    except OSError:
        return "", "", ""
    texte = None
    for enc in ("utf-8", "utf-16"):
        try:
            texte = brut.decode(enc)
            break
        except (UnicodeDecodeError, ValueError):
            continue
    if texte is None:
        return "", "", ""
    date_acq = ""
    m = re.search(r'CreationDateTime="(\d{4}-\d{2}-\d{2})', texte)
    if m:
        date_acq = m.group(1)
    lc = ""
    m = re.search(r'Name="HyStar_LC_Method_Name"\s+Value="([^"]*)"',
                  texte)
    if m and m.group(1).strip():
        lc = m.group(1).strip()
    if not lc:
        # fallback: the LC method of the <Sample> line
        # (Method="...\my_method.m?HyStar_LC")
        m = re.search(r'\bMethod="([^"]*\.m)\?HyStar_LC"', texte)
        if m:
            lc = re.split(r"[\\/]", m.group(1).strip())[-1]
    ms = ""
    m = re.search(r'Name="HyStar_MS_Method_Name"\s+Value="([^"]*)"',
                  texte)
    if m and m.group(1).strip():
        ms = m.group(1).strip()
    return date_acq, lc, ms


def date_acquisition_fichier(fpath):
    # native Bruker .d [2026-12-03b]: TRUE injection date of
    # SampleInfo.xml (HyStar), fallback mtime of analysis.baf
    # (written DURING the run) - NEVER the copy date of the folder
    dd = dossier_d_de_fichier(fpath)
    if dd:
        date_si, _lc, _ms = lire_sample_info_d(dd)
        if date_si:
            return date_si, "SampleInfo.xml"
        baf = os.path.join(dd, "analysis.baf")
        if os.path.exists(baf):
            try:
                return (time.strftime(
                    "%Y-%m-%d",
                    time.localtime(os.stat(baf).st_mtime)),
                        '.baf date')
            except OSError:
                pass
    if not os.path.isdir(fpath) and fpath.lower().endswith(
            (".mzxml", ".xml", ".mzml")):
        d = date_acquisition_mzxml(fpath)
        if d:
            return d, "startTimeStamp mzXML"
    try:
        st = os.stat(fpath)
    except OSError:
        return "", "n/a"
    return time.strftime("%Y-%m-%d",
                         time.localtime(st.st_mtime)), 'file date'


def dates_acquisition_fichiers(fichiers):
    """Linking by the files' ACQUISITION DATE (day-month-year),
    NOT by the script's version nor the moment it ran:
    Acquisition date of the run's
    files - read as the
    master's date_acquisition column (startTimeStamp of the
    mzXML, else the file's date) - DEDUPLICATED, SORTED, in
    DAY-MONTH-YEAR format (e.g. " 13-12-2017 "), several dates
    joined with " + ". The LC methods registry
    (standards_bank_methods.csv) is now tied to this
    date, and no longer to the run's moment nor the script's version."""
    dates = []
    for fpath in fichiers:
        d, _src = date_acquisition_fichier(fpath)
        if d and len(d) >= 10 and d not in dates:
            dates.append(d)
    dates.sort()
    return " + ".join(
        "%s-%s-%s" % (d[8:10], d[5:7], d[:4]) for d in dates)


def dates_acquisition_registre(fichiers):
    """TRUE injection dates of the run's files, REGISTRY format
    (YYYY-MM-DD, deduplicated, sorted, joined with '+'),
    SampleInfo.xml / .baf sources ONLY [2026-12-03b] - a mere copy
    date ('file date') or a mzXML conversion date is NEVER written
    to the acquisition_date column of standards_bank_methods.csv
    (the 30/10/2026 trap: the 171213/180112 series acquired in
    2017-2018 was dated 27-28/10/2026)."""
    dates = []
    for fpath in fichiers:
        d, src = date_acquisition_fichier(fpath)
        if (d and src in ("SampleInfo.xml", ".baf date")
                and d not in dates):
            dates.append(d)
    dates.sort()
    return "+".join(dates)


def decode_echappements_xml(texte):
    # Thermo/Chromeleon hystar.method: the real chromatographic
    # program is an ESCAPED XML text inside the
    # Parameter attribute of <ExtendedParameters> (real
    # case - real 21814.m file:
    # &lt; &gt; &quot; &#xD;&#xA;).
    t = texte.replace("&#xD;&#xA;", " ")
    t = t.replace("&#xD;", " ").replace("&#xA;", " ")
    t = t.replace("&lt;", "<").replace("&gt;", ">")
    t = t.replace("&quot;", '"')
    return t.replace("&amp;", "&")


def extraire_temperature_chromeleon(texte):
    # COLUMN-OVEN temperature of the decoded Chromeleon program:
    # " ColumnOven.Temperature.Nominal = 45.0 [C] ". Integer values are
    # normalised (45.0 -> " 45 C ").
    m = re.search(r"ColumnOven\.Temperature\.Nominal\s*=\s*"
                  r"([0-9]+(?:[.,][0-9]+)?)\s*\[\W?C\]", texte)
    if not m:
        return ""
    v = m.group(1).replace(",", ".")
    try:
        if float(v) == int(float(v)):
            v = str(int(float(v)))
    except ValueError:
        pass
    return "%s °C" % v


def extraire_flux_timetable(texte):
    # Flow from the (unescaped) HyStar TimeTable: first TableValues
    # of the FlowRate TimeTable (real 21814.m: 0.5 mL/min).
    m = re.search(r'<TimeTable\s+Function="FlowRate"[^>]*>\s*'
                  r'<TableValues\s+Value="([0-9]+(?:[.,][0-9]+)?)"',
                  texte)
    return ("%s mL/min" % m.group(1)) if m else ""


def extraire_gradient_chromeleon(texte):
    # Gradient of the DECODED Chromeleon program: lines
    # " <time> \t commands "; the time column carries 3
    # decimals (parasites like " ReadyToRun = 1 " are
    # removed as they are not followed by a tab); ALL the
    # EXACT points are listed, repeated %B included (real
    # case - the 60 %B plateau from 15 to 17 min and the 5 %B
    # return at 19.01 then 22 min now show up).
    d = decode_echappements_xml(texte)
    paires = []
    parties = re.split(r"(?<=\s)([0-9]+\.[0-9]{3})\t", "\n" + d)
    for i in range(1, len(parties) - 1, 2):
        t, contenu = parties[i], parties[i + 1]
        m = re.search(r"%B\s*=\s*([0-9]+(?:[.,][0-9]+)?)"
                      r"\s*\[%\]", contenu)
        if m:
            paires.append((t, m.group(1).replace(",", ".")))
    if not paires:
        return ""
    return ", ".join("%s min %s %%B" % (t, p) for t, p in paires)


def _decoder_xml_repete(texte):
    # Bruker ELUTE LC program (HyStar, real case 29041.m:
    # BEEMED 21e/30e folders): the Time Tables and the
    # ColumnOven parameters live in a MULTI-ESCAPED XML text
    # (2 to 4 nested levels of &lt; &amp;gt;) - ONE pass of
    # decode_echappements_xml is NOT enough. Decoding is
    # repeated until the text stops changing (max 6 passes);
    # already-decoded Thermo/Chromeleon texts pass through
    # unchanged (idempotent).
    courant = texte
    for _ in range(6):
        suivant = decode_echappements_xml(courant)
        if suivant == courant:
            break
        courant = suivant
    return courant


def _extraire_elute_listvalues(texte, fonction, motif_valeur,
                               max_valeurs=200):
    # Time Table rows of the decoded ELUTE program (real
    # 29041.m): <ListValues ListName="PumpModule Time Table">
    #   <Value1>0</Value1><Value2>Pump.Flow.Nominal</Value2>
    #   <Value3>0.45 ml/min</Value3>  - one row per (time,
    # function, value). Returns [(time, value)] of the rows
    # whose Function contains `fonction`, value matched by
    # `motif_valeur`, duplicates kept in order (the table
    # repeats each time point once per function).
    t = _decoder_xml_repete(texte)
    paires = []
    for m in re.finditer(
            r"<Value1>\s*([0-9]+(?:[.,][0-9]+)?)\s*</Value1>"
            r"\s*<Value2>\s*([^<]*?)\s*</Value2>"
            r"\s*<Value3>\s*([^<]*?)\s*</Value3>", t):
        if fonction.lower() not in m.group(2).lower():
            continue
        v = re.search(motif_valeur, m.group(3))
        if v:
            paires.append((m.group(1), v.group(1)))
        if len(paires) >= max_valeurs:
            break
    return paires


def extraire_flux_elute(texte):
    # ELUTE flow: first row of the Flow.Nominal Time Table
    # (real 29041.m: 0.45 ml/min).
    paires = _extraire_elute_listvalues(texte, "Flow.Nominal",
                                       r"([0-9]+(?:[.,][0-9]+)?)")
    if paires:
        return "%s mL/min" % paires[0][1].replace(",", ".")
    return ""


def extraire_gradient_elute(texte):
    # ELUTE gradient: the %B.Value Time Table, all exact points
    # (real 29041.m: 0 min 0.0 %B, 1 min 0.0 %B, 4 min 20.0 %B,
    # 9 min 30.0 %B, 12 min 75.0 %B, 13 min 75.0 %B,
    # 13.01 min 0.0 %B, 16 min 0.0 %B).
    paires = _extraire_elute_listvalues(texte, "%B.Value",
                                       r"([0-9]+(?:[.,][0-9]+)?)")
    uniques = []
    for p in paires:
        if p not in uniques:
            uniques.append(p)
    if not uniques:
        return ""
    return ", ".join("%s min %s %%B"
                      % (t, p.replace(",", ".")) for t, p in uniques)


def extraire_temperature_elute(texte):
    # ELUTE column-oven temperature: the Temperature.Nominal
    # Parameter OF the ColumnOven SubDevice of the decoded
    # program (real 29041.m: 40 C - TempCtrl On; the generic
    # fallbacks of extraire_temperature_methode must NOT
    # catch a lamp-house temperature instead).
    t = _decoder_xml_repete(texte)
    for m in re.finditer(
            r"<SubDeviceName>\s*ColumnOven\s*</SubDeviceName>"
            r"(.*?)(?=<SubDeviceName>|</SubDevice>|$)", t, re.S):
        bloc = m.group(1)
        mm = re.search(r"<Name>\s*Temperature\.Nominal\s*</Name>"
                       r"\s*<Id>[^<]*</Id>\s*<Unit>[^<]*</Unit>"
                       r"\s*<Value>\s*([0-9]+(?:[.,][0-9]+)?)\s*"
                       r"</Value>", bloc)
        if mm:
            v = mm.group(1).replace(",", ".")
            try:
                if float(v) == int(float(v)):
                    v = str(int(float(v)))
            except ValueError:
                pass
            return "%s °C" % v
    return ""


def extraire_flux_methode(texte):
    for pat in (r"([0-9]+[.,][0-9]+|[0-9]+)\s*mL\s*/\s*min",
                r"\b(?:TotalFlow|FlowRate)\s*=\s*\"([0-9.,]+)\"",
                r"<\w*[Ff]low\w*\b[^>]*\b(?:Value|StringValue)\s*=\s*"
                r"\"([0-9.,]+)\"",
                r"\bFlow\s*=\s*\"([0-9.,]+)\"",
                r"<\w*[Ff]low\w*\b[^>]*>\s*([0-9.,]+)\s*<"):
        m = re.search(pat, texte)
        if m:
            return "%s mL/min" % m.group(1)
    m = extraire_flux_timetable(texte)
    if m:
        return m
    m = re.search(r"\bFlow\s*=\s*([0-9]+(?:[.,][0-9]+)?)\s*"
                  r"\[ml/min\]", decode_echappements_xml(texte),
                  re.I)
    if m:
        return "%s mL/min" % m.group(1)
    # Bruker ELUTE LC (real case 29041.m): flow from the
    # Flow.Nominal Time Table
    return extraire_flux_elute(texte)


def extraire_colonne_methode(texte):
    vals = []
    for m in re.finditer(
            r"\b\w*[Cc]olumn\w*\s*=\s*\"([^\"\n]{3,120})\"", texte):
        vals.append(m.group(1).strip())
    for m in re.finditer(r"<(\w*[Cc]olumn\w*)\b[^>]*>", texte):
        mm = re.match(r"\s*([^<\n]{3,120}?)\s*</" + m.group(1) + r"\b",
                      texte[m.end():])
        if mm and mm.group(1).strip():
            vals.append(mm.group(1).strip())
    meilleurs = [v for v in vals
                 if v and (re.search(MOTIF_DIMENSION_COLONNE, v)
                           or any(mot in v for mot in MOTIFS_COLONNE))]
    if meilleurs:
        return max(meilleurs, key=len)
    return ""


def extraire_gradient_methode(texte):
    lignes = []
    for m in re.finditer(
            r"<\w+([^>]*\bTime\s*=\s*\"([0-9.,]+)\"[^>]*)>", texte):
        p = re.search(r"\b(?:Pct\w*|Percent\w*|Prozent\w*)\s*=\s*"
                      r"\"([0-9.,]+)\"", m.group(1))
        if p:
            lignes.append((m.group(2), p.group(1)))
    if len(lignes) >= 2:
        return ", ".join("%s min %s %%B" % (t, pct) for t, pct in lignes)
    res = extraire_gradient_chromeleon(texte)
    if res:
        return res
    # Bruker ELUTE LC (real case 29041.m): gradient from the
    # %B.Value Time Table
    return extraire_gradient_elute(texte)


def extraire_temperature_methode(texte):
    # COLUMN temperature (
    # factual registry of LC parameters - a method name
    # reused with different parameters shifts the RTs without
    # warning). Column patterns first; generic fallback.
    for pat in (r"\bColumnTemperature\b\s*[=:]\s*\"([0-9]+[.,][0-9]+|\s*[0-9]+)\"",
                r"\bColumnTemperature\b[^>]*\bValue\s*=\s*\"([0-9]+(?:[.,][0-9]+)?)\"",
                r"<ColumnTemperature\b[^>]*>\s*([0-9]+(?:[.,][0-9]+)?)\s*",
                r"<\w*[Tt]emperature\w*\b[^>]*\bValue\s*=\s*\"([0-9]+(?:[.,][0-9]+)?)\""):
        m = re.search(pat, texte)
        if m:
            return "%s °C" % m.group(1).replace(",", ".")
    res = extraire_temperature_chromeleon(
        decode_echappements_xml(texte))
    if res:
        return res
    # Bruker ELUTE LC (real case 29041.m): oven temperature of
    # the ColumnOven SubDevice (NOT the UV lamp-house)
    return extraire_temperature_elute(texte)


def extraire_nom_lc_submethods(texte):
    for m in re.finditer(
            r"<submethod\b[^>]*program\s*=\s*\"HyStar_LC\"[^>]*>"
            r"(.*?)</submethod>", texte, re.S):
        nm = re.search(r"<name>\s*(.*?)\s*</name>", m.group(1))
        if nm and nm.group(1).strip():
            nom = nm.group(1).strip()
            if nom.lower().endswith(".m"):
                nom = nom[:-2]
            return nom
    return ""


def methode_chromato(m):
    # CHROMATOGRAPHIC method of an LC method: IGNORES the
    # SERIES code at the head of the name (" 240219B_LCMS_... " -> " LCMS_... "
    # - the " 240219B " prefix identifies the acquisition series,
    # NOT the chromatography). A decoded summary " flow ; column ;
    # gradient " is returned AS IS (separator " ; "). The
    # synthesis's RI average compares this value: two
    # acquisitions of the SAME chromatography (different series,
    # different POS/NEG polarities) stay averaged together.
    if " ; " in m:
        return m
    if "_" in m:
        tete, reste = m.split("_", 1)
        if tete and tete[0].isdigit():
            return reste
    return m


def code_methode_courte(m):
    """SHORT code of a chromatographic-method family
    (readable label of the synthesis's RT_by_method column):
    gradient bounds + duration. " flow 0.5 mL/min ; gradient
    0.000 min 5.0 %B, ... 22.000 min 5.0 %B " -> " 5-60%B/22min ";
    fallback = method truncated to 24 characters. Two methods of the
    SAME family (series 21811/22486, different folders) give the
    SAME code - the LC name's SERIES code is ignored, like
    in methode_chromato."""
    m = methode_chromato(m or "")
    pas = re.findall(r"([\d.]+) min ([\d.]+) %B", m)
    if pas:
        lo = min(float(p) for _, p in pas)
        hi = max(float(p) for _, p in pas)
        tmax = max(float(t) for t, _ in pas)
        return "%.0f-%.0f%%B/%.0fmin" % (lo, hi, tmax)
    fl = re.search(r"([\d.]+) mL/min", m)
    if fl:
        return "f%s" % fl.group(1).rstrip("0").rstrip(".")
    # fallback: first 24 USABLE characters (separators
    # compressed) - NEVER " mL/min " nor a long raw LC name
    return (re.sub(r"[\s_;,]+", " ", m).strip()[:24]) or "?"


_CODES_METHODES = {}
_CODE_METHODE_RUN = ""


def cle_famille_methode(colonne, flux, gradient, four, solvants,
                        texte=""):
    colonne = re.sub(r"\s+", " ", (colonne or "")).strip()
    flux = re.sub(r"\s+", " ", (flux or "")).strip()
    gradient = re.sub(r"\s+", " ", (gradient or "")).strip()
    four = re.sub(r"\s+", " ", (four or "")).strip()
    if texte and (not colonne or not flux or not gradient):
        r_flux, r_grad, r_four = _decouper_resume(texte)
        mcol = re.search(r"\bcolumn (?!temp\b)([^;]+)",
                         texte, re.I)
        colonne = colonne or (mcol.group(1).strip()
                              if mcol else "")
        flux = flux or r_flux
        gradient = gradient or r_grad
        four = four or r_four
    if not (colonne or flux or gradient):
        return code_methode_courte(texte or "")
    return "|".join((colonne, flux, gradient, four,
                     solvants or SOLVANTS_LC))


def _cle_sans_four(cle):
    morceaux = cle.split("|")
    if len(morceaux) == 5 and morceaux[3]:
        morceaux[3] = ""
        return "|".join(morceaux)
    return ""


def _code_famille_connue(texte):
    cle = cle_famille_methode("", "", "", "", "", texte or "")
    if cle in _CODES_METHODES:
        return _CODES_METHODES[cle]
    cle_v = _cle_sans_four(cle)
    return _CODES_METHODES.get(cle_v, "") if cle_v else ""


def etiquette_methode(m):
    code = _code_famille_connue(m or "")
    return code or code_methode_courte(m or "")


def seuil_ppm(mz):
    return (RAPPORT_PPM_MAX_BAS_MZ
            if (mz or 0.0) < SEUIL_BAS_MZ else RAPPORT_PPM_MAX)


MOTS_GLYCOSIDE = (
    "glucoside", "galactoside", "rutinoside", "neohesperidoside",
    "sophoroside", "gentiobioside", "rhamnoside", "sambubioside",
    "robinobioside", "glucuronide", "diglucoside", "xyloside",
    "arabinoside", "apioside", "vicianoside", "primeveroside",
    "acetylglucoside", "malonylglucoside", "rutin", "naringin",
    "narirutin", "hesperidin", "neohesperidin", "phloridzin",
    "hyperoside", "isoquercetin", "quercitrin", "astragalin",
    "afzelin", "tiliroside", "camelliaside", "complanatoside",
    "peltatoside", "leucoside", "panasenoside", "narcissin",
    "cacticin", "trifolin", "saponarin", "shaftoside",
    "vitexin", "isovitexin", "orientin", "homoorientin",
    "scutellarin", "baicalin", "poncirin", "eriocitrin",
    "diosmin", "glucosylgalactoside", "glucopyranosyl")

FAMILLES_AGLYCONES = (
    (("quercetin", "kaempferol", "myricetin", "isorhamnetin",
      "laricitrin", "syringetin", "fisetin", "morin",
      "tamarixetin", "rhamnazin", "galangin", "azaleatin",
      "gossypetin", "herbacetin", "robinetin", "ampelopsin"),
     "Flavonol"),
    (("luteolin", "apigenin", "acacetin", "chrysin", "baicalein",
      "scutellarein", "diosmetin", "tricin", "wogonin",
      "hispidulin", "cirsimaritin", "salvigenin", "artemitin",
      "eupatorin", "eupatilin", "jaceosidin", "eupafolin",
      "sinensetin", "nobiletin", "tangeretin", "genkwanin"),
     "Flavone"),
    (("naringenin", "hesperetin", "eriodictyol",
      "homoeriodictyol", "liquiritigenin", "pinocembrin",
      "sakuranetin", "isosakuranetin", "butin", "ponicarein"),
     "Flavanone"),
    (("catechin", "epicatechin", "gallocatechin",
      "epigallocatechin", "afzelechin", "epiafzelechin",
      "procyanidin", "theaflavin", "theasinensin"),
     "Flavan-3-ol"),
    (("genistein", "daidzein", "glycitein", "biochanin",
      "formononetin", "prunetin", "irilone"), "Isoflavone"),
    (("phloretin", "phloridzin", "trilobatin", "siegelin"),
     "Dihydrochalcone"),
    (("silybin", "silychristin", "silydianin", "taxifolin"),
     "Flavonolignan"),
    (("cyanidin", "delphinidin", "malvidin", "pelargonidin",
      "petunidin", "peonidin"), "Anthocyanin"),
)

FAMILLES_MOTS = (
    (("spermidine", "spermine", "putrescine", "agmatine"),
     "Phenolamide"),
    (("benzoic acid", "benzoate", "gallic acid", "gallate",
      "protocatechuic", "vanillic", "syringic", "salicylic",
      "hydroxybenzoic", "hydroxybenzoate", "ellagic",
      "dihydroxybenzoic", "trimethoxybenzoic", "anisic",
      "benzylidene"), "Hydroxybenzoic acid"),
    (("cinnamic", "coumaric", "caffeic", "ferulic",
      "chlorogenic", "sinapic", "caffeoyl", "coumaroyl",
      "cinnamoyl", "dicaffeoylquinic", "caffeoylquinic"),
     "Hydroxycinnamic acid"),
    (("coumarin", "umbelliferone", "scopoletin", "aesculetin",
      "fraxetin"), "Coumarin"),
    (("resveratrol", "pterostilbene", "oxyresveratrol",
      "piceatannol"), "Stilbene"),
    (("vanillin", "ethylvanillin", "acetovanillone",
      "syringaldehyde", "salicyl alcohol", "salicylaldehyde",
      "cinnamyl alcohol", "coniferyl", "sinapyl", "phenylethanol",
      "tyrosol", "hydroxybenzaldehyde", "benzaldehyde",
      "acetophenone", "hydroxyphenylacetic", "phloretic"),
     "Phenolic alcohol/aldehyde/ketone"),
    (("malic", "succinic", "tartaric", "shikimic", "citric",
      "fumaric", "quinic", "aconitic"), "Organic acid"),
    (("secoisolariciresinol", "matairesinol", "pinoresinol",
      "lariciresinol", "syringaresinol", "enterodiol",
      "enterolactone"), "Lignan"),
    (("phenol", "catechol", "pyrogallol", "hydroquinone",
      "creosol", "guaiacol"), "Simple phenol"),
    (("benzamide", "benzoyl", "phenylacetic"), "Other"),
    (("trilinolenoyl", "glycerol", "linolenoyl"), "Lipid"),
)


FAMILLES_NOMS_EXPLICITES = (
    ("rutin", "Flavonol glycoside"),
    ("hyperoside", "Flavonol glycoside"),
    ("isoquercetin", "Flavonol glycoside"),
    ("quercitrin", "Flavonol glycoside"),
    ("narcissin", "Flavonol glycoside"),
    ("cacticin", "Flavonol glycoside"),
    ("astragalin", "Flavonol glycoside"),
    ("tiliroside", "Flavonol glycoside"),
    ("trifolin", "Flavonol glycoside"),
    ("camelliaside", "Flavonol glycoside"),
    ("complanatoside", "Flavonol glycoside"),
    ("panasenoside", "Flavonol glycoside"),
    ("peltatoside", "Flavonol glycoside"),
    ("naringin", "Flavanone glycoside"),
    ("narirutin", "Flavanone glycoside"),
    ("hesperidin", "Flavanone glycoside"),
    ("neohesperidin", "Flavanone glycoside"),
    ("poncirin", "Flavanone glycoside"),
    ("eriocitrin", "Flavanone glycoside"),
    ("phloridzin", "Dihydrochalcone glycoside"),
    ("vitexin", "Flavone glycoside"),
    ("isovitexin", "Flavone glycoside"),
    ("orientin", "Flavone glycoside"),
    ("homoorientin", "Flavone glycoside"),
    ("leucoside", "Flavone glycoside"),
    ("saponarin", "Flavone glycoside"),
    ("shaftoside", "Flavone glycoside"),
    ("scutellarin", "Flavone glycoside"),
    ("baicalin", "Flavone glycoside"),
    ("diosmin", "Flavone glycoside"),
    ("salvin", "Other"),
)


def famille_chimique(nom):
    n = (nom or "").lower()
    if not n:
        return ""
    for mot, fam in FAMILLES_NOMS_EXPLICITES:
        if mot in n:
            return fam
    for mots, fam in FAMILLES_MOTS:
        if any(m in n for m in mots):
            return fam
    gly = any(m in n for m in MOTS_GLYCOSIDE)
    for mots, fam in FAMILLES_AGLYCONES:
        if any(m in n for m in mots):
            return fam + (" glycoside" if gly else "")
    if gly:
        return "Glycoside"
    return "Other"


def est_fichier_test(fpath):
    return "test" in os.path.basename(fpath).lower()


def trouver_dossier_methode(fpath, dossier_unique=True):
    base = os.path.splitext(fpath)[0]
    if os.path.isdir(fpath):
        racines = [fpath]
    else:
        racines = [base + ".d",
                   os.path.join(os.path.dirname(fpath) or ".",
                                os.path.basename(base) + ".d")]
    for racine in racines:
        if not os.path.isdir(racine):
            continue
        for dirpath, dirnames, _fns in os.walk(racine):
            if (os.path.relpath(dirpath, racine).count(os.sep)
                    > BAF_PROFONDEUR):
                dirnames[:] = []
                continue
            for dn in sorted(dirnames):
                if not dn.lower().endswith(".m"):
                    continue
                try:
                    contenus = os.listdir(os.path.join(dirpath, dn))
                except OSError:
                    continue
                if any(c.lower() == "hystar.method"
                       for c in contenus):
                    return os.path.join(dirpath, dn)
    if not dossier_unique:
        return None
    dossier = os.path.dirname(fpath) or "."
    candidats = []
    try:
        noms = os.listdir(dossier)
    except OSError:
        noms = []
    for dn in noms:
        p = os.path.join(dossier, dn)
        if not os.path.isdir(p):
            continue
        if not (dn.lower().endswith(".m")
                or dn.lower().startswith("method")):
            continue
        try:
            if any(fn.lower().endswith(".method")
                   for fn in os.listdir(p)):
                candidats.append(p)
        except OSError:
            continue
    if len(candidats) == 1:
        return candidats[0]
    return None


def lire_methode(fpath, dossier_unique=True):
    dossier = trouver_dossier_methode(fpath, dossier_unique)
    if not dossier:
        return "", "none"
    candidats = sorted(fn for fn in os.listdir(dossier)
                       if fn.lower().endswith(".method"))
    noms = ([fn for fn in candidats
             if fn.lower() == "hystar.method"]
            or candidats)
    if not noms:
        return "", "unreadable"
    for fn in noms:
        try:
            with open(os.path.join(dossier, fn), "rb") as f:
                brut = f.read()
        except OSError:
            continue
        texte = None
        for enc in ("utf-8", "latin-1"):
            try:
                texte = brut.decode(enc)
                break
            except (UnicodeDecodeError, ValueError):
                continue
        if texte is None:
            texte = brut.decode("utf-8", "replace")
        morceaux = []
        flux = extraire_flux_methode(texte)
        if flux:
            morceaux.append('flow %s' % flux)
        colonne = extraire_colonne_methode(texte)
        if colonne:
            morceaux.append('column %s' % colonne)
        gradient = extraire_gradient_methode(texte)
        if gradient:
            morceaux.append("gradient %s" % gradient)
        if morceaux:
            return " ; ".join(morceaux), "ok"
    chemin_sub = os.path.join(dossier, "submethods.xml")
    if os.path.isfile(chemin_sub):
        brut = None
        try:
            with open(chemin_sub, "rb") as f:
                brut = f.read()
        except OSError:
            brut = None
        if brut:
            texte = None
            for enc in ("utf-8", "latin-1"):
                try:
                    texte = brut.decode(enc)
                    break
                except (UnicodeDecodeError, ValueError):
                    continue
            if texte is None:
                texte = brut.decode("utf-8", "replace")
            nom = extraire_nom_lc_submethods(texte)
            if nom:
                return nom, "ok"
    return "", "unreadable"


def _court(txt, n=48):
    """Display truncation: the registry's alerts stay
    readable even with an 8-point gradient."""
    t = str(txt or "")
    return t if len(t) <= n else t[:n] + "..."


def valeur_sans_unite(txt):
    """NUMERIC value alone, WITHOUT units:
    " 0.300 mL/min " -> " 0.300 ", " 45 C " -> " 45 ". A value already
    bare (or empty) is returned as is. The gradient keeps its full
    text (it is NOT a single value)."""
    if not txt:
        return ""
    m = re.match(r"\s*(-?[0-9]+(?:[.,][0-9]+)?)",
                 str(txt).strip())
    return m.group(1).replace(",", ".") if m else str(txt).strip()


def _est_nom_chromato(tok):
    """A " token " looks like a CHROMATOGRAPHIC METHOD NAME
    : at least 3 " _ " segments AND a chromatographic
    clue (lcms, standalone lc, C18/C8/C12 or a column
    brand). Anti-false-positive guard: an instrument parameter
    (" FlowRate ", " hystar.method ") does not look like a name."""
    t = (tok or "").strip().strip("\"'")
    if t.count("_") < 3:
        return False
    b = t.lower()
    return ("lcms" in b
            or re.search(r"(^|[_.-])lc([_.-]|$)", b)
            or any(m.lower() in b for m in MOTIFS_COLONNE))


def extraire_nom_chromato(texte, dossier=""):
    """NAME OF THE CHROMATOGRAPHIC METHOD: the longest chromatographic
    token of the
    .method TEXT (e.g. the <MethodName> of a Chromeleon program:
    " 160608b_lcms_thermo_acclaim_c18_150-21-22uv ") or of the FILE /
    SUB-FOLDER NAMES of the .m folder. Empty if nothing
    plausible."""
    cands = []
    for tok in re.findall(r"[A-Za-z0-9_.-]{6,}", texte or ""):
        if _est_nom_chromato(tok):
            cands.append(tok.strip("\"'"))
    if dossier and os.path.isdir(dossier):
        try:
            for _base, dirs, files in os.walk(dossier):
                for n in list(dirs) + [os.path.splitext(f)[0]
                                       for f in files]:
                    if _est_nom_chromato(n):
                        cands.append(n)
        except OSError:
            pass
    return max(cands, key=len) if cands else ""


def colonne_depuis_nom(nom):
    """COLUMN inferred from the chromatographic method NAME:
    " 160608b_lcms_thermo_acclaim_c18_150-21-22uv " -> " Acclaim
    C18 150 x 2.1 mm 2.2 um " (brand + type + dimensions
    " length-ID-particle ": 150-21-22 = 150 mm, 2.1 mm, 2.2
    um - the decimal is carried by the name). Empty if the name does
    not contain the three dimensions."""
    t = (nom or "").lower()
    if not t:
        return ""
    m = re.search(r"(\d{2,4})[.-](\d{1,2}(?:[.,]\d)?)[.-]"
                  r"(\d{1,2}(?:[.,]\d)?)", t)
    if not m:
        return ""

    def _dim(v):
        v = v.replace(",", ".")
        if "." in v:
            return v
        if len(v) == 2:
            return v[0] + "." + v[1]
        return v

    marque = ""
    for mm in ("Acclaim", "Acquity", "Kinetex", "Luna", "Hypersil",
               "Zorbax", "XBridge", "XSelect", "SunFire", "Symmetry",
               "Chromolith", "HSS", "BEH", "PFP", "Phenyl"):
        if mm.lower() in t:
            marque = mm
            break
    ctype = ""
    for cc in ("C18", "C12", "C8"):
        if re.search(r"(^|[_.-])%s([_.-]|$)" % cc.lower(), t):
            ctype = cc
            break
    morceaux = [p for p in (marque, ctype) if p]
    morceaux.append("%s x %s mm %s um" % (m.group(1), _dim(m.group(2)),
                                          _dim(m.group(3))))
    return " ".join(morceaux)


def _decouper_resume(resume):
    """(flow, gradient, oven) decoded from an OLD " parameters " summary of the
    registry (migration of the 5/6/7-column formats): the FIRST gradient
    counts ALONE - the old summary duplicated
    the gradient (" ... ; gradient X ; gradient X ;
    column temp 45 C "), the duplication disappears (the FIRST
    gradient counts alone).
    """
    flux, gradient, four = "", "", ""
    m = re.search(r"\bflow\s+([0-9]+(?:[.,][0-9]+)?)",
                  resume or "", re.I)
    if m:
        flux = m.group(1).replace(",", ".")
    m = re.search(r"\bgradient\s+([^;]+?)(?=\s*;|$)",
                  resume or "", re.I)
    if m:
        gradient = m.group(1).strip()
    m = re.search(r"\bcolumn temp\s+([0-9]+(?:[.,][0-9]+)?)",
                  resume or "", re.I)
    if m:
        four = m.group(1).replace(",", ".")
    return flux, gradient, four


def fiche_methode(fpath):
    """FACTUAL SHEET of the folder's LC method: .m folder name + column
    temperature, ON TOP of the flow/column/gradient summary decoded by
    lire_methode. Feeds the LC methods REGISTRY
    (standards_bank_methods.csv): a method NAME reused
    with DIFFERENT PARAMETERS must be FLAGGED - the
    chromatography would have changed under the same name and the RTs
    would drift unexplained. Returns (name, temperature,
    column, flow, manual) - column
    type/dimensions and flow feed the EXPLICIT registry
    column;flow columns;
    when the .m does NOT contain a readable
    parameter (column/flow/temperature), the corresponding MANUAL
    constant at the top of the script is used (flag
    manual=True, e.g. the Thermo/Chromeleon method 21814.m).
    the ESCAPED Chromeleon program of the
    hystar.method is DECODED -> oven temperature, flow and
    gradient extracted AUTOMATICALLY (real 21814.m: 45 C,
    0.5 mL/min, 0.000 min 5.0 %B then 15.000 min 60.0 %B);
    the gradient is the 6th item of the return; the
    CHROMATOGRAPHIC METHOD NAME (MethodName of the Chromeleon
    program, or file/sub-folder name of the .m folder)
    is DECODED and becomes the 7th item of the return; the COLUMN
    is INFERRED from the name (160608b_lcms_thermo_acclaim_c18_150-21-
    22uv -> Acclaim C18 150 x 2.1 mm 2.2 um) BEFORE the manual
    constant; the name decoding does NOT count as a manual
    parameter."""
    # [2026-12-03b] chromatographic method name of SampleInfo.xml
    # (written by HyStar at injection time): the authoritative
    # source for THIS injection; the decoded .method text stays
    # the fallback
    _date_si, lc_si, _ms_si = lire_sample_info_d(fpath)
    dossier = trouver_dossier_methode(fpath)
    if not dossier:
        return "", "", "", "", False, "", ""
    nom = os.path.basename(dossier)
    texte = None
    try:
        candidats = sorted(fn for fn in os.listdir(dossier)
                           if fn.lower().endswith(".method"))
    except OSError:
        candidats = []
    noms = ([fn for fn in candidats
             if fn.lower() == "hystar.method"] or candidats)
    for fn in noms:
        try:
            with open(os.path.join(dossier, fn), "rb") as f:
                brut = f.read()
        except OSError:
            continue
        for enc in ("utf-8", "latin-1"):
            try:
                texte = brut.decode(enc)
                break
            except (UnicodeDecodeError, ValueError):
                continue
        if texte is not None:
            break
    if texte is None:
        texte = ""
    temp_auto = extraire_temperature_methode(texte)
    col_auto = extraire_colonne_methode(texte)
    flux_auto = extraire_flux_methode(texte)
    gradient_auto = extraire_gradient_methode(texte)
    nom_chromato = extraire_nom_chromato(texte, dossier)
    temperature = temp_auto or TEMPERATURE_LC_MANUELLE
    # the column comes from the .m, THEN from the decoded
    # chromatographic method NAME, THEN from the manual constant
    colonne = (col_auto or colonne_depuis_nom(nom_chromato)
               or COLONNE_LC_MANUELLE)
    flux = flux_auto or FLUX_LC_MANUEL
    gradient = gradient_auto or GRADIENT_LC_MANUEL
    manuelle = bool((not temp_auto and temperature)
                    or (not col_auto and not nom_chromato
                        and colonne)
                    or (not flux_auto and flux)
                    or (not gradient_auto and gradient))
    return (nom, temperature, colonne, flux, manuelle, gradient,
            lc_si or nom_chromato)


def enregistrer_methode(dossier, methode_txt, etat_meth,
                        nom_methode, temperature,
                        colonne="", flux="", gradient="",
                        nom_chromato="", date_acq=""):
    """FACTUAL REGISTRY of LC methods::
    one line per method in standards_bank_methods.csv, 10 columns
    line per method in standards_bank_methods.csv, 10 columns
    data_folder;method_folder;chromatographic_method;method_code;
    column;flow;gradient;Oven temperature (C);solvents;
    acquisition_date - VALUES WITHOUT UNITS (" 0.5 ",
    " 45 "), gradient ONCE only (the old summary
    duplicated it), NO acquisition date any more (they stay dated
    in the master and the report). BACKWARD-COMPATIBLE: the 3 OLD
    formats (5 columns h-k " timestamp;... ", 7 columns l-m,
    6 columns n-e " acquisition_date;... ") are MIGRATED on the
    first run - header rewritten, dates dropped, flow /
    gradient / oven DECODED from the old summary (the FIRST
    gradient counts: the duplication disappears), IDENTICAL
    lines merged (the old duplicates differed only by their
    dates); the chromatographic name and the column of the
    old lines stay EMPTY (unknown to the file - a run
    with the real .m folder carries them). IDEMPOTENT: re-running the
    SAME method adds NO line (registry unchanged byte
    for byte). Field-by-field ALERTS against the MOST RECENT line of the same .m folder name then of the same data
    folder: (1) the .m folder name has already been seen with
    OTHER parameters (method overwritten on the instrument ->
    shifted RTs); (2) this data folder had already been processed
    with ANOTHER LC method. The [CHROMATO:] / [COLUMN:]
    / [FLOW:] / [GRADIENT:] / [OVEN:] causes appear only if BOTH
    values are NON-EMPTY and DIFFERENT: a mere
    ENRICHMENT (the old line did not know the
    value) does NOT alert. The registry NEVER fails a
    run. Note of 30/10/2026: the 356 M1 lines - folders
    171213/180112 acquired in 2017-2018 - were all dated
    27-28/10/2026, and the M2 blocks carried batch
    dates 2020-2024: the date read from the mzXML/file is the
    10th column
    acquisition_date - AUTO-FILLED since 2026-12-03b with the TRUE
    injection date of the native .d (SampleInfo.xml
    CreationDateTime, fallback .baf date - see
    dates_acquisition_registre: a copy date or a mzXML conversion
    date is NEVER written); a value already present is KEPT
    (manual amendment still wins, re-runs NEVER write over it),
    picked up by the master/synthesis/report via
    date_registre_dossier."""
    alertes = []
    if not (methode_txt or temperature or nom_methode
            or nom_chromato or date_acq):
        return alertes
    entete = ("data_folder;method_folder;"
              "chromatographic_method;method_code;column;flow;"
              "gradient;Oven temperature (°C);solvents;"
              "acquisition_date")
    entete_5 = ("timestamp;data_folder;method_folder;parameters;"
                "script_version")
    entete_7 = ("timestamp;data_folder;method_folder;column;flow;"
                "parameters;script_version")
    entete_6 = ("acquisition_date;data_folder;method_folder;"
                "column;flow;parameters")
    try:
        lignes = []
        if os.path.exists(METHODS_CSV):
            with open(METHODS_CSV, encoding="utf-8") as f:
                lignes = [l.rstrip("\n") for l in f if l.strip()]
        migrer = bool(lignes) and lignes[0] != entete
        corps = []
        for l in (lignes[1:] if lignes else []):
            c = l.split(";")
            if lignes[0] == entete_5 and len(c) >= 5:
                # ancien format 5 colonnes (versions h-k) : flux,
                # gradient and oven DECODED from the summary; chromatographic name
                # and column unknown (empty); timestamp/version
                # dropped
                r_flux, r_grad, r_four = _decouper_resume(
                    ";".join(c[3:-1]))
                corps.append([c[1], c[2], "", "", "",
                              r_flux, r_grad, r_four, SOLVANTS_LC])
            elif lignes[0] == entete_7 and len(c) >= 7:
                # old 7-column format (versions l-m):
                # column/flow kept, gradient/oven decoded from the
                # summary, timestamp/version dropped
                r_flux, r_grad, r_four = _decouper_resume(
                    ";".join(c[5:-1]))
                corps.append([c[1], c[2], "", "",
                              c[3],
                              valeur_sans_unite(c[4]) or r_flux,
                              r_grad, r_four, SOLVANTS_LC])
            elif lignes[0] == entete_6 and len(c) >= 6:
                # 6-column format (versions n-e): acquisition
                # date DROPPED, flow without unit,
                # gradient/oven decoded from the summary (FIRST
                # gradient -> the duplication disappears)
                r_flux, r_grad, r_four = _decouper_resume(
                    ";".join(c[5:]))
                corps.append([c[1], c[2], "", "",
                              (c[3] or "").strip(),
                              valeur_sans_unite(c[4]) or r_flux,
                              r_grad, r_four, SOLVANTS_LC])
            elif len(c) >= 9:
                corps.append(c[:10])
            elif len(c) >= 7:
                corps.append([c[0], c[1], c[2], "", c[3], c[4],
                              c[5], c[6], SOLVANTS_LC])
        for l in corps:
            l.extend([""] * (10 - len(l)))
        # IDENTICAL lines merged (the old duplicates differed
        # only by their now-removed dates)
        vus, corps_f = set(), []
        for l in corps:
            cle = tuple(l)
            if cle not in vus:
                vus.add(cle)
                corps_f.append(l)
        corps = corps_f
        flux_v = valeur_sans_unite(flux)
        four_v = valeur_sans_unite(temperature)
        chromato_v = nom_chromato
        if (not chromato_v and methode_txt
                and " ; " not in methode_txt):
            chromato_v = methode_chromato(methode_txt)
        nouvelle = [dossier, nom_methode, chromato_v, "", colonne,
                    flux_v, gradient, four_v, SOLVANTS_LC, date_acq]
        codes_vus = {}
        for l in corps:
            cle_c = cle_famille_methode(l[4], l[5], l[6], l[7],
                                        l[8], l[2] or l[1])
            if l[3] and cle_c not in codes_vus:
                codes_vus[cle_c] = l[3]
        n_suivant = 1
        pris = set(codes_vus.values())

        def code_pour(cle_c):
            nonlocal n_suivant
            if cle_c in codes_vus:
                return codes_vus[cle_c]
            while "M%d" % n_suivant in pris:
                n_suivant += 1
            code = "M%d" % n_suivant
            codes_vus[cle_c] = code
            pris.add(code)
            n_suivant += 1
            return code

        for l in corps:
            if not l[3]:
                l[3] = code_pour(
                    cle_famille_methode(l[4], l[5], l[6], l[7],
                                        l[8], l[2] or l[1]))
        nouvelle[3] = code_pour(
            cle_famille_methode(colonne, flux_v, gradient, four_v,
                                SOLVANTS_LC, chromato_v))
        global _CODES_METHODES, _CODE_METHODE_RUN
        _CODES_METHODES = dict(codes_vus)
        _CODES_METHODES.setdefault(
            cle_famille_methode("", "", "", "", "",
                                methode_txt or ""),
            nouvelle[3])
        for cle_c, code_c in list(codes_vus.items()):
            cle_cv = _cle_sans_four(cle_c)
            if cle_cv:
                _CODES_METHODES.setdefault(cle_cv, code_c)
        cle_tv = _cle_sans_four(
            cle_famille_methode("", "", "", "", "",
                                methode_txt or ""))
        if cle_tv:
            _CODES_METHODES.setdefault(cle_tv, nouvelle[3])
        _CODE_METHODE_RUN = nouvelle[3]

        def resume_court(l):
            morceaux = []
            if l[2]:
                morceaux.append("method %s" % l[2])
            if l[3]:
                morceaux.append("code %s" % l[3])
            if l[4]:
                morceaux.append("column %s" % l[4])
            if l[5]:
                morceaux.append("flow %s" % l[5])
            if l[6]:
                morceaux.append("gradient %s" % _court(l[6]))
            if l[7]:
                morceaux.append("oven %s" % l[7])
            return " ; ".join(morceaux) or "(none)"

        def causes(l):
            morceaux = []
            if l[2] and chromato_v and l[2] != chromato_v:
                morceaux.append(" [CHROMATO: '%s' -> '%s']"
                                % (l[2], chromato_v))
            if l[4] and colonne and l[4] != colonne:
                morceaux.append(" [COLUMN: '%s' -> '%s']"
                                % (l[4], colonne))
            if l[5] and flux_v and l[5] != flux_v:
                morceaux.append(" [FLOW: '%s' -> '%s']"
                                % (l[5], flux_v))
            if l[6] and gradient and l[6] != gradient:
                morceaux.append(" [GRADIENT: '%s' -> '%s']"
                                % (_court(l[6]), _court(gradient)))
            if l[7] and four_v and l[7] != four_v:
                morceaux.append(" [OVEN: '%s' -> '%s']"
                                % (l[7], four_v))
            return morceaux

        if nom_methode:
            for l in reversed(corps):
                if l[1] == nom_methode:
                    cs = causes(l)
                    if cs:
                        alertes.append(
                            "method folder '%s' already seen with "
                            "DIFFERENT parameters%s (previous: %s / "
                            "now: %s) -> the LC method may have been "
                            "OVERWRITTEN on the instrument, RT may "
                            "shift"
                            % (nom_methode, "".join(cs),
                               resume_court(l),
                               resume_court(nouvelle)))
                    break
        for l in reversed(corps):
            if l[0] == dossier:
                cs = causes(l)
                if cs:
                    alertes.append(
                        "data folder already processed with a "
                        "DIFFERENT LC method%s (previous: %s / "
                        "now: %s) -> RT may shift between "
                        "acquisitions"
                        % ("".join(cs), resume_court(l),
                           resume_court(nouvelle)))
                break
        modifie = migrer
        idx_exist = None
        for i in range(len(corps) - 1, -1, -1):
            if (corps[i][0] == dossier
                    and corps[i][1] == nom_methode):
                idx_exist = i
                break
        if idx_exist is None:
            corps.append(nouvelle)
            modifie = True
        else:
            anc = corps[idx_exist]
            differ = any(anc[j] and nouvelle[j]
                         and anc[j] != nouvelle[j]
                         for j in (2, 4, 5, 6, 7))
            if differ:
                if not any(l == nouvelle for l in corps):
                    corps.append(nouvelle)
                    modifie = True
            else:
                for j, val in enumerate(nouvelle):
                    if val and not anc[j]:
                        anc[j] = val
                        modifie = True
                if anc[3] != nouvelle[3]:
                    anc[3] = nouvelle[3]
                    modifie = True
        if not modifie:
            return alertes
        with open(METHODS_CSV, "w", encoding="utf-8") as f:
            f.write(entete + "\n")
            for l in corps:
                f.write(";".join(str(x) for x in l) + "\n")
    except OSError:
        pass
    return alertes


def date_registre_dossier(dossier):
    """TRUE acquisition date of the acquisition_date column
    (format YYYY-MM-DD): AUTO-FILLED since 2026-12-03b from the
    native .d (SampleInfo.xml / .baf), or amended BY HAND for old
    reconverted series (the date of the mzXML/of the files of an
    old reconverted series is the CONVERSION date, not the
    injection's): the LAST line of the data
    folder with a non-empty value wins; the master
    lines, the synthesis and the report's " Acquisition
    date(s): " line pick it up; empty -> behaviour
    unchanged (mzXML date, else the file's date)."""
    try:
        if not os.path.exists(METHODS_CSV):
            return ""
        with open(METHODS_CSV, encoding="utf-8") as f:
            lignes = [l.rstrip("\n") for l in f if l.strip()]
    except OSError:
        return ""
    for l in reversed(lignes[1:] if lignes else []):
        c = l.split(";")
        if len(c) >= 10 and c[0] == dossier and c[9].strip():
            return c[9].strip()
    return ""


def calculer_ri(tr_min, ref_polarite, ref_sequence, ri_table):
    if tr_min is None:
        return None, None, ""
    cle = (ref_sequence, ref_polarite)
    pts = ri_table.get(cle)
    if not pts:
        cles = sorted(k for k in ri_table
                      if k[1] == ref_polarite and ri_table[k])
        if not cles:
            return None, None, ""
        couvrantes = [k for k in cles
                      if ri_table[k][0][0] <= tr_min <= ri_table[k][-1][0]]
        cle = couvrantes[0] if couvrantes else cles[0]
        pts = ri_table[cle]
    if len(pts) == 1:
        return (pts[0][1], cle, "") if tr_min == pts[0][0] \
            else (None, cle, "")
    if tr_min < pts[0][0]:
        (t1, r1), (t2, r2) = pts[0], pts[1]
        f = (tr_min - t1) / (t2 - t1)
        return r1 + f * (r2 - r1), cle, 'before'
    if tr_min > pts[-1][0]:
        (t1, r1), (t2, r2) = pts[-2], pts[-1]
        f = (tr_min - t1) / (t2 - t1)
        return r1 + f * (r2 - r1), cle, 'after'
    for (t1, r1), (t2, r2) in zip(pts, pts[1:]):
        if t1 <= tr_min <= t2:
            if t2 == t1:
                return r1, cle, ""
            f = (tr_min - t1) / (t2 - t1)
            return r1 + f * (r2 - r1), cle, ""
    return None, cle, ""


def charger_ri_table(path):
    table = {}
    for row in traduire_entetes(lire_csv(path)):
        cle = (row["sequence"].strip(),
               row['polarity'].strip().upper())
        table.setdefault(cle, []).append(
            (float(row["rt_min"].replace(",", ".")),
             float(row["RI"].replace(",", "."))))
    for cle in table:
        table[cle].sort()
    return table


def fmt(mz):
    return ("%." + str(MASSES_DECIMALES) + "f") % mz


def filtrer_ancrages_monotones(entrees):
    """[2026-12-08d] RI anchors must follow the ELUTION ORDER of the
    RI convention (RT AND RI both increasing). Real case 240219:
    the acide gallique is MISSING in an old acquisition -> its XIC
    matched a false peak AFTER p-hydroxybenzoique -> the RI scale
    became non-monotonic (700 then 600) and every interpolated RI
    between the two was silently corrupted (Isolated A 8.33 min
    got RI 608, BELOW B at 7.28 min). The LONGEST INCREASING
    subsequence of (RT, RI) is kept; the OFFENDING anchors are
    DROPPED with a console warning (false match or missing
    standard in this acquisition)."""
    entrees = sorted(entrees)
    n = len(entrees)
    if n < 2:
        return list(entrees)
    meilleur = [1] * n
    pred = [-1] * n
    for i in range(n):
        for j in range(i):
            if (entrees[j][1] < entrees[i][1]
                    and meilleur[j] + 1 > meilleur[i]):
                meilleur[i] = meilleur[j] + 1
                pred[i] = j
    k = max(range(n), key=lambda i: meilleur[i])
    gardes = set()
    while k != -1:
        gardes.add(k)
        k = pred[k]
    gardes_liste = [entrees[i] for i in sorted(gardes)]
    for t, ri in entrees:
        if (t, ri) not in gardes_liste:
            nom = next((nom for nom, _m, ri_ref in ETALONS_RI
                        if abs(ri_ref - ri) < 1e-6), "?")
            print('  ! RI anchor DROPPED (non-monotonic): %s at %.2f '
                  'min breaks the RT/RI elution order -> false match'
                  ' or missing standard in this acquisition (the RI'
                  ' scale stays monotonic)' % (nom, t))
    return gardes_liste


def extraire_parabens(fichiers_paraben, ri_table, avancement=None):
    table_ri = {}
    divergences = {}
    n_pb = len(fichiers_paraben)
    for i, fpath in enumerate(fichiers_paraben, 1):
        try:
            nom_court = os.path.basename(fpath)
            prefixe = 'RI STANDARDS %d/%d: %s — ' % (i, n_pb, nom_court)
            if avancement:
                avancement(prefixe + 'preparing the file...')
            info = parse_nom_fichier(fpath)
            seq = info.get("sequence", os.path.basename(fpath))
            pol = (info.get('polarity') or "NEG").upper()
            cibles = []
            for nom, masse_m, _ri in ETALONS_RI:
                add = PARABEN_ADDUITS[pol]
                cibles.append({
                    "cle": "%s|%s" % (nom, add), "feature_id": nom,
                    'name': nom, "inchikey": "", "smiles": "",
                    'adduct': add, 'polarity': pol,
                    "masse_m": masse_m,
                    "mz_theo": masse_theorique(masse_m, add),
                    "row": {},
                })
            traces_uv, offset_uv, cube = reprise_stockage(
                fpath, charger_uv_fichier, fpath)
            fenetre_ms = None
            n_pics = 0
            if traces_uv:
                pics = pics_uv_chrom(traces_uv, offset_uv)
                n_pics = len(pics)
                if pics:
                    fenetre_ms = [(t - FENETRE_MS_MIN, t + FENETRE_MS_MIN)
                                  for t, _h in pics]
                    fenetre_ms.append((CALIBRANT_RT_DEBUT, CALIBRANT_RT_FIN))
                    if avancement:
                        avancement(prefixe + 'UV chrom %s nm: %d peak(s)'
                                   ' -> targeted MS reading'
                                   % (UV_CHROM_LAMBDA or "somme", n_pics))
                print('  RI standards (%s): %d UV peak(s) -> %s MS1-'
                      'ONLY reading (known compounds: RT anchors,'
                      ' MS2 spectra not read)'
                      % (nom_court, n_pics,
                         ('TARGETED on the peaks (± %.2f min)'
                          % FENETRE_MS_MIN) if fenetre_ms
                         else 'COMPLETE (no UV peak)'))
            # the RI standards are KNOWN compounds
            # (parabens, theoretical m/z) - only the RT anchor
            # matters: MS1-ONLY reading, the file's MS2 spectra are
            # not decoded (major time saving on the
            # RI_Standards series).
            res, _, _ = reprise_stockage(
                fpath, analyser_source,
                fpath, cibles, fenetre=fenetre_ms, ms1_seul=True,
                avancement=(lambda ii, tot, p=prefixe: avancement(
                    p + 'reading spectra (MS1 only) '
                    + barre(ii, tot)))
                if avancement else None)
            if cube:
                cube[0].close()
            entrees = []
            for nom, _masse, ri in ETALONS_RI:
                c = next(c for c in cibles if c["feature_id"] == nom)
                r = res[c["cle"]]
                if "tr_min" in r:
                    entrees.append((r["tr_min"], float(ri)))
            if entrees:
                entrees = filtrer_ancrages_monotones(entrees)
                entrees.sort()
                table_ri.setdefault((seq, pol), []).extend(entrees)
            if avancement:
                avancement('%s RI STANDARDS %d/%d: %s — %d anchor(s)'
                           % (barre(i, n_pb), i, n_pb, nom_court,
                              len(entrees)))
        except StockageInjoignable:
            effacer_progression()
            dire('  ! %s: data storage UNREACHABLE for too long '
                 '(%s) -> RI standard file SKIPPED (no anchor '
                 'from it, the run continues)'
                 % (nom_court,
                    formater_duree(REPRISE_STOCKAGE_MAX_S)))
            _STOCKAGE_PASSES_RUN.append(nom_court)
            continue
    for cle in table_ri:
        table_ri[cle].sort()
    return table_ri, divergences


def lire_ms_mgf(path):
    """Reads the MS blocks (BEGIN IONS...END IONS) of an MGF:
    dict {FEATURE_ID: block lines} - same principle as
    lire_uv_mgf (the FEATURE_ID already carries the analysis number)."""
    blocs = {}
    if not os.path.exists(path):
        return blocs
    fid, courant = None, None
    try:
        with open(path, "r", encoding="utf-8") as f:
            for ligne in f:
                ligne = ligne.rstrip("\n")
                if ligne.startswith("BEGIN IONS"):
                    fid, courant = "", [ligne]
                elif ligne.startswith("END IONS") and courant:
                    courant.append(ligne)
                    if fid:
                        blocs[fid] = courant
                    fid, courant = None, None
                elif courant is not None:
                    courant.append(ligne)
                    if ligne.startswith("FEATURE_ID="):
                        fid = ligne.split("=", 1)[1].strip()
    except OSError:
        return {}
    return blocs


def fusionner_ms_mgf(path):
    """AMENDMENT of the MS MGF - the bank's MS source must be
    INCREMENTED, not rebuilt. The run's new blocks are
    APPENDED during the run; at the end, the LAST occurrence of
    each FEATURE_ID wins (a re-measured analysis
    REPLACES its old blocks) and the spectra of the analyses of the
    OTHER folders - not re-measured - are
    KEPT (same logic as the UV MGF). Returns the block count,
    0 on failure (the run never dies)."""
    try:
        ordres, blocs = [], {}
        with open(path, "r", encoding="utf-8") as f:
            fid, courant = None, None
            for ligne in f:
                ligne = ligne.rstrip("\n")
                if ligne.startswith("BEGIN IONS"):
                    fid, courant = "", [ligne]
                elif ligne.startswith("END IONS") and courant:
                    courant.append(ligne)
                    if fid:
                        if fid not in blocs:
                            ordres.append(fid)
                        blocs[fid] = courant
                    fid, courant = None, None
                elif courant is not None:
                    courant.append(ligne)
                    if ligne.startswith("FEATURE_ID="):
                        fid = ligne.split("=", 1)[1].strip()
        with open(path, "w", encoding="utf-8") as f:
            for fid in ordres:
                f.write("\n".join(blocs[fid]) + "\n\n")
        return len(ordres)
    except OSError:
        return 0


def ecrire_mgf(path, cible, r, composite=True, analyse=""):
    blocs = []
    cas = (cible.get("cas") or "").strip() or cible["feature_id"]
    scans_par = r.get("scans_par_energie") or {}

    if INTENSITE_MIN_MS2 > 0:
        n_bruit = sum(1 for lst in r["energies"].values()
                      for peaks in lst for _mz, it in peaks
                      if it <= INTENSITE_MIN_MS2)
        if n_bruit:
            print('  MGF noise (%s): %d ion(s) at floor intensity'
                  ' (<= %g) removed before summing'
                  % (cible['name'], n_bruit, INTENSITE_MIN_MS2))

    def scans_txt(energies):
        nums = sorted({int(n) for ce in energies
                       for n in scans_par.get(ce, []) if n is not None})
        return ";".join(str(n) for n in nums)

    base = {
        "PEPMASS": fmt(cible["mz_theo"]),
        "CHARGE": "1",
        "ION": cible['adduct'],
        "CAS": cas,
        "RTINSECONDS": "%.1f" % (r.get("tr_min", 0) * 60),
        "INCHIKEY": cible.get("inchikey", ""),
        "SMILES": cible.get("smiles", ""),
        "INSTRUMENT": "Bruker impact II Q-ToF, ESI, CID",
    }
    precur_mz = cible["mz_theo"]
    n_chim = sum(1 for lst in r["energies"].values()
                 for peaks in lst
                 for mz, _it in peaks
                 if mz > precur_mz + PRECURSEUR_FILTRE_DA)
    if n_chim:
        print('  MGF chimeric ions (%s): %d ion(s) ABOVE the'
              ' precursor %.4f removed (co-isolated ions: weak'
              ' MS signal / other compounds eluting)'
              % (cible['name'], n_chim, precur_mz))
        dire('  ! %s : %d ion(s) MS2 CHIMÉRIQUES au-dessus du'
             ' précurseur %.4f retirés du MGF (co-isolation :'
             ' MS faible / autre composé co-éluant)'
             % (cible['name'], n_chim, precur_mz))
    for ce in sorted(r["energies"]):
        spectres = r["energies"][ce]
        peaks = sommer_spectres(spectres, precursor_mz=precur_mz)
        if not peaks:
            continue
        attrs = dict(base)
        ce_str = etiquette_energie(ce)
        attrs["FEATURE_ID"] = ((cas, cible['polarity'], analyse,
                                cible['adduct'], ce_str)
                               if analyse else
                               (cas, cible['polarity'],
                                cible['adduct'], ce_str))
        attrs["FEATURE_ID"] = "_".join(attrs["FEATURE_ID"])
        attrs["SCANS"] = scans_txt([ce])
        attrs["NAME"] = "%s | %s | %s eV" % (
            cible['name'], cible['adduct'], ce_str)
        attrs["COLLISION_ENERGY"] = ce_str
        attrs["SPECTRUM"] = "energy_sum"
        attrs["TITLE"] = '%s (energy %s eV, %d scans)'
        attrs["TITLE"] = attrs["TITLE"] % (
            attrs["NAME"], ce_str, len(spectres))
        blocs.append((attrs, peaks))

    if composite and len(blocs) > 1:
        peaks = fusionner_energies(r["energies"],
                                   precursor_mz=precur_mz)
        attrs = dict(base)
        attrs["FEATURE_ID"] = ((cas, cible['polarity'], analyse,
                                cible['adduct'], "composite")
                               if analyse else
                               (cas, cible['polarity'],
                                cible['adduct'], "composite"))
        attrs["FEATURE_ID"] = "_".join(attrs["FEATURE_ID"])
        attrs["SCANS"] = scans_txt(list(r["energies"]))
        attrs["NAME"] = "%s | %s | composite" % (
            cible['name'], cible['adduct'])
        attrs["COLLISION_ENERGY"] = 'composite (sum of energies)'
        attrs["SPECTRUM"] = "consensus"
        n_scans = len([n for ce in r["energies"]
                       for n in scans_par.get(ce, [])
                       if n is not None])
        attrs["TITLE"] = ("%s (consensus: sum of %d scans "
                          "over %d energies)"
                          % (attrs["NAME"], n_scans,
                             len(r["energies"])))
        blocs.append((attrs, peaks))

    with open(path, "a", encoding="utf-8") as f:
        for attrs, peaks in blocs:
            f.write("BEGIN IONS\n")
            for k, v in attrs.items():
                f.write("%s=%s\n" % (k, v))
            for mz, it in peaks:
                f.write("%s %.1f\n" % (fmt(mz), it))
            f.write("END IONS\n\n")
    return len(blocs)


def lire_uv_mgf(path):
    blocs = {}
    if not os.path.exists(path):
        return blocs
    fid, acq, courant = None, None, []
    try:
        with open(path, "r", encoding="utf-8") as f:
            for ligne in f:
                ligne = ligne.rstrip("\n")
                if ligne.startswith("BEGIN COMPOUND"):
                    fid, acq, courant = "", "", [ligne]
                elif ligne.startswith("END COMPOUND") and courant:
                    courant.append(ligne)
                    blocs[(fid, acq)] = courant
                    fid, acq, courant = None, None, []
                elif courant is not None:
                    courant.append(ligne)
                    if ligne.startswith("FEATURE_ID="):
                        fid = ligne.split("=", 1)[1].strip()
                    elif ligne.startswith("ACQUISITION="):
                        acq = ligne.split("=", 1)[1].strip()
    except OSError:
        return {}
    return blocs


def ecrire_uv_mgf(nouveaux):
    if not nouveaux:
        return 0
    blocs = (lire_uv_mgf(UV_MGF) if os.path.exists(UV_MGF)
             else lire_uv_mgf(LEGACY_UV_MGF))
    for b in nouveaux:
        blocs[(b["feature_id"], b["acquisition"])] = b["lignes"]
    # zero-intensity points are no longer stored - each spectrum
    # line carries its explicit wavelength
    # (" lambda intensity "), so an ABSENT point reads as
    # zero intensity: no information lost, lighter
    # file. The filter ALSO applies to re-read old blocks:
    # the existing UV MGF is migrated (lightened) by the next run that amends
    # it; NEW zeros are already excluded by bloc_uv_mgf.
    n_zeros = 0
    try:
        with open(UV_MGF, "w", encoding="utf-8") as f:
            for lignes in blocs.values():
                filtrees = []
                for l in lignes:
                    if _UV_LIGNE_NULLE.match(l):
                        n_zeros += 1
                        continue
                    filtrees.append(l)
                f.write("\n".join(filtrees) + "\n\n")
        if n_zeros:
            print('  %d zero-intensity UV line(s) dropped '
                  '(an absent point reads as 0)'
                  % n_zeros)
    except OSError as e:
        print('  ! %s not written (%s): file open/locked?'
              % (os.path.basename(UV_MGF), e))
        return 0
    return len(blocs)


def bloc_uv_mgf(feature_id, nom, acquisition, rt_min, lmax, norm):
    tete = ["BEGIN COMPOUND",
            "NAME=%s" % (nom or feature_id),
            "FEATURE_ID=%s" % feature_id,
            "ACQUISITION=%s" % (acquisition or ""),
            "RTINSECONDS=%.1f" % ((rt_min or 0.0) * 60.0),
            "LMAX=%s" % (lmax or "")]
    # only NON-ZERO intensity points are written
    # (%.4f rounding: values < 0.00005 fall to 0.0000
    # and are excluded); the maximum's point (1.0000) is always
    # kept - the spectrum is never empty.
    spectre = ["%d %.4f" % (lam, a) for lam, a in norm
               if round(a, 4) > 0.0]
    return {"feature_id": feature_id, "acquisition": acquisition or "",
            "lignes": tete + spectre + ["END COMPOUND"]}


def fragments_defaut_suspects(top):
    'MS2 anti-noise heuristic: an ionic C/H/O fragment has a\n    POSITIVE, small mass defect (decimal part of m/z). On the measured\n    bank, all 255 fragments of the clean lines have a defect between\n    +0.00002 and +0.0007 times m/z; the noise of weak-adduct MS2\n    (e.g. formate) mostly gives NEGATIVE (chemically impossible) or\n    very large defects. A fragment whose defect falls outside\n    [0; 0.0008*m/z] is counted suspect; if MORE than half of the top\n    fragments are suspect, the spectrum is noise -> quality C.'
    n = 0
    for m, _it, _pct in top:
        if m and m > 0:
            defaut = m - round(m)
            if defaut < 0.0 or defaut > 0.0008 * m:
                n += 1
    return n


def note_qualite(r, energies):
    if "tr_min" not in r or not r["energies"]:
        return "C"
    n_frag_max = max(len(p) for lst in r["energies"].values() for p in [lst[0]])
    if len(energies) >= 3 and n_frag_max >= 5:
        return "A"
    return "B"


def requete_url(url, binaire=False, source="PubChem", tentatives=2):
    """Generic GET (): BROWSER User-Agent -
    LIPID MAPS refuses clients without a readable UA; timeout 20 s;
    2 attempts. 404 -> EMPTY (not found, to be distinguished from None =
    source UNREACHABLE after exhausting the attempts)."""
    ua = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
          "AppleWebKit/537.36 (KHTML, like Gecko) "
          "Chrome/124.0 Safari/537.36 standards_bank_extraction/%s"
          % VERSION_SCRIPT)
    for i in range(tentatives):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": ua})
            with urllib.request.urlopen(req, timeout=20) as rep:
                return rep.read() if binaire \
                    else rep.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return b"" if binaire else ""
            if i + 1 < tentatives:
                time.sleep(1.5)
        except Exception:
            if i + 1 < tentatives:
                time.sleep(1.5)
    print("  ! %s injoignable (internet ?) : %s" % (source, url))
    return None


def requete_post(url, donnees, source="PubChem",
                 tentatives=1):
    """Generic POST (): PubChem identity resolution
    by SMILES (fastidentity). Returns the response
    text, "" on 404, None if the source is unreachable after
    the attempts. NEVER raises."""
    ua = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
          "AppleWebKit/537.36 (KHTML, like Gecko) "
          "Chrome/124.0 Safari/537.36 standards_bank_extraction/%s"
          % VERSION_SCRIPT)
    for i in range(tentatives):
        try:
            req = urllib.request.Request(
                url, data=urllib.parse.urlencode(
                    donnees).encode("utf-8"),
                headers={"User-Agent": ua})
            with urllib.request.urlopen(req, timeout=20) as rep:
                return rep.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return ""
            if i + 1 < tentatives:
                time.sleep(1.5)
        except Exception:
            if i + 1 < tentatives:
                time.sleep(1.5)
    print("  ! %s injoignable (internet ?) : %s" % (source, url))
    return None


def identite_pubchem(smiles):
    """PubChem CID of a SMILES (fastidentity identity search,
    same_connective, POST; the server REFUSES multi-SMILES batches -
    error 500, tested on 28/10/2026: one request per SMILES,
    ~0.4 s). Returns an int or None; NEVER raises."""
    txt = requete_post(
        "%s/compound/fastidentity/smiles/cids/JSON"
        "?IdentityType=same_connective" % PUBCHEM_BASE,
        {"smiles": smiles})
    if not txt:
        return None
    try:
        d = json.loads(txt)
        cids = (d.get("IdentifierList") or {}).get("CID") or []
        return int(cids[0]) if cids else None
    except (ValueError, KeyError, IndexError, TypeError):
        return None


def requete_pubchem(chemin, binaire=False, tentatives=2):
    return requete_url("%s/%s" % (PUBCHEM_BASE, chemin),
                       binaire=binaire, source="PubChem",
                       tentatives=tentatives)


def cas_valide(txt):
    return bool(re.match(r"^\d{2,7}-\d{2,3}-\d$", (txt or "").strip()))


def charger_provenance():
    """reads standards_provenance.csv (OPTIONAL file, to be
    placed next to the script): one line per commercial standard,
    columns cas; name; status; provider; provider_ref;
    producer_lot_purity; documentation. Returns a dict
    {CAS: {provider, provider_ref, producer_lot_purity}} or {} if
    the file is absent (no error: the bank works
    without it, the 3 columns then stay empty)."""
    prov = {}
    if not os.path.exists(PROVENANCE_CSV):
        dire('  ! %s ABSENT -> provider/provider_ref/'
             'producer_lot_purity left EMPTY '
             '(deposit the file next to the script to fill them)'
             % os.path.basename(PROVENANCE_CSV))
        return prov
    try:
        rows = lire_csv(PROVENANCE_CSV)
    except (ValueError, OSError) as e:
        dire('  ! %s unreadable (%s) -> provenance columns '
             'left EMPTY'
             % (os.path.basename(PROVENANCE_CSV), e))
        return prov
    n_lus = 0
    for row in rows:
        cas = (row.get("cas") or "").strip()
        if not cas_valide(cas):
            continue
        prov.setdefault(cas, {})
        for c in ("provider", "provider_ref",
                  "producer_lot_purity", "status"):
            v = (row.get(c) or "").strip()
            if v:
                prov[cas].setdefault(c, v)
        n_lus += 1
    dire('  Provenance file %s read: %d standards'
         % (os.path.basename(PROVENANCE_CSV), n_lus))
    return prov


def completer_master_provenance(master, prov):
    """fills the provider / provider_ref /
    producer_lot_purity columns of the master by CAS match with the
    provenance file. A value ALREADY present in the master
    (manual entry) is KEPT: the file never overwrites it.
    Returns (master, number of filled rows)."""
    if not prov or not master:
        return master, 0
    n_remplis = 0
    for row in master:
        cas = (row.get(COL["cas"]) or "").strip()
        if not cas_valide(cas):
            cas = (row.get(COL["feature_id"]) or "").strip()
        if not cas_valide(cas) or cas not in prov:
            continue
        modifie = False
        for c in ("provider", "provider_ref",
                  "producer_lot_purity"):
            cle = COL[c]
            if not (row.get(cle) or "").strip() \
                    and (prov[cas].get(c) or "").strip():
                row[cle] = prov[cas][c]
                modifie = True
        if modifie:
            n_remplis += 1
    if n_remplis:
        dire('  Provenance: %d master line(s) completed '
             '(provider / provider_ref / producer_lot_purity)'
             % n_remplis)
    return master, n_remplis


def cids_pubchem(nom):
    txt = requete_pubchem("compound/name/%s/cids/TXT"
                          % urllib.parse.quote(str(nom).strip()))
    if txt is None:
        return None
    cids = []
    for ligne in txt.splitlines():
        if ligne.strip().isdigit():
            cids.append(int(ligne.strip()))
        if len(cids) >= 5:
            break
    return cids


def proprietes_pubchem(cid):
    txt = requete_pubchem(
        "compound/cid/%d/property/InChIKey,IsomericSMILES,SMILES,"
        "MolecularFormula,MolecularWeight,MonoisotopicMass,IUPACName,"
        "Title/JSON" % cid)
    if txt is None:
        return None
    try:
        p = json.loads(txt)["PropertyTable"]["Properties"][0]
    except (ValueError, KeyError, IndexError):
        return {}
    masse = p.get("MonoisotopicMass")
    if masse is None:
        masse = p.get("MolecularWeight")
    try:
        masse = float(masse)
    except (TypeError, ValueError):
        masse = None
    return {
        "cid": cid,
        "inchikey": p.get("InChIKey", ""),
        "smiles": p.get("SMILES", "") or p.get("IsomericSMILES", "")
                  or p.get("ConnectivitySMILES", ""),
        'formula': p.get("MolecularFormula", ""),
        'mass': masse,
        "iupac": p.get("IUPACName", ""),
        'name': p.get("Title", ""),
    }


def proprietes_chebi(cle):
    """ChEBI (EBI) - 1st FALLBACK when PubChem does not know the
    compound. API tested for real on 27/10/2026: es_search accepts
    the NAME or the CAS; among the first 5 results we take the
    1st with a formula (a "stars" 3 result, hand-curated, takes
    priority); monoisotopicmass WINS over mass (average - would be
    rejected by the 0.01 Da guard). Returns: dict / {} (not
    found) / None (unreachable)."""
    url = "%s/es_search/?term=%s&size=5" % (
        CHEBI_BASE, urllib.parse.quote(str(cle).strip()))
    txt = requete_url(url, source="ChEBI")
    if txt is None:
        return None
    try:
        d = json.loads(txt)
    except (ValueError, TypeError):
        return {}
    resultats = [r.get("_source", {}) or {}
                 for r in (d.get("results", [])
                           if isinstance(d, dict) else [])
                 if isinstance(r, dict)]
    avec = [r for r in resultats if r.get("formula")]
    if not avec:
        return {}
    choisis = next((r for r in avec if r.get("stars") == 3), avec[0])
    masse = (choisis.get("monoisotopicmass")
             or choisis.get("mass"))
    try:
        masse = float(str(masse).replace(",", "."))
    except (TypeError, ValueError):
        masse = None
    return {
        "cid": None,
        "inchikey": choisis.get("inchikey", ""),
        "smiles": choisis.get("smiles", ""),
        "formula": choisis.get("formula", ""),
        "mass": masse,
        "iupac": "",
        "name": (choisis.get("ascii_name")
                 or choisis.get("name", "")),
        "source": "ChEBI (%s)"
                  % choisis.get("chebi_accession", "?"),
    }


def proprietes_lipidmaps(cle):
    """LIPID MAPS - 2nd fallback, USEFUL FOR LIPIDS (flavonoids
    are not there). REST /compound/name/<key>/all/json;
    object OR array response depending on the result count, variable
    wrapper keys -> TOLERANT parsing (case,
    spaces/underscores/dashes ignored); exactmass = mono-
    isotopic mass. No CAS entry in this API (a CAS
    fails cleanly as " not found "). Returns: dict / {} /
    None."""
    url = "%s/compound/name/%s/all/json" % (
        LIPIDMAPS_BASE, urllib.parse.quote(str(cle).strip()))
    txt = requete_url(url, source="LIPID MAPS")
    if txt is None:
        return None
    try:
        d = json.loads(txt)
    except (ValueError, TypeError):
        return {}
    if isinstance(d, dict):
        d = [d]
    if not isinstance(d, list):
        return {}
    for s in d:
        if not isinstance(s, dict):
            continue
        cles = {str(k).strip().lower().replace(" ", "")
                .replace("_", "").replace("-", ""): v
                for k, v in s.items()}
        if not (cles.get("formula") or cles.get("exactmass")):
            continue
        masse = cles.get("exactmass") or cles.get("mass")
        try:
            masse = float(str(masse).replace(",", "."))
        except (TypeError, ValueError):
            masse = None
        return {
            "cid": None,
            "inchikey": cles.get("inchikey", ""),
            "smiles": cles.get("smiles", ""),
            "formula": cles.get("formula", ""),
            "mass": masse,
            "iupac": cles.get("systematicname", ""),
            "name": cles.get("name", ""),
            "source": "LIPID MAPS (%s)"
                      % (cles.get("lmid") or "?"),
        }
    return {}


def proprietes_wikidata(cle):
    """Wikidata, 4th FALLBACK source () -
    the semantic web's AGGREGATOR: it links PubChem (P662),
    ChEBI (P683), CAS (P231), ChemSpider (P661) and hosts
    LOTUS; queried in SPARQL (query.wikidata.org), by CAS
    (P231) when the key is a valid CAS, else by NAME (label or
    EN alias). Fetches formula (P274), InChIKey (P235), SMILES
    (P233) and mass (P2067) - CAREFUL: P2067 is often the
    AVERAGE mass on Wikidata, so the +/-0.01 Da guard
    rejects it when the master already knows its mono mass; it
    only fills a master WITHOUT mass (same logic as
    PubChem's MolecularWeight fallback). Returns: dict /
    {} (not found) / None (unreachable)."""
    k = str(cle).strip()
    if cas_valide(k):
        motif = '?item wdt:P231 "%s".' % k
    else:
        nom_q = k.replace('"', '\\"')
        motif = ('{ ?item rdfs:label "%s"@en. } '
                 'UNION { ?item skos:altLabel "%s"@en. }'
                 % (nom_q, nom_q))
    requete = (
        'SELECT ?item ?itemLabel ?formula ?inchikey '
        '?smiles ?mass WHERE { %s '
        'OPTIONAL { ?item wdt:P274 ?formula. } '
        'OPTIONAL { ?item wdt:P235 ?inchikey. } '
        'OPTIONAL { ?item wdt:P233 ?smiles. } '
        'OPTIONAL { ?item wdt:P2067 ?mass. } '
        'SERVICE wikibase:label { bd:serviceParam '
        'wikibase:language "en". } } LIMIT 5' % motif)
    url = (WIKIDATA_SPARQL + "?format=json&query="
           + urllib.parse.quote(requete))
    txt = requete_url(url, source="Wikidata")
    if txt is None:
        return None
    try:
        d = json.loads(txt)
    except (TypeError, ValueError):
        return {}
    liaisons = []
    if isinstance(d, dict):
        res = d.get("results") or {}
        if isinstance(res, dict):
            liaisons = res.get("bindings") or []
    for b in liaisons:
        if not isinstance(b, dict):
            continue

        def val(champ):
            v = b.get(champ)
            if isinstance(v, dict):
                return str(v.get("value") or "")
            return ""
        formula = val("formula")
        mass_txt = val("mass")
        if not formula and not mass_txt:
            continue
        try:
            masse = (float(str(mass_txt).replace(",", ".")
                           .lstrip("+")) if mass_txt else None)
        except ValueError:
            masse = None
        qid = ""
        m = re.search(r"(Q\d+)$", val("item"))
        if m:
            qid = m.group(1)
        return {"cid": None, "inchikey": val("inchikey"),
                "smiles": val("smiles"), "formula": formula,
                "mass": masse, "iupac": "",
                "name": val("itemLabel"),
                "source": "Wikidata (%s)" % (qid or "unknown")}
    return {}


def remplir_si_vide(row, colonne, valeur):
    if valeur and not (row.get(colonne) or "").strip():
        row[colonne] = valeur
        return True
    return False


def note_solvant(tr_min):
    """Master note when the final RT lies in the SOLVENT FRONT
    zone (< SEUIL_SOLVANT_MIN): a compound does not elute at
    1-2 min from a C18 column - a " peak " measured there is almost
    always a failed injection, an unretained compound or in-source
    fragmentation (isorhamnetin real case 26/10/2026:
    RT 1.97 min, quality C, 0 MS2 fragments). Returns the note or
    None. The quality is NOT changed: the note + the warning
    are enough to flag the run to verify."""
    if tr_min >= SEUIL_SOLVANT_MIN:
        return None
    return ('RT %.2f min = SOLVENT FRONT suspected (failed injection'
            ' or compound not retained) — check this run' % tr_min)


def zone_reequilibrage(methode_txt):
    """Gradient RE-EQUILIBRATION zone at the end of the run:
    nothing ever elutes there - a UV " peak " there is the system
    peak of the return to the initial %B (acids real case of run
    260123: noise XICs anchored on the wash UV peak at ~19 min). Parses the
    decoded method summary (" gradient 0.000 min 2.0 %B, ... ")
    and returns (start, end) = (return to the initial %B after the
    max plateau, last gradient point), or None if the method is
    absent, unreadable or without a return to the initial %B."""
    if not methode_txt:
        return None
    m = re.search(r'gradient\s+([^;]+)', methode_txt)
    if not m:
        return None
    paliers = re.findall(
        r'(\d+(?:[.,]\d+)?)\s*min\s+(\d+(?:[.,]\d+)?)\s*%B',
        m.group(1))
    if len(paliers) < 2:
        return None
    pts = [(float(t.replace(",", ".")), float(p.replace(",", ".")))
           for t, p in paliers]
    pct_initial = pts[0][1]
    i_max = max(range(len(pts)), key=lambda i: pts[i][1])
    retour = None
    for t, p in pts[i_max + 1:]:
        if p <= pct_initial:
            retour = t
            break
    fin = max(t for t, _p in pts)
    if retour is None or fin <= retour:
        return None
    return (retour, fin)


def pic_uv_systeme(t_min, zone_reeq):
    """Cause when the given UV peak is a SYSTEM PEAK: nothing
    ever elutes there - solvent front at the start of the run or
    gradient re-equilibration zone at the end of the run (malic
    acid of run 260123: UV trough at 1.8 min + wash peak at
    19 min, the real compound being invisible in UV and clear in
    MS at 133.0143). Returns the cause (text) or None."""
    if t_min < SEUIL_SOLVANT_MIN:
        return 'solvent front (< %.2f min)' % SEUIL_SOLVANT_MIN
    if zone_reeq is not None and zone_reeq[0] <= t_min <= zone_reeq[1]:
        return ('gradient re-equilibration (%.2f-%.2f min)'
                % (zone_reeq[0], zone_reeq[1]))
    return None


def ajouter_note(row, texte):
    if not texte:
        return
    existant = (row.get(COL["notes"]) or "").strip()
    if texte in existant:
        return
    row[COL["notes"]] = (existant + " ; " if existant else "") + texte


def completer_master_pubchem(master, fichiers):
    if not COMPLETER_IDENTITE or not master:
        return master, 0
    cache = {}
    if os.path.exists(CACHE_PUBCHEM):
        try:
            with open(CACHE_PUBCHEM, "r", encoding="utf-8") as f:
                cache = json.load(f)
        except (ValueError, OSError):
            cache = {}
    # CASCADE of sources: PubChem then ChEBI
    # then LIPID MAPS. An UNREACHABLE source is skipped for the
    # REST of the run (sources_hs); offline mode only activates
    # when ALL the sources are dead (PubChem down but
    # ChEBI alive = the cascade keeps working).
    etat = {"modifie": False, "hors_ligne": False,
            "sources_hs": set()}

    def interroger(cle):
        k = str(cle).strip().lower()
        if k in cache:
            return cache[k]
        if etat["hors_ligne"]:
            return {}
        props = {}
        if "PubChem" not in etat["sources_hs"]:
            cids = cids_pubchem(k)
            if cids is None:
                etat["sources_hs"].add("PubChem")
            elif cids:
                props = proprietes_pubchem(cids[0]) or {}
                if props:
                    props["source"] = "PubChem"
        if not props and "ChEBI" not in etat["sources_hs"]:
            secours = proprietes_chebi(k)
            if secours is None:
                etat["sources_hs"].add("ChEBI")
            elif secours:
                props = secours
        if not props and "LIPID MAPS" not in etat["sources_hs"]:
            secours = proprietes_lipidmaps(k)
            if secours is None:
                etat["sources_hs"].add("LIPID MAPS")
            elif secours:
                props = secours
        if not props and "Wikidata" not in etat["sources_hs"]:
            secours = proprietes_wikidata(k)
            if secours is None:
                etat["sources_hs"].add("Wikidata")
            elif secours:
                props = secours
        if not props and len(etat["sources_hs"]) >= 4:
            etat["hors_ligne"] = True
        cache[k] = props
        etat["modifie"] = True
        return props

    if COMPLETER_STRUCTURES:
        try:
            os.makedirs(DOSSIER_STRUCTURES, exist_ok=True)
        except OSError as e:
            print('  ! structures folder unavailable (%s) -> no '
                  "de PNG" % e)
    cas_fichiers = {}
    for f in fichiers:
        cas = parse_nom_fichier(f)["cas"]
        if cas_valide(cas):
            cas_fichiers.setdefault(cas, os.path.basename(f))
    n_comp = 0
    n_png = 0
    cas_vus = set()
    for row in master:
        fid = (row.get(COL["feature_id"]) or "").strip()
        cas = (row.get(COL["cas"]) or "").strip()
        if not cas_valide(cas) and cas_valide(fid):
            cas = fid
        if cas:
            cas_vus.add(cas)
        if all((row.get(c) or "").strip()
               for c in (COL['name'], COL["inchikey"], COL["smiles"],
                         COL['formula'], COL["iupac"], COL['mass'])):
            continue
        termes = []
        if cas:
            termes.append(cas)
        nom = (row.get(COL['name']) or "").strip()
        if nom and nom.lower() != cas.lower():
            termes.append(nom)
        props = {}
        for term in termes:
            props = interroger(term)
            if props:
                break
        if not props:
            if termes and not etat["hors_ligne"]:
                print('  ! %s: not found on PubChem/ChEBI/'
                      'LIPID MAPS/Wikidata (%s)'
                      % (fid or nom, ", ".join(termes)))
                ajouter_note(row, 'not found on PubChem/ChEBI/'
                             'LIPID MAPS/Wikidata (%s) '
                             '-> fill in manually'
                             % ", ".join(termes))
            continue
        masse_txt = (row.get(COL['mass']) or "").replace(",", ".")
        try:
            m_master = float(masse_txt)
        except ValueError:
            m_master = 0.0
        origine = props.get("source", "PubChem")
        if (m_master > 0 and props.get('mass')
                and abs(m_master - props['mass']) > MASSE_ECART_DA):
            print('  ! %s: master mass %.4f != %s %.4f -> CAS '
                  'questionable, identity NOT auto-completed '
                  '(check CAS %s or fill in manually)'
                  % (fid, m_master, origine, props['mass'],
                     cas or termes[0]))
            ajouter_note(row, 'Questionable CAS: master mass %.4f != '
                         '%s %.4f -> identity NOT auto-completed '
                         '(check CAS %s)'
                         % (m_master, origine, props['mass'],
                            cas or termes[0]))
            continue
        remplis = []
        if remplir_si_vide(row, COL['name'], props.get('name')):
            remplis.append('name')
        if remplir_si_vide(row, COL["inchikey"], props.get("inchikey")):
            remplis.append("InChIKey")
        if remplir_si_vide(row, COL["smiles"], props.get("smiles")):
            remplis.append("SMILES")
        if remplir_si_vide(row, COL['formula'], props.get('formula')):
            remplis.append('formula')
        if remplir_si_vide(row, COL["iupac"], props.get("iupac")):
            remplis.append("IUPAC")
        if props.get('mass') and m_master <= 0:
            row[COL['mass']] = "%.4f" % props['mass']
            remplis.append('mass')
        png = os.path.join(DOSSIER_STRUCTURES,
                           "%s.png" % (fid or cas))
        if COMPLETER_STRUCTURES:
            if (not os.path.exists(png) and props.get("cid")
                    and not etat["hors_ligne"]):
                brut = requete_pubchem(
                    "compound/cid/%d/PNG?image_size=500x500"
                    % props["cid"], binaire=True)
                if brut:
                    try:
                        with open(png, "wb") as f:
                            f.write(brut)
                        n_png += 1
                    except OSError as e:
                        print('  ! PNG %s not written (%s)'
                              % (os.path.basename(png), e))
            if os.path.exists(png):
                row[COL["structure_png"]] = png
        if remplis:
            n_comp += 1
            print('  %s %s: %s completed'
                  % (props.get("source", "PubChem"), fid or cas,
                     ", ".join(remplis)))
    for cas, f in sorted(cas_fichiers.items()):
        if cas not in cas_vus:
            print('  ! CAS %s (%s) not in the bank after the automatic'
                  ' addition (no POS/NEG in the name?) -> not'
                  ' measured' % (cas, f))
    if etat["modifie"]:
        try:
            with open(CACHE_PUBCHEM, "w", encoding="utf-8") as f:
                json.dump(cache, f, indent=1, sort_keys=True)
        except OSError as e:
            print('  ! web sources cache not written: %s' % e)
    if n_png:
        print('  PNG structures downloaded: %d (folder %s)'
              % (n_png, DOSSIER_STRUCTURES))
    return master, n_comp


def ajouter_composes_dossier(master, fichiers,
                             polarites_detectees=None):
    """NEW COMPOUNDS OF THE FOLDER (- feedback from the real
    run: 117 flavonoid files
    (bank of 2 molecules at the outset) given a bank of 2
    molecules -> " CAS xxx missing from
    master " and 0 measured standard). A CAS from the FILE NAMES
    absent from the bank is ADDED AUTOMATICALLY to the master (one
    line per polarity, default adducts) instead of being ignored:
    its identity is completed right after by the web cascade
    (PubChem/ChEBI/LIPID MAPS/Wikidata), then the compound is MEASURED like
    the others. A name without a CAS is silently ignored (blank,
    control files); a name without POS/NEG is no longer a
    rejection IF `polarites_detectees` provides the scans' REAL
    polarities (dict {file: [POS/NEG...]}): one line is created
    per detected polarity. Returns
    (master, number of added lines) - the master is NOT written
    here: the end-of-run write takes care of it (in preview nothing
    is written, as always)."""
    # BANK MEMBERSHIP IS BY (CAS, POLARITY),
    # not by CAS alone: in the real run of 28/10 (version u), the
    # 30 POS files of luteolin/acacetin/catechin/vitexin/
    # vit-2-rham/lut-7-glucuronid (analyses 22481-22515) showed
    # " 0 standard(s) " ALTHOUGH THE DATA EXISTED - the
    # compounds were already in the bank in NEG, so the
    # " cas in cas_banque " test refused to add the POS lines.
    cas_banque = {((r.get(COL["cas"]) or "").strip(),
                   (r.get(COL["polarity"]) or "POS").strip().upper())
                  for r in master}
    vus, lignes_nouv = set(), []
    for f in fichiers:
        base = os.path.basename(f.replace("\\", "/"))
        infos = parse_nom_fichier(base)
        cas = (infos.get("cas") or "").strip()
        mel = (infos.get("melange") or "").strip().upper()
        # MIXTURE FILE (MX_xxx, e.g. " NEG_MX_014_STD_1_28994.d "
        # (neutral example)): no CAS in the name, the expected CAS
        # values come
        # from melanges.csv (table_melanges); ALL the compounds of the
        # mixture are measurable standards
        cas_liste = [cas] if cas else []
        if not cas_liste and mel:
            cas_liste = table_melanges(
                os.path.dirname(os.path.abspath(f))).get(mel, [])
            if cas_liste:
                print('  ! %s: mixture %s -> %d compound(s) expected:'
                      ' %s' % (base, mel, len(cas_liste),
                               ", ".join(cas_liste)))
        if not cas_liste:
            continue
        pol = (infos.get("polarity") or "").strip().upper()
        for cas in cas_liste:
            # name WITHOUT POS/NEG: the scans' REAL
            # polarities (dict {file: polarities}) create the lines
            if pol not in ("POS", "NEG"):
                pols_48 = set()
                for cle, vals in (polarites_detectees or {}).items():
                    base_cle = os.path.basename(
                        str(cle).replace("\\", "/"))
                    if base_cle == base:
                        pols_48.update(v for v in vals
                                       if v in ("POS", "NEG"))
                if not pols_48:
                    continue
                for pol_48 in sorted(pols_48):
                    if ((cas, pol_48) in cas_banque
                            or (cas, pol_48) in vus):
                        continue
                    vus.add((cas, pol_48))
                    lignes_nouv.append({
                        "feature_id": cas, "name": "", "formula": "",
                        "exact_mass": "", "inchikey": "",
                        "smiles": "", "cas": cas,
                        "adduct": ";".join(
                            adduits_pol(pol_48)),
                        "polarity": pol_48,
                    })
                continue
            if (cas, pol) in cas_banque or (cas, pol) in vus:
                continue
            vus.add((cas, pol))
            lignes_nouv.append({
                "feature_id": cas, "name": "", "formula": "",
                "exact_mass": "", "inchikey": "", "smiles": "",
                "cas": cas,
                        "adduct": ";".join(adduits_pol(pol)),
                "polarity": pol,
            })
            print('  ! %s: CAS %s NOT in the bank -> compound ADDED'
                  ' automatically (identity completed via the web'
                  ' sources)' % (base, cas))
    master.extend(lignes_nouv)
    return master, len(lignes_nouv)


def generer_master_initial(fichiers):
    vus, lignes, ordre = set(), [], []
    for f in fichiers:
        base = os.path.basename(f.replace("\\", "/"))
        infos = parse_nom_fichier(base)
        cas = (infos.get("cas") or "").strip()
        mel = (infos.get("melange") or "").strip().upper()
        cas_liste = [cas] if cas else []
        if not cas_liste and mel:
            # MX_xxx mixture file: all the mixture's CAS
            # (melanges.csv) enter the generated master
            cas_liste = table_melanges(
                os.path.dirname(os.path.abspath(f))).get(mel, [])
        if not cas_liste:
            print('  ! no CAS at the start of the name -> not added to '
                  'the generated master (fill in manually): %s' % base)
            continue
        pol = (infos.get('polarity') or "").strip().upper()
        if pol not in ("POS", "NEG"):
            print('  ! polarity (POS/NEG) not found in the name -> '
                  'not added to the generated master: %s' % base)
            continue
        for cas in cas_liste:
            cle = (cas, pol)
            if cle in vus:
                continue
            vus.add(cle)
            if cas not in ordre:
                ordre.append(cas)
            adduits = ";".join(adduits_pol(pol))
            lignes.append({
                "feature_id": cas, 'name': "", 'formula': "",
                'exact_mass': "", "inchikey": "", "smiles": "",
                "cas": cas, 'adduct': adduits, 'polarity': pol,
            })
    lignes.sort(key=lambda r: (ordre.index(r["feature_id"]),
                                0 if r['polarity'] == "NEG" else 1))
    champs = ["feature_id", 'name', 'formula', 'exact_mass',
              "inchikey", "smiles", "cas", 'adduct', 'polarity']
    with open(MASTER_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=champs, delimiter=";")
        w.writeheader()
        w.writerows(lignes)
    dire('Master automatically generated: %s (%d lines) — identity '
         'completed via the web sources '
         '(PubChem/ChEBI/LIPID MAPS/Wikidata) '
         'then TO BE CHECKED (amend manually if a CAS points to a '
         'wrong record)'
         % (os.path.basename(MASTER_CSV), len(lignes)))
    return lignes


def adduit_mesure(row):
    try:
        mz = float((row.get(COL['measured_mz']) or "").replace(",", "."))
        masse = float((row.get(COL['mass']) or "").replace(",", "."))
    except ValueError:
        return ""
    meilleur, ecart = "", None
    for a in (row.get(COL['adduct']) or "").split(";"):
        a = a.strip()
        if not a:
            continue
        mz_t = masse_theorique(masse, a) if a in ADDUITS else None
        if mz_t and (ecart is None or abs(mz - mz_t) < ecart):
            meilleur, ecart = a, abs(mz - mz_t)
    return meilleur


def analyse_fiable(row):
    """True if the analysis can count in the synthesis
    averages: NOT a solvent front (SOLVENT FRONT note in the
    master, or RT < SEUIL_SOLVANT_MIN). Detections of a MeOH
    blank or of a failed injection at 1-2 min must NEVER
    skew the mean RT / variation of a compound."""
    if "SOLVENT FRONT" in (row.get(COL["notes"]) or ""):
        return False
    try:
        tr = float((row.get(COL["tr_min"]) or "").replace(",", "."))
    except ValueError:
        return True
    return tr >= SEUIL_SOLVANT_MIN


def injection_propre(row):
    """True if the row's file IS an injection of the compound
    (the compound's CAS appears in the file name): a detection
    of the compound in ANOTHER compound's file (in-source
    fragment of a glycoside, impurity) must not count in its
    statistics - a standard's RT is measured when it is injected."""
    cas = (row.get(COL["cas"]) or "").strip()
    fb = (row.get(COL["raw_file"]) or "").strip()
    if not cas or not fb:
        return False
    # [2026-12-09g] the CAS is now accepted ANYWHERE in the file
    # name: HighEnergyCollision files start with the compound NAME
    # (e.g. IsorhamnGalac_55033-90-4_POS_...), which the old strict
    # startswith/underscore rule rejected, making every HE row fall
    # back to the fiables pool and contaminating the RT/RI means
    # with detections of the compound in OTHER compounds' files
    # (in-source fragments). The file-name CAS PARSING rule
    # (section 3 of the sheet) is unchanged.
    return cas in fb


def ameliorer_qualite_energies(lignes):
    """QUALITY A FOR MONO-ENERGY SPECTRA (A as soon as the union of
    the compound's analyses covers 3 energies, at least 5 fragments):
    quality A used to require 3 collision energies
    WITHIN the SAME analysis - impossible with per-FILE mono-energy
    (POS10/20/40/60/80 eV = separate injections); energies are
    now counted ACROSS the analyses of the SAME
    compound + polarity + adduct: as soon as the UNION of energies
    reaches 3 DISTINCT energies with at least 5 fragments in
    the best analysis, the QUALITY B lines carrying MS2
    move up to A (note " quality A (merged N collision energies
    over M analyses) "); the C lines (noise / no MS2
    collected) stay C. IDEMPOTENT: a line already A does not change,
    the note is never duplicated. Returns the number of
    upgraded lines."""
    groupes = {}
    for r in lignes:
        cas = (r.get(COL["cas"]) or "").strip()
        if not cas:
            cas = (r.get(COL["feature_id"]) or "").strip()
        if not cas:
            continue
        cle = (cas,
               (r.get(COL["polarity"]) or "").strip().upper(),
               (r.get(COL["adduct"]) or "").strip())
        groupes.setdefault(cle, []).append(r)
    n = 0
    for rows in groupes.values():
        energies = set()
        for r in rows:
            for e in (r.get(COL["ms2_energies"])
                      or "").split(";"):
                e = e.strip()
                if e:
                    energies.add(e)
        n_frag_max = 0
        for r in rows:
            try:
                n_frag_max = max(n_frag_max, int(
                    (r.get(COL["nb_frags"]) or "0").strip()
                    or 0))
            except ValueError:
                pass
        if len(energies) < 3 or n_frag_max < 5:
            continue
        for r in rows:
            if (r.get(COL["quality"]) or "").strip().upper() != "B":
                continue
            if not (r.get(COL["top_frags"]) or "").strip():
                continue
            r[COL["quality"]] = "A"
            ajouter_note(r, "quality A (merged %d collision "
                         "energies over %d analyses)"
                         % (len(energies), len(rows)))
            n += 1
    return n


def ecrire_synthese(lignes):
    par_fid, ordre, base_aff = {}, [], {}
    for r in lignes:
        fid = (r.get(COL["feature_id"]) or "").strip()
        if not fid:
            continue
        # LIB_ lines (reference identities added by earlier
        # enriched versions): OUT of the synthesis - the
        # summary lists the INJECTED (measured) compounds
        if fid.startswith("LIB_"):
            continue
        m = re.match(r"^(.+?)_(?:POS|NEG)(?:_\d+)?"
                     r"(?:_\[M[^\]]*\][+-])?$", fid)
        cle = id_molecule(r)
        if cle not in par_fid:
            par_fid[cle] = []
            ordre.append(cle)
            base_aff[cle] = (m.group(1) if m else fid)
        par_fid[cle].append(r)

    colonnes = ['name', "cas", 'chemical_family', 'formula',
                'exact_mass',
                "inchikey", 'iupac_name', "smiles",
                "provider", "provider_ref", "producer_lot_purity",
                "mz_neg", "mz_pos", 'RT_mean', 'RT_variation',
                'RT_n_analyses', 'RT_by_method',
                'RI_parabens_mean', "RI_parabens_variation",
                'RI_parabens_n_analyses', 'RI_by_method',
                'detected_adducts',
                "ms2_top_fragments_neg_consensus",
                "ms2_top_fragments_pos_consensus",
                "uv_lambda_max"]

    def ligne_mesuree(rows, pol, adduit_ref):
        mes = [r for r in rows
               if (r.get(COL['measured_mz']) or "").strip()
               and (r.get(COL['polarity']) or "").strip().upper() == pol]
        for r in mes:
            if (r.get(COL['adduct']) or "").strip() == adduit_ref:
                return r
        return mes[0] if mes else None

    def fragments_pol(rows, pol):
        # top CONSENSUS fragments (spectrum summing the MS2
        # scans of ALL the collision energies of
        # the acquisition, precursor excluded - same construction
        # as the MGF "composite" block) of the REQUESTED
        # POLARITY: the spectrum's polarity is identifiable;
        # a quality A/B row TAKES PRECEDENCE (quality C rows
        # = suspected fragments/noise become the consensus
        # ONLY if no healthy row exists)
        vals = [((r.get(COL['quality']) or "").strip().upper(),
                 (r.get(COL["top_frags"]) or "").strip())
                for r in rows
                if (r.get(COL['polarity']) or "").strip().upper() == pol]
        vals = [(q, v) for q, v in vals if v]
        for q, v in vals:
            if q != "C":
                return v
        return vals[0][1] if vals else ""

    lignes_out = []
    for cle in ordre:
        rows = par_fid[cle]
        ref = rows[0]
        # AVERAGE CONSISTENCY: only RELIABLE analyses count
        # (solvent front excluded) and, when they exist, the
        # compound's OWN injections (compound's CAS in the
        # file name). Without own injections (file names
        # without CAS, legacy rows), fall back on the
        # remaining reliable analyses.
        mes_tout = [r for r in rows
                    if (r.get(COL['measured_mz']) or "").strip()]
        fiables = [r for r in mes_tout if analyse_fiable(r)]
        propres = [r for r in fiables if injection_propre(r)]
        mes = propres or fiables
        rneg = ligne_mesuree(mes, "NEG", "[M-H]-")
        rpos = ligne_mesuree(mes, "POS", "[M+H]+")
        adduits, vus = [], set()
        for r in mes:
            if not (r.get(COL['measured_mz']) or "").strip():
                continue
            a = adduit_mesure(r)
            if a and a not in vus:
                vus.add(a)
                adduits.append(a)
        out = {
            "feature_id": base_aff.get(cle, cle),
            'name': ref.get(COL['name'], ""),
            "cas": ref.get(COL["cas"], ""),
            'chemical_family': famille_chimique(
                ref.get(COL['name'], "") or ref.get(COL["cas"], "")),
            'formula': ref.get(COL['formula'], ""),
            'exact_mass': ref.get(COL['mass'], ""),
            "inchikey": ref.get(COL["inchikey"], ""),
            'iupac_name': ref.get(COL["iupac"], ""),
            "smiles": ref.get(COL["smiles"], ""),
            # commercial provenance: first non-empty value among
            # the compound's rows (a manual entry on a single
            # row is enough)
            "provider": next((r.get(COL["provider"], "")
                              for r in rows
                              if (r.get(COL["provider"]) or
                                  "").strip()), ""),
            "provider_ref": next((r.get(COL["provider_ref"], "")
                                  for r in rows
                                  if (r.get(COL["provider_ref"]) or
                                      "").strip()), ""),
            "producer_lot_purity":
                next((r.get(COL["producer_lot_purity"], "")
                      for r in rows
                      if (r.get(COL["producer_lot_purity"]) or
                          "").strip()), ""),
            'detected_adducts': ";".join(a for a in adduits if a),
            "ms2_top_fragments_neg_consensus":
                fragments_pol(mes, "NEG"),
            "ms2_top_fragments_pos_consensus":
                fragments_pol(mes, "POS"),
            "uv_lambda_max": next((r.get(COL["uv_max"], "")
                                   for r in mes
                                   if (r.get(COL["uv_max"]) or
                                       "").strip()), ""),
            "statut": ('measured' if adduits else 'not detected'),
        }
        for suf, rr in (("_neg", rneg), ("_pos", rpos)):
            out["mz" + suf] = ((rr.get(COL['measured_mz']) or "")
                               if rr else "")
        def _f(s):
            try:
                return float(s.replace(",", ".")) if s.strip() else None
            except ValueError:
                return None
        familles = {}

        def groupe_famille(cle_m, txt_m):
            for gm in familles:
                if gm == cle_m:
                    return gm
                m1 = gm.split("|")
                m2 = cle_m.split("|")
                if (len(m1) == 5 and len(m2) == 5
                        and m1[:3] == m2[:3] and m1[4] == m2[4]
                        and (not m1[3] or not m2[3]
                             or m1[3] == m2[3])):
                    return gm
            familles[cle_m] = {"tr": [], "ri": [],
                               "txt": txt_m}
            return cle_m

        # [2026-12-09g] ONE STAT PER INJECTION: the RT is UV-anchored
        # and every adduct row of a group is constrained onto the
        # same UV apex, so counting one row per (file x adduct)
        # measured the same UV peak several times (n_analyses up to
        # 6x the number of real injections). Each raw file now
        # contributes at most ONE RT and ONE RI to the statistics.
        vus_stats = set()
        for r in mes:
            v_tr = _f(r.get(COL["tr_min"]) or "")
            v_ri = _f(r.get(COL["ri"]) or "")
            if v_tr is None and v_ri is None:
                continue
            cle_fich = (r.get(COL["raw_file"]) or "").strip()
            if cle_fich:
                if cle_fich in vus_stats:
                    continue
                vus_stats.add(cle_fich)
            mth_txt = (r.get(COL['method']) or "").strip()
            g = groupe_famille(
                cle_famille_methode("", "", "", "", "", mth_txt),
                mth_txt)
            if v_tr is not None:
                familles[g]["tr"].append(v_tr)
            if v_ri is not None:
                familles[g]["ri"].append(v_ri)
        ordre_g = list(familles)
        avec_tr = [g for g in ordre_g if familles[g]["tr"]]
        if avec_tr:
            methode_major = max(
                avec_tr, key=lambda m: len(familles[m]["tr"]))
            trs = familles[methode_major]["tr"]
        else:
            trs = []
        out['RT_mean'] = ("%.2f" % (sum(trs) / len(trs))) \
            if trs else ""
        out['RT_variation'] = ("%.2f" % (max(trs) - min(trs))) \
            if len(trs) >= 2 else ""
        out['RT_n_analyses'] = str(len(trs)) if trs else ""
        if len(avec_tr) > 1:
            morceaux = []
            for g in avec_tr:
                vs = familles[g]["tr"]
                morceaux.append(
                    "%s: %.2f (var %.2f, n=%d)"
                    % (etiquette_methode(familles[g]["txt"]),
                       sum(vs) / len(vs),
                       (max(vs) - min(vs)) if len(vs) >= 2
                       else 0.0, len(vs)))
            out['RT_by_method'] = " ; ".join(morceaux)
        else:
            out['RT_by_method'] = ""
        ris = [v for g in ordre_g for v in familles[g]["ri"]]
        avec_ri = [g for g in ordre_g if familles[g]["ri"]]
        avec_ri_txt = [g for g in avec_ri if familles[g]["txt"]]
        if ris and len(avec_ri_txt) <= 1:
            out['RI_parabens_mean'] = "%.0f" % (sum(ris)
                                                / len(ris))
        else:
            out['RI_parabens_mean'] = ""
        out["RI_parabens_variation"] = ("%.0f" % (max(ris)
                                                 - min(ris))) \
            if len(ris) >= 2 else ""
        out['RI_parabens_n_analyses'] = str(len(ris)) \
            if ris else ""
        if len(avec_ri) > 1:
            morceaux_ri = []
            for g in avec_ri:
                vs = familles[g]["ri"]
                morceaux_ri.append(
                    "%s: %.0f (var %.0f, n=%d)"
                    % (etiquette_methode(familles[g]["txt"]),
                       sum(vs) / len(vs),
                       (max(vs) - min(vs)) if len(vs) >= 2
                       else 0.0, len(vs)))
            out['RI_by_method'] = " ; ".join(morceaux_ri)
        else:
            out['RI_by_method'] = ""
        lignes_out.append(out)

    return lignes_out


def ecrire_xlsx_colore(lignes, chemin=None):
    if chemin is None:
        chemin = SYNTHESE_XLSX
    "Summary workbook: ONE LINE PER COMPOUND, simple list of the injected compounds: identity, mz NEG/POS, mean RT + RT variation + number of analyses behind the RT (mean/variation = MAJORITY chromatographic method family, family = column+flow+gradient+oven temperature+solvents, LC-name series code ignored; when the compound spans SEVERAL families, the column RT_by_method lists each family as 'M1: mean (var v, n=N)' — RTs of different methods are never mixed), mean parabens RI (retention index interpolated on the PARABEN standards; only across acquisitions of the SAME chromatographic method family, POS/NEG polarities ignored; when the RI spans SEVERAL families, the column RI_by_method lists each family the same way) + parabens RI variation + number of analyses behind the parabens RI (variation and counts shown even when the mean parabens RI is blanked out: a large spread flags a method problem or a bad peak), CONSENSUS top fragments (spectrum summing the MS2 scans of all collision energies of the acquisition, precursor excluded — same construction as the 'composite' block of the MGF) per polarity NEG/POS + UV lambda max, commercial provenance (provider / provider_ref / producer_lot_purity, RED cell when missing — data from standards_provenance.csv). Numeric cells carry an Excel format (0.00 / 0.0000): decimals always display, even zeros. RED cell = missing data. A legend line sits under the table."
    import zipfile
    from xml.sax.saxutils import escape

    colonnes = ['name', "cas", 'chemical_family', 'formula',
                'exact_mass',
                "inchikey", 'iupac_name', "smiles",
                "provider", "provider_ref", "producer_lot_purity",
                "mz_neg", "mz_pos", 'RT_mean', 'RT_variation',
                'RT_n_analyses', 'RT_by_method',
                'RI_parabens_mean', "RI_parabens_variation",
                'RI_parabens_n_analyses', 'RI_by_method',
                'detected_adducts',
                "ms2_top_fragments_neg_consensus",
                "ms2_top_fragments_pos_consensus",
                "uv_lambda_max"]
    IDENTITE = {'name', 'formula', 'exact_mass', "inchikey",
                'iupac_name', "smiles",
                # provenance: red when empty
                "provider", "provider_ref", "producer_lot_purity"}
    LARGEURS = {'name': 26, "cas": 13,
                'chemical_family': 20,
                "provider": 18, "provider_ref": 16,
                "producer_lot_purity": 24,
                'formula': 12, 'exact_mass': 14, "inchikey": 28,
                'iupac_name': 42, "smiles": 38,
                'RT_mean': 10, 'RT_variation': 12,
                'RT_n_analyses': 15, 'RT_by_method': 34,
                'RI_parabens_mean': 16,
                "RI_parabens_variation": 18,
                'RI_parabens_n_analyses': 22, 'RI_by_method': 34,
                'detected_adducts': 22,
                "ms2_top_fragments_neg_consensus": 42,
                "ms2_top_fragments_pos_consensus": 42,
                "uv_lambda_max": 13}

    def style_cellule(col, ligne):
        val = (ligne.get(col) or "").strip()
        if col in IDENTITE:
            return 2 if not val else 0
        if col in ("mz_neg", "mz_pos", 'RT_mean',
                   'RI_parabens_mean', 'RT_n_analyses',
                   'RI_parabens_n_analyses'):
            if not val and ligne.get("statut") == 'measured':
                return 2
            return 0
        return 0

    def col_excel(i):
        s = ""
        while i:
            i, r = divmod(i - 1, 26)
            s = chr(65 + r) + s
        return s

    lignes_xml = []
    cells = ['<c r="%s1" s="1" t="inlineStr"><is><t xml:space='
             '"preserve">%s</t></is></c>' % (col_excel(j), escape(c))
             for j, c in enumerate(colonnes, 1)]
    lignes_xml.append('<row r="1">%s</row>' % "".join(cells))
    DECIMALES_XLSX = {
        'exact_mass': 4,
        "mz_neg": 4, "mz_pos": 4,
        'RT_mean': 2, 'RT_variation': 2,
        'RI_parabens_mean': 0, "RI_parabens_variation": 0,
    }
    # Excel display formats: decimals ALWAYS show
    # (0.00 / 0.0000 / 0), even when they are zeros;
    # RED variant of a formatted column = number + 3
    FORMATS_XLSX = {'exact_mass': 5, "mz_neg": 5, "mz_pos": 5,
                    'RT_mean': 6, 'RT_variation': 6,
                    'RI_parabens_mean': 7,
                    "RI_parabens_variation": 7}

    for i, ligne in enumerate(lignes, 2):
        cells = []
        for j, c in enumerate(colonnes, 1):
            ref = "%s%d" % (col_excel(j), i)
            val = (ligne.get(c) or "").strip()
            st = style_cellule(c, ligne)
            if c in FORMATS_XLSX:
                # numeric cell with an Excel FORMAT (decimals
                # always shown); + 3 = RED variant
                st = FORMATS_XLSX[c] + (3 if st == 2 else 0)
            if not val:
                if st:
                    cells.append('<c r="%s" s="%d"/>' % (ref, st))
                continue
            try:
                nombre = float(val.replace(",", "."))
                dec = DECIMALES_XLSX.get(c)
                txt_n = ("%.*f" % (dec, nombre)) \
                    if dec is not None else val
                cells.append('<c r="%s" s="%d"><v>%s</v></c>'
                             % (ref, st or 0, txt_n))
            except ValueError:
                cells.append('<c r="%s" s="%d" t="inlineStr"><is><t '
                             'xml:space="preserve">%s</t></is></c>'
                             % (ref, st or 0, escape(val)))
        lignes_xml.append('<row r="%d">%s</row>' % (i, "".join(cells)))
    rl = len(lignes) + 3
    legende = 'Legend: RED cell = missing data'
    lignes_xml.append('<row r="%d"><c r="A%d" s="4" t="inlineStr">'
                      '<is><t xml:space="preserve">%s</t></is></c>'
                      '</row>' % (rl, rl, escape(legende)))

    cols_xml = "".join('<col min="%d" max="%d" width="%.1f" '
                       'customWidth="1"/>' % (j, j, LARGEURS.get(c, 15))
                       for j, c in enumerate(colonnes, 1))
    feuille = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
               '<worksheet xmlns="http://schemas.openxmlformats.org/'
               'spreadsheetml/2006/main"><sheetViews><sheetView '
               'workbookViewId="0"><pane ySplit="1" topLeftCell="A2" '
               'activePane="bottomLeft" state="frozen"/></sheetView>'
               '</sheetViews><cols>%s</cols><sheetData>%s</sheetData>'
               '</worksheet>' % (cols_xml, "".join(lignes_xml)))
    styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<styleSheet xmlns="http://schemas.openxmlformats.org/'
              'spreadsheetml/2006/main">'
              '<numFmts count="1"><numFmt formatCode="0.0000" '
              'numFmtId="164"/></numFmts><fonts count="5">'
              '<font><sz val="11"/><name val="Calibri"/></font>'
              '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/>'
              '<name val="Calibri"/></font>'
              '<font><sz val="11"/><color rgb="FF9C0006"/>'
              '<name val="Calibri"/></font>'
              '<font><sz val="11"/><color rgb="FF9C6500"/>'
              '<name val="Calibri"/></font>'
              '<font><i/><sz val="10"/><color rgb="FF808080"/>'
              '<name val="Calibri"/></font></fonts>'
              '<fills count="5">'
              '<fill><patternFill patternType="none"/></fill>'
              '<fill><patternFill patternType="gray125"/></fill>'
              '<fill><patternFill patternType="solid"><fgColor '
              'rgb="FF44546A"/><bgColor indexed="64"/></patternFill>'
              '</fill><fill><patternFill patternType="solid">'
              '<fgColor rgb="FFFFC7CE"/><bgColor indexed="64"/>'
              '</patternFill></fill><fill><patternFill '
              'patternType="solid"><fgColor rgb="FFFFEB9C"/>'
              '<bgColor indexed="64"/></patternFill></fill></fills>'
              '<borders count="1"><border><left/><right/><top/>'
              '<bottom/><diagonal/></border></borders>'
              '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" '
              'fillId="0" borderId="0"/></cellStyleXfs>'
              '<cellXfs count="11">'
              '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" '
              'xfId="0"/>'
              '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" '
              'xfId="0" applyFont="1" applyFill="1"/>'
              '<xf numFmtId="0" fontId="2" fillId="3" borderId="0" '
              'xfId="0" applyFont="1" applyFill="1"/>'
              '<xf numFmtId="0" fontId="3" fillId="4" borderId="0" '
              'xfId="0" applyFont="1" applyFill="1"/>'
              '<xf numFmtId="0" fontId="4" fillId="0" borderId="0" '
              'xfId="0" applyFont="1"/>'
              '<xf numFmtId="164" fontId="0" fillId="0" borderId="0" '
              'xfId="0" applyNumberFormat="1"/>'
              '<xf numFmtId="2" fontId="0" fillId="0" borderId="0" '
              'xfId="0" applyNumberFormat="1"/>'
              '<xf numFmtId="1" fontId="0" fillId="0" borderId="0" '
              'xfId="0" applyNumberFormat="1"/>'
              '<xf numFmtId="164" fontId="2" fillId="3" borderId="0" '
              'xfId="0" applyFont="1" applyFill="1" '
              'applyNumberFormat="1"/>'
              '<xf numFmtId="2" fontId="2" fillId="3" borderId="0" '
              'xfId="0" applyFont="1" applyFill="1" '
              'applyNumberFormat="1"/>'
              '<xf numFmtId="1" fontId="2" fillId="3" borderId="0" '
              'xfId="0" applyFont="1" applyFill="1" '
              'applyNumberFormat="1"/></cellXfs>'
              '<cellStyles count="1"><cellStyle name="Normal" xfId="0" '
              'builtinId="0"/></cellStyles></styleSheet>')
    with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone='
                   '"yes"?><Types xmlns="http://schemas.'
                   'openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType='
                   '"application/vnd.openxmlformats-package.'
                   'relationships+xml"/><Default Extension="xml" '
                   'ContentType="application/xml"/><Override '
                   'PartName="/xl/workbook.xml" ContentType='
                   '"application/vnd.openxmlformats-officedocument.'
                   'spreadsheetml.sheet.main+xml"/><Override PartName='
                   '"/xl/worksheets/sheet1.xml" ContentType='
                   '"application/vnd.openxmlformats-officedocument.'
                   'spreadsheetml.worksheet+xml"/><Override PartName='
                   '"/xl/styles.xml" ContentType="application/vnd.'
                   'openxmlformats-officedocument.spreadsheetml.'
                   'styles+xml"/></Types>')
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone='
                   '"yes"?><Relationships xmlns="http://schemas.'
                   'openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.'
                   'openxmlformats.org/officeDocument/2006/'
                   'relationships/officeDocument" Target="xl/workbook.'
                   'xml"/></Relationships>')
        z.writestr("xl/workbook.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone='
                   '"yes"?><workbook xmlns="http://schemas.'
                   'openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/'
                   'officeDocument/2006/relationships"><sheets>'
                   '<sheet name="Synthese" sheetId="1" r:id="rId1"/>'
                   '</sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone='
                   '"yes"?><Relationships xmlns="http://schemas.'
                   'openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.'
                   'openxmlformats.org/officeDocument/2006/'
                   'relationships/worksheet" Target="worksheets/'
                   'sheet1.xml"/><Relationship Id="rId2" Type='
                   '"http://schemas.openxmlformats.org/officeDocument/'
                   '2006/relationships/styles" Target="styles.xml"/>'
                   '</Relationships>')
        z.writestr("xl/styles.xml", styles)
        z.writestr("xl/worksheets/sheet1.xml", feuille)


_VERSION_RUN = ""


def fichiers_banque():
# Files making up the bank: only those that exist.
    cles = ("MASTER_CSV", "MGF_SORTIE", "UV_MGF",
             "SYNTHESE_XLSX", "METHODS_CSV")
    return [globals()[c] for c in cles if os.path.exists(globals()[c])]


def _rapport_float(v):
    """Tolerant float() (French decimal comma, empty -> None)."""
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def ecrire_rapport(lignes, lignes_syn, dossier, n_runs, n_std,
                   derives, fichiers, t0, methode_run=None,
                   alertes_methode=None, n_passes=0,
                   note=None):
    """RUN REPORT (standards_bank_report.md): written
    automatically at the end of EACH successful run, next to the
    master and the synthesis - the user only has to
    transfer it to re-analyse the generated data (no more
    manual copy-paste of the console into a text editor).
    Returns (written path, Windows error message or None).
    note (): extra header line -
    " DRAFT " marking of the DRAFT report generated BEFORE the
    amendment question (None by default = final report).
    ROOT CAUSE found on 27/10/2026 thanks to the
    " Report file: " line (06:44 run version f, report transferred
    from %TEMP%): RAPPORT_MD was the ONLY output NOT anchored
    by ancrer_chemin to the script's folder - a RELATIVE name,
    hence written to the current WORKING DIRECTORY, not
    writable on the user's machine (Errno 13 Permission
    denied with the relative name in the message); master/Excel/
    MGF went through as they were anchored by ABSOLUTE path to the
    script's folder, and %TEMP% went through as absolute - all the
    fallback names (.txt/.csv/rapport.*/bilan.*) failed the same way,
    they too relative: it was NEITHER the extension, NOR the words
    " report "/" rapport ". RAPPORT_MD is now anchored
    in the ancrer_chemin list -> ABSOLUTE path next to the
    master, whatever the launch working directory. The report is UNLOSABLE AND
    SELF-DOCUMENTING: 1st try normal .md name in the bank
    folder; if Windows refuses, an EXISTING file marked
    read-only is unlocked (chmod) and we retry
    once; then the same name as .txt then .csv; then names
    WITHOUT the blocked words - standards_bank_bilan.md then
    standards_bank_bilan.csv - in the same folder; as a LAST
    resort the report is written to %TEMP% under the normal name.
    EVERY write puts in its header a
    " Report file: " line = the REAL written path + fallback reason:
    the transferred report therefore says ITSELF where it landed and
    why. (None, message) if everything fails (a run must
    NEVER fail because of the report)."""
    def ecrire(chemin, message):
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(_contenu_rapport(lignes, lignes_syn, dossier,
                                    n_runs, n_std, derives,
                                    fichiers, t0, chemin,
                                    message, methode_run,
                                    alertes_methode,
                                    n_passes, note))
    # 1st try: normal .md name in the bank folder
    try:
        ecrire(RAPPORT_MD, None)
        return RAPPORT_MD, None
    except OSError as exc:
        message = str(exc)
    # 2nd try: EXISTING file locked " read-only "
    try:
        if os.path.exists(RAPPORT_MD):
            os.chmod(RAPPORT_MD, stat.S_IWRITE)
            ecrire(RAPPORT_MD, None)
            return RAPPORT_MD, None
    except OSError:
        pass
    # next tries, in the bank folder: same names
    # as .txt then .csv, then names WITHOUT " report " or " rapport "
    # (bilan) - real case of 27/10/2026: standards_bank_report.csv
    # refused while standards_bank_master.csv went through at the
    # same second, and standards_bank_rapport.md also refused at the
    # 06:31 run - only the name's words explain the blockage
    dossier_banque = os.path.dirname(RAPPORT_MD) or "."
    for cible in (os.path.splitext(RAPPORT_MD)[0] + ".txt",
                  os.path.splitext(RAPPORT_MD)[0] + ".csv",
                  os.path.join(dossier_banque,
                               "standards_bank_bilan.md"),
                  os.path.join(dossier_banque,
                               "standards_bank_bilan.csv")):
        try:
            ecrire(cible, message)
            return cible, message
        except OSError:
            pass
    # last resort: %TEMP% - the report is never lost
    chemin_secours = os.path.join(tempfile.gettempdir(),
                                  os.path.basename(RAPPORT_MD))
    try:
        ecrire(chemin_secours, message)
        return chemin_secours, message
    except OSError:
        return None, message


def _contenu_rapport(lignes, lignes_syn, dossier, n_runs, n_std,
                     derives, fichiers, t0, chemin_ecrit=None,
                     message=None, methode_run=None,
                     alertes_methode=None, n_passes=0,
                     note=None):
    """Markdown body of the run report (EN): run info,
    global checks, per-compound table and auto-generated
    " Points to verify ". The RAPPORT_TR_VAR_CHECK /
    RAPPORT_TR_VAR_ALERT / RAPPORT_PPM_MAX thresholds decide what is
    flagged; solvent fronts and quality-C lines come from the
    master, RT averages and status from the synthesis. The header's
    " Report file: " line documents the REAL write
    location (written_path) and the fallback reason (message)
    - the transferred report says itself where it is."""
    # master grouped by compound (CAS): qualities, max ppm, fronts
    par_cas = {}
    for r in lignes:
        cas = (r.get(COL["cas"]) or "").strip()
        if not cas_valide(cas):
            continue
        par_cas.setdefault(cas, []).append(r)

    def infos_cas(cas):
        rows = par_cas.get(cas, [])
        mes = [r for r in rows
               if (r.get(COL["measured_mz"]) or "").strip()]
        quals = sorted({(r.get(COL["quality"]) or "").strip().upper()
                        for r in mes} - {""})
        ppm_max = 0.0
        mz_min = None
        for r in mes:
            v = _rapport_float(r.get(COL["error_ppm"]))
            if v is not None and abs(v) > ppm_max:
                ppm_max = abs(v)
            mv = _rapport_float(r.get(COL["measured_mz"]))
            if mv is not None and (mz_min is None or mv < mz_min):
                mz_min = mv
        n_front = sum(1 for r in rows if "SOLVENT FRONT" in
                      (r.get(COL["notes"]) or ""))
        n_c = sum(1 for r in mes
                  if (r.get(COL["quality"]) or "").strip().upper()
                  == "C")
        # diagnostics DAD cube (notes master)
        n_dad = sum(1 for r in rows if "DAD cube:" in
                    (r.get(COL["notes"]) or ""))
        n_zone = sum(1 for r in rows
                     if "lambda_max in a defective DAD zone" in
                     (r.get(COL["notes"]) or ""))
        # purity NOT COMPUTABLE: line measured WITH a UV
        # spectrum but WITHOUT purity (unusable traces - defective
        # DAD zone, cf. real catechin case)
        n_pur = sum(1 for r in mes
                    if not (r.get(COL["purete"]) or "").strip()
                    and ((r.get(COL["uv_max"]) or "").strip()
                         or (r.get(COL["RT_source"]) or "").strip()
                         .upper() == "UV"))
        return (quals, ppm_max, mz_min, n_front, n_c, n_dad,
                n_zone, n_pur)

    # checks globaux
    n_front_total = sum(1 for r in lignes if "SOLVENT FRONT" in
                        (r.get(COL["notes"]) or ""))
    n_dad_total = sum(1 for r in lignes if "DAD cube:" in
                      (r.get(COL["notes"]) or ""))
    mes_tout = [r for r in lignes
                if (r.get(COL["measured_mz"]) or "").strip()]
    n_c_total = sum(1 for r in mes_tout
                    if (r.get(COL["quality"]) or "").strip().upper()
                    == "C")
    sans_cas = sorted(os.path.basename(f) for f in fichiers
                      if not parse_nom_fichier(f)["cas"])
    uv_vus, fichiers_mesures = set(), set()
    for r in lignes:
        fb = (r.get(COL["raw_file"]) or "").strip()
        if not fb or not (r.get(COL["measured_mz"]) or "").strip():
            continue
        fichiers_mesures.add(fb)
        if (r.get(COL["uv_max"]) or "").strip():
            uv_vus.add(fb)
    sans_uv = sorted(fichiers_mesures - uv_vus)
    ri_calc = any((s.get("RI_parabens_mean") or "").strip()
                  for s in lignes_syn)
    derives_alerte, meds_derive = [], []
    for fname, pols in (derives or {}).items():
        for pol, d in pols.items():
            if d is None:
                continue
            meds_derive.append(abs(d[1]))
            if abs(d[1]) > DERIVE_ALERTE_PPM:
                derives_alerte.append((fname, pol, d[1]))

    # per-compound table + " Points to verify "
    lignes_tab, points = [], []
    # 2026-11-25c: lines EXCLUDED at the ppm threshold (never
    # written) listed per folder - one CHECK point each
    for _ex in globals().get("LIGNES_EXCLUES_PPM", []):
        if _ex.get("dossier") != dossier:
            continue
        points.append(("CHECK",
                       "%s %s %s: line EXCLUDED (mass error %.2f"
                       " ppm > %.1f, m/z %s, RT %.2f min, file %s)"
                       " - adduct not written, compound kept via"
                       " its other adducts [2026-11-25c]"
                       % (_ex["feature_id"], _ex["polarity"],
                          _ex["adduct"], _ex["error_ppm"],
                          _ex["seuil"], fmt(_ex["measured_mz"]),
                          _ex["tr_min"], _ex["raw_file"])))
    for i, s in enumerate(lignes_syn, 1):
        cas = (s.get("cas") or "").strip()
        nom = (s.get("name") or "").strip() or cas or \
            (s.get("feature_id") or "?")
        statut = (s.get("statut") or "").strip()
        tr = (s.get("RT_mean") or "").strip()
        var = (s.get("RT_variation") or "").strip()
        n_an = (s.get("RT_n_analyses") or "").strip()
        uv = (s.get("uv_lambda_max") or "").strip()
        adduits = s.get("detected_adducts") or ""
        quals, ppm_max, mz_min, n_front, n_c, n_dad, n_zone, \
            n_pur = infos_cas(cas)
        pols_c = [p for p, marques in
                  (("NEG", ("[M-H]", "[M+Cl]")),
                   ("POS", ("[M+H]", "[M+Na]", "[M+NH4]")))
                  if any(m in adduits for m in marques)]
        lignes_tab.append(
            "| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s |"
            % (i, nom, cas or "-", statut, tr or "-", var or "-",
               n_an or "-", uv or "-", "+".join(pols_c) or "-",
               "/".join(quals) or "-"))
        if statut != "measured":
            continue
        v = _rapport_float(var)
        if v is not None and v > RAPPORT_TR_VAR_ALERT:
            points.append(("ALERT", "%s (%s): RT variation %.2f min"
                           " > %.2f (bad peak or method drift?)"
                           % (nom, cas, v, RAPPORT_TR_VAR_ALERT)))
        elif v is not None and v > RAPPORT_TR_VAR_CHECK:
            points.append(("CHECK", "%s (%s): RT variation %.2f min"
                           " > %.2f"
                           % (nom, cas, v, RAPPORT_TR_VAR_CHECK)))
        par_meth = (s.get("RT_by_method") or "").strip()
        if par_meth:
            # the compound's RT spans SEVERAL chromatographic-method
            # families: each family is listed, the table's
            # average/variation stays the MAJORITARIAN family
            # (RTs of different methods are not
            # comparable)
            points.append(("INFO", "%s (%s): measured with %d "
                           "chromatographic method(s) — RT per "
                           "method: %s (table RT = majority "
                           "family)"
                           % (nom, cas, par_meth.count(" ; ") + 1,
                              par_meth)))
        par_ri = (s.get("RI_by_method") or "").strip()
        if par_ri:
            points.append(("INFO", "%s (%s): parabens RI spans %d "
                           "chromatographic method(s) — RI per "
                           "method: %s (table RI = single method "
                           "only)"
                           % (nom, cas, par_ri.count(" ; ") + 1,
                              par_ri)))
        if not uv:
            points.append(("CHECK", "%s (%s): no UV spectrum (RT "
                           "from MS XIC; check the UV export of "
                           "the .d)" % (nom, cas)))
        if n_c:
            points.append(("CHECK", "%s (%s): %d quality C line(s): "
                           "suspect fragments, consensus weakened"
                           % (nom, cas, n_c)))
        if ppm_max > seuil_ppm(mz_min):
            points.append(("CHECK", "%s (%s): max |error ppm| %.2f "
                           "> %.1f (m/z drift on some lines)"
                           % (nom, cas, ppm_max,
                              seuil_ppm(mz_min))))
        if n_front:
            points.append(("INFO", "%s (%s): %d solvent-front "
                           "line(s) (excluded from the averages)"
                           % (nom, cas, n_front)))
        if n_dad:
            points.append(("CHECK", "%s (%s): DAD cube defective"
                           " on %d line(s) — channels sign-"
                           "corrected/interpolated, λmax kept"
                           " (details in the master notes)"
                           % (nom, cas, n_dad)))
        if n_zone:
            points.append(("CHECK", "%s (%s): λmax within a"
                           " defective DAD zone (±3 nm) on %d"
                           " line(s): verify manually"
                           % (nom, cas, n_zone)))
        if n_pur:
            # EMPTY purity cell finally FLAGGED (it was
            # silent: 20 real catechin rows without a displayed
            # cause)
            points.append(("CHECK", "%s (%s): UV purity not "
                           "computable on %d line(s) (unusable "
                           "UV traces: defective DAD zone / no "
                           "peak — details in the master notes)"
                           % (nom, cas, n_pur)))
        if n_an == "1":
            points.append(("INFO", "%s (%s): single injection (no "
                           "replicate: variation not measurable)"
                           % (nom, cas)))
    # 0-standard files: the ALERT is in the report
    # (the streamlined console no longer shows them) and the list in
    # Global checks below.
    zero_std = sorted(_ZERO_STANDARDS_RUN)
    if zero_std:
        points.append(("ALERT", "%d file(s) with 0 standard "
                       "measured (UV window or detection to "
                       "diagnose): %s"
                       % (len(zero_std), ", ".join(zero_std))))
    # NAME polarity != REAL polarity of the acquisition
    pol_mm = sorted(_POLARITE_MISMATCH_RUN)
    if pol_mm:
        points.append(("ALERT", "%d file(s) with POLARITY "
                       "MISMATCH — the name says one polarity "
                       "but the MS acquisition is the OTHER one "
                       "(rename the file or re-acquire; the "
                       "targets of the name polarity can NEVER "
                       "match): %s"
                       % (len(pol_mm), ", ".join(pol_mm))))
    # files ABANDONED (storage unreachable too long)
    stock_ko = sorted(set(_STOCKAGE_PASSES_RUN))
    if stock_ko:
        points.append(("ALERT", "%d file(s) SKIPPED — data storage"
                       " unreachable for too long (NOT measured"
                       " this run): %s"
                       % (len(stock_ko), ", ".join(stock_ko))))
    for fname, pol, med in derives_alerte:
        points.append(("ALERT", "calibrant drift %s [%s]: %+.2f ppm "
                       "median -> manual calibration recommended"
                       % (os.path.basename(fname), pol, med)))

    # assemblage Markdown
    l = []
    l.append("# Standards bank — run report")
    l.append("")
    l.append("- Run of: %s — duration: %s"
             % (time.strftime("%Y-%m-%d %H:%M"),
                formater_duree(time.time() - t0)))
    l.append("- Data folder: %s" % dossier)
    l.append("- Bank folder: %s"
             % os.path.dirname(os.path.abspath(MASTER_CSV)))
    l.append("- Files processed: %d%s — compounds measured: %d — "
             "bank lines (master): %d"
             % (max(n_runs - n_passes, 0),
                (" (+%d skipped — already in the bank)" % n_passes)
                if n_passes else "",
                n_std, len(lignes)))
    l.append("- Script version: %s" % VERSION_SCRIPT)
    if note:
        l.append("- %s" % note)
    if chemin_ecrit:
        detail = (" — fallback (%s)" % message) if message \
            else ""
        l.append("- Report file: %s%s"
                 % (os.path.abspath(chemin_ecrit), detail))
    if methode_run:
        m_res, m_etat, m_nom, m_temp = methode_run[:4]
        m_col = methode_run[4] if len(methode_run) > 4 else ""
        m_flow = methode_run[5] if len(methode_run) > 5 else ""
        m_dates = (methode_run[6] if len(methode_run) > 6
                   else "")
        m_grad = (methode_run[7] if len(methode_run) > 7
                  else "")
        m_nomc = (methode_run[8] if len(methode_run) > 8
                  else "")
        l.append("- LC method: %s" % (m_res or
                  ("(parameters not recognized)"
                   if m_etat == "unreadable"
                   else "(no method folder)")))
        if m_col:
            l.append("- LC column: %s" % m_col)
        if m_flow:
            l.append("- LC flow: %s" % m_flow)
        if m_grad:
            l.append("- LC gradient: %s" % m_grad)
        if m_temp:
            l.append("- Column temperature: %s" % m_temp)
        if m_nom:
            l.append("- Method folder (.m): %s" % m_nom)
        if m_nomc:
            l.append("- Chromatographic method: %s" % m_nomc)
        if m_dates:
            l.append("- Acquisition date(s): %s" % m_dates)
    l.append("")
    l.append("## Global checks")
    l.append("")
    l.append("- Solvent-front lines (excluded from the averages): %d"
             % n_front_total)
    l.append("- Quality C lines (suspect fragments): %d" % n_c_total)
    n_qa_merge = sum(1 for r in lignes if "quality A (merged"
                     in (r.get(COL["notes"]) or ""))
    l.append("- Quality A upgraded (3+ collision energies "
             "merged across analyses): %d line(s) — details in "
             "the master notes" % n_qa_merge)
    l.append("- Files without CAS in the name (no standard "
             "searched): %d%s" % (len(sans_cas),
                                  (" — " + ", ".join(sans_cas))
                                  if sans_cas else ""))
    l.append("- Files with no UV data (RT from MS): %d%s"
             % (len(sans_uv), (" — " + ", ".join(sans_uv))
                if sans_uv else ""))
    exclus_man = list(_EXCLUSIONS_RUN)
    if exclus_man:
        l.append("- File(s) excluded manually (%s): %d — %s"
                 % (os.path.basename(FICHIER_EXCLUSIONS),
                    len(exclus_man), ", ".join(exclus_man)))
    l.append("- DAD cube defective (channels sign-corrected/"
             "interpolated): %d line(s) — details in the master "
             "notes"
             % n_dad_total)
    n_pur_total = sum(
        1 for r in mes_tout
        if not (r.get(COL["purete"]) or "").strip()
        and ((r.get(COL["uv_max"]) or "").strip()
             or (r.get(COL["RT_source"]) or "").strip()
             .upper() == "UV"))
    l.append("- UV purity not computable (unusable UV traces, "
             "defective DAD zone): %d line(s) — details in the "
             "master notes" % n_pur_total)
    l.append("- Files with NO standard measured (standard "
             "searched): %d%s"
             % (len(zero_std),
                (" — " + ", ".join(zero_std))
                if zero_std else ""))
    if stock_ko:
        l.append("- File(s) SKIPPED (data storage unreachable "
                 "too long): %d — %s"
                 % (len(stock_ko), ", ".join(stock_ko)))
    if n_passes:
        l.append("- Files already in the bank (skipped): %d — set "
                 "SAUTER_ANALYSES_BANQUE = False in the script to "
                 "re-measure them" % n_passes)

    if ri_calc:
        l.append("- RI (parabens): calculated")
    else:
        l.append("- RI (parabens): NOT calculated (no parabens "
                 "standard in the folder, or several chromatographic "
                 "methods)")
    l.append("- LC method registry (%s): %s"
             % (os.path.basename(METHODS_CSV),
                ("%d ALERT(S) — see Points to verify"
                 % len(alertes_methode))
                if alertes_methode
                else "no change detected"))
    m_grad_rep = (methode_run[7]
                  if methode_run and len(methode_run) > 7 else "")
    m_etat_rep = (methode_run[1]
                  if methode_run and len(methode_run) > 1 else "none")
    if m_grad_rep or m_etat_rep in ("", "none"):
        pass
    else:
        l.append("- LC method parameters: flow and gradient could "
                 "not be read from the method folder — RT per "
                 "method may mix different gradients under this "
                 "method name")
    recals = list(_RECALIBRATIONS_RUN)
    if recals:
        meds = [r[3] for r in recals]
        l.append("- Auto m/z recalibration: %d file/polarity "
                 "correction(s) applied (median drift from %+.1f "
                 "to %+.1f ppm, max rms %.2f ppm)"
                 % (len(recals), min(meds), max(meds),
                    max(r[4] for r in recals)))
    else:
        l.append("- Auto m/z recalibration: NO correction applied "
                 "(data already calibrated, or not enough calibrant "
                 "clusters)")
    if _EMPRUNTS_CALIBRATION_RUN:
        l.append("- Calibration borrowed (calibrant zone missing "
                 "or defective): %d file(s) borrowed the calibration "
                 "of another file (%d with m/z correction applied) "
                 "— same folder first, another folder as a last "
                 "resort, always the same mode"
                 % (len(_EMPRUNTS_CALIBRATION_RUN),
                    sum(1 for e in _EMPRUNTS_CALIBRATION_RUN
                        if e[4])))
    if meds_derive:
        l.append("- Post-run calibrant drift: max |median| %.2f ppm"
                 % max(meds_derive))
    else:
        l.append("- Post-run calibrant drift: not measurable (no "
                 "calibrant cluster)")
    l.append("")
    if lignes_syn:
        n_mes = sum(1 for s in lignes_syn
                    if (s.get("statut") or "") == "measured")
        l.append("## Compounds (%d measured / %d in the bank)"
                 % (n_mes, len(lignes_syn)))
        l.append("")
        l.append("| # | Compound | CAS | Status | RT mean | RT var "
                 "| n | λmax (nm) | Pol. | Qual. |")
        l.append("|---|----------|-----|--------|---------|--------"
                 "|---|-----------|------|-------|")
        l.extend(lignes_tab)
    else:
        l.append("## Compounds")
        l.append("")
        l.append("No compound measured in this run.")
    l.append("")
    l.append("## Bank safety (rollback)")
    l.append("")
    if _VERSION_RUN:
        l.append("- Backup of the bank BEFORE this run: %s"
                 % os.path.join(DOSSIER_HISTORIQUE, _VERSION_RUN,
                                "before"))
        l.append("- To roll back: copy these files back over the "
                 "bank folder above.")
        l.append("- Bank as written by this run: %s"
                 % os.path.join(DOSSIER_HISTORIQUE, _VERSION_RUN,
                                "outputs"))
    else:
        l.append("- Backup: NONE this run (nothing to back up or "
                 "backup failed)")
    l.append("- History of all runs: %s" % HISTORIQUE_INDEX)
    l.append("")
    l.append("## Points to verify")
    l.append("")
    if points:
        for i, (niv, txt) in enumerate(points, 1):
            l.append("%d. [%s] %s" % (i, niv, txt))
    _ev = sorted(set(globals().get('_ADDUITS_EVICTES') or []))
    if _ev:
        # 2026-11-25a: evicted adducts with their diagnosis - the
        # console '!' lines disappear with the window, the report
        # keeps the evidence
        l.append("")
        l.append("## Evicted adducts (diagnosis, 2026-11-25a)")
        l.append("")
        for e in _ev:
            l.append("- %s" % e)
    if alertes_methode:
        for i, al in enumerate(alertes_methode, len(points) + 1):
            l.append("%d. [ALERT] LC method registry: %s" % (i, al))
    if not points and not alertes_methode:
        l.append("Nothing flagged by the automatic checks.")
    l.append("")
    composits = {}
    for niv, txt in points:
        mcmp = re.match(r"^(.*?) \(([^()]*)\):", txt)
        if not mcmp or niv not in ("ALERT", "CHECK"):
            continue
        lab = ("%s (%s)" % (mcmp.group(1), mcmp.group(2))
               if mcmp.group(2) else mcmp.group(1))
        if niv == "ALERT" or lab not in composits:
            composits[lab] = niv
    for niv in ("ALERT", "CHECK"):
        labs = sorted(k for k, v in composits.items() if v == niv)
        if labs:
            l.append("- Compounds with %s checks (%d): %s"
                     % (niv, len(labs), ", ".join(labs)))
            # 2026-11-24a: the CONSOLE line stays short - the 24/11
            # run listed 31 compounds (some with multi-word IUPAC
            # names) in one unreadable line; the full list remains
            # in the report above
            if len(labs) <= 8:
                dire("Compounds with %s checks (%d): %s — see the "
                     "report" % (niv, len(labs), ", ".join(labs)))
            else:
                dire("Compounds with %s checks (%d) — see the "
                     "report for the detailed list"
                     % (niv, len(labs)))
    l.append("")
    l.append("*Generated automatically by standards_bank_extraction.py"
             " — transfer this file for re-analysis.*")
    return "\n".join(l) + "\n"


def nom_version(dossier):
    base = os.path.basename(os.path.abspath(dossier or ".")) or "root"
    propre = re.sub(r"[^A-Za-z0-9._-]+", "_", base)[:40]
    return "%s_%s" % (time.strftime("%Y%m%d_%H%M%S"), propre)


def copier_fichiers(fichiers, cible):
    os.makedirs(cible, exist_ok=True)
    n = 0
    for f in fichiers:
        try:
            shutil.copy2(f, os.path.join(cible, os.path.basename(f)))
            n += 1
        except OSError:
            pass
    return n


def purger_historique():
    try:
        versions = sorted(
            v for v in os.listdir(DOSSIER_HISTORIQUE)
            if os.path.isdir(os.path.join(DOSSIER_HISTORIQUE, v)))
    except OSError:
        return 0
    n = 0
    while len(versions) > HISTORIQUE_MAX_VERSIONS:
        vieux = versions.pop(0)
        shutil.rmtree(os.path.join(DOSSIER_HISTORIQUE, vieux),
                      ignore_errors=True)
        n += 1
    return n


def sauver_historique(dossier, phase, statut, n_std=0):
    # Recovery backup:
    # " backup " copies the state BEFORE any write (return point if
    # the run goes wrong), " final " copies the amended bank after a
    # successful run, " error " copies nothing but logs (the sound version
    # remains the " backup " one). History NEVER fails
    # a run: any write error is silent.
    global _VERSION_RUN
    if phase == "error" and not _VERSION_RUN:
        return "", 0
    try:
        os.makedirs(DOSSIER_HISTORIQUE, exist_ok=True)
        if phase == "backup":
            _VERSION_RUN = nom_version(dossier)
        ver = _VERSION_RUN or nom_version(dossier)
        n = 0
        if phase != "error":
            sous = 'before' if phase == "backup" else "outputs"
            n = copier_fichiers(fichiers_banque(), os.path.join(
                DOSSIER_HISTORIQUE, ver, sous))
        entete = 'timestamp;folder;script_version;status;standards;files;version'
        deja = os.path.exists(HISTORIQUE_INDEX)
        with open(HISTORIQUE_INDEX, "a", encoding="utf-8") as f:
            if not deja:
                f.write(entete + "\n")
            f.write("%s;%s;%s;%s;%d;%d;%s\n"
                    % (time.strftime("%Y%m%d_%H%M%S"), dossier,
                       VERSION_SCRIPT, statut, n_std, n, ver))
        purger_historique()
        return ver, n
    except OSError:
        return "", 0


def demander_dossier(dossier):
    """INTERACTIVE PROMPT (version j): double-click WITHOUT arguments and no data detected ->
    the script ASKS for the data folder path at the keyboard
    (the path can be PASTED or DRAG-AND-DROPPED into the console:
    Windows quotes and spaces are stripped automatically).
    3 tries; empty entry or non-interactive stdin (tests,
    redirections) -> None: the normal configuration error is
    displayed afterwards; the behaviour of existing runs is
    UNCHANGED. Returns the chosen path, or None.     SEVERAL paths pasted at once (Windows CONCATENATES them
    " " path1 "" path2 " " ) -> LIST of valid folders,
    chained one by one by the __main__ (one full run per
    folder); the non-existent ones are reported and ignored."""
    try:
        if not sys.stdin.isatty():
            return None
    except (AttributeError, ValueError, OSError):
        return None
    for _ in range(3):
        try:
            print()
            print('No data found in: %s' % os.path.abspath(dossier))
            rep = input('Enter the data folder path (or drag-and-drop '
                        'it HERE and press Enter): ')
        except (EOFError, OSError):
            return None
        # SEVERAL FOLDERS PASTED AT ONCE -
        # Windows pastes them CONCATENATED " " path1 "" path2 ""... "
        # and the old code took it all for a single path ->
        # " folder not found ". Extract EACH quoted segment:
        # the valid folders are RETURNED AS A
        # LIST (main() chains the runs, one per folder), the
        # non-existent ones are reported and ignored. A SIMPLE
        # entry (a single path, with or without quotes)
        # stays UNCHANGED (single string).
        multi = [c for c in re.findall(r'"([^"]+)"', rep)
                 if c.strip()]
        if len(multi) > 1:
            valides = []
            for c in multi:
                c = c.strip()
                if (os.path.isdir(c)
                        or (c.lower().endswith(".d")
                            and os.path.isdir(os.path.dirname(c)))):
                    if c not in valides:
                        valides.append(c)
                else:
                    print('  ! folder not found (ignored): %s' % c)
            if valides:
                return valides
            print('  ! no valid folder among the %d pasted paths'
                  % len(multi))
            continue
        rep = rep.strip().strip('"').strip("'").strip()
        if not rep:
            return None
        if os.path.isdir(rep):
            return rep
        # a .d folder is kept as-is: the ".d -> parent folder"
        # is resolved later, as for drag-and-drop
        if rep.lower().endswith(".d") and os.path.isdir(
                os.path.dirname(rep)):
            return rep
        print('  ! folder not found: %s' % rep)
    return None


# STREAMLINED DISPLAY (minimal console, the end-of-run report
# gathers all the needed information): during the
# MEASUREMENT of an interactive session, the console keeps only
# the essentials (progress, " ! " alerts, banners, PREVIEW);
# ALL the detail (methods, acquisition dates, adducts, RT/UV
# of each candidate...) keeps being written to the full
# JOURNAL, and the end-of-run REPORT gathers the essentials. Inactive
# outside an interactive session (full display unchanged) and
# reset as soon as the measurement ends (the decision,
# comparison and final summary display normally).
_CONSOLE_EPUREE = False


def _visible_console(msg):
    """Streamlined-display filter: True = the line must show
    on the console. During the measurement of an interactive session,
    only the per-file progress bars and the banners
    stay visible (the per-compound detail is removed from the
    console): the detail - " ! " alerts
    included - goes only to the JOURNAL, and the essentials
    go to the end-of-run REPORT (" Points to verify "), nothing
    is lost. Exceptions ALWAYS visible as vital or
    actionable: the storage PAUSE (reprise_stockage:
    UNREACHABLE / PAUSED / still waiting / storage back -
    the user must see that the run is waiting for the server and
    will resume by itself) and the 2 actionable early-run alerts
    (script folder not writable -> outputs
    relocated; bank file open/locked -> close it before the
    run)."""
    if not _CONSOLE_EPUREE:
        return True
    s = msg.lstrip()
    if not s:
        return True
    if (s.startswith('[') or s[0] in '=-'
            or s.startswith('PREVIEW')):
        return True
    if s.startswith('!') and ('UNREACHABLE' in s
                              or 'not writable' in s
                              or 'open/locked' in s):
        return True
    return (s.startswith('PAUSED')
            or s.startswith('still waiting')
            or s.startswith('storage back'))


def afficher_resume_rt(rapports):
    """GLOBAL RT VIEW OF THIS RUN (individual averages and
    global RT variation): for EACH measured
    compound - average RT, number of analyses,
    individual RTs (8 max shown, then " (+N more) ") and variation (max - min), sorted by
    increasing average RT; then the folder's GLOBAL statistics
    (average and max variation with its compound). The
    individual RTs are deduplicated per raw file (the adducts
    of one injection share the RT). Returns
    (n_compounds, n_analyses); (0, 0) if nothing measured."""
    par_cas = {}
    noms = {}
    for rp in rapports:
        c = rp[0]
        try:
            rt = float((rp[6].get(COL["tr_min"]) or "")
                       .replace(",", "."))
        except ValueError:
            continue
        cas = (c.get("cas") or c.get("feature_id") or "").strip()
        if not cas:
            continue
        fiche = (rp[6].get(COL["raw_file"]) or "").strip()
        par_cas.setdefault(cas, {})[fiche] = rt
        noms[cas] = c.get("name") or cas
    if not par_cas:
        return 0, 0
    lignes = []
    n_analyses = 0
    variations = []
    var_max = (-1.0, "")
    for cas, par_fiche in par_cas.items():
        rts = sorted(par_fiche.values())
        moyen = sum(rts) / len(rts)
        var = max(rts) - min(rts)
        n_analyses += len(rts)
        variations.append(var)
        if var > var_max[0]:
            var_max = (var, cas)
        liste = ", ".join("%.2f" % r for r in rts[:8])
        if len(rts) > 8:
            liste += " (+%d more)" % (len(rts) - 8)
        lignes.append((moyen, cas, noms.get(cas, cas),
                       len(rts), liste, var))
    lignes.sort()
    dire("RT SUMMARY of this run — %d compound(s), %d"
         " analysis(es):" % (len(lignes), n_analyses))
    for moyen, cas, nom, n, liste, var in lignes:
        dire("  %s (%s): mean RT %.2f min — %d analysis(es):"
             " %s — variation %.2f min"
             % (nom, cas, moyen, n, liste, var))
    dire("GLOBAL: RT variation mean %.2f min, max %.2f min"
         " (%s) over %d compound(s)"
         % (sum(variations) / len(variations), var_max[0],
            var_max[1], len(lignes)))
    return len(lignes), n_analyses


def decision_amendement(nb_analyses, alertes=None):
    """FINAL AMENDMENT QUESTION (): asked at the
    END of the run, after the measurement, the global RT view
    and the DRAFT REPORT (the report is generated
    BEFORE the question - the user reads it before
    answering) -
    A = amend the bank NOW with EVERYTHING (this run's
    measurements are written as they are, without re-running
    the script or re-measuring); [Enter], N, NO, P or PREVIEW = write nothing
    (the bank stays unchanged); answer not understood -> asked again
    3 times then NOTHING (safe choice); non-interactive stdin -> None.
    Answer O: amend ONLY the compounds WITHOUT an alert - alerts = dict
    {cas: bool} returned by afficher_preview_ecarts (RT verdict
    " ALERT " or mass error > RAPPORT_PPM_MAX); flagged compounds
    are SKIPPED: their run measurements are NOT
    written and their ALREADY-BANKED data stay as
    they are; O also accepts the
    synonyms of A. Returns True (everything), 'OK' (without
    the flagged ones), False or None; O with NO compound without
    an alert -> False (nothing to write, explicit message)."""
    try:
        if not sys.stdin.isatty():
            return None
    except (AttributeError, ValueError, OSError):
        return None
    a = alertes or {}
    n_alert = sum(1 for v in a.values() if v)
    for _ in range(3):
        try:
            dire("AMEND the bank with these %d analysis(es)?"
                 " [Enter] = nothing written, A = amend ALL,"
                 " O = amend ONLY the compound(s) WITHOUT alert"
                 " flag (%d passed)" % (nb_analyses,
                                        len(a) - n_alert),
                 fin="")
            rep = input('')
            dire("")
        except (EOFError, OSError):
            return None
        rep = rep.strip().upper()
        if rep in ('', 'N', 'NO', 'P', 'PREVIEW'):
            return False
        if rep in ('A', 'AMEND', 'Y', 'YES'):
            return True
        if rep in ('O', 'ONLY', 'OK'):
            if n_alert == 0:
                return True
            if n_alert >= len(a):
                dire('  ! every compound has an alert flag:'
                     ' nothing would be written — answer A'
                     ' (all) or [Enter] (nothing)')
                return False
            return 'OK'
        dire('  ! answer [Enter] (nothing written), A (amend'
             ' ALL) or O (amend ONLY the compound(s) without'
             ' alert flag)')
    return False


def amender_maintenant(reels, dossier, tmp_preview, passes=None):
    """COMMIT OF THE FINAL QUESTION (): answer A at the
    end -> the bank is written NOW, without re-running the
    script or re-measuring: (1) the REAL output paths are
    restored (the run measured in a disposable temporary
    folder); (2) BACKUP FIRST (backup/history like a
    normal run: return point); (3) this run's temporary MS
    MGF is APPENDED to the real MGF (the final merge will
    deduplicate by FEATURE_ID, last wins); (4) the temporary
    registry (copy of the real one + this run's line, migrations
    included) is copied OVER the real registry. Returns True if
    the rest of the run must write for real; False if the real MGF
    is UNREACHABLE (Excel open...) -> the master and the rest
    stay INTACT (the run ends in preview, nothing else is
    written).
    Answer O: passes = set of CAS to
    SKIP (compounds with an alert); the temporary MS-MGF blocks
    whose FEATURE_ID (CAS_POL_ANALYSIS_ADDUCT) carries
    a skipped CAS are NOT APPENDED (the compound's old spectra
    in the real MGF stay intact - otherwise the " last
    wins " merge would have overwritten them with the run's
    dubious spectra)."""
    passes = passes or set()
    tmp_mgf = MGF_SORTIE
    tmp_registre = METHODS_CSV
    for _n in ("MGF_SORTIE", "UV_MGF", "SYNTHESE_XLSX",
               "RAPPORT_MD", "METHODS_CSV"):
        globals()[_n] = reels[_n]
    sauver_historique(dossier, "backup", 'start')
    try:
        if (tmp_preview and os.path.isfile(tmp_mgf)
                and os.path.getsize(tmp_mgf)):
            with open(tmp_mgf, "r", encoding="utf-8",
                      errors="replace") as f:
                blocs = f.read()
            if passes:
                # the blocks of the SKIPPED compounds do NOT
                # migrate: their old spectra stay intact
                gardes = []
                for m in re.finditer(r"(?ms)BEGIN IONS.*?END IONS",
                                     blocs):
                    corps = m.group(0)
                    fmid = re.search(r"(?m)^FEATURE_ID=(\S+)",
                                     corps)
                    if fmid and fmid.group(1).split("_")[0] \
                            in passes:
                        continue
                    gardes.append(corps)
                blocs = "".join(b + "\n\n" for b in gardes)
            with open(reels["MGF_SORTIE"], "a",
                      encoding="utf-8") as f:
                f.write(blocs)
    except OSError as e:
        dire('  ! %s cannot be written (%s): close it (Excel?)'
             % (os.path.basename(reels["MGF_SORTIE"]), e))
        dire('  ! NOTHING else written — the bank master is'
             ' UNCHANGED (close the file, run again, answer A)')
        return False
    if tmp_preview and os.path.isfile(tmp_registre):
        try:
            shutil.copyfile(tmp_registre, reels["METHODS_CSV"])
        except OSError:
            pass
    if passes:
        dire('  AMEND (ONLY the compounds WITHOUT alert flag):'
             ' the %d compound(s) flagged are PASSED — their'
             ' measurements of this run are NOT written, their'
             ' bank data stay as they were' % len(passes))
    else:
        dire('  AMEND NOW: writing the bank with the measurements'
             ' of this run (no re-run needed)')
    return True


def verifier_entrees(dossier):
    problemes = []
    master_absent = not os.path.exists(MASTER_CSV)
    if DOSSIER_BAF:
        if not os.path.isdir(DOSSIER_BAF):
            problemes.append('DOSSIER_BAF does not exist: %s\n'
                             '        -> fix the path at the top of the '
                             "script" % DOSSIER_BAF)
        elif not trouver_dossiers_baf(DOSSIER_BAF):
            problemes.append(
                'no .d folder (containing analysis.baf) found '
                'in: %s' % DOSSIER_BAF)
    else:
        nmz = len(glob.glob(os.path.join(dossier, "*.mzXML"))
                  + glob.glob(os.path.join(dossier, "*.mzxml"))
                  + glob.glob(os.path.join(dossier, "*.mzML"))
                  + glob.glob(os.path.join(dossier, "*.mzml")))
        if nmz == 0:
            problemes.append(
                'no data to analyse: normal mode (direct '
                'reading of Bruker .d) not enabled, and no '
                'mzXML/mzML in %s\n'
                '        -> put the script INSIDE the .d folder '
                'and double-click (auto detection),\n'
                '        or drag-and-drop the .d folder '
                'directly onto the script icon,\n'
                '        or set DOSSIER_BAF at the top of the script '
                '(DOSSIER_BAF line = ""), e.g.:\n'
                "           DOSSIER_BAF = r\"D:\\...\\Commercial "
                'Standards\\New folder"'
                % os.path.abspath(dossier))
    if problemes:
        print('\nCONFIGURATION TO FIX BEFORE CONTINUING:')
        for p in problemes:
            print("  - %s" % p)
        sys.exit(1)


def afficher_preview_ecarts(banque_avant, rapports, dossier):
    """DEVIATION PREVIEW (version k): for each compound measured this run, shows the
    RT deviation and the AVERAGE mass error between THIS folder and the
    bank's current average - to DECIDE whether to amend.
    Called ONLY in PREVIEW mode: nothing is written, the
    function only displays. Verdicts = report thresholds:
    |delta RT| > RAPPORT_TR_VAR_ALERT (0.50) -> ALERT (different
    LC method or wrong peak?), > RAPPORT_TR_VAR_CHECK (0.15)
    -> CHECK, else OK; average ppm > RAPPORT_PPM_MAX -> flag.
    NEW compounds (absent from the bank BEFORE the run): no
    external reference -> internal-coherence check, PER
    MOLECULE, shown as a quick-read TABLE ): RT delta between injections (same
    thresholds/verdicts, counted in the same recap), ppm
    spread between injections of the same (polarity, adduct) pair, and
    delta m/z vs THE EXPECTED - average and max mass error over
    ALL detected adducts (the identity gives the theoretical
    exact mass): a check that the peak was indeed
    detected.
    Observation on the capture of the
    new-compounds table: wrapped lines, broken
    columns, unreadable verdicts): the OLD ones ALSO come as
    an aligned table, the name is truncated " ... " WITHOUT ever cutting
    the CAS, the verdict sits in a DEDICATED COLUMN, everything fits
    the console width (largeur_console) - and the function
    RETURNS the {cas: alert} dict of the compounds to FLAG
    (RT verdict " ALERT " OR mass error > RAPPORT_PPM_MAX)
    for the O choice of decision_amendement (amend ONLY
    the compounds without an alert)."""
    def _moy(v):
        return sum(v) / len(v) if v else None

    def _f(x):
        return ("%.2f" % x) if x is not None else "n/a"

    def _nom(cas, b):
        # " name (CAS) " label truncated " ... " WITHOUT ever
        # cutting the CAS (the name alone is shortened first)
        nom = noms.get(cas, cas)
        if nom == cas:
            lbl = cas
        else:
            lbl = "%s (%s)" % (nom, cas)
        if len(lbl) <= b:
            return lbl
        k = b - len(cas) - (4 if nom != cas else 3)
        if nom != cas and k >= 6:
            return "%s... (%s)" % (nom[:k - 3].rstrip(), cas)
        return lbl[:max(1, b - 3)] + "..."

    def _tableau(colonnes, lignes):
        # ALIGNED TABLE: each column's width = max
        # (title, cells); the name column is TRUNCATED when the
        # total exceeds the console (largeur_console, fallback 78)
        larg = [max(c[1], len(c[0])) for c in colonnes]
        for l in lignes:
            for i, cell in enumerate(l[1:]):
                larg[i + 1] = max(larg[i + 1], len(cell))
        labels = [_nom(l[0], 10 ** 6) for l in lignes] if lignes else []
        larg[0] = max(larg[0], max((len(s) for s in labels),
                                   default=0))
        fixe = 2 + (len(larg) - 1) + sum(larg[1:])
        if largeur_console() - fixe < larg[0]:
            larg[0] = max(12, largeur_console() - fixe)
            labels = [_nom(l[0], larg[0]) for l in lignes]
        tete = "  " + colonnes[0][0].ljust(larg[0])
        for i, c in enumerate(colonnes[1:]):
            tete += " " + (c[0].ljust(larg[i + 1]) if c[2]
                           else c[0].rjust(larg[i + 1]))
        dire(tete)
        for lab, l in zip(labels, lignes):
            s = "  " + lab.ljust(larg[0])
            for i, cell in enumerate(l[1:]):
                s += " " + (cell.ljust(larg[i + 1])
                            if colonnes[i + 1][2]
                            else cell.rjust(larg[i + 1]))
            dire(s)

    dossier_st, noms = {}, {}
    for rp in rapports:
        c = rp[0]
        cas = (c.get("cas") or c["feature_id"] or "").strip()
        if not cas:
            continue
        row = rp[6]
        try:
            rt = float((row.get(COL["tr_min"]) or "")
                       .replace(",", "."))
        except ValueError:
            rt = None
        try:
            ppm = abs(float((row.get(COL["error_ppm"]) or "")
                            .replace(",", ".")))
        except ValueError:
            ppm = None
        e = dossier_st.setdefault(cas, {"rt": [], "ppm": []})
        noms.setdefault(cas, (c.get("name") or "").strip() or cas)
        fiche = (row.get(COL["raw_file"]) or "").strip()
        if rt is not None:
            e["rt"].append(rt)
            if fiche:
                e.setdefault("inj", {})[fiche] = rt
        if ppm is not None:
            e["ppm"].append(ppm)
            if fiche:
                cpl = ((c.get("polarity") or "").strip().upper(),
                       (c.get("adduct") or "").strip())
                e.setdefault("cpl", {}).setdefault(cpl,
                                                   {})[fiche] = ppm
        try:
            mz_c = float((row.get(COL["measured_mz"]) or "")
                         .replace(",", "."))
        except ValueError:
            mz_c = None
        if mz_c is not None:
            e.setdefault("mz", []).append(mz_c)

    dire("")
    dire("=" * LARGEUR_ENTETE)
    dire("  PREVIEW — NOTHING WRITTEN TO THE BANK")
    dire('  Bank folder untouched: %s'
         % os.path.dirname(os.path.abspath(MASTER_CSV)))
    dire("=" * LARGEUR_ENTETE)
    dire('  Delta RT / mass error vs the CURRENT bank'
         ' (data folder: %s)' % os.path.basename(dossier.rstrip("/\\")))
    n_ok = n_check = n_alert = 0
    anciens, nouveaux, verdicts = [], [], {}
    for cas in sorted(dossier_st):
        e = dossier_st[cas]
        seuil_c = (seuil_ppm(min(e["mz"])) if e.get("mz")
                   else RAPPORT_PPM_MAX)
        if cas not in banque_avant:
            # SUMMARY OF THE NEW COMPOUNDS: no bank reference ->
            # check by INTERNAL COHERENCE, PER MOLECULE, in a
            # TABLE: RTs deduplicated per raw file (same
            # rule as afficher_resume_rt), RT delta = max-min
            # between injections (SAME thresholds and verdicts as the
            # old/new comparison, counted in the same
            # recap), ppm spread between injections of the
            # same (polarity, adduct) pair, and delta m/z vs
            # THE EXPECTED: average and max mass error over
            # ALL detected adducts (the master's identity
            # gives each adduct's theoretical exact mass).
            inj = e.get("inj") or {}
            rts = (sorted(set(inj.values())) if inj
                   else sorted(set(e["rt"])))
            # cc2: the injection count is the number of DISTINCT RAW
            # FILES - two injections with the same RT to the hundredth
            # were displayed "1 inj, single" (excellent repeatability
            # mistaken for a missing injection)
            n_inj = len(inj) if inj else len(e["rt"])
            rt_d = _moy(rts)
            verdict, delta_rt = None, None
            if n_inj >= 2:
                delta_rt = rts[-1] - rts[0]
                if delta_rt > RAPPORT_TR_VAR_ALERT:
                    verdict, n_alert = "ALERT", n_alert + 1
                elif delta_rt > RAPPORT_TR_VAR_CHECK:
                    verdict, n_check = "CHECK", n_check + 1
                else:
                    verdict, n_ok = "OK", n_ok + 1
            spreads = [max(v.values()) - min(v.values())
                       for v in (e.get("cpl") or {}).values()
                       if len(v) >= 2]
            nouveaux.append((cas, n_inj, rt_d, delta_rt,
                             verdict,
                             max(spreads) if spreads else None,
                             _moy(e["ppm"]),
                             max(e["ppm"]) if e["ppm"] else None))
            # verdicts RETURNED for the O choice (amend
            # only the compounds WITHOUT an alert): a new
            # compound is flagged if its internal RT delta is ALERT or if
            # its max mass error exceeds RAPPORT_PPM_MAX
            verdicts[cas] = (
                verdict == "ALERT"
                or (max(e["ppm"]) if e["ppm"] else 0)
                > seuil_c)
            continue
        b = banque_avant[cas]
        rt_d, rt_b = _moy(e["rt"]), _moy(b["rt"])
        ppm_d, ppm_b = _moy(e["ppm"]), _moy(b["ppm"])
        if rt_d is None or rt_b is None:
            continue
        delta = abs(rt_d - rt_b)
        if delta > RAPPORT_TR_VAR_ALERT:
            verdict, n_alert = "ALERT", n_alert + 1
        elif delta > RAPPORT_TR_VAR_CHECK:
            verdict, n_check = "CHECK", n_check + 1
        else:
            verdict, n_ok = "OK", n_ok + 1
        # more than 3 dire() per compound (overflow on
        # narrow consoles): the compound goes
        # to a list, the TABLE is rendered after the loop
        anciens.append((cas, len(b["rt"]), len(e["rt"]), rt_b,
                        rt_d, delta, ppm_b, ppm_d, verdict))
        verdicts[cas] = (verdict == "ALERT"
                         or (ppm_d or 0) > seuil_c)
    if n_ok + n_check + n_alert == 0 and not nouveaux:
        dire('  (no compound of this folder is in the bank and'
             ' none was measured)')
    # TABLE of the compounds ALREADY IN THE BANK (before: 3 lines
    # per compound that wrapped): one line per compound,
    # aligned columns, verdict in a dedicated column
    if anciens:
        dire('  %d compound(s) of this folder IN THE CURRENT BANK'
             ' — folder vs bank (n = bank/folder analyses):'
             % len(anciens))
        _tableau(
            [("compound", 8, True),
             ("n b/f", 3, False),
             ("RT bank", 7, False),
             ("RT fld", 6, False),
             ("dRT", 3, False),
             ("m/z err bank->folder", 8, False),
             ("verdict", 3, False)],
            [(cas, "%d/%d" % (n_b, n_f), _f(rt_b), _f(rt_d),
              _f(dlt),
              "%s -> %s%s" % (_f(ppm_b), _f(ppm_d),
                              (" [>%.0f]" % seuil_c
                               if (ppm_d or 0) > seuil_c
                               else "")),
              verdict)
             for (cas, n_b, n_f, rt_b, rt_d, dlt, ppm_b, ppm_d,
                  verdict) in anciens])
        if any(a[-1] == "ALERT" for a in anciens):
            dire('  (ALERT > %.2f min: different LC method or bad'
                 ' peak?)' % RAPPORT_TR_VAR_ALERT)
    dire('  %d compound(s) compared: %d OK / %d CHECK / %d ALERT'
         % (n_ok + n_check + n_alert, n_ok, n_check, n_alert))
    if nouveaux:
        # control TABLE of the new compounds:
        # one line per molecule for the quick read of the
        # person deciding whether to amend
        dire('  %d NEW compound(s) of this folder (not in the'
             ' bank) — detection check' % len(nouveaux))
        dire('  (delta m/z vs the expected exact mass of the'
             ' identity, averaged over ALL detected adducts)')
        _tableau(
            [("compound", 8, True),
             ("inj", 3, False),
             ("RT fld", 6, False),
             ("dRT inj", 3, False),
             ("spread", 3, False),
             ("m/z err avg/max", 8, False),
             ("verdict", 9, False)],
            [(cas, "%d" % n_inj, _f(rt_d),
              (_f(d_rt) if d_rt is not None
               else ("single" if n_inj == 1 else "n/a")),
              (_f(spread) if spread is not None else "-"),
              "%s avg/%s max%s" % (_f(ppm_moy), _f(ppm_max),
                                   (" [>%.0f]" % seuil_c
                                    if (ppm_max or 0)
                                    > seuil_c else "")),
              (verdict if verdict
               else ("single inj" if n_inj == 1 else "n/a")))
             for (cas, n_inj, rt_d, d_rt, verdict, spread,
                  ppm_moy, ppm_max) in nouveaux])
        if any(v == "ALERT" for _, _, _, _, v, *_ in nouveaux):
            dire('  (ALERT > %.2f min: different LC method or bad'
                 ' peak?)' % RAPPORT_TR_VAR_ALERT)
    # the FLAGS (RT ALERT or m/z > threshold) feed the
    # O choice of the final question: amend ONLY the
    # compounds without an alert, the others STAY as they are
    n_flag = sum(1 for a in verdicts.values() if a)
    if n_flag:
        if len(verdicts) > n_flag:
            dire('  %d compound(s) with an ALERT flag (RT ALERT or'
                 ' m/z error > %.1f ppm (%.1f for low m/z): at the'
                 ' final question, O amends ONLY the %d other'
                 ' compound(s) — the flagged ones stay as they'
                 ' already are in the bank'
                 % (n_flag, RAPPORT_PPM_MAX,
                    RAPPORT_PPM_MAX_BAS_MZ,
                    len(verdicts) - n_flag))
        else:
            dire('  %d compound(s) measured, ALL with an ALERT'
                 ' flag (RT ALERT or m/z error > %.1f ppm): O'
                 ' would write NOTHING — answer A (amend all'
                 ' anyway) or [Enter] (nothing)'
                 % (len(verdicts), RAPPORT_PPM_MAX))
    dire("-" * LARGEUR_ENTETE)
    dire('  To AMEND the bank for real: run again and answer A'
         ' (amend ALL) or O (amend ONLY the compounds without'
         ' alert flag) at the END question — or set PREVIEW ='
         ' False in the script')
    return verdicts


def _cibles_de_ligne(row):
    """search targets for ONE master row (same
    construction as the run's `cibles` loop, isolated for
    lazy discovery: the row created from the detected
    polarity becomes searchable WITHIN THE SAME run). Returns a
    list (empty when the mass or the adduct is unknown: without
    a web identity the target cannot be computed)."""
    adduits = [a.strip() for a in
               (row.get(COL['adduct']) or "").split(";") if a.strip()]
    if not adduits:
        adduits = (["[M+H]+"]
                   if (row.get(COL["polarity"]) or "POS").strip()
                   .upper() == "POS" else ["[M-H]-"])
    try:
        masse_m = float((row.get(COL["mass"]) or "0")
                        .replace(",", "."))
    except ValueError:
        return []
    if masse_m <= 0:
        return []
    res = []
    for add in adduits:
        if add not in ADDUITS:
            continue
        res.append({
            "cle": "%s|%s" % (row[COL["feature_id"]], add),
            "feature_id": row[COL["feature_id"]],
            'name': row.get(COL["name"], ""),
            "inchikey": row.get(COL["inchikey"], ""),
            "smiles": row.get(COL["smiles"], ""),
            "cas": (row.get(COL["cas"]) or "").strip(),
            'adduct': add,
            'polarity': (row.get(COL['polarity']) or "POS")
                        .strip().upper(),
            "masse_m": masse_m,
            "mz_theo": masse_theorique(masse_m, add),
            "row": row,
        })
    return res



# 2026-12-08a: TARGETS RT/RI SCAN MODE (« scan de cibles », demande de
# Stéphane : retrouver les composés ISOLÉS A/B dans TOUTES les
# acquisitions de la campagne, y compris les MÉLANGES COMPLEXES
# - extraits et fractions de pollens). READ-ONLY : la banque
# (master/MGF/xlsx/registry) n'est NI lue NI écrite ; seule la
# table de sortie targets_rt_ri_scan.csv est écrite DANS LE DOSSIER
# DE DONNÉES. Activation : --scan sur la ligne de commande ou
# SCAN_TARGETS_MODE = True (double-clic).
SCAN_TARGETS_MODE = False
SCAN_CSV          = "targets_rt_ri_scan.csv"
SCAN_ADDUITS      = ("[M+H]+", "[M-H]-")
SCAN_POLARITES    = {"[M+H]+": "POS", "[M-H]-": "NEG"}
# cible = (nom, masse_monoisotopique, RT attendu min, lambda_max
# attendu) - Isolated A/B validés par Stéphane (UV 07/12/2026) :
SCAN_CIBLES = [
    ("Isolated A", 478.111126, 8.30, "218;270;327sh"),
    ("Isolated B", 640.163950, 7.30, "217;270;327"),
]


def _fichiers_scan(dossier):
    """[2026-12-08c] Every scannable data file of a folder:
    native .d (trouver_dossiers_baf) + mzXML/mzML globs.
    [2026-12-08c] BUGFIX of the real pilot run: trouver_dossiers_baf
    returns a DICT {name: path} - list(dict) gave the KEYS (folder
    names WITHOUT the .d, FileNotFoundError) instead of the .d PATHS."""
    fichiers = list(trouver_dossiers_baf(dossier).values())
    for motif in ("*.mzXML", "*.mzxml", "*.mzML", "*.mzml"):
        fichiers.extend(glob.glob(os.path.join(dossier, motif)))
    return sorted(set(fichiers))


def _scan_lambda_max(traces_uv, cube, offset_uv, t_uv):
    """[2026-12-08a] Measured lambda_max at a UV apex: DAD cube
    first (real spectrum), chrom pseudo-spectrum as a fallback
    (INFORMATIONAL in scan mode - the pseudo-spectrum is never
    banked, but here nothing is banked). '' if no spectrum."""
    if t_uv is None:
        return ""
    pts = None
    if cube and traces_uv:
        con, sid, lams = cube
        lam_ref = max(traces_uv,
                      key=lambda l: max(a for _, a in traces_uv[l]))
        pts = spectre_uv_dad(con, sid, lams, traces_uv[lam_ref],
                             t_uv, offset_uv)
    if not pts and traces_uv:
        pts = spectre_uv_chrom(traces_uv, t_uv, offset_uv)
    if not pts:
        return ""
    maxima, _norm = analyser_uv(pts)
    if not maxima:
        return ""
    return ";".join("%dsh" % round(l) if sh else "%d" % round(l)
                    for l, _a, sh in maxima[:TOP_FRAGMENTS])


def scan_cibles(dossier=None):
    """[2026-12-08a] TARGETS RT/RI SCAN - read-only run: each data
    file of the folder (standard OR complex mixture) is scanned
    for the SCAN_CIBLES targets ([M+H]+ and [M-H]- only), MS1
    ONLY (no MS2 decoding: the RT is the goal). Output:
    targets_rt_ri_scan.csv in the data folder - one row per
    (target, adduct) really detected + one row per RI anchor
    measured on the paraben file(s) of the folder. The bank is
    NEVER touched."""
    dossiers = dossier
    if isinstance(dossiers, str):
        dossiers = [dossiers]
    if not dossiers:
        candidat = (DOSSIER_MZXML
                    if os.path.isdir(DOSSIER_MZXML)
                    else os.getcwd())
        if _fichiers_scan(candidat):
            dossiers = [candidat]
        else:
            dossiers = demander_dossier(candidat)
            if dossiers is None:
                print('STOP: no data folder given for the targets '
                      'scan.')
                sys.exit(1)
            if isinstance(dossiers, str):
                dossiers = [dossiers]
    for un_dossier in dossiers:
        _scan_cibles_dossier(un_dossier)


def _scan_cibles_dossier(dossier):
    fichiers = _fichiers_scan(dossier)
    if not fichiers:
        print('STOP: no scannable data file (.d / mzXML / mzML) in '
              '%s -> nothing to scan.' % os.path.abspath(dossier))
        sys.exit(1)
    parabens = [f for f in fichiers if est_fichier_paraben(f)]
    cibles_fichiers = [f for f in fichiers
                       if not est_fichier_paraben(f)]
    # RI table: the folder's OWN ri_calibrations.csv first (the
    # anchors of a PREVIOUS scan are REUSED - they are no longer
    # lost), then the paraben file(s) measured this run.
    ri_csv = os.path.join(dossier, "ri_calibrations.csv")
    ri_table = {}
    if parabens and os.path.exists(ri_csv):
        ri_table = charger_ri_table(ri_csv)
    ancrages = []
    if parabens:
        table_pb, _div = extraire_parabens(parabens, ri_table,
                                           avancement=progression)
        for cle, entrees in table_pb.items():
            ri_table.setdefault(cle, []).extend(entrees)
            ri_table[cle].sort()
            ancrages.extend((cle[0], cle[1], t, ri)
                            for t, ri in entrees)
        # 2026-12-08d: the ASSEMBLED table (folder CSV + anchors
        # measured this run) is re-sanitized per key - the rows of
        # an OLD CSV (written before this guard) are neutralized
        # at every run, without rewriting the file.
        for cle in list(ri_table):
            ri_table[cle] = filtrer_ancrages_monotones(ri_table[cle])
        _scan_persister_ancrages(ri_csv, ancrages)
    lignes = []
    for seq, pol, t, ri in sorted(ancrages):
        nom_pb = next((nom for nom, _m, ri_ref in ETALONS_RI
                       if abs(ri_ref - ri) < 1e-6), "")
        lignes.append({
            "type": "ancre", "dossier": dossier,
            "fichier": "", "sequence": seq, "polarite": pol,
            "cible": nom_pb, "adduct": PARABEN_ADDUITS.get(pol, ""),
            "rt_min": "%.2f" % t, "rt_attendu_min": "",
            "delta_rt_min": "", "ri": "%.0f" % ri,
            "cle_ancrage": "%s|%s" % (seq, pol), "note_ri": "",
            "mz_mesure": "", "error_ppm": "", "intensite_ms": "",
            "uv_pic_rt_min": "", "uv_hauteur": "",
            "uv_purete_pct": "", "uv_lambda_max": "",
            "uv_lambda_max_ref": "",
        })
    print()
    print("=" * 78)
    print("  TARGETS RT/RI SCAN (read-only) — the bank is NEVER "
          "touched")
    print("-" * 78)
    print("  Data        : %d data file(s) + %d RI standard(s)"
          % (len(cibles_fichiers), len(parabens)))
    print("  Targets     : %s" % "; ".join(
        "%s [M+H]+ %s / [M-H]- %s (RT ~%.2f min)"
        % (nom, fmt(masse_theorique(m, "[M+H]+")),
           fmt(masse_theorique(m, "[M-H]-")), rt_att)
        for nom, m, rt_att, _lam in SCAN_CIBLES))
    print("  RI anchors  : %d anchor(s) measured this run"
          % len(ancrages)
          + (" (+ ri_calibrations.csv of the folder reused)"
             if os.path.exists(ri_csv) else ""))
    print("  Output      : %s (in the data folder)" % SCAN_CSV)
    print("=" * 78)
    n_detect = 0
    for i, fpath in enumerate(cibles_fichiers, 1):
        try:
            nom_court = os.path.basename(fpath)
            prefixe = "SCAN %d/%d: %s — " % (i, len(cibles_fichiers),
                                            nom_court)
            progression(prefixe + "reading...")
            info = parse_nom_fichier(fpath)
            seq = info.get("sequence", nom_court)
            cibles = []
            for nom, masse_m, rt_att, _lam in SCAN_CIBLES:
                for add in SCAN_ADDUITS:
                    pol = SCAN_POLARITES[add]
                    cibles.append({
                        "cle": "%s|%s" % (nom, add), "feature_id": nom,
                        "name": nom, "inchikey": "", "smiles": "",
                        "adduct": add, "polarity": pol,
                        "masse_m": masse_m,
                        "mz_theo": masse_theorique(masse_m, add),
                        "row": {},
                    })
            traces_uv, offset_uv, cube = reprise_stockage(
                fpath, charger_uv_fichier, fpath)
            pics = []
            fenetre_ms = None
            if traces_uv:
                pics = pics_uv_chrom(traces_uv, offset_uv)
                if pics:
                    fenetre_ms = [(t - FENETRE_MS_MIN,
                                   t + FENETRE_MS_MIN)
                                  for t, _h in pics]
            # A target of a COMPLEX mixture may have NO UV peak of
            # its own (buried chrom): its EXPECTED RT window is
            # ALWAYS scanned too, plus the calibrant zone
            # (recalibration of old data drifted by 20-30 ppm).
            if fenetre_ms is None:
                fenetre_ms = []
            for _nom, _m, rt_att, _lam in SCAN_CIBLES:
                fenetre_ms.append((rt_att - FENETRE_MS_MIN,
                                   rt_att + FENETRE_MS_MIN))
            fenetre_ms.append((CALIBRANT_RT_DEBUT, CALIBRANT_RT_FIN))
            res, _, _ = reprise_stockage(
                fpath, analyser_source, fpath, cibles,
                fenetre=fenetre_ms, ms1_seul=True,
                avancement=(lambda ii, tot, p=prefixe: progression(
                    p + "reading spectra (MS1 only) "
                    + barre(ii, tot))))
            trouves = []
            for nom, masse_m, rt_att, lam_ref in SCAN_CIBLES:
                for add in SCAN_ADDUITS:
                    c = next(cc for cc in cibles
                             if cc["cle"] == "%s|%s" % (nom, add))
                    r = res[c["cle"]]
                    if "tr_min" not in r:
                        continue
                    tr = r["tr_min"]
                    pol = c["polarity"]
                    ri, cle_ri, note_ri = calculer_ri(
                        tr, pol, seq, ri_table)
                    t_uv = pic_uv_cible(pics, tr,
                                        pics[0][0] if pics else None)
                    h_uv = ""
                    if t_uv is not None:
                        for t_pic, h_pic in pics:
                            if abs(t_pic - t_uv) < 1e-9:
                                h_uv = "%.0f" % h_pic
                                break
                    pct_uv = ""
                    if traces_uv and t_uv is not None:
                        rsd = purete_uv(traces_uv, t_uv)
                        if rsd is not None:
                            pct_uv = "%.0f" % purete_uv_pct(rsd)
                    # 2026-12-08e: the DAD cube connection is
                    # NO LONGER closed here (per target): closing it
                    # after the FIRST hit made every LATER target of
                    # the SAME file crash with "Cannot operate on a
                    # closed database." -> the whole file was
                    # SKIPPED (pollens carrying Isolated A AND B:
                    # 100% of the AE3-2 batch). The cube is closed
                    # ONCE, after the target loops.
                    lam = _scan_lambda_max(traces_uv, cube,
                                           offset_uv, t_uv)
                    lignes.append({
                        "type": "cible", "dossier": dossier,
                        "fichier": nom_court, "sequence": seq,
                        "polarite": pol, "cible": nom, "adduct": add,
                        "rt_min": "%.2f" % tr,
                        "rt_attendu_min": "%.2f" % rt_att,
                        "delta_rt_min": "%.2f" % (tr - rt_att),
                        "ri": ("%.0f" % ri) if ri is not None else "",
                        "cle_ancrage": ("|".join(cle_ri)
                                        if cle_ri else ""),
                        "note_ri": note_ri or "",
                        "mz_mesure": fmt(r.get("measured_mz")),
                        "error_ppm": "%.2f" % r.get("error_ppm", 0.0),
                        "intensite_ms": "%.0f" % r.get("intensite",
                                                        0.0),
                        "uv_pic_rt_min": ("%.2f" % t_uv
                                          if t_uv is not None
                                          else ""),
                        "uv_hauteur": h_uv,
                        "uv_purete_pct": pct_uv,
                        "uv_lambda_max": lam,
                        "uv_lambda_max_ref": lam_ref,
                    })
                    n_detect += 1
                    trouves.append("%s %s: RT %.2f min%s"
                                   % (nom, add, tr,
                                      (" RI %.0f" % ri
                                       if ri is not None else "")))
            # 2026-12-08e: single close at the END of the file
            # (all targets measured first), cube guarded so a
            # crash never leaks the connection.
            if cube:
                cube[0].close()
                cube = None
            if not trouves:
                print("%sno target detected" % prefixe)
            else:
                print("%s%s" % (prefixe, " | ".join(trouves)))
        except StockageInjoignable:
            effacer_progression()
            print('  ! %s: data storage UNREACHABLE for too long '
                  '-> file SKIPPED (the scan continues)'
                  % os.path.basename(fpath))
            continue
        except Exception as e:
            effacer_progression()
            print('  ! %s: unreadable (%s) -> file SKIPPED'
                  % (os.path.basename(fpath), e))
            continue
    effacer_progression()
    sortie = os.path.join(dossier, SCAN_CSV)
    champs = ["type", "dossier", "fichier", "sequence", "polarite",
              "cible", "adduct", "rt_min", "rt_attendu_min",
              "delta_rt_min", "ri", "cle_ancrage", "note_ri",
              "mz_mesure", "error_ppm", "intensite_ms",
              "uv_pic_rt_min", "uv_hauteur", "uv_purete_pct",
              "uv_lambda_max", "uv_lambda_max_ref"]
    with open(sortie, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=champs, delimiter=";")
        w.writeheader()
        for l in lignes:
            w.writerow(l)
    print()
    print("=" * 78)
    print("  SCAN FINISHED — %d target hit(s) + %d RI anchor(s) "
          "over %d file(s)" % (n_detect, len(ancrages),
                               len(cibles_fichiers)))
    print("  Bank untouched — output written: %s"
          % os.path.abspath(sortie))
    print("=" * 78)
    return lignes


def _scan_persister_ancrages(ri_csv, ancrages):
    """[2026-12-08a] The measured RI anchors are NO LONGER LOST:
    they are APPENDED to ri_calibrations.csv in the data folder
    (the same file charger_ri_table reads) - a re-scan of the
    folder reuses them even without its paraben file. Idempotent:
    an identical (sequence, polarity, rt, RI) anchor is never
    written twice."""
    existants = set()
    anciennes = []
    if os.path.exists(ri_csv):
        try:
            with open(ri_csv, encoding="utf-8-sig") as f:
                anciennes = [l.rstrip("\r\n")
                             for l in f if l.strip()]
        except OSError:
            anciennes = []
        for l in anciennes:
            c = l.split(";")
            if len(c) >= 4 and not l.lower().startswith("sequence"):
                existants.add((c[0].strip().lower(),
                               c[1].strip().upper(),
                               c[2].strip(), c[3].strip()))
    nouvelles = []
    for seq, pol, t, ri in ancrages:
        cle = (seq.strip().lower(), pol.strip().upper(),
               "%.2f" % t, "%.0f" % ri)
        if cle in existants:
            continue
        existants.add(cle)
        nouvelles.append("%s;%s;%.2f;%.0f" % (seq, pol, t, ri))
    if not nouvelles:
        return
    try:
        with open(ri_csv, "a", encoding="utf-8-sig", newline="") as f:
            if not anciennes:
                f.write("sequence;polarity;rt_min;RI\r\n")
            for l in nouvelles:
                f.write(l + "\r\n")
        print("  RI anchors persisted: %d new anchor(s) -> %s"
              % (len(nouvelles), ri_csv))
    except OSError as e:
        print("  ! RI anchors NOT persisted (%s)" % e)


def main(dossier=None):
    global _OFFSET_UV_MESURE, _DOSSIER_OFFSET_MESURE, \
        _OFFSET_UV_TENTE
    t0 = time.time()
    # DECISION AT THE END (amendment decision at the end of the
    # process, without re-running the script): in an INTERACTIVE session, the run MEASURES FIRST
    # (in a temporary folder - NOTHING is written), shows the
    # global RT view, GENERATES THE DRAFT REPORT
    # then asks ONE SINGLE question - the REPORT
    # BEFORE THE DECISION (the user reads the report
    # before answering);
    # A = write the bank now (without re-measuring),
    # [Enter] = write nothing; non-interactive stdin (harness,
    # automated launches) -> the script's PREVIEW constant
    # keeps control. The console display is STREAMLINED during the
    # measurement (the detail goes to the journal, the end-of-run report
    # gathers the essentials).
    decision_fin = False
    try:
        decision_fin = DECISION_FIN and sys.stdin.isatty()
    except (AttributeError, ValueError, OSError):
        decision_fin = False
    globals()['_CONSOLE_EPUREE'] = decision_fin
    if decision_fin:
        globals()['PREVIEW'] = True
    # MULTI-FOLDER SESSION: the report's captures
    # (auto recalibrations, 0-standard files) are ACCUMULATED
    # over the whole session -> they are NOT reset between
    # the folders of an interactive session; an expired
    # session (no longer interactive) is purged.
    if _SESSION_MULTIDOSSIERS and not decision_fin:
        _finir_session_amendement()
    if not (decision_fin and _SESSION_MULTIDOSSIERS):
        _RECALIBRATIONS_RUN.clear()
        _CALIBRATIONS_RUN.clear()
        _EMPRUNTS_CALIBRATION_RUN.clear()
        _ZERO_STANDARDS_RUN.clear()
        _POLARITE_MISMATCH_RUN.clear()
        _STOCKAGE_PASSES_RUN.clear()
        _EXCLUSIONS_RUN.clear()
        _CAS_DETECTES_RUN.clear()
    # FIXED FOLDER (: the script
    # lives in ONE fixed folder; the data folders (local
    # or remote server, e.g. QTOF) come as an argument or via
    # drag-and-drop; the bank stays next to the script.
    if dossier is None:
        dossier = (sys.argv[1] if len(sys.argv) > 1
                   else DOSSIER_MZXML)
    # REAL multi-folder BUG: several folders dragged-and-dropped
    # at once (4 paths): in native .d mode the file list comes
    # from DOSSIER_BAF (global) which was only set on the FIRST folder
    # (" if dossier and not DOSSIER_BAF ") -> folders 2, 3, 4
    # RE-MEASURED FOLDER 1 every time. DOSSIER_BAF is
    # RECOMPUTED at EACH run from the requested folder (a constant
    # set by hand in the script keeps priority).
    if dossier and not _DOSSIER_BAF_UTILISATEUR:
        cible = os.path.abspath(dossier)
        if os.path.isdir(cible) and cible.lower().endswith(".d"):
            cible = os.path.dirname(cible)
        if os.path.isdir(cible) and trouver_dossiers_baf(cible):
            if DOSSIER_BAF != cible:
                globals()["DOSSIER_BAF"] = cible
                print('Native mode: .d folder provided '
                      '(drag-and-dropped)')
        else:
            globals()["DOSSIER_BAF"] = ""
    if not DOSSIER_BAF:
        try:
            ici = os.path.dirname(os.path.abspath(__file__))
        except NameError:
            ici = os.getcwd()
        if ici and trouver_dossiers_baf(ici):
            globals()["DOSSIER_BAF"] = ici
            print('Native mode: .d detected next to the script')
    # INTERACTIVE PROMPT (version j): double-click without arguments in a folder WITHOUT data
    # -> the script ASKS for the path (paste or drop it into the
    # console) instead of stopping on a manual configuration
    if not DOSSIER_BAF and dossier:
        nmz = len(glob.glob(os.path.join(dossier, "*.mzXML"))
                  + glob.glob(os.path.join(dossier, "*.mzxml"))
                  + glob.glob(os.path.join(dossier, "*.mzML"))
                  + glob.glob(os.path.join(dossier, "*.mzml")))
        if nmz == 0:
            rep = demander_dossier(dossier)
            if rep:
                # several folders pasted AT ONCE ->
                # the FIRST is analysed now, the others
                # are chained by the __main__ (one full run +
                # one amendment question PER folder, like
                # the folders passed as arguments)
                if isinstance(rep, list):
                    dossier = rep[0]
                    globals()['_DOSSIERS_A_TRAITER'] = rep[1:]
                    print('  ! %d folder(s) pasted at once -> they'
                          ' are processed one after the other'
                          ' (%d after this one)'
                          % (len(rep), len(rep) - 1))
                else:
                    dossier = rep
                if not DOSSIER_BAF:
                    cible = os.path.abspath(dossier)
                    if os.path.isdir(cible) and \
                            cible.lower().endswith(".d"):
                        cible = os.path.dirname(cible)
                    if os.path.isdir(cible) and \
                            trouver_dossiers_baf(cible):
                        globals()["DOSSIER_BAF"] = cible
                        print('Native mode: .d folder provided '
                              '(typed interactively)')
    verifier_entrees(dossier)

    # DEVIATION PREVIEW (version k): PREVIEW = True -> the folder is measured but the
    # bank is NEVER touched: all the outputs (MS MGF, UV
    # MGF, Excel, report, methods registry) go to a disposable
    # TEMPORARY folder; the master is READ (for the
    # comparison) but never rewritten; no backup, no history.
    _tmp_preview = None
    _reels_preview = {}
    if PREVIEW:
        # MULTI-FOLDER SESSION: the temporary folder is
        # SHARED by the whole interactive session (the MS/UV blocks
        # and the registry of EACH folder accumulate
        # there, ready for the SINGLE commit of the last
        # folder); it is recreated - and the real registry
        # re-copied into it - only on the FIRST folder.
        _nouv_temp = True
        if (decision_fin and _TMP_PREVIEW_SESSION
                and os.path.isdir(_TMP_PREVIEW_SESSION)):
            _tmp_preview = _TMP_PREVIEW_SESSION
            _nouv_temp = False
        else:
            _tmp_preview = tempfile.mkdtemp(
                prefix="banque_preview_")
            globals()['_TMP_PREVIEW_SESSION'] = _tmp_preview
        for _n in ("MGF_SORTIE", "UV_MGF", "SYNTHESE_XLSX",
                   "RAPPORT_MD", "METHODS_CSV"):
            _reels_preview[_n] = globals()[_n]
            globals()[_n] = os.path.join(
                _tmp_preview, os.path.basename(globals()[_n]))
        # DECISION AT THE END (): the temporary
        # registry is SEEDED with a copy of the real registry -
        # the " method already seen with other parameters " alerts
        # show up DURING the run - and at the commit it is copied
        # OVER the real one (real + this run's line, migrations
        # included).
        if (_nouv_temp and decision_fin
                and _reels_preview["METHODS_CSV"]
                and os.path.isfile(
                    _reels_preview["METHODS_CSV"])):
            try:
                shutil.copyfile(_reels_preview["METHODS_CSV"],
                                METHODS_CSV)
            except OSError:
                pass
        # print (not dire): the console buffer does not exist yet
        if decision_fin:
            print('  MEASUREMENT FIRST: the AMEND decision comes'
                  ' at the END of the run (nothing is written'
                  ' yet)')
        else:
            print('  PREVIEW MODE: nothing will be written to the'
                  ' bank — set PREVIEW = False to amend for real')

    if PREVIEW:
        decales, base_out = [], None
    else:
        decales = decorreler_sorties()
        base_out = assurer_sorties_inscripibles()

    ouvrir_journal()
    taire_console()
    print('Launching: %s' % dossier)
    print('Full processing details -> %s'
          % os.path.abspath(JOURNAL_TXT))
    if base_out:
        dire('  ! Script folder not writable -> outputs in:'
             " %s" % base_out)
    for d in decales:
        dire('  ! %s: original file open/locked (close it'
             ' before the run, e.g. Excel)' % d)
    if not PREVIEW:
        ver_av, n_av = sauver_historique(dossier, "backup", 'start')
        if ver_av:
            dire('  Backup before run: %d bank file(s) -> %s'
                 % (n_av, os.path.join(DOSSIER_HISTORIQUE, ver_av,
                                       'before')))

    mode_natif = bool(DOSSIER_BAF)
    dossiers_baf = {}
    if mode_natif:
        if not installer_pybaf2sql():
            dire('  ! pyBaf2Sql unavailable -> mzXML fallback')
            mode_natif = False
        else:
            dossiers_baf = trouver_dossiers_baf(DOSSIER_BAF)
            if not dossiers_baf:
                dire('  ! no .d with analysis.baf in %s'
                     ' -> mzXML fallback' % DOSSIER_BAF)
                mode_natif = False
            else:
                print('Native MS: %d .d folder(s) in %s'
                      % (len(dossiers_baf), DOSSIER_BAF))

    if not mode_natif and DOSSIER_DAD and MSCONVERT \
            and os.path.isfile(MSCONVERT):
        connus = {os.path.splitext(os.path.basename(f))[0].lower()
                  for f in glob.glob(os.path.join(dossier, "*.mzXML"))
                  + glob.glob(os.path.join(dossier, "*.mzxml"))
                  + glob.glob(os.path.join(dossier, "*.mzML"))
                  + glob.glob(os.path.join(dossier, "*.mzml"))}
        for dirpath, dirnames, _ in os.walk(DOSSIER_DAD):
            if os.path.relpath(dirpath, DOSSIER_DAD).count(os.sep) \
                    > DAD_PROFONDEUR:
                dirnames[:] = []
                continue
            if not dirpath.lower().endswith(".d"):
                continue
            if os.path.basename(dirpath)[:-2].lower() in connus:
                continue
            if not os.path.isfile(os.path.join(
                    dirpath, "analysis.baf")):
                continue
            print("  msconvert : %s -> mzXML"
                  % os.path.basename(dirpath))
            try:
                subprocess.call([MSCONVERT, dirpath, "--mzXML",
                                 "-o", dossier])
            except OSError as e:
                print('  ! msconvert unavailable: %s' % e)

    if mode_natif:
        fichiers = sorted(dossiers_baf.values())
        if not fichiers:
            sys.exit('No usable .d folder in: %s'
                     % DOSSIER_BAF)
        print('.d folders processed (native MS): %d' % len(fichiers))
    else:
        fichiers = sorted(glob.glob(os.path.join(dossier, "*.mzXML"))
                          + glob.glob(os.path.join(dossier, "*.mzxml"))
                          + glob.glob(os.path.join(dossier, "*.mzML"))
                          + glob.glob(os.path.join(dossier, "*.mzml")))
        if not fichiers:
            if DOSSIER_BAF:
                sys.exit('Cannot read .d files (pyBaf2Sql missing: '
                         'internet required at first launch to '
                         'install it) and no mzXML/mzML in: %s'
                         % dossier)
            sys.exit('No mzXML/mzML file found in: %s' % dossier)
        print('mzXML/mzML files detected: %d' % len(fichiers))
    fichiers_paraben = [f for f in fichiers
                        if est_fichier_paraben(f)]
    fichiers = [f for f in fichiers if f not in fichiers_paraben]
    if fichiers_paraben:
        print('  RI standards (%s) IN ADDITION to standards: %d'
              % (PARABEN_MOTIF, len(fichiers_paraben)))
    # MANUAL EXCLUSION: the files listed in
    # standards_bank_exclusions.txt (next to the script) are
    # SKIPPED: neither measured, nor counted, nor alerted - the renamed/excluded
    # file must NEVER show up in the run again.
    exclus_man = lire_exclusions_manuelles()
    if exclus_man:
        passes_exclus = [f for f in fichiers
                         if _fichier_exclu(f, exclus_man)]
        fichiers = [f for f in fichiers
                    if f not in passes_exclus]
        _EXCLUSIONS_RUN.extend(os.path.basename(f)
                               for f in passes_exclus)
        # entries with no match this run (typo, file
        # already moved...) -> journal, to avoid an exclusion
        # that silently does nothing
        pris = {os.path.basename(f).lower() for f in fichiers}
        for f in passes_exclus:
            base = os.path.basename(f).lower()
            pris.add(base)
            pris.add(os.path.splitext(base)[0])
        manquants = exclus_man - pris
        if passes_exclus:
            dire('  ! %d file(s) EXCLUDED manually (%s): %s'
                 % (len(passes_exclus),
                    os.path.basename(FICHIER_EXCLUSIONS),
                    ', '.join(os.path.basename(f)
                              for f in passes_exclus)))
        for nom_manquant in sorted(manquants):
            dire('  ! exclusion entry matched NO file this run: %s'
                 % nom_manquant)
    master_existant = os.path.exists(MASTER_CSV)
    if master_existant:
        master = traduire_entetes(lire_csv(MASTER_CSV))
        if not master:
            # "header only" master (1st fast run: e.g. folder A of the
            # 26/10 - " Molecule_CAS_... " names not recognised on the 1st
            # run) -> REGENERATE from the file names instead
            # of staying stuck at 0 MS target
            dire('  ! existing master EMPTY (header only, failed '
                 'first run?) -> regenerated from the file names')
            master = generer_master_initial(fichiers)
            master_existant = False
    elif os.path.exists(LEGACY_MASTER):
        master = traduire_entetes(lire_csv(LEGACY_MASTER))
        master_existant = True
        dire('Legacy master %s (French version) read; headers '
             'converted to English.'
             % os.path.basename(LEGACY_MASTER))
    else:
        master = generer_master_initial(fichiers)
    # NEW COMPOUNDS OF THE FOLDER (): a standard of the
    # folder absent from the bank is ADDED to the master (one
    # row per polarity) instead of being ignored - its identity is completed
    # by the web cascade right after, then the compound is measured
    # like the others (before, a folder of new
    # standards measured NOTHING).
    master, n_ajoutes = ajouter_composes_dossier(master, fichiers)
    if n_ajoutes:
        dire('  ! New compound(s) added to the master from the file'
             ' names: %d — identity via the web sources, measured'
             ' this run' % n_ajoutes)
    # ANALYSES ALREADY PROCESSED (:
    # if SAUTER_ANALYSES_BANQUE, a file whose
    # (CAS, analysis number) pair is already in the master is SKIPPED
    # (not re-measured - its rows and spectra stay)
    analyses_banque = set()
    for row in master:
        cas_b = (row.get(COL["cas"]) or "").strip()
        fb = (row.get(COL["raw_file"]) or "").strip()
        ana_b = parse_nom_fichier(fb)["analyse"] if fb else ""
        if cas_b and ana_b:
            analyses_banque.add((cas_b, ana_b))
    if PREVIEW and analyses_banque:
        # in PREVIEW everything is re-measured: the comparison needs
        # THIS folder's measurements, not the old rows
        analyses_banque = set()
    # PREVIEW: RT averages / mass error of the bank
    # BEFORE the run, per compound - shown at the end (PREVIEW mode)
    # to decide whether to amend
    banque_avant = {}
    for row in master:
        cas_p = (row.get(COL["cas"]) or "").strip()             or (row.get(COL["feature_id"]) or "").strip()
        if not cas_p:
            continue
        try:
            rt_p = float((row.get(COL["tr_min"]) or "")
                         .replace(",", "."))
        except ValueError:
            rt_p = None
        try:
            ppm_p = abs(float((row.get(COL["error_ppm"]) or "")
                              .replace(",", ".")))
        except ValueError:
            ppm_p = None
        if rt_p is None and ppm_p is None:
            continue
        e_p = banque_avant.setdefault(cas_p, {"rt": [], "ppm": []})
        if rt_p is not None:
            e_p["rt"].append(rt_p)
        if ppm_p is not None:
            e_p["ppm"].append(ppm_p)
    n_passes = 0
    dire(entete_console(mode_natif, dossier, fichiers, fichiers_paraben,
                        master, master_existant))
    master, n_ident = completer_master_pubchem(master, fichiers)
    # provenance commerciale (standards_provenance.csv) :
    # filled AFTER the identity (it calls no web source)
    _prov = charger_provenance()
    master, _n_prov = completer_master_provenance(master, _prov)
    if n_ident:
        dire('Identity completed via PubChem/ChEBI/LIPID MAPS/Wikidata: %d molecule(s)'
             % n_ident)
    ri_table = {}
    if fichiers_paraben and os.path.exists(RI_CSV):
        ri_table = charger_ri_table(RI_CSV)
    if not fichiers_paraben:
        dire("WARNING: no RI standard ('parabens' file) in"
             ' the folder -> RI not calculated.')
        if os.path.exists(RI_CSV):
            dire('  ri_calibrations.csv present but IGNORED without'
                 " 'parabens' file in the folder: RI is"
                 ' added ONLY if the run carries its own standards.')

    ancrages = {}
    if fichiers_paraben:
        table_pb, _div = extraire_parabens(fichiers_paraben, ri_table,
                                           avancement=progression)
        for cle, entrees in table_pb.items():
            ri_table.setdefault(cle, []).extend(entrees)
            ri_table[cle].sort()
            ancrages[cle] = entrees
        for (seq, pol), entrees in sorted(ancrages.items()):
            print("Ancrages RI %s/%s : %s" % (seq, pol,
                  ", ".join("RI=%d @ %.3f min" % (ri, t)
                            for t, ri in entrees)))

    cibles = []
    n_migrations_adduits = 0
    for row in master:
        # LIB_ rows (reference identities added by earlier
        # enriched versions): NEVER searched
        # in the data files.
        if (row.get(COL["feature_id"]) or "").startswith("LIB_"):
            continue
        pol_row = (row.get(COL['polarity']) or "POS") \
            .strip().upper()
        adduits = adduits_pol(pol_row)
        portee = ";".join(adduits)
        if (row.get(COL['adduct']) or "").strip() != portee:
            if not (row.get(COL['raw_file']) or "").strip():
                if (row.get(COL['adduct']) or "").strip():
                    n_migrations_adduits += 1
                row[COL['adduct']] = portee
        masse_txt = (row.get(COL['mass']) or "0").replace(",", ".")
        try:
            masse_m = float(masse_txt)
        except ValueError:
            print('  ! invalid exact_mass (%r) for %s -> ignored'
                  % (masse_txt, row.get(COL["feature_id"])))
            continue
        if masse_m <= 0:
            continue
        for add in adduits:
            if add not in ADDUITS:
                print('  ! unknown adduct in the script: %s' % add)
                continue
            cibles.append({
                "cle": "%s|%s" % (row[COL["feature_id"]], add),
                "feature_id": row[COL["feature_id"]],
                'name': row.get(COL['name'], ""),
                "inchikey": row.get(COL["inchikey"], ""),
                "smiles": row.get(COL["smiles"], ""),
                "cas": (row.get(COL["cas"]) or "").strip(),
                'adduct': add,
                'polarity': (row.get(COL['polarity']) or "POS")
                            .strip().upper(),
                "masse_m": masse_m,
                "mz_theo": masse_theorique(masse_m, add),
                "row": row,
            })

    if n_migrations_adduits:
        print('  ! 68e adduct scope: %d compound line(s) migrated '
              'to the FULL supported adduct list of their '
              'polarity — every supported adduct is now scanned, '
              'and only the adducts that REALLY exist (intensity-'
              'ranked, co-eluting, above the noise threshold) '
              'enter the bank and the master'
              % n_migrations_adduits)

    if os.path.exists(LEGACY_MS_MGF):
        try:
            os.remove(LEGACY_MS_MGF)
            print('  (old MS MGF removed: %s - MS output '
                  'is now %s)'
                  % (LEGACY_MS_MGF,
                     os.path.basename(MGF_SORTIE)))
        except OSError:
            pass
    if os.path.exists(MGF_SORTIE):
        # AMENDMENT (27/10/2026): the MS MGF is NO LONGER ERASED -
        # it is INCREMENTED (re-measured analyses replace
        # their blocks at the end of the run via fusionner_ms_mgf, the
        # other folders' spectra are kept); only the
        # " locked file " guard is kept (Excel)
        try:
            with open(MGF_SORTIE, "a", encoding="utf-8"):
                pass
        except OSError as e:
            sys.exit('Cannot overwrite %s (file open in '
                     "Excel ?) : %s" % (MGF_SORTIE, e))
    lignes_master = []
    rapports = []
    derives = {}
    uv_cube_pts = {}
    uv_chrom_pts = {}
    uv_cube_diag = {}   # DAD diagnostic of the cube spectra
    refs_cal = generer_masses_reference()
    dire('MS targets  : %d (theoretical m/z per adduct × polarity)'
         % len(cibles))

    n_runs = len(fichiers)
    methode_dossier = ("", "none")
    fpre_methode = None
    for fpre in fichiers:
        if est_fichier_test(fpre):
            continue
        mpre, epre = lire_methode(fpre)
        if mpre or epre != "none":
            methode_dossier = (mpre, epre)
            fpre_methode = fpre
            break
    # FACTUAL REGISTRY of LC methods: .m folder name + column temperature
    # -> standards_bank_methods.csv; a method name reused
    # with different parameters is FLAGGED (method
    # overwritten on the instrument -> the RTs would move without warning)
    nom_methode_run, temperature_run = "", ""
    colonne_run, flux_run = "", ""
    methode_manuelle_run = False
    gradient_run, nom_chromato_run = "", ""
    if fpre_methode:
        (nom_methode_run, temperature_run, colonne_run, flux_run,
         methode_manuelle_run, gradient_run,
         nom_chromato_run) = fiche_methode(fpre_methode)
        if methode_manuelle_run:
            dire('  manual LC parameters used (the .m does not '
                 'contain them): constants at the top of the '
                 'script -> registry + report')
    if (methode_dossier[0] and temperature_run
            and "column temp" not in methode_dossier[0].lower()):
        methode_dossier = (methode_dossier[0]
                           + " ; column temp %s" % temperature_run,
                           methode_dossier[1])
    # the acquisition dates stay IN THE REPORT
    # (" Acquisition date(s): ") - and since 2026-12-03b the TRUE
    # injection date (SampleInfo.xml of the native .d) also goes
    # to the acquisition_date column of the methods registry
    dates_acq_run = dates_acquisition_fichiers(fichiers)
    dates_acq_registre = dates_acquisition_registre(fichiers)
    # [2026-12-03b] no .m folder found: the LC method name of
    # SampleInfo.xml still feeds the registry line
    if (not nom_chromato_run and not methode_dossier[0]
            and not temperature_run):
        for fsi in fichiers:
            if est_fichier_test(fsi):
                continue
            _d_si, lc_si, _ms_si = lire_sample_info_d(fsi)
            if lc_si:
                nom_chromato_run = lc_si
                break
    gradient_run = gradient_run or GRADIENT_LC_MANUEL
    alertes_methode = enregistrer_methode(
        dossier, methode_dossier[0], methode_dossier[1],
        nom_methode_run, temperature_run, colonne_run, flux_run,
        gradient_run, nom_chromato_run,
        date_acq=dates_acq_registre)
    date_registre = date_registre_dossier(dossier)
    if date_registre:
        dates_acq_run = "%s-%s-%s" % (date_registre[8:10],
                                      date_registre[5:7],
                                      date_registre[:4])
    methode_run = (methode_dossier[0], methode_dossier[1],
                   nom_methode_run, temperature_run,
                   colonne_run, flux_run, dates_acq_run,
                   gradient_run, nom_chromato_run)
    for al in alertes_methode:
        dire('  ! METHOD REGISTRY: %s' % al)
    for row in master:
        if (row.get(COL['chromato']) or "").strip():
            continue
        code_cm = _code_famille_connue(
            (row.get(COL['method']) or "").strip())
        if code_cm:
            row[COL['chromato']] = code_cm
    for k, fpath in enumerate(fichiers, 1):
        try:
            info = parse_nom_fichier(fpath)
            print("RUN %d/%d : %s" % (k, n_runs, os.path.basename(fpath)))
            nom_court = os.path.basename(fpath)
            prefixe = "RUN %d/%d : %s — " % (k, n_runs, nom_court)
            _set_fichier_courant(fpath)
            cas_fichier = (info.get("cas") or "").strip()
            suffixe_inj = (info.get("suffixe_injection") or "").strip()
            melange_fichier = (info.get("melange") or "").strip().upper()
            cas_melange = []
            if not cas_fichier and melange_fichier:
                cas_melange = table_melanges(
                    os.path.dirname(os.path.abspath(fpath))).get(
                        melange_fichier, [])
                if cas_melange:
                    print("  mixture %s: %d compound(s) expected: %s"
                          % (melange_fichier, len(cas_melange),
                             ", ".join(cas_melange)))
                else:
                    print("  mixture %s NOT FOUND in %s: no standard"
                          " searched" % (melange_fichier, MELANGES_CSV))
            if cas_fichier and suffixe_inj:
                print("  injection suffix '-%s' after CAS %s: "
                      'IGNORED (expected compound is %s)'
                      % (suffixe_inj, cas_fichier, cas_fichier))
            if (SAUTER_ANALYSES_BANQUE and cas_fichier
                    and (cas_fichier, info.get("analyse") or "")
                    in analyses_banque):
                n_passes += 1
                print("  analysis %s (%s) ALREADY IN THE BANK: "
                      "skipped (set SAUTER_ANALYSES_BANQUE = False "
                      "to re-measure)"
                      % (info.get("analyse") or "", cas_fichier))
                dire('  ! %s: analysis already in the bank -> '
                     'SKIPPED (not re-measured)'
                     % os.path.basename(fpath))
                continue
            if (SAUTER_ANALYSES_BANQUE and cas_melange
                    and all((c, info.get("analyse") or "")
                            in analyses_banque for c in cas_melange)):
                n_passes += 1
                print("  analysis %s (mixture %s, %d compound(s)) "
                      "ALREADY IN THE BANK: skipped"
                      % (info.get("analyse") or "", melange_fichier,
                         len(cas_melange)))
                continue
            date_acq, src_date = reprise_stockage(
                fpath, date_acquisition_fichier, fpath)
            if date_registre:
                date_acq, src_date = date_registre, "registry"
            dire('  acquisition date: %s (%s)' % (date_acq, src_date))
            if est_fichier_test(fpath):
                methode_txt, etat_meth = reprise_stockage(
                    fpath, lire_methode, fpath, False)
            else:
                methode_txt, etat_meth = methode_dossier
            if methode_txt:
                dire('  method: %s' % methode_txt)
            elif etat_meth == "none":
                if est_fichier_test(fpath):
                    dire("  method: NO method folder ('test' file"
                         ': folder method NOT inherited)')
                else:
                    dire('  method: NO method folder (acquisition .m'
                         ' folder missing)')
            else:
                dire('  method: hystar.method found but parameters'
                     ' not recognized (column / flow / gradient)')
            if not cas_fichier and not cas_melange:
                # FILE WITHOUT a CAS in the name (MeOH blank...): NOTHING was
                # injected under a standard name -> we search for
                # NO component (the solvent-front contaminations of
                # the blank must never enter the bank);
                # a real mixture must carry a CAS to be analysed
                print('  no CAS in the file name: no standard searched'
                      ' (blank or unnamed mixture?)')
                dire('  ! no CAS in the file name of %s -> NO standard'
                     ' searched (blank or unnamed mixture?)'
                     % nom_court)
                continue
            # COMPOUND ABSENT FROM THE BANK + NAME
            # WITHOUT POS/NEG (real run 210411: " 121-32-4_MS2_10e_
            # BA5_01_17052.d " - valid CAS, NO polarity):
            # the polarity is DETECTED from the REAL SCANS (the
            # measurement never uses the name's polarity anyway),
            # the bank row is created, the identity completed
            # by the web cascade, and the compound is measured this run
            # like the others. One try per CAS (the detection
            # does not repeat on the compound's other files).
            if (cas_fichier
                    and not (info.get("polarity") or "").strip()
                    and cas_fichier not in _CAS_DETECTES_RUN
                    and not any((c.get("cas") or "").strip()
                                == cas_fichier
                                for c in cibles)):
                _CAS_DETECTES_RUN.append(cas_fichier)
                pols_48 = reprise_stockage(
                    fpath, detecter_polarites, fpath)
                if pols_48:
                    n_avant_48 = len(master)
                    master, _n_48 = ajouter_composes_dossier(
                        master, [fpath], {fpath: sorted(pols_48)})
                    nouvelles_48 = master[n_avant_48:]
                    if nouvelles_48:
                        master, _n_ident_48 = completer_master_pubchem(
                            master, fichiers)
                        # provenance of the compounds added
                        # during the run (48th rescan)
                        master, _ = completer_master_provenance(
                            master, _prov)
                        for row_48 in nouvelles_48:
                            cibles.extend(_cibles_de_ligne(row_48))
                        dire('  ! %s: CAS %s NOT in the bank and no '
                             'POS/NEG in the name -> polarity '
                             'DETECTED from the MS scans (%s): '
                             'compound ADDED automatically (identity '
                             'via the web sources, measured this run)'
                             % (nom_court, cas_fichier,
                                "/".join(sorted(pols_48))))
                else:
                    dire('  ! %s: no POS/NEG in the name and NO MS '
                         'scan readable -> no standard searched'
                         % nom_court)
            cibles_fichier = cibles
            if cas_fichier or cas_melange:
                ensemble_cas = ({cas_fichier} if cas_fichier
                                else set(cas_melange))
                brut_24 = [c for c in cibles
                           if (c.get("cas") or "").strip() in ensemble_cas]
                # DEDUPLICATION BY (polarity, adduct): the master
                # may hold the identity row AND the old
                # MEASURED rows of the same compound (the CAS filter
                # above took them all) -> one adduct was
                # measured and reported 2 to 8 times PER FILE, and the
                # old rows of OTHER analyses were consumed
                # (lost) at write time; per-pair choice rule:
                # (1) row WITHOUT raw_file (identity: it becomes the
                # measured row, historical behaviour), (2) row of
                # the SAME analysis as the current file (replaced by
                # its own re-measurement), (3) else COPY of the first
                # row (no original row consumed: the measurements
                # of other analyses or folders STAY in the bank)
                ana_24 = info.get("analyse") or ""
                groupes_24 = {}
                for c in brut_24:
                    groupes_24.setdefault(((c.get("cas") or "").strip(),
                                           c["polarity"], c["adduct"]),
                                          []).append(c)
                cibles_fichier = []
                for couple_24, cs_24 in groupes_24.items():
                    choix_24 = None
                    for c in cs_24:
                        if not (c["row"].get(COL["raw_file"]) or "").strip():
                            choix_24 = c
                            break
                    if choix_24 is None:
                        for c in cs_24:
                            rf_24 = (c["row"].get(COL["raw_file"])
                                     or "").strip()
                            if (rf_24 and parse_nom_fichier(rf_24)
                                    ["analyse"] == ana_24):
                                choix_24 = c
                                break
                    if choix_24 is None:
                        choix_24 = dict(cs_24[0])
                        choix_24["row"] = dict(cs_24[0]["row"])
                    cibles_fichier.append(choix_24)
                if len(cibles_fichier) < len(brut_24):
                    dire('  ! %s : %d duplicate target(s) of the bank '
                         'DEDUPLICATED (%d kept, one per polarity+adduct) '
                         '— old measurements of OTHER analyses kept'
                         % (nom_court, len(brut_24) - len(cibles_fichier),
                            len(cibles_fichier)))
                if cibles_fichier:
                    if cas_fichier:
                        print('  expected compound (CAS from name): %s -> %d target(s)'
                              % (cas_fichier, len(cibles_fichier)))
                    else:
                        print('  mixture %s -> %d target(s)'
                              % (melange_fichier, len(cibles_fichier)))
                    if cas_fichier and len(brut_24) < len(cibles):
                        print('  %d target(s) of OTHER compounds IGNORED'
                              ' (impurities of this file, not the standard'
                              ' injected)'
                              % (len(cibles) - len(brut_24)))
                    if (not cas_fichier and cas_melange
                            and len(brut_24) < len(cibles)):
                        # mixture file: the compounds detected
                        # OUTSIDE the mixture are ignored impurities
                        print('  %d target(s) of OTHER compounds IGNORED'
                              ' (impurities of this file, not in'
                              ' mixture %s)'
                              % (len(cibles) - len(brut_24),
                                 melange_fichier))
                else:
                    dire('  ! %s: NO measurable target in %s'
                         ' (compound(s) not in the bank or no identity'
                         ' found on the web sources?) -> not measured'
                         % (cas_fichier or melange_fichier, nom_court))
            progression(prefixe + "chromatogrammes UV/DAD...")
            traces_uv, offset_uv, cube = reprise_stockage(
                fpath, charger_uv_fichier, fpath)
            dossier_offset = os.path.dirname(
                os.path.abspath(fpath))
            if dossier_offset != _DOSSIER_OFFSET_MESURE:
                if (_DOSSIER_OFFSET_MESURE is not None
                        and _OFFSET_UV_TENTE
                        and _OFFSET_UV_MESURE is None):
                    print('  UV->MS offset NOT measurable in folder '
                          '%s -> default %.1f s kept'
                          % (os.path.basename(_DOSSIER_OFFSET_MESURE)
                             or _DOSSIER_OFFSET_MESURE,
                             UV_OFFSET_SEC))
                _DOSSIER_OFFSET_MESURE = dossier_offset
                _OFFSET_UV_MESURE = None
                _OFFSET_UV_TENTE = False
            if (_OFFSET_UV_MESURE is not None
                    and abs(offset_uv - UV_OFFSET_SEC) < 1e-9):
                offset_uv = _OFFSET_UV_MESURE
            if not traces_uv:
                base_uv = os.path.splitext(os.path.basename(fpath))[0]
                dire('  ! NO UV chromatogram for %s' % nom_court)
                dire('    -> COMPLETE MS reading (RT will be taken from the'
                     " XIC)")
                dire('    expected UV: UV/chrom/%s_%snm.txt'
                     % (base_uv, UV_CHROM_LAMBDA or DAD_LAMBDAS[0]))
                dire('    or the DAD cube of the .d (mzXML files have no UV)')
                dire('    or the HyStar UV file inside the .d (same name:'
                     ' .unt / .txt / .u2)')
            else:
                print("  chromatogrammes UV : %d trace(s), offset %.1f s"
                      % (len(traces_uv), offset_uv))
            fenetre_ms = None
            t_uv_maj = None
            lam_uv = None
            pics_uv_det = []
            pic_systeme_uv = False
            if traces_uv:
                lam_ref = trace_reference_uv(traces_uv)
                maj = None
                if lam_ref is not None:
                    maj = sommet_uv(traces_uv[lam_ref], None, offset_uv)
                    if maj:
                        lam_uv = lam_ref
                if maj is None:
                    maj = meilleur_sommet_uv(traces_uv, None, offset_uv)
                if maj:
                    t_uv, _h, _serie = maj
                    t_uv_maj = t_uv
                    # UV-FIRST: the MS reading targets ALL detected
                    # UV peaks (not only the major one) - a
                    # minor standard must not escape
                    zone_reeq = zone_reequilibrage(methode_txt)
                    pics_uv_det = pics_uv_chrom(
                        traces_uv, offset_uv, zone_reeq)
                    cause_maj = pic_uv_systeme(t_uv_maj, zone_reeq)
                    if cause_maj:
                        pic_systeme_uv = True
                        print('  ! major UV peak at %.3f min = SYSTEM '
                              'PEAK (%s, UV-only artifact: no compound'
                              ' elutes there) -> ignored'
                              % (t_uv_maj, cause_maj))
                        dire('  ! %s : pic UV majeur à %.3f min = pic '
                             'SYSTÈME (%s) — rien n\'élue là -> ignoré'
                             % (nom_court, t_uv_maj, cause_maj))
                    if cause_maj or any(
                            pic_uv_systeme(t_p, zone_reeq)
                            for t_p, _h_p in pics_uv_det):
                        n_pics_avant = len(pics_uv_det)
                        pics_uv_det = [
                            (t_p, h_p) for t_p, h_p in pics_uv_det
                            if not pic_uv_systeme(t_p, zone_reeq)]
                        if len(pics_uv_det) < n_pics_avant:
                            print('  %d system UV peak(s) dropped from '
                                  'the detection list (%d genuine UV '
                                  'peak(s) kept)'
                                  % (n_pics_avant - len(pics_uv_det),
                                     len(pics_uv_det)))
                    if pic_systeme_uv and pics_uv_det:
                        t_uv_maj = max(pics_uv_det,
                                       key=lambda p: p[1])[0]
                        print('  genuine UV peak retained as the anchor'
                              ' at %.3f min (the system peak is NOT'
                              ' the anchor)' % t_uv_maj)
                    elif pic_systeme_uv:
                        t_uv_maj = None
                        print('  NO genuine UV peak -> COMPLETE MS '
                              'reading (RT will be taken from the XIC)')
                        dire('    -> lecture MS COMPLÈTE pour %s : '
                             'aucun pic UV réel (front / wash), RT pris'
                             ' sur le XIC' % nom_court)
                    if t_uv_maj is not None:
                        fenetres_pics = [
                            (t_p - FENETRE_MS_MIN, t_p + FENETRE_MS_MIN)
                            for t_p, _h_p in pics_uv_det]
                        if pics_uv_det and all(
                                abs(t_p - t_uv_maj) > 1e-9
                                for t_p, _h_p in pics_uv_det):
                            fenetres_pics.append(
                                (t_uv_maj - FENETRE_MS_MIN,
                                 t_uv_maj + FENETRE_MS_MIN))
                        fenetre_ms = (fenetres_pics
                                      or [(t_uv_maj - FENETRE_MS_MIN,
                                           t_uv_maj + FENETRE_MS_MIN)])
                        fenetre_ms.append(
                            (CALIBRANT_RT_DEBUT, CALIBRANT_RT_FIN))
                        if len(pics_uv_det) > 1:
                            print('  UV-first detection: %d UV peak(s) -> '
                                  'targeted MS reading on EACH peak'
                                  ' (± %.2f min)'
                                  % (len(pics_uv_det), FENETRE_MS_MIN))
                        print('  UV peak of the major compound at'
                              ' %.3f min (chrom %s)'
                              ' -> targeted MS reading (± %.2f min,'
                              ' calibrant included)'
                              % (t_uv_maj,
                                 ("%.0f nm" % lam_uv) if lam_uv is not None
                                 else 'sum of traces', FENETRE_MS_MIN))
            progression(prefixe + 'preparing the file'
                        ' (MS cache on 1st run, ~10-20 s)...')
            res, n_ms2, pics_c = reprise_stockage(
                fpath, analyser_source,
                fpath, cibles_fichier, fenetre=fenetre_ms, t_ref_uv=t_uv_maj,
                pics_uv=pics_uv_det,
                avancement=lambda i, tot, p=prefixe: progression(
                    p + 'reading spectra ' + barre(i, tot)))
            if (traces_uv and t_uv_maj is not None
                    and not pic_systeme_uv
                    and _OFFSET_UV_MESURE is None and cibles_fichier
                    and abs(offset_uv - UV_OFFSET_SEC) < 1e-9):
                _OFFSET_UV_TENTE = True
                cible_maj = None
                for c in cibles_fichier:
                    r_c = res[c["cle"]]
                    if "tr_min" in r_c and (
                            cible_maj is None
                            or r_c["intensite"] > res[
                                cible_maj["cle"]]["intensite"]):
                        cible_maj = c
                if cible_maj is not None:
                    delta_s = (
                        res[cible_maj["cle"]]["tr_min"]
                        - t_uv_maj + offset_uv / 60.0) * 60.0
                    if abs(delta_s) <= OFFSET_UV_MAX_S:
                        offset_avant = offset_uv
                        _OFFSET_UV_MESURE = round(delta_s, 1)
                        print('  UV->MS offset measured on %s: '
                              '%.1f s (major UV peak <-> major XIC) '
                              '-> used for this file and the rest of '
                              'the folder'
                              % (nom_court, _OFFSET_UV_MESURE))
                        decal_s = _OFFSET_UV_MESURE - offset_avant
                        if abs(decal_s) > 0.05:
                            t_uv_maj += decal_s / 60.0
                            pics_uv_det = [
                                (t + decal_s / 60.0, h)
                                for t, h in pics_uv_det]
                            offset_uv = _OFFSET_UV_MESURE
                            print('  %s RE-ANCHORED with the measured '
                                  'offset (%.1f s -> %.1f s)'
                                  % (nom_court, offset_avant,
                                     _OFFSET_UV_MESURE))
            sp_chrom = None
            if traces_uv and t_uv_maj is not None:
                sp_chrom = spectre_uv_chrom(traces_uv, t_uv_maj, offset_uv)
                if sp_chrom:
                    print('  UV spectrum rebuilt at the major peak: %d '
                          'wavelength(s) (intensities of each trace '
                          'at the peak RT)' % len(sp_chrom))
            sys_uv_seul = bool(traces_uv and pic_systeme_uv
                               and t_uv_maj is None)
            rescan = False
            # the message only concerns the files where a
            # standard was REALLY searched - before this fix it also
            # showed for a mere compound absent from the
            # bank (empty file targets) and suggested a
            # UV-window problem.
            if (fenetre_ms and cibles_fichier
                    and not any(res[c["cle"]]["xic"]
                                 for c in cibles_fichier)):
                if RESCAN_COMPLET:
                    print('  ! no standard in ANY UV window of %s -> '
                          'COMPLETE MS re-reading (the compound may '
                          'elute OUTSIDE the detected UV windows)'
                          % nom_court)
                    dire('  ! %s : aucun standard dans les fenêtres '
                         'UV -> RELECTURE MS COMPLÈTE (le composé peut'
                         ' éluer HORS des fenêtres UV détectées)'
                         % nom_court)
                    res, n_ms2, pics_c = reprise_stockage(
                        fpath, analyser_source,
                        fpath, cibles_fichier, fenetre=None,
                        t_ref_uv=None, pics_uv=None,
                        avancement=lambda i, tot, p=prefixe: progression(
                            p + 're-reading spectra ' + barre(i, tot)))
                    rescan = True
                else:
                    dire('  ! no standard in the UV window of %s: NO'
                         " rescan" % nom_court)
                    dire('    window ± %.2f min around %.3f min — check'
                         " l'offset UV (%.1f s)"
                         % (FENETRE_MS_MIN, t_uv_maj, offset_uv))
                    dire('    or the major peak / the expected standard')
                    print('  ! no standard in the UV window -> NO'
                          ' rescan (the major UV peak is the reference)')
            derives[os.path.basename(fpath)] = {
                pol: controler_derive(pics_c.get(pol, []), refs_cal[pol])
                for pol in ("POS", "NEG")}
            n_avant = len(lignes_master)
            # the cube DAD diagnostic is a property of the FILE
            # (one cube per .d/.u2): the message is emitted ONCE
            # per file, not once per target (before this fix:
            # repeated for EACH adduct, and worse for EACH row of the
            # same compound's master - console flooding,
            # observed 2 to 8 times per file)
            diag_cube_affiche = False
            for c in cibles_fichier:
                r = res[c["cle"]]
                if "tr_min" not in r:
                    continue
                # 2026-11-25c: line-level control - a (polarity,
                # adduct) line whose |error_ppm| exceeds the report
                # threshold is NOT written at all; the compound's
                # other adducts stay. S.G. decided to rebuild the
                # bank "perfect" from scratch: a 5-ppm-off m/z has
                # no place in it while the compound is identified
                # by its clean adducts.
                if 'error_ppm' in r and abs(r['error_ppm']) > \
                        seuil_ppm(r.get('measured_mz')):
                    LIGNES_EXCLUES_PPM.append(dict(
                        dossier=dossier, feature_id=c["feature_id"],
                        adduct=c['adduct'], polarity=c['polarity'],
                        measured_mz=r.get('measured_mz'),
                        error_ppm=r['error_ppm'], tr_min=r["tr_min"],
                        raw_file=os.path.basename(fpath),
                        seuil=seuil_ppm(r.get('measured_mz'))))
                    print('  EXCLUDED %s %s %s: mass error %.2f ppm >'
                          ' %.1f ppm (m/z %s, RT %.2f min) -> this'
                          ' adduct line is NOT written, the compound'
                          ' stays via its other adducts [2026-11-25c]'
                          % (c["feature_id"], c['polarity'], c['adduct'],
                             r['error_ppm'],
                             seuil_ppm(r.get('measured_mz')),
                             fmt(r.get('measured_mz')), r["tr_min"]))
                    continue
                seq = info.get("sequence", "")
                sat = xic_sature(r["xic"])
                RT_ms = r["tr_min"]
                if traces_uv and not rescan and t_uv_maj is not None:
                    t_uv_sel = pic_uv_cible(pics_uv_det, RT_ms, t_uv_maj)
                    tr_final, source = t_uv_sel, "UV"
                    ecart_s = (t_uv_sel - RT_ms) * 60.0
                    if t_uv_sel != t_uv_maj:
                        print('  ! XIC of %s at %.1f s from the major UV peak '
                              '(minor peak or MS noise?) -> RT of the CLOSEST '
                              'UV peak retained (%.3f min, UV-first detection)'
                              % (c["feature_id"],
                                 (t_uv_maj - RT_ms) * 60.0, t_uv_sel))
                    elif abs(ecart_s) > UV_FENETRE_ECART_MIN * 60:
                        print('  ! XIC of %s at %.1f s from the major UV peak '
                              '(minor peak or MS noise?) -> RT of the peak '
                              'major peak retained'
                              % (c["feature_id"], ecart_s))
                else:
                    tr_final, source, ecart_s = RT_ms, "MS", 0.0
                    if pic_systeme_uv:
                        print('  ! system UV peak ignored for %s -> RT'
                              ' taken from the MS XIC (no genuine UV'
                              ' peak)' % c["feature_id"])
                    elif traces_uv:
                        print('  ! misleading major UV peak (rescan) for'
                              ' %s -> RT taken from the MS XIC'
                              % c["feature_id"])
                    if sat:
                        print('  ! saturated XIC for %s but no chromatogram'
                              " UV -> RT MS peu fiable" % c["feature_id"])
                ri, cle_ri, ri_extrap = calculer_ri(tr_final, c['polarity'],
                                                    seq, ri_table)
                if cle_ri and cle_ri[0] and cle_ri[0] != seq:
                    print("  ! RI %s: no anchors for sequence '%s' "
                          "-> parabens anchors of '%s' used"
                          % (c["feature_id"], seq or "?", cle_ri[0]))
                if ri_extrap:
                    print('  ! RI %s EXTRAPOLATED: RT %.3f min %s the '
                          'standards range (indicative value)'
                          % (c["feature_id"], tr_final,
                             'before' if ri_extrap == 'before' else 'after'))
                # purity on CORRECTED traces: the channels of
                # the real 2018 DAD with inverted gain go down at
                # the peak apex; without the flip the purity
                # failed silently (empty cell, real catechin case)
                # whereas the spectrum, for its part, was
                # already corrected
                t_purete = tr_final - (offset_uv or 0.0) / 60.0
                traces_p, n_traces_inv = (
                    corriger_traces_uv(traces_uv, t_purete)
                    if traces_uv and not sys_uv_seul
                    else (traces_uv, 0))
                if n_traces_inv:
                    print('  ! UV purity: %d inverted λ trace(s) '
                          'sign-corrected (defective DAD channels, '
                          'same correction as the spectrum)'
                          % n_traces_inv)
                rsd = purete_uv(traces_p, t_purete) \
                    if traces_p and not sys_uv_seul else None
                pct_uv = purete_uv_pct(rsd)
                pts_uv = None
                if cube and traces_uv and not sys_uv_seul:
                    con_c, sid_c, lams_c = cube
                    lam_ref = max(traces_uv,
                                  key=lambda l: max(a for _, a in traces_uv[l]))
                    pts_uv = spectre_uv_dad(con_c, sid_c, lams_c,
                                            traces_uv[lam_ref], tr_final,
                                            offset_uv)
                    if pts_uv and globals().get("_DAD_ANCRAGE_DIAG"):
                        uv_cube_diag[(c["feature_id"],
                                      os.path.basename(fpath))] = dict(
            globals()["_DAD_ANCRAGE_DIAG"])
                if not pts_uv and UV_SRC_HYSTAR and traces_uv \
                        and not sys_uv_seul:
                    pts_uv = spectre_uv_cube_u2(
                        UV_SRC_HYSTAR, tr_final, offset_uv)
                    if pts_uv:
                        print('  UV spectrum from the .u2 DAD cube at '
                              '%.2f min: %d wavelength(s), %.0f-%.0f nm'
                              ' (full spectrum -> bank)'
                              % (tr_final, len(pts_uv), pts_uv[0][0],
                                 pts_uv[-1][0]))
                        diag = dict(_U2_SPECTRE_DIAG)
                        if diag.get("retournes") or diag.get("exclus"):
                            uv_cube_diag[(c["feature_id"],
                                          os.path.basename(fpath))] \
                                = diag
                            rt = diag.get("retournes") or (0.0, 0.0, 0)
                            ex = diag.get("exclus") or (0.0, 0.0, 0)
                            if not diag_cube_affiche:
                                diag_cube_affiche = True
                                dire('  ! %s : DAD cube défaillant — %d '
                                     'canaux RETOURNÉS %g-%g nm (gain '
                                     'inversé, signe corrigé) et %d '
                                     'INSTABLES %g-%g nm (interpolés : '
                                     'une bande réelle ne peut plus y '
                                     'être mesurée) ; lambda_max dans '
                                     'la zone retournée ±3 nm'
                                     % (nom_court, rt[2], rt[0],
                                        rt[1], ex[2], ex[0], ex[1]))
                                print('  ! DAD cube: %d inverted channel(s) '
                                      '%g-%g nm sign-corrected, %d unstable '
                                      '%g-%g nm interpolated'
                                      % (rt[2], rt[0], rt[1], ex[2], ex[0],
                                         ex[1]))
                if pts_uv:
                    # PER-RUN key (compound + file): each row of the
                    # the master keeps THE UV SPECTRUM of ITS OWN acquisition
                    # - the old per-component key let the LAST
                    # detection (e.g. a MeOH blank at 1.4 min) overwrite
                    # the spectrum of ALL the component's rows
                    uv_cube_pts[(c["feature_id"],
                                 os.path.basename(fpath))] = pts_uv
                else:
                    # cc2 (decision A): an acquisition WITHOUT a DAD
                    # cube stores NO UV spectrum at all - the chrom
                    # pseudo-spectrum (one value per trace, 10 nm
                    # grid: flat "218/220" defect of the lot) never
                    # enters the shared bank; the row keeps no
                    # lambda_max (note written in the per-row phase,
                    # the chrom traces still anchor the RT and purity)
                    pts_uv = None
                n_blocs = ecrire_mgf(MGF_SORTIE, c, r, COMPOSITE,
                                     analyse=info.get("analyse") or "")
                energies = sorted(e for e in r["energies"] if e >= 0)
                n_frag_max = max(
                    (len(lst[0]) for lst in r["energies"].values()),
                    default=0)
                top = top_fragments_precis(
                    [p for lst in r["energies"].values() for p in lst],
                    TOP_FRAGMENTS_MS2, precursor_mz=r.get('measured_mz'))
                row = dict(c["row"])
                row[COL['adduct']] = c['adduct']
                row[COL['measured_mz']] = fmt(r['measured_mz'])
                row[COL['error_ppm']] = "%.2f" % r['error_ppm']
                row[COL["tr_min"]] = "%.2f" % tr_final
                row[COL["RT_ms"]] = "%.2f" % RT_ms
                row[COL['RT_source']] = source
                row[COL["ms_sat"]] = 'yes' if sat else 'no'
                row[COL["purete"]] = ("%.1f" % pct_uv) \
                    if pct_uv is not None else ""
                if pct_uv is None and traces_uv:
                    # empty cell EXPLAINED (it was silent); the note goes
                    # to the master -> synthesis -> report CHECK
                    ajouter_note(row,
                                 "UV purity not computable (unusable "
                                 "UV traces at the compound RT: "
                                 "defective DAD zone / no peak)")
                row[COL["ri"]] = ("%.0f" % ri) if ri is not None else ""
                row[COL["ms2_energies"]] = ";".join(
                    etiquette_energie(e) for e in energies)
                row[COL["nb_frags"]] = str(n_frag_max)
                row[COL["top_frags"]] = ";".join(
                    "%s (%.1f)" % (fmt(m), pct) for m, _it, pct in top)
                row[COL['raw_file']] = os.path.basename(fpath)
                row[COL["date_acq"]] = date_acq
                row[COL['method']] = methode_txt
                row[COL['chromato']] = _CODE_METHODE_RUN
                row[COL['quality']] = note_qualite(r, energies)
                row[COL["confiance"]] = "1"
                note_sv = note_solvant(tr_final)
                if note_sv:
                    ajouter_note(row, note_sv)
                    dire('  ! %s : RT %.2f min = front de solvant '
                         'suspecté (injection ratée ? composé non '
                         'retenu ?) -> vérifier ce run'
                         % (c["feature_id"], tr_final))
                    print('  ! %s: RT %.2f min = SOLVENT FRONT suspected'
                          ' -> check this run (failed injection or '
                          'compound not retained)'
                          % (c["feature_id"], tr_final))
                if pic_systeme_uv:
                    ajouter_note(
                        row,
                        'major UV peak = system peak (UV-only: solvent'
                        ' front / gradient re-equilibration) ignored'
                        + (' - RT from the MS XIC' if sys_uv_seul
                           else ' - UV anchor re-elected on a genuine'
                                ' peak'))
                if ri_extrap:
                    ajouter_note(row, 'RI extrapolated (%s the standards '
                                 'range)' % ri_extrap)
                n_sus = fragments_defaut_suspects(top)
                if top and n_sus * 2 > len(top):
                    row[COL['quality']] = "C"
                    ajouter_note(row, 'MS2 suspects (%d/%d fragments with '
                                 'non-plausible mass defect)'
                                 % (n_sus, len(top)))
                    dire('  ! %s : %d/%d MS2 fragments with non-plausible '
                         'mass defect (weak-adduct noise?) '
                         '-> quality C'
                         % (c["feature_id"], n_sus, len(top)))
                if c['adduct'] in MS2_ADDUITS_EXCLUS:
                    if row[COL['quality']] == "C":
                        row[COL['quality']] = "B"
                    ajouter_note(row, 'MS2 skipped for %s '
                                 '(sodium adduct: low-quality '
                                 'spectra) — MS1 detection kept'
                                 % c['adduct'])
                if not energies and c['adduct'] not in \
                        MS2_ADDUITS_EXCLUS:
                    print('  ! %s: MS1 XIC at %.2f min but NO MS2 '
                          'spectrum (no fragmentation scan of this '
                          'precursor in the MS window) -> MS1-only '
                          'bank entry'
                          % (c["feature_id"], tr_final))
                    dire('  ! %s : MS1 mesuré à %.2f min mais MS2 '
                         'ABSENT (aucun scan de fragmentation du '
                         'précurseur dans la fenêtre MS : trigger '
                         'manqué / énergie ?) -> entrée MS1-seule '
                         'dans la banque'
                         % (c["feature_id"], tr_final))
                    ajouter_note(row,
                                 'MS2 absent (no MS2 scan of this '
                                 'precursor in the MS window) — '
                                 'MS1-only entry')
                lignes_master.append(row)
                rapports.append((c, r, ri, energies, n_ms2, n_blocs, row))
            par_mol = {}
            for row in lignes_master[n_avant:]:
                try:
                    t = float((row.get(COL["tr_min"]) or "0")
                              .replace(",", "."))
                except ValueError:
                    continue
                cle = (row.get(COL["feature_id"]), row.get(COL['polarity']))
                par_mol.setdefault(cle, []).append(
                    (row.get(COL['adduct']) or "?", t))
            for cle, trs in par_mol.items():
                if len(trs) < 2:
                    continue
                ecart = max(t for _, t in trs) - min(t for _, t in trs)
                if ecart > UV_FENETRE_ECART_MIN:
                    print('  ! inconsistent RTs for %s [%s]: %s ->'
                          ' at least one adduct caught noise'
                          ' (check these lines)'
                          % (cle[0], cle[1],
                             ", ".join('%s at %.3f min' % (a, t)
                                       for a, t in trs)))
            if cube:
                cube[0].close()
                cube = None
            effacer_progression()
            n_cibles = len(lignes_master) - n_avant
            fids_run = {row.get(COL["feature_id"])
                        for row in lignes_master[n_avant:]}
            # the file had targets but NONE was
            # measured: to diagnose (UV window, offset,
            # wrong peak) - reported in the REPORT, not the
            # streamlined console (CAS-less blanks and skipped analyses
            # excluded: they search for no standard).
            if cibles_fichier and not fids_run:
                _ZERO_STANDARDS_RUN.append(nom_court)
            # A ZERO IS NEVER AGAIN A BARE " 0
            # standard(s) " (feedback from the
            # 210411 run: " 0 standard(s) " suggested the
            # peak was not detected whereas the only cause
            # was the compound's absence from the master): the
            # RUN line DISTINGUISHES the causes of a zero -
            #   targets searched, nothing found -> " 0 standard
            #   DETECTED: ... target(s) searched, none found "
            #   (a real detection/UV-window problem);
            #   compound not in the bank -> " CAS ... not in
            #   the bank, standard not searched ";
            #   without a CAS -> the file was skipped earlier (no
            #   RUN line, message " no CAS in the file name ").
            if fids_run:
                if len(fids_run) > 1 or len(fids_run) == n_cibles:
                    txt = 'RUN %d/%d: %s — %d standard(s)' % (
                        k, n_runs, nom_court, len(fids_run))
                else:
                    txt = ('RUN %d/%d: %s — %d standard(s), '
                           '%d adduct(s)'
                           % (k, n_runs, nom_court,
                              len(fids_run), n_cibles))
            elif cibles_fichier:
                txt = ('RUN %d/%d: %s — 0 standard DETECTED: '
                       '%d target(s) searched, none found — '
                       'see the report'
                       % (k, n_runs, nom_court,
                          len(cibles_fichier)))
            else:
                txt = ('RUN %d/%d: %s — CAS %s not in the '
                       'bank, standard not searched'
                       % (k, n_runs, nom_court, cas_fichier))
            # the file name (COMPLETE analysis
            # number, a full-run requirement) stays WHOLE: it is the
            # BAR that shrinks, never the text that gets cut.
            dire(barre_adaptee(k, n_runs, txt) + ' ' + txt)
        except StockageInjoignable:
            effacer_progression()
            dire('  ! %s: data storage UNREACHABLE for too long '
                 '(%s) -> file SKIPPED, the run CONTINUES with '
                 'the next file (re-run the folder later to '
                 'measure it)'
                 % (nom_court,
                    formater_duree(REPRISE_STOCKAGE_MAX_S)))
            _STOCKAGE_PASSES_RUN.append(nom_court)
            continue

    if _OFFSET_UV_TENTE and _OFFSET_UV_MESURE is None:
        print('  UV->MS offset NOT measurable in folder %s -> '
              'default %.1f s kept'
              % (os.path.basename(_DOSSIER_OFFSET_MESURE or '')
                 or _DOSSIER_OFFSET_MESURE or '.', UV_OFFSET_SEC))
    # FINAL AMENDMENT DECISION (the DRAFT report is
    # generated BEFORE the amendment question): the measurement is
    # DONE, the display becomes full again, the global RT view
    # shows - the DRAFT REPORT is generated and
    # the question comes at the VERY END (end-of-run
    # branch below): the user reads the report BEFORE
    # answering. Non-interactive -> never asked.
    if decision_fin:
        # FOLDERS STILL QUEUED: THIS folder is
        # DEFERRED - no summary, no question (the streamlined
        # console stays as is, the measurement chains to the
        # next folder); the LAST folder (empty queue)
        # gathers the measurements of the WHOLE session for ONE
        # SINGLE amendment question (the WHOLE of the
        # data).
        if _DOSSIERS_A_TRAITER:
            globals()['_SESSION_MULTIDOSSIERS'] = True
        else:
            if _SESSION_MULTIDOSSIERS:
                # merge of the SESSION (previous folders)
                # into lignes_master - NOT into master: the
                # session rows are already cooked (UV, notes,
                # formats) and must enter as they are
                # in the final lines; rapports/derives/
                # files/counters follow for the RT summary
                # and the final report that will cover
                # the WHOLE of the folders.
                lignes_master.extend(_SESSION_MESURES)
                rapports.extend(_SESSION_RAPPORTS)
                derives.update(_SESSION_DERIVES)
                fichiers.extend(_SESSION_FICHIERS)
                n_runs = len(fichiers)
                n_passes += _SESSION_N_PASSES
                alertes_methode.extend(
                    _SESSION_ALERTES_METHODE)
                # the IDENTITY rows of the master re-read at
                # the last folder (the real file has not
                # changed during the session) have ALREADY been
                # consumed by the measurements of the previous
                # folders (24th, rule 1: the row without
                # raw_file becomes the measured row) - without
                # this filter they would resurrect in
                # " restantes " and would double every compound
                # measured earlier in the session.
                _supers_30 = {
                    (id_molecule(r),
                     (r.get(COL['polarity']) or "")
                     .strip().upper())
                    for r in _SESSION_MESURES}
                master = [
                    r for r in master
                    if (r.get(COL['raw_file']) or "").strip()
                    or (id_molecule(r),
                        (r.get(COL['polarity']) or "")
                        .strip().upper()) not in _supers_30]
            globals()['_CONSOLE_EPUREE'] = False
            _nb_c, _nb_a = afficher_resume_rt(rapports)
            dire('  Bank still untouched — building the DRAFT'
                 ' report... the AMEND question comes AFTER'
                 ' it, at the very end of the run — for ALL'
                 ' the folders of this session (21e, 30e).')

    uv_blocs = []
    for row in lignes_master:
        fid = row.get(COL["feature_id"], "")
        fuv = None
        for cle_uv in (fid, (row.get(COL["cas"]) or "").strip(),
                       (row.get(COL['name']) or "").strip()):
            if cle_uv:
                fuv = trouver_fichier_uv(cle_uv)
                if fuv:
                    break
        fb_run = (row.get(COL['raw_file']) or "").strip()
        if fuv:
            pts = lire_uv_ascii(fuv)
        else:
            # spectrum of the ROW'S OWN ACQUISITION (key PER RUN):
            # a row inherited from a blank or from another run can no
            # longer replace the compound's own-run spectrum
            if (fid, fb_run) in uv_cube_pts:
                pts = uv_cube_pts[(fid, fb_run)]
                fuv = 'DAD cube (average spectrum at the apex)'
            else:
                # cc2 (decision A): no DAD cube for this acquisition
                # -> NO lambda_max stored (the chrom pseudo-spectrum
                # is never banked - reliable shared bank first)
                ajouter_note(
                    row, 'no UV spectrum stored (no DAD cube in this'
                         ' acquisition - no lambda_max, cc2)')
                print('  UV %s : no DAD cube in this acquisition —'
                      ' NO lambda_max stored (pseudo-spectrum never'
                      ' banked)' % fid)
                continue
        maxima, norm = analyser_uv(pts)
        if not maxima:
            print('  ! unreadable or empty UV for %s: %s' % (fid, fuv))
            continue
        row[COL["uv_max"]] = ";".join(
            "%dsh" % round(l) if sh else "%d" % round(l)
            for l, _a, sh in maxima[:TOP_FRAGMENTS])
        if fuv.startswith("DAD cube") and len(maxima) == 1:
            # cc2 (decision B, strict fidelity): the real measured
            # single-band spectrum STAYS in the bank (its lambda_max
            # + this note); no substitution, no inheritance - read the
            # other polarity/injection of the same compound for the
            # multi-band profile
            ajouter_note(row, 'single-band UV spectrum in this'
                        ' acquisition (lambda_max %s, cc2)'
                        % row[COL["uv_max"]])
            print('  UV %s : single-band spectrum (%s) kept as'
                  ' measured (noted in the master)'
                  % (fid, row[COL["uv_max"]]))
        diag_uv = uv_cube_diag.get((fid, fb_run))
        if diag_uv and diag_uv.get("offset_uv_ms_s") is not None:
            ajouter_note(row, 'DAD cube: UV->MS offset %.1f s measured'
                         ' on this acquisition (constant %.1f s, cc2)'
                         % (diag_uv["offset_uv_ms_s"], UV_OFFSET_SEC))
        if diag_uv:
            r_uv = diag_uv.get("retournes")
            e_uv = diag_uv.get("exclus")
            if r_uv:
                ajouter_note(row, 'DAD cube: %d inverted channel(s)'
                             ' %g-%g nm sign-corrected'
                             % (r_uv[2], r_uv[0], r_uv[1]))
            if e_uv:
                ajouter_note(row, 'DAD cube: %d unstable channel(s)'
                             ' %g-%g nm interpolated (defective DAD'
                             ' zone)'
                             % (e_uv[2], e_uv[0], e_uv[1]))
            if any(z[0] - 1.0 <= l <= z[1] + 1.0
                   for z in (r_uv, e_uv) if z
                   for l, _a2, _sh2 in maxima[:TOP_FRAGMENTS]):
                ajouter_note(row, 'lambda_max in a defective DAD'
                             ' zone (±3 nm)')
        if fuv.startswith(("DAD cube", "UV chrom")):
            source = row.get(COL['raw_file'])
        else:
            source = os.path.basename(fuv)
        uv_blocs.append(bloc_uv_mgf(
            fid, row.get(COL['name'], ""), source,
            float(row.get(COL["tr_min"]) or 0.0),
            row.get(COL["uv_max"]), norm))
        # 2026-11-23cc: diagnostic - the source and the span
        # of the spectrum behind each lambda_max are now visible:
        # a sparse single-wavelength set no longer hides behind a
        # flat "218" band
        _src_uv = ('cube DAD' if fuv.startswith("DAD cube")
                   else 'chrom UV' if fuv.startswith("UV chrom")
                   else os.path.basename(fuv or "?"))
        _sp_uv = sorted(lam for lam, _a in pts)
        _span_uv = ("%d wavelength(s) %g-%g nm"
                    % (len(_sp_uv), _sp_uv[0], _sp_uv[-1])
                    if _sp_uv else "empty")
        dire("  UV %s : lambda_max = %s (%s — %s, rebuilt at the"
             " major peak)"
             % (fid, row[COL["uv_max"]], _src_uv, _span_uv))
# LAST folder of the session: the UV blocks set
# aside over the previous folders (deferred reports)
# join the current folder's - the commit's real UV
# MGF will hold the UV spectra of ALL the folders (a
# non-last folder never reaches
# this point: its report is deferred, no duplication
# across 3 folders or more).
    if (decision_fin and not _DOSSIERS_A_TRAITER
            and _SESSION_UV_BLOCS):
        uv_blocs = list(_SESSION_UV_BLOCS) + list(uv_blocs)
    if uv_blocs:
        n_uv = ecrire_uv_mgf(uv_blocs)
        if n_uv:
            print('  UV spectra -> %s (%d block(s), amended)'
                  % (os.path.basename(UV_MGF), n_uv))

    for row in list(master) + lignes_master:
        txt = (row.get(COL['mass']) or "").strip()
        if txt:
            try:
                row[COL['mass']] = "%.4f" % float(
                    txt.replace(",", "."))
            except ValueError:
                pass
    for row in list(master) + lignes_master:
        row.pop("uv_fichier", None)
    # RT (min) and RT (ms): ALWAYS 2 decimals, even zeros -
    # rows INHERITED from old runs are reformatted at the
    # master rewrite (" 9.5 " -> " 9.50 ")
    for row in list(master) + lignes_master:
        for cle in (COL["tr_min"], COL["RT_ms"]):
            v = (row.get(cle) or "").strip()
            if not v:
                continue
            try:
                row[cle] = "%.2f" % float(v.replace(",", "."))
            except ValueError:
                pass
    for row in list(master) + lignes_master:
        nouveau = feature_id_complet(row)
        if nouveau:
            row[COL["feature_id"]] = nouveau
    vues = {id(c["row"]) for c, *_ in rapports}
    restantes = [r for r in master if id(r) not in vues]
    lignes_finales = dedupliquer_lignes(lignes_master
                                        + restantes) \
        or master
    # MONO-ENERGY QUALITY A: the collision energies are
    # counted ACROSS the analyses of the same compound +
    # polarity + adduct (3 DISTINCT energies + 5 fragments ->
    # the B rows move up to A) BEFORE the master write and
    # the synthesis - both see the upgrade
    n_qual_a = ameliorer_qualite_energies(lignes_finales)
    if n_qual_a:
        dire('  quality A: %d line(s) upgraded — 3+ collision '
             'energies merged ACROSS analyses (mono-energy '
             'merge)' % n_qual_a)
    # the master's FIELDS are built AFTER the upgrade:
    # a note added to a row that had none
    # creates the " notes " key, which must exist in fieldnames
    champs = []
    for row in list(master) + list(lignes_master) \
            + list(lignes_finales):
        for k in row:
            if k not in champs:
                champs.append(k)
    if PREVIEW and not decision_fin:
        dire('  PREVIEW: master NOT amended (nothing written)')
    elif decision_fin:
        dire('  Bank still untouched — the master is written'
             ' only if you answer A after reading the draft'
             ' report (21e)')
    else:
        try:
            with open(MASTER_CSV, "w", encoding="utf-8-sig",
                      newline="") as f:
                w = csv.DictWriter(f, fieldnames=champs,
                                   delimiter=";")
                w.writeheader()
                w.writerows(lignes_finales)
        except OSError as e:
            dire('  ! master not amended (%s): close %s (Excel?)'
                 ' and run again'
                 % (e, os.path.basename(MASTER_CSV)))

    if not PREVIEW:
        n_blocs_ms = fusionner_ms_mgf(MGF_SORTIE)
        if n_blocs_ms:
            dire('  MS MGF amended: %d block(s) — spectra of the '
                 'other folders KEPT (bank incremented, not rebuilt)'
                 % n_blocs_ms)
    if PREVIEW:
        lignes_syn = []
        effacer_progression()
        restaurer_console()
    else:
        progression('Finalising: coloured Excel summary...')
        lignes_syn = ecrire_synthese(lignes_finales)
        ecrire_xlsx_colore(lignes_syn)
        effacer_progression()
        restaurer_console()

    for fname, pols in derives.items():
        for pol, d in pols.items():
            if d is None:
                continue
            n, med, dmin, dmax = d
            if _JOURNAL_FH is not None:
                print('Calibrant %s [%s]: %d clusters, median ppm '
                      "%+0.2f (min %+0.2f, max %+0.2f)"
                      % (fname, pol, n, med, dmin, dmax),
                      file=_JOURNAL_FH)
            if abs(med) > DERIVE_ALERTE_PPM:
                dire('  ! CALIBRANT DRIFT: %s [%s] %+0.2f ppm'
                     ' median -> manual calibration recommended'
                     % (fname, pol, med))

    # n_std_fin counts COMPOUNDS (CAS), not per-row feature_ids:
    # in re-measurement the targets come from the master (1
    # feature_id per polarity/analysis/adduct row) and a single
    # re-measured compound would otherwise count as several " standards "
    n_std_fin = len({(rp[0].get("cas") or rp[0]["feature_id"])
                     for rp in rapports})
    if PREVIEW and not decision_fin:
        # PREVIEW banner: RT / ppm deviations vs the
        # bank, then stop - NO bank file has been
        # written (master, MGF, Excel, report, registry, history)
        afficher_resume_rt(rapports)
        afficher_preview_ecarts(banque_avant, rapports, dossier)
        dire('  Log deleted (kept only in case of error).')
        dire('  Work duration: %s.' % formater_duree(time.time() - t0))
        supprimer_journal()
        return
    if decision_fin:
        # FOLDERS STILL QUEUED -> THIS folder is
        # DEFERRED: its measurements go to the SESSION, an
        # end-of-folder banner announces what follows (the
        # console becomes full for the occasion, like at
        # the end of a run; the next folder re-streamlines it at
        # start-up) - NO summary, NO draft
        # report, NO question: everything comes at the LAST
        # folder, for the WHOLE of the data.
        if _DOSSIERS_A_TRAITER:
            _SESSION_MESURES.extend(lignes_master)
            _SESSION_RAPPORTS.extend(rapports)
            _SESSION_UV_BLOCS.extend(uv_blocs)
            _SESSION_DERIVES.update(derives)
            _SESSION_FICHIERS.extend(fichiers)
            globals()['_SESSION_N_PASSES'] = \
                _SESSION_N_PASSES + n_passes
            _SESSION_ALERTES_METHODE.extend(alertes_methode)
            globals()['_SESSION_MULTIDOSSIERS'] = True
            globals()['_CONSOLE_EPUREE'] = False
            dire("=" * LARGEUR_ENTETE)
            dire('  %d folder(s) still queued -> measurement'
                 ' CONTINUES, the bank stays untouched'
                 % len(_DOSSIERS_A_TRAITER))
            dire('  The AMEND question comes ONCE at the very'
                 ' END, for ALL the folders together (30e)')
            # the REAL paths are restored BEFORE
            # moving to the next folder: the next
            # folder will thus re-save the TRUE
            # paths in its preview block (otherwise it
            # would take the temporary paths for real
            # ones and the final commit would write MGF,
            # report and Excel INTO the temporary folder).
            for _n in ("MGF_SORTIE", "UV_MGF",
                       "SYNTHESE_XLSX", "RAPPORT_MD",
                       "METHODS_CSV"):
                globals()[_n] = _reels_preview[_n]
            dire("=" * LARGEUR_ENTETE)
            dire('  Log deleted (kept only in case of error).')
            dire('  Work duration: %s.'
                 % formater_duree(time.time() - t0))
            supprimer_journal()
            return
        # REPORT BEFORE THE QUESTION: the DRAFT report is written IN THE
        # TEMPORARY FOLDER (nothing in the bank, " DRAFT "
        # header line), its path is displayed -
        # the user can read it at leisure (no time
        # limit: the question waits) - THEN the final
        # question comes. A = write the bank NOW, without
        # re-running or re-measuring: real paths restored,
        # backup, MGF migrated, master / merge / Excel written
        # for real, REAL report regenerated next to the master
        # by the common end-of-run; [Enter] = nothing (the
        # bank stays unchanged, the draft stays readable
        # in the temporary folder).
        # the preview comparison RETURNS the verdict dict
        # {cas: alert}: it feeds the O choice of the
        # final question (amend only the compounds without
        # an alert); the DRAFT report stays COMPLETE (the user
        # sees everything that was measured before deciding).
        _verdicts = afficher_preview_ecarts(banque_avant, rapports,
                                            dossier)
        _lignes_syn = ecrire_synthese(lignes_finales)
        chemin_draft, _err_draft = ecrire_rapport(
            lignes_finales, _lignes_syn, dossier, n_runs,
            n_std_fin, derives, fichiers, t0, methode_run,
            alertes_methode, n_passes,
            note='DRAFT — generated BEFORE the AMEND question:'
                 ' the bank is NOT amended yet (nothing written)')
        if chemin_draft:
            dire('  DRAFT report (bank NOT amended yet — read it'
                 ' at your own pace, the question waits): %s'
                 % os.path.abspath(chemin_draft))
        # the session is purged in BOTH branches
        # (A as well as [Enter]): the measurements of ALL the
        # folders are already gathered in the local
        # variables of this last folder.
        _rep_30 = decision_amendement(_nb_a, _verdicts)
        _finir_session_amendement()
        if _rep_30:
            # answer O: the compounds with an alert are
            # SKIPPED - their measurements of this run will NOT
            # be written (master, MS MGF, UV MGF) and their data
            # already in the bank STAY as they are
            _cas_passes = set()
            if _rep_30 == 'OK':
                _cas_passes = {c for c, a in (_verdicts or {}).items()
                               if a}
                if _cas_passes:
                    dire('  PASSED compound(s) (alert flag on RT'
                         ' or m/z): %s' % ", ".join(sorted(
                            _cas_passes)))
                    rapports = [
                        rp for rp in rapports
                        if ((rp[0].get("cas")
                             or rp[0]["feature_id"] or
                             "").strip()) not in _cas_passes]
                    lignes_master = [
                        r for r in lignes_master
                        if (r.get(COL["cas"]) or "").strip()
                        not in _cas_passes]
                    vues = {id(c["row"]) for c, *_ in rapports}
                    restantes = [r for r in master
                                 if id(r) not in vues]
                    lignes_finales = dedupliquer_lignes(
                        lignes_master + restantes) or master
                    uv_blocs = [
                        b for b in uv_blocs
                        if (b["feature_id"] or
                            "").split("_")[0] not in _cas_passes]
                    n_std_fin = len(
                        {(rp[0].get("cas") or rp[0]["feature_id"])
                         for rp in rapports})
                    _lignes_syn = ecrire_synthese(lignes_finales)
            if amender_maintenant(_reels_preview, dossier,
                                  _tmp_preview, _cas_passes):
                globals()['PREVIEW'] = False
                lignes_syn = _lignes_syn
                # FIELDS rebuilt by union before the master
                # write (the amendments may have added
                # keys, e.g. " notes ").
                champs = []
                for row in lignes_finales:
                    for k in row:
                        if k not in champs:
                            champs.append(k)
                try:
                    with open(MASTER_CSV, "w",
                              encoding="utf-8-sig",
                              newline="") as f:
                        w = csv.DictWriter(f, fieldnames=champs,
                                           delimiter=";")
                        w.writeheader()
                        w.writerows(lignes_finales)
                except OSError as e:
                    dire('  ! master not amended (%s): close %s'
                         ' (Excel?) and run again'
                         % (e, os.path.basename(MASTER_CSV)))
                n_blocs_ms = fusionner_ms_mgf(MGF_SORTIE)
                if n_blocs_ms:
                    dire('  MS MGF amended: %d block(s) — spectra'
                         ' of the other folders KEPT (bank'
                         ' incremented, not rebuilt)' % n_blocs_ms)
                if uv_blocs:
                    n_uv = ecrire_uv_mgf(uv_blocs)
                    if n_uv:
                        print('  UV spectra -> %s (%d block(s),'
                              ' amended)'
                              % (os.path.basename(UV_MGF), n_uv))
                progression('Finalising: coloured Excel'
                            ' summary...')
                ecrire_xlsx_colore(lignes_syn)
                effacer_progression()
                # -> what follows is the COMMON code below:
                # REAL report next to the master, banner
                # FINISHED, historique final (PREVIEW = False).
            else:
                dire('  Nothing written — the bank is unchanged.')
                dire('  Log deleted (kept only in case of error).')
                dire('  Work duration: %s.'
                     % formater_duree(time.time() - t0))
                supprimer_journal()
                return
        else:
            dire('  Nothing written — the bank is unchanged.')
            dire('  Log deleted (kept only in case of error).')
            dire('  Work duration: %s.' % formater_duree(time.time() - t0))
            supprimer_journal()
            return
    chemin_rapport, err_rapport = ecrire_rapport(
        lignes_finales, lignes_syn, dossier, n_runs, n_std_fin,
        derives, fichiers, t0, methode_run, alertes_methode,
        n_passes)
    dire("")
    dire("=" * LARGEUR_ENTETE)
    dire('  FINISHED — %d standard(s) measured over %d file(s)'
         % (n_std_fin, max(n_runs - n_passes, 0)))
    if n_passes:
        dire('  %d file(s) skipped — analysis already in the bank '
             '(SAUTER_ANALYSES_BANQUE = True in the script)' % n_passes)
    dire("-" * LARGEUR_ENTETE)
    dire('  Bank amended in: %s'
         % os.path.dirname(os.path.abspath(MGF_SORTIE)))
    dire("    - %s (spectres MS)" % os.path.basename(MGF_SORTIE))
    dire('    - %s (identity + measurements)' % os.path.basename(MASTER_CSV))
    if os.path.exists(UV_MGF):
        dire("    - %s (spectres UV)" % os.path.basename(UV_MGF))
    else:
        dire('    - NO %s: no UV data found (mzXML'
             % os.path.basename(UV_MGF))
        dire('      files contain NO UV — export UV/chrom/ or'
             ' use the .d)')
    dire('    - %s (Excel summary, %d compound(s))'
         % (os.path.basename(SYNTHESE_XLSX), len(lignes_syn)))
    if os.path.exists(METHODS_CSV):
        dire('    - %s (LC methods registry)'
             % os.path.basename(METHODS_CSV))
    if chemin_rapport and not err_rapport:
        dire('    - %s (run report: checks, compounds,'
             ' points to verify)'
             % os.path.basename(chemin_rapport))
    elif chemin_rapport:
        dire('    - %s NOT written in the bank folder (Windows:'
             ' %s)' % (os.path.basename(RAPPORT_MD), err_rapport))
        dire('      -> run report written INSTEAD in: %s'
             % os.path.abspath(chemin_rapport))
    else:
        dire('    - %s NOT written at all (Windows: %s)'
             % (os.path.basename(RAPPORT_MD), err_rapport))
    ver_fin, n_so = sauver_historique(dossier, "final", "OK",
                                       n_std_fin)
    if ver_fin:
        dire('  History: version %s (%d file(s)) -> %s'
             % (ver_fin, n_so, DOSSIER_HISTORIQUE))
        dire('  History of processed folders: %s (retrieve the'
             ' last sound version in case of a problem)'
             % HISTORIQUE_INDEX)
    dire('  Log deleted (kept only in case of error).')
    dire('  Work duration: %s.' % formater_duree(time.time() - t0))
    dire("=" * LARGEUR_ENTETE)
    supprimer_journal()


# folders left to process after MULTIPLE pasting
# of several paths in the interactive prompt (real case:
# 4 Z: server folders pasted at
# once) - filled by main(), consumed one by one
# below (each folder gets its full run).
_DOSSIERS_A_TRAITER = []

# MULTI-FOLDER SESSION (process several folders in a row,
# ONE SINGLE amendment validation for the whole set of
# data): in an interactive session
# (decision-at-end), the queued folders (multiple paste or
# arguments) are MEASURED in a row - each
# non-last folder is DEFERRED (its measurements are set aside
# here) and the LAST folder gathers EVERYTHING for ONE SINGLE
# amendment question covering the WHOLE of the data
# (master, MS/UV MGF, Excel, registry, report). The NON-interactive runs
# (harness, PREVIEW constant) stay
# unchanged: one full run PER folder.
_SESSION_MESURES = []
_SESSION_RAPPORTS = []
_SESSION_UV_BLOCS = []
_SESSION_DERIVES = {}
_SESSION_FICHIERS = []
_SESSION_N_PASSES = 0
_SESSION_ALERTES_METHODE = []
_SESSION_MULTIDOSSIERS = False
_TMP_PREVIEW_SESSION = None


def _finir_session_amendement():
    """() Purge of the multi-folder session
    after the final decision (A as well as [Enter]) - the
    session globals restart empty for the next
    session; idempotent (callable at any time)."""
    g = globals()
    g['_SESSION_MESURES'] = []
    g['_SESSION_RAPPORTS'] = []
    g['_SESSION_UV_BLOCS'] = []
    g['_SESSION_DERIVES'] = {}
    g['_SESSION_FICHIERS'] = []
    g['_SESSION_N_PASSES'] = 0
    g['_SESSION_ALERTES_METHODE'] = []
    g['_SESSION_MULTIDOSSIERS'] = False
    g['_TMP_PREVIEW_SESSION'] = None


if __name__ == "__main__":
    try:
        # 2026-12-09h: the 2026-12-08b LAUNCH MENU is REMOVED
        # (demande de Stephane): a double-click without argument
        # runs the NORMAL bank-amendment flow directly; the
        # targets RT/RI scan lives in its own script,
        # Anchors_calculation.py (it stays reachable here via
        # --scan or SCAN_TARGETS_MODE for automated callers).
        _scan_actif = SCAN_TARGETS_MODE or "--scan" in sys.argv
        if "--scan" in sys.argv:
            sys.argv = [a for a in sys.argv if a != "--scan"]
        if _scan_actif:
            scan_cibles(sys.argv[1] if len(sys.argv) > 1
                        else None)
        elif len(sys.argv) > 2:
            # SEVERAL folders passed to the script ): the bank (master/
            # summary/mgf/registry) stays next to the script,
            # in its fixed folder; the following
            # folders are QUEUED: in an interactive session
            # (decision-at-end), main() sees them and
            # the amendment question comes ONCE at the
            # very end, for the WHOLE; when not
            # interactive, the loop below processes them one
            # per one (one full run PER folder, behaviour
            # unchanged).
            _DOSSIERS_A_TRAITER.extend(sys.argv[2:])
            main(sys.argv[1])
        else:
            main()
        # folders left from MULTIPLE pasting in
# the interactive prompt -> one full run PER folder
        while _DOSSIERS_A_TRAITER:
            main(_DOSSIERS_A_TRAITER.pop(0))
    except SystemExit as e:
        restaurer_console()
        if isinstance(e.code, str) and e.code:
            print('\nSTOP: %s' % e.code)
        try:
            sauver_historique("", "error", 'ERROR')
        except Exception:
            pass
    except Exception:
        restaurer_console()
        import traceback
        print('\nUNEXPECTED ERROR (keep this message in case of '
              "question) :")
        traceback.print_exc()
        try:
            print('\nFull log (to send if you have questions): '
                  "%s" % os.path.abspath(JOURNAL_TXT))
        except Exception:
            pass
        try:
            sauver_historique("", "error", 'ERROR')
            print('\nPrevious sound version kept in: %s'
                  % DOSSIER_HISTORIQUE)
        except Exception:
            pass
    try:
        input('\nPress Enter to close...')
    except (EOFError, OSError):
        pass
