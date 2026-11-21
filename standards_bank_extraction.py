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

RESCAN_COMPLET    = True    # 63e — rien dans les fenêtres UV ->
                           # RELECTURE MS COMPLÈTE du fichier (le
                           # composé peut éluer hors de toute
                           # fenêtre UV détectée)

MS2_ADDUITS_EXCLUS = {"[M+Na]+"}

FENETRE_ADDUITS_MIN = 0.1
ADDUIT_BRUIT_REL    = 0.005

FENETRE_ANCRAGE_MIN = 0.5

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
    """True si le fichier est un étalon RI « paraben » — détection
    INSENSIBLE À LA CASSE (71e) : « parabens », « PARABENS »,
    « Parabens »... sont tous reconnus."""
    return PARABEN_MOTIF.lower() in os.path.basename(nom).lower()

DOSSIER_UV        = "UV"
UV_EXTENSIONS     = (".txt", ".asc", ".csv", ".uv", ".dat")
UV_LAMBDA_MIN     = 200.0
UV_LAMBDA_SOLVANT_MIN = 240.0
                            # zone du solvant (lambda < 240 nm) :
                            # MeOH/eau/acide formique y absorbent
                            # tout et le DAD y est bruité -> EXCLUE
                            # du spectre .u2 (les « maxima » y seraient
                            # du solvant, pas des bandes du composé)
UV_SEUIL_REL      = 0.05
UV_PICS_FUSION_MIN = 0.05   # 63e — pics co-élus à plusieurs λ
UV_PICS_MAX       = 16      # 63e — cap TOTAL après l'union multi-λ
UV_FUSION_NM      = 5
UV_EPAULEMENT_PROM = 0.25   # prominence < 25 % de la hauteur du pic
                            # -> épaulement (« sh » dans uv_lambda_max)
UV_CUBE_FIABILITE_SEUIL = 0.12
                            # cube .u2 : canal INSTABLE (gain erratique
                            # du DAD réel 2018, ex 343-364 nm) si sa
                            # valeur s'écarte de la médiane de ses
                            # voisins gardés de PLUS DE 12 % du max
                            # du spectre -> EXCLU (une bande réelle est
                            # LISSE en longueur d'onde)

DOSSIER_UV_CHROM  = "UV/chrom"
UV_OFFSET_SEC     = 6.0

OFFSET_UV_MAX_S   = 30.0
UV_FENETRE_ECART_MIN = 0.5
# RT final < 2,5 min = zone du FRONT DE SOLVANT : le composé ne peut
# pas être retenu sur la colonne si tôt ; un « pic » mesuré là est
# presque toujours une injection ratée ou une fragmentation in-source
# (cas réel isorhamnétine 26/10 : RT 1,97 min, qualité C, pas de
# MS2) -> note dans le master + avertissement console/journal.
# Seuils du RAPPORT DE RUN (standards_bank_report.md) : au-delà,
# la section « Points to verify » signale le composé.
RAPPORT_TR_VAR_CHECK = 0.15   # variation RT (min) -> CHECK
RAPPORT_TR_VAR_ALERT = 0.50   # variation RT (min) -> ALERT
RAPPORT_PPM_MAX      = 5.0    # max |error_ppm| -> CHECK
RAPPORT_PPM_MAX_BAS_MZ = 10.0 # max |error_ppm| pour m/z < SEUIL_BAS_MZ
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
# 12e + 33e correctifs — sources de SECOURS quand PubChem
# ne connaît pas le composé : ChEBI, puis LIPID MAPS, puis
# WIKIDATA (33e) — l’AGRÉGATEUR, SPARQL query.wikidata.org,
# CAS P231 puis nom. ChEBI : API testée en réel le
# 27/10/2026 (es_search accepte le NOM ou le CAS, tout est
# dans la réponse : formule, masse mono-isotopique,
# InChIKey, SMILES). LIPID MAPS : REST documenté, UTILE
# POUR LES LIPIDES (les flavonoïdes n'y sont pas).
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
# ANALYSES DÉJÀ TRAITÉES (demande de Stéphane 27/10/2026 : « les
# passer, elles seraient déjà dans la base » — gain de temps) :
# True = un fichier dont le couple (CAS, n° d'analyse) est DÉJÀ
# dans le master n'est PAS re-mesuré (ses lignes et ses spectres
# restent tels quels) ; False = tout re-mesurer et REMPLACER.
SAUTER_ANALYSES_BANQUE = True

# COPIE LOCALE DES .d AVANT LECTURE (39e correctif — demande de
# Stéphane 28/10/2026 : accélérer le traitement des données sur le
# serveur Z: en WiFi). La lecture Baf2Sql d’un .d = des MILLIERS de
# petits accès aléatoires (read_double par spectre et par pic +
# cache SQLite régénéré à chaque ouverture) : sur un partage réseau
# chaque accès paie un aller-retour WiFi — 10 à 20x plus lent qu’un
# dossier local. Le script peut donc COPIER le .d vers %TEMP%
# (copie séquentielle = le mode de transfert réseau optimal), lire
# les MS en local, puis SUPPRIMER la copie. Valeurs :
#   "auto"    (défaut) : copier SEULEMENT si le .d n’est pas sur le
#                        même disque que %TEMP% (ex. serveur Z: vs
#                        C:) — un dossier local n’est jamais recopié ;
#   "toujours" : copier systématiquement ;
#   "jamais"  : lecture directe (comportement antérieur).
# L’UV (.unt/.u2), la date et la méthode LC restent lus à leur
# emplacement d’origine (accès petits/séquentiels) ; le master garde
# le nom de l’analyse d’ORIGINE (la copie porte le même nom).
COPIE_LOCALE_D = "auto"

# LIBRAIRIE PUBLIQUE (MassBank) — demande de Stéphane 28/10/2026 :
# « amendement et retraitement de banques de données en ligne en
# mgf ». Au moment d'ÉCRIRE la banque (jamais en PREVIEW), le
# script télécharge (UNE SEULE FOIS, cache dans %TEMP% — supprimer
# le dossier pour forcer une nouvelle release) le MSP de la
# dernière release de MassBank-data (GitHub, licence libre),
# garde les spectres MS2 ESI des FLAVONOÏDES (motifs de la
# constante FLAVONOID_MOTIFS + les InChIKey déjà présents dans
# la banque), les RETRAITE en blocs MGF dans un fichier SÉPARÉ
# standards_bank_library.mgf (SOURCE=MassBank, jamais mélangés
# aux spectres MESURÉS — Schymanski : 2a = spectral library,
# 1 = standard injecté mesuré) et AJOUTE au master UNE ligne
# d'identité par composé NON déjà en banque
# (feature_id=LIB_<InChIKey>, adduits/polarités réellement
# présents dans la librairie, confidence_level=2a). Ces lignes ne
# sont JAMAIS cherchées dans les fichiers de données (exclues des
# cibles MS) ni dans la synthèse Excel (composés injectés).
ENRICHIR_LIBRAIRIE = False
LIBRAIRIE_MGF      = 'standards_bank_library.mgf'
LIBRAIRIE_ASSET    = 'MassBank_NISTformat.msp'
LIBRAIRIE_API      = ('https://api.github.com/repos/MassBank/'
                      'MassBank-data/releases/latest')
LIBRAIRIE_MIN_PICS = 5

# LIBRAIRIES PUBLIQUES MULTI-SOURCES (demande de Stéphane
# 28/10/2026 : « intégrer d'autres bases de données : GNPS ?
# MoNA ? ... en conservant l'origine de chaque spectre ») —
# 3 sources INDÉPENDANTES : l'échec de l'une n'empêche JAMAIS
# les autres, et l'origine de chaque spectre est conservée
# (SOURCE= du MGF, note sources: du master).
# GNPS : MGF téléchargeables DIRECTEMENT sur gnps2 (l'ancien
# gnps-external.ucsd.edu répond 502 — vérifié le 28/10/2026) ;
# NIH natural products + ROUND2 + MSMLS, licence CC0.
GNPS_ASSETS = (
    'GNPS-NIH-NATURALPRODUCTSLIBRARY.mgf',
    'GNPS-NIH-NATURALPRODUCTSLIBRARY_ROUND2_POSITIVE.mgf',
    'GNPS-NIH-NATURALPRODUCTSLIBRARY_ROUND2_NEGATIVE.mgf',
    'GNPS-MSMLS.mgf',
)
GNPS_BASE = 'https://external.gnps2.org/gnpslibrary/'
# MoNA : les exports complets font PLUSIEURS GB (ÉCARTÉS) ;
# API REST spring-filter testée le 28/10/2026 — le « ~ » est
# l'opérateur sous-chaîne, l'ancienne syntaxe RSQL « == » est
# refusée, et compound.name est un chemin invalide (500).
MONA_API = ("https://mona.fiehnlab.ucdavis.edu/rest/spectra/"
            "search?query=compound.names.name~'%s'"
            "&size=%d&page=%d")
MONA_TAILLE = 500
MONA_PAGES = 2
# Robustesse MoNA (pièges réels du 28/10/2026) : le motif
# « quercet » fait répondre le serveur par une ERREUR 500 (testé
# 3 fois) -> retries par motif puis MOTIF PASSÉ (plus d'abort
# global qui perdait TOUTE la source) ; pause entre requêtes
# (limitation de débit du serveur observée : coupure après ~30
# requêtes rapprochées).
MONA_TENTATIVES = 3
MONA_PAUSE = 3.0
# Pause entre deux résolutions PubChem successives (bienséance).
PUBCHEM_PAUSE = 0.15

# Mots-clés de reconnaissance des flavonoïdes dans les NOMS des
# records publics (aglycones, classes, glycosides courants) —
# liste ÉDITABLE : ajouter un motif l'élargit au prochain run.
FLAVONOID_MOTIFS = (
    "flavon", "flavone", "flavonol", "flavanone", "flavanon",
    "flavanol", "flavan-", "isoflav", "anthocyan", "chalcone",
    "aurone", "catechin", "epicatechin", "gallocatechin",
    "afzelechin", "proanthocyanidin", "leucoanthocyan",
    "rutin", "quercet", "kaempferol", "myricetin", "isorhamnetin",
    "rhamnetin", "syringetin", "laricitrin", "morin", "fisetin",
    "galangin", "chrysin", "naringenin", "naringin", "hesperetin",
    "hesperidin", "eriodictyol", "taxifolin", "apigenin",
    "luteolin", "scutellarein", "baicalein", "wogonin",
    "genistein", "daidzein", "glycitein", "formononetin",
    "biochanin", "phloretin", "phloridzin", "trifolin",
    "hyperoside", "isoquercitrin", "quercitrin", "afzelin",
    "astragalin", "rutinoside", "neohesperidoside", "sophoroside",
    "sambubioside", "camelliaside", "peltatoside", "vitexin",
    "orientin", "cynaroside", "robinin", "tiliroside",
    "narcissoside", "roifolin", "diosmin", "diosmetin",
    "tectorigenin", "irilone", "pelargonidin", "cyanidin",
    "delphinidin", "malvidin", "peonidin", "petunidin",
)

# POLYAMINES (demande de Stéphane 28/10/2026 : « je veux aussi les
# polyamines (spermines, spermidines) ») — famille ÉLARGIE :
# putrescine, cadavérine, agmatine, nor/thermo-spermine(spermidine)
# et tous leurs conjugués acylés (le motif « spermin » attrape
# spermine, acétylspermine, norspermine... ; « polyamin » attrape
# les dénominations génériques). Liste ÉDITABLE comme la précédente.
POLYAMINE_MOTIFS = (
    "spermine", "spermidin", "putrescin", "cadaverin", "agmatin",
    "thermospermine", "polyamin",
)

# PIÈGE réel (vérifié sur la release MassBank du 28/10/2026) :
# le motif « spermine » attrape aussi des INDOLOZIDINES comme
# castanospermine / australine / alexine (inhibiteurs de
# glucosidase, PAS des polyamines) — elles sont exclues
# EXPLICITEMENT (la recherche est en sous-chaîne : « castano-
# spermine » contient « spermine »).
POLYAMINE_EXCLUSIONS = (
    "castanospermin", "australin", "alexin",
)

# MOTIFS IUPAC DES FLAVONOÏDES GNPS (43e correctif, 28/10/2026) :
# les flavonoïdes des MGF GNPS (NIH-NP, ROUND2) sont nommés en
# IUPAC (« 3,5,7-trihydroxy-2-phenylchromen-4-one » = galangine ;
# « 2-(3,4-dihydroxyphenyl)-...-chromen-4-one » = quercétine
# glycosylée...) -> les motifs par nom USUEL les rataient TOUS
# (10 records retenus au total, 0 flavonoïde). Le cœur chromène
# (4 premières classes de la liste) n'est retenu que si une
# LIAISON PHENYL figure dans le nom — sinon ce sont des chromones
# 2-méthyl/2-alkyl qui ne sont PAS des flavonoïdes (117 records
# réels GNPS ainsi écartés). Ces motifs servent UNIQUEMENT au
# périmètre GNPS (les requêtes MoNA restent sur les noms usuels).
GNPS_IUPAC_MOTIFS = (
    "isoflav", "flavanon", "flavan-3-ol", "anthocyan",
    "chalcone", "aurone",
    "2-phenylchromen", "chromen-4-one", "dihydrochromen",
    "1-benzopyran-4-one", "3,4-dihydro-2-phenyl",
    "pyrano[2,3-h]chromen",
)

# SUCRES ISOMÈRES INDISTINGUABLES EN MS SEUL (demande de Stéphane
# 28/10/2026 : « un glucoside pourrait tout autant être un
# galactoside ») : le MS2 ne peut PAS séparer glucose/galactose/
# mannose (même perte de 162,0 Da, fragments identiques), ni
# arabinose/xylose (132 Da), ni rhamnose/fucose (146 Da)... Les
# noms des records publics sont donc DÉGRADÉS en CLASSES
# GÉNÉRIQUES (hexoside, pentoside, deoxyhexoside, hexuronide)
# tant que la nature du sucre n'est pas confirmée — par UV et
# RT/RI, cf. le cas réel de Stéphane : isorhamnétine dihexoside
# vs 8-méthyl herbacétine dihexoside, spectres MS similaires à
# 99,7 % — seules les CLASSES de même masse sont confondues ; les
# masses DES classes restent distinctes (162/146/132/176 Da).
# Ordre IMPORTANT : les noms les plus longs d'abord (diholosides
# nommés, puis formes pyranoside/furanoside, puis mono-oses).
SUCRES_GENERIQUES = (
    # diholosides NOMMÉS -> composition générique (masse conservée)
    ("rutinoside", "hexosyl-deoxyhexoside"),
    ("neohesperidoside", "hexosyl-deoxyhexoside"),
    ("robinobioside", "hexosyl-deoxyhexoside"),
    ("sophoroside", "dihexoside"),
    ("gentiobioside", "dihexoside"),
    ("cellobioside", "dihexoside"),
    ("maltoside", "dihexoside"),
    ("laminaribioside", "dihexoside"),
    ("vicianoside", "hexosyl-pentoside"),
    ("sambubioside", "hexosyl-pentoside"),
    # formes pyranoside / furanoside
    ("glucopyranoside", "hexoside"),
    ("galactopyranoside", "hexoside"),
    ("mannopyranoside", "hexoside"),
    ("rhamnopyranoside", "deoxyhexoside"),
    ("arabinofuranoside", "pentoside"),
    ("arabinopyranoside", "pentoside"),
    ("xylopyranoside", "pentoside"),
    ("glucopyranosyl", "hexosyl"),
    ("galactopyranosyl", "hexosyl"),
    # désoxyhexoses (rhamnose, fucose : 146 Da)
    ("rhamnoside", "deoxyhexoside"),
    ("fucoside", "deoxyhexoside"),
    ("rhamnosyl", "deoxyhexosyl"),
    ("fucosyl", "deoxyhexosyl"),
    # pentoses (arabinose, xylose, ribose, lyxose, apiose : 132 Da)
    ("arabinoside", "pentoside"),
    ("xyloside", "pentoside"),
    ("riboside", "pentoside"),
    ("lyxoside", "pentoside"),
    ("apioside", "pentoside"),
    ("arabinosyl", "pentosyl"),
    ("xylosyl", "pentosyl"),
    ("ribosyl", "pentosyl"),
    ("apiosyl", "pentosyl"),
    # hexoses ISOMÈRES (glucose, galactose, mannose, allose... :
    # 162 Da, fragments MS2 identiques — LA confusion visée)
    ("glucoside", "hexoside"),
    ("galactoside", "hexoside"),
    ("mannoside", "hexoside"),
    ("alloside", "hexoside"),
    ("guloside", "hexoside"),
    ("taloside", "hexoside"),
    ("idoside", "hexoside"),
    ("glucosyl", "hexosyl"),
    ("galactosyl", "hexosyl"),
    ("mannosyl", "hexosyl"),
    # acides uroniques isomères (176 Da)
    ("glucuronide", "hexuronide"),
    ("galacturonide", "hexuronide"),
    ("glucuronosyl", "hexuronosyl"),
)

# PRÉVISUALISATION DES ÉCARTS (demande de Stephane 27/10/2026,
# version k) : True = le run MESURE le dossier puis AFFICHE les
# écarts de RT et d'erreur de masse (en moyenne) entre ce dossier
# et la banque ACTUELLE — pour DÉCIDER d'amender ou non — SANS
# RIEN ÉCRIRE (master, MGF, Excel et report ne sont pas touchés ;
# les sorties partent dans un dossier temporaire jetable).
# Remettre False (défaut) pour amender réellement.
PREVIEW = False

# DÉCISION À LA FIN (20e correctif — demande de Stéphane : « faire
# le choix d'amender ou non en fin de processus sans avoir à
# refaire tourner le script à nouveau ») : True (défaut) = en session
# INTERACTIVE, le run mesure D'ABORD (rien n'est écrit), affiche la
# vision globale des RT, génère le RAPPORT BROUILLON
# (dossier temporaire) et pose UNE question à la FIN —
# 21e : le RAPPORT AVANT LA DÉCISION (l’utilisateur lit
# le rapport avant de répondre) —
# A = amender la banque MAINTENANT (sans relancer le script),
# [Entrée] = rien écrire ; False = la constante PREVIEW décide seule
# (lancements automatisés, harnais).
DECISION_FIN = True

# PAUSE ET REPRISE (19e correctif — demande de Stéphane : « rajouter
# une pause en cas de coupure de lien avec le lieu de stockage des
# données pour permettre la reprise du script au moment de la
# reconnexion ») : si le dossier des données devient INJOIGNABLE
# pendant la lecture d’un fichier (serveur Z: coupé, disque réseau
# débranché...), le script FAIT UNE PAUSE au lieu de s’arrêter :
# message sur la console, recontrôle toutes les REPRISE_STOCKAGE_S
# secondes, puis RELIT le fichier dès le RETOUR DU LIEN — le run
# continue tout seul (la banque n’est écrite qu’à la fin du run,
# elle reste saine). Ctrl+C pendant la pause = arrêt propre.
REPRISE_STOCKAGE = True
REPRISE_STOCKAGE_S = 10
# 41e correctif : borne de la PAUSE de stockage — au bout de
# REPRISE_STOCKAGE_MAX_S secondes d'injoignabilité CONSECUTIVES
# sur un fichier, le fichier est ABANDONNÉ (message console +
# ALERT report) et le run CONTINUE (fichier suivant, dossier
# suivant) au lieu d'attendre indéfiniment (cas réel 28/10 :
# serveur WiFi Z: instable -> pause/re-copie/relecture sans
# fin sur le 1er dossier d'un run multi-dossiers).
# 0 = attente illimitée (comportement antérieur au 41e).
REPRISE_STOCKAGE_MAX_S = 900

# PARAMÈTRES LC MANUELS (14e correctif — « colonnes toujours
# vides » ; 15e correctif : le programme Chromeleon ÉCHAPPÉ du
# hystar.method Thermo est maintenant DÉCODÉ — température de
# four, flux et gradient extraits AUTOMATIQUEMENT du .m
# (21814.m réel : 45 °C, 0.5 mL/min, 5 %B puis 60 %B à 15 min) ;
# SEUL le nom de colonne reste absent du fichier). Remplissez
# CES constantes UNE FOIS pour la méthode
# courante : elles sont utilisées SEULEMENT quand l'extraction
# AUTOMATIQUE dans le .m échoue (le jour où un .m contiendra
# les paramètres, l'automatique reprend la main). Elles
# remplissent le REGISTRE (standards_bank_methods.csv) et le
# REPORT (lignes LC column / LC flow / Column temperature /
# LC gradient). Laisser "" si vous ne savez pas encore.
COLONNE_LC_MANUELLE = "Acclaim C18 150 x 2.1 mm 2.2 um"  # 31e : défaut ; le DÉCODAGE DU NOM de méthode a priorité
FLUX_LC_MANUEL = ""          # ex: "0.300 mL/min"
TEMPERATURE_LC_MANUELLE = "" # ex: "40 °C"
GRADIENT_LC_MANUEL = ""      # ex: "0-20 min 5-95 %B"
SOLVANTS_LC = "Water / ACN"   # solvants de la phase mobile A/B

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
    # 73e — provenance commerciale (fichier standards_provenance.csv,
    # rempli manuellement ou depuis l'inventaire fournisseurs) :
    # les 3 colonnes entrent dans le master (amendables) puis dans
    # la synthèse Excel (cellule ROUGE si vide)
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
    """68e — demande de Stéphane : « J'aimerai que le script
    scanne tous les ions par intensité dans la fenêtre, et trouve
    les adduits qui existent vraiment par niveau d'intensité
    décroissante. [...] Il faut inverser la logique et faire
    rentrer dans le master ce qui existe et qui est détecté, pas
    ce qu'on cherche ». Le script scanne TOUS les adduits
    SUPPORTÉS de la polarité de la ligne (la colonne adduct du
    master n'est PLUS la liste de recherche, c'est le PÉRIMÈTRE
    maximal migré automatiquement) ; seuls les adduits qui
    EXISTENT VRAIMENT (pic co-éluant au-dessus du seuil de bruit
    ADDUIT_BRUIT_REL) entrent dans la banque et le master."""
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

# RAPPORT_MD AUSSI : cas réel du 27/10/2026 06:44 — RAPPORT_MD
# était la SEULE sortie restée en nom RELATIF, donc écrite dans
# le DOSSIER DE TRAVAIL du lancement (non inscriptible sur le
# poste de Stéphane -> Errno 13 Permission denied avec le nom
# relatif dans le message), tandis que master/summary/mgf ancrés
# ici passaient ; %TEMP% passait car absolu. TOUTES les sorties
# sont ancrées au dossier du script.
# 42e correctif — DOSSIER_BAF RECALCULÉ à chaque run : mémorise
# si l'utilisateur a réglé la constante DOSSIER_BAF À LA MAIN dans
# le script (elle garde alors la priorité sur les dossiers passés
# en arguments) ; vide par défaut -> détection par dossier.
_DOSSIER_BAF_UTILISATEUR = bool(DOSSIER_BAF)

for _c in ("DOSSIER_MZXML", "MASTER_CSV", "PROVENANCE_CSV", "RI_CSV",
           "MGF_SORTIE",
           "MASTER_CSV", "UV_MGF", "SYNTHESE_XLSX", "RAPPORT_MD",
           "METHODS_CSV", "LIBRAIRIE_MGF",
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
LIBRAIRIE_CACHE = os.path.join(DOSSIER_CACHE,
                             'standards_bank_library')
DOSSIER_HISTORIQUE = os.path.join(DOSSIER_CACHE,
                                   'standards_bank_history')
HISTORIQUE_INDEX = os.path.join(DOSSIER_HISTORIQUE,
                                'history.csv')
HISTORIQUE_MAX_VERSIONS = 20
VERSION_SCRIPT = "2026-11-21ay"

# 72e correctif (12/11/2026, série HighEnergies exportée par d2mz
# en mzML) : LECTEUR mzML — iterer_scans_mzml (indexedmzML 1.1.0,
# cvParams ms level / scan start time (minute) / positive-negative
# scan / collision energy (haut de la rampe CollisionSweep d2mz) /
# selected ion m/z / charge state / isolation window offsets,
# binaryDataArray base64 + zlib + 32-64-bit float), branchement
# dans analyser_source (extension .mzml), detecter_polarites
# (cvParams positive-negative scan), date_acquisition_fichier
# (startTimeStamp) et main() : les globs *.mzML/*.mzml sont
# acceptés PARTOUT où les mzXML le sont (config, invite
# interactive, liste connus de msconvert, fichiers du run —
# messages « mzXML/mzML files detected » et « No mzXML/mzML file
# found »).

# 49e correctif : LIGNE RUN EXPLICITE SUR LES ZÉROS — retour de
# Stéphane après le run 210411 : « 0 standard(s) » porte à
# confusion (« on a l'impression que tu ne détectes pas le pic
# d'intérêt alors que c'est juste qu'il n'est pas encore entré
# dans le master. C'est incompréhensible pour quelqu'un qui ne
# connaît pas le script »). La ligne RUN DISTINGUE désormais :
# « 0 standard DETECTED: N target(s) searched, none found —
# see the report » = le composé ÉTAIT cherché, rien trouvé
# (fenêtre UV/détection à diagnostiquer, cf. report ALERT) ;
# « CAS xxx not in the bank, standard not searched » =
# composé absent du master (rien n'a été cherché, aucun pic
# n'a été regardé) ; les fichiers sans CAS ne produisent
# AUCUNE ligne RUN (message « no CAS in the file name »).

# 48e correctif : POLARITÉ DETECTÉE DES SCANS quand le nom n'en
# a pas — demande de Stéphane le 28/10 au soir (« est-ce que
# l'évocation du mode POS NEG est vraiment utile dans le
# script ? On peut pas virer ? » après le run 210411 : les 57
# fichiers « 121-32-4_MS2_10e_BA5_01_17052.d » portent un CAS
# VALIDE mais PAS de POS/NEG -> jamais intégrés). La MESURE
# n'utilise de toute façon JAMAIS la polarité du nom (les cibles
# sont choisies par CAS seul, chaque cible ne regarde que les
# scans de SA polarité) : le jeton n'est utile que pour CRÉER
# la ligne d'un composé absent et pour l'alerte MISMATCH.
# Désormais un nom SANS POS/NEG n'est plus un refus : la
# polarité RÉELLE des scans est DÉTECTÉE, la ligne est créée,
# l'identité complétée par la cascade web, le composé mesuré.
# capture run : CAS déjà tentés par la détection (anti-doublon)
_CAS_DETECTES_RUN = []

# 47e correctif : LISTE D'EXCLUSION MANUELLE — demande de
# Stéphane le 28/10 au soir (« je n'ai pas réussi à exclure le
# fichier en ALERT » : le 21772 nommé NEG mais acquis en POS
# ré-apparaît à chaque run). Un fichier listé dans
# standards_bank_exclusions.txt, posé À CÔTÉ DU SCRIPT (même
# dossier que la banque), est PASSÉ : ni mesuré, ni compté
# dans « Files processed », ni alerté. Une exclusion par
# ligne (nom de fichier .d ou mzXML, insensible à la casse,
# l'extension .d est facultative, le chemin complet est
# accepté au nom près) ; lignes vides et « # » ignorées.
try:
    _ICI_SCRIPT = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _ICI_SCRIPT = os.getcwd()
FICHIER_EXCLUSIONS = os.path.join(_ICI_SCRIPT,
                                  "standards_bank_exclusions.txt")
# capture run : fichiers exclus ce run (report Global checks)
_EXCLUSIONS_RUN = []

# 46e correctif : ALERTE POLARITY MISMATCH (nom vs acquisition)
# — retour hyperoside du 28/10 au soir : Stéphane vérifie dans
# DataAnalysis les 2 fichiers « no standard in the UV window »
# et constate que le NOM ment : « le 21771 est un POS, pas un
# NEG », le 21772 porte « +MS » (spectres positifs 465,1139 =
# [M+H]+ et 487,0967 = [M+Na]+) alors que son nom dit NEG. Ces
# fichiers ne pouvaient JAMAIS être mesurés : les cibles de la
# polarité du nom ne regardent que les scans de cette polarité.
# Désormais la polarité RÉELLE des scans est comparée à celle du
# NOM : un fichier dont les scans sont TOUS de l'autre polarité
# est signalé (journal + report ALERT « POLARITY MISMATCH »).
# La mesure reste inchangée : la polarité utile est TOUJOURS
# celle des données ; le nom ne sert qu'à choisir la ligne de
# banque et l'étiquette énergies (l'énergie réelle vient des
# scans, le « 10eV/20eV » du nom n'est PAS un filtre).

# 45e correctif : AJOUT AUTOMATIQUE PAR (CAS, POLARITÉ) — retour
# du run réel multi-dossiers du 28/10 (version u) : les 30 fichiers
# POS 22481-22515 (luteoline, acacetine, catechine, vitexine,
# vit-2-rham, lut-7glucur) affichaient « 0 standard(s) » alors que
# les données existaient (vérifié par Stéphane dans DataAnalysis :
# MS2 acacetine 22489 base peak 285.0686, vitexine 22508 précurseur
# 433.1015) : les composés étant déjà en NEG dans la banque, le test
# « cas in cas_banque » (CAS SEUL) refusait d'ajouter les lignes POS
# -> aucune cible -> rien de mesuré. L'appartenance à la banque est
# maintenant testée sur le couple (CAS, polarité) : une polarité
# absente est ajoutée puis identifiée via la cascade web.

# 44e correctif : LIBRAIRIES PUBLIQUES (MassBank/GNPS/MoNA)
# 42e correctif : MULTI-DOSSIERS MODE NATIF — DOSSIER_BAF
# (liste des .d) RECALCULÉ à CHAQUE run depuis le dossier demandé
# (avant : posé une seule fois -> les dossiers 2, 3, 4 re-mesuraient
# TOUJOURS le dossier 1) ; la constante réglée à la main dans le
# script (_DOSSIER_BAF_UTILISATEUR) garde la priorité.

# 41e correctif : PAUSE DE STOCKAGE BORNÉE (fichier ABANDONNÉ
# après REPRISE_STOCKAGE_MAX_S s d'injoignabilité, le run
# CONTINUE) + la copie locale d'un .d n'est JAMAIS retentée
# après un échec (fin du ping-pong pause -> re-copie -> coupure
# sur serveur WiFi instable) — voir reprise_stockage,
# preparer_copie_d et la capture run _STOCKAGE_PASSES_RUN.

# 40e correctif : AMENDEMENT SÉLECTIF — la question finale
# accepte O = amender SEULEMENT les composés SANS alerte
# (verdict RT ALERT ou erreur de masse > RAPPORT_PPM_MAX) ; les
# composés flaggués sont PASSÉS : mesures du run non écrites
# (master, MGF MS, MGF UV) et données déjà en banque conservées ;
# tableaux preview ALIGNÉS sur la largeur console (demande de
# Stéphane : « entrer les composés [ok], passer les composés
# [alert] », colonnes cassées sur sa capture).
# 16e correctif : librairies publiques multi-sources (MassBank,
# GNPS, MoNA) — origine de chaque spectre conservée.
# 15e correctif : noms de sucres génériqués (hexoside...) et
# polyamines dans la librairie publique.
# 14e correctif : enrichissement par la librairie publique
# MassBank (spectres 2a dans un MGF séparé).
# 39e correctif : copie LOCALE temporaire des .d situés sur un autre
# disque/serveur (WiFi) avant la lecture MS — les petits accès
# aléatoires Baf2Sql se font alors sur le disque local, la copie est
# supprimée après le fichier (demande de Stéphane : rapidité serveur).
# 38e correctif : étalons RI (fichiers « paraben ») lus en MS1
# SEULE — les spectres MS2 de composés CONNUS ne sont pas décodés
# (aucune ancre RT n'en dépend, gain de temps majeur).
# 37e correctif : ligne de spectre UV à intensité NULLE
# (« lambda 0.0000 ») — non stockée dans le MGF UV.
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
    # AFFICHAGE ÉPURÉ (20e correctif) : pendant la mesure d'une
    # session interactive, seules les lignes ESSENTIELLES vont à
    # la console — le détail complet va dans le JOURNAL et
    # l'essentiel part dans le REPORT de fin.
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


# Etat du run pour le RAPPORT DE RUN (standards_bank_report.md) :
# fichier en cours d'analyse (rattache chaque recalibration auto
# au bon fichier) et recalibrations appliquees
# [(fichier, polarite, clusters, ppm median, rms)].
_FICHIER_COURANT = None

_OFFSET_UV_MESURE = None
_DOSSIER_OFFSET_MESURE = None
_OFFSET_UV_TENTE = False
_RECALIBRATIONS_RUN = []
_CALIBRATIONS_RUN = {}
_EMPRUNTS_CALIBRATION_RUN = []
# 29e — fichiers où un standard a été cherché mais AUCUN
# mesuré (fenêtre UV / détection à diagnostiquer) : la
# console épurée ne les montre plus, le REPORT de fin les
# liste (Global checks + ALERT « Points to verify »).
_ZERO_STANDARDS_RUN = []
# 46e — fichiers dont la POLARITÉ DU NOM (POS/NEG) ne
# correspond PAS à la polarité RÉELLE des scans MS (retour
# hyperoside 28/10 : « le 21771 est un POS, pas un NEG » —
# fichiers acquis sous l'autre polarité que leur nom annonce ;
# les cibles de la polarité du nom ne peuvent JAMAIS matcher
# les scans de l'autre polarité -> « 0 standard mesuré »
# trompeur). Listés dans le report (Global checks + ALERT).
_POLARITE_MISMATCH_RUN = []
# 41e — fichiers ABANDONNÉS du run (stockage injoignable trop
# longtemps) : listés dans le report (Global checks + ALERT
# Points to verify), remis à zéro dans main comme les autres
# captures (cumulés sur une session multi-dossiers).
_STOCKAGE_PASSES_RUN = []


def _set_fichier_courant(fpath):
    global _FICHIER_COURANT
    _FICHIER_COURANT = fpath


_DERNIERE_LIGNE = ""

# 35e correctif — POLLUTION VISUELLE DES BARRES (capture de
# Stéphane du run réel des étalons RI parabènes : chaque
# rafraîchissement de la barre laissait une ligne parasite) :
# une ligne de progression plus LONGUE que la console revient
# à la ligne (wrap) et le retour chariot ne nettoie plus que
# la DERNIÈRE ligne affichée — chaque tick laissait un résidu.
# Les lignes de progression sont maintenant COUPÉES AU MILIEU
# (début et fin conservés : le début identifie le fichier, la
# fin porte la barre de %) pour ne jamais dépasser la largeur
# réelle de la console, et le pas des rafraîchissements passe
# de ~40 à ~10 par fichier (RAFAICHISSEMENTS_FICHIER).
RAFAICHISSEMENTS_FICHIER = 10


def largeur_console():
    # Largeur utile de la console (repli 78 si inconnue) —
    # shutil interroge la console RÉELLE ; sur une sortie
    # redirigée il renvoie le défaut 80.
    try:
        n = shutil.get_terminal_size().columns
    except Exception:
        n = 0
    if not isinstance(n, int) or n < 40:
        return 78
    return n


def couper_ligne(msg):
    # Coupe UNE ligne au milieu (« ... ») pour ne jamais
    # dépasser la largeur de la console — le début (fichier)
    # et la fin (barre de %) sont conservés.
    n = largeur_console()
    if len(msg) <= n:
        return msg
    demi = (n - 3) // 2
    return msg[:demi] + "..." + msg[len(msg) - (n - 3 - demi):]


def barre_adaptee(k, n, texte):
    # Barre de la ligne DURABLE (fin de fichier) : elle RÉTRÉCIT
    # (22 -> 6) pour que « [barre] texte » tienne dans la largeur
    # de la console — le texte (nom du fichier EN ENTIER, numéro
    # d'analyse complet — exigence du 27e correctif) prime sur
    # la barre ; si le nom est très long la barre reste à 6 et
    # la ligne peut déborder (UNE ligne par fichier, pas un
    # rafraîchissement par tick).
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
    n_lig = sum(1 for r in master
                if (r.get(COL["feature_id"]) or "")
                .startswith("LIB_"))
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
    if n_lig:
        cible_lignes.append(
            '                + %d public library compound(s) '
            '(MassBank/GNPS/MoNA, 2a)' % n_lig)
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
    """Table melange MX_xxx -> liste ordonnee de CAS, lue dans
    melanges.csv (colonnes melange;cas[;ph_code]) ; le fichier est
    cherche dans le dossier des mzXML, le dossier courant puis le
    dossier du script. Retourne {} si aucune table trouvee."""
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
        # convention « NomMolecule_CAS_... » (dossier A du 26/10 :
        # « Acacetin_480-44-4_POS10eV_RB3_01_22486 ») : le CAS n'est
        # pas au debut du nom -> il est cherche comme TOKEN complet
        # (entoure de « _ » ou debut de nom) n'importe ou dans le nom ;
        # le SEGMENT DU MILIEU accepte 2 OU 3 chiffres (run reel
        # 26/10 : « 209-430-5 » et « 208-322-5 » dans les noms —
        # sans cela le composant injecte n'etait pas reconnu et le
        # fichier etait scanne contre TOUS les composants du master)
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
    """72e — nombre de spectres d'un mzML (comptage binaire des
    balises <spectrum , comme compter_scans_mzxml)."""
    total = 0
    with open(path_mzml, "rb") as f:
        while True:
            bloc = f.read(1 << 20)
            if not bloc:
                break
            total += bloc.count(b"<spectrum ")
    return total


def _cv_valeur_direct(elem, nom):
    """72e — valeur du PREMIER cvParam de nom donné parmi les
    enfants DIRECTS de elem (None si absent)."""
    for enfant in elem:
        if enfant.tag.endswith("cvParam") \
                and enfant.get("name") == nom:
            return enfant.get("value")
    return None


def _cv_present_direct(elem, nom):
    """72e — un cvParam de nom donné est-il un enfant DIRECT
    de elem ?"""
    for enfant in elem:
        if enfant.tag.endswith("cvParam") \
                and enfant.get("name") == nom:
            return True
    return False


def _decoder_tableau_mzml(bda):
    """72e — décode UN binaryDataArray mzML : base64, puis zlib
    si compressé, puis float32 ou float64 selon le cvParam (les
    export d2mz réels sont zlib + 32-bit float). Retourne la
    liste des valeurs du tableau (m/z OU intensités)."""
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
    """72e correctif (12/11/2026, série HighEnergies de Stéphane
    exportée par d2mz en indexedmzML 1.1.0 — PAS de .d ni d'UV)
    : LECTEUR mzML au MÊME CONTRAT que iterer_scans — yield un
    dict scan {num, ms_level, polarity, rt_min, collision_energy,
    activation, window, precursor_mz, precursor_charge, peaks}.
    cvParams lus : ms level, scan start time (minute ; seconde
    convertie), positive/negative scan ; sous le precursor :
    collision energy (le cvParam porte le HAUT de la rampe
    CollisionSweep d2mz — ramps 10-20/20-40/.../100-200 eV ;
    le userParam d2mz:ce_window n'est pas lu), selected ion m/z,
    charge state, isolation window offsets (somme = window) ;
    activation CID détectée par le cvParam collision-induced
    dissociation. binaryDataArray : base64 + zlib optionnel,
    32- ou 64-bit float. MS2 du dossier 100-200 eV vérifiés sur
    les fichiers réels (CE 120-200, selected ion m/z présents)."""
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
        # NB : « scan start time » est un cvParam du <scan> NÉSTÉ
        # dans scanList (PAS un enfant direct du spectrum) — les
        # autres paramètres sont lus dans la MÊME passe elem.iter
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
            # 38e correctif : lecture MS1 SEULE (étalons RI,
            # composés connus) — les scans MS2 ne sont pas décodés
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
    """48e — polarités RÉELLES d'un fichier de données SANS le
    mesurer : mzXML = lecture paresseuse des attributs polarity
    du XML (recouvrement de morceaux : un attribut coupé au bord
    d'un bloc n'est jamais manqué) ; .d natif = les PREMIERS
    scans via le lecteur pyBaf2Sql (le cache SQLite construit
    ici profite à la mesure qui suit). Retourne un ensemble
    parmi {'POS', 'NEG'} — VIDE si rien n'est lisible."""
    pols = set()
    if fpath.lower().endswith(".d"):
        # le moindre échec de lecture (pyBaf2Sql absent, .d
        # incomplet) -> AUCUNE polarité détectée : le fichier
        # retombe dans le comportement antérieur (non cherché),
        # jamais une exception du run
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
        # 72e — mzML : les polarités sont des cvParams
        # « positive scan » / « negative scan » (sans valeur)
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
    """47e — lit la liste d'exclusion manuelle (une exclusion
    par ligne : nom de fichier .d ou mzXML ; lignes vides et
    commentaires « # » ignorés ; insensible à la casse ; un
    chemin complet est réduit à son nom de fichier). Retourne
    un ensemble de noms minuscules — VIDE si le fichier
    n'existe pas (comportement inchangé sans liste)."""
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
                # chemin complet accepté : réduit à son nom de
                # fichier (les 2 séparateurs — le script tourne
                # sous Windows, la banque peut être préparée ailleurs)
                exclus.add(os.path.basename(
                    nom.replace("\\", "/")).lower())
    except OSError:
        return set()
    return exclus


def _fichier_exclu(fpath, exclusions):
    """47e — un fichier correspond-il à une entrée de la liste
    d'exclusion ? (nom exact OU nom sans extension — une entrée
    « Hyperoside_..._21772 » couvre « ..._21772.d » comme
    « ..._28995 » couvre « ..._28995.mzXML »)."""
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
            # 38e correctif : lecture MS1 SEULE (étalons RI,
            # composés connus) — un spectre MS2 n'est PAS décodé
            # (les read_double des MS2 dominent le temps de
            # lecture d'un fichier RI standard complet)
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
    """62e — calib_dossier/calib_fichier : où mémoriser la
    calibration de CE fichier et où emprunter (même dossier et
    même mode d'abord, autre dossier en dernier recours) si sa
    zone calibrant est manquante ou défectueuse. La zone
    calibrant (CALIBRANT_RT_DEBUT..CALIBRANT_RT_FIN) est lue
    pour la calibration UNIQUEMENT : un composé n'y est
    JAMAIS cherché, même si son pic s'y trouve."""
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

    # 46e — polarité RÉELLE des scans vs polarité du NOM : un
    # fichier « NEG » acquis en POS (hyperoside 21771/21772 du
    # run réel du 28/10) ne peut JAMAIS être mesuré (les cibles
    # NEG ne regardent que les scans NEG) ; le mismatch est
    # signalé au JOURNAL + capture pour le REPORT.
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
                                                corr[pol][1])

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
        print('  ! %s: %s NOT RETAINED (no true peak within ±%.2f min '
              'from %s at %.3f min -> adducts are OBLIGATORILY '
              'co-eluting: impurity, noise or wrong peak'
              % (c["feature_id"], c['adduct'], fenetre,
                 ref_lab, t_ref))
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
            r["xic"] = []
            r.pop("xic_brut", None)
            for k in ("tr_min", 'measured_mz', "intensite",
                      "largeur_min", 'error_ppm'):
                r.pop(k, None)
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
    # 46e — le NOM dit une polarité, les scans MS en contiennent
    # une AUTRE (et aucune du nom) : mismatch détecté ici (une
    # seule fois par fichier, la capture est dédupliquée).
    # 46e — polarités RÉELLEMENT vues dans les scans : exposées à
    # analyser_source (qui, LUI, connaît le VRAI chemin du fichier
    # lu — ne JAMAIS utiliser _FICHIER_COURANT ici : pendant la
    # lecture des étalons RI il pointe encore sur le dernier
    # STANDARD de la boucle principale -> fausse alerte avec le
    # nom d'un AUTRE fichier, trouvé par le harnais S17).
    analyser_scans.pols_vues = _pol_scans_vus
    return resultats, n_ms2_total, pics_calibrant


# 41e — noms de .d dont la copie locale a ÉCHOUÉ une fois :
# plus JAMAIS recopiés pendant ce run (repli lecture directe).
# Avant le 41e, chaque reprise après pause re-lançait la copie
# COMPLETE du .d depuis le réseau — la copie elle-même
# saturait le WiFi et provoquait la coupure suivante : boucle
# sans fin (copie -> échec -> lecture directe -> pause ->
# re-copie...) sur le même fichier.
_COPIE_LOCALE_ECHECS = set()


def _copie_locale_decide(fpath, tmp=None):
    """39e correctif : True si ce dossier .d doit être COPIÉ en
    local (%TEMP%) avant la lecture MS (données sur un autre
    disque/serveur). Voir la constante COPIE_LOCALE_D."""
    if COPIE_LOCALE_D == "jamais":
        return False
    if COPIE_LOCALE_D == "toujours":
        return True
    if tmp is None:
        tmp = tempfile.gettempdir()
    return (os.path.splitdrive(os.path.abspath(fpath))[0]
            != os.path.splitdrive(os.path.abspath(tmp))[0])


def preparer_copie_d(dossier_d):
    """Copie le .d vers %TEMP%/standards_bank_copies/<nom> ; retour
    (chemin_de_travail_MS, dossier_a_nettoyer). Une copie n'est
    JAMAIS recopiée (préfixe reconnu). En cas d'échec (disque plein,
    etc.) -> repli lecture directe : (dossier original, None),
    jamais d'exception — la copie est un accélérateur, pas une
    obligation."""
    d_copies = os.path.join(tempfile.gettempdir(),
                            "standards_bank_copies")
    if os.path.abspath(dossier_d).startswith(
            os.path.abspath(d_copies) + os.sep):
        return dossier_d, None
    # 41e — un .d dont la copie a échoué n'est plus JAMAIS recopié
    # ce run (sinon chaque reprise après pause re-sature le lien)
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
    """Supprime la copie locale temporaire du .d (fin de fichier)."""
    if dossier:
        shutil.rmtree(dossier, ignore_errors=True)


def analyser_source(fpath, cibles, avancement=None, fenetre=None,
                    t_ref_uv=None, pics_uv=None, ms1_seul=False):
    if fpath.lower().endswith(".d"):
        # 39e correctif : lecture MS via une COPIE LOCALE du .d si
        # les données sont sur un autre disque/serveur (WiFi) —
        # copie séquentielle unique, puis milliers de petits accès
        # Baf2Sql en local ; la copie est supprimée après le fichier.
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
        # 72e — fichier mzML (export d2mz) : lecteur dédié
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
    """46e — POLARITY MISMATCH : la polarité du NOM (POS/NEG)
    contre la polarité RÉELLE des scans qui viennent d'être lus.
    Appelé par analyser_source avec le VRAI chemin du fichier lu
    (JAMAIS _FICHIER_COURANT : pendant la lecture des étalons RI
    il pointe encore sur le dernier standard de la boucle
    principale -> fausse alerte au nom d'un AUTRE fichier,
    trouvée par le harnais S17 après sc_mgf_bruit). Un fichier
    « NEG » acquis en POS (hyperoside 21771/21772 du run réel
    du 28/10) ne peut JAMAIS être mesuré : les cibles NEG ne
    regardent que les scans NEG. Une seule capture par fichier
    (dédoublonnée), journal + ALERT du report."""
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
    """41e — le dossier de données est resté INJOIGNABLE plus
    longtemps que REPRISE_STOCKAGE_MAX_S : le fichier courant
    est ABANDONNÉ (le run continue avec le suivant)."""
    pass


def reprise_stockage(fpath, fonction, *args, **kwargs):
    """PAUSE ET REPRISE (19e correctif) : habille CHAQUE lecture
    d’un fichier de DONNÉES (date d’acquisition, méthode LC,
    UV/DAD, spectres MS). Si la lecture échoue ET que le dossier
    parent est INJOIGNABLE (lien réseau coupé), le script fait une
    PAUSE : message console, recontrôle toutes les
    REPRISE_STOCKAGE_S secondes (message still waiting chaque
    minute), puis RELIT le fichier dès la reconnexion — le run
    reprend tout seul. Si le dossier reste JOIGNABLE (erreur
    logicielle) ou si REPRISE_STOCKAGE = False, l’erreur remonte
    IMMÉDIATEMENT (comportement antérieur inchangé)."""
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
                # 41e — pause BORNÉE : au bout de
                # REPRISE_STOCKAGE_MAX_S d'injoignabilité
                # consécutive, le fichier est ABANDONNÉ et le run
                # CONTINUE (au lieu d'attendre pour toujours)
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
            return (t0 / n, 0.0)
        return ((t0 * s2 - t1 * s1) / det, (s0 * t1 - s1 * t0) / det)

    fit = None
    for _ in range(4):
        fit = _fit(pts)
        if fit is None:
            return None
        residus = [ppm - (fit[0] + fit[1] / m) for ppm, m in pts]
        tri = sorted(abs(r) for r in residus)
        mad = 1.4826 * tri[len(tri) // 2]
        garde = max(3.0 * mad, 0.5)
        i_pire = max(range(len(residus)), key=lambda i: abs(residus[i]))
        if (abs(residus[i_pire]) > garde
                and len(pts) > RECALIBRER_MIN_CLUSTERS):
            del pts[i_pire]
        else:
            break
    a, b = fit
    rms = math.sqrt(sum((ppm - (a + b / m)) ** 2
                        for ppm, m in pts) / len(pts))
    return a, b, len(pts), rms


def appliquer_recalibration_scan(scan, a, b):
    if scan.get("peaks"):
        scan["peaks"] = [(mz / (1.0 + (a + b / mz) * 1e-6), it)
                         for mz, it in scan["peaks"]]
    pm = scan.get("precursor_mz")
    if pm:
        scan["precursor_mz"] = pm / (1.0 + (a + b / pm) * 1e-6)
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
    a, b, n, rms = ajust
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
        (mz / (1.0 + (a + b / mz) * 1e-6), it)
        for mz, it in pics_calibrant]
    if _FICHIER_COURANT:
        _RECALIBRATIONS_RUN.append(
            (os.path.basename(_FICHIER_COURANT), pol, n, med,
             rms))
    dire('  AUTO RECALIBRATION [%s]: %d clusters, median drift '
         '%+0.1f ppm -> run m/z corrected (rms %.2f ppm)'
         % (pol, n, med, rms))
    return a, b


def etat_zone_calibrant(pics_calibrant, refs):
    """62e — état BRUT de la zone calibrant d'un fichier :
    (n_paires, ajust) avec ajust = ajuster_correction_ppm(paires)
    quand au moins RECALIBRER_MIN_CLUSTERS paires sont
    appariées, sinon None. Distingue une zone SAINE (ajust
    non None : la dérive est fittable, le fichier est déjà
    calibré si decider_recalibration rend None) d'une zone
    MANQUANTE (trop peu de clusters appariés) ou DÉFECTUEUSE
    (assez de paires mais AUCUN modèle fittable)."""
    paires = appairer_clusters(pics_calibrant, refs)
    if len(paires) < RECALIBRER_MIN_CLUSTERS:
        return len(paires), None
    return len(paires), ajuster_correction_ppm(paires)


def mauvais_mode_zone(pics_calibrant, refs_cal, pol, fichier=None):
    """67e — demande de Stéphane (17650-84-9 kaempférol-3-O-
    rutinoside NEG GD7 29036 : acquisition NEG mais mauvais
    fichier de retraitement, calibration en mode POS appliquée à
    une acquisition NEG) : « Il faut caler que la méthode de
    retraitement et la calibration est dans le bon mode, sinon
    recalibrer sur un autre fichier du dossier dans le même mode
    d'acquisition ». La zone calibrant d'un fichier doit
    s'apparier aux références de SON mode d'acquisition ; si
    elle s'apparie MIEUX à celles de l'AUTRE mode (au moins
    RECALIBRER_MIN_CLUSTERS clusters et STRICTEMENT plus que
    dans son propre mode), la méthode de retraitement et la
    calibration sont en MAUVAIS MODE : la zone est VIDÉE (aucun
    modèle propre fitté sur des masses fausses ne sera appliqué
    et le contrôle de dérive post-run ne mesure pas cette zone)
    et gerer_calibration_run EMPRUNTE la calibration d'un autre
    fichier du même dossier et du même mode (62e ; en dernier
    recours un autre dossier du même mode, jamais l'autre
    polarité). Retourne True si la zone est en mauvais mode."""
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
            and n_autre > n_propre):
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
    """62e — demande de Stéphane : « Si calibration MS
    manquante ou défectueuse : prendre calibration d'un fichier
    du même dossier ET du même mode, sinon d'un autre dossier
    (et même mode) en dernier recours ». corr est le retour de
    decider_recalibration : (a, b) si une correction a été
    appliquée au fichier — le modèle est mémorisé pour le
    couple (dossier, polarité). corr = None recouvre trois
    cas, départagés par etat_zone_calibrant : zone SAINE
    (dérive fittable sous le seuil) -> le modèle identité
    (0, 0) est mémorisé ; zone MANQUANTE ou DÉFECTUEUSE ->
    la calibration est EMPRUNTÉE à un autre fichier du MÊME
    DOSSIER et du MÊME MODE, en dernier recours à un autre
    dossier du même mode ; aucun candidat ce run -> m/z
    laissés non corrigés (comportement antérieur). Le modèle
    emprunté est appliqué AUSSI aux pics du calibrant (le
    contrôle de dérive post-run mesure l'APRÈS). Retourne le
    modèle (a, b) à appliquer au fichier, ou None."""
    if not RECALIBRER:
        return corr
    n_paires, ajust = etat_zone_calibrant(pics_calibrant, refs)
    if corr is not None:
        if dossier is not None:
            _CALIBRATIONS_RUN[(dossier, pol)] = (corr[0], corr[1],
                                                 fichier or "")
        return corr
    if ajust is not None:
        if dossier is not None:
            _CALIBRATIONS_RUN[(dossier, pol)] = (0.0, 0.0,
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
    a, b, src = modele
    corrige = bool(a or b)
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
        (mz / (1.0 + (a + b / mz) * 1e-6), it)
        for mz, it in pics_calibrant]
    return (a, b)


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
    # épaulement : pic secondaire dont la prominence (hauteur au-dessus
    # du col vers un pic PLUS HAUT) est faible : bosse sur le flanc
    # d'une bande plus intense, pas un vrai maximum -> marqué « sh » ;
    # le maximum GLOBAL du spectre n'est JAMAIS un épaulement.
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
            continue    # trace « somme » sans longueur d'onde (.u2)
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
    """63e — UNION MULTI-λ : les pics UV sont détectés sur
    TOUTES les traces du chromatogramme (référence auto, autres
    λ, trace somme du cube .u2), pas seulement la λ de
    référence. Un standard invisible ou écrasé sur la λ de
    référence (cas myricétine RB8 : pic UV majeur d'un composé
    ÉTRANGER, le standard n'atteint pas 5 % du max de la
    référence) obtient quand même SA fenêtre de lecture MS si
    son pic dépasse le seuil sur une autre λ. Détection PAR
    trace (seuil UV_SEUIL_REL du max DE la trace, cap 12 par
    trace), fusion des pics co-élus à ± UV_PICS_FUSION_MIN
    (même composé vu à plusieurs λ, hauteur max gardée), cap
    UV_PICS_MAX pics au total.
    66e — SEUIL SUR LA ZONE UTILE : le front de solvant
    (< SEUIL_SOLVANT_MIN) et la zone de ré-équilibration du
    gradient (zone_reeq si connue) sont des artefacts UV-only :
    leurs pics ne doivent pas écraser le seuil de détection.
    Un composé bien plus petit que le front (cas 83048-35-5
    GC7 29028 : UV dominé par le front à 1,5 min) restait
    SOUS les 5 % du max sur toutes les λ -> aucune fenêtre ->
    relecture complète. Le seuil de chaque trace est désormais
    le max de la zone UTILE ; les pics système restent
    détectés puis retirés par la logique existante."""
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
    """50e — défaut du DAD réel 2018 : des canaux à GAIN INVERSÉ
    DESCENDENT au sommet du pic (une absorbance négative au
    sommet est physiquement impossible — cf. spectre_uv_cube_u2,
    MÊME correctif appliqué ici aux TRACES). Pour chaque λ :
    ligne de base = MÉDIANE de la trace ; si l'écart MOYEN dans
    la fenêtre du pic (± fenetre min) est NÉGATIF, la trace est
    RETOURNÉE (v -> base + |v - base|). La pureté se calcule
    alors sur des traces exploitables — sans correctif, les
    lignes du composé restaient avec une pureté VIDE (cas réel
    catéchine : 20 lignes, λmax 270/249 dans la zone inversée
    240-373 nm -> moins de 5 points valides -> case muette).
    Retourne (traces corrigées, nb de traces retournées)."""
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
    UV_SRC_HYSTAR = None      # 1 fichier = 1 cube .u2 (pas d'héritage)
    traces_uv, offset_uv = trouver_chrom_uv(
        os.path.splitext(os.path.basename(fpath))[0])
    cube = None
    if not traces_uv:
        f_sql = None
        if os.path.isdir(fpath) and fpath.lower().endswith(".d"):
            f_cand = os.path.join(fpath, "chromatography-data.sqlite")
            if os.path.isfile(f_cand):
                f_sql = f_cand
        if f_sql is None:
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
    t_apex = t_sommet_min * (60.0 if echelle_s else 1.0) - offset_sec
    apex = max(a for _, a in serie)
    if apex <= 0:
        return None
    half = apex / 2.0
    i_apex = min(range(len(serie)), key=lambda k: abs(serie[k][0] - t_apex))
    lo = i_apex
    while lo > 0 and serie[lo][1] >= half:
        lo -= 1
    hi = i_apex
    while hi < len(serie) - 1 and serie[hi][1] >= half:
        hi += 1
    t1, t2 = serie[lo][0], serie[hi][0]
    if t2 - t1 < 1e-9:
        t1 = t2 = t_apex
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
# Formats Bruker/Dionex HyStar (magic #BFALCCHROM#), retro-ingenieres
# le 26/10/2026 sur les exports reels de la myricetine puis valides
# au byte pres : le .unt porte des chromatogrammes aux longueur
# d'onde CALIBREES (260/340 nm...) ; le .u2 porte le CUBE DAD
# complet (tous les canaux, un enregistrement par scan). Le .unt et
# le .u2 du meme run PARTAGENT la meme echelle de temps SANS
# decalage (pic myricetine a 9,5833 / 9,5825 min sur les deux).
MAGIC_HYSTAR = b"#BFALCCHROM#"


def _date_hystar(data, limite=65536):
    """Date d'acquisition (« AAAAMMJJhhmmss ») : premiere suite de
    14 chiffres ASCII dans le debut du fichier, sinon None."""
    for m in re.finditer(rb"[0-9]{14}", data[:limite]):
        if (m.start() == 0 or not data[m.start() - 1:m.start()]
                .isdigit()) and (m.end() >= len(data)
                                 or not data[m.end():m.end() + 1]
                                 .isdigit()):
            return m.group().decode("ascii")
    return None


def _trailer_hystar_ok(data, t):
    """True si un trailer de tableau HyStar est a l'offset t :
    double 1.0 a +24 et double -1.0 a +32 (le nombre de floats du
    tableau precedent, uint32, est lu a +20 par l'appelant)."""
    if t < 0 or t + 40 > len(data):
        return False
    return (data[t + 24:t + 32] == struct.pack("<d", 1.0)
            and data[t + 32:t + 40] == struct.pack("<d", -1.0))


def _nom_trace_uv_plausible(s):
    """True si s ressemble a un nom de trace HyStar : longueur
    d'onde (« 260.000000 ») ou TIC/EIC/BPC/SIM."""
    if "," in s and any(m in s for m in ("TIC", "EIC", "BPC", "SIM")):
        return True
    chiffres = s.replace(".", "").replace(",", "")
    if not (chiffres.isdigit() and len(s) >= 5):
        return False
    tete = s.split(".")[0].split(",")[0]
    return 1 <= len(tete) <= 3


def _lambda_du_nom(nom):
    """Longueur d'onde (float) si le nom de trace en est une
    (ex. « 260.000000 »), sinon None."""
    try:
        v = float(nom.split(",")[0])
    except ValueError:
        return None
    return v if 190.0 <= v <= 800.0 else None


def _axe_temps_uv(x):
    """True si x ressemble a un axe de temps en minutes : au moins
    97 % de points non decroissants, portee > 1 min."""
    if len(x) < 3:
        return False
    nb_ok = sum(1 for i in range(1, len(x)) if x[i] >= x[i - 1])
    return (nb_ok >= 0.97 * (len(x) - 1)
            and x[-1] - x[0] > 1.0 and x[-1] > 0.0)


def lire_traces_unt(fichier):
    """Lit les traces UV d'un chromatogramme HyStar .unt.
    Retourne (date, {lambda: [(t_min, valeur)...]}) : seules les
    traces portant un nom de longueur d'onde sont gardees (TIC,
    EIC, canaux aux... ignores). Lecture robuste : marche ARRIERE
    depuis la fin de fichier — les trailers donnent des comptes
    EXACTS, les tailles annoncees en entete sont parfois fausses.
    Structure : magic ; zone metadonnees (date = 14 chiffres ;
    descripteurs : nom plausible + double de liaison != 0 a
    name_off-24) ; puis paires de tableaux float32 LE [axe x]
    [valeurs y], chaque tableau suivi d'un trailer de 40 octets
    ([+20] uint32 N du tableau precedent, [+24] double 1.0,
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
    """Verifie qu'un enregistrement de cube .u2 commence a off :
    [u32 t_ms][u16 sz][u32 aux][donnees int16], periodique (meme
    sz, temps en ms) sur n_test enregistrements. GARDES contre
    les faux positifs (tables de pointeurs de l'en-tete, canaux
    plats du cube) : le PAS TEMPOREL doit etre court (1 a 10000
    ms : un scan DAD), QUASI UNIFORME (ecart des differences <=
    4 ms, jitter du firmware) et partir de t_ms ~ 0 (<= 2 pas).
    Retourne (period, nb_valeurs) ou None."""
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
    """Cherche la structure des enregistrements du cube DAD dans
    data (cf. lire_cube_u2) : retourne (offset, period,
    n_valeurs) ou None. Memes gardes que la lecture complete."""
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
    """Lit le cube DAD d'un fichier HyStar .u2 : un enregistrement
    par scan [u32 t_ms][u16 sz][u32 aux][valeurs int16]. Sur les
    donnees reelles les valeurs sont stockees en PAIRES DOUBLES
    (v, v) -> la valeur utile est le 1er membre de chaque paire
    (garde : si moins de 80 % de paires egales, tout est garde).
    ECHELLE LAMBDA VALIDÉE le 26/10/2026 au soir (voir
    _lambda0_cube_u2) : canal k (paires dedoublees) = 190 + k nm,
    190-380 nm réels (la table 210-400 de l'en-tête est la plage
    THEORIQUE de la méthode, PAS celle des canaux ; l'ancienne
    « calibration » par corrélation chromatographique était FAUSSE).
    Cette fonction ne retourne que la SOMME (elle sert a la
    detection « UV d'abord ») ; le SPECTRE complet est extrait par
    spectre_uv_cube_u2. Retourne (date, somme
    [(t_min, somme_des_canaux)...], n_scans, n_canaux, dedouble)."""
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


# Chemin du cube .u2 compagnon du fichier EN COURS d'analyse (None
# si aucun) : mis par charger_uv_hystar, utilisé pour extraire le
# SPECTRE UV COMPLET au sommet de chaque composé détecté
# (spectre_uv_cube_u2) — le .unt (2 longueurs d'onde seules) reste
# prioritaire pour les chromatogrammes, mais le .u2 porte le
# SPECTRE complet : c'est lui qui remplit uv_lambda_max (bandes
# multiples) et le mgf UV.
UV_SRC_HYSTAR = None

_U2_BRUT = [None]   # cache mono-fichier : chemin du cube en memoire

_U2_SPECTRE_DIAG = {}
                            # diagnostic du DERNIER spectre de cube
                            # .u2 (spectre_uv_cube_u2) : canaux
                            # RETOURNÉS (gain inversé, signe corrigé)
                            # et INSTABLES (exclus du spectre) —
                            # (lambda_bas, lambda_haut, n) ou None ;
                            # sert au journal et à la note du master


def _lire_cube_brut(chemin):
    """Lecture + detection de structure d'un cube .u2, avec cache
    mono-fichier : le spectre de chaque composé d'un même run
    relit le même cube (2 adduits = 2 lectures sinon). Retourne
    (data, offset, period, n_valeurs) ou (None,)*4."""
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
    """Longueur d'onde REELLE du 1er canal d'un cube .u2.
    CALIBRATION VALIDÉE le 26/10/2026 au soir sur le run réel de
    myricétine (Dionex DAD, méthode affichée 210-400 nm) : la
    table float32 de l'en-tête (210,0 ... 400,0, pas 1 nm) est la
    plage THÉORIQUE de la méthode, mais les 190 paires de canaux
    couvrent RÉELLEMENT 190-380 nm. Preuve par la physique du
    run : le spectre du pic de SOLVANT (MeOH/eau/acide formique)
    culmine vers 205-208 nm et tombe à zéro vers 236 nm — une
    coupure à 256 nm comme le voudrait la table est IMPOSSIBLE —
    et les 2 bandes du spectre de la myricétine tombent à 255 et
    374 nm (littérature : 256 et 375 nm). L'ancienne calibration
    par corrélation chromatographique cube vs .unt était une
    FAUSSE piste : deux traces du même pic corrèlent toujours,
    quelle que soit leur longueur d'onde. En-tête reconnu (f64) :
    +40 = 210.0 et +48 = 400.0 -> canaux lambda = 190 + k. En-tête
    inconnu -> repli sur la plage nominale de l'en-tête (le
    lambda_max est alors à VALIDER sur un spectre)."""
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
    """Résumé d'une liste de canaux du cube pour le diagnostic :
    (lambda_bas, lambda_haut, nb_canaux) ou None si vide. Les
    trous entre canaux ne sont pas développés — la note du
    master reste courte, le détail vit dans le journal."""
    if not canaux:
        return None
    ks = sorted(canaux)
    return (lam0 + ks[0] * pas_lam,
            lam0 + ks[-1] * pas_lam, len(ks))


def spectre_uv_cube_u2(chemin, t_min_cible, offset_sec):
    """SPECTRE UV COMPLET d'un cube HyStar .u2 au temps du composé
    (t_min_cible - offset UV) : moyenne des 9 scans autour du scan
    le plus proche (bruit du DAD ~ ±100 par canal), canaux
    dédoublonnés en paires (1 nm) ou bruts (0,5 nm), filtre MEDIAN
    (7) + MOYENNE (3) — bruit du DAD éliminé sans déplacer les
    bandes —, zone du solvant EXCLUE (lambda < UV_LAMBDA_SOLVANT
    MIN = 240 nm), longueurs d'onde réelles via _lambda0_cube_u2
    (190 + k). Canaux à GAIN INVERSÉ RETOURNÉS + canaux
    INSTABLES EXCLUS (défaut du DAD réel 2018, cf.
    UV_CUBE_FIABILITE_SEUIL et _U2_SPECTRE_DIAG). Retourne
    [(lambda, absorbance)...] (lambda croissants) ou None.
    C'est la réponse à l'exigence d'identification
    anti-isomères : le spectre complet (pas seulement
    lambda_max) entre dans la banque."""
    _U2_SPECTRE_DIAG.clear()
    data, off, period, nv = _lire_cube_brut(chemin)
    if data is None:
        return None
    nb_scans = (len(data) - off) // period
    if nb_scans < 10:
        return None
    # dédoublement : mêmes gardes que lire_cube_u2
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
    # scan le plus proche du temps cible (échelle de temps du cube)
    t_cible_ms = (t_min_cible - (offset_sec or 0.0) / 60.0) * 60000.0
    i_best, d_best = 0, None
    for r in range(nb_scans):
        t_ms = struct.unpack_from("<I", data, off + r * period)[0]
        d = abs(t_ms - t_cible_ms)
        if d_best is None or d < d_best:
            i_best, d_best = r, d
    # moyenne des 9 scans autour du scan choisi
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
    # DÉFAUT DU DAD RÉEL 2018 (découvert le 27/10/2026 sur le cube
    # de myricétine, preuve par le .unt calibré : unt 340 nm =
    # -0,79 x cube canal 340 nm, r = -0,999, amplitude conservée
    # à 2 % près) : des canaux du milieu du spectre ont un GAIN
    # PAR CANAL inversé (267-345 nm : ils DESCENDENT quand le
    # composé élue — une absorbance négative au sommet d'un pic
    # est physiquement impossible) ou erratique (343-364 nm :
    # ils suivent le pic dans le temps mais leur amplitude saute
    # de canal en canal). CORRECTION : ligne de base par canal
    # (médiane du run — le pic n'occupe qu'une petite fraction
    # des scans), canaux inversés RETOURNÉS (valeur = ligne de
    # base + |écart|), canaux INSTABLES EXCLUS du spectre (une
    # bande réelle est LISSE en longueur d'onde : un canal qui
    # s'écarte de la médiane de ses voisins gardés de plus de
    # UV_CUBE_FIABILITE_SEUIL du maximum est un canal défaillant,
    # pas une bande). Le diagnostic part dans _U2_SPECTRE_DIAG.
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
    # le test d'instabilité court sur TOUS les canaux (le flanc
    # d'une bande continue sous 240 nm : tronquer la fenêtre au
    # bord du solvant créerait un saut ARTIFICIEL qui mangerait
    # le flanc en cascade) — seuls les canaux >= 240 nm sont
    # retournés
    for _ in range(4):
        # itération par SNAPSHOT : les écarts d'une passe se
        # mesurent TOUS contre l'ensemble gardé de la passe
        # PRÉCÉDENTE puis s'appliquent d'un coup (l'exclusion
        # au fil de l'eau désymétrisait la fenêtre et laissait
        # survivre des canaux mutuellement défaillants)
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
                # bord du tableau : la fenêtre de voisins est
                # TRONQUÉE d'un côté — la médiane dérive sur le
                # flanc d'une bande RÉELLE (faux « instable » en
                # cascade, la bande 370 nm d'un cube sain perdait
                # son flanc 373-379) ; un canal de bord n'est pas
                # testable, il reste dans le spectre tel quel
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
    # canaux instables -> INTERPOLÉS entre les canaux gardés qui
    # les encadrent : un spectre TROUÉ fabrique des maxima
    # parasites au bord de chaque zone exclue (le voisin sain
    # devient un « sommet »), et une interpolation linéaire ne
    # peut JAMAIS dépasser ses ancrages -> un lambda_max ne
    # peut plus tomber dans une zone défaillante ; un trou au
    # BORD du spectre (pas d'ancrage d'un côté) reste exclu.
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
    # bruit du DAD (il alterne fortement d'un canal au suivant) :
    # filtre MEDIAN sur 7 canaux (élimine les pics parasites) puis
    # MOYENNE sur 3 (restitue le sommet réel des bandes) — validé
    # sur le run réel de myricétine : bandes 254/374 nm, zéro
    # maximum parasite (la moyenne seule laissait des épaules de
    # bruit à 352-367 nm). Fenêtres sur les canaux VALIDES
    # (gardés ou interpolés) uniquement : les valeurs exclues
    # ne contaminent plus les voisines.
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
    """Base de nom d'un export HyStar : extensions successives
    « .txt », « .unt », « .u2 » retirees (« run.txt.u2 » ->
    « run »)."""
    base = nom_fichier
    while True:
        racine, ext = os.path.splitext(base)
        if ext.lower() in (".txt", ".unt", ".u2") and racine:
            base = racine
        else:
            return base


def trouver_uv_hystar(fpath):
    """Cherche les exports UV HyStar compagnons du fichier
    analyse (meme base de nom) : DANS le dossier .d lui-meme
    (HyStar y ecrit l'UV : .unt/.u2 du meme nom, RIEN a deplacer —
    demande de Stephane 26/10 au soir ; dans un .d le .unt/.u2
    reste accepte MEME SI LE NOM DIFFERE : cas reel luteline
    27/10, « Luteolin_481-78-3_...unt » DANS « Luteolin_491-70-3_...d »
    — CAS errone a l'acquisition, .d renomme ensuite), puis dans
    le dossier du
    fichier, puis UV/chrom puis UV. Un .d compagnon du meme nom est
    aussi fouille (mode mzXML : toto.mzXML + toto.d/). Retourne
    [(chemin, est_cube_u2)] tries .unt d'abord (longueur d'onde
    calibrees), .u2 ensuite (cube)."""
    base = _base_uv_hystar(
        os.path.splitext(os.path.basename(fpath))[0]).lower()
    candidats = []
    d = os.path.dirname(os.path.abspath(fpath))
    dossiers, dossiers_d = [], set()
    # UV HyStar DANS le dossier .d analyse (acquisitions HyStar :
    # HyStar ecrit le .unt/.u2 compagnon a l'interieur du .d)
    if os.path.isdir(fpath):
        dossiers.append(os.path.abspath(fpath))
        dossiers_d.add(dossiers[0])
    # .d compagnon du meme nom (mode mzXML : toto.mzXML + toto.d/)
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
        # DANS un dossier .d, l'UV HyStar appartient a L'ANALYSE
        # du .d, meme si le nom ne correspond pas (cas reel
        # luteline 27/10 : « Luteolin_481-78-3_...22481.unt » DANS
        # « Luteolin_491-70-3_...22481.d » — CAS errone a
        # l'acquisition, le .d renomme ensuite) -> le .unt/.u2 de
        # nom different est accepte ; PAS les .txt (LCParms.txt,
        # NuGenesisTemplate.txt vivent aussi dans le .d).
        # AILLEURS, le nom doit correspondre : un .unt d'une
        # AUTRE analyse pose au meme niveau ne doit jamais etre
        # confondu avec le fichier analyse.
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
    """Charge l'UV natif HyStar compagnon du fichier analyse :
    .unt -> {260.0: pts, ...} (longueur d'onde calibrees) ;
    .u2  -> {0: somme des canaux} (trace SANS longueur d'onde :
    cle 0, le pipeline l'utilise via « sum of traces » ; les
    canaux du cube n'ont pas d'echelle lambda fiable). Le chemin du
    cube .u2 est AUSSI memorise dans UV_SRC_HYSTAR (même si le
    .unt est prioritaire pour les chromatogrammes) : le SPECTRE UV
    COMPLET de chaque composé sera extrait du cube (190-380 nm,
    calibration validée le 26/10/2026). Retourne
    (traces, offset_sec) ou None."""
    global UV_SRC_HYSTAR
    UV_SRC_HYSTAR = None
    candidats = trouver_uv_hystar(fpath)
    # chemin du .u2 connu AVANT de boucler : le .unt (prioritaire)
    # est teste en premier et sortira avant d'avoir vu le .u2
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
    """UV D'ABORD : pic UV retenu pour le RT d'une cible — le pic
    UV DETECTE le plus proche du XIC MS s'il est a <= tolerance_min
    (defaut FENETRE_ANCRAGE_MIN), sinon le pic MAJEUR
    (comportement historique)."""
    if pics_uv:
        if tolerance_min is None:
            tolerance_min = FENETRE_ANCRAGE_MIN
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


def date_acquisition_fichier(fpath):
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
    """13e correctif (demande de Stéphane 27/10/2026 sur son
    registre réel : « Pas la peine de lier avec la version du
    script ou le moment où il a tourné. C'est mieux de lier avec
    la date (jour-mois-année) d'acquisition des fichiers ») :
    DATE D'ACQUISITION des fichiers du run — lue comme la
    colonne date_acquisition du master (startTimeStamp du
    mzXML, sinon date du fichier) — DÉDOUBLÉE, TRIÉE, au format
    JOUR-MOIS-ANNÉE (ex. « 13-12-2017 »), plusieurs dates
    rejointes par « + ». Le registre des méthodes LC
    (standards_bank_methods.csv) est maintenant LIÉ à cette
    date, PLUS au moment du run ni à la version du script."""
    dates = []
    for fpath in fichiers:
        d, _src = date_acquisition_fichier(fpath)
        if d and len(d) >= 10 and d not in dates:
            dates.append(d)
    dates.sort()
    return " + ".join(
        "%s-%s-%s" % (d[8:10], d[5:7], d[:4]) for d in dates)


def decode_echappements_xml(texte):
    # hystar.method Thermo/Chromeleon : le programme
    # chromatographique réel est un texte XML ÉCHAPPÉ dans
    # l'attribut Parameter de <ExtendedParameters> (15e
    # correctif — fichier 21814.m réel de Stéphane :
    # &lt; &gt; &quot; &#xD;&#xA;).
    t = texte.replace("&#xD;&#xA;", " ")
    t = t.replace("&#xD;", " ").replace("&#xA;", " ")
    t = t.replace("&lt;", "<").replace("&gt;", ">")
    t = t.replace("&quot;", '"')
    return t.replace("&amp;", "&")


def extraire_temperature_chromeleon(texte):
    # Température de FOUR du programme Chromeleon décodé :
    # « ColumnOven.Temperature.Nominal = 45.0 [°C] ». Les valeurs
    # entières sont normalisées (45.0 -> « 45 °C »).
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
    # Flux du TimeTable HyStar (non échappé) : premier TableValues
    # du TimeTable FlowRate (21814.m réel : 0.5 mL/min).
    m = re.search(r'<TimeTable\s+Function="FlowRate"[^>]*>\s*'
                  r'<TableValues\s+Value="([0-9]+(?:[.,][0-9]+)?)"',
                  texte)
    return ("%s mL/min" % m.group(1)) if m else ""


def extraire_gradient_chromeleon(texte):
    # Gradient du programme Chromeleon DÉCODÉ : lignes
    # « <temps> \t commandes » ; la colonne temps porte 3
    # décimales (les parasites type « ReadyToRun = 1 » sont
    # éliminés car non suivis d'une tabulation) ; TOUS les
    # points EXACTS sont listés, %B répétés compris (16e
    # correctif — demande de Stéphane : « il me faut les valeurs
    # exactes, genre 17.1 min » — le plateau 60 %B de 15 à 17 min
    # et le retour 5 %B à 19,01 puis 22 min se voient maintenant).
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
    return ("%s mL/min" % m.group(1)) if m else ""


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
    return extraire_gradient_chromeleon(texte)


def extraire_temperature_methode(texte):
    # Température de COLONNE (demande de Stéphane 27/10/2026 :
    # registre factuel des paramètres LC — un nom de méthode
    # réutilisé avec des paramètres différents décale les RT sans
    # prévenir). Motifs colonne en priorité ; repli générique.
    for pat in (r"\bColumnTemperature\b\s*[=:]\s*\"([0-9]+[.,][0-9]+|\s*[0-9]+)\"",
                r"\bColumnTemperature\b[^>]*\bValue\s*=\s*\"([0-9]+(?:[.,][0-9]+)?)\"",
                r"<ColumnTemperature\b[^>]*>\s*([0-9]+(?:[.,][0-9]+)?)\s*",
                r"<\w*[Tt]emperature\w*\b[^>]*\bValue\s*=\s*\"([0-9]+(?:[.,][0-9]+)?)\""):
        m = re.search(pat, texte)
        if m:
            return "%s °C" % m.group(1).replace(",", ".")
    return extraire_temperature_chromeleon(
        decode_echappements_xml(texte))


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
    # Méthode CHROMATOGRAPHIQUE d'une méthode LC : IGNORE le code
    # de SÉRIE en tête du nom (« 240219B_LCMS_... » -> « LCMS_... »
    # — le préfixe « 240219B » identifie la série d'acquisition,
    # PAS la chromatographie). Un résumé décodé « flux ; colonne ;
    # gradient » est retourné TEL QUEL (séparateur " ; "). La
    # moyenne de RI de la synthèse compare cette valeur : deux
    # acquisitions de MÊME chromatographie (séries différentes,
    # polarités POS/NEG différentes) restent moyennées.
    if " ; " in m:
        return m
    if "_" in m:
        tete, reste = m.split("_", 1)
        if tete and tete[0].isdigit():
            return reste
    return m


def code_methode_courte(m):
    """50e — code COURT d'une famille de méthode chromatographique
    (étiquette lisible de la colonne RT_by_method de la synthèse) :
    bornes du gradient + durée. « flow 0.5 mL/min ; gradient
    0.000 min 5.0 %B, ... 22.000 min 5.0 %B » -> « 5-60%B/22min » ;
    repli = méthode tronquée à 24 caractères. Deux méthodes de
    MÊME famille (séries 21811/22486, dossiers différents) donnent
    le MÊME code — le code de SÉRIE du nom LC est ignoré, comme
    dans methode_chromato."""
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
    # repli : 24 premiers caractères UTILES (séparateurs
    # compressés) — JAMAIS « mL/min » ni un nom LC brut long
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
    """Troncature d'affichage (31e) : les alertes du registre
    restent lisibles même avec un gradient de 8 points."""
    t = str(txt or "")
    return t if len(t) <= n else t[:n] + "..."


def valeur_sans_unite(txt):
    """Valeur NUMÉRIQUE seule (31e correctif, demande de Stéphane :
    « Tu peux mettre la valeur uniquement sans unités ») :
    « 0.300 mL/min » -> « 0.300 », « 45 °C » -> « 45 ». Une valeur
    déjà nue (ou vide) est renvoyée telle quelle. Le gradient
    garde son texte complet (ce n'est PAS une valeur unique)."""
    if not txt:
        return ""
    m = re.match(r"\s*(-?[0-9]+(?:[.,][0-9]+)?)",
                 str(txt).strip())
    return m.group(1).replace(",", ".") if m else str(txt).strip()


def _est_nom_chromato(tok):
    """Un « token » ressemble à un NOM DE MÉTHODE CHROMATOGRAPHIQUE
    (31e) : au moins 3 segments « _ » ET un indice
    chromatographique (lcms, lc isolé, C18/C8/C12 ou une marque de
    colonne). Garde anti-faux-positifs : un paramètre d'appareil
    (« FlowRate », « hystar.method ») ne ressemble pas à un nom."""
    t = (tok or "").strip().strip("\"'")
    if t.count("_") < 3:
        return False
    b = t.lower()
    return ("lcms" in b
            or re.search(r"(^|[_.-])lc([_.-]|$)", b)
            or any(m.lower() in b for m in MOTIFS_COLONNE))


def extraire_nom_chromato(texte, dossier=""):
    """NOM DE LA MÉTHODE CHROMATOGRAPHIQUE (31e correctif, demande
    de Stéphane : « ajouter une colonne avec le nom de la méthode
    chromatographique ») : le plus long token chromatographique du
    TEXTE du .method (ex le <MethodName> d'un programme Chromeleon :
    « 160608b_lcms_thermo_acclaim_c18_150-21-22uv ») ou des NOMS DE
    FICHIERS / SOUS-DOSSIERS du dossier .m. Vide si rien de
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
    """COLONNE déduite du NOM de méthode chromatographique (31e,
    demande de Stéphane : « amender la colonne "colonne" avec les
    infos que tu as trouvées dans le nom de la méthode ») :
    « 160608b_lcms_thermo_acclaim_c18_150-21-22uv » -> « Acclaim
    C18 150 x 2.1 mm 2.2 um » (marque + type + dimensions
    « longueur-ID-particule » : 150-21-22 = 150 mm, 2.1 mm, 2.2
    um — la décimale est portée par le nom). Vide si le nom ne
    contient pas les trois dimensions."""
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
    """(flow, gradient, four) décodés d'un ANCIEN résumé
    « parameters » du registre (migration 31e des formats 5/6/7
    colonnes) : le PREMIER gradient compte SEUL — l'ancien résumé
    dupliquait le gradient (« ... ; gradient X ; gradient X ;
    column temp 45 °C »), la duplication disparaît (demande de
    Stéphane : « enlever la duplication concernant le gradient »).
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
    """FICHE FACTUELLE de la méthode LC du dossier (demande de
    Stéphane 27/10/2026) : nom du dossier .m + température de
    colonne, EN PLUS du résumé flow/column/gradient décodé par
    lire_methode. Alimente le REGISTRE des méthodes LC
    (standards_bank_methods.csv) : un NOM de méthode réutilisé
    avec des PARAMÈTRES différents doit être SIGNALÉ — la
    chromatographie aurait changé sous le même nom et les RT
    dériveraient sans explication. Retour (nom, température,
    colonne, flux, manuelle) — 11e correctif : type/dimensions
    de colonne et flux alimentent les colonnes EXPLICITES
    column;flow du registre standards_bank_methods.csv ;
    14e correctif : quand le .m ne contient PAS un paramètre
    lisible (colonne/flux/température), la constante MANUELLE
    correspondante du haut du script est utilisée (drapeau
    manuelle=True, ex méthode Thermo/Chromeleon 21814.m).
    15e correctif : le programme Chromeleon ÉCHAPPÉ du
    hystar.method est DÉCODÉ -> température de four, flux et
    gradient extraits AUTOMATIQUEMENT (21814.m réel : 45 °C,
    0.5 mL/min, 0.000 min 5.0 %B puis 15.000 min 60.0 %B) ;
    le gradient est le 6e élément du retour ; 31e correctif : le
    NOM DE MÉTHODE CHROMATOGRAPHIQUE (MethodName du programme
    Chromeleon, ou nom de fichier/sous-dossier du dossier .m)
    est DÉCODÉ et devient le 7e élément du retour ; la COLONNE
    est DÉDUITE du nom (160608b_lcms_thermo_acclaim_c18_150-21-
    22uv -> Acclaim C18 150 x 2.1 mm 2.2 um) AVANT la constante
    manuelle ; le décodage du nom ne compte PAS comme paramètre
    manuelle."""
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
    # 31e : la colonne vient du .m, PUIS du NOM de méthode
    # chromatographique décodé, PUIS de la constante manuelle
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
            nom_chromato)


def enregistrer_methode(dossier, methode_txt, etat_meth,
                        nom_methode, temperature,
                        colonne="", flux="", gradient="",
                        nom_chromato=""):
    """REGISTRE FACTUEL des méthodes LC (demandes de Stéphane
    27-28/10/2026 ; 31e correctif : « amender la colonne "colonne"
    avec les infos que tu as trouvées dans le nom de la méthode,
    ajouter une colonne avec le nom de la méthode chromatographique,
    enlever les dates d'acquisition des fichiers, mettre "gradient"
    dans le titre de l'avant-dernière colonne et "Oven temperature
    (°C)" dans le titre de la dernière, la valeur uniquement sans
    unités, enlever la duplication concernant le gradient ») : une
    ligne par méthode dans standards_bank_methods.csv, 10 colonnes
    data_folder;method_folder;chromatographic_method;method_code;
    column;flow;gradient;Oven temperature (°C);solvents;
    acquisition_date — VALEURS SANS UNITÉS (« 0.5 »,
    « 45 »), gradient UNE SEULE fois (l'ancien résumé le
    dupliquait), PLUS de date d'acquisition (elles restent datées
    dans le master et le report). RÉTRO-COMPATIBLE : les 3 ANCIENS
    formats (5 colonnes h-k « timestamp;... », 7 colonnes l-m,
    6 colonnes n-e « acquisition_date;... ») sont MIGRÉS au
    premier run — entête réécrite, dates abandonnées, flux /
    gradient / four DÉCODÉS de l'ancien résumé (le PREMIER
    gradient compte : la duplication disparaît), lignes
    IDENTIQUES fusionnées (les anciens doublons ne différaient que
    par leurs dates) ; le nom chromatographique et la colonne des
    anciennes lignes restent VIDES (inconnus du fichier — un run
    avec le vrai dossier .m les porte). IDEMPOTENT : un re-run de
    la MÊME méthode n'ajoute AUCUNE ligne (registre inchangé octet
    pour octet). ALERTES champ par champ contre la ligne la plus
    RÉCENTE du même nom de dossier .m puis du même dossier de
    données : (1) le nom du dossier .m a déjà été vu avec
    d'AUTRES paramètres (méthode écrasée sur l'instrument -> RT
    décalés) ; (2) ce dossier de données avait déjà été traité
    avec une AUTRE méthode LC. Les causes [CHROMATO:] / [COLUMN:]
    / [FLOW:] / [GRADIENT:] / [OVEN:] n'apparaissent que si les
    DEUX valeurs sont NON VIDES et DIFFÉRENTES : un simple
    ENRICHISSEMENT (l'ancienne ligne ne connaissait pas la
    valeur) n'alerte PAS. Le registre ne fait JAMAIS échouer un
    run. 60e correctif (30/10/2026, demande de Stéphane après
    son run « reparti de zéro » : les 356 lignes M1 — dossiers
    171213/180112 acquis en 2017-2018 — étaient toutes datées
    27-28/10/2026, et les blocs M2 portaient des dates par
    lots 2020-2024 : la date lue du mzXML/du fichier est la
    date de CONVERSION, pas celle de l'injection) : 10e colonne
    acquisition_date — JAMAIS remplie par le script (elle
    resterait fausse), AMENDEMENT MANUEL au format AAAA-MM-JJ,
    CONSERVÉE d'un run à l'autre (les re-runs n'écrivent JAMAIS
    dessus), reprise par le master/la synthèse/le report via
    date_registre_dossier."""
    alertes = []
    if not (methode_txt or temperature or nom_methode):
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
                # gradient et four DÉCODÉS du résumé ; nom chromato
                # et colonne inconnus (vides) ; timestamp/version
                # abandonnés
                r_flux, r_grad, r_four = _decouper_resume(
                    ";".join(c[3:-1]))
                corps.append([c[1], c[2], "", "", "",
                              r_flux, r_grad, r_four, SOLVANTS_LC])
            elif lignes[0] == entete_7 and len(c) >= 7:
                # ancien format 7 colonnes (versions l-m) :
                # column/flow conservés, gradient/four décodés du
                # résumé, timestamp/version abandonnés
                r_flux, r_grad, r_four = _decouper_resume(
                    ";".join(c[5:-1]))
                corps.append([c[1], c[2], "", "",
                              c[3],
                              valeur_sans_unite(c[4]) or r_flux,
                              r_grad, r_four, SOLVANTS_LC])
            elif lignes[0] == entete_6 and len(c) >= 6:
                # format 6 colonnes (versions n-e) : date
                # d'acquisition ABANDONNÉE (31e), flux sans unité,
                # gradient/four décodés du résumé (PREMIER
                # gradient -> la duplication disparaît)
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
        # lignes IDENTIQUES fusionnées (les anciens doublons ne
        # différaient que par leurs dates, supprimées)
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
                    flux_v, gradient, four_v, SOLVANTS_LC, ""]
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
    """60e correctif (30/10/2026) : date d'acquisition VRAIE
    amendée À LA MAIN dans la colonne acquisition_date du
    registre standards_bank_methods.csv (format AAAA-MM-JJ,
    jamais remplie automatiquement — la date du mzXML/des
    fichiers d'une vieille série reconvertie est la date de
    CONVERSION, pas celle de l'injection) : la DERNIÈRE ligne
    du dossier de données avec une valeur non vide gagne, les
    lignes du master, la synthèse et la ligne « Acquisition
    date(s): » du report la reprennent ; vide -> comportement
    inchangé (date du mzXML, sinon date du fichier)."""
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
            # 38e correctif : les étalons RI sont des composés
            # CONNUS (parabènes, m/z théoriques) — seule l'ancre RT
            # compte : lecture MS1 SEULE, les spectres MS2 du
            # fichier ne sont pas décodés (gain de temps majeur
            # sur la série RI_Standards).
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
    """Lecture des blocs MS (BEGIN IONS...END IONS) d'un MGF :
    dict {FEATURE_ID: lignes du bloc} — même principe que
    lire_uv_mgf (le FEATURE_ID contient déjà le n° d'analyse)."""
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
    """AMENDEMENT du MGF MS — la source MS de la banque doit être
    INCRÉMENTÉE, pas reconstruite (demande de Stéphane
    27/10/2026 : « c'est essentiel d'amender le mgf MS, c'est la
    source MS de la banque de données »). Les nouveaux blocs du
    run sont APPENDUS pendant le run ; à la fin, la DERNIÈRE
    occurrence de chaque FEATURE_ID gagne (une analyse
    re-mesurée REMPLACE ses anciens blocs) et les spectres des
    analyses des AUTRES dossiers — non re-mesurées — sont
    CONSERVÉS (même logique que le MGF UV). Retour le nombre de
    blocs, 0 si échec (le run ne meurt jamais)."""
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


def est_compose_librairie(noms, inchikey, cles_master,
                           iupac_gnps=False):
    """Vrai si le record public est dans le périmètre : FLAVONOÏDE
    (FLAVONOID_MOTIFS) ou POLYAMINE (POLYAMINE_MOTIFS) par motif
    dans l'un des noms, OU InChIKey déjà présent dans la banque
    (les spectres publics des composés MESURÉS sont gardés aussi
    — utiles au matching — mais sans ligne master dédiée).
    iupac_gnps (source GNPS) : les flavonoïdes GNPS sont nommés en
    IUPAC -> motifs GNPS_IUPAC_MOTIFS (43e correctif)."""
    txt = " ".join(noms).lower()
    if iupac_gnps:
        if any(motif in txt for motif in
               ("isoflav", "flavanon", "flavan-3-ol",
                "anthocyan", "chalcone", "aurone")):
            return True
        if ("phenyl" in txt
                and any(motif in txt
                        for motif in GNPS_IUPAC_MOTIFS)):
            return True
    if any(motif in txt for motif in FLAVONOID_MOTIFS):
        return True
    if any(motif in txt for motif in POLYAMINE_MOTIFS):
        if not any(ex in txt for ex in POLYAMINE_EXCLUSIONS):
            return True
    return bool(inchikey) and inchikey in cles_master


def genericiser_sucre(nom):
    """Retourne (nom_generique, modifie). Le MS SEUL ne distingue
    PAS les sucres isomères (glucose vs galactose vs mannose :
    même perte de 162,0 Da, MS2 identique) ni les diholosides
    isomères — les noms venant de la librairie publique sont
    DÉGRADÉS en classes génériques (hexoside, pentoside,
    deoxyhexoside, hexuronide, compositions) tant que la nature
    du sucre n'est pas FIXÉE par UV + RT/RI. L'InChIKey et le
    SMILES restent EXACTS (identité chimique du record MassBank
    conservée) ; le nom d'origine est gardé en note et dans le
    MGF (NAME_ORIGINAL). Casse de la 1re lettre préservée."""
    if not nom:
        return nom, False
    res, modifie = nom, False
    for source, cible in SUCRES_GENERIQUES:
        if re.search(source, res, re.IGNORECASE):
            res = re.sub(source, cible, res, flags=re.IGNORECASE)
            modifie = True
    if modifie and nom[:1].isupper() and res[:1].islower():
        res = res[:1].upper() + res[1:]
    return res, modifie


def _garder_record_librairie(rec, cles_master, source="MassBank"):
    """Filtres du record public : MS2, >= LIBRAIRIE_MIN_PICS pics,
    précurseur (m/z + adduit) et périmètre flavonoïdes/polyamines.
    Règle d'ionisation PAR SOURCE (vérifiée en réel le 28/10/2026) :
    MassBank/GNPS exigent « ESI » dans l'instrument ; MoNA (LC et GC
    mélangés) exclut seulement les records GC. L'InChIKey n'est PLUS
    exigé : un record GNPS/MoNA sans clé reste un spectre MATCHABLE
    (bloc MGF-only, PAS de ligne master)."""
    instr = (rec.get("instrument_type") or "").upper()
    if source == "MoNA":
        ion_ok = "GC" not in instr
    else:
        ion_ok = "ESI" in instr
    return bool(
        rec.get("peaks")
        and rec.get("precursor_mz") and rec.get("precursor_type")
        and len(rec["peaks"]) >= LIBRAIRIE_MIN_PICS
        and ion_ok
        and (rec.get("spectrum_type") or "MS2").upper() == "MS2"
        and est_compose_librairie(
            rec["noms"], rec.get("inchikey") or "", cles_master,
            iupac_gnps=(source == "GNPS")))


def parser_msp_librairie(path, cles_master):
    """Parseur du MSP NIST de MassBank : un record par « Name: »,
    champs simples, pics après « Num Peaks: » jusqu'à la ligne
    vide suivante. Ne RETIENT que les spectres MS2 ESI du
    périmètre flavonoïdes/polyamines (via _garder_record_librairie).
    Générateur de dicts."""
    rec = None
    en_pics = False
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for ligne in f:
            s = ligne.strip()
            if s.startswith("Name:"):
                if rec is not None and _garder_record_librairie(
                        rec, cles_master):
                    yield rec
                rec = {"noms": [], "peaks": []}
                rec["noms"].append(s.partition(":")[2].strip())
                rec["name"] = rec["noms"][0]
                en_pics = False
                continue
            if rec is None:
                continue
            if en_pics:
                if not s:
                    en_pics = False
                    continue
                parties = s.split()
                if len(parties) >= 2:
                    try:
                        rec["peaks"].append(
                            (float(parties[0]), float(parties[1])))
                    except ValueError:
                        pass
                continue
            if not s or ":" not in s:
                continue
            cle, _, val = s.partition(":")
            cle = cle.strip().lower().replace(" ", "_")
            val = val.strip()
            if cle == "num_peaks":
                en_pics = True
            elif cle == "name":
                rec["noms"].append(val)
                rec["name"] = val
            elif cle == "synon":
                rec["noms"].append(val)
            elif cle == "db#":
                rec["accession"] = val
            elif cle == "inchikey":
                rec["inchikey"] = val
            elif cle == "smiles":
                rec["smiles"] = val
            elif cle == "formula":
                rec["formula"] = val
            elif cle in ("exact_mass", "exactmass"):
                try:
                    rec["exact_mass"] = float(val)
                except ValueError:
                    pass
            elif cle in ("precursor_type", "precursortype"):
                rec["precursor_type"] = val
            elif cle in ("precursor_mz", "precursormz"):
                try:
                    rec["precursor_mz"] = float(val)
                except ValueError:
                    pass
            elif cle == "ion_mode":
                rec["polarity"] = ("NEG" if "NEG" in val.upper()
                                   else "POS")
            elif cle in ("collision_energy", "collisionenergy"):
                rec["ce"] = val
            elif cle == "instrument_type":
                rec["instrument_type"] = val
            elif cle == "instrument":
                rec["instrument"] = val
            elif cle in ("ms_type", "mstype", "spectrum_type"):
                rec["spectrum_type"] = val.upper()
        if rec is not None and _garder_record_librairie(
                rec, cles_master):
            yield rec


def _adduit_gnps(nom):
    """Adduit d'un record GNPS : les noms des MGF GNPS finissent
    souvent par un suffixe « M+H », « M+Na »... (ex. « SPERMIDINE
    M+H ») — sinon l'adduit est déduit de la polarité ([M+H]+ /
    [M-H]-). Retourne une chaîne (jamais None)."""
    m = re.search(r"M[+-][A-Za-z0-9]+$", (nom or "").replace(" ", ""))
    if m:
        return "[%s]" % m.group(0)
    return "[M+H]+"


def parser_mgf_gnps(path, cles_master):
    """Parseur des MGF GNPS (NIH natural products, CC0) : un
    bloc par BEGIN IONS, pics SÉPARÉS PAR TABULATION, adduit
    déduit du suffixe du nom (ou de la polarité), SPECTRUMID =
    accession. Les records GNPS n'ont généralement PAS
    d'InChIKey -> spectres MGF-only, PAS de ligne master. Ne
    retient que les spectres du périmètre (ESI par défaut).
    Générateur de dicts (source=GNPS)."""
    rec = None
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for ligne in f:
            s = ligne.rstrip("\r\n")
            if s.startswith("BEGIN IONS"):
                rec = {"noms": [], "peaks": [], "source": "GNPS",
                       "instrument_type": "ESI",
                       "spectrum_type": "MS2"}
                continue
            if s.startswith("END IONS"):
                if rec is not None:
                    add = _adduit_gnps(rec.get("name"))
                    if not re.search(r"M[+-]", add) \
                            and not rec.get("polarity"):
                        add = "[M+H]+"
                    rec["precursor_type"] = add
                    if not rec.get("polarity"):
                        rec["polarity"] = ("NEG" if "-" in add
                                           else "POS")
                    if _garder_record_librairie(
                            rec, cles_master, source="GNPS"):
                        yield rec
                rec = None
                continue
            if rec is None:
                continue
            if "=" in s:
                cle, _, val = s.partition("=")
                cle = cle.strip().upper()
                val = val.strip()
                if cle == "NAME":
                    rec["noms"].append(val)
                    rec["name"] = val
                elif cle == "SPECTRUMID":
                    rec["accession"] = val
                elif cle == "SMILES":
                    rec["smiles"] = val
                elif cle == "FORMULA":
                    rec["formula"] = val
                elif cle == "IONMODE":
                    rec["polarity"] = ("NEG" if "NEG" in
                                       val.upper() else "POS")
                elif cle == "PRECURSORMZ":
                    try:
                        rec["precursor_mz"] = float(val)
                    except ValueError:
                        pass
                elif cle == "PEPMASS":
                    # GNPS réel : le précurseur est dans PEPMASS
                    # (PRECURSORMZ est ABSENT des MGF de
                    # external.gnps2.org — vérifié le 28/10/2026),
                    # parfois suivi d'une intensité « mz intensité »
                    if "precursor_mz" not in rec:
                        try:
                            rec["precursor_mz"] = float(
                                val.split()[0])
                        except (ValueError, IndexError):
                            pass
                elif cle in ("INCHIKEY", "INCHIAUX"):
                    if val and not val.upper().startswith("N/A"):
                        rec["inchikey"] = val
            elif "\t" in s:
                parties = s.split("\t")
                if len(parties) >= 2:
                    try:
                        rec["peaks"].append(
                            (float(parties[0]), float(parties[1])))
                    except ValueError:
                        pass


def parser_mona_records(records, cles_master):
    """Parseur des records JSON de l'API REST MoNA — structure
    RÉELLE vérifiée en direct le 28/10/2026 (source=MoNA) :
    library = OBJET {library, description, link}, compound =
    LISTE de composés (inchiKey au NIVEAU COMPOSÉ, pas dans
    metaData), polarité = metaData « ionization mode »
    positive/negative, accession = id (monaId absent) sinon
    l'objet splash. LIBRARY = origine FINE : Vaniya/Fiehn NPL,
    MSnLib, MassBank, GNPS... ; InChIKey rarement présent ->
    spectres MGF-only. Records IN-SILICO exclus (tag dans la
    librairie/le nom), GC exclus par _garder_record_librairie.
    Générateur de dicts."""
    for ent in records or []:
        rec = {"source": "MoNA", "noms": [], "peaks": [],
               "spectrum_type": "MS2"}
        lib = ent.get("library")
        if isinstance(lib, dict):
            rec["library"] = (lib.get("library")
                              or lib.get("description")
                              or "").strip()
        elif lib:
            rec["library"] = str(lib).strip()
        else:
            rec["library"] = ""
        acc = (ent.get("monaId") or ent.get("id") or "")
        if not acc and isinstance(ent.get("splash"), dict):
            acc = ent["splash"].get("splash") or ""
        rec["accession"] = str(acc).strip()
        compos = ent.get("compound") or []
        if isinstance(compos, dict):
            compos = [compos]
        for comp in compos:
            if not isinstance(comp, dict):
                continue
            ik = (comp.get("inchiKey") or "").strip()
            if ik and not rec.get("inchikey"):
                rec["inchikey"] = ik
            for n in comp.get("names") or []:
                nm = ((n.get("name") or "").strip()
                      if isinstance(n, dict)
                      else str(n).strip())
                if nm:
                    rec["noms"].append(nm)
        rec["name"] = rec["noms"][0] if rec["noms"] else ""
        for md in ent.get("metaData") or []:
            nm = (md.get("name") or "").strip().lower()
            v = (md.get("value") or "").strip()
            if nm == "inchi key":
                if not rec.get("inchikey"):
                    rec["inchikey"] = v
            elif nm == "ionization mode":
                rec["polarity"] = ("NEG" if "neg" in v.lower()
                                   else "POS")
            elif nm in ("instrument", "instrument type"):
                rec["instrument_type"] = v
            elif nm in ("precursor m/z", "precursor mass"):
                try:
                    rec["precursor_mz"] = float(v)
                except ValueError:
                    pass
            elif nm == "precursor type":
                rec["precursor_type"] = v
            elif nm in ("polarity", "ion mode"):
                rec["polarity"] = ("NEG" if "NEG" in v.upper()
                                   else "POS")
            elif nm == "ms level":
                rec["spectrum_type"] = v.upper()
            elif nm == "collision energy":
                rec["ce"] = v
            elif nm == "smiles":
                rec["smiles"] = v
            elif nm == "molecular formula":
                rec["formula"] = v
            elif nm == "exact mass":
                try:
                    rec["exact_mass"] = float(v)
                except ValueError:
                    pass
        spec = ent.get("spectrum")
        if isinstance(spec, str):
            for tok in spec.split():
                mz, _, it = tok.partition(":")
                try:
                    rec["peaks"].append((float(mz), float(it)))
                except ValueError:
                    pass
        if not rec.get("precursor_type") and rec.get("precursor_mz"):
            rec["precursor_type"] = ("[M+H]+"
                                     if rec.get("polarity") == "POS"
                                     else "[M-H]-")
        txt = (rec["library"] + " " + " ".join(rec["noms"])).lower()
        if "in-silico" in txt or "in silico" in txt:
            continue
        if _garder_record_librairie(rec, cles_master, source="MoNA"):
            yield rec


def telecharger_gnps(avancement=None):
    """Télécharge UNE SEULE FOIS les MGF GNPS (NIH natural
    products, CC0 — URLs directes vérifiées le 28/10/2026) dans
    le cache %TEMP% ; retourne la liste des chemins locaux (les
    fichiers déjà présents sont réutilisés) ou [] si rien."""
    chemins = []
    try:
        os.makedirs(LIBRAIRIE_CACHE, exist_ok=True)
    except OSError:
        return []
    for asset in GNPS_ASSETS:
        dest = os.path.join(LIBRAIRIE_CACHE, asset)
        try:
            if (os.path.exists(dest)
                    and os.path.getsize(dest) > 10 ** 5):
                chemins.append(dest)
                continue
        except OSError:
            continue
        try:
            req = urllib.request.Request(
                GNPS_BASE + urllib.parse.quote(asset), headers={
                    "User-Agent": "standards_bank_extraction/%s"
                                  % VERSION_SCRIPT})
            part = dest + ".part"
            with urllib.request.urlopen(req, timeout=60) as rep, \
                    open(part, "wb") as f:
                while True:
                    chunk = rep.read(1 << 18)
                    if not chunk:
                        break
                    f.write(chunk)
            os.replace(part, dest)
            chemins.append(dest)
        except Exception:
            try:
                os.remove(dest + ".part")
            except OSError:
                pass
            dire('  ! GNPS %s unavailable this run' % asset)
    return chemins


def collecter_mona(avancement=None):
    """Récolte UNE SEULE FOIS les spectres MoNA du périmètre (UNE
    requête par motif FLAVONOID_MOTIFS+POLYAMINE_MOTIFS, API REST
    spring-filter testée le 28/10/2026) ; cache mona_records.json
    dans %TEMP% (molFile strippé avant écriture). Retourne la
    liste des records JSON ou [] — JAMAIS d'exception."""
    try:
        os.makedirs(LIBRAIRIE_CACHE, exist_ok=True)
    except OSError:
        return []
    cache = os.path.join(LIBRAIRIE_CACHE, "mona_records.json")
    try:
        if (os.path.exists(cache)
                and os.path.getsize(cache) > 10 ** 3):
            with open(cache, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return data
    except (OSError, ValueError):
        pass
    records = []
    motifs_passes = []
    premier = True
    for motif in FLAVONOID_MOTIFS + POLYAMINE_MOTIFS:
        recs_motif = None
        for essai in range(MONA_TENTATIVES):
            page_recs = []
            ok = True
            for page in range(MONA_PAGES):
                url = MONA_API % (urllib.parse.quote(motif),
                                  MONA_TAILLE, page)
                txt = requete_url(url, source="MoNA",
                                  tentatives=1)
                if not txt:
                    ok = False
                    break
                try:
                    page_json = json.loads(txt)
                except ValueError:
                    ok = False
                    break
                if not isinstance(page_json, list):
                    ok = False
                    break
                page_recs.extend(page_json)
                if len(page_json) < MONA_TAILLE:
                    break
            if ok:
                recs_motif = page_recs
                break
            time.sleep(MONA_PAUSE)
        if recs_motif is None:
            # SERVEUR TOTALEMENT INJOIGNABLE dès le PREMIER motif
            # (hors-ligne) : abandon net, comme avant — sinon un
            # motif défaillant (ex. « quercet » -> 500 réel du
            # 28/10) est PASSÉ et la collecte CONTINUE.
            if premier:
                return []
            motifs_passes.append(motif)
            dire('  ! MoNA motif "%s" unavailable this run '
                 '(skipped)' % motif)
            continue
        premier = False
        records.extend(recs_motif)
        time.sleep(MONA_PAUSE)
    if motifs_passes:
        dire('  ! MoNA: %d motif(s) skipped this run'
             % len(motifs_passes))
    # DÉDOUBLONNAGE par accession : un spectre matchant PLUSIEURS
    # motifs (ex. « quercetin-3-O-rutinoside » sur rutin ET
    # quercetin) était collecté EN DOUBLE (43 doublons réels le
    # 28/10/2026) -> chaque id ne compte qu'UNE fois.
    vus = set()
    uniques = []
    for ent in records:
        cle = ent.get("id") or ent.get("monaId")
        if cle in vus:
            continue
        vus.add(cle)
        uniques.append(ent)
    records = uniques
    for ent in records:
        try:
            ent.pop("molFile", None)
            (ent.get("compound") or {}).pop("molFile", None)
        except (TypeError, AttributeError):
            pass
    if records:
        try:
            with open(cache, "w", encoding="utf-8") as f:
                json.dump(records, f)
        except (OSError, ValueError):
            pass
    return records


def bloc_librairie_mgf(rec):
    """Bloc MGF d'un spectre public — format de la banque, champs
    SOURCE=MassBank / ACCESSION / SPECTRUM=library pour le
    distinguer des spectres MESURÉS ; PAS de RTINSECONDS (pas de
    temps de rétention dans les librairies)."""
    ik = rec.get("inchikey") or ""
    lignes = ["BEGIN IONS"]
    lignes.append("FEATURE_ID=LIB_%s_%s_%s"
                  % (ik or rec.get("accession", ""),
                     rec.get("polarity", ""),
                     rec.get("accession", "")))
    lignes.append("NAME=%s | %s | library (public)"
                  % (rec.get("nom_affiche",
                             rec.get("name", "")),
                     rec.get("precursor_type", "")))
    if rec.get("nom_original"):
        lignes.append("NAME_ORIGINAL=%s (exact sugar not "
                      "confirmed by MS alone)"
                      % rec["nom_original"])
    lignes.append("SOURCE=%s" % (rec.get("source")
                                 or "MassBank"))
    if rec.get("library"):
        lignes.append("LIBRARY=%s" % rec["library"])
    if rec.get("accession"):
        lignes.append("ACCESSION=%s" % rec["accession"])
    lignes.append("PEPMASS=%.4f" % rec.get("precursor_mz", 0.0))
    lignes.append("CHARGE=1")
    lignes.append("ION=%s" % rec.get("precursor_type", ""))
    lignes.append("POLARITY=%s" % rec.get("polarity", ""))
    if rec.get("ce"):
        lignes.append("COLLISION_ENERGY=%s" % rec["ce"])
    instr = (rec.get("instrument_type") or "").strip()
    if rec.get("instrument"):
        instr = ("%s, %s" % (instr, rec["instrument"])
                 if instr else rec["instrument"])
    if instr:
        lignes.append("INSTRUMENT=%s" % instr)
    if rec.get("formula"):
        lignes.append("FORMULA=%s" % rec["formula"])
    if rec.get("exact_mass"):
        lignes.append("EXACTMASS=%.4f" % rec["exact_mass"])
    if ik:
        lignes.append("INCHIKEY=%s" % ik)
    if rec.get("smiles"):
        lignes.append("SMILES=%s" % rec["smiles"])
    lignes.append("SPECTRUM=library")
    for mz, it in rec["peaks"]:
        lignes.append("%.4f %.1f" % (mz, it))
    lignes.append("END IONS")
    return "\n".join(lignes)


def telecharger_librairie(avancement=None):
    """Télécharge UNE SEULE FOIS le MSP MassBank (release la plus
    récente) dans le cache %TEMP% ; retourne le chemin du MSP ou
    None (hors-ligne, GitHub injoignable, JSON invalide) — le run
    continue TOUJOURS, simplement sans enrichissement."""
    try:
        os.makedirs(LIBRAIRIE_CACHE, exist_ok=True)
    except OSError:
        return None
    dest = os.path.join(LIBRAIRIE_CACHE, LIBRAIRIE_ASSET)
    try:
        if os.path.exists(dest) and os.path.getsize(dest) > 10 ** 7:
            return dest
    except OSError:
        return None
    txt = requete_url(LIBRAIRIE_API, source="GitHub", tentatives=2)
    if not txt:
        return None
    try:
        info = json.loads(txt)
    except ValueError:
        return None
    url = None
    for a in info.get("assets", []):
        if a.get("name") == LIBRAIRIE_ASSET:
            url = a.get("browser_download_url")
    if not url:
        return None
    dire('  Public library (MassBank): one-off download of %s'
         ' (release %s, ~140 MB)...'
         % (LIBRAIRIE_ASSET, info.get("tag_name") or "?"))
    part = dest + ".part"
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "standards_bank_extraction/%s"
                          % VERSION_SCRIPT})
        with urllib.request.urlopen(req, timeout=120) as rep, \
                open(part, "wb") as f:
            total = int(rep.headers.get("Content-Length") or 0)
            lus = 0
            while True:
                chunk = rep.read(1 << 18)
                if not chunk:
                    break
                f.write(chunk)
                lus += len(chunk)
                if avancement and total >= 10 ** 6:
                    avancement(lus, total)
        os.replace(part, dest)
    except Exception as e:
        try:
            os.remove(part)
        except OSError:
            pass
        dire('  ! public library download failed (%s) -> bank '
             'amended WITHOUT the library this run' % e)
        return None
    return dest


def enrichir_librairie(lignes, avancement=None):
    """Enrichissement par les librairies publiques (MassBank,
    GNPS, MoNA — sources INDÉPENDANTES) — appelé
    au moment d'ÉCRIRE la banque. Écrit standards_bank_library.mgf
    (tous les spectres flavonoïdes retenus) et AJOUTE à `lignes`
    UNE ligne master par composé NON déjà en banque
    (feature_id=LIB_<InChIKey>, confiance 2a, adduits/polarités
    réellement présents). Idempotent : les InChIKey déjà en banque
    (mesurés ou LIB_ d'un run précédent) ne sont pas ré-ajoutés.
    Retour (n_composés ajoutés, n_spectres retenus, message d'info
    ou None si tout s'est bien passé)."""
    if not ENRICHIR_LIBRAIRIE:
        return 0, 0, None
    # RÉTRO-APPLICATION : les lignes LIB_ créées par une version
    # antérieure (avant la génériquation des sucres) portent des
    # noms PRÉCIS (glucoside, galactoside...) — elles sont
    # re-génériquées au fil de l'eau, AVANT le téléchargement
    # (ce passage ne touche QUE le master : il tourne aussi
    # hors-ligne ; idempotent : un nom déjà générique ne bouge
    # plus, et ajouter_note ne duplique jamais la note).
    for row in lignes:
        if not (row.get(COL["feature_id"]) or "")\
                .startswith("LIB_"):
            continue
        nom = (row.get(COL["name"]) or "").strip()
        if not nom:
            continue
        gen, modifie = genericiser_sucre(nom)
        if modifie:
            row[COL["name"]] = gen
            ajouter_note(row, 'sugar identity not confirmed by '
                         'MS alone — genericised name (original '
                         'name: "%s"); confirm by UV and RT/RI'
                         % nom)
    cles_banque = {(r.get(COL["inchikey"]) or "").strip()
                   for r in lignes}
    cles_banque.discard("")
    # TROIS SOURCES INDÉPENDANTES (demande de Stéphane 28/10/2026 :
    # « intégrer d'autres bases de données : GNPS ? MoNA ? ... en
    # conservant l'origine de chaque spectre ») — l'échec d'une
    # source n'empêche JAMAIS les deux autres.
    records = []
    msp = telecharger_librairie(avancement)
    if msp:
        for rec in parser_msp_librairie(msp, cles_banque):
            rec["source"] = "MassBank"
            records.append(rec)
    chemins_gnps = telecharger_gnps(avancement)
    for chemin in chemins_gnps or []:
        records.extend(parser_mgf_gnps(chemin, cles_banque))
    mona_bruts = collecter_mona(avancement)
    records.extend(parser_mona_records(mona_bruts or [],
                                       cles_banque))
    n_src = ((1 if msp else 0)
             + (1 if chemins_gnps else 0)
             + (1 if mona_bruts else 0))
    if n_src == 0:
        return 0, 0, ("unavailable this run (no internet, or "
                      "download failed) -> bank amended WITHOUT "
                      "the library")
    # IDENTITÉ PUBLIQUE (43e correctif) : les records sans
    # InChIKey mais AVEC SMILES (GNPS surtout) sont résolus via
    # PubChem -> InChIKey + nom usuel ; hors-ligne ils restent
    # des spectres MGF-only, le run continue.
    n_pc = resoudre_pubchem_librairie(records, avancement)
    if n_pc:
        dire('  PubChem identity: %d library record(s) resolved '
             'to an InChIKey (from SMILES)' % n_pc)
    # GÉNÉRIQUATION des noms (glucoside -> hexoside...) : le nom
    # AFFICHÉ est générique ; le nom EXACT de MassBank part en
    # note (master) et dans NAME_ORIGINAL (MGF). Le nom usuel
    # PubChem (Title) PRIME sur le nom brut du record (les noms
    # GNPS NIH-NP sont des IUPAC illisibles) ; le nom brut part
    # en NAME_ORIGINAL.
    for rec in records:
        base = rec.get("nom_usuel") or rec.get("name", "")
        if rec.get("nom_usuel") and rec.get("name") \
                and rec["nom_usuel"] != rec["name"] \
                and not rec.get("nom_original"):
            rec["nom_original"] = rec["name"]
        gen, modifie = genericiser_sucre(base)
        rec["nom_affiche"] = gen
        if modifie:
            rec["nom_original"] = base
    # TRI DÉTERMINISTE par (source, accession) puis journal
    # des comptes PAR SOURCE (l'ORIGINE de chaque spectre est
    # conservée : SOURCE= du MGF + note sources: du master).
    records.sort(key=lambda r: (r.get("source") or "",
                                r.get("accession") or ""))
    if not records:
        return 0, 0, ("no flavonoid/polyamine ESI-MS2 spectrum "
                      "found in the public libraries "
                      "(MassBank, GNPS, MoNA)")
    n_gnps = sum(1 for r in records
                 if r.get("source") == "GNPS")
    n_mona = sum(1 for r in records
                 if r.get("source") == "MoNA")
    dire('  Public library spectra: GNPS %d, MassBank %d, '
         'MoNA %d'
         % (n_gnps, len(records) - n_gnps - n_mona, n_mona))
    try:
        with open(LIBRAIRIE_MGF, "w", encoding="utf-8") as f:
            for rec in records:
                f.write(bloc_librairie_mgf(rec) + "\n\n")
    except OSError as e:
        return 0, 0, "library MGF not written (%s)" % e
    deja = {(r.get(COL["feature_id"]) or "").strip()
            for r in lignes}
    deja_banque = cles_banque | deja
    par_ik = {}
    for rec in records:
        if rec.get("inchikey"):
            par_ik.setdefault(rec["inchikey"], []).append(rec)
    n_new = 0
    for ik, groupe in sorted(par_ik.items()):
        if ik in deja_banque:
            continue
        premier = groupe[0]
        row = {COL["feature_id"]: "LIB_" + ik,
               COL["name"]: premier.get("nom_affiche",
                                        premier.get("name", "")),
               COL["formula"]: premier.get("formula", ""),
               COL["inchikey"]: ik,
               COL["smiles"]: premier.get("smiles", ""),
               COL["polarity"]: ";".join(sorted({
                   r["polarity"] for r in groupe
                   if r.get("polarity")})),
               COL["adduct"]: ";".join(sorted({
                   r["precursor_type"] for r in groupe
                   if r.get("precursor_type")})),
               COL["confiance"]: "2a"}
        if premier.get("exact_mass"):
            row[COL["mass"]] = "%.4f" % premier["exact_mass"]
        energies = []
        for r in groupe:
            for ce in (r.get("ce") or "").split(","):
                ce = ce.strip()
                if ce and ce not in energies:
                    energies.append(ce)
        if energies:
            row[COL["ms2_energies"]] = ";".join(energies[:12])
        sources = "; ".join(sorted({r.get("source")
                                     for r in groupe
                                     if r.get("source")}))
        ajouter_note(row, "external library spectra (sources: "
                     "%s) — confidence 2a (spectral library), "
                     "never measured on this instrument"
                     % (sources or "MassBank"))
        if premier.get("nom_original"):
            ajouter_note(row, 'sugar identity not confirmed by '
                         'MS alone — generic name (original '
                         'library name: "%s"); confirm by UV '
                         'and RT/RI before relying on the sugar '
                         'identity' % premier["nom_original"])
        lignes.append(row)
        n_new += 1
    return n_new, len(records), None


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
    # 37e correctif : les points d'intensité NULLE ne sont plus
    # stockés — chaque ligne de spectre porte sa longueur d'onde
    # explicite (« lambda intensité »), donc un point ABSENT se lit
    # comme intensité nulle : aucune information perdue, fichier
    # allégé. Le filtre s'applique AUSSI aux anciens blocs relus :
    # le MGF UV existant est migré (allégé) dès le prochain run qui
    # l'amende ; les zéros NOUVEAUX sont déjà exclus par bloc_uv_mgf.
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
    # 37e correctif : seuls les points d'intensité NON NULLE sont
    # écrits (arrondi %.4f : les valeurs < 0.00005 tombent à 0.0000
    # et sont exclues) ; le point du maximum (1.0000) est toujours
    # conservé — le spectre n'est jamais vide.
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
    """GET générique (12e correctif) : User-Agent NAVIGATEUR —
    LIPID MAPS refuse les clients sans UA lisible ; timeout 20 s ;
    2 tentatives. 404 -> VIDE (pas trouvé, à distinguer de None =
    source INJOIGNABLE après épuisement des tentatives)."""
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
    """POST générique (43e correctif) : résolution d'identité
    PubChem par SMILES (fastidentity). Retour le texte de la
    réponse, "" si 404, None si la source est injoignable après
    les tentatives. JAMAIS d'exception."""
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
    """CID PubChem d'un SMILES (recherche d'identité fastidentity
    same_connective, POST ; le serveur REFUSE les lots multi-SMILES
    — erreur 500, testé le 28/10/2026 : une requête par SMILES,
    ~0,4 s). Retour un int ou None ; JAMAIS d'exception."""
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


def resoudre_pubchem_librairie(records, avancement=None):
    """IDENTITÉ PUBLIQUE DES RECORDS DE LIBRAIRIE (43e correctif) :
    les records GNPS n'ont AUCUN InChIKey (INCHIKEY/INCHIAUX = N/A)
    mais 100 % des MGF GNPS portent un SMILES -> chaque SMILES est
    résolu via PubChem (CID -> InChIKey + nom usuel Title + masse),
    ce qui donne au record une ligne master POSSIBLE et un nom
    AFFICHABLE (les noms GNPS NIH-NP sont des usines à gaz IUPAC).
    Cache pubchem_library.json dans %TEMP% (les succès seulement ;
    les échecs sont ré-essayés au prochain run). Hors-ligne : les
    résolutions échouent une à une, le run CONTINUE (records
    MGF-only, comportement d'avant). Retour le nombre de records
    complétés ; JAMAIS d'exception."""
    a_resoudre = {}
    for rec in records:
        sm = (rec.get("smiles") or "").strip()
        if sm and sm.upper() not in ("N/A", "NA") \
                and not rec.get("inchikey"):
            a_resoudre.setdefault(sm, []).append(rec)
    if not a_resoudre:
        return 0
    cache = os.path.join(LIBRAIRIE_CACHE, "pubchem_library.json")
    connus = {}
    try:
        if os.path.exists(cache) and os.path.getsize(cache) > 10:
            with open(cache, "r", encoding="utf-8") as f:
                connus = json.load(f)
            if not isinstance(connus, dict):
                connus = {}
    except (OSError, ValueError):
        connus = {}
    manquants = [sm for sm in a_resoudre if sm not in connus]
    n_faits = 0
    for sm in manquants:
        cid = identite_pubchem(sm)
        if cid:
            p = proprietes_pubchem(cid)
            if p and p.get("inchikey"):
                connus[sm] = {"inchikey": p.get("inchikey", ""),
                              "nom": p.get("name", ""),
                              "formula": p.get("formula", ""),
                              "mass": p.get("mass")}
        n_faits += 1
        if avancement and (n_faits % 25 == 0
                           or n_faits == len(manquants)):
            avancement(n_faits, len(manquants))
        time.sleep(PUBCHEM_PAUSE)
    try:
        with open(cache, "w", encoding="utf-8") as f:
            json.dump(connus, f)
    except (OSError, ValueError):
        pass
    n = 0
    for sm, recs in a_resoudre.items():
        info = connus.get(sm)
        if not info or not info.get("inchikey"):
            continue
        for rec in recs:
            rec["inchikey"] = info["inchikey"]
            rec["nom_usuel"] = info.get("nom", "")
            if info.get("formula") and not rec.get("formula"):
                rec["formula"] = info["formula"]
            if info.get("mass") and not rec.get("exact_mass"):
                rec["exact_mass"] = info["mass"]
            n += 1
    return n


def requete_pubchem(chemin, binaire=False, tentatives=2):
    return requete_url("%s/%s" % (PUBCHEM_BASE, chemin),
                       binaire=binaire, source="PubChem",
                       tentatives=tentatives)


def cas_valide(txt):
    return bool(re.match(r"^\d{2,7}-\d{2,3}-\d$", (txt or "").strip()))


def charger_provenance():
    """73e — lit standards_provenance.csv (fichier OPTIONNEL, à
    déposer à côté du script) : une ligne par standard commercial,
    colonnes cas ; name ; status ; provider ; provider_ref ;
    producer_lot_purity ; documentation. Retourne un dict
    {CAS: {provider, provider_ref, producer_lot_purity}} ou {} si
    le fichier est absent (aucune erreur : la banque fonctionne
    sans, les 3 colonnes restent alors vides)."""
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
    """73e — remplit les colonnes provider / provider_ref /
    producer_lot_purity du master par correspondance CAS avec le
    fichier de provenance. Une valeur DÉJÀ présente dans le master
    (saisie manuelle) est CONSERVÉE : le fichier ne l'écrase jamais.
    Retourne (master, nb de lignes remplies)."""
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
    """ChEBI (EBI) — 1er SECOURS quand PubChem ne connaît pas le
    composé. API testée en réel le 27/10/2026 : es_search accepte
    le NOM ou le CAS ; parmi les 5 premiers résultats on prend le
    1er avec formule (un résultat « stars » 3, curé à la main, en
    priorité) ; monoisotopicmass PRIME sur mass (moyenne — serait
    rejetée par le garde-fou 0,01 Da). Retour : dict / {} (pas
    trouvé) / None (injoignable)."""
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
    """LIPID MAPS — 2e secours, UTILE POUR LES LIPIDES (les
    flavonoïdes n'y sont pas). REST /compound/name/<cle>/all/json ;
    réponse objet OU tableau selon le nombre de résultats, clés
    d'habillage variables -> découpage TOLÉRANT (minuscules,
    espaces/soulignés/tirets ignorés) ; exactmass = masse
    mono-isotopique. Pas d'entrée CAS dans cette API (un CAS
    échoue proprement en « pas trouvé »). Retour : dict / {} /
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
    """Wikidata, 4e source de SECOURS (33e correctif) —
    l’AGRÉGATEUR du web sémantique : il relie PubChem (P662),
    ChEBI (P683), le CAS (P231), ChemSpider (P661) et héberge
    LOTUS ; interrogé en SPARQL (query.wikidata.org), par CAS
    (P231) si la clé est un CAS valide, sinon par NOM (label ou
    alias EN). Récupère formule (P274), InChIKey (P235), SMILES
    (P233) et masse (P2067) — ATTENTION : P2067 est souvent la
    masse MOYENNE sur Wikidata, le garde-fou ±0,01 Da la
    rejette donc si le master connaît déjà sa masse mono ; elle
    ne remplit qu’un master SANS masse (même logique que le
    fallback MolecularWeight de PubChem). Retour : dict /
    {} (introuvable) / None (injoignable)."""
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
    """Note de master si le RT final est dans la zone du FRONT DE
    SOLVANT (< SEUIL_SOLVANT_MIN) : un composé ne sort pas à
    1-2 min d'une colonne C18 — un « pic » mesuré là est presque
    toujours une injection ratée, un composé non retenu ou une
    fragmentation in-source (cas réel isorhamnétine 26/10/2026 :
    RT 1,97 min, qualité C, 0 fragment MS2). Retourne la note ou
    None. La qualité n'est PAS changée : la note + l'avertissement
    suffisent à signaler le run à vérifier."""
    if tr_min >= SEUIL_SOLVANT_MIN:
        return None
    return ('RT %.2f min = SOLVENT FRONT suspected (failed injection'
            ' or compound not retained) — check this run' % tr_min)


def zone_reequilibrage(methode_txt):
    """Zone de RÉ-ÉQUILIBRATION du gradient en fin de run (61e) :
    rien n'y élue jamais — un « pic » UV là est le pic système du
    retour au %B initial (cas réel acides du run 260123 : XIC de
    bruit ancrés sur le pic UV du wash à ~19 min). Parse le
    résumé de méthode décodé (« gradient 0.000 min 2.0 %B, ... »)
    et retourne (début, fin) = (retour au %B initial après le
    palier max, dernier point du gradient), ou None si la méthode
    est absente, illisible ou sans retour au %B initial."""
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
    """Cause si le pic UV donné est un PIC SYSTÈME (61e) : rien
    n'y élue jamais — front de solvant au démarrage du run ou
    zone de ré-équilibration du gradient en fin de run (l'acide
    malique du run 260123 : creux UV à 1,8 min + pic de wash à
    19 min, le vrai composé étant invisible en UV et clair en
    MS à 133,0143). Retourne la cause (texte) ou None."""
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
    # 12e correctif — CASCADE de sources : PubChem puis ChEBI
    # puis LIPID MAPS. Une source INJOIGNABLE est sautée pour le
    # RESTE du run (sources_hs) ; le mode hors-ligne ne s'active
    # que si TOUTES les sources sont mortes (PubChem en panne mais
    # ChEBI vivant = la cascade continue de fonctionner).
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
    """NOUVEAUX COMPOSÉS DU DOSSIER (22e correctif — retour du run
    réel de Stéphane le 27/10 au soir : 117 fichiers de flavonoïdes
    mais une banque de 2 molécules -> « CAS xxx missing from
    master » et 0 standard mesuré). Un CAS des NOMS DE FICHIERS
    absent de la banque est AJOUTÉ AUTOMATIQUEMENT au master (une
    ligne par polarité, adduits par défaut) au lieu d'être ignoré :
    l'identité est complétée juste après par la cascade web
    (PubChem/ChEBI/LIPID MAPS/Wikidata), puis le composé est MESURÉ comme
    les autres. Un nom sans CAS est ignoré silencieusement (blanc,
    fichiers de contrôle) ; 48e — un nom sans POS/NEG n'est plus un
    refus SI `polarites_detectees` fournit les polarités RÉELLES
    des scans (dict {fichier: [POS/NEG...]}) : une ligne est créée
    par polarité détectée. Retourne
    (master, nb de lignes ajoutées) — le master n'est PAS écrit
    ici : l'écriture de fin de run s'en charge (en preview rien
    n'est écrit, comme toujours)."""
    # 45e — L'APPARTENANCE À LA BANQUE EST PAR (CAS, POLARITÉ),
    # pas par CAS seul : au run réel du 28/10 (version u), les
    # 30 fichiers POS de luteoline/acacetine/catechine/vitexine/
    # vit-2-rham/lut-7glucur (analyses 22481-22515) affichaient
    # « 0 standard(s) » ALORS QUE LES DONNÉES EXISTAIENT — les
    # composés étaient déjà dans la banque en NEG, donc le test
    # « cas in cas_banque » refusait d'ajouter les lignes POS.
    cas_banque = {((r.get(COL["cas"]) or "").strip(),
                   (r.get(COL["polarity"]) or "POS").strip().upper())
                  for r in master}
    vus, lignes_nouv = set(), []
    for f in fichiers:
        base = os.path.basename(f.replace("\\", "/"))
        infos = parse_nom_fichier(base)
        cas = (infos.get("cas") or "").strip()
        mel = (infos.get("melange") or "").strip().upper()
        # 70e — FICHIER MÉLANGE (MX_xxx, ex. « NEG_MX_014_STD_1_28994.d »
        # (74e : exemple neutre)) : pas de CAS dans le nom, les CAS
        # attendus viennent
        # de melanges.csv (table_melanges) ; TOUS les composés du
        # mélange sont des standards mesurables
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
            # 48e — nom SANS POS/NEG : les polarités RÉELLES des
            # scans (dict {fichier: polarités}) créent les lignes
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
            # 70e — fichier mélange MX_xxx : tous les CAS du mélange
            # (melanges.csv) entrent dans le master généré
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
    """Vrai si l'analyse peut compter dans les moyennes de la
    synthèse : PAS un front de solvant (note SOLVENT FRONT dans le
    master, ou RT < SEUIL_SOLVANT_MIN). Les détections d'un blanc
    MeOH ou d'une injection ratée à 1-2 min ne doivent JAMAIS
    dévier le RT moyen / la variation d'un composé."""
    if "SOLVENT FRONT" in (row.get(COL["notes"]) or ""):
        return False
    try:
        tr = float((row.get(COL["tr_min"]) or "").replace(",", "."))
    except ValueError:
        return True
    return tr >= SEUIL_SOLVANT_MIN


def injection_propre(row):
    """Vrai si le fichier de la ligne EST une injection du composé
    (le CAS du composé figure dans le nom du fichier) : une détection
    du composé dans le fichier d'un AUTRE composé (fragment in-source
    d'un glycoside, impureté) ne doit pas compter dans ses
    statistiques — le RT d'un standard se mesure quand on l'injecte."""
    cas = (row.get(COL["cas"]) or "").strip()
    fb = (row.get(COL["raw_file"]) or "").strip()
    if not cas or not fb:
        return False
    return (fb.startswith(cas + "_") or fb.startswith(cas + "-")
            or ("_" + cas + "_") in fb)


def ameliorer_qualite_energies(lignes):
    """QUALITÉ A DES SPECTRES MONO-ÉNERGIE (32e correctif, demande
    de Stéphane : « j'aimerais que les spectres MS mono-énergies
    passent en A si 3 spectres de différentes énergies, au moins
    5 fragments ») : la qualité A exigeait 3 énergies de collision
    DANS la MÊME analyse — impossible en mono-énergie PAR FICHIER
    (POS10/20/40/60/80 eV = injections séparées) ; les énergies
    sont maintenant comptées À TRAVERS les analyses du MÊME
    composé + polarité + adduit : dès que l'UNION des énergies
    atteint 3 énergies DISTINCTES avec au moins 5 fragments dans
    la meilleure analyse, les lignes QUALITÉ B porteuses de MS2
    passent en A (note « quality A (merged N collision energies
    over M analyses) ») ; les lignes C (bruit / aucun MS2
    collecté) restent C. IDEMPOTENT : une ligne déjà A ne change
    pas, la note n'est jamais dupliquée. Retourne le nombre de
    lignes mises à niveau."""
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
        # lignes LIBRAIRIE PUBLIQUE (2a) : HORS synthèse — le
        # summary liste les composés INJECTÉS (mesurés)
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
        # top fragments CONSENSUS (spectre somme des scans
        # MS2 de toutes les énergies de collision de
        # l'acquisition, précurseur exclu — même construction
        # que le bloc « composite » du MGF) de la POLARITÉ
        # demandée : la polarité du spectre est identifiable ;
        # une ligne de qualité A/B PRIME (les lignes qualité C
        # = fragments suspects/bruit ne deviennent le consensus
        # QUE si aucune ligne saine n'existe)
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
        # COHÉRENCE DES MOYENNES : seules comptent les analyses
        # FIABLES (front de solvant exclu) et, quand elles
        # existent, les injections PROPRES du composé (CAS du
        # composé dans le nom du fichier). Sans injections
        # propres (noms de fichiers sans CAS, lignes héritées),
        # repli sur les analyses fiables restantes.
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
            # 73e — provenance commerciale : premier non-vide des
            # lignes du composé (une saisie manuelle sur une seule
            # ligne suffit)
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

        for r in mes:
            v_tr = _f(r.get(COL["tr_min"]) or "")
            v_ri = _f(r.get(COL["ri"]) or "")
            if v_tr is None and v_ri is None:
                continue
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
                # 73e — provenance : rouge si vide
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
    # formats d'affichage Excel : les décimales s'affichent
    # TOUJOURS (0,00 / 0,0000 / 0), même si ce sont des 0 ;
    # variante ROUGE d'une colonne formatée = numéro + 3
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
                # cellule numérique avec FORMAT Excel (décimales
                # toujours affichées) ; + 3 = variante ROUGE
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
    # Fichiers constituant la banque : uniquement ceux qui existent.
    cles = ("MASTER_CSV", "MGF_SORTIE", "UV_MGF",
             "SYNTHESE_XLSX", "METHODS_CSV", "LIBRAIRIE_MGF")
    return [globals()[c] for c in cles if os.path.exists(globals()[c])]


def _rapport_float(v):
    """float() tolérant (virgule décimale française, vide -> None)."""
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def ecrire_rapport(lignes, lignes_syn, dossier, n_runs, n_std,
                   derives, fichiers, t0, methode_run=None,
                   alertes_methode=None, n_passes=0,
                   note=None):
    """RAPPORT DE RUN (standards_bank_report.md) : écrit
    automatiquement à la fin de CHAQUE run réussi, aux côtés du
    master et de la synthèse — l'utilisateur n'a plus qu'à le
    transférer pour re-analyse des données générées (fini le
    copier-coller manuel de la console dans un bloc note).
    Retourne (chemin écrit, message d'erreur Windows ou None).
    note (21e correctif) : ligne d’en-tête supplémentaire —
    marquage « DRAFT » du rapport BROUILLON généré AVANT la
    question d’amendement (None par défaut = rapport final).
    CAUSE RACINE trouvée le 27/10/2026 grâce à la ligne
    « Report file: » (run 06:44 version f, report transféré
    depuis %TEMP%) : RAPPORT_MD était la SEULE sortie NON ancrée
    par ancrer_chemin au dossier du script — un nom RELATIF,
    donc écrite dans le DOSSIER DE TRAVAIL courant, non
    inscriptible sur le poste de Stéphane (Errno 13 Permission
    denied avec le nom relatif dans le message) ; master/Excel/
    MGF passaient car ancrés en chemin ABSOLU au dossier du
    script, et %TEMP% passait car absolu — tous les noms de
    secours (.txt/.csv/rapport.*/bilan.*) ont échoué pareil,
    eux aussi relatifs : ce n'était NI l'extension, NI les mots
    « report »/« rapport ». RAPPORT_MD est maintenant ancré
    dans la liste ancrer_chemin -> chemin ABSOLU à côté du
    master, quel que soit le dossier de travail du lancement. Le rapport est INPERDABLE ET
    AUTO-DOCUMENTÉ : 1er essai nom normal .md dans le dossier
    de la banque ; si Windows refuse, un fichier EXISTANT marqué
    lecture seule est déverrouillé (chmod) et on ré-essaie une
    fois ; puis le même nom en .txt puis en .csv ; puis des noms
    SANS les mots bloqués — standards_bank_bilan.md puis
    standards_bank_bilan.csv — dans le même dossier ; en DERNIER
    recours le rapport est écrit dans %TEMP% sous le nom normal.
    CHAQUE écriture inscrit dans son en-tête une ligne
    « Report file: » = chemin REEL écrit + raison du secours :
    le rapport transféré dit donc LUI-MÊME où il a atterri et
    pourquoi. (None, message) si tout échoue (le run ne doit
    JAMAIS échouer à cause du rapport)."""
    def ecrire(chemin, message):
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(_contenu_rapport(lignes, lignes_syn, dossier,
                                    n_runs, n_std, derives,
                                    fichiers, t0, chemin,
                                    message, methode_run,
                                    alertes_methode,
                                    n_passes, note))
    # 1er essai : nom normal .md dans le dossier de la banque
    try:
        ecrire(RAPPORT_MD, None)
        return RAPPORT_MD, None
    except OSError as exc:
        message = str(exc)
    # 2e essai : fichier EXISTANT verrouillé « lecture seule »
    try:
        if os.path.exists(RAPPORT_MD):
            os.chmod(RAPPORT_MD, stat.S_IWRITE)
            ecrire(RAPPORT_MD, None)
            return RAPPORT_MD, None
    except OSError:
        pass
    # essais suivants, dans le dossier de la banque : mêmes noms
    # en .txt puis .csv, puis noms SANS « report » ni « rapport »
    # (bilan) — cas réel du 27/10/2026 : standards_bank_report.csv
    # refusé alors que standards_bank_master.csv passait à la
    # même seconde, ET standards_bank_rapport.md refusé aussi au
    # run 06:31 — seuls les mots du nom expliquent le blocage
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
    # dernier recours : %TEMP% — le rapport n'est jamais perdu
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
    """Corps Markdown du rapport de run (EN) : infos du run,
    checks globaux, tableau par composé et « Points to verify »
    auto-générés. Les seuils RAPPORT_TR_VAR_CHECK /
    RAPPORT_TR_VAR_ALERT / RAPPORT_PPM_MAX décident de ce qui est
    signalé ; fronts de solvant et lignes qualité C viennent du
    master, moyennes RT et statut de la synthèse. La ligne
    « Report file: » du header documente l'emplacement REEL
    d'écriture (chemin_ecrit) et la raison du secours (message)
    — le rapport transféré dit lui-même où il est."""
    # master groupé par composé (CAS) : qualités, ppm max, fronts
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
        # 29e — diagnostics DAD cube (notes master)
        n_dad = sum(1 for r in rows if "DAD cube:" in
                    (r.get(COL["notes"]) or ""))
        n_zone = sum(1 for r in rows
                     if "lambda_max in a defective DAD zone" in
                     (r.get(COL["notes"]) or ""))
        # 50e — pureté NON CALCULABLE : ligne mesurée AVEC spectre
        # UV mais SANS pureté (traces inutilisables — zone DAD
        # défectueuse, cf. catéchine réelle)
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

    # tableau par composé + « Points to verify »
    lignes_tab, points = [], []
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
            # 50e — le RT du composé couvre PLUSIEURS familles de
            # méthode chromato : chaque famille est listée, la
            # moyenne/variation du tableau reste la famille
            # MAJORITAIRE (des RT de méthodes différentes ne se
            # comparent pas)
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
            # 50e — case pureté VIDE enfin SIGNALÉE (elle était
            # muette : 20 lignes catéchine réelles sans cause
            # affichée)
            points.append(("CHECK", "%s (%s): UV purity not "
                           "computable on %d line(s) (unusable "
                           "UV traces: defective DAD zone / no "
                           "peak — details in the master notes)"
                           % (nom, cas, n_pur)))
        if n_an == "1":
            points.append(("INFO", "%s (%s): single injection (no "
                           "replicate: variation not measurable)"
                           % (nom, cas)))
    # 29e — fichiers 0 standard : l'ALERT est dans le report
    # (la console épurée ne les montre plus) et la liste en
    # Global checks ci-dessous.
    zero_std = sorted(_ZERO_STANDARDS_RUN)
    if zero_std:
        points.append(("ALERT", "%d file(s) with 0 standard "
                       "measured (UV window or detection to "
                       "diagnose): %s"
                       % (len(zero_std), ", ".join(zero_std))))
    # 46e — polarité du NOM != polarité RÉELLE de l'acquisition
    pol_mm = sorted(_POLARITE_MISMATCH_RUN)
    if pol_mm:
        points.append(("ALERT", "%d file(s) with POLARITY "
                       "MISMATCH — the name says one polarity "
                       "but the MS acquisition is the OTHER one "
                       "(rename the file or re-acquire; the "
                       "targets of the name polarity can NEVER "
                       "match): %s"
                       % (len(pol_mm), ", ".join(pol_mm))))
    # 41e — fichiers ABANDONNÉS (stockage injoignable trop longtemps)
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
            dire("Compounds with %s checks (%d): %s — see the report"
                 % (niv, len(labs), ", ".join(labs)))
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
    # Sauvegarde de reprise (demande de Stephane, 26/10/2026) :
    # "backup" copie l'etat AVANT toute ecriture (point de retour si
    # le run tourne mal), "final" copie la banque amendee apres un run
    # reussi, "error" ne copie rien mais journalise (la version saine
    # reste celle du "backup"). L'historique ne fait JAMAIS echouer
    # un run : tout echec d'ecriture est silencieux.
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
    """INVITE INTERACTIVE (demande de Stephane 27/10/2026, version
    j) : double-clic SANS arguments et aucune donnee detectee ->
    le script DEMANDE le chemin du dossier de donnees au clavier
    (le chemin peut etre COLLE ou GLISSE-DEPOSE dans la console :
    les guillemets Windows et les espaces sont retires tout seul).
    3 essais ; Entree vide ou stdin non interactif (tests,
    redirections) -> None : l'erreur de configuration normale
    s'affiche ensuite, le comportement des runs existants est
    INCHANGE. Retourne le chemin choisi, ou None. 23e correctif :
    PLUSIEURS chemins colles d'un coup (Windows les CONCATENE
    « "chemin1""chemin2" ») -> LISTE des dossiers valides,
    enchaines un par un par le __main__ (un run complet par
    dossier), les introuvables sont signales et ignores."""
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
        # 23e correctif (capture de Stéphane 27/10 au soir) :
        # COLLAGE DE PLUSIEURS DOSSIERS EN UNE SEULE FOIS —
        # Windows les colle CONCATENES « "chemin1""chemin2"... »
        # et l'ancien code prenait TOUT pour un seul chemin ->
        # « folder not found ». Extraire CHAQUE segment entre
        # guillemets : les dossiers valides sont RENVOYES EN
        # LISTE (main() enchaine les runs, un par dossier), les
        # introuvables sont signales et ignores. Une saisie
        # SIMPLE (un seul chemin, avec ou sans guillemets)
        # reste INCHANGEE (chaine unique).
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
        # un dossier .d colle tel quel : le ".d -> dossier parent"
        # est resolu apres, comme pour le glisser-deposer
        if rep.lower().endswith(".d") and os.path.isdir(
                os.path.dirname(rep)):
            return rep
        print('  ! folder not found: %s' % rep)
    return None


# AFFICHAGE ÉPURÉ (20e correctif, demande de Stéphane : « moins
# d'informations à l'affichage du run du script, quelque chose de
# plus épuré... le rapport généré en fin peut suffire à
# rassembler toute l'information nécessaire ») : pendant la
# MESURE d'une session interactive, la console ne garde que
# l'essentiel (progression, alertes « ! », bandeaux, PREVIEW) ;
# TOUT le détail (méthodes, dates d'acquisition, adduits, RT/UV
# de chaque candidat...) continue d'être écrit dans le JOURNAL
# complet, et le REPORT de fin rassemble l'essentiel. Inactif
# hors session interactive (affichage complet inchangé) et
# remis à zéro dès la fin de la mesure (la décision, la
# comparaison et le bilan final s'affichent normalement).
_CONSOLE_EPUREE = False


def _visible_console(msg):
    """Filtre d'affichage épuré : True = la ligne doit s'afficher
    à la console. Pendant la mesure d'une session interactive,
    seules les barres de progression par fichier et les bandeaux
    restent visibles (28e correctif, demande de Stéphane :
    « enlève tous les commentaires entre les composés de ce qui
    est fait... quelqu'un qui ne connaît pas le script serait
    inquiété de toutes ces remarques qu'il serait incapable de
    traiter ou d'analyser. Ne conserve plus qu'une barre de
    progression par fichier ») : le détail — alertes « ! »
    comprises — va uniquement dans le JOURNAL, et l'essentiel
    part dans le REPORT de fin (« Points to verify »), rien
    n'est perdu. Exceptions TOUJOURS visibles car vitales ou
    actionnables : la PAUSE de stockage (reprise_stockage :
    UNREACHABLE / PAUSED / still waiting / storage back —
    l'utilisateur doit voir que le run attend le serveur et
    reprendra tout seul) et les 2 alertes actionnables du début
    de run (dossier du script non inscriptible -> sorties
    déplacées ; fichier banque open/locked -> le fermer avant
    le run)."""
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
    """VISION GLOBALE DES RT DE CE RUN (20e correctif, demande de
    Stéphane : « pas moyen d'avoir une vision globale des
    paramètres de RT essentiellement (moyenne individuelle et
    globale des variations de RT à minima) ») : pour CHAQUE composé
    mesuré — RT moyen, nombre d'analyses, RT individuels (8 max
    affichés, puis « (+N more) ») et variation (max - min), triés
    par RT moyen croissant ; puis les statistiques GLOBALES du
    dossier (variation moyenne et max avec son composé). Les RT
    individuels sont dédoublonnés par fichier brut (les adduits
    d'une même injection partagent le RT). Retourne
    (nb_composés, nb_analyses) ; (0, 0) si rien de mesuré."""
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
    """QUESTION FINALE D'AMENDEMENT (20e correctif) : posée à LA
    FIN du run, après la mesure, la vision globale des RT
    et le RAPPORT BROUILLON (21e : le rapport est généré
    AVANT la question — l’utilisateur le lit avant de
    répondre) —
    A = amender la banque MAINTENANT avec TOUT (les mesures de ce
    run sont écrites telles quelles, sans relancer le script ni
    re-mesurer) ; [Entrée], N, NO, P ou PREVIEW = rien écrire
    (la banque reste inchangée) ; réponse incomprise -> re-demandée
    3 fois puis RIEN (choix sûr) ; stdin non interactif -> None.
    40e correctif (demande de Stéphane 28/10/2026 : « Il faudrait
    que tu me laisses la possibilité d'entrer les composés [ok]
    et de passer les composés [alert] ») : NOUVELLE réponse O =
    amender SEULEMENT les composés SANS alerte — alertes = dict
    {cas: bool} retourné par afficher_preview_ecarts (verdict RT
    « ALERT » ou erreur de masse > RAPPORT_PPM_MAX) ; les composés
    flaggués sont PASSÉS : leurs mesures du run ne sont PAS
    écrites et leurs données DÉJÀ EN BANQUE restent telles
    quelles (master, MGF MS, MGF UV). « O » et « OUI » ne sont
    PLUS des synonymes de A. Retourne True (tout), 'OK' (sans
    les flaggués), False ou None ; O avec AUCUN composé sans
    alerte -> False (rien à écrire, message explicite)."""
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
                 " flag (%d passed)" % (nb_analyses, n_alert),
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
    """COMMIT DE LA QUESTION FINALE (20e correctif) : réponse A à
    la fin -> la banque est écrite MAINTENANT, sans relancer le
    script ni re-mesurer : (1) les chemins RÉELS des sorties sont
    restaurés (le run mesurait dans un dossier temporaire
    jetable) ; (2) SAUVEGARDE AVANT (backup/historique comme un
    run normal : point de retour) ; (3) le MGF MS temporaire de ce
    run est APPENDÉ au MGF réel (la fusion de fin dédupliquera
    par FEATURE_ID, dernier gagne) ; (4) le registre temporaire
    (copie du réel + la ligne de ce run, migrations incluses) est
    recopié PAR-DESSUS le registre réel. Retourne True si la
    suite du run doit écrire pour de vrai ; False si le MGF réel
    est INJOIGNABLE (Excel ouvert...) -> le master et le reste
    restent INTACTS (le run finit en preview, rien d'autre n'est
    écrit).
    40e correctif — réponse O : passes = ensemble des CAS à
    PASSER (composés avec alerte) ; les blocs MGF MS du
    temporaire dont le FEATURE_ID (CAS_POL_ANALYSE_ADDUIT) porte
    un CAS passé NE SONT PAS APPENDÉS (les anciens spectres du
    composé dans le MGF réel restent intacts — sinon la fusion
    « dernier gagne » les aurait écrasés par les spectres
    douteux du run)."""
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
                # 17e — les blocs des composés PASSÉS ne migrent
                # PAS : leurs anciens spectres restent intacts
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
    """PRÉVISUALISATION DES ÉCARTS (demande de Stephane 27/10/2026,
    version k) : pour chaque composé mesuré ce run, affiche l'écart
    de RT et l'erreur de masse MOYENNE entre CE dossier et la
    moyenne actuelle de la banque — pour DÉCIDER d'amender ou non.
    Appelée UNIQUEMENT en mode PREVIEW : rien n'est écrit, la
    fonction ne fait qu'afficher. Verdicts = seuils du report :
    |delta RT| > RAPPORT_TR_VAR_ALERT (0,50) -> ALERT (méthode LC
    différente ou mauvais pic ?), > RAPPORT_TR_VAR_CHECK (0,15)
    -> CHECK, sinon OK ; ppm moyen > RAPPORT_PPM_MAX -> flag.
    Composés NOUVEAUX (absents de la banque AVANT le run) : pas de
    référence externe -> contrôle par cohérence interne, PAR
    MOLÉCULE, présenté en TABLEAU de lecture rapide (27e, demande
    de Stéphane 28/10/2026) : delta RT entre injections (mêmes
    seuils/verdicts, comptés dans le même récapitulatif), spread
    ppm entre injections du même couple (polarité, adduit), et
    delta m/z vs L'ATTENDU — erreur de masse moyenne et max sur
    TOUS les adduits détectés (l'identité donne la masse exacte
    théorique) : de quoi rassurer la personne qui amende que la
    détection du pic a bien été réalisée.
    40e correctif (demande de Stéphane 28/10/2026, capture du
    tableau des nouveaux composés : lignes wrappées, colonnes
    cassées, verdicts illisibles) : les ANCIENS passent AUSSI en
    tableau aligné, le nom est tronqué « ... » SANS jamais couper
    le CAS, le verdict vit dans une COLONNE DÉDIÉE, tout tient
    dans la largeur console (largeur_console) — et la fonction
    RETOURNE le dict {cas: alerte} des composés à FLAGGUER
    (verdict RT « ALERT » OU erreur de masse > RAPPORT_PPM_MAX)
    pour le choix O de decision_amendement (amender SEULEMENT
    les composés sans alerte)."""
    def _moy(v):
        return sum(v) / len(v) if v else None

    def _f(x):
        return ("%.2f" % x) if x is not None else "n/a"

    def _nom(cas, b):
        # 17e — label « nom (CAS) » tronqué « ... » sans JAMAIS
        # couper le CAS (le nom seul est raccourci d'abord)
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
        # 17e — TABLEAU ALIGNÉ : largeur de chaque colonne = max
        # (titre, cellules) ; la colonne nom est TRONQUÉE si le
        # total dépasse la console (largeur_console, repli 78)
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
            # 25e/27e — BILAN DES NOUVEAUX COMPOSÉS (demandes de
            # Stéphane 28/10/2026 : « le même calcul sur les
            # nouveaux composés qui rentreraient dans la base,
            # comptés par molécule si plusieurs injections
            # existent (delta m/z, delta RT) » puis « un delta
            # m/z par rapport à l'attendu — on connaît leur
            # formule brute — sous forme de tableau, moyenné sur
            # l'ensemble des adduits détectés, pour rassurer la
            # personne qui amende que le job de détection du pic
            # a bien été réalisé ») : pas de référence banque ->
            # contrôle par COHÉRENCE INTERNE, PAR MOLÉCULE, en
            # TABLEAU : RT dédoublonnés par fichier brut (même
            # règle que afficher_resume_rt), delta RT = max-min
            # entre injections (MÊMES seuils et verdicts que la
            # comparaison ancien/nouveau, comptés dans le même
            # récapitulatif), spread ppm entre injections du
            # même couple (polarité, adduit), et delta m/z vs
            # L'ATTENDU : erreur de masse moyenne et max sur
            # TOUS les adduits détectés (l'identité du master
            # donne la masse exacte théorique de chaque adduit).
            inj = e.get("inj") or {}
            rts = (sorted(set(inj.values())) if inj
                   else sorted(set(e["rt"])))
            rt_d = _moy(rts)
            verdict, delta_rt = None, None
            if len(rts) >= 2:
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
            nouveaux.append((cas, len(rts), rt_d, delta_rt,
                             verdict,
                             max(spreads) if spreads else None,
                             _moy(e["ppm"]),
                             max(e["ppm"]) if e["ppm"] else None))
            # 17e — verdicts RETOURNÉS pour le choix O (amender
            # uniquement les composés SANS alerte) : un nouveau
            # est flaggué si son delta RT interne est ALERT ou
            # si son erreur de masse max dépasse RAPPORT_PPM_MAX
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
        # 17e — plus de 3 dire() par composé (ça se wrappait sur
        # les consoles étroites, capture de Stéphane) : le composé
        # part en liste, le TABLEAU est rendu après la boucle
        anciens.append((cas, len(b["rt"]), len(e["rt"]), rt_b,
                        rt_d, delta, ppm_b, ppm_d, verdict))
        verdicts[cas] = (verdict == "ALERT"
                         or (ppm_d or 0) > seuil_c)
    if n_ok + n_check + n_alert == 0 and not nouveaux:
        dire('  (no compound of this folder is in the bank and'
             ' none was measured)')
    # 17e — TABLEAU des composés DÉJÀ EN BANQUE (avant : 3 lignes
    # par composé qui se wrappaient) : une ligne par composé,
    # colonnes alignées, verdict en colonne dédiée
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
        # 27e — TABLEAU de contrôle des nouveaux composés :
        # une ligne par molécule pour la lecture rapide de la
        # personne qui décide d'amender ou non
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
    # 17e — les FLAGS (RT ALERT ou m/z > seuil) alimentent le
    # choix O de la question finale : amender SEULEMENT les
    # composés sans alerte, les autres RESTENT tels quels
    n_flag = sum(1 for a in verdicts.values() if a)
    if n_flag:
        if len(verdicts) > n_flag:
            dire('  %d compound(s) with an ALERT flag (RT ALERT or'
                 ' m/z error > %.1f ppm): at the final question,'
                 ' O amends ONLY the %d other compound(s) — the'
                 ' flagged ones stay as they already are in the'
                 ' bank' % (n_flag, RAPPORT_PPM_MAX_BAS_MZ,
                            len(verdicts) - n_flag))
        else:
            dire('  %d compound(s) measured, ALL with an ALERT'
                 ' flag (RT ALERT or m/z error > %.1f ppm): O'
                 ' would write NOTHING — answer A (amend all'
                 ' anyway) or [Enter] (nothing)'
                 % (len(verdicts), RAPPORT_PPM_MAX_BAS_MZ))
    dire("-" * LARGEUR_ENTETE)
    dire('  To AMEND the bank for real: run again and answer A'
         ' (amend ALL) or O (amend ONLY the compounds without'
         ' alert flag) at the END question — or set PREVIEW ='
         ' False in the script')
    return verdicts


def _cibles_de_ligne(row):
    """48e — cibles de recherche pour UNE ligne de master (même
    construction que la boucle `cibles` du run, isolée pour la
    découverte paresseuse : la ligne créée à partir de la polarité
    détectée devient cherchable DANS LE MÊME run). Retourne une
    liste (vide si masse inconnue ou adduit inconnu : sans
    identité web la cible ne peut pas être calculée)."""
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


def main(dossier=None):
    global _OFFSET_UV_MESURE, _DOSSIER_OFFSET_MESURE, \
        _OFFSET_UV_TENTE
    t0 = time.time()
    # DÉCISION À LA FIN (20e correctif, demande de Stéphane
    # 28/10/2026 : « faire le choix d'amender ou non en fin de
    # processus sans avoir à refaire tourner le script à
    # nouveau ») : en session INTERACTIVE, le run MESURE D'ABORD
    # dans un dossier temporaire (RIEN n'est écrit), affiche la
    # vision globale des RT, GÉNÈRE LE RAPPORT BROUILLON
    # puis pose UNE SEULE question — 21e : le RAPPORT
    # AVANT LA DÉCISION (l’utilisateur lit le rapport
    # avant de répondre) ;
    # A = écrire la banque maintenant (sans re-mesurer),
    # [Entrée] = rien écrire ; stdin non interactif (harnais,
    # lancements automatisés) -> la constante PREVIEW du script
    # garde la main. L'affichage console est ÉPURÉ pendant la
    # mesure (le détail va dans le journal, le rapport de fin
    # rassemble l'essentiel).
    decision_fin = False
    try:
        decision_fin = DECISION_FIN and sys.stdin.isatty()
    except (AttributeError, ValueError, OSError):
        decision_fin = False
    globals()['_CONSOLE_EPUREE'] = decision_fin
    if decision_fin:
        globals()['PREVIEW'] = True
    # 30e — SESSION MULTI-DOSSIERS : les captures du report
    # (recalibrations auto, fichiers 0 standard) sont CUMULÉES
    # sur toute la session -> elles ne sont PAS remises à
    # zéro entre les dossiers d'une session interactive ; une
    # session périmée (plus interactive) est purgée.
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
    # DOSSIER FIXE (demande de Stéphane 27/10/2026) : le script
    # vit dans UN dossier fixe ; les dossiers de données (locaux
    # ou serveur distant, ex. QTOF) arrivent en argument ou en
    # glisser-déposer ; la banque reste à côté du script.
    if dossier is None:
        dossier = (sys.argv[1] if len(sys.argv) > 1
                   else DOSSIER_MZXML)
    # 42e correctif — BUG RÉEL multi-dossiers glisser-déposés d'un
    # coup (4 chemins) : en mode natif .d la liste des fichiers vient
    # de DOSSIER_BAF (global) qui n'était posé qu'au PREMIER dossier
    # (« if dossier and not DOSSIER_BAF ») -> les dossiers 2, 3, 4
    # RE-MESURAIENT LE DOSSIER 1 à chaque fois. DOSSIER_BAF est
    # RECALCULÉ à CHAQUE run depuis le dossier demandé (une constante
    # réglée à la main dans le script garde la priorité).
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
    # INVITE INTERACTIVE (demande de Stephane 27/10/2026, version
    # j) : double-clic sans arguments dans un dossier SANS donnees
    # -> le script DEMANDE le chemin (colle ou glisse dans la
    # console) au lieu de s'arreter sur une configuration manuelle
    if not DOSSIER_BAF and dossier:
        nmz = len(glob.glob(os.path.join(dossier, "*.mzXML"))
                  + glob.glob(os.path.join(dossier, "*.mzxml"))
                  + glob.glob(os.path.join(dossier, "*.mzML"))
                  + glob.glob(os.path.join(dossier, "*.mzml")))
        if nmz == 0:
            rep = demander_dossier(dossier)
            if rep:
                # 23e : plusieurs dossiers colles D'UN COUP ->
                # le PREMIER est analyse maintenant, les autres
                # sont enchaines par le __main__ (un run complet +
                # une question d'amendement PAR dossier, comme
                # les dossiers passes en arguments)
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

    # PRÉVISUALISATION DES ÉCARTS (demande de Stephane 27/10/2026,
    # version k) : PREVIEW = True -> le dossier est mesuré mais la
    # banque n'est JAMAIS touchée : toutes les sorties (MGF MS, MGF
    # UV, Excel, report, registre de méthodes) partent dans un
    # dossier TEMPORAIRE jetable ; le master est LU (pour la
    # comparaison) mais jamais réécrit ; ni backup ni historique.
    _tmp_preview = None
    _reels_preview = {}
    if PREVIEW:
        # 30e — SESSION MULTI-DOSSIERS : le temporaire est
        # PARTAGÉ par toute la session interactive (les blocs
        # MS/UV et le registre de CHAQUE dossier s'y
        # accumulent, prêts pour le commit UNIQUE du dernier
        # dossier) ; il est recréé — et le registre réel
        # re-copié dedans — seulement au PREMIER dossier.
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
        # DÉCISION À LA FIN (20e correctif) : le registre
        # temporaire est AMORCÉ avec une copie du registre réel —
        # les alertes « méthode déjà vue avec d'autres paramètres »
        # s'affichent PENDANT le run — et au commit il est recopié
        # PAR-DESSUS le réel (réel + la ligne de ce run, migrations
        # incluses).
        if (_nouv_temp and decision_fin
                and _reels_preview["METHODS_CSV"]
                and os.path.isfile(
                    _reels_preview["METHODS_CSV"])):
            try:
                shutil.copyfile(_reels_preview["METHODS_CSV"],
                                METHODS_CSV)
            except OSError:
                pass
        # print (pas dire) : la console buffer n'existe pas encore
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
    # 47e correctif — EXCLUSION MANUELLE : les fichiers listés
    # dans standards_bank_exclusions.txt (à côté du script) sont
    # PASSÉS : ni mesurés, ni comptés, ni alertés — le fichier
    # renommé/exclu ne doit plus JAMAIS apparaître dans le run.
    exclus_man = lire_exclusions_manuelles()
    if exclus_man:
        passes_exclus = [f for f in fichiers
                         if _fichier_exclu(f, exclus_man)]
        fichiers = [f for f in fichiers
                    if f not in passes_exclus]
        _EXCLUSIONS_RUN.extend(os.path.basename(f)
                               for f in passes_exclus)
        # entrées sans correspondance ce run (coquille, fichier
        # déjà déplacé...) -> journal, pour éviter une exclusion
        # silencieuse qui ne fait rien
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
            # master « header only » (1er run rate : ex. dossier A du
            # 26/10 — noms « Molecule_CAS_... » non reconnus avant le
            # correctif) -> REGENERER depuis les noms de fichiers au
            # lieu de rester bloque a 0 cible MS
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
    # NOUVEAUX COMPOSÉS DU DOSSIER (22e correctif) : un standard du
    # dossier absent de la banque est AJOUTÉ au master (une ligne
    # par polarité) au lieu d'être ignoré — l'identité est complétée
    # par la cascade web juste après, puis le composé est mesuré
    # comme les autres (sans ce correctif, un dossier de nouveaux
    # standards ne mesurait RIEN).
    master, n_ajoutes = ajouter_composes_dossier(master, fichiers)
    if n_ajoutes:
        dire('  ! New compound(s) added to the master from the file'
             ' names: %d — identity via the web sources, measured'
             ' this run' % n_ajoutes)
    # ANALYSES DÉJÀ TRAITÉES (demande de Stéphane 27/10/2026) :
    # si SAUTER_ANALYSES_BANQUE, un fichier dont le couple
    # (CAS, n° d'analyse) est déjà dans le master est PASSÉ
    # (pas re-mesuré — ses lignes et ses spectres restent)
    analyses_banque = set()
    for row in master:
        cas_b = (row.get(COL["cas"]) or "").strip()
        fb = (row.get(COL["raw_file"]) or "").strip()
        ana_b = parse_nom_fichier(fb)["analyse"] if fb else ""
        if cas_b and ana_b:
            analyses_banque.add((cas_b, ana_b))
    if PREVIEW and analyses_banque:
        # en PREVIEW tout est re-mesuré : la comparaison a besoin
        # des mesures de CE dossier, pas des anciennes lignes
        analyses_banque = set()
    # PRÉVISUALISATION : moyennes RT / erreur de masse de la banque
    # AVANT le run, par composé — affichées à la fin (mode PREVIEW)
    # pour décider d'amender ou non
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
    # 73e — provenance commerciale (standards_provenance.csv) :
    # remplie APRÈS l'identité (elle n'appelle aucune source web)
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
        # LIGNES DE LA LIBRAIRIE PUBLIQUE (feature_id LIB_...) :
        # identité de référence (confiance 2a), JAMAIS cherchée
        # dans les fichiers de données.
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
        # AMENDEMENT (27/10/2026) : le MGF MS n'est PLUS EFFACÉ —
        # il est INCRÉMENTÉ (les analyses re-mesurées remplacent
        # leurs blocs à la fin du run via fusionner_ms_mgf, les
        # spectres des autres dossiers sont gardés) ; on garde
        # juste le garde-fou « fichier verrouillé » (Excel)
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
    uv_cube_diag = {}   # diagnostic DAD des spectres du cube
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
    # REGISTRE FACTUEL des méthodes LC (demande de Stéphane
    # 27/10/2026) : nom du dossier .m + température de colonne
    # -> standards_bank_methods.csv ; un nom de méthode réutilisé
    # avec des paramètres différents est SIGNALÉ (méthode
    # écrasée sur l'instrument -> les RT bougeraient sans prévenir)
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
    # 13e : les dates d'acquisition restent DANS LE REPORT
    # (« Acquisition date(s): ») — le REGISTRE 31e ne les
    # contient plus
    dates_acq_run = dates_acquisition_fichiers(fichiers)
    gradient_run = gradient_run or GRADIENT_LC_MANUEL
    alertes_methode = enregistrer_methode(
        dossier, methode_dossier[0], methode_dossier[1],
        nom_methode_run, temperature_run, colonne_run, flux_run,
        gradient_run, nom_chromato_run)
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
                # FICHIER SANS CAS dans le nom (blanc MeOH...) : RIEN n'a
                # ete injecte sous un nom de standard -> on ne cherche
                # AUCUN composant (les contaminations du front de solvant
                # du blanc ne doivent jamais entrer dans la banque) ;
                # un vrai melange doit porter un CAS pour etre analyse
                print('  no CAS in the file name: no standard searched'
                      ' (blank or unnamed mixture?)')
                dire('  ! no CAS in the file name of %s -> NO standard'
                     ' searched (blank or unnamed mixture?)'
                     % nom_court)
                continue
            # 48e correctif — COMPOSÉ ABSENT DE LA BANQUE + NOM
            # SANS POS/NEG (run réel 210411 : « 121-32-4_MS2_10e_
            # BA5_01_17052.d » — CAS valide, PAS de polarité) :
            # la polarité est DÉTECTÉE des SCANS RÉELS (la mesure
            # n'utilise de toute façon JAMAIS la polarité du nom),
            # la ligne de banque est créée, l'identité complétée
            # par la cascade web, et le composé est mesuré ce run
            # comme les autres. Un seul essai par CAS (la détection
            # ne se répète pas sur les autres fichiers du composé).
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
                        # 73e — provenance des composés ajoutés en
                        # cours de run (rescan 48e)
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
                # 24e — DÉDOUBLONNAGE PAR (polarité, adduit) : le master
                # peut contenir la ligne d'identité ET les anciennes
                # lignes MESURÉES du même composé (le filtre par CAS
                # ci-dessus les prenait toutes) -> un même adduit était
                # mesuré et annoncé 2 à 8 fois PAR FICHIER, et les
                # anciennes lignes d'AUTRES analyses étaient consommées
                # (perdues) à l'écriture ; règle de choix par couple :
                # (1) ligne SANS raw_file (identité : elle devient la
                # ligne mesurée, comportement historique), (2) ligne de
                # la MÊME analyse que le fichier courant (remplacée par
                # sa propre re-mesure), (3) sinon COPIE de la première
                # ligne (aucune ligne originale consommée : les mesures
                # d'autres analyses ou dossiers RESTENT dans la banque)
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
                        # 70e — fichier mélange : les composés détectés
                        # HORS du mélange sont des impuretés ignorées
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
                    # UV D'ABORD : la lecture MS cible TOUS les pics UV
                    # detectes (pas seulement le pic majeur) — un
                    # standard minoritaire ne doit pas echapper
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
            # 22e : le message ne concerne que les fichiers où un
            # standard a VRAIMENT été cherché — avant le correctif il
            # s'affichait aussi pour un simple composé absent de la
            # banque (cibles_fichier vide) et laissait croire à un
            # problème de fenêtre UV.
            if (fenetre_ms and cibles_fichier
                    and not any(res[c["cle"]]["xic"]
                                 for c in cibles_fichier)):
                if RESCAN_COMPLET:
                    print('  ! no standard in ANY UV window of %s -> '
                          'COMPLETE MS re-reading (the compound may '
                          'elude OUTSIDE the detected UV windows)'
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
            # 24e — le diagnostic DAD cube est une propriété du FICHIER
            # (un seul cube par .d/.u2) : le message est émis UNE FOIS
            # par fichier, pas une fois par cible (avant le correctif :
            # répété pour CHAQUE adduit, et pire pour CHAQUE ligne du
            # master du même composé — inondation de la console de
            # Stéphane sur son run réel 28/10 : 2 à 8 fois par fichier)
            diag_cube_affiche = False
            for c in cibles_fichier:
                r = res[c["cle"]]
                if "tr_min" not in r:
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
                # 50e — pureté sur traces CORRIGÉES : les canaux
                # du DAD réel 2018 à gain inversé descendent au
                # sommet du pic ; sans retournement la pureté
                # échouait silencieusement (case vide, cas réel
                # catéchine) alors que le spectre, lui, était
                # déjà corrigé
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
                    # cle PAR RUN (composant + fichier) : chaque ligne du
                    # master garde LE spectre UV de SA propre acquisition
                    # — l'ancienne cle par composant laissait la DERNIERE
                    # detection (p. ex. un blanc MeOH a 1,4 min) ecraser
                    # le spectre de TOUTES les lignes du composant
                    uv_cube_pts[(c["feature_id"],
                                 os.path.basename(fpath))] = pts_uv
                else:
                    pts_uv = (spectre_uv_chrom(traces_uv, tr_final,
                                               offset_uv)
                              if not sys_uv_seul else None)
                    if pts_uv:
                        uv_chrom_pts[(c["feature_id"],
                                      os.path.basename(fpath))] = pts_uv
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
                    # 50e — case vide EXPLIQUÉE : elle était muette
                    # (« pourquoi pas de pureté ? ») ; la note va
                    # dans le master -> synthèse -> report CHECK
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
            # 29e — le fichier avait des cibles mais AUCUNE n'a
            # été mesurée : à diagnostiquer (fenêtre UV, offset,
            # mauvais pic) — signalé dans le REPORT, pas la
            # console épurée (blancs sans CAS et analyses passées
            # exclus : ils ne cherchent aucun standard).
            if cibles_fichier and not fids_run:
                _ZERO_STANDARDS_RUN.append(nom_court)
            # 49e correctif — UN ZÉRO N'EST PLUS JAMAIS UN « 0
            # standard(s) » NU (demande de Stéphane après le run
            # 210411 : « 0 standard(s) » laissait croire que le
            # pic n'était pas détecté alors que la seule cause
            # était l'absence du composé dans le master) : la
            # ligne RUN DISTINGUE les causes d'un zéro —
            #   cibles cherchées, rien trouvé -> « 0 standard
            #   DETECTED: ... target(s) searched, none found »
            #   (vrai problème de détection/fenêtre UV) ;
            #   composé pas dans la banque -> « CAS ... not in
            #   the bank, standard not searched » ;
            #   sans CAS -> le fichier est passé plus haut (aucune
            #   ligne RUN, message « no CAS in the file name »).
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
            # 35e — le nom du fichier (numéro d'analyse COMPLET,
            # exigence du 27e correctif) reste ENTIER : c'est la
            # BARRE qui rétrécit, jamais le texte qui est coupé.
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
    # DÉCISION FINALE D’AMENDEMENT (20e-21e correctifs,
    # demandes de Stéphane : « faire le choix d’amender ou
    # non en fin de processus sans refaire tourner le
    # script », puis « générer le rapport AVANT de pouvoir
    # prendre la décision d’amender ou non ») : la mesure est
    # FAITE, l’affichage redevient complet, la vision globale
    # des RT s’affiche — le RAPPORT BROUILLON est généré et
    # la question arrive en TOUT DERNIER (branche de fin de
    # run ci-dessous) : l’utilisateur lit le rapport AVANT de
    # répondre. Non interactif -> jamais demandé.
    if decision_fin:
        # 30e — DOSSIERS ENCORE EN FILE : CE dossier est
        # DIFFÉRÉ — pas de résumé ni de question (la console
        # épurée reste telle quelle, la mesure enchaîne au
        # dossier suivant) ; le DERNIER dossier (file vide)
        # réunit les mesures de TOUTE la session pour UNE
        # SEULE question d'amendement (l'ENSEMBLE des
        # données).
        if _DOSSIERS_A_TRAITER:
            globals()['_SESSION_MULTIDOSSIERS'] = True
        else:
            if _SESSION_MULTIDOSSIERS:
                # merge de la SESSION (dossiers précédents)
                # dans lignes_master — PAS dans master : les
                # rows de session sont déjà cuites (UV, notes,
                # formats) et doivent entrer telles quelles
                # dans les lignes finales ; rapports/derives/
                # fichiers/compteurs suivent pour le résumé
                # RT et le report final qui couvrira
                # l'ENSEMBLE des dossiers.
                lignes_master.extend(_SESSION_MESURES)
                rapports.extend(_SESSION_RAPPORTS)
                derives.update(_SESSION_DERIVES)
                fichiers.extend(_SESSION_FICHIERS)
                n_runs = len(fichiers)
                n_passes += _SESSION_N_PASSES
                alertes_methode.extend(
                    _SESSION_ALERTES_METHODE)
                # les lignes D'IDENTITÉ du master relues au
                # dernier dossier (le fichier réel n'a pas
                # changé pendant la session) ont DÉJÀ été
                # consommées par les mesures des dossiers
                # précédents (24e, règle 1 : la ligne sans
                # raw_file devient la ligne mesurée) — sans
                # ce filtre elles ressusciteraient dans
                # « restantes » et doubleraient chaque composé
                # mesuré plus tôt dans la session.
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
            # spectre de L'ACQUISITION de la ligne (cle PAR RUN) :
            # une ligne heritee d'un blanc ou d'un autre run ne peut
            # plus remplacer le spectre du run propre du composant
            if (fid, fb_run) in uv_cube_pts:
                pts = uv_cube_pts[(fid, fb_run)]
                fuv = 'DAD cube (average spectrum at the apex)'
            elif (fid, fb_run) in uv_chrom_pts:
                pts = uv_chrom_pts[(fid, fb_run)]
                fuv = 'UV chrom (rebuilt at the compound RT)'
            else:
                continue
        maxima, norm = analyser_uv(pts)
        if not maxima:
            print('  ! unreadable or empty UV for %s: %s' % (fid, fuv))
            continue
        row[COL["uv_max"]] = ";".join(
            "%dsh" % round(l) if sh else "%d" % round(l)
            for l, _a, sh in maxima[:TOP_FRAGMENTS])
        diag_uv = uv_cube_diag.get((fid, fb_run))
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
        dire("  UV %s : lambda_max = %s (%s)"
             % (fid, row[COL["uv_max"]],
                'rebuilt at the major peak'
                if fuv.startswith(("DAD cube", "UV chrom")) else "export"))
    # 30e — DERNIER dossier de la session : les blocs UV mis
    # de côté au fil des dossiers précédents (reports
    # différés) rejoignent ceux du dossier courant — le MGF
    # UV réel du commit contiendra les spectres UV de TOUS
    # les dossiers (un dossier non-dernier n'arrive jamais
    # ici : son report est différé, aucune duplication à 3
    # dossiers ou plus).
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
    # RT (min) et RT (ms) : TOUJOURS 2 décimales, même si ce sont
    # des 0 — les lignes HÉRITÉES d'anciens runs sont reformatées
    # à la réécriture du master (« 9.5 » -> « 9.50 »)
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
    # 32e — QUALITÉ A MONO-ÉNERGIE : les énergies de collision
    # sont comptées À TRAVERS les analyses du même composé +
    # polarité + adduit (3 énergies DISTINCTES + 5 fragments ->
    # les lignes B passent en A) AVANT l'écriture du master et
    # la synthèse — les deux voient la mise à niveau
    n_qual_a = ameliorer_qualite_energies(lignes_finales)
    if n_qual_a:
        dire('  quality A: %d line(s) upgraded — 3+ collision '
             'energies merged ACROSS analyses (mono-energy '
             'merge)' % n_qual_a)
    # LIBRAIRIE PUBLIQUE (MassBank) : enrichissement au moment
    # d'écrire la banque — JAMAIS en PREVIEW ni décision-fin
    # (la question A n'est pas encore répondue).
    if ENRICHIR_LIBRAIRIE and not PREVIEW and not decision_fin:
        progression('Public libraries (MassBank, GNPS, MoNA):'
                    ' one-off downloads + flavonoid/polyamine'
                    ' filtering...')
        _n_lib_c, _n_lib_s, _msg_lib = enrichir_librairie(
            lignes_finales)
        if _msg_lib is None:
            dire('  Public libraries (MassBank, GNPS, MoNA): %d '
                 'public reference spectra (flavonoids/'
                 'polyamines) -> %s — %d new library compound(s) '
                 'added to the master (confidence 2a)'
                 % (_n_lib_s, os.path.basename(LIBRAIRIE_MGF),
                    _n_lib_c))
        else:
            dire('  Public libraries (MassBank, GNPS, MoNA): '
                 '%s' % _msg_lib)
    # les CHAMPS du master sont construits APRÈS la mise à
    # niveau : une note ajoutée à une ligne qui n'en avait pas
    # crée la clé « notes » qui doit exister dans fieldnames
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

    # n_std_fin compte des COMPOSÉS (CAS), pas les feature_id
    # par ligne : en re-mesure les cibles viennent du master (1
    # feature_id par ligne polarité/analyse/adduit) et un seul
    # composé re-mesuré compterait sinon plusieurs « standards »
    n_std_fin = len({(rp[0].get("cas") or rp[0]["feature_id"])
                     for rp in rapports})
    if PREVIEW and not decision_fin:
        # bandeau de PRÉVISUALISATION : écarts RT / ppm vs la
        # banque, puis arrêt — AUCUN fichier de la banque n’a été
        # écrit (master, MGF, Excel, report, registre, historique)
        afficher_resume_rt(rapports)
        afficher_preview_ecarts(banque_avant, rapports, dossier)
        dire('  Log deleted (kept only in case of error).')
        dire('  Work duration: %s.' % formater_duree(time.time() - t0))
        supprimer_journal()
        return
    if decision_fin:
        # 30e — DOSSIERS ENCORE EN FILE -> CE dossier est
        # DIFFÉRÉ : ses mesures partent dans la SESSION, un
        # bandeau de fin de dossier annonce la suite (la
        # console redevient complète pour l'occasion, comme à
        # la fin de run ; le dossier suivant la re-épure au
        # démarrage) — PAS de résumé, PAS de rapport
        # brouillon, PAS de question : tout vient au DERNIER
        # dossier, pour l'ENSEMBLE des données.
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
            # 30e — les chemins RÉELS sont restaurés AVANT
            # de passer au dossier suivant : le dossier
            # suivant re-sauvegardera ainsi les VRAIS
            # chemins dans son bloc preview (sinon il
            # prendrait les chemins du temporaire pour les
            # réels et le commit final écrirait MGF,
            # report et Excel DANS le temporaire).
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
        # RAPPORT AVANT LA QUESTION (21e correctif, demande de
        # Stéphane : « est-ce que je pourrais te soumettre le
        # rapport avant de prendre la décision d’amender ou
        # non ? Cela veut dire qu’il faut générer le rapport
        # avant de pouvoir prendre la décision d’amender ou
        # non ») : le rapport BROUILLON est écrit DANS LE
        # DOSSIER TEMPORAIRE (rien dans la banque, ligne
        # « DRAFT » en en-tête), son chemin s’affiche —
        # l’utilisateur peut le lire à son aise (aucune limite
        # de temps : la question attend) — PUIS la question
        # finale arrive. A = écrire la banque MAINTENANT, sans
        # relancer ni re-mesurer : chemins réels restaurés,
        # backup, MGF migré, master / fusion / Excel écrits
        # pour de vrai, rapport RÉEL régénéré au côté du master
        # par la fin de run commune ; [Entrée] = rien (la
        # banque reste inchangée, le brouillon reste lisible
        # dans le dossier temporaire).
        # 17e — la comparaison preview RETOURNE le dict des
        # verdicts {cas: alerte} : il alimente le choix O de la
        # question finale (amender seulement les composés sans
        # alerte) ; le rapport BROUILLON reste COMPLET (l'utilisateur
        # voit tout ce qui a été mesuré avant de décider).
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
        # 30e — la session est purgée dans les DEUX branches
        # (A comme [Entrée]) : les mesures de TOUS les
        # dossiers sont déjà réunies dans les variables
        # locales de ce dernier dossier.
        _rep_30 = decision_amendement(_nb_a, _verdicts)
        _finir_session_amendement()
        if _rep_30:
            # 17e — réponse O : les composés avec alerte sont
            # PASSÉS — leurs mesures de ce run ne seront PAS
            # écrites (master, MGF MS, MGF UV) et leurs données
            # déjà en banque RESTENT telles quelles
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
                # LIBRAIRIE PUBLIQUE (MassBank) : enrichissement
                # juste AVANT l'écriture du master, puis les
                # CHAMPS reconstruits par union pour couvrir les
                # nouvelles lignes LIB_ (notes, confiance 2a...).
                if ENRICHIR_LIBRAIRIE:
                    progression('Public libraries (MassBank,'
                                ' GNPS, MoNA): one-off downloads'
                                ' + flavonoid/polyamine '
                                'filtering...')
                    _n_lib_c, _n_lib_s, _msg_lib = \
                        enrichir_librairie(lignes_finales)
                    if _msg_lib is None:
                        dire('  Public libraries (MassBank, '
                             'GNPS, MoNA): %d public reference '
                             'spectra (flavonoids/polyamines) '
                             '-> %s — %d new library compound(s) '
                             'added to the master '
                             '(confidence 2a)'
                             % (_n_lib_s,
                                os.path.basename(LIBRAIRIE_MGF),
                                _n_lib_c))
                    else:
                        dire('  Public libraries (MassBank, '
                             'GNPS, MoNA): %s' % _msg_lib)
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
                # -> la suite est le code COMMUN ci-dessous :
                # rapport RÉEL au côté du master, bandeau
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
    if os.path.exists(LIBRAIRIE_MGF):
        dire('    - %s (public MS2 libraries: MassBank, GNPS, '
             'MoNA — confidence 2a, separate from the measured '
             'spectra)'
             % os.path.basename(LIBRAIRIE_MGF))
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


# 23e correctif : dossiers restants à traiter après un COLLAGE
# MULTIPLE de chemins dans l'invite interactive (capture de
# Stéphane 27/10 au soir : 4 dossiers du serveur Z: collés d'un
# seul coup) — remplie par main(), consommée un par un
# ci-dessous (chaque dossier a son run complet).
_DOSSIERS_A_TRAITER = []

# 30e correctif — SESSION MULTI-DOSSIERS (demande de
# Stéphane 28/10/2026 : « je voudrais également que si
# plusieurs dossiers soient rentrés pour être traités que
# le script ne s'arrête pas pour valider les données de
# chaque dossier. il faut que l'amendement concerne
# l'ensemble des données ») : en session interactive
# (décision-fin), les dossiers en file (collage multiple ou
# arguments) sont MESURÉS d'affilée — chaque dossier
# non-dernier est DIFFÉRÉ (ses mesures sont mises de côté
# ici) et le DERNIER dossier réunit TOUT pour UNE SEULE
# question d'amendement portant sur l'ENSEMBLE des données
# (master, MGF MS/UV, Excel, registre, report). Les runs
# NON interactifs (harnais, PREVIEW constant) restent
# inchangés : un run complet PAR dossier.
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
    """(30e correctif) Purge de la session multi-dossiers
    après la décision finale (A comme [Entrée]) — les
    globales de session repartent à vide pour la prochaine
    session ; idempotent (appelable à tout moment)."""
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
        if len(sys.argv) > 2:
            # PLUSIEURS dossiers passés au script (demande de
            # Stéphane 27/10/2026) : la banque (master/
            # summary/mgf/registre) reste à côté du script,
            # dans son dossier fixe ; 30e — les dossiers
            # suivants sont ENFILÉS dans la file : en session
            # interactive (décision-fin), main() les voit et
            # la question d'amendement vient UNE SEULE fois à
            # la toute fin, pour l'ENSEMBLE ; en non
            # interactif, la boucle ci-dessous les traite un
            # par un (run complet PAR dossier, comportement
            # inchangé).
            _DOSSIERS_A_TRAITER.extend(sys.argv[2:])
            main(sys.argv[1])
        else:
            main()
        # 23e : dossiers restants d'un COLLAGE MULTIPLE dans
        # l'invite interactive -> un run complet PAR dossier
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
