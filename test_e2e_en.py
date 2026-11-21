# -*- coding: utf-8 -*-
'\nHarnais e2e — standards_bank_extraction.py (version EN unique ; version FR supprimée le 26/10/2026)\nNouveautés couvertes ce tour (21/11/2026, 74e correctif — ANONYMISATION POUR PUBLICATION GITHUB (demande de Stéphane : aucune référence aux mélanges d\'une campagne d\'acquisition ne doit apparaître dans le dépôt public) : AUCUNE mention de site, de collègue, ni de fichier de données d\'une campagne de mélanges dans le code publié. CORRECTIF (aucun changement de comportement) : le commentaire 70e du script porte un exemple NEUTRE « NEG_MX_014_STD_1_28994.d » (façon fixtures, pas un nom réel) ; le scénario S77 est renommé (sc_melanges_mx -> sc_melanges_mx, dossier de scenario melanges_mx, titre S77 « FICHIERS MÉLANGES » sans site, fixtures NEG_MX_014_STD_1_28994.d / NEG_MX_001_STD_1_28994.mzXML) et l\'entrée docstring 70e est réécrite de façon neutre. Les bullets KNOWLEDGE internes gardent l\'historique complet. VERSION_SCRIPT « 2026-11-21ay ».\n\n\nNouveautés couvertes ce tour (28/10/2026, 45e correctif — AJOUT AUTOMATIQUE PAR (CAS, POLARITÉ), retour du run réel multi-dossiers de la version u : les 30 fichiers POS 22481-22515 (luteoline, acacetine, catechine, vitexine, vit-2-rham, lut-7glucur) affichaient « 0 standard(s) » et étaient listés « 32 file(s) with 0 standard measured » ALORS QUE LES DONNÉES EXISTAIENT (vérifié par Stéphane dans DataAnalysis : MS2 acacetine 22489 base peak 285.0686 ; vitexine 22508 précurseur 433.1015). DIAGNOSTIC : ces 6 composés étaient déjà dans la banque en NEG, et ajouter_composes_dossier testait « cas in cas_banque » où cas_banque était un ensemble de CAS SEULS -> les lignes POS n\'étaient JAMAIS ajoutées -> aucune cible POS -> rien de mesuré (les cibles NEG ne donnent rien dans un fichier POS). CORRECTIF : l\'appartenance à la banque est testée sur le couple (CAS, polarité) — une polarité absente est ajoutée puis identifiée par la cascade web ; VERSION_SCRIPT « 2026-10-28v ». S44 +1 check unitaire 45e (master lutéoline NEG seule + fichier POS -> ligne POS AJOUTÉE ; le NEG n\'est pas ré-ajouté). NB : les 2 fichiers Hyperoside NEG 21772/73 restent de VRAIS « no standard in the UV window » (cibles présentes, rien de détecté) — à diagnostiquer côté données, pas côté script.\n\n\n\
Nouveaut\u00e9s couvertes ce tour (30/10/2026, 60e correctif \u2014 COLONNE acquisition_date AMENDABLE DANS LE REGISTRE, demande de St\u00e9phane apr\u00e8s l\'analyse de son run \u00ab reparti de z\u00e9ro \u00bb du 30/10/2026 : les 356 lignes M1 \u2014 dossiers 171213/180112 acquis 2017-2018 \u2014 toutes dat\u00e9es 27-28/10/2026, blocs M2 dat\u00e9s par lots 2020-2024 -> la date lue du mzXML/du fichier est la date de CONVERSION, pas celle de l\'injection) : le registre standards_bank_methods.csv passe \u00e0 10 COLONNES (data_folder;method_folder;chromatographic_method;method_code;column;flow;gradient;Oven temperature (\u00b0C);solvents;acquisition_date) \u2014 la 10e colonne est JAMAIS remplie par le script (elle resterait fausse), AMENDEMENT MANUEL au format AAAA-MM-JJ, CONSERV\u00c9E d\'un run \u00e0 l\'autre (les re-runs n\u2019\u00e9crivent JAMAIS dessus, migration des registres 9 colonnes avec date VIDE) ; NOUVELLE fonction date_registre_dossier (derni\u00e8re ligne du dossier de donn\u00e9es avec valeur non vide) ; la date amend\u00e9e PRIME sur le startTimeStamp/mtime -> colonne acquisition_date du master, synth\u00e8se et ligne \u00ab Acquisition date(s): \u00bb du report (format JJ-MM-AAAA), console \u00ab acquisition date: ... (registry) \u00bb ; vide -> comportement inchang\u00e9. VERSION_SCRIPT \u00ab 2026-10-30ak \u00bb. S67 NOUVEAU (unitaires : registre 9 colonnes migr\u00e9 en 10 avec date VIDE sans alerte, date_registre_dossier vide/amend\u00e9e/dossier absent, date conserv\u00e9e au re-run ; e2e : run avec .m -> registre 1 ligne date VIDE, master dat\u00e9 du startTimeStamp -> AMENDEMENT manuel 2017-12-13 -> re-run : console (registry), master 2017-12-13, report \u00ab - Acquisition date(s): 13-12-2017 \u00bb, re-run IDEMPOTENT registre inchang\u00e9 octet pour octet).\n\n\n\
Nouveautés couvertes ce tour (12/11/2026, 72e correctif — LECTEUR mzML (série HighEnergies de Stéphane exportée par d2mz en indexedmzML 1.1.0, PAS de .d ni de UV dans les zips du Drive) : le script ne lisait QUE mzXML et .d natifs -> un run sur cette série aurait échoué. CORRECTIF : NOUVELLES fonctions compter_scans_mzml + _cv_valeur_direct + _cv_present_direct + _decoder_tableau_mzml + iterer_scans_mzml (cvParams ms level / scan start time (unit minute, seconde convertie ; le cvParam est NESTÉ dans scanList/scan) / positive-negative scan ; sous le precursor : collision energy = HAUT de la rampe CollisionSweep d2mz (ramps 10-20/.../100-200 eV vérifiés sur les fichiers réels 37320/37321), selected ion m/z, charge state, isolation window offsets (somme = window), activation CID ; binaryDataArray base64 + zlib + 32-64-bit float) ; branchement dans analyser_source (extension .mzml), detecter_polarites (cvParams positive-negative scan), date_acquisition_fichier (startTimeStamp) et main() : les globs *.mzML/*.mzml acceptés PARTOUT où les mzXML le sont (config, invite, liste connus msconvert, fichiers du run — « mzXML/mzML files detected » et « No mzXML/mzML file found »). S79 NOUVEAU (fixture ecrire_mzml indexée d2mz-like ; unitaires compter/iterer_scans_mzml champs du contrat mzXML + MS2 précurseur/CE/CID/window + ms1_seul + detecter_polarites POS-NEG + date startTimeStamp ; e2e dossier ne contenant QUE un .mzML CAS -> standard mesuré RT 8.62 source MS, MGF CE 20/40 eV). Lecteur VALIDÉ sur les 2 fichiers réels du Drive (7573 spectres chacun, RT 0-16 min, CE 20-100 et 120-200, précurseurs et pics décodés). VERSION_SCRIPT « 2026-11-12aw ».\n\n\n\
Nouveautés couvertes ce tour (02/11/2026, 71e correctif — PARABÈNES EN MAJUSCULES + ANCIENNE NOMENCLATURE CAS TOUJOURS GÉRÉE, demande de Stéphane : « le script pourra-t\'il toujours gérer s\'il rencontre un fichier avec l\'ancienne nomenclature (CAS dans son nom) ? Implémente que PARABENES peut être en majuscule ». RÉPONSE : la branche mélange MX_xxx (70e) ne s\'active QUE si le nom n\'a PAS de CAS (if not cas_fichier and melange_fichier) -> l\'ancienne nomenclature CAS reste le chemin principal, inchangé (couvert par tous les scénarios CAS du harnais). CORRECTIF 71e : NOUVELLE fonction est_fichier_paraben(nom) — détection des étalons RI parabènes INSENSIBLE À LA CASSE (« parabens », « PARABENS », « Parabens » reconnus), utilisée dans main() à la place du filtre inline. S78 NOUVEAU (unitaires est_fichier_paraben casse mixte/majuscule/minuscule + nom CAS non parabène ; unitaire nomenclature CAS : parse_nom_fichier d\'un nom CAS -> cas renseigné, melange vide -> la branche mélange ne s\'active pas). VERSION_SCRIPT « 2026-11-02av ».\n\n\nNouveautés couvertes ce tour (02/11/2026, 70e correctif — FICHIERS MÉLANGES (noms « NEG_MX_014_STD_1_28994.d » : polarité + code MX + .d natif ; plusieurs composés injectés dans un même vial). Le script lit une table « melanges.csv » (colonnes melange;cas;ph_code, à enregistrer à côté des mzXML) ; parse_nom_fichier reconnaît le code MX_xxx (champ melange) ; pour un fichier MX, TOUS les CAS du mélange sont les standards attendus (« mixture MX_xxx: N compound(s) expected » puis « mixture MX_xxx -> N target(s) »), les composés détectés HORS mélange restent des impuretés IGNORÉES (« N target(s) of OTHER compounds IGNORED (impurities of this file, not in mixture MX_xxx) ») ; ajouter_composes_dossier et generer_master_initial ajoutent aussi les lignes des CAS du mélange (polarité du nom). S77 NOUVEAU (unitaires parse MX + table_melanges + ajouter_composes_dossier MX ; e2e NEG_MX_001_STD_1_28994.mzXML avec 2 composés du mélange + 1 impureté pyridine hors mélange -> 2 lignes mesurées avec leurs MS2, message impureté ignorée). VERSION_SCRIPT « 2026-11-02au ».\n\n\nNouveautés couvertes ce tour (30/10/2026, 69e correctif — LISTE DES IONS POSSIBLES DE LA MACHINE (capture image-45 de Stéphane) + EIC OBLIGATOIREMENT CORRÉLÉS, demande : « Voici la liste des ions possibles sur notre machine (PS : je n\'ai jamais rencontré d\'adduits avec ACN et MeOH qui semblent moins probables). Il faut que les EIC soient complètement corrélés et superposés pour être considérés comme des adduits. la logique doit être je prends l\'intensité du premier ion, identité [M-H], oui..., je prends le deuxième ion en intensité au memes RT +/- 0.1, identité adduits ?, ...puis ainsi de suite » ; décisions de Stéphane : solvants SCANNÉS (ils n\'entrent que s\'ils existent vraiment), pertes neutres ÉCARTÉES (fragments in-source, pas des adduits)). CORRECTIF : (1) ADDUITS étendu à la liste machine : POS gagne [M+2Na-H]+ (43,9639), [M+3Na-2H]+ (65,9459), [M+CH3OH+H]+ (32,0262), [M+CH3CN+H]+ (41,0265), [M+CH3OH+Na]+ (54,0082), [M+CH3CN+Na]+ (63,0085) ; NEG gagne l\'acétate [M+CH3COO]- (M + CH3COO, écart 60,0206 du [M-H]-) ; nouvelles constantes CH3OH/CH3CN/CH3COO ; pertes neutres ([M+H-H2O]+, [M+H-CO]+, [M+H-CO2]+, [M-H-H2O]-, [M-H-CO2]-, [M-H-SO3]-) EXCLUES ; périmètre : NEG 11 adduits, POS 13. (2) EIC corrélés : FENETRE_ADDUITS_MIN = 0,1 min (68e) + contraindre NOT RETAINED appliquent déjà « mêmes RT ± 0,1 min » — un ion qui existe dans le fichier mais à un AUTRE RT n\'est PAS un adduit (« NOT RETAINED (no true peak within ±0.10 min ...) -> adducts are OBLIGATORILY co-eluting »). (3) logique intensité décroissante inchangée (68e). S76 NOUVEAU (unitaires adduits_pol 11 NEG dont acétate / 13 POS dont 4 solvants + 2 multi-sodium, shifts solvants = capture image-45, acétate = M + CH3COO, pertes neutres absentes ; e2e NEG rutine : acétate co-éluant à 40 % -> ligne master avec SA MS2, [M+HCOO]- à +0,4 min = EIC NON corrélé -> NOT RETAINED sans ligne ; e2e POS rutine : [M+CH3CN+Na]+ co-éluant -> ligne master avec SA MS2) ; S75 unitaires 10->11 NEG / 7->13 POS ; décomptes « -> N target(s) » ajustés (11 NEG / 13 POS) : S2b/S15/S27/S37/S46/S56. VERSION_SCRIPT « 2026-10-30at ».\n\n\n\nNouveautés couvertes ce tour (30/10/2026, 68e correctif — INVERSION DE LA LOGIQUE ADDUITS : LE SCRIPT SCANNE TOUS LES ADDUITS SUPPORTÉS, SEULS CEUX QUI EXISTENT VRAIMENT ENTRENT DANS LE MASTER (capture de Stéphane sur 17650-84-9 29036 NEG : 593.1512 = [M-H]- correct, 1187.3081 = [2M-H]- AVEC MS2 40-80 eV jamais vu dans le tableau ; « Je ne vois jamais d\'adduits [M+HCOO]- et pourtant, le script en trouve partout en mode NEG. Ce que je vois surtout, c\'est du [M-H]-, [M+Cl]-, [M+HCOONa-H]-, [M+2HCOONa-H]-, [2M-H]- [...] Pourquoi ne sont-ils pas détectés. Idem en POS, [M+H], [M+NH4]+, [M+Na]+ » puis « Je n\'avais pas compris que les adduits rentrés dans le Master étaient les adduits CHERCHÉS. Je pensais que c\'étaient les adduits TROUVÉS !! Il faut inverser la logique et faire rentrer dans le master ce qui existe et qui est détecté, pas ce qu\'on cherche » + « j\'aimerai que le script scanne tous les ions par intensité dans la fenêtre, et trouve les adduits qui existent vraiment par niveau d\'intensité décroissante » + correction POS->NEG : « [M+Fe(III)-4H]- (écart 52.91) » + migration automatique OUI). DIAGNOSTIC : les adduits cherchés venaient de la colonne adduct du master (défaut [M-H]-;[M+HCOO]- en NEG, [M+H]+;[M+Na]+ en POS) — [M+Cl]-, [M+NaHCOO-H]-, [2M-H]-, [M+NH4]+ étaient SUPPORTÉS mais jamais cherchés, et le [M+HCOO]- cherché PARTOUT captait du bruit de fond (d\'où les faux [M+HCOO]- partout et leurs MS2 décalées). CORRECTIF : (1) ADDUITS gagne [M+2HCOONa-H]- (M + 2×(Na+HCOO) − H) et [M+Fe-4H]- (Fe III, écart 52,913 du [M-H]-) ; (2) NOUVELLE fonction adduits_pol(pol) = TOUS les adduits supportés de la polarité, utilisée comme liste de recherche pour CHAQUE ligne composé (la colonne adduct du master n\'est PLUS la liste de recherche) et MIGRATION AUTOMATIQUE de la colonne au périmètre complet (message « 68e adduct scope: N compound line(s) migrated to the FULL supported adduct list of their polarity ») ; (3) la ligne d\'ANALYSE du master porte désormais SON adduit (row[adduct] = adduit de la cible — ce qui EXISTE, pas la liste cherchée) ; (4) NOUVELLE constante ADDUIT_BRUIT_REL = 0,005 : un adduit co-éluant mais < 0,5 % de l\'apex de l\'ion principal est du BRUIT DE FOND -> « NOT a real adduct (X.XX % of the [M-H]- apex = background noise) -> dropped, only adducts that REALLY exist enter the bank » console+journal ; (5) message « <fid> [pol] adducts FOUND by decreasing intensity: [M-H]- (100%), ... » console+journal (classement par intensité demandé) ; (6) contraindre devient SILENCIEUX quand l\'adduit n\'existe NULLE PART dans le fichier (NOT RETAINED garde le cas adduit vu AILLEURS mais pas co-éluant — sans ça le scan de 10 adduits inondait le journal) ; (7) marqueurs de polarité de la synthèse NEG [M-H]/[M+Cl] et POS [M+H]/[M+Na]/[M+NH4]. S75 NOUVEAU (unitaires adduits_pol 10 NEG dont les 2 nouveaux / 7 POS, écart [M+Fe-4H]- 52,913, masse [M+2HCOONa-H]- ; e2e rutine NEG avec [2M-H]- à 40 %, [M+NaHCOO-H]- à 30 % et un [M+HCOO]- de bruit à 0,4 % -> EXACTEMENT 3 lignes d\'analyse ([M-H]-, [2M-H]-, [M+NaHCOO-H]-), message FOUND 100/40/30, « [M+HCOO]- NOT a real adduct » console+journal, ligne composé MIGRÉE au périmètre complet, AUCUN NOT RETAINED (silence), MS2 attachées à [2M-H]- et [M+NaHCOO-H]-). VERSION_SCRIPT « 2026-10-30as ».\n\n\n\nNouveautés couvertes ce tour (30/10/2026, 67e correctif — CALIBRANT EN MAUVAIS MODE (RETRITEMENT/CALIBRATION POS SUR UNE ACQUISITION NEG), diagnostic de Stéphane sur 17650-84-9 kaempférol-3-O-rutinoside NEG GD7 29036 (« Pb de m/z : pic MS saturé, est-ce la source du pb ? prendre le MS (et/ou MS2) dans la montée de pic ») : son spectre à 8,1 min montrait TOUT décalé (593,1193 pour un [M-H]- théorique 593,1506, -52 ppm, satellites formate 661/729 pareil) ; il a lui-même écarté la saturation : le m/z est correct PARTOUT sur le pic, seule la rapporte isotopique M+1 est déformée par la saturation du monoisotopique (sans effet sur la banque : les scans saturés sortent de toute façon des fenêtres ±10 ppm) ; la vraie cause est un MAUVAIS FICHIER DE RETRITEMENT avec une CALIBRATION EN MODE POS appliquée à une acquisition NEG : « Il faut caler que la méthode de retraitement et la calibration est dans le bon mode, sinon recalibrer sur un autre fichier du dossier dans le même mode d\'acquisition ». CORRECTIF : NOUVELLE fonction mauvais_mode_zone (appelée dans analyser_scans JUSTE AVANT decider_recalibration) : la zone calibrant doit s\'apparier aux références de SON mode ; si elle s\'apparie MIEUX à celles de l\'AUTRE mode (au moins 5 clusters et STRICTEMENT plus que dans son mode), le retraitement et la calibration sont en MAUVAIS MODE -> la zone est VIDÉE (decider rend None silencieusement : AUCUN modèle propre fitté sur des masses fausses n\'est appliqué, et le contrôle de dérive post-run ne mesure pas cette zone) et gerer_calibration_run EMPRUNTE la calibration d\'un autre fichier du même dossier et du même mode (62e, dernier recours un autre dossier du même mode, jamais l\'autre polarité) ; message console+journal « calibrant zone in the WRONG MODE in <fichier> -> N cluster(s) match the POS references better than the NEG ones (M) -> reprocessing method and calibration NOT in the acquisition mode, own zone REJECTED -> calibration borrowed from another file of the same folder, same mode ». S74 NOUVEAU (unitaires mauvais_mode_zone : clusters POS dans un NEG -> True, clusters NEG dans un NEG -> False, clusters NEG dans un POS -> True, zone vide -> False, 3 clusters POS (< 5) -> False ; e2e même dossier que S69 : fichier A NEG sain-décalé +20 ppm CORRIGÉ et MÉMORISÉ, fichier B NEG avec clusters POS en zone calibrant (retraitement POS) -> message WRONG MODE + UNE SEULE AUTO RECALIBRATION (celle de A) + calibration BORROWED de A (same folder, same mode, m/z corrected with its model) -> 2 lignes master erreur ppm < 2, ligne report « Calibration borrowed ... 1 file(s) ... (1 with m/z correction applied) »). VERSION_SCRIPT « 2026-10-30ar ».\n\n\n\nNouveautés couvertes ce tour (30/10/2026, 66e correctif — SEUIL UV SUR LA ZONE UTILE (FRONT / WASH EXCLUS), diagnostic de Stéphane sur 83048-35-5 GC7 29028 : « propre, le script a peut-être été géné par l\'UV (180 800) » — son UV (cube 180-800 nm) est dominé par le FRONT à 1,5 min tandis que le composé élue à 7,5 min en pic UV bien plus petit : le seuil de détection (5 % du max DE chaque trace, 63e) était calculé FRONT COMPRIS -> un composé ~20× plus petit que le front passait sous le seuil sur TOUTES les λ -> aucune fenêtre UV -> relecture complète (mesuré quand même mais RT source MS, pas d\'ancre UV). CORRECTIF : pics_uv_chrom gagne zone_reeq=None ; le max servant au seuil de chaque trace est calculé sur la ZONE UTILE (t >= SEUIL_SOLVANT_MIN et hors zone de ré-équilibration si connue ; repli sur le max global si TOUT le trace est système) ; les pics système restent détectés puis retirés par la logique existante (messages « N system UV peak(s) dropped » inchangés) ; message quand des pics sont sauvés « UV detection: N peak(s) saved by the USEFUL-zone threshold (a system peak up to X times taller would have crushed them under 5% of its max) » + dire français « seuil UV calculé sur la zone UTILE » ; zone_reeq calculé AVANT la détection dans main (passé à pics_uv_chrom) ; extraire_parabens garde zone_reeq=None (front exclu quand même, garde-fou identique). S73 NOUVEAU (unitaire front 40× : pic composé détecté + front toujours retourné ; e2e 83048-35-5-like : front 1,4 min h 40 sur 3 λ + standard h 1,0 à 10,0 -> USEFUL-zone message, ancre ré-élue 10.058, master RT 10.06 source UV, AUCUNE relecture complète). VERSION_SCRIPT « 2026-10-30aq ».\n\n\n\nNouveautés couvertes ce tour (30/10/2026, 65e correctif — IONS CHIMÉRIQUES MS2 RETIRÉS (m/z AU-DESSUS DU PRÉCURSEUR), demande de Stéphane sur SalAc/SalAl 17056 : « Pic UV intense, MS faible, MS2 à 2.14 min » — son spectre MS2 réel contient des ions AU-DESSUS du précurseur (161.0454, 313.0045, 347.0242 > 123.0452 : physiquement impossible pour des fragments = CO-ISOLATION, MS faible + autre composé co-éluant) ; avant : sommer_spectres sommait TOUT sans filtre précurseur (seul top_fragments_precis retirait le pic du précurseur persiste_precurseur) -> les ions chimériques entraient dans le MGF ET pouvaient dominer les ms2_top_fragments du master. CORRECTIF : sommer_spectres et fusionner_energies gagnent precursor_mz=None (un ion m/z > précurseur + PRECURSEUR_FILTRE_DA (0,02) est IGNORÉ) ; ecrire_mgf passe le précurseur théorique ET journalise « MGF chimeric ions (<nom>): N ion(s) ABOVE the precursor X retirés (co-isolated ions: weak MS signal / other compounds eluting) » + dire français « N ion(s) MS2 CHIMÉRIQUES au-dessus du précurseur X retirés du MGF » ; top_fragments_precis filtre AUSSI m/z > précurseur (en plus du précurseur/isotopes existants) ; ms2_fragment_count (comptage BRUT des ions collectés) inchangé. S72 NOUVEAU (unitaires sommer avec/sans précurseur, top_frags filtré ; e2e rutine NEG : MS2 avec vrais fragments 271/255/301 + CHIMÉRIQUES 700.2890/750.3001 PLUS INTENSES à 2 énergies -> message console+journal, MGF sans les chimériques, top_frags master sans les chimériques avec les vrais fragments, composite sans chimériques) ; S28 AJUSTÉ (cas réel 29017 : les 2 ions au-dessus du précurseur 609.6475/639.7306 sont retirés par le 65e AVANT l\'heuristique anti-bruit -> 2/3 suspects, top_frags 3 fragments). VERSION_SCRIPT « 2026-10-30ap ».\n\n\n\nNouveautés couvertes ce tour (30/10/2026, 64e correctif — COMMENTAIRE MS2 ABSENT (demande de Stéphane sur la phloridzine RC5 10868 : « Phloridzin : 8.44 min, bon MS mais MS2 absent. Ajouter un commentaire si MS2 absent ») : un standard MESURÉ (XIC MS1 propre) mais sans AUCUN spectre MS2 était MUET (qualité C, ms2_fragment_count 0, aucune explication console/journal/master) ; NOUVEAU commentaire console+journal « ! <CAS>: MS1 XIC at <RT> min but NO MS2 spectrum (no fragmentation scan of this precursor in the MS window) -> MS1-only bank entry » + message français « MS1 mesuré à ... mais MS2 ABSENT (aucun scan de fragmentation du précurseur dans la fenêtre MS : trigger manqué / énergie ?) -> entrée MS1-seule dans la banque » + note master « MS2 absent (no MS2 scan of this precursor in the MS window) — MS1-only entry » ; les adduits sodium (MS2 délibérément zappés) gardent leur note existante SANS le nouveau commentaire. S71 NOUVEAU (fixture rutine SANS aucun scan MS2 : standard mesuré, message console+journal, qualité C, ms2_fragment_count 0, note master). VERSION_SCRIPT « 2026-10-30ao ».\n\n\n\nNouveautés couvertes ce tour (30/10/2026, 63e correctif — PICS UV SUR TOUTES LES λ (UNION MULTI-λ) + RELECTURE MS COMPLÈTE SI RIEN DANS LES FENÊTRES UV, demande de Stéphane après sa capture myricétine RB8 (EIC m/z 317,0303 clair, mais le pic UV majeur du fichier appartient à un AUTRE composé) : « Myricetine présent, mais pas le pic majoritaire en UV : trouver une parade pour scanner tous les pics UV et trouver le bon ». DIAGNOSTIC : la lecture MS ciblait TOUS les pics UV détectés (26/10) mais la DÉTECTION ne tournait que sur la λ de RÉFÉRENCE auto (280 la plupart du temps) avec un seuil de 5 % du max DE la référence — un standard écrasé sur la λ de référence (pic UV majeur d\'un composé étranger plus gros) n\'obtenait AUCUNE fenêtre de lecture, et le fallback « rien trouvé -> NO rescan » (S2) laissait le fichier à 0 mesuré. CORRECTIF : (1) pics_uv_chrom détecte maintenant sur TOUTES les traces (λ de référence, autres λ, trace somme du cube .u2) — seuil 5 % du max DE CHAQUE trace, cap 12 par trace, FUSION des pics co-élus à ± UV_PICS_FUSION_MIN (0,05 min, hauteur max gardée), cap total UV_PICS_MAX = 16 — NOUVELLES constantes UV_PICS_FUSION_MIN et UV_PICS_MAX ; le check S0 « pics pris sur la trace 280 (pas la 254 plus haute) » a été RÉÉCRIT (l\'union DÉTECTE le pic 254 invisible sur la 280 : c\'est le but) ; le pic majeur t_uv_maj reste élu sur la λ de référence (sommet_uv INCHANGÉ), les pics système sont retirés de l\'union comme avant. (2) NOUVELLE constante RESCAN_COMPLET = True : quand un standard a été cherché et qu\'AUCUN XIC n\'est trouvé dans les fenêtres UV, le fichier est RE-LU en MS COMPLET (« no standard in ANY UV window ... -> COMPLETE MS re-reading ») — le RT est pris sur le XIC (source MS, branche « misleading major UV peak (rescan) » jusqu\'ici dormante) : le standard qui élue hors de toute fenêtre UV détectée est quand même mesuré ; RESCAN_COMPLET = False conserve l\'ancien comportement « NO rescan ». S2 RÉÉCRIT (run 1 : le standard à 15,56 min hors fenêtre est MESURÉ par la relecture complète, RT source MS, messages rescan ; run 2 : RESCAN_COMPLET = False -> ancien comportement NO rescan, 0 mesuré, RUN « 0 standard DETECTED ») ; S70 NOUVEAU (unitaires union/fusion/cap dans S0 ; e2e cas myricétine : pic étranger majeur à 7,46 sur la λ de référence 280, standard visible SEULEMENT à 254 à 8,52 -> union = 2 pics UV -> fenêtre MS sur chacun -> XIC 8,62 trouvé, ancre = pic UV le plus proche 8,620, RT source UV, AUCUNE relecture complète, master RT 8.62 source UV). VERSION_SCRIPT « 2026-10-30an ».\n\n\n\nNouveautés couvertes ce tour (30/10/2026, 62e correctif — CALIBRATION MS EMPRUNTÉE SI ZONE CALIBRANT MANQUANTE OU DÉFECTUEUSE + COMPOSÉ JAMAIS CHERCHÉ DANS LA ZONE CALIBRANT, demande de Stéphane : « Si calibration MS manquante ou défectueuse : prendre calibration d\'un fichier du meme dossier ET du meme mode, sinon d\'un autre dossier (et meme mode) en dernier recours. PS : ne cherche pas le composé dans la zone de calibration des masses !!! » : corr = le retour de decider_recalibration ne DISTINGUE PAS une zone SAINE (dérive fittable sous le seuil -> nothing to correct) d\'une zone MANQUANTE (moins de 5 clusters appariés) ou DÉFECTUEUSE (aucun modèle fittable) — NOUVELLES fonctions etat_zone_calibrant ((n_paires, ajust) via appairer_clusters + ajuster_correction_ppm) et gerer_calibration_run (appelée dans analyser_scans juste après decider : corr non None -> modèle MÉMORISÉ par (dossier, polarité) dans _CALIBRATIONS_RUN ; corr None + ajust non None = zone SAINE -> modèle identité (0, 0) mémorisé ; corr None + ajust None = MANQUANTE/DÉFECTUEUSE -> calibration EMPRUNTÉE : d\'abord un fichier du MÊME DOSSIER et du MÊME MODE, en dernier recours un autre dossier du même mode (jamais l\'autre polarité) ; rien d\'empruntable -> m/z laissés non corrigés (comportement antérieur) ; le modèle emprunté est appliqué AUSSI aux pics du calibrant (le contrôle de dérive post-run mesure l\'APRÈS) ; message « calibration BORROWED from <fichier> (same folder, same mode / another folder, same mode): m/z corrected with its model » console + journal ; captures _EMPRUNTS_CALIBRATION_RUN remises à zéro par run (accumulées en session multi-dossiers -> le repli inter-dossiers marche en interactif), ligne report « - Calibration borrowed (calibrant zone missing or defective): N file(s) borrowed the calibration of another file (M with m/z correction applied) — same folder first, another folder as a last resort, always the same mode » ; analyser_scans gagne calib_dossier/calib_fichier (passés par analyser_source avec le VRAI chemin du fichier, PAS la copie temporaire du .d). PS HONORÉ DÉFENSIVEMENT : les sauts MS1/MS2 « rt < RT_MIN_XIC » deviennent « rt < RT_MIN_XIC OU rt DANS la zone calibrant » — un composé n\'est JAMAIS cherché dans la zone de calibration des masses (aujourd\'hui 0,10-0,25 min < RT_MIN_XIC = 0,3 donc sans effet, mais explicite et testable). VERSION_SCRIPT « 2026-10-30am ». S69 NOUVEAU (unitaires etat_zone_calibrant : 3 clusters -> (3, None) ; 8 sains -> ajust non None ; 6 paires dont 2 à +40 ppm -> MAD rejette -> (6, None) DÉFECTUEUSE ; unitaires gerer_calibration_run avec sauvegarde/restauration des globales : corrige mémorise, sain mémorise (0, 0), manquant emprunte même dossier, modèle (0, 0) emprunté -> sans correction mais compté, cross-dossier dernier recours, un POS JAMAIS emprunté pour un NEG, banque vide -> non corrigé ; unitaire PS : RT_MIN_XIC monkeypatché à 0,05 -> un pic du composé À 0,20 min (zone calibrant) N\'EST PAS dans le XIC, le pic à 0,40 min l\'est ; e2e même dossier : fichier A (calibrant 8 clusters à +20 ppm) CORRIGÉ et MÉMORISÉ, fichier B (3 clusters = zone manquante, standard décalé +20 ppm) EMPRUNTE la calibration de A (same folder, same mode, m/z corrected with its model) -> 2 lignes master erreur ppm < 2, FINISHED 1 standard / 2 files, ligne report « Calibration borrowed ... 1 file(s) ... (1 with m/z correction applied) »).\n\n\n\nNouveautés couvertes ce tour (30/10/2026, 61e correctif — PICS SYSTÈME UV IGNORÉS (front de solvant + ré-équilibration du gradient), décision de Stéphane après son diagnostic DataAnalysis de l\'acide malique (creux UV à 1,8 min, pic UV de wash à ~19 min, ion 133,0143 clair en MS) : « Mesurer sur le MS, il n\'y a pas de front de solvant détecté en MS comme tu peux le voir, mais juste en UV » : les pics UV du FRONT (< SEUIL_SOLVANT_MIN = 2,5 min) et de la ZONE DE RÉ-ÉQUILIBRATION (retour au %B initial après le palier max -> fin du gradient) sont des artefacts UV-only (rien n\'y élue) ; NOUVELLES fonctions zone_reequilibrage (parse le « gradient ... » du résumé de méthode décodé ; None si méthode absente/illisible/sans retour au %B initial) et pic_uv_systeme (cause ou None) ; le pic UV MAJEUR système -> bandeau « major UV peak ... = SYSTEM PEAK ... -> ignored » + les pics système sortent de la liste de détection (« N system UV peak(s) dropped ... genuine UV peak(s) kept ») ; un pic UV GENUIN reste -> il devient l\'ancre (« genuine UV peak retained as the anchor at ... ») ; AUCUN pic genuin -> t_uv_maj = None -> lecture MS COMPLÈTE (RT pris sur le XIC, « NO genuine UV peak -> COMPLETE MS reading ») ; la MESURE 58e d\'offset UV->MS est SAUTÉE quand le majeur est un pic système (sinon l\'offset serait mesuré sur un artefact) ; système SEUL -> pureté, λmax et spectres UV NON rapportés (rsd/pts_uv None, note « UV purity not computable ») + note master « major UV peak = system peak ... ignored » (RT from the MS XIC si système seul, UV anchor re-elected sinon) ; note_solvant et analyse_fiable INCHANGÉS (un RT MS < 2,5 min reste noté front / exclu des moyennes). VERSION_SCRIPT « 2026-10-30al ». S0c mis à jour (le solvant majeur à ~1,1 min -> bandeau SYSTEM PEAK + pic système retiré de la détection + ancre ré-élue 10,000 min ; le check « RT of the CLOSEST UV peak retained » devient une ABSENCE — l\'ancre ré-élue EST le pic du standard, RT 10,00 source UV inchangé grâce au skip de la mesure d\'offset) ; S68 NOUVEAU (unitaires zone_reequilibrage M2 -> (17.01, 20.0) / M1 -> (19.01, 22.0) / vide / sans retour + pic_uv_systeme front/wash/genuin ; e2e WASH : .m avec gradient M2 (retour 2 %B à 17,01 min, fin 20) + UV = pic de wash à 19 min SEUL -> SYSTEM PEAK (gradient re-equilibration (17.01-20.00 min)) + COMPLETE MS reading, master RT 2.10 source MS + notes system peak + UV purity not computable, λmax/pureté VIDES, AUCUN spectre UV du cube, AUCUNE mesure d\'offset ; e2e FRONT : UV = front 1,0 min seul + MS à 9,5 min -> RT 9.50 source MS + note system peak).\n\n\n\
Nouveaut\u00e9s couvertes ce tour (29/10/2026, 59e correctif \u2014 MARQUEURS offset_on/offset_off SUPPRIM\u00c9S DES NOMS DE FICHIERS CHROM, correction de St\u00e9phane : \u00ab Il doit en \u00eatre de m\u00eame pour les donn\u00e9es UV (que pour les m/z), donc m\u00eame si j\'avais appliqu\u00e9 un offset sur DataAnalysis, les donn\u00e9es resteraient brutes. Cette histoire d\'offset on/off dans le nom du chromato n\'a pas de sens en fait \u00bb). CORRECTIF : trouver_chrom_uv ne cherche PLUS les marqueurs offset_on/offset_off dans les noms de fichiers de UV/chrom (l\'ancien m\u00e9canisme mettait l\'offset \u00e0 0 s pour offset_on et affichait \u00ab mixed offset markers \u00bb) : un export UV est TOUJOURS brut (aucune donn\u00e9e n\'est jamais modifi\u00e9e, ni m/z ni UV), l\'offset UV->MS est le D\u00c9FAUT UV_OFFSET_SEC (6,0 s) puis la MESURE 58e par dossier (pic UV majeur <-> XIC majeur) le remplace ; le message d\'aide \u00ab expected UV: UV/chrom/%s_%snm.txt \u00bb ne cite plus le suffixe _offset_off (les fichiers D\u00c9J\u00c0 export\u00e9s avec ce suffixe restent lus sans changement \u2014 l\'appariement se fait par pr\u00e9fixe de nom). VERSION_SCRIPT \u00ab 2026-10-29aj \u00bb. S66 NOUVEAU (chrom nomm\u00e9 ..._offset_on_280nm.txt : marqueur IGNOR\u00c9 -> banni\u00e8re \u00ab offset 6.0 s \u00bb \u00e0 la lecture, mesure 9,5 s + r\u00e9-ancrage comme tout fichier UV, RT 10.06, PLUS de \u00ab mixed offset markers \u00bb).\n\n\n\
Nouveautés couvertes ce tour (29/10/2026, 58e correctif — OFFSET UV->MS MESURÉ UNE FOIS PAR DOSSIER, demande de Stéphane : « Comment est prise la valeur d\'offset entre UV et MS ? Valeur calculée ? » puis « je préfère qu\'il soit calculé 1 fois sur un fichier par dossier traité plutôt qu\'une valeur fixe » ; appariement validé par Stéphane : PIC UV MAJEUR <-> XIC MAJEUR du fichier-calibration). CORRECTIF : le PREMIER fichier du dossier avec UV + standard mesuré calcule delta = (sommet XIC majeur - t_uv_maj + offset/60) x 60 ; NOUVELLE constante OFFSET_UV_MAX_S = 30 s : |delta| trop grand (pic UV majeur = impureté) -> mesure ÉCARTÉE ; l\'offset mesuré (fixtures : 9,5 s — pic UV brut 9,9 / XIC 10,0583) est utilisé pour le fichier-calibration LUI-MÊME (RÉ-ANCRAGE : t_uv_maj et pics UV décalés, bandeau « RE-ANCHORED with the measured offset (6.0 s -> 9.5 s) ») ET pour tous les fichiers SUIVANTS du dossier (appliqué dès la lecture UV, bandeau « chromatogrammes UV : ... offset 9.5 s ») ; les marqueurs offset_on/offset_off des noms de fichiers chrom RESTENT PRIORITAIRES ; aucun fichier mesurable -> REPLI 6,0 s + journal « UV->MS offset NOT measurable in folder ... -> default 6.0 s kept » (aussi imprimé au changement de dossier). CONSÉQUENCE fixtures : les RT des lignes UV sont ALIGNÉS sur les XIC (10,00 -> 10,06 ; quercétine S15 8,00 -> 8,06), RI recalculés (867 -> 869, 877 -> 879, moyen 872 -> 874, extrapolés S22 700 -> 702 et 1000 -> 1002). VERSION_SCRIPT « 2026-10-29ai ». S0 +1 check (OFFSET_UV_MAX_S == 30.0) ; ~31 checks existants mis à jour (RT 10.06 / RI 869-879-874 / 702-1002, cellules xlsx) ; S65 NOUVEAU (dossier à 2 fichiers rutine : fichier 1 mesure 9,5 s et est ré-ancré -> RT 10.06 ; fichier 2 XIC 12,0583 / UV brut 11,9 lu avec l\'offset mesuré -> RT 12.06 ; RI 869 et 935 extrapolé ; dossier leurre : le pic UV MAJEUR est une impureté à 5 min -> delta ~303 s ÉCARTÉ -> « NOT measurable ... default 6.0 s kept », RT reste 10.00).\n\n\n\
Nouveautés couvertes ce tour (29/10/2026, 57e correctif — ADDUITS OBLIGATOIREMENT CO-ÉLUS AVEC L\'ION PRINCIPAL, demande de Stéphane après le diagnostic des faux [M+HCOO]- à ~16 min / front 0,88 min de la série NEG 29xxx du run 260123 : « il faut oublier les valeurs qui sortent de la gamme de RT du [M-H]- ou [M+H]+, et ne pas chercher des adduits ailleurs qu\'au temps de rétention de l\'ion principal (+/- 0.1). les adduits sont OBLIGATOIREMENT co-élué. Il ne peut pas en être autrement »). DIAGNOSTIC : la contrainte de groupe ([M-H]-/[M+H]+ = référence, autres adduits contraints à ± FENETRE_ADDUITS_MIN) ne tournait QU\'en mode SANS UV — en mode UV chaque adduit était ancré sur SON PROPRE XIC via le pic UV le plus proche : le faux formiate à ~16 min survivait parce qu\'une IMPURETÉ UV co-éluait là (analyses 29007/29016/29018/29021/29025/29035/29038 du 28/10). CORRECTIF : (1) FENETRE_ADDUITS_MIN 0.5 -> 0.1 min (co-élution stricte avec l\'ion principal) ; (2) NOUVELLE constante FENETRE_ANCRAGE_MIN = 0.5 min qui conserve le comportement historique de l\'ancrage UV (pic_uv_cible, contraindre UV) et du filtre/attachement MS2 ; (3) la passe de GROUPE tourne maintenant dans les DEUX modes (UV et sans UV), APRÈS l\'ancrage UV : chaque adduit est re-contraint à ± 0.1 min du sommet MS de l\'ion principal ([M-H]- en NEG, [M+H]+ en POS, repli adduit le plus intense) — PAS de vrai pic dans la fenêtre -> NOT RETAINED (message reformulé « adducts are OBLIGATORILY co-eluting: impurity, noise or wrong peak »), la valeur hors gamme est OUBLIÉE ; contraindre gagne un paramètre fenetre. VERSION_SCRIPT « 2026-10-29ah ». S18 RÉÉCRIT (adduit co-élus +0.058 min RETENU avec son MS2 ; leurres +0.358/+0.658 min REJETÉS NOT RETAINED — l\'ancien S18 attendait leur rétention à ± 0.5) ; S64 NOUVEAU (régression du bug réel 260123 : mode UV avec impureté UV à 16 min + faux [M+HCOO]- intense à 16 min -> NOT RETAINED, master 1 seule ligne [M-H]- à 10.00, message co-eluting au journal).\n\n\n\
Nouveautés couvertes ce tour (29/10/2026, 56e correctif — RI PAR FAMILLE DE MÉTHODE CHROMATOGRAPHIQUE, demande de Stéphane après le 55e : « Le calcul du Retention Index est également lié à une méthode donnée. On pourra concaténer par la suite si pas de variation en fonction de la méthode. C\'est pour cela que je préconise le calcul de RT/RI par rapport à une méthode chromatographique donnée (M1, M2, ...) »). CORRECTIF : ecrire_synthese REGROUPE les acquisitions par FAMILLE chromatographique (les 5 paramètres, clé identique à celle des codes M1/M2) pour le RT ET pour le RI -> la moyenne/variation RT reste la famille MAJORITAIRE, le RI parabens du tableau n\'est affiché que si le RI couvre UNE SEULE famille (plusieurs familles -> RI vidé, comme déjà le comportement RT) ; NOUVELLE colonne RI_by_method du summary (dict + xlsx) qui liste chaque famille « label: mean (var v, n=N) » (label = code M1/M2 connu, repli code_methode_courte) quand le RI couvre PLUSIEURS familles — la CONCATÉNATION inter-méthodes reste possible plus tard en comparant les familles RI_by_method ; RÈGLE DE FUSION des clés héritées : une ligne SANS température de four et une ligne AVEC (même colonne/flux/gradient/solvants) poolent dans la MÊME famille ; une méthode INCONNUE (texte vide -> clé « ? ») ne bloque JAMAIS le RI moyen ; le report ajoute le point INFO « parabens RI spans N chromatographic method(s) — RI per method: ... (table RI = single method only) ». VERSION_SCRIPT « 2026-10-29ag ». S63 NOUVEAU (unitaires ecrire_synthese : 3 acquisitions famille A + 1 famille B -> RI du tableau VIDE + RI_by_method « 5-100%B/22min: 872 (var 4, n=3) ; 2-100%B/20min: 890 (var 0, n=1) » et RT_by_method inchangé ; famille unique -> RI moyen affiché et RI_by_method vide ; fusion héritée sans/avec température -> UNE famille et RI moyen affiché ; deux températures DIFFÉRENTES -> deux familles et RI vidé ; méthode vide -> RI moyen affiché).\n\n\n\
Nouveautés couvertes ce tour (29/10/2026, 55e correctif — FAMILLE CHROMATOGRAPHIQUE = LES 5 PARAMÈTRES, demande de Stéphane après le 54e : « famille chromatographique liée à une colonne, un flux, une température de colonne, un gradient, des solvants de manière équivalent. Si l\'un change, la méthode chromatographique est considérée différente. D\'où la nécessité de pouvoir comparer ces données entre elles »). CORRECTIF : cle_famille_methode REFONDUE en signature (colonne, flux, gradient, four, solvants, texte) — la clé = les 5 paramètres NORMALISÉS « colonne|flux|gradient|four|solvants », CHACUN change la famille (et donc le code M1/M2...) ; les paramètres manquants sont DÉCODÉS du texte (colonne par « column X », flux/gradient/température par _decouper_resume) ; repli sur code_methode_courte quand colonne+flux+gradient sont TOUS vides (méthode illisible). Le TEXTE de méthode du master (et de la colonne method) GAGNE « ; column temp N °C » quand la température est connue (lire_methode ne la portait pas) -> le texte d\'un run et la ligne du registre donnent la MÊME clé. COMPATIBILITÉ des lignes HÉRITÉES sans température : _cle_sans_four (variante clé sans four) + _code_famille_connue (clé exacte PUIS variante) pour le backfill et etiquette_methode ; enregistrer_methode enregistre AUSSI les variantes sans four. GARDE anti-doublon : un retour à des paramètres DÉJÀ enregistrés n\'ajoute PAS de ligne identique (l\'alerte de dérive [OVEN:]/[FLOW:] reste émise contre la ligne la plus RÉCENTE). VERSION_SCRIPT « 2026-10-29af ». S62 NOUVEAU (unitaires : clé identique depuis les champs et le texte, variante sans four pour texte hérité, 1 paramètre change -> clé différente pour CHACUN des 5, registre 40 °C -> 45 °C -> codes M1/M2 + alerte [OVEN:] ; retour à 40 -> alerte inverse + code M1 retrouvé + AUCUNE ligne dupliquée) ; S32 : la ligne du run 5 (flux 0.400, four 45) porte maintenant M2 (elle diffère de la ligne migrée 0.300) ; S61 : meth61 du master porte la colonne et la température.\n\n\n\
Nouveautés couvertes ce tour (29/10/2026, 54e correctif — FAMILLES CHIMIQUES + CODES DE MÉTHODE CHROMATOGRAPHIQUE + LISTE DES COMPOSÉS À VÉRIFIER + SEUIL PPM ADAPTÉ, les 5 demandes de Stéphane après le run n°5 dossier 210411_standards flavo (version ad, 474 fichiers, 53 composés, 1447 lignes). (1) « faudrait rajouter les familles chimiques dans le Summary » : NOUVELLE colonne chemical_family du summary (dict + xlsx) remplie par famille_chimique (glycosides explicites rutin/hesperidin/vitexin... -> Flavonol/Flavanone/Flavone glycoside ; aglycones quercetin/catechin/apigenin -> Flavonol/Flavan-3-ol/Flavone ; Phenolamide en tête ; Hydroxybenzoic/Hydroxycinnamic/Coumarin/Stilbene/Phenolic alcohol-aldehyde-ketone/Organic acid/Lignan/Simple phenol/Lipid ; repli Other). (2) codes de méthode : le registre standards_bank_methods.csv passe à 9 colonnes (chromatographic_method;method_code;column;flow;gradient;Oven temperature;solvents) — chaque FAMILLE chromatographique (bornes du gradient + durée, flux ignoré) reçoit un code M1, M2... PERSISTÉ d\'un run à l\'autre (migration des 3 anciens formats, enrichissement EN PLACE, idempotence octet pour octet) ; NOUVELLE colonne chromatographic_method du master (code de la ligne mesurée + BACKFILL des lignes héritées vides) ; RT_by_method du summary et le point INFO du report affichent le code quand la famille est connue. (3) liste des composés à vérifier : le report termine par « Compounds with ALERT checks (N): ... » puis « Compounds with CHECK checks (N): ... » (priorité ALERT, labels « nom (CAS) »), aussi dit en console. (4) seuil ppm ADAPTÉ : RAPPORT_PPM_MAX_BAS_MZ = 10 ppm pour les composés SOUS 200 m/z (SEUIL_BAS_MZ, masse la plus petite du composé), 5 ppm au-dessus — le point CHECK affiche le seuil appliqué. (5) parseur : le CAS collé DIRECTEMENT au nom sans séparateur (« 1-4DicaffQuinAc1182-34-9_NEG_... », le 9e fichier ignoré du run n°5) est désormais trouvé. VERSION_SCRIPT « 2026-10-29ae ». S61 NOUVEAU (unitaires : famille_chimique sur 8 noms réels, seuil_ppm 10/5, CAS collé sans séparateur, codes M1/M2 par famille + idempotence du registre ; e2e : 2 fichiers rutine à RT écartés -> master colonne chromatographic_method M1 sur les lignes mesurées ET sur la ligne héritée backfillée, registre 1 code M1, report « Compounds with ALERT checks (1): rutine (153-18-4) »).\n\n\n\
Nouveautés couvertes ce tour (29/10/2026, 53e correctif — PARSEUR DE NOMS ÉLARGI + GRADIENT .m ILLISIBLE SIGNALÉ, diagnostic du run réel n°4 dossier 260123_Standards_flavo (version ab, 873 fichiers, 63 composés, 771 lignes) : 450 fichiers ignorés « no CAS in the name » car le mode d\'acquisition est collé au CAS par « + »/« - » ou le fichier commence directement par le CAS). CORRECTIF : les 2 regex CAS de parse_nom_fichier acceptent « _ », « + » et « - » comme délimiteur APRÈS le CAS (le suffixe d\'injection « CAS-2 » est conservé) -> « Acacetin_480-44-4+MS2_2040_... », « 121-32-4+MS2_10e_... », « 1-4DicaffQuinAc_1182-34-9-MS2_10e_... », « Spiraeosid_20229-56-5+_RE5_... » sont désormais cherchés (polarité par détection des scans 48e quand absente du nom) ; les MS2 multi-énergies de ces 450 fichiers entreront dans la banque au prochain run. LIGNE DE RAPPORT : quand le dossier .m est trouvé mais que le gradient n\'a pas pu être lu (cas réel 29014.m : ligne 260123 du registre avec gradient/débit/température VIDES -> les ALERT RT 7-9 min entre la série NEG 29xxx et POS 28xxx restent dans la MÊME famille de méthode), le report ajoute « LC method parameters: flow and gradient could not be read from the method folder — RT per method may mix different gradients under this method name ». VERSION_SCRIPT « 2026-10-29ad ». S60 NOUVEAU (unitaires : les 4 conventions de collage +/- et CAS en tête parsent le CAS, le suffixe CAS-2 reste intact ; e2e : 3 fichiers rutine à CAS collé mesurés + blanc MeOH toujours ignoré, journal SANS « no CAS in the file name » pour les 3, report AVEC la ligne gradient illisible avec un hystar.method colonne seule).\n\n\n\
Nouveautés couvertes ce tour (29/10/2026, 50e correctif — PURETÉ SUR TRACES CORRIGÉES + RT PAR FAMILLE DE MÉTHODE, diagnostic des sorties réelles du run 210411 uploadées par Stéphane. (1) « il manque des puretés » : EXACTEMENT les 20 lignes catéchine (10 fichiers NEG 21816-21820 + POS 22491-22495, x 2 adduits), λmax 270/249 nm PILE dans la zone du DAD défectueux 2018 (canaux inversés 240-371 à 240-379 nm sur ses 10 fichiers -> TOUTES les λ candidates 254/280/320/360 dans la zone) ; la pureté = RSD du rapport des 2 traces les plus absorbantes (≥ 5 points entre 10-90 % de la hauteur) et les traces utilisées étaient BRUTES (seul le spectre .u2 était corrigé) -> RSD impossible -> case vide MUETTE. CORRECTIF : NOUVELLE fonction corriger_traces_uv (médiane = ligne de base ; écart moyen NÉGATIF dans la fenêtre du pic -> trace RETOURNÉE v -> base + |v - base|, même correction que le spectre) appliquée AVANT purete_uv + ligne journal « inverted λ trace(s) sign-corrected » ; une pureté TOUJOURS vide malgré des traces devient EXPLIQUÉE : note master « UV purity not computable (unusable UV traces...) » + CHECK report par composé + ligne Global checks. (2) « méthodes différentes pour un même composé : ne pas comparer des RT qui n\'ont rien à voir ; incrémenter le ID_feature ? » : le feature_id CONTIENT DÉJÀ la méthode (CAS_POL_MÉTHODE_ADDUIT, jamais fusionné ligne à ligne) et le RT_mean ne poolait DÉJÀ que la famille MAJORITAIRE (methode_chromato, code de série ignoré) — mais l\'exclusion des autres familles était SILENCIEUSE. CORRECTIF (choix de Stéphane : stats par famille) : NOUVELLE colonne RT_by_method du summary (« code: mean (var v, n=N) » pour CHAQUE famille, vide si une seule) + NOUVELLE fonction code_methode_courte (« 5-100%B/22min », bornes du gradient + durée, code de série ignoré) + point INFO report « measured with N chromatographic method(s) — RT per method: ... ». La catéchine retrouvera sa pureté au prochain run de ses fichiers. VERSION_SCRIPT « 2026-10-29aa ». S58 NOUVEAU (2 runs : λ 254/360 en DIPS NÉGATIFS + λ 280 saine -> pureté REMPLIE + journal sign-corrected ; 1 seule λ -> pureté vide MAIS note master + CHECK report + Global checks) ; S59 NOUVEAU (unitaires code_methode_courte + ecrire_synthese multi-familles : RT_mean 10.05/0.10/3 PAS un mélange 10-13, RT_by_method liste les 2 familles, 1 famille -> vide ; e2e master seedé 4 lignes rutine 3xfamille A + 1xfamille B + fichier CAS absent -> report INFO + summary xlsx RT_by_method).\n\n\n\
Nouveautés couvertes ce tour (29/10/2026, 49e correctif — LIGNE RUN EXPLICITE SUR LES ZÉROS, retour de Stéphane après le run 210411 : « 0 standard(s) porte à confusion : on a l\'impression que tu ne détectes pas le pic d\'intérêt alors que c\'est juste qu\'il n\'est pas encore entré dans le master. C\'est incompréhensible pour quelqu\'un qui ne connaît pas le script (même pour moi !) »). CORRECTIF : la ligne RUN ne dit PLUS JAMAIS « 0 standard(s) » sans cause — (1) cibles cherchées, rien trouvé -> « 0 standard DETECTED (N target(s) searched, nothing found — see the report) » (vrai problème de détection/fenêtre UV, le fichier reste dans la capture _ZERO_STANDARDS_RUN -> report ALERT) ; (2) composé absent de la banque -> « NO standard searched (CAS xxx not in the bank yet) » (rien n\'a été cherché, aucun pic regardé) ; (3) sans CAS -> aucune ligne RUN (inchangé, message « no CAS in the file name »). Les lignes à N > 0 restent BYTE-IDENTIQUES (« N standard(s) » / « N standard(s), M adduct(s) »). VERSION_SCRIPT « 2026-10-29z ». S2 +1 check (ligne RUN « 0 standard DETECTED (2 target(s) searched...) ») ; S57 NOUVEAU (master rutine + fichier « 117-39-5_..._28995.mzXML » SANS polarité dans le nom et SANS scan lisible (mzXML vide) -> journal « no POS/NEG in the name and NO MS scan readable », ligne RUN « NO standard searched (CAS 117-39-5 not in the bank yet) », run 0 standard / 1 fichier SANS erreur, report « NO standard measured: 0 » — le cas confusion 210411 ne peut plus être pris pour un échec de détection).\n\n\n\
Nouveautés couvertes ce tour (28/10/2026, 47e correctif — LISTE D\'EXCLUSION MANUELLE, demande de Stéphane : « je n\'ai pas réussi à exclure le fichier en ALERT » (hyperoside 21772 nommé NEG, acquis POS — le script scanne RÉCURSIVEMENT tous les .d, aucun mécanisme d\'exclusion n\'existait). CORRECTIF : NOUVELLE constante FICHIER_EXCLUSIONS = standards_bank_exclusions.txt À CÔTÉ DU SCRIPT (même dossier que la banque) ; NOUVELLES fonctions lire_exclusions_manuelles (une exclusion par ligne : nom de fichier .d OU mzXML, insensible à la casse, l\'extension est FACULTATIVE, un chemin complet est réduit à son nom, lignes vides et « # » ignorées ; fichier absent -> ensemble VIDE : comportement inchangé) et _fichier_exclu (nom exact OU nom sans extension) ; dans main() les fichiers exclus sont PASSÉS APRÈS le filtre parabènes : ni mesurés, ni comptés (Files processed / bandeau Data / FINISHED), ni alertés ; capture run _EXCLUSIONS_RUN (vidée comme les autres captures, cumulée en session multi-dossiers) -> bandeau journal « N file(s) EXCLUDED manually (...) » + entrée d\'exclusion SANS correspondance signalée (« matched NO file this run ») + report Global checks « File(s) excluded manually (...) : N — liste ». VERSION_SCRIPT « 2026-10-28x ». S44 +3 checks unitaires 47e (liste absente -> VIDE ; lecture : commentaires/vides/casse/guillemets/chemin ; _fichier_exclu : exact, sans extension, non-exclu) ; S55 NOUVEAU (rutine + quercétine mzXML, master 2 lignes, exclusions.txt listant la quercétine SANS extension + un commentaire + une entrée fantôme -> run 1 fichier/1 standard : rutine MESURÉE, quercétine PAS mesurée, bandeau EXCLUDED, report « excluded manually », entrée fantôme « matched NO file » ; AUCUN run du harnais ne lit le fichier par défaut posé à côté du script).\n\n\n\
Nouveautés couvertes ce tour (28/10/2026, 48e correctif — POLARITÉ DÉTECTÉE DES SCANS QUAND LE NOM N\'EN A PAS, question de Stéphane après le run 210411 (« est-ce que l\'évocation du mode POS NEG est vraiment utile dans le script ? On peut pas virer ? » — les 57 fichiers « 121-32-4_MS2_10e_BA5_01_17052.d » portent un CAS VALIDE mais PAS de POS/NEG -> jamais intégrés) : la MESURE n\'utilise de toute façon JAMAIS la polarité du nom (cibles choisies par CAS seul, chaque cible ne regarde que les scans de SA polarité) — le jeton ne servait qu\'à CRÉER la ligne d\'un composé absent (adduits par défaut) et à l\'alerte MISMATCH. CORRECTIF : NOUVELLE fonction detecter_polarites(fpath) (mzXML = lecture paresseuse des attributs polarity avec recouvrement de morceaux 32 octets ; .d natif = les 50 PREMIERS scans via pyBaf2Sql, le cache SQLite construit profite à la mesure ; stop dès les 2 polarités vues ; retour = ensemble POS/NEG) ; ajouter_composes_dossier GAGNE le paramètre polarites_detectees = dict fichier -> polarités — un nom sans POS/NEG n\'est plus ignoré si les polarités réelles sont fournies (une ligne par polarité détectée, adduits par défaut, dédoublonnée par (CAS, pol)) ; dans la boucle de run, un fichier dont le CAS est ABSENT de la banque et dont le nom n\'a PAS de polarité déclenche la DÉCOUVERTE PARESSEUSE (anti-doublon par CAS via _CAS_DETECTES_RUN, vidé comme les autres captures) : détection -> lignes créées -> identité par la cascade web (completer_master_pubchem) -> cibles ajoutées via la NOUVELLE fonction _cibles_de_ligne(row) (même construction que la boucle cibles du run) -> le composé est MESURÉ DANS LE MÊME RUN ; si les scans sont illisibles -> « no POS/NEG in the name and NO MS scan readable » et le fichier reste non cherché. VERSION_SCRIPT « 2026-10-28y ». S44 +3 checks unitaires 48e (detecter_polarites NEG/POS ; ajouter avec polarités détectées -> 1 ligne NEG, sans -> 0 ; _cibles_de_ligne -> 2 cibles) ; S56 NOUVEAU (master rutine + fichier « 117-39-5_MS2_10e_BA5_01_17052.mzXML » SANS polarité, scans NEG, cache PubChem pré-rempli -> run 1 standard : ligne 117-39-5 NEG créée avec adduits NEG par défaut, identité web, MESURÉE, PAS de ligne POS fantôme, bandeau « polarity DETECTED from the MS scans (NEG) »).\n\n\n\
Nouveautés couvertes ce tour (28/10/2026, 46e correctif — ALERTE POLARITY MISMATCH (nom vs acquisition), retour hyperoside : « le 21772 est un NEG 10eV, pas 20 eV ; le 21771 est un POS, pas un NEG » — captures +MS 465,1139 / [M+Na]+ 487,0967 (POS !) dans un fichier nommé NEG, -MS2 10,0 eV dans un fichier nommé 20eV ; la polarité utile est TOUJOURS celle des DONNÉES (analyser_scans ne cherche une cible QUE dans les scans de sa polarité), le NOM ne sert qu\'à choisir la ligne de banque et l\'étiquette énergies (le 10eV/20eV du nom n\'est PAS un filtre). NOUVELLE fonction _controler_polarite_nom appelée par analyser_source AVEC LE VRAI CHEMIN du fichier lu — JAMAIS _FICHIER_COURANT (piège trouvé par S17 après sc_mgf_bruit : pendant la lecture des étalons RI il pointe encore sur le dernier STANDARD de la boucle principale -> fausse alerte au nom d\'un AUTRE fichier, et la ligne durable « — 6 anchor(s) » disparaissait de la console) ; un fichier dont les scans sont TOUS de l\'autre polarité que son nom est capturé (_POLARITE_MISMATCH_RUN) -> journal + ALERT du report. VERSION_SCRIPT « 2026-10-28w ». S44 +2 checks unitaires 46e.\n\n\n\nNouveautés couvertes ce tour (28/10/2026, 42e correctif — MULTI-DOSSIERS MODE NATIF : DOSSIER_BAF RECALCULÉ à chaque run, retour réel de Stéphane après le 41e : « ce n’est pas du tout ce que j’ai vu, j’ai vu 4 fois le même dossier traité jusqu’au bout, puis reprise toujours du même dossier » (4 chemins glisser-déposés en même temps) — DIAGNOSTIC : en mode natif .d la liste des fichiers vient de la GLOBALE DOSSIER_BAF (fichiers = trouver_dossiers_baf(DOSSIER_BAF)), et le bloc de détection de main() ne s’exécutait que « if dossier and not DOSSIER_BAF » : posée au PREMIER dossier, la globale n’était PLUS JAMAIS mise à jour -> les dossiers 2, 3, 4 RE-MESURAIENT LE DOSSIER 1 à chaque appel (mesure complète puis « reprise » du même dossier : boucle apparente sans fin) ; les scénarios multi-dossiers du harnais (S45/S49) sont en mode MZXML -> le bug était invisible. CORRECTIF : DOSSIER_BAF est RECALCULÉ à CHAQUE run depuis le dossier demandé (recalcul si .d trouvés, REMISE À VIDE sinon -> repli mzXML du dossier courant) ; une constante DOSSIER_BAF réglée à la main dans le script garde la priorité (capturée à l’import : _DOSSIER_BAF_UTILISATEUR) ; le bandeau « Native mode: .d folder provided » n’est imprimé qu’au CHANGEMENT de dossier. VERSION_SCRIPT « 2026-10-28s ». S54 NOUVEAU (run 1 : dossier 1 = mzXML rutine + un .d avec analysis.baf (détection native, repli mzXML sans pyBaf2Sql) -> DOSSIER_BAF == dossier 1, rutine MESURÉE ; run 2 SANS re-configuration : dossier 2 = mzXML quercétine SEUL -> DOSSIER_BAF REMIS À VIDE, quercétine MESURÉE, la rutine du dossier 1 ABSENTE de la console du run 2 (régression du bug : avant le 42e le run 2 re-mesurait le dossier 1)).\n\n\nNouveautés couvertes ce tour (28/10/2026, 41e correctif — PAUSE DE STOCKAGE BORNÉE + COPIE LOCALE SANS RETENTATIVE, bug réel multi-dossiers de Stéphane : « il est en boucle sur le traitement du premier dossier sans jamais s’arrêter ni passer au suivant » avec bandeaux « PAUSED — the run will CONTINUE » / « still waiting » en boucle — DIAGNOSTIC : sur un serveur WiFi instable, la reprise (19e) RELISAIT analyser_source après la pause, qui re-copiait TOUT le .d depuis le réseau (39e) : la copie sature le lien et provoque la coupure suivante -> ping-pong SANS FIN (copie -> échec -> lecture directe -> pause -> re-copie...) sur le même fichier, et la pause elle-même était ILLIMITÉE : le dossier 1 ne terminait jamais. CORRECTIF : (1) NOUVELLE constante REPRISE_STOCKAGE_MAX_S = 900 — la pause est BORNÉE : au bout de 15 min d’injoignabilité consécutive, le fichier est ABANDONNÉ (message console visible « file GIVEN UP (the run CONTINUES without it) » + exception StockageInjoignable) et le run CONTINUE avec le fichier/dossier suivant ; 0 = attente illimitée (comportement antérieur). (2) Les DEUX boucles de fichiers (principale + étalons RI parabènes) rattrapent StockageInjoignable : message « file SKIPPED, the run CONTINUES » (visible : contient UNREACHABLE), fichier listé dans la capture run _STOCKAGE_PASSES_RUN -> report Global checks « File(s) SKIPPED (data storage unreachable too long): N — liste » + ALERT Points to verify « NOT measured this run ». (3) preparer_copie_d : un .d dont la copie a échoué est MÉMORISÉ (_COPIE_LOCALE_ECHECS) et n’est plus JAMAIS recopié ce run (repli lecture directe) — fin du ping-pong re-copie. VERSION_SCRIPT « 2026-10-28r ». S43 +3 (pause BORNÉE -> StockageInjoignable + message GIVEN UP ; échec de copie -> repli + nom mémorisé ; re-copie ÉVITÉE au 2e appel) ; S53 NOUVEAU (run complet : l’analyseur d’UN fichier lève StockageInjoignable -> fichier SKIPPÉ, run FINI SANS erreur, bandeau console SKIPPED, report Global checks + ALERT avec le nom du fichier, master SANS les lignes du fichier sauté).\n\n\nNouveautés couvertes ce tour (28/10/2026, 40e correctif — AMENDEMENT SÉLECTIF [OK]/[ALERT] + TABLEAUX PREVIEW ALIGNÉS, demande de Stéphane sur sa capture du tableau des nouveaux composés (lignes wrappées, colonnes cassées, verdicts illisibles) : « Il faudrait que tu me laisses la possibilité d’entrer les composés [ok] et de passer les composés [alert] » : (1) afficher_preview_ecarts RETOURNE le dict {cas: alerte} (verdict RT « ALERT » OU erreur de masse > RAPPORT_PPM_MAX — anciens : delta vs banque ; nouveaux : delta RT interne ou m/z max) et les DEUX tableaux (composés déjà en banque ET nouveaux) sont ALIGNÉS sur la largeur console — helpers locaux _nom (label « nom (CAS) » tronqué « ... » sans JAMAIS couper le CAS) et _tableau (colonnes à largeur = max(titre, cellules), verdict en COLONNE DÉDIÉE, le nom se resserre si la console est étroite) ; l’ancien format 3-lignes-par-composé des anciens et les cellules « X.XX [CHECK] » / « X.XX avg / X.XX max » des nouveaux sont remplacés ; NOUVELLE ligne « N compound(s) with an ALERT flag ... : O amends ONLY the M other compound(s) » (ou « O would write NOTHING — answer A (amend all anyway) » si TOUT est flaggué) + consigne finale « run again and answer A (amend ALL) or O (amend ONLY the compounds without alert flag) ». (2) decision_amendement(nb_analyses, alertes=None) : NOUVELLE réponse O (= ONLY/OK) -> ’OK’ = amender SEULEMENT les composés SANS alerte — les flaggués sont PASSÉS : leurs mesures du run ne sont PAS écrites et leurs données déjà en banque RESTENT telles quelles ; « O » et « OUI » ne sont PLUS des synonymes de A ; O sans aucun flaggué -> True (comme A) ; O avec TOUT flaggué -> False + message « nothing would be written » ; question reformulée « [Enter] = nothing written, A = amend ALL, O = amend ONLY the compound(s) WITHOUT alert flag (K passed) ». (3) COMMIT SÉLECTIF : à la réponse O le site de fin de run filtre rapports/lignes_master par CAS passé, RECALCULE vues/restantes (les anciennes lignes du composé passé du master REVIENNENT via restantes : la banque existante est INTACTE), recalcule lignes_finales/n_std_fin/synthèse, filtre les blocs UV par FEATURE_ID ; amender_maintenant(reels, dossier, tmp_preview, passes) ne migre PAS les blocs MGF MS des CAS passés (sinon la fusion « dernier gagne » aurait écrasé les anciens spectres du composé par les spectres douteux du run) ; bandeaux « PASSED compound(s) (alert flag on RT or m/z): CAS » puis « AMEND (ONLY the compounds WITHOUT alert flag): the N compound(s) flagged are PASSED — their measurements of this run are NOT written, their bank data stay as they were » (A sans passes garde « AMEND NOW »). VERSION_SCRIPT « 2026-10-28q ». S40 MIS À JOUR (tableau aligné : ligne rutin 12.00 / 10.10 / dRT 1.90 avec verdict ALERT en colonne, cellule m/z « 2.50 -> 0.01 », ligne flags « ALL with an ALERT flag ... O would write NOTHING » (la rutine seule est mesurée), consigne A-ou-O) ; S42 MIS À JOUR (unit checks : o avec 1 flaggué/1 sain -> ’OK’ ; o sans flaggué -> True ; o tous flaggués -> False ; OUI n’est PLUS accepté -> re-demandée puis n -> False ; runs [Entrée]/A inchangés) ; S47 MIS À JOUR (entête « m/z err avg/max », ligne quercétine avec « 0.30 » et « CHECK » en colonne verdict, cellules « X.XX avg/X.XX max » sans espaces, « single inj » conservé) ; S52 NOUVEAU (montage rutine seedée 12.00 + 2 injections quercétine XIC 10.00/10.10 (delta interne 0.10 = OK) : réponse o -> rutine ALERT PASSÉE (ligne seedée 12.00 CONSERVÉE, AUCUNE ligne re-mesurée ~10.0x écrite, AUCUN bloc MGF rutine migré), quercétine OK AMENDÉE (lignes master mesurées + blocs MGF présents), bandeaux PASSED 153-18-4 + AMEND (ONLY...) + FINISHED 1 standard(s) measured, rapport réel écrit au côté du master).\n\nNouveautés couvertes ce tour (28/10/2026, 39e correctif — COPIE LOCALE TEMPORAIRE DES .d RÉSEAU AVANT LA LECTURE MS, demande de Stéphane : « oui, si cela peut aider à la rapidité » après le diagnostic WiFi/serveur (runs réels de 108-117 .d : ~5,7 s/fichier en LOCAL contre ~48-134 s/fichier sur le serveur Z: en WiFi — la lecture Baf2Sql d’un .d = des MILLIERS de petits accès aléatoires (read_double par spectre et par pic + cache SQLite régénéré à chaque ouverture), chacun paie un aller-retour réseau) : NOUVELLE constante COPIE_LOCALE_D = « auto » — COPIER le .d vers %TEMP% (copie SÉQUENTIELLE = le mode de transfert réseau optimal), lire les MS en local puis SUPPRIMER la copie ; « auto » (défaut) copie SEULEMENT si le .d n’est pas sur le même disque que %TEMP% (serveur Z: vs C: ; un dossier LOCAL n’est jamais recopié ; système sans lecteur : jamais), « toujours » copie systématiquement, « jamais » = lecture directe (comportement antérieur) ; NOUVELLES fonctions _copie_locale_decide / preparer_copie_d (copie vers %TEMP%/standards_bank_copies/<nom>, une copie n’est JAMAIS recopiée, échec -> repli lecture directe SANS exception — la copie est un accélérateur, pas une obligation) / nettoyer_copie_d (suppression) ; branchées dans analyser_source pour TOUS les .d (boucle principale ET étalons RI parabènes) avec try/finally ; l’UV (.unt/.u2), la date et la méthode LC restent lus à leur emplacement d’ORIGINE (accès petits/séquentiels) ; le master garde le nom d’analyse d’origine (la copie porte le même nom) ; journal « ! <fichier>: .d copied to a LOCAL temporary folder (X.X MB) — MS reads happen locally now (data folder on another drive/server) ». VERSION_SCRIPT « 2026-10-28m ». S0 +8 (auto sous cet OS : PAS de copie ; auto + %TEMP% simulé sur un AUTRE lecteur : copie ; « jamais » : pas de copie ; « toujours » : copie créée SOUS standards_bank_copies avec les fichiers identiques ; re-copie d’une copie ÉVITÉE ; nettoyage SUPPRIME la copie ; échec de copie -> repli (dossier original, None) ; « jamais » décidé sans même regarder les lecteurs).\n\nNouveautés couvertes ce tour (28/10/2026, 38e correctif — ÉTALONS RI LUS EN MS1 SEULE, demande de Stéphane : « Analyse des RI_Standards trop longues pour des composés connus » : les fichiers « paraben » d’une série RI_Standards sont des composés CONNUS (m/z théoriques fixes) dont seule l’ANCRE RT compte — extraire_parabens appelle analyser_source avec le NOUVEAU drapeau ms1_seul=True : les spectres MS2 du fichier ne sont PAS DÉCODÉS (read_double mz+it évité pour chaque MS2 des fenêtres UV ciblées + calibrant : c’est le coût dominant de la lecture d’un fichier étalon complet ; aucune ancre RT n’en dépend, RIEN des étalons ne va au master ni au MGF) ; message console « MS1-ONLY reading (known compounds: RT anchors, MS2 spectra not read) » et barre « reading spectra (MS1 only) » ; la fenêtre CALIBRANT est CONSERVÉE (la recalibration m/z reste nécessaire pour attraper le XIC des parabènes sur un fichier dérivé de 20-30 ppm, cf runs réels) ; NOUVEAU paramètre ms1_seul (défaut False) sur iterer_scans, iterer_scans_baf et analyser_source — les fichiers STANDARDS de la boucle principale restent inchangés (MS1+MS2). VERSION_SCRIPT « 2026-10-28l ». S0 +3 (iterer_scans ms1_seul : 51 scans MS1 lus, MS2 non décodés ; défaut False : MS1+MS2 intacts ; analyser_source ms1_seul : ancre RT 3.00 min mesurée SANS les MS2, liste ms2 vide).\n\nNouveautés couvertes ce tour (28/10/2026, 37e correctif — MGF UV ALLÉGÉ : LES INTENSITÉS NULLES NE SONT PLUS STOCKÉES, demande de Stéphane : « Dans standards_bank_uv, on ne devrait pas retirer toutes les intensités à zéro pour réduire le stockage de données inutiles ? » : chaque ligne de spectre du MGF UV porte sa longueur d’onde EXPLICITE (« lambda intensité ») — un point ABSENT se lit donc comme intensité nulle, AUCUNE information perdue ; bloc_uv_mgf n’écrit plus les points dont l’intensité arrondie (%.4f) est nulle (négatifs ramenés à 0 par la normalisation, 0 exacts, valeurs < 0.00005) ; ecrire_uv_mgf RETIRE AUSSI les lignes « lambda 0.0000 » des ANCIENS blocs relus (regex ^\\d+ 0\\.0+$, constante _UV_LIGNE_NULLE) : le MGF UV existant est MIGRÉ (allégé) dès le prochain run qui l’amende ; message console « N zero-intensity UV line(s) dropped (an absent point reads as 0) » si des lignes sont retirées ; le point du maximum (1.0000) est toujours conservé (le spectre n’est jamais vide). VERSION_SCRIPT « 2026-10-28k ». S0 +2 (bloc_uv_mgf : négatifs/0 exacts/arrondis 0.0000 exclus, max 1.0000 gardé, LMAX+END COMPOUND intacts ; ecrire_uv_mgf : ancien bloc avec « 250 0.0000 » MIGRÉ — lignes zéro retirées, valeurs non nulles intactes, 2 blocs) ; S0c MIS À JOUR (l’ancien check « spectre >= 130 lignes » comptait les zéros du fixture gaussien : désormais AUCUNE ligne zéro et >= 30 lignes non nulles dans le bloc LMAX ~360;~250).\nNouveautés couvertes ce tour (28/10/2026, 35e correctif — POLLUTION VISUELLE DES BARRES DE PROGRESSION, capture de Stéphane du run réel de la série parabènes (RI STANDARDS 1/8 : chaque rafraîchissement de la barre laissait une ligne parasite « reading spectra [#----- » répétée) : CAUSE — les lignes de progression (nom de fichier complet + barre) DÉPASSENT la largeur de la console -> WRAP -> le retour chariot ne nettoie plus que la DERNIÈRE ligne affichée, chaque tick laisse un résidu ; et si la sortie est redirigée, chaque tick EST une ligne. CORRECTIF : NOUVELLE constante RAFAICHISSEMENTS_FICHIER = 10 (le pas des rafraîchissements par fichier passe de ~40 à ~10, sites iterer_scans mzXML + iterer_scans_baf .d) ; NOUVELLES fonctions largeur_console (shutil.get_terminal_size, repli 78 si inconnue) et couper_ligne (coupure au MILIEU « ... », début fichier + fin barre conservés) ; progression() passe par couper_ligne (aucune ligne de progression ne déborde JAMAIS de la console) ; les lignes DURABLES « [barre] RUN k/n: nom — N standard(s) » de fin de fichier passent AUSSI par couper_ligne. VERSION_SCRIPT « 2026-10-28i ». S0 +5 checks (couper_ligne courte INCHANGÉE / coupée au MILIEU, progression ne dépassant jamais la largeur, constante = 10, 45 scans -> 11 rafraîchissements via iterer_scans).\nNouveautés couvertes ce tour (28/10/2026, 34e correctif — demande de Stéphane après son run réel : « PREVIEW: SAUTER_ANALYSES_BANQUE ignored — every file re-measured for the comparison enleve ce texte du script » : le bandeau de PREVIEW est SUPPRIMÉ (le comportement ne change PAS — en PREVIEW tout reste re-mesuré pour la comparaison, SAUTER_ANALYSES_BANQUE reste ignoré, il n’y a juste PLUS de message console) ; le check S40 vérifie désormais l’ABSENCE du bandeau en plus du comportement (« ALREADY IN THE BANK » toujours absent). VERSION_SCRIPT « 2026-10-28h ».\n\n\n\nNouveautés couvertes ce tour (28/10/2026, 33e correctif — WIKIDATA EN 4e MAILLON DE LA CASCADE D’IDENTITÉ, approuvé par Stéphane le 28/10 au soir après l’analyse du run réel 180112 (« fait le ») : NOUVELLE fonction proprietes_wikidata (SPARQL query.wikidata.org — Wikidata est un AGRÉGATEUR qui relie PubChem P662, ChEBI P683, CAS P231, ChemSpider P661 et héberge LOTUS ; requête par CAS P231 si la clé est un CAS valide, SINON par NOM label/alias EN ; récupère formule P274, InChIKey P235, SMILES P233, masse P2067 — souvent la masse MOYENNE sur Wikidata : le garde-fou ±0,01 Da la rejette si le master connaît déjà sa masse mono, elle ne remplit qu’un master SANS masse comme le fallback MolecularWeight de PubChem ; User-Agent navigateur via requete_url) branchée dans completer_master_pubchem APRÈS l’échec de PubChem/ChEBI/LIPID MAPS ; une source injoignable reste sautée pour le run (sources_hs + « Wikidata »), mode hors-ligne si les 4 sources sont mortes (>= 4) ; source mémorisée « Wikidata (Qxxxx) » dans le cache et NOMMÉE partout ; messages « not found on PubChem/ChEBI/LIPID MAPS/Wikidata », bandeau « Identity completed via PubChem/ChEBI/LIPID MAPS/Wikidata: N molecule(s) », bandeau master AUTO-GENERATED mis à jour ; garde-fou masse ±0,01 Da INCHANGÉ. VERSION_SCRIPT « 2026-10-28g ». S0 +2 (parser Wikidata au format RÉEL SPARQL bindings : objet -> dict source « Wikidata (Q22775) » masse float signe + toléré, rien -> {}, injoignable -> None ; check « not found » mis à jour « not found on PubChem/ChEBI/LIPID MAPS/Wikidata ») ; S41 étendu (+2 : composéZ 999-99-9 sauvé par WIKIDATA — source « Wikidata (Q22775) » NOMMÉE dans le journal ET formule C15H10O7 dans le master, n_std=3 n_fichiers=3, bandeau « Identity completed via PubChem/ChEBI/LIPID MAPS/Wikidata: 3 molecule(s) » ; cache mémorisant AUSSI la source Wikidata) ; S37/S44 : bandeaux mis à jour.\n\n\n\nNouveautés couvertes ce tour (28/10/2026, 31e+32e correctif — REGISTRE 7 COLONNES + MGF SPECTRUM + QUALITÉ A MONO-ÉNERGIE, demandes de Stéphane : « es-tu en mesure d’amender la colonne "colonne" avec les infos que tu as trouvées dans le nom de la méthode, ajouter une colonne avec le nom de la méthode chromatographique, enlever les dates d’acquisitions des fichiers, mettre "gradient" dans le titre de l’avant-dernière colonne et "Oven temperature (°C)" dans le titre de la dernière. Tu peux mettre la valeur uniquement sans unités, enlever la duplication de colonnes concernant le gradient » + distinction MS bruts/consensus dans le MGF (option A) + « j’aimerais que les spectres MS mono-énergies passent en A si 3 spectres de différentes énergies, au moins 5 fragments ») : standards_bank_methods.csv RESTRUCTURÉ en 7 colonnes data_folder;method_folder;chromatographic_method;column;flow;gradient;Oven temperature (°C) — DATES D’ACQUISITION SUPPRIMÉES du registre (elles restent datées dans le report « - Acquisition date(s): »), VALEURS SANS UNITÉS (« 0.5 », « 45 »), gradient UNE SEULE fois (l’ancien résumé le dupliquait), le NOM DE MÉTHODE CHROMATOGRAPHIQUE (MethodName du programme Chromeleon ou nom de fichier/sous-dossier du dossier .m) est DÉCODÉ (extraire_nom_chromato) et la COLONNE DÉDUITE du nom (colonne_depuis_nom : « 160608b_lcms_thermo_acclaim_c18_150-21-22uv » -> « Acclaim C18 150 x 2.1 mm 2.2 um », priorité .m puis nom puis constante COLONNE_LC_MANUELLE dont le défaut devient Acclaim) ; RÉTRO-COMPATIBLE : les 3 ANCIENS formats (5 col h-k, 7 col l-m, 6 col daté n-e) MIGRÉS au 1er run, lignes IDENTIQUES fusionnées, IDEMPOTENT (re-run -> registre inchangé octet pour octet), alertes champ par champ [CHROMATO:]/[COLUMN:]/[FLOW:]/[GRADIENT:]/[OVEN:] seulement si les 2 valeurs non vides et différentes ; le report gagne « - Chromatographic method: » ; MGF option A : chaque bloc PAR ÉNERGIE porte SPECTRUM=energy_sum, le bloc COMPOSITE porte SPECTRUM=consensus + un TITLE « (consensus: sum of N scans over M energies) » (les MS bruts par énergie et le spectre consensus reconstruit sont DISTINGUÉS machine-readable) ; QUALITÉ A MONO-ÉNERGIE (ameliorer_qualite_energies) : les énergies sont comptées À TRAVERS les analyses du même composé+polarité+adduit — 3 énergies DISTINCTES + au moins 5 fragments dans la meilleure analyse -> les lignes B porteuses de MS2 passent en A avec la note « quality A (merged N collision energies over M analyses) », C reste C, idempotent, appelé AVANT l’écriture du master et la synthèse + ligne report « - Quality A upgraded (3+ collision energies merged across analyses): N line(s) ». VERSION_SCRIPT « 2026-10-28f ». S0 RÉÉCRIT (fiche 7-tuple, colonne constante manuelle -> drapeau True, fixture Chromeleon AVEC MethodName -> nom décodé + colonne déduite SANS drapeau manuel, registre 7 col sans dates valeurs sans unités, migration 5 col avec flux DÉCODÉ du résumé -> alerte [FLOW:] (nouveau), enrichissement SANS alerte, vrai changement [GRADIENT:], unit checks colonne_depuis_nom/extraire_nom_chromato/valeur_sans_unite, migration du VRAI format 6 col de l’upload : 2 lignes datées identiques FUSIONNÉES, gradient une fois, re-run idempotent, alerte [GRADIENT:] 4 vs 8 points, unit checks ameliorer_qualite_energies 3 lignes mono -> A / 2 énergies -> B / C inchangé / idempotent) ; S24 +2 (MGF : 3 blocs SPECTRUM=energy_sum + composite SPECTRUM=consensus avec TITLE « consensus: sum of 3 scans over 3 energies ») ; S32 réécrit (registre 7 col sans dates sans unités sans version, migration 5 col -> 7 col avec flux décodé, report GARDE « - Acquisition date(s): » datée, registre SANS regex date) ; S50 NOUVEAU (sc_registre_31e : montage rutine+blanc + .m avec MethodName 160608b_lcms_thermo_acclaim_c18_150-21-22uv + FlowRate 0.5 + GradientTable 8 points + ColumnTemperature 45 SANS ColumnConfiguration -> registre 1 ligne : nom chromatographique + colonne Acclaim DÉDUITE du nom + flux 0.5 + gradient 8 points + four 45, report « - Chromatographic method: »/« - LC column: Acclaim C18 150 x 2.1 mm 2.2 um »/« - LC flow: 0.5 mL/min »/« - Column temperature: 45 °C », re-run registre INCHANGÉ octet pour octet + AUCUN bandeau METHOD REGISTRY) ; S51 NOUVEAU (sc_qualite_energies : 3 fichiers rutine NEG mono-énergie 10/20/40 eV -> 3 lignes master TOUTES quality A + note « quality A (merged 3 collision energies over 3 analyses) » + console « quality A: 3 line(s) upgraded » + report « - Quality A upgraded (3+ collision energies merged across analyses): 3 line(s) » + MGF 3 blocs SPECTRUM=energy_sum).\n\n\n\nNouveautés couvertes ce tour (28/10/2026, 30e correctif — UNE SEULE DÉCISION POUR PLUSIEURS DOSSIERS, demande de Stéphane : « je voudrais également que si plusieurs dossiers soient rentrés pour être traités que le script ne s’arrête pas pour valider les données de chaque dossier. il faut que l’amendement concerne l’ensemble des données ») : en session INTERACTIVE (décision-fin), les dossiers en file (collage multiple ou arguments) sont MESURÉS D’AFFILÉE — chaque dossier non-dernier est DIFFÉRÉ (mesures mises de côté dans les globales de session _SESSION_*, bandeau de fin de dossier « N folder(s) still queued -> measurement CONTINUES, the bank stays untouched » + « The AMEND question comes ONCE at the very END, for ALL the folders together », console redevenue complète le temps du bandeau puis re-épurée au dossier suivant) et le DERNIER dossier réunit TOUT : merge lignes_master/rapports/dérives/fichiers/compteurs/alertes de la session, les lignes D’IDENTITÉ relues dans le master (le fichier réel n’a pas changé pendant la session) sont consommées comme dans un run normal (aucun doublon), blocs UV de TOUS les dossiers injectés au dernier (le MGF UV réel du commit couvre l’ensemble), temporaire de preview PARTAGÉ par la session (recréé au 1er dossier seulement, registre réel re-copié une seule fois), résumé RT + comparaison preview + rapport BROUILLON + question UNIQUE couvrant l’ENSEMBLE, session purgée après la réponse (A comme [Entrée]) ; les runs NON interactifs restent inchangés (un run complet PAR dossier, S42/S43/S45 intacts). VERSION_SCRIPT « 2026-10-28e ». S49 NOUVEAU (2 dossiers rutine+blanc puis quercétine avec le dossier 2 EN FILE et réponse A : dossier 1 -> bandeau « still queued », AUCUNE question, master RÉEL inchangé octet pour octet ; dossier 2 dernier -> UNE SEULE question « AMEND the bank », AMEND NOW, master avec rutine MESURÉE (4 lignes analyses 28994/28995, aucune identité doublée) ET quercétine MESURÉE, bandeau FINISHED 2 standards over 4 files, report réel couvrant les 2 composés et « Files processed: 4 », MGF UV réel avec les spectres des 2 dossiers, session purgée).\n\n\n\nNouveautés couvertes ce tour (28/10/2026, 29e correctif — REPORT .md COMPLET : TOUT ce que la console épurée ne montre plus y est listé, suite du run réel du dossier A (demande de Stéphane : « plus de commentaires sur les UV ni quoi que ce soit (tout ceci sera dans le rapport .md) ») : le report de fin (rapport BROUILLON de la décision compris) gagne (1) LES DIAGNOSTICS DAD CUBE, portés par les notes master « DAD cube: N inverted channel(s) ... sign-corrected » / « DAD cube: M unstable channel(s) ... interpolated (defective DAD zone) » : ligne Global checks « DAD cube defective (channels sign-corrected/interpolated): N line(s) — details in the master notes » + CHECK par composé dans Points to verify « DAD cube defective on N line(s) — channels sign-corrected/interpolated, λmax kept » + CHECK « λmax within a defective DAD zone (±3 nm) on N line(s): verify manually » (lignes historiques comprises : le report reflète l’état de la banque) ; (2) LES FICHIERS 0 STANDARD : NOUVELLE capture run _ZERO_STANDARDS_RUN (remise à zéro dans main, même mécanique que _RECALIBRATIONS_RUN ; seuls les fichiers avec cibles entrent — les blancs sans CAS et les analyses passées/skippées sont exclus) -> ligne Global checks « Files with NO standard measured (standard searched): N — liste » + ALERT Points to verify « N file(s) with 0 standard measured (UV window or detection to diagnose): liste » (le cas acacétine du dossier A ressortira en ALERT au lieu de noyer la console). VERSION_SCRIPT « 2026-10-28d ». S46 ÉTENDU (+1 check : le report du run au cube défaillant liste « DAD cube defective » en Points to verify + le compte en Global checks) ; S48 NOUVEAU (unit checks _contenu_rapport pur : fichier 0 standard capturé -> Global checks + ALERT ; ligne master avec les 3 notes DAD -> CHECK « DAD cube defective » + CHECK « λmax within a defective DAD zone » + compte Global).\n\n\n\nNouveautés couvertes ce tour (28/10/2026, 28e correctif — CONSOLE ÉPURÉE PENDANT LA MESURE : UNE BARRE DE PROGRESSION PAR FICHIER, capture de Stéphane du run réel du dossier A (108 .d, version b) : la console était inondée de remarques ENTRE les composés (« ! ...18 duplicate target(s)... DEDUPLICATED », « ! no standard in the UV window... NO rescan »...), demande de Stéphane : « je voudrais vraiment que tu enlèves maintenant tous les commentaires entre les composés de ce qui est fait : quelqu’un qui ne connaît pas le script serait inquiété de toutes ces remarques qu’il serait incapable de traiter ou d’analyser. Ne conserve plus qu’une barre de progression par fichier ») : _visible_console ne garde PLUS les alertes « ! » globales pendant la mesure interactive — les remarques par fichier (duplicate target(s) DEDUPLICATED, no standard in the UV window / NO rescan, DAD cube défaillant, front de solvant, MS2 non plausible quality C, analysis already in bank skipped, no CAS in file name, NO measurable target, NO UV chromatogram) et les bandeaux de run non actionnables (New compound(s) added, METHOD REGISTRY, existing master EMPTY, pyBaf2Sql unavailable, no .d fallback) vont UNIQUEMENT dans le JOURNAL — l’essentiel part dans le REPORT de fin (« Points to verify »), rien n’est perdu ; la console ne montre plus que les barres de progression par fichier (progression() écrit directement dans la console, jamais filtré) et les bandeaux ; EXCEPTIONS TOUJOURS VISIBLES car vitales ou actionnables : la PAUSE de stockage (reprise_stockage : « UNREACHABLE », « PAUSED — the run will CONTINUE by itself », « still waiting », « storage back » — l’utilisateur doit voir que le run attend le serveur et reprendra tout seul) et les 2 alertes actionnables du début de run (« Script folder not writable » -> sorties déplacées ; « original file open/locked (close it before the run) » -> fermer le fichier) ; la fin de run (résumé RT, tableau preview, question d’amendement) reste TOUJOURS visible (filtre remis à zéro avant la question) ; les runs NON interactifs (harnais, PREVIEW constant) ne sont PAS filtrés. VERSION_SCRIPT « 2026-10-28c ». S42 MIS À JOUR (unit checks : alerte « ! » d’un fichier MASQUÉE ; pause de stockage « UNREACHABLE » et « PAUSED » TOUJOURS VISIBLES ; alerte ACTIONNABLE « open/locked » VISIBLE ; « method: » MASQUÉ et progression « [ » VISIBLE conservés ; runs interactifs inchangés).\n\n\n\nNouveautés couvertes ce tour (28/10/2026, 27e correctif — TABLEAU DE CONTRÔLE DES NOUVEAUX COMPOSÉS AVEC DELTA m/z VS L’ATTENDU, demande de Stéphane : « Pour les nouveaux composés ajoutés par le script, peux-tu rajouter également un delta m/z par rapport à l’attendu (comme on connaît leur formule brute ? C’est vraiment pour rassurer la personne qui amende la banque de données que le job de détection du pic a été réalisé. Une présentation sous forme de tableau serait bienvenue pour faciliter la lecture rapide par composés (tu peux moyenner sur l’ensemble des adduits détectés) ») : dans afficher_preview_ecarts, les anciens blocs par nouveau composé (« NEW — N injection(s) », « delta RT between injections », « injections spread up to ») et la ligne « NEW compound(s) measured in a SINGLE injection » sont REMPLACÉS par UN TABLEAU à une ligne par molécule, couvrant TOUS les nouveaux (multi-injections et injection unique) : composé (nom + CAS), nombre d’injections, RT folder moyen, delta RT entre injections avec verdict [OK/CHECK/ALERT] (mêmes seuils, toujours comptés dans le récapitulatif « N compound(s) compared »), spread ppm entre injections du même couple (polarité, adduit), et delta m/z vs L’ATTENDU : erreur de masse moyenne puis max sur TOUS les adduits détectés (l’identité du master donne la masse exacte théorique ; flag [> 5] si max > RAPPORT_PPM_MAX) ; note finale « (ALERT > 0.50 min: different LC method or bad peak?) » si un nouveau est en ALERT. VERSION_SCRIPT « 2026-10-28b ». S47 MIS À JOUR (checks du tableau : titre « N NEW compound(s) of this folder (not in the bank) — detection check », sous-titre « averaged over ALL detected adducts », entête « m/z error vs expected », ligne quercétine « 0.30 [CHECK] » + cellule « X.XX avg / X.XX max », TOUTES les erreurs de masse du tableau < 5 ppm (m/z mesuré collé à la masse exacte attendue : la détection du pic est validée), catéchine « single inj » dans le tableau ; récapitulatif, « RT bank » ABSENT et master INCHANGÉ conservés).\n\n\n\nNouveautés couvertes ce tour (28/10/2026, 26e correctif — SUPPRESSION DE LA LIGNE « PREVIEW: no backup/history needed (nothing will be written) », demande de Stéphane : « tu peux enlever ce commentaire qui n’a plus lieu d’être ») : la ligne était redondante (le bandeau d’en-tête « PREVIEW MODE: nothing will be written », les messages « Bank still untouched » de la décision à la fin et le bandeau final « PREVIEW — NOTHING WRITTEN TO THE BANK » disent déjà tout) ; le bloc « if PREVIEW: dire(...) else: sauver_historique » devient un simple « if not PREVIEW: » (comportement IDENTIQUE : backup/historique AVANT run seulement hors preview, « Backup before run » inchangé). VERSION_SCRIPT « 2026-10-28a ». S40 ÉTENDU (+1 check : la ligne n’apparaît PLUS dans la console du run preview).\n\n\n\nNouveautés couvertes ce tour (28/10/2026, 25e correctif — BILAN ÉTENDU AUX NOUVEAUX COMPOSÉS, demande de Stéphane : « Dans le bilan du script, je veux que tu réalises le même calcul sur les nouveaux composés qui rentreraient dans la base (en les comptant par molécule si plusieurs injections existent (delta m/z, delta RT)), pas uniquement une comparaison anciens/nouveaux car cela limite la comparaison à ceux déjà entrés dans le master ») : afficher_preview_ecarts compare maintenant AUSSI les composés NOUVEAUX du dossier (absents de la banque AVANT le run) par COHÉRENCE INTERNE de leurs injections, PAR MOLÉCULE — RT dédoublonnés par fichier brut (même règle que afficher_resume_rt), delta RT = max-min des injections avec les MÊMES verdicts/seuils que la comparaison ancien/nouveau (OK / CHECK > 0,15 / ALERT > 0,50 min, explication méthode LC ou mauvais pic), delta m/z = spread max des |ppm| par couple (polarité, adduit) exprimé en ppm (« injections spread up to », flag [> 5] comme les anciens), le tout COMPTÉ dans le même récapitulatif « N compound(s) compared: n OK / n CHECK / n ALERT » ; un nouveau composé mesuré dans UNE SEULE injection reste listé à part (« NEW compound(s) measured in a SINGLE injection (no internal comparison possible; ADDED only if you amend) »). VERSION_SCRIPT « 2026-10-27z ». S47 NOUVEAU (run e2e PREVIEW : master = lignes d’identité rutine/quercétine/catéchine SANS mesure (donc absentes de banque_avant) + dossier = 2 injections quercétine (XIC 10,00 et 10,30, SANS UV ni cube -> RT du XIC) + 1 injection catéchine -> « quercetin (117-39-5) NEW — 2 injection(s) of this folder: », « RT folder 10.15 min (n=2) -> delta RT between injections 0.30 min [CHECK] », « injections spread up to », « 1 NEW compound(s) measured in a SINGLE injection » avec la catéchine, récapitulatif « 1 compound(s) compared: 0 OK / 1 CHECK / 0 ALERT », « RT bank » ABSENT (rutine non mesurée), master INCHANGÉ octet pour octet).\n\n\n\nNouveautés couvertes ce tour (28/10/2026, 24e correctif — DÉDOUBLONNAGE DES CIBLES + MESSAGE DAD UNE FOIS PAR FICHIER, capture de Stéphane du run réel du 28/10 00:18 (5 dossiers flavonoïdes collés d’un coup, 117 .d, version x) : la console était INONDÉE de « ! <fid> : DAD cube défaillant — ... » répété 2 à 8 fois PAR FICHIER) : CAUSE — le filtre des cibles par CAS prenait TOUTES les lignes du master du composé (ligne d’identité + toutes les anciennes lignes MESURÉES) : un même adduit était mesuré et annoncé en doublon par fichier, et à l’écriture les lignes master ciblées étaient CONSOMMÉES (vues/restantes) -> une ancienne mesure d’une AUTRE analyse ou d’un AUTRE dossier qui partageait (CAS, polarité, adduit) avec le fichier courant était ÉCRASÉE par la nouvelle ligne (PERTE de données si réponse A) ; CORRECTIF — les cibles du fichier sont DÉDUPLIQUÉES par (polarité, adduit) : (1) ligne SANS raw_file (identité) gardée en priorité (elle devient la ligne mesurée, comportement historique conservé), (2) sinon ligne de la MÊME analyse que le fichier courant (remplacée par sa propre re-mesure), (3) sinon COPIE de la première ligne (aucune ligne originale consommée : les mesures d’autres analyses/dossiers RESTENT dans la banque) + message « ! <fichier> : N duplicate target(s) of the bank DEDUPLICATED (M kept, one per polarity+adduct) — old measurements of OTHER analyses kept » ; le message « DAD cube défaillant » est émis UNE FOIS PAR FICHIER (diagnostic du cube = propriété du fichier ; le fid est remplacé par le nom du fichier, le détail par adduit reste dans le journal). VERSION_SCRIPT « 2026-10-27y ». S46 NOUVEAU (run e2e : master = ligne identité rutine + ligne MESURÉE rutine d’une AUTRE analyse (28777, RT 12.00, raw_file, ABSENTE du dossier) + montage rutine 28994/28995/blanc avec cube DAD défaillant sur 28994 -> « DEDUPLICATED » 2 fois dans le journal (1 doublon par fichier rutine), « -> 2 target(s) » (3 lignes du master -> 2 couples), message « DAD cube défaillant » UNE SEULE fois dans la console, « sign-corrected » UNE SEULE fois dans le journal, master final : la ligne 28777 RT 12.00 est CONSERVÉE (avant le correctif : écrasée), 2 nouvelles lignes par analyse (28994/28995 × 2 adduits), FINISHED 1 standard / 3 files).\n\n\nNouveautés couvertes ce tour (28/10/2026, 23e correctif — COLLAGE MULTIPLE DE CHEMINS À L’INVITE INTERACTIVE, capture de Stéphane 27/10 au soir : 4 dossiers du serveur Z: collés d’un seul coup dans la console, concaténés « "chemin1""chemin2"... » -> l’ancien code prenait TOUT pour un seul chemin inexistant (« folder not found »)) : demander_dossier extrait CHAQUE segment entre guillemets — plusieurs dossiers valides -> LISTE (les introuvables sont signalés « folder not found (ignored) » et ignorés ; tous invalides -> nouvel essai) ; une saisie SIMPLE (un seul chemin, avec ou sans guillemets) reste INCHANGÉE (chaîne unique) ; main() analyse le PREMIER dossier et met les autres en file (_DOSSIERS_A_TRAITER, bandeau « ! N folder(s) pasted at once -> they are processed one after the other (M after this one) ») ; le __main__ enchaîne un run complet PAR dossier (mesure, rapport brouillon si décision, question d’amendement), comme les dossiers passés en arguments. VERSION_SCRIPT « 2026-10-27x ». S45 NOUVEAU (unit checks : 2 chemins concaténés -> liste ; chemin invalide au milieu ignoré + signalé ; dossier .d accepté ; tous invalides puis Entrée -> None ; saisie simple -> chaîne inchangée ; run e2e : NEW vide + collage de 2 dossiers rutine -> bandeau « 2 folder(s) pasted at once », run 1 = 1er dossier FINISHED 1 standard / 3 files, file = [2e dossier], run 2 enchaîné comme le __main__ (FINISHED, PAS de nouvelle invite), file vide après, master 4 lignes rutine).\n\nNouveautés couvertes ce tour (28/10/2026, 22e correctif — AJOUT AUTOMATIQUE DES NOUVEAUX COMPOSÉS DU DOSSIER, retour du run réel de Stéphane le 27/10 au soir : 117 fichiers de flavonoïdes mais banque de 2 molécules -> « CAS xxx missing from master : no standard searched » pour CHAQUE fichier et 0 standard mesuré) : NOUVELLE fonction ajouter_composes_dossier — un CAS des noms de fichiers absent de la banque est AJOUTÉ au master (une ligne par polarité, adduits par défaut, dédoublonné) au lieu d’être ignoré ; appelée dans main() juste après le chargement du master, bandeau « ! New compound(s) added to the master from the file names : N — identity via the web sources, measured this run » ; l’identité est complétée juste après par la cascade web (PubChem/ChEBI/LIPID MAPS) puis le composé est MESURÉ comme les autres ; un nom sans CAS ou sans POS/NEG est ignoré silencieusement (blanc) ; le master n’est PAS écrit par la fonction (l’écriture de fin de run s’en charge, preview inchangé) ; GARDE du message trompeur « no standard in the UV window ... : NO rescan » — il ne s’affiche PLUS quand aucun standard n’était cherché (cibles_fichier vide, composé absent de la banque avant le correctif) ; « CAS missing from master » reformulé en « NO measurable target (added but no identity found on the web sources? or no POS/NEG in the name?) ». VERSION_SCRIPT « 2026-10-27w ». S44 NOUVEAU (unit checks ajouter_composes_dossier : quercétine NEG+POS ajoutées, fichier 20 eV dédoublonné, rutine PAS ré-ajoutée, fichier sans polarité ignoré ; run e2e : master rutine seul + dossier rutine+blanc+quercétine -> « compound ADDED automatically », bandeau « New compound(s) added to the master from the file names : 1 », identité ChEBI complétée, « Identity completed ... : 1 molecule(s) », « NO rescan » ABSENT, « missing » ABSENT, master final avec quercétine MESURÉE (RT_min non vide), FINISHED 2 standards / 4 files).\n\nNouveautés couvertes ce tour (28/10/2026, 21e correctif — RAPPORT BROUILLON AVANT LA DÉCISION, demande de Stéphane : « est-ce que je pourrais te soumettre le rapport avant de prendre la décision d’amender ou non ? Cela veut dire qu’il faut générer le rapport avant de pouvoir prendre la décision d’amender ou non ») : en décision à la fin (DECISION_FIN), la question d’amendement arrive APRÈS le rapport — la fin de run (UV, fusion, lignes finales) se déroule toujours dans le dossier temporaire, la comparaison preview s’affiche, puis le rapport BROUILLON est généré DANS LE TEMPORAIRE avec une ligne « DRAFT » en en-tête (paramètre note ajouté à ecrire_rapport et _contenu_rapport, rendu après la ligne Script version), son chemin s’affiche (« read it at your own pace, the question waits » — aucune limite de temps) ; le brouillon est COMPLET : tableau par composé via ecrire_synthese (fonction pure, aucune écriture) ; PUIS la question — A = amender SANS relancer : chemins réels restaurés, backup, MGF migré, master / fusionner_ms_mgf / ecrire_uv_mgf / Excel coloré écrits pour de vrai, rapport RÉEL régénéré au côté du master + bandeau FINISHED + historique final (code commun de fin de run) ; [Entrée] = « Nothing written — the bank is unchanged », le brouillon reste lisible dans le temporaire ; message neutre pendant la fin de run en décision (« Bank still untouched — the master is written only if you answer A after reading the draft report » ; « building the DRAFT report... ») ; le preview normal (S40) et les lancements automatisés restent INCHANGÉS (B.DECISION_FIN = False au chargement, la question n’est posée qu’en session interactive). VERSION_SCRIPT « 2026-10-27v ». S42 ÉTENDU : run interactif [Entrée] -> messages « Bank still untouched » (brouillon en construction + master en attente), brouillon GÉNÉRÉ (chemin affiché + fichier EXISTANT dans le temporaire + ligne DRAFT dans son contenu), rapport réel ABSENT de la banque, master INCHANGÉ octet pour octet ; run interactif A -> brouillon AUSSI généré avant la question, AMEND SANS RELANCE (bandeau AMEND NOW, master amendé, report réel ET MGF MS écrits au côté du master).\nNouveautés couvertes ce tour (28/10/2026, 20e correctif — DÉCISION À LA FIN + VISION GLOBALE DES RT + CONSOLE ÉPURÉE, demandes de Stéphane : « Je trouve que faire le choix d’amender 107 analyses sur la vision des paramètres de deux composés uniquement est un peu léger. Pas moyen d’avoir une vision globale des paramètres de RT essentiellement (moyenne individuelle et globale des variations de RT à minima) et de faire le choix d’amender ou non en fin de processus sans avoir à refaire tourner le script à nouveau ? » + « Il faudrait également moins d’informations à l’affichage du run du script, quelque chose de plus épuré... le rapport généré en fin peut suffire à rassembler toute l’information nécessaire ») : NOUVELLE constante DECISION_FIN = True — en session INTERACTIVE la question d’amender passe À LA FIN du run : main() détecte stdin interactif -> PREVIEW forcé (mécanique preview existante : mesure dans un dossier temporaire, RIEN n’est écrit), bandeau « MEASUREMENT FIRST: the AMEND decision comes at the END of the run » ; NOUVELLE fonction afficher_resume_rt — vision globale des RT À LA FIN de la mesure : pour CHAQUE composé (RT individuels dédoublonnés par fichier brut, 8 affichés puis « (+N more) », RT moyen, variation max-min, tri par RT moyen croissant) puis GLOBAL (nb composés, nb analyses, variation MOYENNE et MAX avec son composé), appelée aussi dans la branche preview finale ; NOUVELLE fonction decision_amendement — question finale « AMEND the bank with these N analysis(es)? [Enter] = nothing written, A = amend now » (3 essais ; incomprise -> re-demandée puis RIEN ; non-interactif -> None) ; NOUVELLE fonction amender_maintenant — COMMIT SANS RELANCE : chemins réels restaurés, backup/historique AVANT écriture, MGF MS temporaire APPENDÉ au MGF réel (la fusion de fin déduplique par FEATURE_ID, dernier gagne), registre temporaire (AMORCÉ au début du run par une copie du réel : alertes de méthode affichées PENDANT le run) recopié PAR-DESSUS le réel ; si le MGF réel est INJOIGNABLE (Excel ouvert) -> RIEN d’autre écrit, master INTACT, le run finit en preview ; A -> bandeau « AMEND NOW: writing the bank » puis la fin du run existante écrit TOUT dans les vrais fichiers SANS re-mesurer ; [Entrée] -> « Nothing written — the bank is unchanged » puis comparaison preview normale ; CONSIGNE preview réécrite « run again and answer A at the END question » (préfixe « run again and answer A » conservé) ; AFFICHAGE ÉPURÉ : pendant la mesure interactive la console ne garde que progression, alertes « ! », bandeaux et PREVIEW (filtre _visible_console dans dire ; le JOURNAL garde TOUT, le report de fin rassemble l’essentiel), remis à zéro à la question d’amendement ; question posée UNE fois PAR DOSSIER (dossiers multiples : mesure -> décision -> dossier suivant) ; lancements automatisés et harnais INCHANGÉS (B.DECISION_FIN = False au chargement, la constante PREVIEW garde la main, la fonction demander_mode est SUPPRIMÉE). VERSION_SCRIPT « 2026-10-27u ». S39 MIS À JOUR (FauxStdin réordonné : dossier d’abord puis « a » à la question de FIN, DECISION_FIN posé à True pour le run interactif puis rebaissé). S42 RÉÉCRIT : unit checks decision_amendement (non-tty -> None ; Entrée -> False ; a -> True ; o -> True ; incomprise puis n -> False ; 3 incomprises -> False) + unit checks _visible_console (flag épuré : « method: » MASQUÉ, alerte « ! » et progression « [ » VISIBLES) + RUN COMPLET interactif [Entrée] -> bandeau MEASUREMENT FIRST, console ÉPURÉE (« method: » et « acquisition date: » ABSENTS de la console, progression RUN visible), RT SUMMARY affiché, question affichée, master INCHANGÉ octet pour octet, « Nothing written » + consigne « run again and answer A » + RUN COMPLET interactif A -> bandeau AMEND NOW, master AMENDÉ (rutine re-mesurée, le 12.00 a disparu, quercétine conservée), report ET MGF MS écrits au côté du master (migration du MGF temporaire au commit).\nNouveautés couvertes ce tour (28/10/2026, 19e correctif — PAUSE ET REPRISE EN CAS DE COUPURE DU LIEN DE STOCKAGE, demande de Stéphane : « tu peux rajouter une pause dans le script en cas de coupure de lien avec le lieu de stockage des données pour permettre la reprise du script au moment de la reconnection ? ») : NOUVELLE fonction reprise_stockage habille CHAQUE lecture de données (date d’acquisition, méthode LC du fichier test, UV/DAD, spectres MS — 6 sites : boucle principale + étalons RI parabènes) : si la lecture échoue ET que le dossier parent est INJOIGNABLE (serveur Z: coupé, disque réseau débranché), le script FAIT UNE PAUSE (effacer_progression + bandeaux console via dire : UNREACHABLE, PAUSED, still waiting chaque minute, storage back -> file RE-READ ; recontrôle toutes les REPRISE_STOCKAGE_S = 10 s) puis RELIT le fichier dès la reconnexion — le run continue tout seul, la banque (écrite en fin de run) reste saine ; Ctrl+C pendant la pause = arrêt propre ; dossier TOUJOURS JOIGNABLE (erreur logicielle) ou REPRISE_STOCKAGE = False -> remontée IMMÉDIATE (comportement antérieur inchangé). S43 NOUVEAU (6 unit checks : erreur logicielle remontée sans pause ni sleep ; REPRISE_STOCKAGE False remontée immédiate même dossier injoignable ; coupure -> pause -> dossier recréé au 1er contrôle -> fichier RELU et résultat 42 retourné ; bandeaux console UNREACHABLE/PAUSED/storage back/RE-READ ; still waiting affiché et attente totale 1 min 02 s après 31 contrôles à 2 s ; 2e échec dossier redevenu joignable -> remontée après UNE seule pause). VERSION_SCRIPT « 2026-10-27t ».\nNouveautés couvertes ce tour (28/10/2026, 18e correctif — MODE INTERACTIF : PREVIEW AVANT D’AMENDER LA BANQUE, retour de Stéphane : « Je ne le vois pas, recharge. Et je n’ai pas le preview avant de valider l’intégration des données dans la banque de donnée ») : NOUVELLE fonction demander_mode — au DÉBUT de main(), AVANT toute question de dossier, le script demande le MODE une seule fois par session (drapeau module _MODE_DEJA_DEMANDE ; les dossiers multiples passés en arguments gardent le MÊME mode) : [Entrée] ou P = PREVIEW (mesure + comparaison RT / erreur de masse vs banque affichée, RIEN n’est écrit — on décide après lecture), A ou AMEND = amender la banque pour de vrai ; réponse incomprise -> re-demandée 3 fois puis PREVIEW par DÉFAUT (choix sûr) ; stdin non interactif (isatty, EOFError) -> None et la constante PREVIEW du script garde la main (harnais et lancements automatisés JAMAIS bloqués ni modifiés) ; ligne « Mode: PREVIEW only — nothing will be written » / « Mode: AMEND the bank for real » ; consigne finale du PREVIEW réécrite « To AMEND the bank for real: run again and answer A (amend) at the mode question — or set PREVIEW = False in the script ». VERSION_SCRIPT « 2026-10-27s ». S39 MIS À JOUR (réponse de mode « a » d’abord dans le FauxStdin + drapeau remis à False avant chaque run interactif) ; S40 : check de la consigne réécrit (« run again and answer A ») ; S42 (NOUVEAU) : unit checks demander_mode (non-tty -> None ; Entrée -> True ; a -> False ; réponse incomprise puis p -> True ; 3 réponses incomprises -> True par défaut ; 2e appel -> None sans re-demander) + RUN COMPLET interactif [Entrée] -> PREVIEW (mode annoncé, bandeau PREVIEW MODE, master INCHANGÉ octet pour octet, consigne « answer A » affichée) + RUN COMPLET interactif A -> banque amendée (rutine re-mesurée, le 12.00 a disparu, report écrit) ; drapeau posé à True au CHARGEMENT du module dans le harnais (aucun scénario ne peut jamais être bloqué par une question de mode).\nNouveautés couvertes ce tour (27/10/2026, 17e correctif — CALIBRATION LAMBDA DES CUBES .u2 / DÉFAUT DAD 2018 PROUVÉ, chantier choisi par Stéphane « Calibration λ sur les cube .u2 ») : preuve par régression du cube contre les traces .unt calibrées 260/340 nm du VRAI fichier myricétine — unt340 = −0,7855 x cube_k150, r = −0,9987 -> les canaux 267-345 nm du DAD 2018 ont un GAIN PAR CANAL INVERSÉ (le signal DESCEND quand le pic monte, amplitude juste à 2 % près, signe négatif -> RÉCUPÉRABLE par retournement de signe) et la zone 343-364 nm est ERRATIQUE (amplitude sautant de canal en canal -> faux λmax 362-364) ; AUCUNE table de calibration par canal dans l’en-tête .u2 (la table 210-400 = plage THÉORIQUE de la méthode). CORRECTIF spectre_uv_cube_u2 : baseline par canal = médiane du run échantillonné ; canaux RETOURNÉS (λ >= 240 sous la baseline de plus de 3,0) corrigés par RETOURNEMENT DE SIGNE (base + |signal − base|) ; canaux INSTABLES exclus itérativement (4 passes max, écart vs médiane des voisins gardés ±1..±3, seuil NOUVELLE constante UV_CUBE_FIABILITE_SEUIL = 0,12 x amplitude max, test sur TOUS les canaux SAUF les 6 canaux du BORD du tableau — une fenêtre de voisins tronquée d’un côté BIAISE la médiane et mangeait en cascade le flanc 373-379 nm de la bande 370 nm d’un cube SAIN (régression trouvée par le run S0d du harnais) ; les canaux de bord ne sont pas testables et restent tels quels) puis INTERPOLÉS linéairement -> spectre TOUJOURS CONTINU (140 points, un λmax ne peut plus tomber dans une zone défaillante) ; diagnostic _U2_SPECTRE_DIAG (retournes/exclus) + helper _plage_diag + capture uv_cube_diag ; journal « ! DAD cube: N inverted channel(s) a-b nm sign-corrected, M unstable c-d nm interpolated » ; NOTES master « DAD cube: N inverted channel(s) ... sign-corrected » / « DAD cube: M unstable channel(s) ... interpolated (defective DAD zone) » / « lambda_max in a defective DAD zone (±3 nm) » si un λmax tombe dans une zone défaillante ±1 nm. VALIDÉ sur le VRAI cube myricétine : λmax 374;254;332 (littérature 375/256, sous-bande retournée réelle) au lieu des faux λmax corrompus (apigénine « 253;341;350 »...) ; les cubes SAINS restent inchangés, les cubes défaillants sont auto-diagnostiqués (utile pour la série parabènes 2026). VERSION_SCRIPT « 2026-10-27r ». S0c étendu : fixture _u2_bandes + paramètres inverse=() (contribution du standard SOUSTRAITE : gain inversé) et instable=None ({canal : facteur} : profil multiplié) ; cube SAIN -> diag vide ; cube INVERSE (canaux 55-65) -> bandes RÉCUPÉRÉES ~360;~250 + diag retournes (245, 255, 11) ; cube INSTABLE ({166 : 6,0}) -> 140 points CONTINUS + diag exclus (353, 357, 5) + λmax INTACTS ; unit checks _plage_diag (vide -> None, un canal -> (λ, λ, 1)) ; RUN COMPLET « spectre_u2_inv » (cube inverse+instable DANS le .d) -> master 2 lignes, uv_lambda_max 2 bandes ~360;~250, notes master sign-corrected + interpolated + zone, journal sign-corrected.\nNouveautés couvertes ce tour (27/10/2026, 9e correctif — INVITE INTERACTIVE DU DOSSIER DE DONNÉES, retour de Stéphane après son test de la version i : « je ne peux pas sélectionner le chemin où se trouvent les données dans cette version » — double-clic sans arguments dans un dossier SANS données (son dossier NEW sur le Bureau) -> le script s’arrêtait sur « CONFIGURATION TO FIX » alors qu’avec la version g il vivait DANS le dossier de données) : NOUVELLE fonction demander_dossier — si aucun dossier exploitable n’est fourni (double-clic sans arguments, pas de .d à côté du script, pas de mzXML dans le dossier courant), le script DEMANDE le chemin au clavier : « No data found in: ... » + « Enter the data folder path (or drag-and-drop it HERE and press Enter): » — le chemin COLLÉ ou GLISSÉ-DÉPOSÉ dans la console est nettoyé (guillemets Windows et espaces retirés) ; un dossier .d collé active le mode natif (« Native mode: .d folder provided (typed interactively) ») ; 3 essais (« folder not found »), Entrée vide -> None -> l’erreur de configuration normale s’affiche ; garde stdin non interactif (isatty, EOFError -> comportement inchangé, le harnais n’est JAMAIS bloqué). VERSION_SCRIPT « 2026-10-27j ». S39 (NOUVEAU) : unit checks demander_dossier (stdin non-tty -> None ; chemin glissé-collé avec guillemets + espaces -> nettoyé ; dossier .d accepté tel quel ; chemin inexistant puis Entrée vide -> None) + run COMPLET SANS argv (DOSSIER_MZXML = dossier VIDE « NEW », FauxStdin qui donne le dossier rutine+blanc) -> invite affichée, run réussi, master créé 4 lignes ; Entrée vide immédiatement -> « CONFIGURATION TO FIX » + sys.exit(1) INCHANGÉS.\nNouveautés couvertes ce tour (27/10/2026, 10e correctif — PRÉVISUALISATION DES ÉCARTS, demande de Stéphane : « je voudrais une pré-visualisation des écarts de RT et des écarts de masse détecté en moyenne pour décider d’amender ou non la banque de données ») : NOUVELLE constante PREVIEW = False (à régler True en haut du script) — le run MESURE le dossier puis AFFICHE, pour chaque composé déjà dans la banque : « <composé> (<CAS>): RT bank 12.00 (n=1) -> folder 10.10 (n=2) », « -> delta RT 1.90 min [ALERT] (> 0.50 min: different LC method or bad peak?) », « mass error: bank 2.50 ppm -> folder 0.01 ppm » — verdicts aux seuils du report (OK / CHECK > 0,15 / ALERT > 0,50 min ; ppm > 5 flaggé), ligne « N compound(s) compared: n OK / n CHECK / n ALERT », composés NOUVEAUX listés à part (« ADDED only if you amend »), consigne finale « To AMEND the bank for real: set PREVIEW = False in the script and run again ». SÉCURITÉ TOTALE en mode PREVIEW : master LU (pour la comparaison) mais JAMAIS réécrit, MGF MS/UV, Excel, report, registre de méthodes redirigés vers un dossier TEMPORAIRE jetable, ni backup ni historique, bandeau d’en-tête « PREVIEW MODE: nothing will be written (comparison only) » + bandeau final « PREVIEW — NOTHING WRITTEN TO THE BANK » ; SAUTER_ANALYSES_BANQUE IGNORÉ en PREVIEW (« every file re-measured for the comparison » — sinon rien à comparer) ; en-tête : ligne PREVIEW centrée. VERSION_SCRIPT « 2026-10-27k ». S40 (NOUVEAU) : master seedé rutine RT 12.00 / 2.50 ppm + raw_file (SAUTER ignoré) + quercétine absente du dossier -> run PREVIEW : bandeau PREVIEW, delta 1.90 [ALERT], mass error 2.50 -> 0.01, SAUTER ignoré, master INCHANGÉ octet pour octet, PAS de summary/report/registre/historique, quercétine intacte ; run 2 normal (PREVIEW=False) -> master amendé (rutine mesurée, plus de 12.00) + report écrit.Nouveautés couvertes ce tour (27/10/2026, 11e correctif — REGISTRE DE MÉTHODES ENRICHI, demande de Stéphane : « dans la standard-methods, j’aimerais avoir les infos de colonnes (type dimension), de flux, et la méthode chromato résumée car possiblement un même nom de méthode aurait pu être utilisée à mauvais escient car des paramètres auraient changé. Je veux m’assurer que le nom amène vers les mêmes paramètres chromato ») : standards_bank_methods.csv gagne les colonnes EXPLICITES column (type + dimensions) et flow (ex. 0.300 mL/min) AVANT parameters (résumé chromato complet, qui reste la CLÉ de comparaison des alertes) ; l’alerte « méthode ÉCRASÉE » NOMME la cause quand colonne ou flux changent (« [COLUMN: ... -> ...] » / « [FLOW: ... -> ...] », seulement si l’ancienne ligne connaissait la valeur) ; BUG LATENT CORRIGÉ : le résumé contient des « ; » internes — l’ancien découpage split tronquait les paramètres à la comparaison (FAUSSE ALERTE à chaque re-run de la MÊME méthode) — le résumé est maintenant RECONSTITUÉ intégralement (rejoindre des morceaux) et la comparaison se fait contre la ligne la plus RÉCENTE du nom/dossier ; RÉTRO-COMPATIBILITÉ : un CSV à l’ANCIEN format (5 colonnes, celui du run réel 11:53 version j) est MIGRÉ au 1er run suivant — entête réécrite, anciennes lignes conservées (column/flow vides, résumé intact) ; fiche_methode retourne (nom, température, colonne, flux) ; le REPORT gagne les lignes « LC column » et « LC flow ». VERSION_SCRIPT « 2026-10-27l ». S0 : fiche_methode 4-tuple, colonnes CSV column;flow, re-run de la MÊME méthode SANS alerte (bug latent), alerte [FLOW:], migration ancien format SANS [FLOW:] ni [COLUMN:] ; S32 : run 5 = ancien format migré (alerte méthode écrasée vs l’ancienne ligne, ancienne ligne conservée, nouvelle ligne avec colonne et flux explicites), run 6 = colonne SEULE changée -> alerte [COLUMN:] sans [FLOW:] + report LC column/LC flow.Nouveautés couvertes ce tour (27/10/2026, 12e correctif — SOURCES WEB DE SECOURS POUR L’IDENTITÉ, demande de Stéphane : « Pourrait-on ajouter d’autres sources web (Chebi, LOTUS : tu n’y arrives pas, LipidMaps ? autres ?) pour pallier à un manque du composé dans Pubchem ? ») : CASCADE PubChem -> ChEBI -> LIPID MAPS dans completer_master_pubchem — un composé introuvable sur PubChem est maintenant cherché sur ChEBI (API NOUVELLE testée en réel : ebi.ac.uk/chebi/backend/api/public/es_search, accepte le NOM OU LE CAS, tout est dans la réponse — formule, masse mono-isotopique, InChIKey, SMILES ; 1er résultat avec formule, entrée « stars » 3 curée en priorité) puis sur LIPID MAPS (REST lipidmaps.org/rest/compound/name/.../all/json, réponse objet OU tableau, clés d’habillage variables -> découpage TOLÉRANT, User-Agent NAVIGATEUR requis, exactmass = masse mono ; UTILE POUR LES LIPIDES, les flavonoïdes n’y sont pas) ; LOTUS ÉCARTÉ (pas d’API REST stable, données miroir de Wikidata) ; requete_url GÉNÉRIQUE (User-Agent, 404 -> vide, None = injoignable) et requete_pubchem devient un wrapper ; une source INJOIGNABLE est sautée pour le reste du run (sources_hs), mode hors-ligne seulement si TOUTES les sources sont mortes ; la SOURCE est mémorisée dans le cache et NOMMÉE partout (« ChEBI (CHEBI:16243) 117-39-5: name, InChIKey... completed », garde-fou « master mass != ChEBI ... ») ; garde-fou masse 0,01 Da INCHANGÉ (une mauvaise réponse d’une source est rejetée) ; messages « not found on PubChem/ChEBI/LIPID MAPS », bandeau « Identity completed via PubChem/ChEBI/LIPID MAPS: N molecule(s) », master régénéré « completed via the web sources (PubChem/ChEBI/LIPID MAPS) ». VERSION_SCRIPT « 2026-10-27m ». S0 : +5 (parser ChEBI au format RÉEL + vide/injoignable, parser LIPID MAPS objet/tableau/rien/injoignable, composé introuvable PARTOUT -> note master SANS complétion) ; S37 : bandeau mis à jour ; S41 (NOUVEAU) : e2e cascade COMPLETE avec requete_url SIMULÉE (PubChem 404 partout, quercétine 117-39-5 complétée via ChEBI, lipide 1234-56-7 via LIPID MAPS, master header-only régénéré, sources mémorisées dans le cache).\nNouveautés couvertes ce tour (27/10/2026, 13e correctif — REGISTRE DE MÉTHODES LIÉ À LA DATE D’ACQUISITION, retour de Stéphane sur son registre réel du run 12:20 version l : « Colonnes vides (flux, temperature colonne, programme) pour le fichier methode. Pas la peine de lier avec la version du script ou le moment où il a tourné. C’est mieux de lier avec la date (jour-mois-année) d’acquisition des fichiers ») : standards_bank_methods.csv passe à 6 colonnes « acquisition_date;data_folder;method_folder;column;flow;parameters » — la 1re colonne est la DATE D’ACQUISITION des fichiers du run (jour-mois-année, dédoublée, triée, « + » entre plusieurs dates, lue comme la colonne date_acquisition du master : startTimeStamp du mzXML sinon date du fichier) ; les colonnes timestamp (moment du run) et script_version sont SUPPRIMÉES ; les 2 ANCIENS formats (5 colonnes des versions h-k, 7 colonnes des versions l-m) sont MIGRÉS au premier run (entête réécrite, anciennes lignes conservées, acquisition_date vide — inconnue —, résumé intact) ; NOUVELLE fonction dates_acquisition_fichiers ; le REPORT gagne la ligne « Acquisition date(s): » après « Method folder (.m): » ; les ALERTES (méthode écrasée, [COLUMN:]/[FLOW:], comparaison par résumé contre la ligne la plus récente) sont INCHANGÉES. VERSION_SCRIPT « 2026-10-27n ». S0 : appels AVEC dates + entête 6 colonnes + lignes datées SANS version + migration 5 colonnes (date vide, timestamp et version abandonnés) + 4 checks dates_acquisition_fichiers (tri jour-mois-année, dédoublonnage, « + », vide) ; S32 : registre e2e DATÉ (regex jour-mois-année, plus de version) + migration ancien format e2e + report « Acquisition date(s): ».\nNouveautés couvertes ce tour (27/10/2026, 14e correctif — PARAMÈTRES LC MANUELS DE SECOURS, retour de Stéphane sur son run réel 13:06 version n : « colonnes toujours vides » — son dossier .m 21814.m est une méthode Thermo pilotée par Chromeleon, SANS paramètres lisibles au format HyStar) : 4 CONSTANTES en tête de script COLONNE_LC_MANUELLE / FLUX_LC_MANUEL / TEMPERATURE_LC_MANUELLE / GRADIENT_LC_MANUEL (vides par défaut) — utilisées par fiche_methode SEULEMENT quand l’extraction AUTOMATIQUE dans le .m échoue (retour 5 valeurs : + drapeau manuelle ; message console « manual LC parameters used » une fois par run) ; elles remplissent le REGISTRE (column;flow + gradient et température ajoutés au résumé parameters) et le REPORT (lignes LC column / LC flow / Column temperature / NOUVELLE ligne LC gradient) ; ANTI-FAUSSE-ALERTE : la comparaison du registre IGNORE un simple ENRICHISSEMENT du résumé (l’ancien résumé est un PRÉFIXE du nouveau — des infos seulement AJOUTÉES, ex les paramètres manuels sur une méthode jusque-là illisible) ; un VRAI changement (paramètres différents) alerte TOUJOURS — testé sur le VRAI CSV de Stéphane : enrichissement manuel SANS alerte, changement réel 2 alertes. VERSION_SCRIPT « 2026-10-27o ». S0 : fiche_methode 5-tuple + drapeau False si automatique OK + secours manuel (colonne) avec l’automatique prioritaire (flux extrait du .m) + gradient manuel dans parameters + enrichissement SANS alerte + vrai changement 2 alertes.\nNouveautés couvertes ce tour (27/10/2026, 15e correctif — EXTRACTION AUTOMATIQUE DU PROGRAMME CHROMELEON ÉCHAPPÉ, suite du 14e : Stéphane a posé le cœur d’un dossier d’analyse (21811.m + .d Acacetin) sur son Google Drive pour retrouver la TEMPÉRATURE DE FOUR introuvable dans le report — TROUVÉE : 45 °C, dans le programme Chromeleon ÉCHAPPÉ du hystar.method Thermo (attribut Parameter de MethodData : &lt; &gt; &quot; &#xD;&#xA; — c’est pour cela que le 14e correctif ne la lisait pas) ; NOUVELLES fonctions decode_echappements_xml, extraire_temperature_chromeleon (ColumnOven.Temperature.Nominal = 45.0 [°C]), extraire_flux_timetable (TimeTable FlowRate TableValues) et extraire_gradient_chromeleon (lignes « temps à 3 décimales + tabulation + %B », parasites type ReadyToRun = 1 éliminés, %B consécutifs identiques dédoublonnés) ; FALLBACKS dans extraire_temperature_methode, extraire_flux_methode (TimeTable puis Flow = ... [ml/min] décodé) et extraire_gradient_methode ; fiche_methode passe au 6-tuple (nom, température, colonne, flux, manuelle, gradient auto-ou-manuel) et main passe gradient_run au registre et au report ; VÉRIFIÉ SUR LE VRAI 21811.m : 45 °C, 0.5 mL/min, gradient « 0.000 min 5.0 %B, 15.000 min 60.0 %B, 17.100 min 100.0 %B, 19.010 min 5.0 %B », colonne VIDE (absente du fichier — COLONNE_LC_MANUELLE reste le SEUL paramètre manuel), drapeau manuelle False. VERSION_SCRIPT « 2026-10-27p ». S0 : unpack 6 partout + gradient vide sur méthode HyStar classique + fixture Chromeleon RÉELLE (TimeTable + programme échappé avec parasite ReadyToRun = 1) -> 45 °C / 0.5 mL/min / gradient exact 4 paliers / colonne vide / manuelle False.\nNouveautés couvertes ce tour (27/10/2026, 16e correctif — GRADIENT CHROMELEON : TOUTES LES VALEURS EXACTES, retour de Stéphane sur le résumé du 15e correctif (« 0.000 min 5.0 %B, 15.000 min 60.0 %B, 17.100 min 100.0 %B, 19.010 min 5.0 %B ») : « Le gradient n’est pas clair pour moi. Que se passe-t-il de 15 à 17 min ? » puis « Non, il me faut les valeurs exactes (genre 17.1 min) » — le DÉDOUBLONNAGE des %B consécutifs identiques du 15e correctif MASQUAIT le plateau 60 %B de 15 à 17 min ; extraire_gradient_chromeleon liste maintenant TOUS les points du programme, %B répétés compris : sur le VRAI 21811.m -> « 0.000 min 5.0 %B, 2.000 min 5.0 %B, 15.000 min 60.0 %B, 17.000 min 60.0 %B, 17.100 min 100.0 %B, 19.000 min 100.0 %B, 19.010 min 5.0 %B, 22.000 min 5.0 %B » (montée, PLATEAU 60 %B 15-17 min, LAVAGE 100 %B 17,1-19 min, RÉÉQUILIBRAGE 5 %B 19,01-22 min tous visibles) ; le format HyStar (GradientTable) listait déjà tous ses points et reste INCHANGÉ. VERSION_SCRIPT « 2026-10-27q ». S0 : fixture Chromeleon enrichie des points 17.000 (60 %B) et 19.000 (100 %B) comme le vrai fichier -> check des 8 points exacts.\nReconstruit le 24/10/2026 (28 scénarios).\nNouveautés couvertes ce tour (27/10/2026, 8e correctif — MGF MS INCRÉMENTÉ + ANALYSES DÉJÀ TRAITÉES, demandes de Stéphane : « c’est essentiel d’amender le mgf MS, c’est la source MS de la banque de données. Il faut qu’elle soit incrémentée » + « perso, j’aurais dit analyses déjà traitées pour gagner du temps, et du coup les passer, car elles seraient déjà dans la base ») : (A) MGF MS : le fichier N’EST PLUS EFFACÉ en début de run — les nouveaux blocs sont appendés puis fusionner_ms_mgf (dernière occurrence par FEATURE_ID) fait que les analyses re-mesurées REMPLACENT leurs blocs et les spectres des AUTRES dossiers sont CONSERVÉS (même logique que le MGF UV) ; garde-fou Excel conservé (open « a » en début de run au lieu du remove) ; bandeau « MS MGF amended: N block(s) — spectra of the other folders KEPT » ; lire_ms_mgf ajouté. (B) SAUTER_ANALYSES_BANQUE = True par défaut dans le script (les fichiers dont (CAS, n° d’analyse) est déjà dans le master sont PASSÉS — message « ALREADY IN THE BANK: skipped » ; False = re-mesurer et remplacer) ; configurer() met False pour les scénarios existants ; n_passes compté ; bandeau « N file(s) skipped » ; report : « Files processed: N (+M skipped — already in the bank) » + ligne Global checks. (C) BUG corrigé au passage : n_std_fin compte les COMPOSÉS (CAS) et non plus les feature_id par ligne — en re-mesure les cibles viennent du master (1 feature_id par ligne polarité/analyse/adduit) et 1 composé re-mesuré comptait 4 « standard(s) measured » au bandeau et « compounds measured: 4 » dans le report. VERSION_SCRIPT « 2026-10-27i ». S38 (NOUVEAU, 3 runs sur le même dossier) : bloc étranger seedé dans le MGF -> CONSERVÉ ; run 2 re-mesure -> remplacement SANS duplication ; run 3 avec SAUTER=True -> 2 analyses passées, master et MGF INCHANGÉS octet pour octet.\nNouveautés couvertes ce tour (27/10/2026, 7e correctif — BACKLOG 4 POINTS, demandes de Stéphane) : (1) REGISTRE FACTUEL DES MÉTHODES LC standards_bank_methods.csv (ancré + intégré aux fichiers_banque/sauvegardes) : une ligne par run (horodatage ; dossier de données ; nom du dossier .m ; paramètres flow/column/gradient + TEMPÉRATURE DE COLONNE ; version) ; NOUVELLES fonctions extraire_temperature_methode (ColumnTemperature Value/texte, décimale virgule, repli générique), fiche_methode (nom du dossier .m + température, en plus du résumé lire_methode INCHANGÉ pour la colonne method du master), enregistrer_methode (ALERTES : nom .m déjà vu avec paramètres DIFFÉRENTS = méthode ÉCRASÉE sur l’instrument -> RT décalés ; dossier déjà traité avec une AUTRE méthode LC) ; alertes au bandeau (dire METHOD REGISTRY) + [ALERT] dans Points to verify + ligne registre dans Global checks. (2) SCRIPT À DOSSIER FIXE : main(dossier=None) + __main__ traite PLUSIEURS dossiers passés en arguments (serveur QTOF/UNC possible) — la banque reste à côté du script ; drag-drop .d adapté (cible = dossier COURANT, plus sys.argv[1]). (3+4) SÉCURITÉ BANQUE DANS LE REPORT : ligne « Bank folder » (header, dossier FIXE du script), lignes LC method / Column temperature / Method folder, NOUVELLE section « Bank safety (rollback) » (backup AVANT le run dans banque_historique/<version>/before + comment roll back + outputs + historique.csv) — le report transféré suffit pour VALIDER le run et revenir en arrière (chaque version datée AAAAMMJJ_HHMMSS, déjà codée au tour 26/10). VERSION_SCRIPT « 2026-10-27h ». CHECKS : S0 +6 (températures, fiche_methode, enregistrer_methode alertes+CSV), S0e +3 (Bank folder, LC method, Bank safety), S32 étendu (run 4 méthode écrasée 0.300->0.400 + temp 45 : bandeau, report, registre).\nNouveautés couvertes ce tour (27/10/2026, 6e correctif — CAUSE RACINE TROUVÉE grâce à la ligne « Report file: » du report v6 transféré par Stéphane (run 06:44, version f, écrit dans %TEMP%) : le message fallback était « [Errno 13] Permission denied: \'standards_bank_report.md\' » — un chemin RELATIF — alors que master/summary/mgf passaient au même moment ; RAPPORT_MD était la SEULE sortie NON ancrée par ancrer_chemin (elle restait un nom relatif, donc écrite dans le DOSSIER DE TRAVAIL du lancement, non inscriptible sur le poste de Stéphane) ; tous les essais de secours (.txt/.csv/rapport.*/bilan.*) ont échoué IDENTIQUEMENT car eux aussi relatifs — ce n’était NI l’extension, NI les mots « report »/« rapport » (hypothèses mortes) ; %TEMP% passait car absolu. CORRECTIF v7 : RAPPORT_MD AJOUTÉ à la liste ancrer_chemin -> chemin ABSOLU ancré au dossier du script, à côté du master, quel que soit le dossier de travail du lancement ; ecrire_rapport garde sa chaîne de secours et sa ligne « Report file: » ; VERSION_SCRIPT devient « 2026-10-27g ». NOUVEAU check S0 : B.RAPPORT_MD absolu + ancré au dossier de B.__file__ ; scénarios S0e-S0j inchangés (configurer() met déjà RAPPORT_MD absolu).\nNouveautés couvertes ce tour (27/10/2026, 5e correctif au soir — NOMS SANS « report »/« rapport » + RAPPORT AUTO-DOCUMENTÉ, capture de Stéphane du run 06:31 version e : le « Nouveau dossier » contenait master / ms.mgf / summary.xlsx / uv.mgf créés à 06:31 mais AUCUN fichier report — même pas standards_bank_rapport.md, refusé aussi — donc le blocage Windows/antivirus porte sur les DEUX MOTS « report » ET « rapport » du NOM, pas sur une extension) : les essais 5e/6e de ecrire_rapport deviennent standards_bank_bilan.md puis standards_bank_bilan.csv (chaîne v6 : .md banque -> chmod ré-essai -> .txt banque -> .csv banque -> bilan.md banque -> bilan.csv banque -> %TEMP%) ; CHAQUE écriture du rapport inscrit dans son en-tête une ligne « Report file: » = chemin REEL écrit (os.path.abspath) + raison « fallback (...) » si secours — _contenu_rapport gagne 2 paramètres (chemin_ecrit, message) et ecrire_rapport régénère le contenu à chaque essai via un helper interne ecrire(chemin, message) ; VERSION_SCRIPT devient « 2026-10-27f ».\n- S0e (mis à jour) : ligne « Report file: » vérifiée dans le rapport NORMAL (chemin réel, PAS de fallback) ; S0h (mis à jour) : .md/.txt/.csv répertoires -> standards_bank_bilan.md ÉCRIT + ligne « Report file: » avec fallback ; S0i (mis à jour) : + bilan.md répertoire -> standards_bank_bilan.csv ; S0j (mis à jour) : les CINQ noms v6 en répertoires -> %TEMP% + ligne « Report file: ».\nNouveautés couvertes ce tour (27/10/2026, 4e correctif au soir — AUTRE NOM PUIS VERSION IDENTIFIABLE, preuve par capture écran de Stéphane : le run 06:26 du « Nouveau dossier » a créé standards_bank_master.csv / ms.mgf / summary.xlsx / uv.mgf À LA MÊME SECONDE par le même processus Python, tandis que standards_bank_report.md/.txt/.csv étaient TOUS refusés → le blocage Windows/antivirus porte sur le NOM « standards_bank_report », PAS sur l\'extension ; le script de la capture était bien la version d, le report n\'existait que dans %TEMP%) : ecrire_rapport gagne 2 essais 5e/6e — AUTRE NOM « standards_bank_rapport.md » puis « standards_bank_rapport.csv » DANS LE DOSSIER DE LA BANQUE (os.path.dirname(RAPPORT_MD) or « . ») ; l\'ordre complet : .md banque -> chmod ré-essai -> .txt banque -> .csv banque -> rapport.md banque -> rapport.csv banque -> %TEMP% ; le run ne meurt JAMAIS. VERSION_SCRIPT devient « 2026-10-27e » (suffixe lettre pour IDENTIFIER la release dans le report : « Script version : 2026-10-27e » — les versions b/c/d indiscernables portaient toutes 2026-10-27) ; regex harnais élargie ^AAAA-MM-JJ[a-z]?$, les autres checks B.VERSION_SCRIPT restent dynamiques.\n- S0h (mis à jour) : .md/.txt/.csv répertoires -> standards_bank_rapport.md ÉCRIT sous un autre nom dans la banque ; S0i (nouveau) : + rapport.md répertoire -> standards_bank_rapport.csv ; S0j (nouveau, ancien S0h) : les CINQ noms en répertoires -> dernier recours %TEMP%.\nNouveautés couvertes ce tour (27/10/2026, 3e correctif au soir — SECOURS .csv DANS LA BANQUE, report de Stéphane récupéré depuis %TEMP% : le run du « Nouveau dossier » (5 .d lutéoline, 8,4 s) a vu .md ET .txt REFUSÉS à la création — le report n\'existait QUE dans %TEMP% — alors que .csv/.xlsx/.mgf s\'y créent normalement ; diagnostic : protection antivirus anti-ransomware bloquant la création de « documents » texte (.md/.txt) par Python dans les dossiers du Bureau, .csv non ciblé — le master le prouve) : ecrire_rapport gagne un 4e essai — le MÊME nom en .csv DANS LE DOSSIER DE LA BANQUE APRÈS le .txt et AVANT le %TEMP% ; l\'ordre complet : .md banque -> chmod ré-essai -> .txt banque -> .csv banque -> %TEMP% (un .csv est un fichier TEXTE, renommable en .md après copie ; le report .csv n\'est jamais relu par le script) ; le run ne meurt JAMAIS.\n- S0g (mis à jour) : .md ET .txt des RÉPERTOIRES -> rapport_bloque.csv ÉCRIT dans la banque (chemin complet au bandeau, en-tête complet, master amendé quand même) ; S0h (nouveau, ancien S0g) : .md, .txt ET .csv des RÉPERTOIRES -> dernier recours %TEMP% (chemin complet au bandeau, en-tête complet).\nNouveautés couvertes ce tour (27/10/2026, 2e correctif au soir — SECOURS .txt PUIS %TEMP%, report réel de Stéphane récupéré depuis %TEMP% : la création du .md est refusée sur son poste par la sécurité Windows — Permission denied — sans qu\'aucun élément .md n\'existe dans le dossier, alors que .csv/.xlsx/.mgf s\'y créent normalement ; hypothèse de Stéphane : « c\'est peut-être l\'extension md qui pose problème ? ») : ecrire_rapport gagne un 3e essai — le MÊME nom en .txt DANS LE DOSSIER DE LA BANQUE (os.path.splitext(RAPPORT_MD)[0] + « .txt ») APRÈS le chmod lecture seule et AVANT le %TEMP% (si la sécurité ne bloque que le .md, le rapport reste AUX CÔTÉS du master au lieu de finir dans %TEMP% vidé par Storage Sense) ; l\'ordre complet : .md banque -> chmod ré-essai -> .txt banque -> %TEMP% ; le run ne meurt JAMAIS.\n- S0f (mis à jour) : RAPPORT_MD = un RÉPERTOIRE -> bandeau « NOT written in the bank folder (Windows: ...) » + rapport_bloque.txt ÉCRIT dans la banque (chemin complet au bandeau, en-tête complet du rapport) ; S0g (nouveau) : .md ET .txt des RÉPERTOIRES -> dernier recours %TEMP% (chemin complet au bandeau, en-tête complet) ; montage S0d FACTORISÉ en montage_rutine_blanc(d) réutilisé par S0e/S0f/S0g ; verifier_communs rapport=\'secours\' inchangé (check bandeau).\nNouveautés couvertes ce tour (27/10/2026 au soir — RAPPORT INPERDABLE, cas réel Stéphane du 27/10 : le run 180112_Standards_flavonoides écrivait master/Excel/MGF dans le dossier mais le bandeau final disait « standards_bank_report.md NOT written (folder read-only?) » — le dossier n\'était PAS en lecture seule, Windows refusait SEULEMENT ce fichier : ouvert dans un autre programme, attribut lecture seule, ou verrou OneDrive/antivirus ; l\'ancien message masquait la vraie cause) : ecrire_rapport retourne maintenant (chemin écrit, message d\'erreur Windows ou None) — 1er essai dans le dossier de la banque ; si OSError un fichier EXISTANT marqué lecture seule est DÉVERROUILLÉ (os.chmod stat.S_IWRITE, import stat ajouté) et on ré-essaie une fois ; en DERNIER RECOURS le rapport est écrit dans %TEMP% sous le même nom (os.path.basename(RAPPORT_MD)) — l\'utilisateur reçoit TOUJOURS son rapport ; bandeau final : ligne normale inchangée en cas de succès, sinon « NOT written in the bank folder (Windows: <vraie erreur>) » + « -> run report written INSTEAD in: <chemin complet %TEMP%> » (ou « NOT written at all » si tout échoue) ; le run ne meurt JAMAIS à cause du rapport.\n- S0f : montage S0e (2 runs sœurs rutin + blanc MeOH) mais RAPPORT_MD = un RÉPERTOIRE (l\'écriture échoue même après chmod) -> run réussi, bandeau « NOT written in the bank folder (Windows: ...) », rapport de secours ÉCRIT dans %TEMP% (en-tête complet), verifier_communs appelé avec rapport=\'secours\' (check bandeau au lieu de os.path.exists).\nNouveautés couvertes ce tour (27/10/2026 — RAPPORT DE RUN AUTOMATIQUE, demande de Stéphane : « Je veux que tu te crées un rapport automatiquement après le script que j\'ai juste à te transférer pour re-analyse des données générées ») : le script écrit maintenant standards_bank_report.md (RAPPORT_MD) à la fin de CHAQUE run réussi, aux côtés du master/summary — fini le rapport manuel copié dans le bloc note ; annoncé dans le bandeau final ; échec d\'écriture Oswald-safe (ligne « NOT written », le run ne meurt JAMAIS).\n- Contenu EN Markdown : infos du run (dossier, fichiers, composés mesurés, lignes master, durée, version), checks globaux (fronts de solvant, lignes qualité C, fichiers SANS CAS listés (blancs MeOH), fichiers sans UV, RI parabènes, recalibrations auto capturées au run (_FICHIER_COURANT/_RECALIBRATIONS_RUN via decider_recalibration, remise à zéro dans main), dérive post-run du calibrant), TABLEAU par composé (statut, RT_mean/variation/n, λmax, polarités, qualités du master) et section « Points to verify » auto : variation tR > 0,15 CHECK / > 0,50 ALERT (RAPPORT_TR_VAR_CHECK/ALERT), sans UV, qualité C, injection unique, max |ppm| > 5 (RAPPORT_PPM_MAX).\n- CORRECTIF 27/10 au soir (inventaire_d.csv de Stephane sur les 5 .d luteoline 22481-22485) : l\'UV « manquant » EXISTAIT — les .unt (1,28 Mo) et .u2 (15,7 Mo) #BFALCCHROM# sont DANS chaque .d mais nommés « Luteolin_481-78-3_... » (CAS erroné à l\'acquisition, 481 au lieu de 491) alors que le .d s\'appelle « Luteolin_491-70-3_... » ; trouver_uv_hystar : DANS un dossier .d le .unt/.u2 est accepté MEME SI LE NOM DIFFÈRE (l\'UV appartient à l\'analyse du .d ; les .txt de nom différent restent ignorés : LCParms.txt / NuGenesisTemplate.txt), AILLEURS le nom doit TOUJOURS correspondre (jamais confondre deux analyses) ; S0b : .unt nom différent dans le .d -> trouvé 260/340 prioritaire sur le .u2, .u2 nom différent seul -> trace somme, .unt nom différent à côté -> rejet.\n- S0e : run complet 2 runs sœurs rutin + blanc MeOH (montage S0d) -> rapport écrit : en-tête (3 fichiers, 1 composé, version), ligne rutine (10,10 / 0,20 / 4), blanc MeOH listé « no standard searched », RI non calculé, PAS de recalibration, flag CHECK variation 0,20 > 0,15, bandeau final liste le .md ; verifier_communs : check rapport écrit sur TOUS les runs réussis.\nNouveautés couvertes ce tour (26/10/2026 nuit — COHÉRENCE DES MOYENNES, demande de Stéphane sur le run réel de 108 .d : « check la cohérence (regarde RT_variation qui est aberrant pour certains composés) ») : les BLANCS MeOH (sans CAS dans le nom) ne ciblent PLUS aucun composé (P2) ; les moyennes tR/RI, les adduits, les fragments consensus et l\'UV de la synthèse ne prennent que les injections PROPRES du composé (P4, repli analyses fiables, front-only = pas de moyenne) ; les spectres UV du cube sont clés PAR RUN (P3, la dernière détection n\'écrase plus les lignes soeurs) ; les CAS à 3 chiffres au MILIEU du nom (209-430-5, 208-322-5) sont reconnus (P1).\n- S0d : parse 209-430-5 / 208-322-5 / MeOH ; analyse_fiable ; injection_propre ; ecrire_synthese sur lignes polluées (RT_mean 10,05/0,10/n=2, UV et fragments propres, repli sans injection propre 9,38, front-only = pas de moyenne) ; RUN COMPLET 2 runs soeurs rutin (u2 bandes k60/k170 puis k70/k180) + blanc MeOH : message no-CAS, master 4 lignes SANS ligne MeOH, tR par run (10,00/10,20), spectre UV PAR RUN (~360;~250 puis ~370;~260), synthèse 10,10/0,20/n=4.\nNouveautés couvertes ce tour (26/10/2026 — SPECTRE UV COMPLET DU CUBE .u2 + FRONT DE SOLVANT, demandes de Stéphane : « Le RT de l\'isorhamnetine est incohérent » + « Les reports de lambda max sont faibles (un seul pic, incohérent ex myricétine) ») : DECOUVERTE CLÉ — la table 210-400 de l\'en-tête .u2 (offset 1792, 191 float32, pas 1 nm) est la plage THÉORIQUE de la méthode, PAS celle des canaux : les 190 paires couvrent RÉELLEMENT 190-380 nm (preuve physique sur le run réel : coupure du solvant à ~236 nm — impossible à 256 — et bandes myricétine 255/374 nm, littérature 256/375 ; l\'ancienne calibration par corrélation chromatographique était FAUSSE : deux traces d\'un même pic corrèlent toujours). _lambda0_cube_u2 (en-tête f64 +40=210/+48=400 -> canaux lambda = 190+k, sinon repli nominal + avertissement) ; spectre_uv_cube_u2 : moyenne des 9 scans au sommet + filtre MEDIAN 7 puis MOYENNE 3 (bruit alterné du DAD éliminé sans déplacer les bandes) + zone du solvant EXCLUE (lambda < 240 nm, UV_LAMBDA_SOLVANT_MIN) -> SPECTRE COMPLET (140 points, 240-379 nm) -> uv_lambda_max à BANDES MULTIPLES + spectre normalisé dans le mgf UV (réponse à l\'exigence anti-isomères : UV complet, pas seulement lambda_max) ; UV_SRC_HYSTAR mémorisé même quand le .unt est prioritaire (chromatogrammes du .unt, spectre du .u2) ; note_solvant : RT final < 2,5 min (SEUIL_SOLVANT_MIN) -> note master SOLVENT FRONT + avertissement console/journal (cas réel isorhamnétine 1,97 min qualité C 0 fragment).\n- S0c : _u2_synthetique à en-tête réaliste (f64 210/400/0,05 + table lambda à 1792, repli sans en-tête -> nominal) ; spectre 190 points lambda 190-379 pas 1 nm (sans paires -> 380 x 0,5 nm) ; analyser_uv -> 2 bandes 360;250 SANS épaulement ; offset UV géré ; UV_SRC_HYSTAR .u2 seul / .unt+.u2 / sans compagnon ; note_solvant (1,97 texte exact, 2,5 et 9,68 -> None) ; pics_uv_chrom sur la somme (solvant ~1,1 + standard ~10,0, solvant MAJEUR) + pic_uv_cible ; RUN COMPLET cube .u2 DANS le .d compagnon : détection UV d\'abord 2 pics, « RT of the CLOSEST UV peak retained », RT 10,00 source UV, spectre complet -> master uv_lambda_max 360;250 + bloc mgf UV (LMAX + ~180 lignes de spectre) + synthèse xlsx.\nNouveautés couvertes ce tour (26/10/2026 au soir — LECTEURS UV HYSTAR + DÉTECTION UV D\'ABORD, demande de Stéphane : intégrer le lecteur des exports .unt/.u2 (magic #BFALCCHROM#) et « détection UV d\'abord » dans le script) :\n- .unt (chromatogrammes 260/340 nm calibrés, lecture robuste en marche arrière sur les trailers) et .u2 (cube DAD complet : enregistrements [u32 t_ms][u16 sz][u32 aux][valeurs int16], paires doubles (v,v), SOMME des canaux seule exploitable — l\'ordre des canaux du firmware n\'est PAS monotone en longueur d\'onde) chargés comme source UV compagnonne du mzXML/.d (même base de nom ; .unt prioritaire) via charger_uv_hystar/charger_uv_fichier.\n- DÉTECTION UV D\'ABORD : la lecture MS cible TOUS les pics UV détectés (pics_uv_chrom, pas seulement le pic majeur — un standard minoritaire ne doit pas échapper, cf. run myricétine réel : la somme UV brute du .u2 est dominée par le pic de solvant à 1,02 min, le standard n\'étant que le 2e pic) et le RT final de chaque cible est le pic UV DÉTECTÉ le plus proche de son XIC (pic_uv_cible, tolérance FENETRE_ADDUITS_MIN) — sinon comportement historique (pic majeur).\n- S0b : .unt synthétique (date, traces 260/340, TIC ignoré, apex, rejet comme cube) ; .u2 synthétique (240 scans x 190 canaux, paires doubles, sommet, variante sans paires -> 380 canaux) ; compagnons (.txt magique, .txt.u2, priorité .unt, sans compagnon) ; pic_uv_cible (mineur proche / majeur / sans pic) ; choisir_lambda_reference ignore la trace somme (clé 0).\nNouveautés couvertes ce tour (26/10/2026 — HISTORIQUE + SAUVEGARDE DE REPRISE, demande de Stéphane : « ajoute un historique des dossiers traités avec une version donnée datée... enregistrer les fichiers de sortie dans un endroit temporaire afin que je puisse les récupérer et repartir de cette version si pb rencontré par après ») : AVANT toute écriture, copie des fichiers actuels de la banque dans %TEMP%/banque_historique/{AAAAMMJJ_HHMMSS}_{dossier}/avant/ (point de reprise si le run tourne mal) ; après un run réussi, copie des fichiers amendés dans la MÊME version sous outputs/ ; historique.csv (horodatage ; dossier ; version_script ; statut début/OK/ERREUR ; standards ; fichiers ; version) ; purge au-delà de HISTORIQUE_MAX_VERSIONS = 20 ; ERREUR journalisé SANS copie (la version saine reste le « avant ») ; l\'historique ne fait JAMAIS échouer un run :\n- S0 : VERSION_SCRIPT datée + nom_version + purger_historique (5 -> 3) + sauver_historique backup/final dans la même version.\n- S36 : run complet avec anciens fichiers seedés -> version datée unique, « avant » conserve l\'ancien mgf + l\'ancienne synthèse, « outputs » la banque amendée, historique.csv 2 lignes, messages console.\nNouveautés couvertes ce tour (26/10/2026 — RT GROUPÉ PAR MÉTHODE CHROMATOGRAPHIQUE, décision de Stéphane : les acquisitions de méthodes différentes ne se mélangent plus dans une même moyenne de tR ; tR_moyen / tR_variation / tR_nb_analyses calculés sur le groupe de la méthode chromatographique MAJORITAIRE (methode_chromato, code de SÉRIE ignoré, méthode vide = groupe à part) ; consensus MS2 inchangé (première ligne avec fragments, choix de Stéphane) ; SILENCIEUX donc aucune entrée traduire.py) :\n- S0 : ecrire_synthese pur -> 3 checks directs (méthode majoritaire, code de série ignoré, méthode vide).\nNouveautés couvertes ce tour (26/10/2026 — DÉDUPLICATION du master, décision de Stéphane : une seule ligne par (composé, polarité, adduit, ANALYSE) à l\'écriture du master et dans la synthèse ; corrige la duplication ×2 du dossier de test 2018 ; les counts RT_n_analyses / RI_parabens_n_analyses comptent des lignes dédupliquées ; helpers cle_dedup + dedupliquer_lignes, SILENCIEUX donc aucune entrée traduire.py) :\n- S0 : cle_dedup = (composé, polarité, adduit, analyse) ; dedupliquer_lignes garde la PREMIÈRE occurrence (lignes_master avant restantes).\nNouveautés couvertes ce tour (25/10/2026 au soir — RI PARABENS DANS LES NOMS DE COLONNES, demande de Stéphane : « Dans le nom de la column RI, rajoute RI_parabens à chaque fois pour donner la connaissance à des gens extérieurs sur quoi il a été calculé. ») :\n- SYNTHÈSE : les colonnes RI RENOMMÉES RI_parabens_moyen / RI_parabens_variation / RI_parabens_nb_analyses (le RI est interpolé sur les standards PARABÈNES : le nom porte l\'information pour des gens extérieurs ; EN : RI_parabens_mean / RI_parabens_variation / RI_parabens_n_analyses). La column RI du MASTER garde son nom court (fichier interne).\nNouveautés du tour précédent (25/10/2026 au soir — NB D\'ANALYSES + FRAGMENTS CONSENSUS, demandes de Stéphane : « Dans le summary, j\'aimerais avoir le nombre d\'analyses sur lequel a été calculé le RT et RI moyen en plus de la variation. On va pouvoir amender avec données réelles a priori par la suite. » + « Est ce que les 5_top_fragments (POS et/ou NEG) sont calculés sur un MS consensus ? Si oui, le préciser dans le nom de la colonne. ») :\n- SYNTHÈSE : NOUVELLES colonnes tR_nb_analyses et RI_nb_analyses (le nombre d\'acquisitions mesurées derrière chaque moyenne — RI_nb_analyses AFFICHÉ même quand RI_moyen est vidé par des méthodes différentes : avec la variation, le diagnostic reste possible).\n- FRAGMENTS : OUI, les top fragments sont calculés sur un spectre CONSENSUS (somme des scans MS2 de toutes les énergies de collision de l\'acquisition, précurseur exclu — même construction que le bloc « composite » du MGF) -> colonnes RENOMMÉES ms2_top_fragments_neg_consensus + ms2_top_fragments_pos_consensus (la column du master garde son nom ms2_top_fragments).\nNouveautés du tour précédent (25/10/2026 — RT_mean / VARIATIONS / FRAGMENTS PAR POLARITÉ / tR 2 DÉCIMALES, demandes de Stéphane : « dans le summary, c\'est bien RT_mean, et pas RT_min qui est calculé ou reporté ? Mets le RT et RI variation dans une colonne, ca permettra d\'identifier un pb de méthodes eventuellement ou de detection d\'un mauvais pic. ms2_top_fragments : on ne sait pas si c\'est en POS ou NEG (faut peut-etre le preciser et rajouter pour les 2 modes » + « Dan sle master, RT_ms_min : 2 chiffres apres la virgule toujours, meme si ce sont des 0 ») :\n- SYNTHÈSE : la column tR_min RENOMMÉE tR_moyen (EN RT_mean — la VALEUR était déjà la MOYENNE des acquisitions, l\'en-tête est maintenant explicite) ; NOUVELLES colonnes tR_variation (écart MAX des tR, 2 décimales, vide si une seule mesure) et RI_variation (écart MAX des RI, à l\'unité, AFFICHÉE même si RI_moyen est vidé par des méthodes différentes : un grand écart = pb de méthode ou mauvais pic) ; ms2_top_fragments REMPLACÉE par ms2_top_fragments_neg + ms2_top_fragments_pos (polarité du spectre identifiable) ; cellules numériques du xlsx au FORMAT Excel (0,00 / 0,0000) : les décimales s\'affichent TOUJOURS, même si ce sont des 0.\n- MASTER : tR_min et tR_ms_min REFORMATÉS à 2 décimales à chaque réécriture du master (lignes héritées « 9.5 » -> « 9.50 ») + check générique dans verifier_communs ; S20 : ligne quercétine héritée au format 1 décimale, reformatée après le run.\nNouveautés du tour précédent (25/10/2026 — RI SUR MÉTHODE\nCHROMATOGRAPHIQUE, clarification de Stéphane : « quand je parle\nde méthodes, je parle de méthode chromatographique. Bien sur\nque la methode d\'acquisition POS et NEG sont différentes, mais\non s\'en fout à ce stade ») :\n- methode_chromato() : la moyenne RI compare la méthode\n  CHROMATOGRAPHIQUE, PAS le nom brut — le code de SÉRIE en tête\n  du nom de méthode LC (« 240219B_LCMS_... » -> « LCMS_... »)\n  est IGNORÉ (le préfixe identifie la série d\'acquisition, pas\n  la chromatographie) ; un résumé décodé « flow ; column ;\n  gradient » est inchangé ; les polarités POS/NEG ne bloquent\n  JAMAIS (la column methode ne contient que la méthode LC).\n  S35 : acq1 (NEG) + acq2 (POS) avec des noms LC de SÉRIES\n  différentes mais MÊME chromatographie (repli submethods.xml)\n  -> RI_moyen 872 affiché ; run 3 (flow 0.400 = VRAIE\n  différence chromatographique) -> RI VIDE ; S0 : 3 unit checks\n  du helper.\nNouveautés du tour précédent (25/10/2026 — SYNTHÈSE SIMPLIFIÉE,\nliste des composés injectés) :\n- COLONNES : identité + mz_neg/mz_pos + tR_min (MOYEN des\n  acquisitions et polarités) + RI_moyen (MOYEN uniquement si les\n  méthodes des acquisitions sont équivalentes — une méthode\n  inconnue/vide ne bloque pas) + adduits_detectes +\n  ms2_top_fragments + uv_lambda_max. SUPPRIMÉS : erreur_ppm,\n  purete_uv, qualite, date_acquisition, methode, RI par polarité,\n  variation_RI, niveau_confiance, notes (tout reste dans le\n  master). Légende ROUGE seule (plus d\'ORANGE). S35 : le même\n  composé mesuré en NEG puis POS (MÊME méthode) -> RI_moyen 872\n  affiché ; le POS re-mesuré avec une méthode DIFFÉRENTE -> RI\n  VIDE (tR moyen inchangé).\nNouveautés couvertes ce tour :\n- RECALIBRATION AUTO SUR LE SEGMENT CALIBRANT (demande de\n  Stéphane : « par sécurité... soit en testant la calibration des\n  données, soit en la réalisant si les données de calibration\n  semblent décalées ») : RECALIBRER = "auto" — à chaque run les\n  clusters du calibrant (fenêtre 0,10-0,25 min) sont appariés à la\n  grille théorique à tolérance LARGE (RECALIBRER_TOL_PPM = 50 ppm),\n  le modèle ppm(m) = a + b/m est ajusté (moindres carrés, rejet\n  d\'outliers itératif 3xMAD, max 3 rejets) et la correction est\n  appliquée à TOUS les m/z du run (pics MS1, précurseurs et\n  fragments MS2) si |median ppm| > RECALIBRER_SEUIL_PPM (5) ;\n  garde : >= RECALIBRER_MIN_CLUSTERS (5) clusters sinon PAS de\n  correction ; les pics du calibrant sont corrigés EN PLACE ->\n  le contrôle de dérive post-run mesure l\'APRÈS. S26 : dérive\n  +20 ppm CORRIGÉE (erreur standard < 2 ppm), dérive nulle ->\n  « déjà calibrées » pas de recalibration, 3 clusters ->\n  garde sans correction ; S0 : fit a+b/m, outlier rejeté,\n  application pics + précurseur.\nNouveautés du tour précédent :\n- CHROM DE RÉFÉRENCE AUTO ACTIVÉ PAR DÉFAUT (captures de Stéphane :\n  « c\'est toujours 280 nm la ref » — le mode codé au tour précédent\n  était OPT-IN et son bandeau restait « reference chrom 280 nm »)\n  : UV_CHROM_AUTO = True et UV_CHROM_AUTO_PAS = 10 par défaut (une λ\n  du cube sur 10 analysée, bandeau « auto (1/10) » ; 0 = toutes).\n  S1 attend « auto (1/10) » ; S9 et S12 forcent AUTO=False (repli\n  « sum of traces » et cube 280 imposé = chemins NON-AUTO) ;\n  S25 force PAS=0 pour « auto (toutes) ».\nNouveautés du tour précédent :\n- DURÉE DE TRAVAIL AFFICHÉE EN FIN DE RUN (demande de Stéphane :\n  « rajoute en fin de script la durée de travail ») : main()\n  chronomètre le run (t0 = time.time()) et le bandeau final\n  affiche « Work duration : X » avant la ligne de fermeture —\n  formater_duree : « 4,2 s » sous la minute (virgule française),\n  « 2 min 13 s », « 1 h 02 min 25 s » ; check dans\n  verifier_communs (tous les runs réussis l\'affichent) + S0.\nNouveautés du tour précédent :\n- CHROM DE RÉFÉRENCE AUTO (UV_CHROM_AUTO, demande de Stéphane :\n  « moyen de choisir le chromatogramme de référence de manière\n  plus adéquate, notamment en analysant le cube DAD en amont de\n  quelques (ou tous les) chromatogrammes ? ») : la longueur d\'onde\n  de référence est choisie EN AMONT par SNR ((max-médiane)/MAD) —\n  TOUTES les λ du cube entre 210 et 600 nm (UV_CHROM_AUTO_PAS = 0)\n  ou UNE SUR UV_CHROM_AUTO_PAS ; gardes : une rampe de solvant\n  (max au bord de trace) n\'est jamais candidate, une λ ne DÉTRÔNE\n  la configurée (280) QUE si son SNR est x UV_CHROM_AUTO_MARGE (3)\n  ET co-élue à ± UV_CHROM_AUTO_TOL_MIN (0,5 min) — une boumbe de\n  solvant vue d\'une seule λ ne peut pas capturer la référence ;\n  défaut UV_CHROM_AUTO devenu True le même jour (tour suivant —\n  « c\'est toujours 280 nm la ref »), S9/S12 couvrent les chemins\n  NON-AUTO en forçant False.\n- SYNTHÈSE (demande de Stéphane) : feature_id et statut SUPPRIMÉS\n  (le CAS identifie la molécule), ms2_energies REMPLACÉE par les 5\n  top fragments (ms2_top_fragments), tR_min_neg/pos à 2 décimales,\n  RI_moyen à l\'unité, mz_neg/mz_pos à 4 décimales (déjà le cas) ;\n- QUALITÉ C DES SPECTRES NEG CORRIGÉE : le lecteur mzXML applique\n  abs() sur collisionEnergy (en NEG l\'export écrit des énergies\n  NÉGATIVES ; sans abs, le filtre « e >= 0 » vidait la liste ->\n  note_qualite rendait C pour de bons spectres) ; note_qualite ne\n  rend plus C que si AUCUN MS2 n\'a été collecté.\n- niveau_confiance (Schymanski et al. 2014) : column synthèse +\n  master — standard injecté MESURÉ (N° CAS du nom de fichier) = 1 ;\n  une valeur renseignée dans le master (2a : correspondance\n  bibliothèque/littérature ; 2b : évidence diagnostique) PRIME sur\n  le défaut et remonte telle quelle (annotations a posteriori de\n  molécules traitées manuellement).\n- RI EXTRAPOLATED hors plage des standards : un tR AVANT le 1er standard\n  (ex. avant l\'acide gallique) ou APRÈS le dernier est projeté sur\n  le segment extrême ; note « RI extrapolated (avant/après la plage\n  des standards) » dans le master (visible dans la synthèse) + ligne\n  journal « RI ... EXTRAPOLATED ». Un seul ancrage ne suffit pas\n  (aucune pente).\n- SORTIES RENOMMÉES banque_MS : banque_MS.mgf (MGF MS, comme\n  banque_uv.mgf), banque_MS_master.csv, banque_MS_synthese.xlsx\n  (anciens noms banque_standards.* — demande de Stéphane).\nNouveautés du tour précédent :\n- ms2_top_fragments : POURCENTAGE ENTRE PARENTHÈSES — format\n  « m/z (pct) » (ex. 255.0299 (24.6)) au lieu de « m/z:pct% »\n  (sigle % retiré à la demande de Stéphane le 25/10/2026).\nNouveautés du tour précédent :\n- SYNTHÈSE : RI_moyen (moyenne des RI NEG et POS, 1 décimale) et\n  variation_RI (|RI_pos - RI_neg|) ajoutés au classeur — l\'écart de\n  RI entre polarités aide à identifier des isomères proches ;\n  une seule polarité mesurée -> RI_moyen = cette valeur et\n  variation vide (S21 : NEG 867 / POS 877 -> 872.0 et 10).\n- ms2_top_fragments : 5 fragments (au lieu de 3), TRIÉS PAR M/Z\n  CROISSANT, chaque fragment suivi de son intensité EN % DU SPECTRE\n  TOTAL ; TOP_FRAGMENTS_MS2 = 5, la\n  constante TOP_FRAGMENTS = 3 ne régit plus que uv_lambda_max ;\n  l\'élection des 5 reste par intensité décroissante (isotopes\n  skippés avant le tri d\'affichage).\n- FENETRE_ADDUITS_MIN : 0.3 -> 0.5 min (tolérance des pics MS autour\n  du RT du pic UV — S18 : adduit à +0.4 min RETENU, à +0.6 min rejeté) ;\n- PARABEN_ADDUITS : POS = [M+H]+ (plus [M+Na]+) — les RI standards POS\n  se cherchent sur le proton (S17 : ancrages POS réellement mesurés) ;\n- MGF : IONS DE BRUIT À L\'INTENSITÉ PLANCHER (8) SUPPRIMÉS — le filtre\n  INTENSITE_MIN_MS2 = 8 s\'applique <= AVANT la sommation des scans\n  (un bruit à 8 dans 3 scans ne doit jamais « grossir » en 24) ;\n- 1 FICHIER = 1 SEUL COMPOSÉ (CAS du nom du fichier ; les autres\n  composés du master détectés dans le fichier = impuretés IGNORÉES) ;\n- pureté UV AFFICHÉE EN % (100 - RSD, column purete_uv_pct,\n  PURETE_MIN_PCT = 95).\n\nPièges connus (voir savoir) :\n- B._CONSOLE = None AVANT de restaurer sys.stdout ;\n- les print() du MILIEU de run vont au JOURNAL (taire_console) ->\n  lancer() capture le journal via un wrapper de supprimer_journal ;\n- polarité mzXML "+" / "-" ; xlsx = inline strings dans sheet1.xml ;\n- master complet -> PubChem jamais interrogé ;\n- ligne durable RUN : regex "RUN (\\d+)/(\\d+)" ;\n- fenêtre MS ciblée : le scan hors fenêtre n\'est PAS décodé.\n'
import base64
import csv
import io
import json
import math
import os
import re
import shutil
import struct
import sys
import tempfile
import zipfile
import zlib
import importlib.util

RACINE = "/home/user"
SCRIPT = os.path.join(RACINE, 'standards_bank_extraction.py')
SCENS = os.path.join(RACINE, "tests_banque", "scenarios")

spec = importlib.util.spec_from_file_location("banque", SCRIPT)
B = importlib.util.module_from_spec(spec)
sys.modules["banque"] = B
spec.loader.exec_module(B)

# DÉCISION À LA FIN (20e correctif) : DECISION_FIN baissé à
# False au chargement garantit qu'AUCUN scénario du harnais ne
# déclenche jamais la question d'amendement (les scénarios
# interactifs S39/S42 le remontent explicitement à True pour
# la tester).
B.DECISION_FIN = False

# ------------------------------------------------------------------
# Résultats
# ------------------------------------------------------------------
RESULTATS = []


def check(nom, cond):
    ok = bool(cond)
    RESULTATS.append((nom, ok))
    print(("  PASS  " if ok else "  ÉCHEC") + " %s" % nom)
    return ok


def titre(txt):
    print("\n" + "=" * 72)
    print(txt)
    print("=" * 72)


# ------------------------------------------------------------------
# Capture console + journal
# ------------------------------------------------------------------
_JOURNAL_CAPTURE = {}
_SUPPRIMER_ORIG = B.supprimer_journal


def _supprimer_capture():
    try:
        with open(B.JOURNAL_TXT, "r", encoding="utf-8") as f:
            _JOURNAL_CAPTURE["txt"] = f.read()
    except (OSError, ValueError):
        pass
    _SUPPRIMER_ORIG()


B.supprimer_journal = _supprimer_capture


def lancer(module, dossier, capture=None):
    """Lance module.main() sur `dossier` ; retourne (console, err, journal)."""
    err = None
    con = io.StringIO()
    vrai = sys.stdout
    module._CONSOLE = None
    module._JOURNAL_FH = None
    module._DERNIERE_LIGNE = ""
    cap = capture if capture is not None else _JOURNAL_CAPTURE
    cap.clear()
    sys.stdout = con
    module.sys.argv = [SCRIPT, dossier] if dossier else [SCRIPT]
    try:
        module.main()
    except SystemExit as e:
        err = e
    finally:
        module._CONSOLE = None          # AVANT de restaurer (piège)
        module._JOURNAL_FH = None
        sys.stdout = vrai
    return con.getvalue(), err, cap.get("txt", "")


def configurer(module, dossier):
    module._CODES_METHODES = {}
    module._CODE_METHODE_RUN = ""
    module.DOSSIER_MZXML = dossier
    module.MASTER_CSV = os.path.join(dossier, 'standards_bank_master.csv')
    module.RI_CSV = os.path.join(dossier, "ri_calibrations.csv")
    module.MGF_SORTIE = os.path.join(dossier, 'standards_bank_ms.mgf')
    module.UV_MGF = os.path.join(dossier, 'standards_bank_uv.mgf')
    module.SYNTHESE_XLSX = os.path.join(
        dossier, 'standards_bank_summary.xlsx')
    module.RAPPORT_MD = os.path.join(
        dossier, 'standards_bank_report.md')
    module.METHODS_CSV = os.path.join(
        dossier, 'standards_bank_methods.csv')
    module.SAUTER_ANALYSES_BANQUE = False
    module.ENRICHIR_LIBRAIRIE = False
    module.LIBRAIRIE_MGF = os.path.join(dossier,
                                        'standards_bank_library.mgf')
    module.DOSSIER_UV = os.path.join(dossier, "UV")
    module.DOSSIER_UV_CHROM = os.path.join(dossier, "UV", "chrom")
    module.DOSSIER_DAD = ""
    module.DOSSIER_BAF = ""
    module.PURETE_LAMBDAS = []
    module.DOSSIER_HISTORIQUE = os.path.join(dossier,
                                            'history')
    module.HISTORIQUE_INDEX = os.path.join(
        dossier, 'history', 'history.csv')
    os.makedirs(module.DOSSIER_UV_CHROM, exist_ok=True)


def scenario(nom):
    d = os.path.join(SCENS, nom)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    return d


# ------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------
def gauss(t, mu, sigma, h=1.0):
    return h * math.exp(-0.5 * ((t - mu) / sigma) ** 2)


def grille(t0, t1, pas, aligne):
    """t0..t1 par pas de `pas`, un point tombant EXACTEMENT sur `aligne`."""
    dec = (aligne - t0) % pas
    start = t0 + (dec if dec > 1e-12 else 0.0)
    n = int(round((t1 - start) / pas))
    return [round(start + i * pas, 9) for i in range(n + 1)]


def ecrire_mzxml(path, scans, date=None):
    lignes = ['<?xml version="1.0" encoding="utf-8"?>',
              '<mzXML xmlns="http://psi.hupo.org/ms/mzxml">']
    msrun = ' <msRun scanCount="%d"' % len(scans)
    if date:
        msrun += ' startTimeStamp="%s"' % date
    lignes.append(msrun + '>')
    for s in scans:
        atts = ['num="%d"' % s["num"], 'msLevel="%d"' % s["ms_level"],
                'polarity="%s"' % s["polarity"],
                'retentionTime="PT%.4fS"' % (s["rt_min"] * 60.0)]
        if s.get("ce") is not None:
            atts.append('collisionEnergy="%.1f"' % s["ce"])
        lignes.append('  <scan ' + " ".join(atts) + '>')
        if s.get("precursor") is not None:
            lignes.append('   <precursorMz precursorCharge="1" '
                          'activationMethod="CID" windowWideness="4.0">'
                          '%s</precursorMz>' % s["precursor"])
        brut = b"".join(struct.pack(">ff", mz, it)
                        for mz, it in s["peaks"])
        b64 = base64.b64encode(zlib.compress(brut)).decode()
        lignes.append('   <peaks compressionType="zlib" precision="32" '
                      'byteOrder="network" contentType="m/z-int">%s'
                      '</peaks>' % b64)
        lignes.append('  </scan>')
    lignes += [' </msRun>', '</mzXML>']
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes))


def ecrire_mzml(path, scans, date=None):
    """72e — fixture mzML (indexedmzML minimal façon d2mz) :
    cvParams ms level / scan start time (unit minute) /
    positive-negative scan ; precursorList avec selected ion
    m/z, charge state, isolation window offsets (1,0 + 1,0 ->
    window 2,0), activation CID + collision energy ;
    binaryDataArrayList zlib + 32-bit float (m/z + intensity).
    Même dicts que ecrire_mzxml (polarity \"+\"/\"-\")."""
    lignes = ['<?xml version="1.0" encoding="utf-8"?>',
              '<indexedmzML xmlns="http://psi.hupo.org/ms/mzml">',
              ' <mzML version="1.1.0">']
    run = ' <run id="r1"'
    if date:
        run += ' startTimeStamp="%s"' % date
    lignes.append(run + '>')
    lignes.append('  <spectrumList count="%d">' % len(scans))

    def cv(nom, valeur=None, unite=None):
        s = ('   <cvParam cvRef="MS" accession="MS:0000" '
             'name="%s"' % nom)
        if valeur is not None:
            s += ' value="%s"' % valeur
        if unite is not None:
            s += (' unitCvRef="UO" unitAccession="UO:0000"'
                  ' unitName="%s"' % unite)
        return s + '/>'

    def tableau(nom, valeurs):
        brut = b"".join(struct.pack("<f", v) for v in valeurs)
        b64 = base64.b64encode(zlib.compress(brut)).decode()
        return ('   <binaryDataArray encodedLength="0">'
                '<cvParam cvRef="MS" accession="MS:1000574" '
                'name="zlib compression"/>'
                '<cvParam cvRef="MS" accession="MS:1000521" '
                'name="32-bit float"/>'
                '<cvParam cvRef="MS" accession="MS:1000514" '
                'name="%s"/>'
                '<binary>%s</binary></binaryDataArray>'
                % (nom, b64))

    for i, s in enumerate(scans):
        pol = "positive scan" if s["polarity"] in ("+", "POS") \
            else "negative scan"
        lignes.append('  <spectrum index="%d" id="scan=%d">'
                      % (i, s["num"]))
        if s["ms_level"] == 1:
            lignes.append(cv("MS1 spectrum"))
            lignes.append(cv("ms level", 1))
        else:
            lignes.append(cv("MSn spectrum"))
            lignes.append(cv("ms level", 2))
        lignes.append('   <scanList count="1"><scan>')
        lignes.append(cv("scan start time", "%.5f" % s["rt_min"],
                         "unit minute"))
        lignes.append(cv(pol))
        lignes.append('   </scan></scanList>')
        if s.get("precursor") is not None:
            lignes.append('   <precursorList count="1">'
                          '<precursor>')
            lignes.append('    <isolationWindow>'
                          '<cvParam cvRef="MS" '
                          'accession="MS:1000827" '
                          'name="isolation window target m/z" '
                          'value="%s"/>'
                          '<cvParam cvRef="MS" '
                          'accession="MS:1000828" '
                          'name="isolation window lower offset" '
                          'value="1.0"/>'
                          '<cvParam cvRef="MS" '
                          'accession="MS:1000829" '
                          'name="isolation window upper offset" '
                          'value="1.0"/>'
                          '</isolationWindow>' % s["precursor"])
            lignes.append('    <selectedIonList count="1">'
                          '<selectedIon>')
            lignes.append(cv("selected ion m/z", s["precursor"]))
            lignes.append(cv("charge state", 1))
            lignes.append('    </selectedIon></selectedIonList>')
            lignes.append('    <activation>')
            lignes.append(cv("collision-induced dissociation"))
            lignes.append(cv("collision energy", "%.1f" % s["ce"],
                             "electronvolt"))
            lignes.append('    </activation>')
            lignes.append('   </precursor></precursorList>')
        mzs = [m for m, _ in s["peaks"]]
        ints = [it for _, it in s["peaks"]]
        lignes.append('   <binaryDataArrayList count="2">')
        lignes.append(tableau("m/z array", mzs))
        lignes.append(tableau("intensity array", ints))
        lignes.append('   </binaryDataArrayList>')
        lignes.append('  </spectrum>')
    lignes += ['  </spectrumList>', ' </run>', ' </mzML>',
               '</indexedmzML>']
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes))


def ecrire_chrom(dossier, base, traces):
    """traces : {lambda_nm: [(t_min, absorbance)]} -> UV/chrom/{base}_{lam}nm.txt"""
    for lam, pts in traces.items():
        p = os.path.join(dossier, "%s_%03dnm.txt" % (base, lam))
        with open(p, "w", encoding="utf-8") as f:
            for t, a in pts:
                f.write("%.4f\t%.6f\n" % (t, a))


def ligne_master(cas="153-18-4", pol="NEG",
                 adduits="[M-H]-;[M+HCOO]-", masse="610.1534",
                 nom="rutine", confiance=""):
    return {"feature_id": cas, 'name': nom, 'formula': "C27H30O16",
            'exact_mass': masse,
            "inchikey": "IKFEXGXHQNNCCE-UHFFFAOYSA-N",
            "smiles": "CC1OC(OC2=CC3=C(C=C2O)C(=O)OC3)C(O)C(O)C1O",
            "cas": cas, 'adduct': adduits, 'polarity': pol,
            'iupac_name': "%s (test)" % nom,
            'confidence_level': confiance}


def ecrire_master(path, rows):
    champs = ["feature_id", 'name', 'formula', 'exact_mass', "inchikey",
              "smiles", "cas", 'adduct', 'polarity', 'iupac_name',
              'confidence_level']
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=champs, delimiter=";")
        w.writeheader()
        w.writerows(rows)


def lire_master(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def ecrire_ri_csv(path, lignes):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["sequence", 'polarity', "rt_min", "RI"])
        for l in lignes:
            w.writerow(l)


def ecrire_parabens_ri(d, pol="-", seq="SEQ01"):
    """Étalon RI du run SANS UV (lecture MS complète) : methyl
    (RI 800) à 8,0 min + ethyl (RI 900) à 11,0 min -> ancrages
    mesurés sur ce run (le RI n'est calculé QUE si le fichier
    'parabens' est dans le dossier)."""
    adduit = "[M-H]-" if pol == "-" else "[M+H]+"
    especes = [(B.masse_theorique(m, adduit), t, 4000.0)
               for (_n, m, _ri), t in zip(B.ETALONS_RI[2:4],
                                          (8.0, 11.0))]
    if pol == "-":
        cal = CAL_PICS
    else:
        cal = [(m, 1000.0)
               for m in B.generer_masses_reference()["POS"][:3]]
    pb = "parabens_std_%s_%s.mzXML" % ("NEG" if pol == "-"
                                       else "POS", seq)
    gp = grille(0.0, 20.0, 0.1, 0.0)
    ecrire_mzxml(os.path.join(d, pb),
                 scans_ms1(gp, especes, pol=pol, calibrant=cal))
    return pb


def ecrire_methode_hystar(d, contenu=None):
    """Dossier de méthode Bruker (*.m) avec un hystar.method
    synthétique (LC : flux, colonne, gradient)."""
    dm = os.path.join(d, "29098.m")
    os.makedirs(dm, exist_ok=True)
    if contenu is None:
        contenu = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            "<HyStarMethod>\n"
            " <Pump>\n"
            '  <FlowRate Value="0.300"/>\n'
            "  <ColumnConfiguration>\n"
            "   <ColumnName>Acquity UPLC BEH C18 150 x 2.1 mm"
            " 1.7 um</ColumnName>\n"
            "  </ColumnConfiguration>\n"
            "  <GradientTable>\n"
            '   <Row Time="0.0" PctB="5.0"/>\n'
            '   <Row Time="20.0" PctB="95.0"/>\n'
            '   <Row Time="23.0" PctB="95.0"/>\n'
            '   <Row Time="24.0" PctB="5.0"/>\n'
            "  </GradientTable>\n"
            " </Pump>\n"
            "</HyStarMethod>\n")
    with open(os.path.join(dm, "hystar.method"), "w",
              encoding="utf-8") as f:
        f.write(contenu)
    return dm


CONTENU_SUBMETHODS = (
    '<?xml version="1.0" encoding="iso-8859-1"?>\n'
    "<method>\n"
    "<submethods>\n"
    '<submethod program="HyStar_LC" revision="0">\n'
    "<name>240219B_LCMS_Phenomenex_XBC18_BEEMED_150-21-17_40_ACN045.m"
    "</name>\n"
    "<files>\n"
    '<file name="hystar.method"/>\n'
    "</files>\n"
    "</submethod>\n"
    '<submethod program="DataAnalysis" revision="0">\n'
    "<name>NEG_AutoCal NaFAc_TIC_cdf export_Rename&amp;MovecdfFile_IMBE"
    "_ML.m</name>\n"
    "<files>\n"
    '<file name="DataAnalysis.Method"/>\n'
    "</files>\n"
    "</submethod>\n"
    '<submethod program="microTOFQImpactControl" revision="0">\n'
    "<name>260123_B16b_NEG_MULTIce_FocusNoActive_MS1-16Hz_MS2-8Hz_55-"
    "1200_3000_MV.m</name>\n"
    "<files>\n"
    '<file name="microTOFQImpactAcquisition.method"/>\n'
    "</files>\n"
    "</submethod>\n"
    '<submethod program="HyStar_Autosampler" revision="0">\n'
    "<name>Standard</name>\n"
    "<files/>\n"
    "</submethod>\n"
    "</submethods>\n"
    "<locked>false</locked>\n"
    "<readonly>true</readonly>\n"
    "<comment></comment>\n"
    "</method>\n")


def ecrire_submethods(d, contenu=None):
    """submethods.xml (VRAI fichier de Stéphane, dossier .m) : repli ->
    nom de la méthode LC quand hystar.method n'est pas décodé."""
    dm = os.path.join(d, "29098.m")
    os.makedirs(dm, exist_ok=True)
    if contenu is None:
        contenu = CONTENU_SUBMETHODS
    with open(os.path.join(dm, "submethods.xml"), "w",
              encoding="utf-8") as f:
        f.write(contenu)
    return dm


MZ_MH = B.masse_theorique(610.1534, "[M-H]-")        # ~609.1461
MZ_HCOO = B.masse_theorique(610.1534, "[M+HCOO]-")   # ~655.1511
MZ_NA = B.masse_theorique(610.1534, "[M+Na]+")       # ~633.1426
MZ_H = B.masse_theorique(610.1534, "[M+H]+")         # ~611.1607
MU_MS = 10.0 + 3.5 / 60.0            # pic MS = t_uv_maj (10.000) + 3,5 s
MU_UV = 10.0 - 6.0 / 60.0          # pic UV dans le fichier chrom :
                                     # 0,1 min avant (UV_OFFSET_SEC
                                     # = 6 s) -> t_uv_maj = 10.000
                                     # (le standard sort à 10,0 min)
CAL_PICS = [(m, 1000.0)
            for m in B.generer_masses_reference()["NEG"][:3]]


def scans_ms1(t_grille, especes, pol="-", calibrant=None):
    """especes : [(mz, t_sommet, hauteur)] ; XIC gaussien sigma 0,1."""
    scans = []
    for i, t in enumerate(t_grille, 1):
        peaks = [(mz, h * gauss(t, mu, 0.1))
                 for mz, mu, h in especes
                 if h * gauss(t, mu, 0.1) > 1.0]
        if calibrant and 0.10 <= t <= 0.25:
            peaks = peaks + calibrant
        scans.append({"num": i, "ms_level": 1, "polarity": pol,
                      "rt_min": t, "peaks": peaks})
    return scans


def scans_ms2(rt, precursor, energies, pol="-", num0=0, frags=8):
    scans = []
    for k, ce in enumerate(energies, 1):
        peaks = [(150.1 + 50.0 * i, 900.0 - 40.0 * i)
                 for i in range(frags)]
        scans.append({"num": num0 + k, "ms_level": 2, "polarity": pol,
                      "rt_min": rt, "ce": ce, "precursor": precursor,
                      "peaks": peaks})
    return scans


def traces_uv_std(mu_uv=None, mus_lams=None):
    """Traces chrom du standard : 280 (réf, h 1,0), 320 (h 0,7),
    254 (h 0,9, même forme) — pics à mu_uv, grille alignée."""
    if mu_uv is None:
        mu_uv = MU_UV
    if mus_lams is None:
        mus_lams = {254: 0.9, 280: 1.0, 320: 0.7}
    g = grille(0.0, 20.0, 0.05, mu_uv)
    return {lam: [(t, gauss(t, mu_uv, 0.15, h)) for t in g]
            for lam, h in mus_lams.items()}


def bandeau_entete(con):
    lignes = con.splitlines()
    try:
        i = lignes.index("=" * 78)
    except ValueError:
        return []
    out = []
    for l in lignes[i + 1:]:
        if l == "=" * 78:
            break
        out.append(l)
    return out


def verifier_communs(nom_scen, con, err, journal, n_std=1, natif=False,
                     n_fichiers=None, rapport="banque"):
    if n_fichiers is None:
        n_fichiers = n_std
    check("%s : run sans erreur (SystemExit)" % nom_scen, err is None)
    check("%s : journal effacé en fin de run réussi"
          % nom_scen, not os.path.exists(B.JOURNAL_TXT))
    check('%s : « Log deleted » annoncé' % nom_scen,
          'Log deleted' in con)
    check('%s : « Work duration: » shown at the end of the run'
          % nom_scen, 'Work duration:' in con
          and re.search('Work duration: \\d', con))
    res = re.search('FINISHED — (\\d+) standard\\(s\\) measured over '
                    r"(\d+) file\(s\)", con)
    check('%s : résumé TERMINÉ %d standard(s) / %d file(s)'
          % (nom_scen, n_std, n_fichiers),
          bool(res) and int(res.group(1)) == n_std
          and int(res.group(2)) == n_fichiers)
    if rapport == "banque":
        check('%s : rapport de run écrit (standards_bank_report.md)'
              % nom_scen, os.path.exists(B.RAPPORT_MD))
    else:
        check('%s : rapport de run écrit en SECOURS (%s)'
              % (nom_scen, os.path.basename(B.RAPPORT_MD)),
              'run report written INSTEAD in:' in con)
    bandeau = bandeau_entete(con)
    check("%s : bandeau d'en-tête présent" % nom_scen, len(bandeau) >= 5)
    check("%s : bandeau <= 78 colonnes" % nom_scen,
          all(len(l) <= 78 for l in bandeau))
    check('%s : bandeau sous-titre explicite « Amending the bank :'
          " spectres MS1/MS2, UV et RT/RI des composés »" % nom_scen,
          any(('Amending the bank: MS1/MS2 spectra,'
               ' UV spectra and RT/RI of compounds') in l for l in bandeau))
    src = ("Bruker .d file(s) (native MS reading)" if natif
           else "mzXML file(s)")
    check('%s : header Data : %d %s'
          % (nom_scen, n_fichiers, src),
          any(('Data        : %d %s' % (n_fichiers, src)) in l
              for l in bandeau))
    check("%s : journal non vide" % nom_scen, bool(journal))
    mrows = lire_master(B.MASTER_CSV)
    check("%s : master RT TOUJOURS à 2 décimales (RT_min / "
          "RT_ms_min, même si ce sont des 0)" % nom_scen,
          all(re.match(r"^\d+\.\d{2}$", (r.get(k) or "").strip())
              for r in mrows for k in ('RT_min', 'RT_ms_min')
              if (r.get(k) or "").strip()))


def blocs_mgf(path):
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        txt = f.read()
    return txt.split("BEGIN IONS\n")


def feuille_xlsx(path):
    with zipfile.ZipFile(path) as z:
        return z.read("xl/worksheets/sheet1.xml").decode("utf-8")


# ==================================================================
# S0 — tests unitaires
# ==================================================================
def sc_unitaires():
    titre("S0 — unitaires : lambdas / pics_uv_chrom / pureté / sommet")
    pts = [(t, gauss(t, 5.0, 0.15, 1.0))
           for t in grille(0.0, 20.0, 0.05, 5.0)]
    check("S0 : trace de référence = 280 nm si présente (AUTO garde "
          "la λ configurée à SNR égal)",
          B.trace_reference_uv({254: pts, 280: pts, 320: pts}) == 280)
    check("S0 : AUTO (défaut) : sans 280 dans les traces -> la "
          "MEILLEURE l'emporte (254 ici), pas de repli aveugle",
          B.trace_reference_uv({254: pts, 300: pts}) == 254)
    old_auto = B.UV_CHROM_AUTO
    try:
        B.UV_CHROM_AUTO = False
        check('S0 : sans AUTO ni 280 -> None (repli sum of traces)',
              B.trace_reference_uv({254: pts, 300: pts}) is None)
    finally:
        B.UV_CHROM_AUTO = old_auto
    check("S0 : lambdas_dad_demandees = 254/280/320/360",
          B.lambdas_dad_demandees() == [254, 280, 320, 360])
    old = B.PURETE_LAMBDAS
    try:
        B.PURETE_LAMBDAS = [280, 320]
        check("S0 : lambdas_dad_demandees sans doublon avec pureté",
              B.lambdas_dad_demandees() == [254, 280, 320, 360])
    finally:
        B.PURETE_LAMBDAS = old
    # --- pureté : RSD interne -> % affichés
    check("S0 : PURETE_MIN_PCT = 95 (= 100 - RSD 5)",
          B.PURETE_MIN_PCT == 95.0)
    check("S0 : purete_uv_pct(0) = 100, (12.5) = 87.5, None -> None",
          B.purete_uv_pct(0.0) == 100.0
          and abs(B.purete_uv_pct(12.5) - 87.5) < 1e-9
          and B.purete_uv_pct(None) is None)
    # --- MGF : ions de bruit à l'intensité plancher (8)
    check("S0 : INTENSITE_MIN_MS2 = 8 (plancher de bruit)",
          B.INTENSITE_MIN_MS2 == 8.0)
    som = B.sommer_spectres([[(100.10, 8.0), (150.10, 900.0)],
                             [(100.10, 8.0), (150.10, 900.0)]])
    check("S0 : sommer_spectres : bruit à 8 supprimé AVANT sommation "
          "(jamais sommé en 16)",
          som == [(150.1, 1800.0)])
    som2 = B.sommer_spectres([[(100.10, 8.0), (100.20, 9.0)]])
    check("S0 : sommer_spectres : 8 supprimé, 9 gardé (filtre <=)",
          som2 == [(100.2, 9.0)])
    # --- top_fragments_precis : 5 fragments, tri m/z croissant, %
    # relatif au pic MAJEUR (base 100), isotope skippé
    tp = B.top_fragments_precis(
        [[(301.0354, 900.0), (302.0388, 350.0), (271.0245, 800.0),
          (255.0299, 700.0), (163.0021, 100.0)]])
    check("S0 : top_fragments_precis : TOP_FRAGMENTS_MS2 = 5, TRI m/z "
          "croissant, % RELATIF AU PIC MAJEUR (base 100), "
          "isotope M+1 SKIPPÉ de l'élection",
          B.TOP_FRAGMENTS_MS2 == 5
          and [(round(mz, 4), round(pct, 1)) for mz, _it, pct in tp]
          == [(163.0021, 11.1), (255.0299, 77.8),
              (271.0245, 88.9), (301.0354, 100.0)])
    tp2 = B.top_fragments_precis(
        [[(301.0354, 900.0), (302.0388, 350.0), (301.0387, 90.0),
          (271.0245, 800.0), (255.0299, 700.0), (163.0021, 100.0)]],
        precursor_mz=301.0354)
    check("S0 : top_fragments_precis : PRÉCURSEUR (et isotopes M+1/"
          "M+2) EXCLU quand precursor_mz est fourni (base 100 = "
          "nouveau pic majeur)",
          [(round(mz, 4), round(pct, 1)) for mz, _it, pct in tp2]
          == [(163.0021, 12.5), (255.0299, 87.5),
              (271.0245, 100.0)])
    # --- 37e correctif : MGF UV sans les intensités nulles
    b37 = B.bloc_uv_mgf("X_1", "nom37", "111", 5.0, "300",
                        [(240, -0.02), (250, 0.00004),
                         (300, 0.5), (350, 0.0), (400, 1.0)])
    check("S0 : bloc_uv_mgf : points d'intensité NULLE (négatifs "
          "ramenés à 0 par la normalisation, 0 exacts, arrondis "
          "0.0000) NON écrits — le maximum 1.0000 toujours conservé",
          [l for l in b37["lignes"] if re.match(r"^\d+ ", l)]
          == ["300 0.5000", "400 1.0000"]
          and "LMAX=300" in b37["lignes"]
          and "END COMPOUND" in b37["lignes"])
    d37 = tempfile.mkdtemp(prefix="uv37_")
    p37 = os.path.join(d37, "standards_bank_uv.mgf")
    _sav37 = (B.UV_MGF, B.LEGACY_UV_MGF)
    B.UV_MGF = p37
    with open(p37, "w", encoding="utf-8") as f:
        f.write("BEGIN COMPOUND\nNAME=ancien\nFEATURE_ID=A_1\n"
                "ACQUISITION=999\nRTINSECONDS=600.0\nLMAX=300\n"
                "250 0.0000\n300 0.5000\nEND COMPOUND\n\n")
    n37 = B.ecrire_uv_mgf([{"feature_id": "B_1",
                            "acquisition": "888",
                            "lignes": ["BEGIN COMPOUND", "NAME=new",
                                       "FEATURE_ID=B_1",
                                       "ACQUISITION=888",
                                       "RTINSECONDS=60.0",
                                       "LMAX=280", "280 1.0000",
                                       "300 0.0000",
                                       "END COMPOUND"]}])
    t37 = open(p37, encoding="utf-8").read()
    B.UV_MGF, B.LEGACY_UV_MGF = _sav37
    shutil.rmtree(d37, ignore_errors=True)
    check("S0 : ecrire_uv_mgf : ancien bloc MIGRÉ — les lignes "
          "« lambda 0.0000 » sont retirées à la réécriture, les "
          "valeurs NON nulles intactes, 2 blocs",
          n37 == 2
          and " 0.0000" not in t37
          and "300 0.5000" in t37
          and "280 1.0000" in t37
          and t37.count("BEGIN COMPOUND") == 2)
    # --- étalons RI : adduits de détection (POS = proton, pas Na)
    check("S0 : PARABEN_ADDUITS : NEG [M-H]- / POS [M+H]+",
          B.PARABEN_ADDUITS == {"NEG": "[M-H]-", "POS": "[M+H]+"})
    check("S0 : méthyl paraben [M+H]+ ~ 153.0546 (pas [M+Na]+ 175)",
          abs(B.masse_theorique(152.04734, B.PARABEN_ADDUITS["POS"])
              - 153.0546) < 0.001)
    # --- pics_uv_chrom : 3 gaussiennes, la plus petite < 5 % -> 2 pics
    g = grille(0.0, 20.0, 0.05, 5.0)
    trace = ([(t, gauss(t, 5.0, 0.15, 1.0)) for t in g]
             + [(t, gauss(t, 10.0, 0.15, 0.3)) for t in g]
             + [(t, gauss(t, 15.0, 0.15, 0.04)) for t in g])
    d = {}
    for t, a in trace:
        d[round(t, 6)] = d.get(round(t, 6), 0.0) + a
    serie = sorted(d.items())
    pics = B.pics_uv_chrom({280: serie}, 6.0)
    check("S0 : pics_uv_chrom -> 2 pics (seuil 5 % du max)",
          len(pics) == 2)
    check("S0 : pics_uv_chrom RT échelle MS (+ offset 0,1 min)",
          len(pics) == 2 and abs(pics[0][0] - (5.0 + 6.0 / 60.0)) < 0.01
          and abs(pics[1][0] - (10.0 + 6.0 / 60.0)) < 0.01)
    check("S0 : pics_uv_chrom trace vide -> []",
          B.pics_uv_chrom({}, None) == [])
    # --- cap 12 pics
    trace = []
    for i in range(15):
        trace += [(t, gauss(t, 1.0 + i, 0.1, 1.0 - 0.01 * i))
                  for t in grille(0.0, 20.0, 0.05, 1.0 + i)]
    d = {}
    for t, a in trace:
        d[round(t, 6)] = d.get(round(t, 6), 0.0) + a
    pics = B.pics_uv_chrom({280: sorted(d.items())}, 6.0)
    check("S0 : pics_uv_chrom cap 12 (15 maxima -> 12)",
          len(pics) == 12)
    # --- 63e : UNION multi-λ — le pic 254 invisible sur la 280 est détecté
    g = grille(0.0, 20.0, 0.05, 5.0)
    pics = B.pics_uv_chrom(
        {254: [(t, gauss(t, 3.0, 0.15, 5.0)) for t in g],
         280: [(t, gauss(t, 8.0, 0.15, 1.0)) for t in g]}, 0.0)
    check("S0 : 63e union multi-λ — le pic 254 à 3.0 invisible sur "
          "la 280 est DÉTECTÉ aussi (2 pics)",
          len(pics) == 2 and abs(pics[0][0] - 3.0) < 0.01
          and abs(pics[1][0] - 8.0) < 0.01)
    pics = B.pics_uv_chrom(
        {254: [(t, gauss(t, 5.0, 0.15, 1.0)) for t in g],
         280: [(t, gauss(t, 5.02, 0.15, 0.6)) for t in g]}, 0.0)
    check("S0 : 63e pics co-élus à plusieurs λ -> 1 pic fusionné "
          "(hauteur max gardée)",
          len(pics) == 1 and abs(pics[0][0] - 5.0) < 0.05
          and abs(pics[0][1] - 1.0) < 0.01)
    trace254, trace280 = [], []
    for i in range(10):
        trace254 += [(t, gauss(t, 0.5 + i, 0.05, 1.0 - 0.02 * i))
                     for t in grille(0.0, 20.0, 0.05, 0.5 + i)]
        trace280 += [(t, gauss(t, 10.5 + i, 0.05, 1.0 - 0.02 * i))
                     for t in grille(0.0, 20.0, 0.05, 10.5 + i)]
    pics = B.pics_uv_chrom({254: trace254, 280: trace280}, 0.0)
    check("S0 : 63e cap total UV_PICS_MAX (20 pics sur 2 λ -> 16)",
          len(pics) == 16)
    # --- pureté
    g = grille(0.0, 20.0, 0.05, MU_UV)
    t1 = [(t, gauss(t, MU_UV, 0.15, 1.0)) for t in g]
    t2 = [(t, gauss(t, MU_UV, 0.15, 0.5)) for t in g]
    rsd = B.purete_uv({280: t1, 320: t2}, MU_UV)
    check("S0 : pureté (RSD interne) ~ 0 pour formes identiques",
          rsd is not None and rsd < 0.5)
    t254 = [(t, gauss(t, MU_UV - 0.1, 0.08, 1.0)
             + gauss(t, MU_UV + 0.1, 0.08, 1.0)) for t in g]
    rsd2 = B.purete_uv({254: t254, 280: t1}, MU_UV)
    check("S0 : pureté (RSD interne) élevé pour formes différentes",
          rsd2 is not None and rsd2 > 5.0)
    # --- sommet_uv offset
    som = B.sommet_uv(t1, None, 6.0)
    check("S0 : sommet_uv -> mu + offset/60",
          som is not None and abs(som[0] - 10.0) < 0.001)
    check("S0 : UV_OFFSET_SEC = 6 s (0.1 min — réduit de 30 s à la "
          "demande de Stéphane « 30 sec pour chercher le spectre MS "
          "autour de l'UV c'est beaucoup également »)",
          B.UV_OFFSET_SEC == 6.0)
    check("S0 : OFFSET_UV_MAX_S = 30 s (garde |delta| de la mesure "
          "d'offset UV->MS — 58e)",
          B.OFFSET_UV_MAX_S == 30.0)
    # --- énergies / masses
    check("S0 : etiquette 10 eV -> 5-10",
          B.etiquette_energie(10.0) == "5-10")
    check("S0 : etiquette 60 eV -> 30-60",
          B.etiquette_energie(60.0) == "30-60")
    check("S0 : etiquette 80 eV -> 40-80 (nouveau)",
          B.etiquette_energie(80.0) == "40-80")
    check("S0 : etiquette 50 eV -> 50 (hors fenêtres)",
          B.etiquette_energie(50.0) == "50")
    # --- feature_id enrichi dans le master
    check("S0 : feature_id_complet : CAS_POL_analyse",
          B.feature_id_complet({
              "feature_id": "153-18-4", "cas": "153-18-4",
              'polarity': "NEG",
              'raw_file':
                  "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
          }) == "153-18-4_NEG_28994")
    check("S0 : feature_id_complet IDEMPOTENT (suffixe retiré)",
          B.feature_id_complet({
              "feature_id": "153-18-4_NEG_28994", "cas": "153-18-4",
              'polarity': "NEG",
              'raw_file':
                  "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
          }) == "153-18-4_NEG_28994")
    check("S0 : feature_id_complet sans n° d'analyse -> CAS_POL",
          B.feature_id_complet({
              "feature_id": "153-18-4", "cas": "153-18-4",
              'polarity': "NEG",
              'raw_file': "parabens_std_NEG_SEQ01.mzXML"
          }) == "153-18-4_NEG")
    check("S0 : feature_id_complet jamais mesurée -> None (garde "
          "l'original)",
          B.feature_id_complet({"feature_id": "153-18-4",
                                "cas": "153-18-4",
                                'polarity': "NEG"}) is None)
    check("S0 : id_molecule : cas valide -> cas ; suffixe retiré "
          "sinon",
          B.id_molecule({"feature_id": "153-18-4_NEG_28994",
                         "cas": "153-18-4"}) == "153-18-4"
          and B.id_molecule({"feature_id": "rutine_NEG_28994",
                             "cas": ""}) == "rutine")
    check("S0 : masse [M-H]- rutine ~ 609.1461",
          abs(MZ_MH - 609.1461) < 0.0002)
    check("S0 : masse [M+HCOO]- ~ 655.1511",
          abs(MZ_HCOO - 655.1511) < 0.0002)
    check("S0 : masse [M+Na]+ ~ 633.1426",
          abs(MZ_NA - 633.1426) < 0.0002)
    check("S0 : dans_fenetre : 9,3 min EXCLU de t_uv 10.058 ± 0.75",
          B.dans_fenetre(9.3, [(10.0583333 - 0.75, 10.0583333 + 0.75)])
          is False
          and B.dans_fenetre(10.0, [(10.0583333 - 0.75,
                                    10.0583333 + 0.75)]) is True)
    # --- fenêtre adduits : tolérance MS autour du pic UV
    check("S0 : FENETRE_ADDUITS_MIN = 0.1 min (adduits "
          "co-élus avec l'ion principal — 57e) + "
          "FENETRE_ANCRAGE_MIN = 0.5 (UV/MS2)",
          B.FENETRE_ADDUITS_MIN == 0.1
          and B.FENETRE_ANCRAGE_MIN == 0.5)
    check("S0 : UV_FENETRE_ECART_MIN = 0.5 (aligné sur adduits)",
          B.UV_FENETRE_ECART_MIN == 0.5)
    # --- chrom de référence AUTO : score SNR, gardes, λ demandées
    check("S0 : UV_CHROM_AUTO = True PAR DÉFAUT (captures de "
          "Stéphane « c'est toujours 280 nm la ref »)",
          B.UV_CHROM_AUTO is True)
    check("S0 : UV_CHROM_AUTO_PAS = 10 PAR DÉFAUT (une λ du cube "
          "sur 10)", B.UV_CHROM_AUTO_PAS == 10)
    g_uv = grille(0.0, 20.0, 0.05, 5.0)
    rampe = [(t, 0.0025 * t) for t in g_uv]
    check("S0 : _score_trace_uv : RAMPE (max au bord) -> None",
          B._score_trace_uv(rampe) is None)
    check("S0 : _score_trace_uv : < 10 points -> None",
          B._score_trace_uv([(float(i), 1.0) for i in range(5)])
          is None)
    pic = [(t, gauss(t, 5.0, 0.15, 0.5)) for t in g_uv]
    s = B._score_trace_uv(pic)
    check("S0 : _score_trace_uv : pic net -> SNR énorme (médiane et "
          "MAD ~ 0)", s is not None and s[0] > 1000.0
          and abs(s[1] - 5.0) < 0.01)
    lam, snr = B.choisir_lambda_reference({254: rampe, 360: pic})
    check("S0 : choisir_lambda_reference : rampe exclue -> 360",
          lam == 360 and snr > 1000.0)
    g_uv = grille(0.0, 20.0, 0.05, 9.5)
    boumbe = [(t, gauss(t, 1.4416667, 0.15, 1.5)) for t in g_uv]
    std = [(t, gauss(t, 9.5, 0.15, 1.0)) for t in g_uv]
    lam, _snr = B.choisir_lambda_reference({254: boumbe, 280: std})
    check("S0 : choisir_lambda_reference : boumbe 254 (SNR x1,5, non "
          "co-élue) ne DÉTRÔNE pas le 280 configuré", lam == 280)
    lam, _snr = B.choisir_lambda_reference(
        {300: [(t, gauss(t, 9.5, 0.15, 0.2)) for t in g_uv],
         350: [(t, gauss(t, 9.5, 0.15, 1.0)) for t in g_uv]})
    check("S0 : choisir_lambda_reference sans 280 dans les traces -> "
          "meilleur SNR (350)", lam == 350)
    cube = list(range(200, 802, 2))
    old_auto = B.UV_CHROM_AUTO
    old_pas = B.UV_CHROM_AUTO_PAS
    try:
        B.UV_CHROM_AUTO = True
        B.UV_CHROM_AUTO_PAS = 0
        res = B.lambdas_dad_demandees(cube)
        check("S0 : lambdas_dad_demandees AUTO : DAD_LAMBDAS + TOUTES "
              "les λ paires du cube bornées 210-600",
              res[:4] == [254, 280, 320, 360]
              and sorted(res) == list(range(210, 602, 2)))
        B.UV_CHROM_AUTO_PAS = 10
        res = B.lambdas_dad_demandees(cube)
        check("S0 : lambdas_dad_demandees AUTO PAS=10 : UNE trace sur "
              "10 du cube (210, 230, ..., 590)",
              res[:4] == [254, 280, 320, 360] and 210 in res
              and 230 in res and 590 in res and 212 not in res
              and 600 not in res)
    finally:
        B.UV_CHROM_AUTO = old_auto
        B.UV_CHROM_AUTO_PAS = old_pas
    check("S0 : lambdas_dad_demandees AUTO restauré -> 254/280/320/360",
          B.lambdas_dad_demandees() == [254, 280, 320, 360])
    # --- durée du travail (affichée en fin de run)
    check("S0 : formater_duree(4.16) -> « 4,2 s » (virgule française)",
          B.formater_duree(4.16) == "4,2 s")
    check("S0 : formater_duree(133.0) -> « 2 min 13 s »",
          B.formater_duree(133.0) == "2 min 13 s")
    check("S0 : formater_duree(3745.0) -> « 1 h 02 min 25 s »",
          B.formater_duree(3745.0) == "1 h 02 min 25 s")
    # --- recalibration auto : appariement / ajustement / application
    check("S0 : RECALIBRER = 'auto' par défaut (mesure + correction "
          "si dérive)", B.RECALIBRER == "auto")
    check("S0 : seuil 5 ppm / garde 5 clusters / appariement 50 ppm",
          B.RECALIBRER_SEUIL_PPM == 5.0
          and B.RECALIBRER_MIN_CLUSTERS == 5
          and B.RECALIBRER_TOL_PPM == 50.0)
    refs_neg = B.generer_masses_reference()["NEG"]
    paires = B.appairer_clusters(
        [(m * (1.0 + 20e-6), 500.0) for m in refs_neg[:8]], refs_neg)
    check("S0 : appairer_clusters : 8/8 appariés malgré +20 ppm "
          "(tolérance LARGE 50 ppm)", len(paires) == 8)
    a, b, n, rms = B.ajuster_correction_ppm(paires)
    check("S0 : ajuster_correction_ppm : dérive constante +20 ppm "
          "-> a ~ 20, b ~ 0, rms ~ 0",
          abs(a - 20.0) < 0.5 and abs(b) < 0.5 and n == 8 and rms < 0.5)
    # modèle mass-dépendant ppm = 5 + 100/m + un outlier à +200 ppm
    paires2 = [(m * (1.0 + (5.0 + 100.0 / m) * 1e-6), m)
               for m in refs_neg[:7]]
    m_out = refs_neg[9]
    paires2.append((m_out * (1.0 + 200e-6), m_out))
    a2, b2, n2, rms2 = B.ajuster_correction_ppm(paires2)
    check("S0 : ajustement ppm(m) = a + b/m avec rejet de l'outlier "
          "(a ~ 5, b ~ 100, 7 points gardés)",
          abs(a2 - 5.0) < 0.5 and abs(b2 - 100.0) < 2.0 and n2 == 7
          and rms2 < 0.5)
    check("S0 : ajuster_correction_ppm : < 5 clusters -> None (garde)",
          B.ajuster_correction_ppm(paires2[:4]) is None)
    mz_dec = 609.1461 * 1.00002
    scan_r = {"peaks": [(mz_dec, 100.0)], "precursor_mz": mz_dec}
    scan_r = B.appliquer_recalibration_scan(scan_r, a, b)
    check("S0 : appliquer_recalibration_scan : pics ET précurseur "
          "ramenés à la masse théorique",
          abs(scan_r["peaks"][0][0] - 609.1461) < 0.001
          and abs(scan_r["precursor_mz"] - 609.1461) < 0.001)
    # --- parse_nom_fichier : suffixe d'injection après le CAS
    #     (captures de Stéphane : « 22688-78-4-2_9ugmL_..._29051.d »)
    p = B.parse_nom_fichier(
        "22688-78-4-2_9ugmL_Eau-MeOH_NEG_5uL_GD4_1_29051.d")
    check("S0 : parse_nom_fichier : suffixe '-2' après le CAS "
          "IGNORÉ -> cas = 22688-78-4",
          p["cas"] == "22688-78-4" and p["suffixe_injection"] == "2"
          and p['polarity'] == "NEG" and p["analyse"] == "29051")
    p = B.parse_nom_fichier(
        "23284-18-6-10_10ugmL_EauMeOH_POS_8uL_GC1_1_28951.d")
    check("S0 : parse_nom_fichier : suffixe '-10' (plusieurs chiffres) "
          "IGNORÉ, POS gardé",
          p["cas"] == "23284-18-6" and p["suffixe_injection"] == "10"
          and p['polarity'] == "POS")
    p = B.parse_nom_fichier(
        "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML")
    check("S0 : parse_nom_fichier SANS suffixe : inchangé "
          "(cas seul, suffixe vide)",
          p["cas"] == "153-18-4" and p["suffixe_injection"] == ""
          and p["sequence"] == "SEQ01" and p["analyse"] == "28994")
    check("S0 : parse_nom_fichier : préfixe NON-CAS (parabens) -> "
          "pas de CAS",
          B.parse_nom_fichier("parabens_std_NEG_SEQ01.mzXML")["cas"]
          == "")
    # --- date d'acquisition : startTimeStamp mzXML, sinon mtime
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "x.mzXML")
        with open(p, "w", encoding="utf-8") as f:
            f.write('<mzXML><msRun startTimeStamp='
                    '"2026-10-24T10:15:32Z" scanCount="0">'
                    "</msRun></mzXML>")
        check("S0 : date_acquisition_mzxml : startTimeStamp -> "
              "2026-10-24 (YYYY-MM-DD)",
              B.date_acquisition_mzxml(p) == "2026-10-24")
        da, sr = B.date_acquisition_fichier(p)
        check("S0 : date_acquisition_fichier : mzXML avec "
              "startTimeStamp -> (2026-10-24, startTimeStamp mzXML)",
              da == "2026-10-24" and sr == "startTimeStamp mzXML")
        p2 = os.path.join(td, "y.mzXML")
        with open(p2, "w", encoding="utf-8") as f:
            f.write("<mzXML></mzXML>")
        da2, sr2 = B.date_acquisition_fichier(p2)
        check("S0 : date_acquisition_fichier : sans startTimeStamp "
              "-> date du fichier (mtime, YYYY-MM-DD)",
              sr2 == 'file date'
              and re.match(r"^\d{4}-\d{2}-\d{2}$", da2))
        check("S0 : date_acquisition_mzxml : sans date -> None",
              B.date_acquisition_mzxml(p2) is None)
    # --- méthode (hystar.method) : flux / colonne / gradient
    txt = ('<FlowRate Value="0.300"/> '
           "<ColumnName>Acquity UPLC BEH C18 150 x 2.1 mm 1.7 um"
           "</ColumnName> "
           '<Row Time="0.0" PctB="5.0"/> '
           '<Row Time="20.0" PctB="95.0"/>')
    check("S0 : extraire_flux_methode : FlowRate Value -> "
          "0.300 mL/min",
          B.extraire_flux_methode(txt) == "0.300 mL/min")
    check("S0 : extraire_colonne_methode : nom filtré sur la "
          "dimension OU une marque connue",
          B.extraire_colonne_methode(txt)
          == "Acquity UPLC BEH C18 150 x 2.1 mm 1.7 um")
    check("S0 : extraire_gradient_methode : lignes Time/PctB -> "
          "\"t min pct %B\" jointes par \", \"",
          B.extraire_gradient_methode(txt)
          == "0.0 min 5.0 %B, 20.0 min 95.0 %B")
    check("S0 : extraire_gradient_methode : moins de 2 lignes -> "
          "vide",
          B.extraire_gradient_methode('<Row Time="1.0" PctB="50.0"/>')
          == "")
    check('S0 : extraire_flux_methode : texte sans flow -> vide',
          B.extraire_flux_methode("<Pump></Pump>") == "")
    check("S0 : extraire_colonne_methode : nom sans dimension ni "
          "marque -> vide",
          B.extraire_colonne_methode(
              '<ColumnName>nimporte</ColumnName>') == "")
    # --- méthode : repli submethods.xml (nom de la méthode LC)
    check("S0 : extraire_nom_lc_submethods : VRAI submethods.xml -> "
          "nom de la méthode LC sans « .m »",
          B.extraire_nom_lc_submethods(CONTENU_SUBMETHODS)
          == "240219B_LCMS_Phenomenex_XBC18_BEEMED_150-21-17_40_ACN045")
    check("S0 : extraire_nom_lc_submethods : sans HyStar_LC -> vide",
          B.extraire_nom_lc_submethods(
              '<submethod program="DataAnalysis" revision="0">'
              "<name>x.m</name></submethod>") == "")
    check("S0 : extraire_nom_lc_submethods : sans <name> -> vide",
          B.extraire_nom_lc_submethods(
              '<submethod program="HyStar_LC" revision="0">'
              "<files/></submethod>") == "")
    check("S0 : extraire_nom_lc_submethods : texte vide -> vide",
          B.extraire_nom_lc_submethods("") == "")
    # --- méthode chromatographique (code de SÉRIE du nom LC ignoré)
    nom_lc_serie = ("240219B_LCMS_Phenomenex_XBC18_BEEMED_"
                    "150-21-17_40_ACN045")
    check("S0 : methode_chromato : code de SÉRIE en tête du nom "
          "LC IGNORÉ (« 240219B_LCMS_... » -> « LCMS_... »)",
          B.methode_chromato(nom_lc_serie)
          == "LCMS_Phenomenex_XBC18_BEEMED_150-21-17_40_ACN045")
    resume_methode = ('flow 0.300 mL/min ; column Acquity UPLC '
                      "BEH C18 150 x 2.1 mm 1.7 um ; gradient "
                      "0.0 min 5.0 %B, 20.0 min 95.0 %B, "
                      "23.0 min 95.0 %B, 24.0 min 5.0 %B")
    check("S0 : methode_chromato : résumé décodé "
          '« flow ; column ; gradient » INCHANGÉ',
          B.methode_chromato(resume_methode) == resume_methode)
    check("S0 : methode_chromato : nom SANS code de série "
          "numérique INCHANGÉ",
          B.methode_chromato("LCMS_Phenomenex_XBC18_BEEMED_150-21-17")
          == "LCMS_Phenomenex_XBC18_BEEMED_150-21-17")
    # --- registre factuel des méthodes LC (demande 27/10/2026)
    check("S0 : extraire_temperature_methode : ColumnTemperature "
          "Value -> « 40 °C »",
          B.extraire_temperature_methode(
              '<ColumnTemperature Value="40"/>') == "40 °C")
    check("S0 : extraire_temperature_methode : texte entre "
          "balises + décimale à virgule -> « 45.5 °C »",
          B.extraire_temperature_methode(
              "<ColumnTemperature>45,5</ColumnTemperature>")
          == "45.5 °C")
    check("S0 : extraire_temperature_methode : sans température "
          "-> vide",
          B.extraire_temperature_methode("<Pump></Pump>") == "")
    with tempfile.TemporaryDirectory() as td:
        ecrire_methode_hystar(
            td, contenu='<?xml version="1.0"?>'
                        "<HyStarMethod>\n<Pump>\n"
                        '  <FlowRate Value="0.300"/>\n'
                        '  <ColumnTemperature Value="40"/>\n'
                        "</Pump>\n</HyStarMethod>\n")
        (nom_m, temp_m, col_m, flow_m,
         man_m, grad_m, nomc_m) = B.fiche_methode(
            os.path.join(td, "x.mzXML"))
        check("S0 : fiche_methode : nom du dossier .m + température "
              "de colonne",
              nom_m == "29098.m" and temp_m == "40 °C")
        check("S0 : fiche_methode (31e) : FLUX extrait du .m, "
              "PAS de nom chromatographique dans cette méthode "
              "HyStar (7e élément vide)",
              nomc_m == "" and flow_m == "0.300 mL/min")
        check("S0 : fiche_methode (31e) : la COLONNE vient de la "
              "constante manuelle quand le .m ne la contient pas "
              "(défaut Acclaim du 31e) -> drapeau manuelle",
              col_m == "Acclaim C18 150 x 2.1 mm 2.2 um"
              and man_m is True)
        check("S0 : fiche_methode (15e) : gradient VIDE sur une "
              "méthode HyStar classique (pas de programme "
              "Chromeleon échappé)",
              grad_m == "")
        _man = (B.COLONNE_LC_MANUELLE, B.FLUX_LC_MANUEL,
                B.TEMPERATURE_LC_MANUELLE, B.GRADIENT_LC_MANUEL)
        # 31e : valeur DISTINCTE du nouveau défaut Acclaim pour
        # distinguer le secours MANUEL du défaut
        B.COLONNE_LC_MANUELLE = "Colonne MANUELLE test 100 x 2.1 mm"
        B.FLUX_LC_MANUEL = "0.300 mL/min"
        B.TEMPERATURE_LC_MANUELLE = "40 °C"
        try:
            (nom_m2, temp_m2, col_m2, flux_m2,
             man_m2, grad_m2, nomc_m2) = B.fiche_methode(
                os.path.join(td, "x.mzXML"))
        finally:
            (B.COLONNE_LC_MANUELLE, B.FLUX_LC_MANUEL,
             B.TEMPERATURE_LC_MANUELLE,
             B.GRADIENT_LC_MANUEL) = _man
        check("S0 : fiche_methode (14e) : secours MANUEL quand "
              "l'extraction échoue (colonne ici, VALEUR MANUELLE "
              "distincte du défaut 31e) + drapeau manuelle ; "
              "l'automatique garde la main (flux 0.300 extrait "
              "du .m)",
              col_m2 == "Colonne MANUELLE test 100 x 2.1 mm"
              and man_m2 is True
              and nomc_m2 == ""
              and flux_m2 == "0.300 mL/min")
        # --- 15e correctif : hystar.method Thermo/Chromeleon
        # (format RÉEL du 21811.m de Stéphane : TimeTable non
        # échappé + programme Chromeleon ÉCHAPPÉ dans l'attribut
        # Parameter de MethodData, avec le parasite
        # « ReadyToRun = 1 » que la lecture doit éliminer)
        with tempfile.TemporaryDirectory() as td15:
            _sep = "&#xD;&#xA;"
            _prog = (
                "ColumnOven.TempCtrl = \tOn" + _sep
                + "ColumnOven.Temperature.Nominal = \t45.0 [°C]"
                + _sep + "ActiveColumn = \tNo" + _sep
                + "ReadyToRun = \t1" + _sep
                + "Autozero \tFlow = \t0.500 [ml/min]"
                " \t%B = \t5.0 [%] \tCurve = \t5  "
                + "0.000\tWait\tUV.Ready and Pump.Ready" + _sep
                + "ReadyToRun = \t1" + _sep
                + "Autozero \tFlow = \t0.500 [ml/min]"
                " \t%B = \t5.0 [%] \tCurve = \t5  "
                "2.000\tFlow = \t0.500 [ml/min]"
                " \t%B = \t5.0 [%] \tCurve = \t5  "
                "15.000\tFlow = \t0.500 [ml/min]"
                " \t%B = \t60.0 [%] \tCurve = \t5  "
                "17.000\tFlow = \t0.500 [ml/min]"
                " \t%B = \t60.0 [%] \tCurve = \t5  "
                "17.100\tFlow = \t0.500 [ml/min]"
                " \t%B = \t100.0 [%] \tCurve = \t5  "
                "19.000\tFlow = \t0.500 [ml/min]"
                " \t%B = \t100.0 [%] \tCurve = \t5  "
                "19.010\tFlow = \t0.500 [ml/min]"
                " \t%B = \t5.0 [%] \tCurve = \t5  "
                "22.000\tFlow = \t0.500 [ml/min]"
                " \t%B = \t5.0 [%] \tCurve = \t5 \tEnd")
            _contenu15 = (
                '<?xml version="1.0" encoding="utf-8"?>\n'
                "<root>\n"
                '<MethodName>160608b_lcms_thermo_acclaim_c18_'
                '150-21-22uv</MethodName>\n'
                '  <TimeTable Function="FlowRate" Time="0.0"'
                ' Interval="0.1">\n'
                '    <TableValues Value="0.5"/>\n'
                "  </TimeTable>\n"
                '  <MethodData MethodName="MICROM" Parameter="'
                + _prog + '"/>\n'
                "</root>\n")
            ecrire_methode_hystar(td15, contenu=_contenu15)
            (nom_c, temp_c, col_c, flux_c,
             man_c, grad_c, nomc_c) = B.fiche_methode(
                os.path.join(td15, "x.mzXML"))
            check("S0 : fiche_methode (15e) : méthode Thermo/"
                  "Chromeleon échappée -> FOUR 45 °C lu "
                  "automatiquement",
                  nom_c == "29098.m" and temp_c == "45 °C")
            check("S0 : fiche_methode (15e) : flux du TimeTable "
                  "(0.5 mL/min)",
                  flux_c == "0.5 mL/min")
            check("S0 : fiche_methode (16e) : gradient "
                  "Chromeleon avec TOUS les points exacts (8, "
                  "comme le vrai 21811.m : plateau 60 %B à "
                  "17.000 et lavage 100 %B à 19.000 VISIBLES, "
                  "parasite ReadyToRun éliminé, %B répétés "
                  "conservés)",
                  grad_c == "0.000 min 5.0 %B, 2.000 min 5.0 "
                  "%B, 15.000 min 60.0 %B, 17.000 min 60.0 "
                  "%B, 17.100 min 100.0 %B, 19.000 min 100.0 "
                  "%B, 19.010 min 5.0 %B, 22.000 min 5.0 %B")
            check("S0 : fiche_methode (31e) : NOM chromatographique "
                  "décodé du <MethodName> + COLONNE DÉDUITE du nom "
                  "(Acclaim 150 x 2.1 mm 2.2 um) et RIEN de manuel "
                  "(le décodage du nom ne compte PAS comme paramètre "
                  "manuel)",
                  nomc_c == "160608b_lcms_thermo_acclaim_c18_"
                  "150-21-22uv"
                  and col_c == "Acclaim C18 150 x 2.1 mm 2.2 um"
                  and man_c is False)
        _mc = B.METHODS_CSV
        B.METHODS_CSV = os.path.join(td, "methods.csv")
        try:
            a1 = B.enregistrer_methode(td, "flow 0.300 mL/min",
                                       "ok", nom_m, temp_m,
                                       col_m, flow_m)
            a2 = B.enregistrer_methode(td, "flow 0.400 mL/min",
                                       "ok", nom_m, temp_m,
                                       col_m, "0.400 mL/min")
            a3 = B.enregistrer_methode(td, "flow 0.400 mL/min",
                                       "ok", nom_m, temp_m,
                                       col_m, "0.400 mL/min")
            lignes_mc = open(B.METHODS_CSV,
                             encoding="utf-8").read().splitlines()
        finally:
            B.METHODS_CSV = _mc
        check("S0 : enregistrer_methode (31e) : 1re fois SANS "
              "alerte ; MÊME nom .m avec flux DIFFÉRENT -> ALERTE "
              "« méthode écrasée » + cause [FLOW:] SANS UNITÉS",
              a1 == [] and len(a2) >= 1
              and "DIFFERENT parameters" in a2[0]
              and "OVERWRITTEN" in a2[0]
              and "29098.m" in a2[0]
              and "[FLOW: '0.300' -> '0.400']" in a2[0])
        check("S0 : enregistrer_methode : re-run de la MÊME "
              "méthode -> AUCUNE alerte, AUCUN écrit (registre "
              "IDEMPOTENT)",
              a3 == [] and len(lignes_mc) == 3)
        check("S0 : enregistrer_methode (54e) : registre = entête "
              "9 colonnes (method_code + solvents) + 2 lignes SANS "
              "dates, codes M1/M2 par famille, flux SANS unités, "
              "gradient UNE fois, four sans unité, solvants "
              "ajoutés",
              lignes_mc[0] == "data_folder;method_folder;"
              "chromatographic_method;method_code;column;flow;"
              "gradient;Oven temperature (°C);solvents;"
              "acquisition_date"
              and lignes_mc[1] == td + ";29098.m;"
              "flow 0.300 mL/min;M1;" + col_m
              + ";0.300;;40;Water / ACN;"
              and lignes_mc[2] == td + ";29098.m;"
              "flow 0.400 mL/min;M2;" + col_m
              + ";0.400;;40;Water / ACN;"
              and "24-10-2026" not in ";".join(lignes_mc))
    with tempfile.TemporaryDirectory() as td_mig:
        _mc = B.METHODS_CSV
        B.METHODS_CSV = os.path.join(td_mig, "methods.csv")
        try:
            with open(B.METHODS_CSV, "w", encoding="utf-8") as f:
                f.write("timestamp;data_folder;method_folder;"
                        "parameters;script_version\n")
                f.write("2026-10-27 11:53;Z:/datas/tests;29098.m;"
                        "flow 0.300 mL/min ; column Acquity UPLC "
                        "BEH C18 150 x 2.1 mm 1.7 um ; gradient "
                        "0.0 min 5.0 %B, 20.0 min 95.0 %B;"
                        "2026-10-27j\n")
            a_mig = B.enregistrer_methode(
                td_mig, "flow 0.400 mL/min", "ok", "29098.m",
                "45 °C", "Acquity UPLC BEH C18 150 x 2.1 mm 1.7 um",
                "0.400 mL/min")
            lignes_mig = open(B.METHODS_CSV,
                              encoding="utf-8").read().splitlines()
        finally:
            B.METHODS_CSV = _mc
        check("S0 : enregistrer_methode (54e) : ANCIEN format (5 "
              "colonnes, celui du run réel 11:53) MIGRÉ : entête "
              "9 colonnes réécrite, ancienne ligne conservée + "
              "code M1 attribué (chromato/colonne vides, flux et "
              "gradient DÉCODÉS du résumé, gradient UNE SEULE "
              "fois, timestamp et version ABANDONNÉS), nouvelle "
              "ligne complète avec code M2 et solvants",
              lignes_mig[0] == "data_folder;method_folder;"
              "chromatographic_method;method_code;column;flow;"
              "gradient;Oven temperature (°C);solvents;"
              "acquisition_date"
              and len(lignes_mig) == 3
              and lignes_mig[1].startswith(
                  "Z:/datas/tests;29098.m;;M1;;0.300;")
              and lignes_mig[1].endswith(
                  "0.0 min 5.0 %B, 20.0 min 95.0 %B;;"
                  "Water / ACN;")
              and lignes_mig[1].count(
                  "0.0 min 5.0 %B, 20.0 min 95.0 %B") == 1
              and "2026-10-27j" not in lignes_mig[1]
              and lignes_mig[2].startswith(
                  td_mig + ";29098.m;flow 0.400 mL/min;M2;")
              and "Acquity UPLC BEH C18 150 x 2.1 mm 1.7 um"
              in lignes_mig[2]
              and ";0.400;" in lignes_mig[2]
              and lignes_mig[2].endswith(";45;Water / ACN;"))
        check("S0 : enregistrer_methode (31e) : migration -> "
              "alerte méthode écrasée AVEC [FLOW: '0.300' -> "
              "'0.400'] (le flux est maintenant DÉCODÉ du "
              "résumé) SANS [COLUMN:] (l'ancienne ligne ne "
              "connaissait pas la colonne)",
              len(a_mig) == 1
              and "DIFFERENT parameters" in a_mig[0]
              and "OVERWRITTEN" in a_mig[0]
              and "[FLOW: '0.300' -> '0.400']" in a_mig[0]
              and "[COLUMN:" not in a_mig[0])
    # --- paramètres manuels + enrichissement (14e correctif)
    with tempfile.TemporaryDirectory() as td_g:
        _mc = B.METHODS_CSV
        B.METHODS_CSV = os.path.join(td_g, "methods.csv")
        try:
            NOM_31 = ("160608b_lcms_thermo_acclaim_c18_"
                      "150-21-22uv")
            a_g0 = B.enregistrer_methode(
                td_g, "160608b_lcms_thermo", "ok", "21814.m",
                "", "", "", "", NOM_31)
            a_g1 = B.enregistrer_methode(
                td_g, "160608b_lcms_thermo", "ok", "21814.m",
                "40 °C", "Acclaim C18 150 x 2.1 mm 2.2 um",
                "0.300 mL/min", "0-20 min 5-95 %B", NOM_31)
            a_g2 = B.enregistrer_methode(
                td_g, "160608b_lcms_thermo", "ok", "21814.m",
                "40 °C", "Acclaim C18 150 x 2.1 mm 2.2 um",
                "0.300 mL/min", "0-20 min 5-96 %B", NOM_31)
            lignes_g = open(B.METHODS_CSV,
                            encoding="utf-8").read().splitlines()
        finally:
            B.METHODS_CSV = _mc
        check("S0 : enregistrer_methode (54e) : le nom "
              "chromatographique est ENREGISTRÉ, une ligne "
              "ENRICHIE EN PLACE (le re-calls successifs ne "
              "créent PAS d'historique tant que rien ne change), "
              "le gradient UNE SEULE fois, les valeurs sans "
              "unités, code de famille persisté",
              len(lignes_g) == 3
              and lignes_g[1] == td_g + ";21814.m;" + NOM_31
              + ";M2;Acclaim C18 150 x 2.1 mm 2.2 um;0.300;"
              "0-20 min 5-95 %B;40;Water / ACN;"
              and lignes_g[1].count("0-20 min 5-95 %B") == 1
              and lignes_g[2].endswith(
                  "0-20 min 5-96 %B;40;Water / ACN;")
              and NOM_31 in lignes_g[2])
        check("S0 : enregistrer_methode (31e) : ENRICHISSEMENT "
              "(l'ancienne ligne ne connaissait ni colonne, ni "
              "flux, ni gradient) -> AUCUNE fausse alerte ; un "
              "VRAI changement de gradient -> cause [GRADIENT:] "
              "(méthode + dossier)",
              a_g0 == [] and a_g1 == []
              and len(a_g2) == 2
              and "[GRADIENT:" in a_g2[0]
              and "DIFFERENT parameters" in a_g2[0])
    # --- 31e correctif : nom chromatographique + colonne déduite
    #     du nom + valeurs sans unités ; migration du VRAI format
    #     6 colonnes daté (l'upload de Stéphane) ; 32e : qualité A
    #     mono-énergie
    check("S0 (31e) : colonne_depuis_nom : nom réel 21811.m -> "
          "Acclaim C18 150 x 2.1 mm 2.2 um (150-21-22 = 150 mm, "
          "2.1 mm, 2.2 um)",
          B.colonne_depuis_nom(
              "160608b_lcms_thermo_acclaim_c18_150-21-22uv")
          == "Acclaim C18 150 x 2.1 mm 2.2 um")
    check("S0 (31e) : colonne_depuis_nom : nom SANS dimensions -> "
          "vide",
          B.colonne_depuis_nom("toto_lcms_test_x") == "")
    check("S0 (31e) : colonne_depuis_nom : vide -> vide",
          B.colonne_depuis_nom("") == "")
    check("S0 (31e) : extraire_nom_chromato : <MethodName> du "
          "programme Chromeleon décodé",
          B.extraire_nom_chromato(
              "<MethodName>160608b_lcms_thermo_acclaim_c18_150-"
              "21-22uv</MethodName>")
          == "160608b_lcms_thermo_acclaim_c18_150-21-22uv")
    check("S0 (31e) : extraire_nom_chromato : texte sans nom -> "
          "vide (garde anti-faux-positifs)",
          B.extraire_nom_chromato(
              '<Pump><FlowRate Value="0.5"/></Pump>') == "")
    check("S0 (31e) : valeur_sans_unite : « 0.300 mL/min » -> "
          "« 0.300 », « 45 °C » -> « 45 », valeur nue inchangée",
          B.valeur_sans_unite("0.300 mL/min") == "0.300"
          and B.valeur_sans_unite("45 °C") == "45"
          and B.valeur_sans_unite("0.5") == "0.5")
    with tempfile.TemporaryDirectory() as td_r:
        _mc = B.METHODS_CSV
        B.METHODS_CSV = os.path.join(td_r, "methods.csv")
        NOM_REEL = "160608b_lcms_thermo_acclaim_c18_150-21-22uv"
        GRAD_REEL = ("0.000 min 5.0 %B, 2.000 min 5.0 %B, "
                     "15.000 min 60.0 %B, 17.000 min 60.0 %B, "
                     "17.100 min 100.0 %B, 19.000 min 100.0 %B, "
                     "19.010 min 5.0 %B, 22.000 min 5.0 %B")
        GRAD_ANCIEN = ("0.000 min 5.0 %B, 15.000 min 60.0 %B, "
                       "17.100 min 100.0 %B, 19.010 min 5.0 %B")
        try:
            with open(B.METHODS_CSV, "w", encoding="utf-8") as f:
                f.write("acquisition_date;data_folder;"
                        "method_folder;column;flow;parameters\n")
                for _d in ("16-01-2018", "16-01-2018"):
                    f.write("%s;Z:/Datas/IMBE/Tests;21811.m;;"
                            "0.5 mL/min;flow 0.5 mL/min ; "
                            "gradient %s ; gradient %s ; column "
                            "temp 45 °C\n"
                            % (_d, GRAD_ANCIEN, GRAD_ANCIEN))
            a_r1 = B.enregistrer_methode(
                "Z:/Datas/IMBE/Tests", GRAD_REEL, "ok",
                "21811.m", "45 °C",
                "Acclaim C18 150 x 2.1 mm 2.2 um",
                "0.5 mL/min", GRAD_REEL, NOM_REEL)
            lignes_r = open(B.METHODS_CSV,
                            encoding="utf-8").read().splitlines()
            a_r2 = B.enregistrer_methode(
                "Z:/Datas/IMBE/Tests", GRAD_REEL, "ok",
                "21811.m", "45 °C",
                "Acclaim C18 150 x 2.1 mm 2.2 um",
                "0.5 mL/min", GRAD_REEL, NOM_REEL)
            lignes_r2 = open(B.METHODS_CSV,
                             encoding="utf-8").read().splitlines()
        finally:
            B.METHODS_CSV = _mc
        check("S0 (54e) : VRAI format 6 colonnes (l'upload de "
              "Stéphane) MIGRÉ : 2 lignes datées IDENTIQUES "
              "fusionnées en UNE, dates supprimées, code M1 "
              "attribué, gradient UNE SEULE fois, flux sans unité",
              len(lignes_r) == 3
              and lignes_r[1].startswith(
                  "Z:/Datas/IMBE/Tests;21811.m;;M1;;0.5;")
              and lignes_r[1].endswith(GRAD_ANCIEN
                                       + ";45;Water / ACN;")
              and lignes_r[1].count(GRAD_ANCIEN) == 1
              and "16-01-2018" not in lignes_r[1])
        check("S0 (54e) : nouvelle ligne avec nom "
              "chromatographique + code M2 + colonne déduite + "
              "gradient réel 8 points + four 45 + solvants",
              lignes_r[2] == "Z:/Datas/IMBE/Tests;21811.m;"
              + NOM_REEL + ";M2;Acclaim C18 150 x 2.1 mm "
              "2.2 um;0.5;" + GRAD_REEL
              + ";45;Water / ACN;")
        check("S0 (31e) : le gradient 4 points ANCIEN (parsing "
              "lossy) vs le gradient 8 points RÉEL -> alerte "
              "[GRADIENT:] méthode ÉCRASÉE + alerte dossier "
              "(les 2)",
              len(a_r1) == 2
              and all("[GRADIENT:" in x for x in a_r1)
              and "DIFFERENT parameters" in a_r1[0]
              and "OVERWRITTEN" in a_r1[0])
        check("S0 (31e) : re-run -> IDEMPOTENT (registre "
              "inchangé, AUCUNE alerte)",
              a_r2 == [] and lignes_r2 == lignes_r)
    # --- 32e correctif : qualité A des spectres MONO-ÉNERGIE
    def _ligne_q31(qual, energies, frags, notes=""):
        return {B.COL["cas"]: "123-45-6",
                B.COL["name"]: "x", B.COL["polarity"]: "NEG",
                B.COL["adduct"]: "[M-H]-",
                B.COL["ms2_energies"]: energies,
                B.COL["nb_frags"]: str(frags),
                B.COL["top_frags"]: "100.1;200.2" if frags else "",
                B.COL["quality"]: qual, B.COL["notes"]: notes}
    _q31 = [_ligne_q31("B", "10.0", 6), _ligne_q31("B", "20.0", 7),
            _ligne_q31("B", "40.0", 5)]
    check("S0 (32e) : ameliorer_qualite_energies : 3 analyses "
          "mono-énergie d'ÉNERGIES DIFFÉRENTES du même composé+"
          "adduit -> A avec la note « merged 3 collision "
          "energies over 3 analyses »",
          B.ameliorer_qualite_energies(_q31) == 3
          and all(r[B.COL["quality"]] == "A" for r in _q31)
          and "quality A (merged 3 collision energies over 3 "
          "analyses)" in _q31[0][B.COL["notes"]])
    check("S0 (32e) : 2 énergies seulement -> reste B ; C reste "
          "C ; B sans fragments reste B ; idempotent",
          B.ameliorer_qualite_energies(
              [_ligne_q31("B", "10.0", 6),
               _ligne_q31("B", "20.0", 7)]) == 0
          and B.ameliorer_qualite_energies(
              [_ligne_q31("C", "10.0", 0),
               _ligne_q31("C", "20.0", 0),
               _ligne_q31("C", "40.0", 0)]) == 0
          and B.ameliorer_qualite_energies(
              [_ligne_q31("B", "10.0", 0),
               _ligne_q31("B", "20.0", 0),
               _ligne_q31("B", "40.0", 0)]) == 0
          and B.ameliorer_qualite_energies(_q31) == 0)
    # --- dates d'acquisition (13e correctif) : le registre est
    #     LIÉ à la date d'ACQUISITION des fichiers (pas au run)
    with tempfile.TemporaryDirectory() as td_d:
        fa = os.path.join(td_d, "a.mzXML")
        fb = os.path.join(td_d, "b.mzXML")
        fc = os.path.join(td_d, "c.mzXML")
        ecrire_mzxml(fa, [], date="2026-10-24")
        ecrire_mzxml(fb, [], date="2017-12-13")
        ecrire_mzxml(fc, [], date="2026-10-24")
        check("S0 : dates_acquisition_fichiers (13e) : dates "
              "distinctes TRIÉES au format jour-mois-année",
              B.dates_acquisition_fichiers([fa, fb])
              == "13-12-2017 + 24-10-2026")
        check("S0 : dates_acquisition_fichiers (13e) : dates "
              "DÉDOUBLÉES",
              B.dates_acquisition_fichiers([fa, fc, fb])
              == "13-12-2017 + 24-10-2026")
        check("S0 : dates_acquisition_fichiers (13e) : une seule "
              "date -> sans « + »",
              B.dates_acquisition_fichiers([fa])
              == "24-10-2026")
        check("S0 : dates_acquisition_fichiers (13e) : liste "
              "vide -> chaîne vide",
              B.dates_acquisition_fichiers([]) == "")
    # --- sources web de SECOURS (12e + 33e correctifs) : ChEBI + LIPID MAPS + Wikidata
    _req_web = B.requete_url

    def _req_chebi(url, binaire=False, source="PubChem",
                   tentatives=2):
        if "ES_VIDE" in url:
            return '{"results": [], "total": 0}'
        if "ES_CASSE" in url:
            return None
        return json.dumps({"results": [{"_source": {
            "chebi_accession": "CHEBI:16243",
            "name": "quercetin", "ascii_name": "quercetin",
            "stars": 3, "formula": "C15H10O7",
            "monoisotopicmass": 302.04265, "mass": 302.238,
            "inchikey": "REFJWTPEDVJJIY-UHFFFAOYSA-N",
            "smiles": "O=c1c(O)"}}], "total": 1})
    B.requete_url = _req_chebi
    try:
        p_chebi = B.proprietes_chebi("117-39-5")
        p_es_vide = B.proprietes_chebi("ES_VIDE")
        p_es_casse = B.proprietes_chebi("ES_CASSE")
    finally:
        B.requete_url = _req_web
    check("S0 : proprietes_chebi : format RÉEL es_search (testé en "
          "vrai le 27/10) -> quercetin, masse MONO-isotopique "
          "(302.04265, pas la moyenne 302.238), source nommée",
          p_chebi["formula"] == "C15H10O7"
          and p_chebi["mass"] == 302.04265
          and p_chebi["inchikey"]
          == "REFJWTPEDVJJIY-UHFFFAOYSA-N"
          and p_chebi["name"] == "quercetin"
          and p_chebi["cid"] is None
          and p_chebi["source"] == "ChEBI (CHEBI:16243)")
    check("S0 : proprietes_chebi : rien trouvé -> {} ; injoignable "
          "-> None (distinct de « pas trouvé »)",
          p_es_vide == {} and p_es_casse is None)

    def _req_lm(url, binaire=False, source="PubChem",
                tentatives=2):
        if "LM_OBJET" in url:
            return json.dumps({"lm_id": "LMGP01010005",
                               "name": "PC(16:0/18:1)",
                               "formula": "C44H80NO8P",
                               "exact_mass": "759.5778",
                               "inchi_key":
                                   "LIPIDTEST-KEY-000000"})
        if "LM_TABLEAU" in url:
            return json.dumps([{"lm_id": "LMFA01010001",
                                "name": "lipide 2",
                                "formula": "C18H34O2",
                                "exact_mass": 256.2402}])
        if "LM_CASSE" in url:
            return None
        return "[]"
    B.requete_url = _req_lm
    try:
        p_lm1 = B.proprietes_lipidmaps("LM_OBJET")
        p_lm2 = B.proprietes_lipidmaps("LM_TABLEAU")
        p_lm3 = B.proprietes_lipidmaps("LM_CASSE")
        p_lm4 = B.proprietes_lipidmaps("autre")
    finally:
        B.requete_url = _req_web
    check("S0 : proprietes_lipidmaps : réponse OBJET (1 résultat), "
          "clés exact_mass/inchi_key TOLÉRANTES, masse en chaîne "
          "-> float, source nommée",
          p_lm1["name"] == "PC(16:0/18:1)"
          and p_lm1["formula"] == "C44H80NO8P"
          and p_lm1["mass"] == 759.5778
          and p_lm1["inchikey"] == "LIPIDTEST-KEY-000000"
          and p_lm1["source"] == "LIPID MAPS (LMGP01010005)")
    check("S0 : proprietes_lipidmaps : réponse TABLEAU ; rien -> "
          "{} ; injoignable -> None",
          p_lm2["name"] == "lipide 2"
          and p_lm2["mass"] == 256.2402
          and p_lm3 is None and p_lm4 == {})

    # --- Wikidata (33e correctif) : parser SPARQL bindings
    def _req_wd(url, binaire=False, source="PubChem",
                tentatives=2):
        if "WD_VIDE" in url:
            return '{"results": {"bindings": []}}'
        if "WD_CASSE" in url:
            return None
        return json.dumps({"results": {"bindings": [{
            "item": {"value":
                "http://www.wikidata.org/entity/Q22775"},
            "itemLabel": {"value": "quercetin"},
            "formula": {"value": "C15H10O7"},
            "inchikey": {"value": "REFJWTPEDVJJIY-UHFFFAOYSA-N"},
            "smiles": {"value": "O=c1c(O)"},
            "mass": {"value": "+302.04265"}}]}})
    B.requete_url = _req_wd
    try:
        p_wd1 = B.proprietes_wikidata("117-39-5")
        p_wd2 = B.proprietes_wikidata("WD_VIDE")
        p_wd3 = B.proprietes_wikidata("WD_CASSE")
    finally:
        B.requete_url = _req_web
    check("S0 : proprietes_wikidata : format RÉEL SPARQL bindings "
          "-> dict source « Wikidata (Q22775) », masse float "
          "(signe + toléré), nom via itemLabel, cid None",
          p_wd1["formula"] == "C15H10O7"
          and p_wd1["mass"] == 302.04265
          and p_wd1["inchikey"] == "REFJWTPEDVJJIY-UHFFFAOYSA-N"
          and p_wd1["smiles"] == "O=c1c(O)"
          and p_wd1["name"] == "quercetin"
          and p_wd1["cid"] is None
          and p_wd1["iupac"] == ""
          and p_wd1["source"] == "Wikidata (Q22775)")
    check("S0 : proprietes_wikidata : rien trouvé -> {} ; "
          "injoignable -> None",
          p_wd2 == {} and p_wd3 is None)

    with tempfile.TemporaryDirectory() as td_nf:
        _mc_nf = B.CACHE_PUBCHEM

        def _req_vide(url, binaire=False, source="PubChem",
                      tentatives=2):
            return b"" if binaire else ""
        B.CACHE_PUBCHEM = os.path.join(td_nf, "cache.json")
        B.requete_url = _req_vide
        try:
            row_nf = ligne_master(cas="999-99-9", nom="",
                                  masse="")
            _, n_nf = B.completer_master_pubchem([row_nf], [])
        finally:
            B.requete_url = _req_web
            B.CACHE_PUBCHEM = _mc_nf
        check("S0 : complétion : composé introuvable PARTOUT -> "
              "note master « not found on PubChem/ChEBI/LIPID "
              "MAPS/Wikidata » + AUCUNE complétion",
              n_nf == 0
              and "not found on PubChem/ChEBI/LIPID "
              "MAPS/Wikidata"
              in (row_nf.get("notes") or ""))
    # --- méthode : 1 méthode par DOSSIER, héritage sauf fichiers 'test'
    check("S0 : est_fichier_test : 'test' dans le nom (casse ignorée)",
          B.est_fichier_test("d/x_TEST01_1_28998.mzXML")
          and B.est_fichier_test("d/test_153-18-4.mzXML")
          and not B.est_fichier_test("d/x_SEQ01_1_28998.mzXML"))
    # --- RT groupé par méthode chromatographique
    def _ligne_tr(cas, pol, ana, tr, methode):
        return {"feature_id": "%s_%s_%s" % (cas, pol, ana),
                "cas": cas, 'polarity': pol,
                'adduct': "[M-H]-",
                'measured_mz': "301.0354",
                'exact_mass': "302.0427",
                'RT_min': tr, 'method': methode}
    t2018 = _ligne_tr("117-39-5", "NEG", "22570", "16.00",
                      "160608b_lcms_thermo_acclaim")
    t2026a = _ligne_tr("117-39-5", "NEG", "29054", "10.00",
                        "240219B_LCMS_Phenomenex")
    t2026b = _ligne_tr("117-39-5", "POS", "29060", "10.50",
                        "240220A_LCMS_Phenomenex")
    syn = B.ecrire_synthese([t2018, t2026a, t2026b])[0]
    check("S0 : ecrire_synthese : RT GROUPÉ PAR MÉTHODE — "
          "le RT 16.00 (méthode 2018 minoritaire) NE se "
          "mélange PAS aux RT 2026",
          syn['RT_mean'] == "10.25"
          and syn['RT_variation'] == "0.50"
          and syn['RT_n_analyses'] == "2")
    tvide1 = _ligne_tr("153-18-4", "NEG", "29070", "10.00",
                       "")
    tvide2 = _ligne_tr("153-18-4", "POS", "29071", "12.00",
                       "")
    tmeth = _ligne_tr("153-18-4", "NEG", "29072", "15.00",
                      "240219B_LCMS_Phenomenex")
    syn2 = B.ecrire_synthese([tvide1, tvide2, tmeth])[0]
    check("S0 : ecrire_synthese : méthode VIDE = groupe à "
          "part entière (majoritaire ici : 2 lignes sans "
          "méthode -> moyenne 11.00, la méthode connue "
          "n'entre pas dans la moyenne)",
          syn2['RT_mean'] == "11.00"
          and syn2['RT_variation'] == "2.00"
          and syn2['RT_n_analyses'] == "2")
    syn3 = B.ecrire_synthese([t2018, t2026a])[0]
    check("S0 : ecrire_synthese : égalité de groupes -> "
          "PREMIER groupe vu (ici la 2018 traitée en "
          "premier) ; une méthode seule -> toutes ses "
          "lignes",
          syn3['RT_mean'] == "16.00"
          and syn3['RT_n_analyses'] == "1")
    # --- déduplication : 1 ligne par (composé, polarité,
    #     adduit, ANALYSE)
    d1 = {"feature_id": "153-18-4_NEG", "cas": "153-18-4",
          'polarity': "NEG",
          'adduct': "[M-H]-;[M+HCOO]-", 'raw_file': "",
          'measured_mz': "", 'exact_mass': "610.1534"}
    d2 = dict(d1)
    d3 = dict(d1, **{'raw_file':
        "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_GE4_1_22570.mzXML",
        'measured_mz': "609.1461"})
    d4 = dict(d3, **{'raw_file':
        "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_GE4_1_22571.mzXML"})
    d5 = dict(d3, **{'polarity': "POS", 'adduct': "[M+H]+"})
    check("S0 : cle_dedup : clé = (composé, polarité, "
          "adduit MESURÉ, analyse du fichier brut)",
          B.cle_dedup(d3) == ("153-18-4", "NEG", "[M-H]-",
                              "22570")
          and B.cle_dedup(d1) == ("153-18-4", "NEG",
                                 "[M-H]-;[M+HCOO]-", ""))
    check("S0 : dedupliquer_lignes : lignes-seed IDENTIQUES "
          "dédupliquées (2 -> 1)",
          len(B.dedupliquer_lignes([d1, d2])) == 1)
    check("S0 : dedupliquer_lignes : analyses DIFFÉRENTES "
          "gardées (22570 vs 22571)",
          len(B.dedupliquer_lignes([d3, d4])) == 2)
    check("S0 : dedupliquer_lignes : duplication ×2 du "
          "dossier de test 2018 corrigée (2 lignes-seed "
          "-> 1 ligne par analyse ; polarités/adduits "
          "distincts gardés)",
          len(B.dedupliquer_lignes([d1, d2, d3, d4, d5]))
          == 4)
    # --- historique + sauvegarde de reprise
    check("S0 : VERSION_SCRIPT datée (AAAA-MM-JJ + suffixe lettre"
          " optionnel pour distinguer les releases du même jour)",
          re.match(r"^\d{4}-\d{2}-\d{2}[a-z]{0,3}$",
                   B.VERSION_SCRIPT) is not None)
    check("S0 : RAPPORT_MD ancré AU DOSSIER DU SCRIPT (chemin "
          "absolu — cas réel 06:44 : nom relatif écrit dans le "
          "dossier de travail non inscriptible -> Errno 13)",
          os.path.isabs(B.RAPPORT_MD)
          and os.path.dirname(B.RAPPORT_MD)
              == os.path.dirname(os.path.abspath(B.__file__))
          and os.path.basename(B.RAPPORT_MD)
              == "standards_bank_report.md")
    check("S0 : nom_version = horodatage + dossier assaini "
          "(caractères non [A-Za-z0-9._-] -> _)",
          re.match(r"^\d{8}_\d{6}_dossier_test$",
                   B.nom_version("dossier test")) is not None)
    _av = (B.DOSSIER_HISTORIQUE, B.HISTORIQUE_INDEX,
           B.HISTORIQUE_MAX_VERSIONS, B.MGF_SORTIE)
    with tempfile.TemporaryDirectory() as td:
        try:
            B.DOSSIER_HISTORIQUE = os.path.join(td, "hist")
            B.HISTORIQUE_INDEX = os.path.join(td, "hist",
                                              'history.csv')
            B.HISTORIQUE_MAX_VERSIONS = 3
            for i in (1, 2, 3, 4, 5):
                os.makedirs(os.path.join(
                    B.DOSSIER_HISTORIQUE,
                    "2026010%d_12000%d_vieux" % (i, i)))
            check("S0 : purger_historique garde les N dernières "
                  "versions (HISTORIQUE_MAX_VERSIONS = 3, 5 -> 3)",
                  B.purger_historique() == 2
                  and sorted(os.listdir(B.DOSSIER_HISTORIQUE))
                  == ["20260103_120003_vieux",
                      "20260104_120004_vieux",
                      "20260105_120005_vieux"])
            os.makedirs(os.path.join(td, "data"))
            B.MGF_SORTIE = os.path.join(td, "data", 'standards_bank_ms.mgf')
            open(B.MGF_SORTIE, "w").write("ANCIEN")
            ver1, n_av = B.sauver_historique(td, "backup", 'start')
            open(B.MGF_SORTIE, "w").write("NOUVEAU")
            ver2, n_so = B.sauver_historique(td, "final", "OK", 5)
            _v = os.path.join(B.DOSSIER_HISTORIQUE, ver1)
            check("S0 : sauver_historique : backup + final dans la "
                  "MÊME version datée, « avant » figé, « outputs » "
                  "à jour",
                  ver1 != "" and ver1 == ver2 and n_av == 1
                  and n_so == 1
                  and re.match(r"^\d{8}_\d{6}_", ver1)
                  and open(os.path.join(_v, 'before',
                                        'standards_bank_ms.mgf')).read()
                  == "ANCIEN"
                  and open(os.path.join(_v, "outputs",
                                        'standards_bank_ms.mgf')).read()
                  == "NOUVEAU")
            lignes = open(B.HISTORIQUE_INDEX).read().splitlines()
            cols = lignes[2].split(";")
            check("S0 : historique.csv : en-tête + ligne début + "
                  "ligne OK (statut, version_script, version)",
                  lignes[0] == 'timestamp;folder;script_version;status;standards;files;version'
                  and len(lignes) == 3
                  and lignes[1].split(";")[3] == 'start'
                  and cols[2] == B.VERSION_SCRIPT
                  and cols[3] == "OK" and cols[4] == "5"
                  and cols[6] == ver1)
        finally:
            (B.DOSSIER_HISTORIQUE, B.HISTORIQUE_INDEX,
             B.HISTORIQUE_MAX_VERSIONS, B.MGF_SORTIE) = _av
    with tempfile.TemporaryDirectory() as td:
        fpx = os.path.join(td, "x_NEG_SEQ01_1_28994.mzXML")
        open(fpx, "w", encoding="utf-8").close()
        ecrire_methode_hystar(td)
        check("S0 : trouver_dossier_methode : dossier .m UNIQUE a la "
              "racine -> trouvé (héritage dossier)",
              B.trouver_dossier_methode(fpx) is not None)
        check("S0 : dossier_unique=False (fichier 'test') -> PAS de "
              "repli racine (méthode du dossier non héritée)",
              B.trouver_dossier_methode(fpx, False) is None)

    # --- 35e correctif : POLLUTION VISUELLE DES BARRES ---
    # (capture de Stéphane du run réel des étalons RI parabènes :
    # lignes de progression plus longues que la console -> wrap ->
    # chaque rafraîchissement laissait une ligne parasite)
    check("S0 : 35e — couper_ligne : ligne courte INCHANGÉE",
          B.couper_ligne("RUN 1/2: court.d") == "RUN 1/2: court.d")
    ligne_lg = ('RI STANDARDS 1/8: Parabens_NEG_0.2uL_GE7_1_29042.d'
                ' — reading spectra [######################]  87 %')
    w35 = B.largeur_console()
    c35 = B.couper_ligne(ligne_lg)
    check("S0 : 35e — couper_ligne : coupée au MILIEU (début fichier "
          "+ fin barre conservés), largeur console respectée",
          len(c35) <= w35 and "..." in c35
          and c35.startswith("RI STANDARDS 1/8:")
          and c35.endswith(" 87 %"))
    buf35 = io.StringIO()
    _old_c35, _old_l35 = B._CONSOLE, B._DERNIERE_LIGNE
    try:
        B._CONSOLE = buf35
        B._DERNIERE_LIGNE = ""
        B.progression(ligne_lg)
    finally:
        B._CONSOLE = _old_c35
        B._DERNIERE_LIGNE = _old_l35
    check("S0 : 35e — progression : la ligne écrite ne dépasse "
          "JAMAIS la largeur de la console (plus de wrap = plus de "
          "résidus à chaque rafraîchissement)",
          all(len(seg) <= B.largeur_console()
              for seg in buf35.getvalue().split("\r")[1:]))
    check("S0 : 35e — RAFAICHISSEMENTS_FICHIER = 10 (~10 "
          "rafraîchissements par fichier au lieu de ~40)",
          B.RAFAICHISSEMENTS_FICHIER == 10)
    td35 = tempfile.mkdtemp(prefix="s0_35_")
    fx35 = os.path.join(td35, "153-18-4_10ugmL_Eau-MeOH_NEG_10uL"
                        "_SEQ01_1_28994.mzXML")
    ecrire_mzxml(fx35, [{"num": i + 1, "ms_level": 1,
                         "polarity": "-", "rt_min": 0.05 * i,
                         "peaks": [(609.146, 100.0)]}
                        for i in range(45)])
    appels35 = []
    list(B.iterer_scans(fx35, avancement=lambda i, tot:
                       appels35.append((i, tot))))
    check("S0 : 35e — 45 scans -> 12 rafraîchissements (11 pas de "
          "4 scans + l'appel final à 100 %, total transmis à "
          "chaque appel)",
          len(appels35) == 12 and appels35[-1] == (45, 45)
          and all(t == 45 for _i, t in appels35))
    check("S0 : 35e — barre_adaptee : la barre RÉTRÉCIT pour que "
          "la ligne durable tienne dans la console (texte moyen)",
          len(B.barre_adaptee(5, 10, "x" * 55) + " " + "x" * 55)
          <= B.largeur_console()
          and len(B.barre_adaptee(5, 10, "x" * 55))
          < len(B.barre(5, 10)))
    check("S0 : 35e — barre_adaptee : texte court -> barre PLEINE "
          "(22) ; nom très long -> barre 6 minimum, jamais coupé",
          len(B.barre_adaptee(1, 2, "RUN 1/2: court.d")) == 30
          and len(B.barre_adaptee(1, 2, "x" * 70)) == 14)
    # --- 38e correctif : étalons RI lus en MS1 SEULE (composés
    # connus — les spectres MS2 des fichiers paraben ne servent
    # à RIEN pour les ancres RT et ne sont pas décodés)
    td38 = tempfile.mkdtemp(prefix="s0_38_")
    fx38 = os.path.join(td38, "parabens_std_NEG_S01.mzXML")
    mz38 = B.masse_theorique(180.07864, "[M-H]-")
    sc38 = scans_ms1(grille(0.0, 5.0, 0.1, 0.0),
                     [(mz38, 3.0, 4000.0)], pol="-")
    sc38 += scans_ms2(3.0, "%.6f" % mz38, (10.0, 20.0),
                      pol="-", num0=100)
    ecrire_mzxml(fx38, sc38)
    n_ms1_38 = sum(1 for s in sc38 if s["ms_level"] == 1)
    lus38 = list(B.iterer_scans(fx38, ms1_seul=True))
    check("S0 : 38e — iterer_scans ms1_seul=True : SEULEMENT les "
          "scans MS1 sont lus (les spectres MS2 non décodés)",
          all(s["ms_level"] == 1 for s in lus38)
          and len(lus38) == n_ms1_38 == 51)
    lus38b = list(B.iterer_scans(fx38))
    check("S0 : 38e — ms1_seul défaut False : MS1 + MS2 lus "
          "(fichiers standards de la boucle INCHANGÉS)",
          len(lus38b) == len(sc38)
          and sum(1 for s in lus38b if s["ms_level"] == 2) == 2)
    c38 = [{"cle": "propyl_paraben|[M-H]-",
            "feature_id": "propyl_paraben",
            "name": "propyl_paraben", "inchikey": "", "smiles": "",
            "adduct": "[M-H]-", "polarity": "NEG",
            "masse_m": 180.07864, "mz_theo": mz38,
            "row": {}}]
    r38, _, _ = B.analyser_source(fx38, c38, ms1_seul=True)
    check("S0 : 38e — analyser_source ms1_seul=True : l'ancre RT "
          "mesurée (3.00 min) SANS lire les MS2, aucune liste "
          "ms2 collectée",
          r38["propyl_paraben|[M-H]-"]["tr_min"] == 3.0
          and r38["propyl_paraben|[M-H]-"]["ms2"] == [])

    # --- 39e correctif : copie locale temporaire des .d réseau
    # avant la lecture MS (WiFi/serveur : chaque petit accès
    # aléatoire Baf2Sql paie un aller-retour réseau)
    td39 = tempfile.mkdtemp(prefix="s0_39_")
    dd39 = os.path.join(td39, "Rutin_153-18-4_NEG_28994.d")
    os.makedirs(os.path.join(dd39, "sub"))
    open(os.path.join(dd39, "analysis.baf"), "wb").write(b"BAF" * 10)
    open(os.path.join(dd39, "sub", "x.baf"), "wb").write(b"y" * 5)
    check("S0 : 39e — COPIE_LOCALE_D 'auto' (défaut) : PAS de copie "
          "quand le .d est sur le même disque que %TEMP% (dossier "
          "local, comportement inchangé)",
          B.COPIE_LOCALE_D == "auto"
          and not B._copie_locale_decide(dd39))
    import ntpath
    vrai_splitdrive39 = B.os.path.splitdrive
    vrai_abspath39 = B.os.path.abspath
    B.os.path.splitdrive = ntpath.splitdrive
    B.os.path.abspath = lambda p: p   # chemins déjà absolus (comme
    # sous Windows : abspath n'y change rien, il ne doit pas
    # préfixer le chemin « C:\... » du tmp simulé)
    try:
        check("S0 : 39e — 'auto' : copie DÉCIDÉE quand %TEMP% est "
              "sur un AUTRE lecteur que le .d (serveur Z: vs C: — "
              "logique Windows simulée via ntpath)",
              B._copie_locale_decide(
                  dd39,
                  tmp="C:\\Users\\sgreff\\AppData\\Local\\Temp"))
    finally:
        B.os.path.splitdrive = vrai_splitdrive39
        B.os.path.abspath = vrai_abspath39
    sauve39 = B.COPIE_LOCALE_D
    B.COPIE_LOCALE_D = "jamais"
    check("S0 : 39e — 'jamais' : PAS de copie (lecture directe, "
          "comportement antérieur)",
          not B._copie_locale_decide(dd39))
    check("S0 : 39e — 'jamais' décidé SANS regarder les lecteurs "
          "(même %TEMP% distant : pas de copie)",
          not B._copie_locale_decide(dd39, tmp="Q:\\temp\\distant"))
    B.COPIE_LOCALE_D = "toujours"
    cp39, net39 = B.preparer_copie_d(dd39)
    check("S0 : 39e — 'toujours' : copie créée sous "
          "%TEMP%/standards_bank_copies, contenu IDENTIQUE "
          "(analysis.baf + sous-dossiers)",
          os.path.basename(cp39) == "Rutin_153-18-4_NEG_28994.d"
          and "standards_bank_copies" in cp39
          and os.path.isfile(os.path.join(cp39, "analysis.baf"))
          and os.path.isfile(os.path.join(cp39, "sub", "x.baf"))
          and open(os.path.join(cp39, "analysis.baf"),
                   "rb").read() == b"BAF" * 10
          and net39 == cp39)
    cp39b, net39b = B.preparer_copie_d(cp39)
    check("S0 : 39e — une copie n'est JAMAIS recopiée (préfixe "
          "reconnu, lecture directe de la copie)",
          cp39b == cp39 and net39b is None)
    cp39x, net39x = B.preparer_copie_d(
        os.path.join(td39, "Casse.d"))
    check("S0 : 39e — échec de copie -> REPLI lecture directe "
          "(dossier original, rien à nettoyer, AUCUNE exception)",
          cp39x == os.path.join(td39, "Casse.d") and net39x is None)
    B.nettoyer_copie_d(net39)
    check("S0 : 39e — nettoyer_copie_d SUPPRIME la copie locale "
          "(le .d original reste intact)",
          not os.path.exists(cp39)
          and os.path.isfile(os.path.join(dd39, "analysis.baf")))
    B.COPIE_LOCALE_D = sauve39
    shutil.rmtree(td39)


# ==================================================================
# S0b — lecteurs UV natifs HyStar (.unt / .u2) + UV-FIRST detection
# ==================================================================
def _unt_synthetique(chemin, noms, series, date=b"20180114071906"):
    """Ecrit un .unt HyStar synthetique : descripteurs (nom +
    double de liaison a name_off-24) puis une paire de tableaux
    float32 x/y par trace, chaque tableau suivi du trailer de 40
    octets ([+8] double A, [+20] uint32 N, [+24] 1.0, [+32] -1.0)."""
    with open(chemin, "wb") as f:
        f.write(B.MAGIC_HYSTAR)
        f.write(b"\x00" * 8)
        f.write(date)
        f.write(b"\x00" * 4)
        for nom in noms:
            f.write(struct.pack("<d", 1.0))   # liaison != 0
            f.write(b"\x00" * 16)            # le double doit etre a
            f.write(nom.encode("ascii"))      # name_off - 24
            f.write(b"\x00" * 4)
        for _nom, (xs, ys) in zip(noms, series):
            for vals in (xs, ys):
                f.write(struct.pack("<%df" % len(vals), *vals))
                f.write(b"\x00" * 8)          # octets 0-7 du trailer
                f.write(struct.pack("<d", 20.0))       # A
                f.write(b"\x00" * 4)                    # 16-20
                f.write(struct.pack("<I", len(vals)))  # N
                f.write(struct.pack("<d", 1.0))
                f.write(struct.pack("<d", -1.0))


def _u2_synthetique(chemin, n_scans=240, nv=380, dedouble=True,
                    date=b"20180115080000", debut=None,
                    entete_reel=True):
    """Ecrit un cube .u2 HyStar synthetique : enregistrements
    [u32 t_ms][u16 sz][u32 aux][valeurs int16] avec un pic
    gaussien a 0.05 min sur tous les canaux. Les valeurs sont en
    paires doubles (v, v) si dedouble. Entete REALISTE (comme le
    .u2 reel de la myricetine) si entete_reel : f64 210.0 a +40,
    400.0 a +48, 0.05 a +56 puis table float32 210..400 pas 1 nm
    a l'offset 1792 (la plage THEORIQUE de la methode — les
    canaux reels couvrent 190-380 nm, cf. _lambda0_cube_u2)."""
    if debut is None:
        debut = 4096 if entete_reel else 512
    with open(chemin, "wb") as f:
        f.write(B.MAGIC_HYSTAR)
        f.write(b"\x00" * 8)
        f.write(date)
        f.write(b"\x00" * 4)
        if entete_reel:
            f.write(b"\x00" * 2)                    # 38 -> 40
            f.write(struct.pack("<dd", 210.0, 400.0))  # +40 / +48
            f.write(struct.pack("<d", 0.05))           # +56
            f.write(b"\x00" * (1792 - 64))
            for i in range(191):
                f.write(struct.pack("<f", 210.0 + i))  # table 1792
            f.write(b"\x00" * (debut - 2556))
        else:
            f.write(b"\x00" * (debut - 38))
        sz = 6 + 2 * nv
        for r in range(n_scans):
            f.write(struct.pack("<I", r * 50))
            f.write(struct.pack("<H", sz))
            f.write(struct.pack("<I", r))
            t_min = r * 50 / 60000.0
            pic = 1000.0 * math.exp(-((t_min - 0.05) ** 2) / 0.00005)
            corps = []
            for k in range(nv // 2 if dedouble else nv):
                v = int(10 + pic + k)
                if dedouble:
                    corps.extend((v, v))
                else:
                    corps.append(v + (r % 7))
            f.write(struct.pack("<%dh" % len(corps), *corps))


def sc_lecteurs_hystar():
    titre("S0b — lecteurs HyStar .unt/.u2 (UV natif) + UV-first")
    tmp = tempfile.mkdtemp(prefix="s0b_")
    # --- .unt synthetique : 3 traces declarees (TIC, 260, 340) ---
    xs = [0.05 * (i + 1) for i in range(2400)]
    def gauss(centre, h):
        return [h * math.exp(-((x - centre) ** 2) / 0.02) + 1.0
                for x in xs]
    unt = os.path.join(tmp, "run1.txt")
    _unt_synthetique(unt,
                     ["TIC,All", "260.000000", "340.000000"],
                     [(xs, [1e6 * g for g in gauss(10.0, 1.0)]),
                      (xs, gauss(10.0, 500.0)),
                      (xs, gauss(10.0, 300.0))])
    date_u, traces_u = B.lire_traces_unt(unt)
    check("S0b : .unt date d'acquisition (14 chiffres)",
          date_u == "20180114071906")
    check("S0b : .unt 2 traces UV gardees (260/340), TIC ignore",
          sorted(traces_u) == [260.0, 340.0])
    check("S0b : .unt 2400 points par trace",
          all(len(p) == 2400 for p in traces_u.values()))
    ap260 = max(traces_u[260.0], key=lambda q: q[1])
    check("S0b : .unt apex 260 nm ~500 @ ~10 min",
          abs(ap260[1] - 501.0) < 3.0 and abs(ap260[0] - 10.0) < 0.1)
    # anti-confusion : le .unt ne doit PAS passer pour un cube
    rejet = False
    try:
        B.lire_cube_u2(unt)
    except RuntimeError:
        rejet = True
    check("S0b : .unt REJETE comme cube u2 (garde anti-faux)", rejet)
    # --- .u2 synthetique (paires doubles) ---
    u2 = os.path.join(tmp, "run2.u2")
    _u2_synthetique(u2, dedouble=True)
    date_c, serie, n_sc, n_can, ded = B.lire_cube_u2(u2)
    check("S0b : .u2 date d'acquisition", date_c == "20180115080000")
    check("S0b : .u2 240 scans x 190 canaux, paires doubles",
          (n_sc, n_can, ded) == (240, 190, True))
    check("S0b : .u2 somme 240 points, t croissant depuis 0",
          len(serie) == 240 and serie[0][0] == 0.0
          and serie[1][0] == 50.0 / 60000.0)
    sommet = max(serie, key=lambda q: q[1])
    check("S0b : .u2 sommet de la somme UV ~0.05 min",
          abs(sommet[0] - 0.05) < 0.01)
    # --- .u2 sans paires doubles -> 380 canaux ---
    u2b = os.path.join(tmp, "run3.u2")
    _u2_synthetique(u2b, dedouble=False)
    _d, _s, n_sc_b, n_can_b, ded_b = B.lire_cube_u2(u2b)
    check("S0b : .u2 sans paires -> 380 canaux, pas de dedouble",
          (n_can_b, ded_b) == (380, False))
    # --- integration : fichier analyse + export compagnon ---
    d1 = os.path.join(tmp, "run_unt")
    os.makedirs(d1)
    open(os.path.join(d1, "std.mzXML"), "w").write("<x/>")
    _unt_synthetique(os.path.join(d1, "std.txt"),
                     ["TIC,All", "260.000000", "340.000000"],
                     [(xs, [1e6 * g for g in gauss(10.0, 1.0)]),
                      (xs, gauss(10.0, 500.0)),
                      (xs, gauss(10.0, 300.0))])
    hs = B.charger_uv_hystar(os.path.join(d1, "std.mzXML"))
    check("S0b : compagnon .txt magique -> traces 260/340 calibrees",
          hs is not None and sorted(hs[0]) == [260.0, 340.0])
    d2 = os.path.join(tmp, "run_u2c")
    os.makedirs(d2)
    open(os.path.join(d2, "std.mzXML"), "w").write("<x/>")
    _u2_synthetique(os.path.join(d2, "std.txt.u2"))
    hs2 = B.charger_uv_hystar(os.path.join(d2, "std.mzXML"))
    check("S0b : compagnon .txt.u2 -> trace somme (cle 0)",
          hs2 is not None and list(hs2[0]) == [0]
          and len(hs2[0][0]) == 240)
    d3 = os.path.join(tmp, "run_priorite")
    os.makedirs(d3)
    open(os.path.join(d3, "std.mzXML"), "w").write("<x/>")
    _unt_synthetique(os.path.join(d3, "std.txt"),
                     ["260.000000", "340.000000"],
                     [(xs, gauss(10.0, 500.0)), (xs, gauss(10.0, 300.0))])
    _u2_synthetique(os.path.join(d3, "std.u2"))
    hs3 = B.charger_uv_hystar(os.path.join(d3, "std.mzXML"))
    check("S0b : .unt PRIORITAIRE sur le .u2 (lambda calibrees)",
          hs3 is not None and sorted(hs3[0]) == [260.0, 340.0])
    d4 = os.path.join(tmp, "run_rien")
    os.makedirs(d4)
    open(os.path.join(d4, "std.mzXML"), "w").write("<x/>")
    hs4 = B.charger_uv_hystar(os.path.join(d4, "std.mzXML"))
    check("S0b : sans compagnon -> None", hs4 is None)
    # --- UV DANS le dossier .d (acquisitions HyStar reelles : le
    # .unt/.u2 compagnon est ecrit par HyStar A L'INTERIEUR du .d —
    # demande de Stephane 26/10 au soir : ne JAMAIS demander de
    # deplacer les fichiers)
    d5 = os.path.join(tmp, "run_dans_d")
    d_d = os.path.join(d5, "std.d")
    os.makedirs(d_d)
    _unt_synthetique(os.path.join(d_d, "std.txt"),
                     ["260.000000", "340.000000"],
                     [(xs, gauss(10.0, 500.0)), (xs, gauss(10.0, 300.0))])
    hs5 = B.charger_uv_hystar(d_d)
    check("S0b : .unt DANS le dossier .d (natif) -> trouve, 260/340",
          hs5 is not None and sorted(hs5[0]) == [260.0, 340.0])
    d6 = os.path.join(tmp, "run_d_compagnon")
    os.makedirs(os.path.join(d6, "std.d"))
    open(os.path.join(d6, "std.mzXML"), "w").write("<x/>")
    _u2_synthetique(os.path.join(d6, "std.d", "std.u2"))
    hs6 = B.charger_uv_hystar(os.path.join(d6, "std.mzXML"))
    check("S0b : .u2 dans le .d COMPAGNON du mzXML -> trace somme",
          hs6 is not None and list(hs6[0]) == [0])
    d7 = os.path.join(tmp, "run_priorite_dans")
    d_d7 = os.path.join(d7, "std.d")
    os.makedirs(d_d7)
    _unt_synthetique(os.path.join(d_d7, "std.txt"),
                     ["260.000000", "340.000000"],
                     [(xs, gauss(10.0, 500.0)), (xs, gauss(10.0, 300.0))])
    _u2_synthetique(os.path.join(d7, "std.u2"))
    hs7 = B.charger_uv_hystar(d_d7)
    check("S0b : .unt DANS le .d prioritaire sur le .u2 a cote",
          hs7 is not None and sorted(hs7[0]) == [260.0, 340.0])
    # --- UV HyStar dans le .d avec un NOM DIFFERENT (cas reel
    # luteoline 27/10 : .unt/.u2 « Luteolin_481-78-3_... » DANS un
    # .d « Luteolin_491-70-3_... », CAS errone a l'acquisition)
    d8 = os.path.join(tmp, "run_cas_faux")
    d_d8 = os.path.join(
        d8, "Luteolin_491-70-3_POS10eV_RB2_01_22481.d")
    os.makedirs(d_d8)
    _unt_synthetique(
        os.path.join(
            d_d8, "Luteolin_481-78-3_POS10eV_RB2_01_22481.unt"),
        ["260.000000", "340.000000"],
        [(xs, gauss(10.0, 500.0)), (xs, gauss(10.0, 300.0))])
    _u2_synthetique(
        os.path.join(
            d_d8, "Luteolin_481-78-3_POS10eV_RB2_01_22481.u2"))
    open(os.path.join(d_d8, "LCParms.txt"), "w").write("[Method]")
    hs8 = B.charger_uv_hystar(d_d8)
    check("S0b : .unt de nom DIFFERENT dans le .d (CAS errone"
          " 481-78-3/491-70-3 de la luteoline) -> trouve quand"
          " meme, 260/340, prioritaire sur le .u2",
          hs8 is not None and sorted(hs8[0]) == [260.0, 340.0])
    d9 = os.path.join(tmp, "run_cas_faux_u2seul")
    d_d9 = os.path.join(d9, "std.d")
    os.makedirs(d_d9)
    _u2_synthetique(os.path.join(d_d9, "autre_nom.u2"))
    hs9 = B.charger_uv_hystar(d_d9)
    check("S0b : .u2 de nom different SEUL dans le .d ->"
          " trace somme",
          hs9 is not None and list(hs9[0]) == [0])
    d10 = os.path.join(tmp, "run_unt_etranger")
    os.makedirs(d10)
    open(os.path.join(d10, "std.mzXML"), "w").write("<x/>")
    _unt_synthetique(os.path.join(d10, "autre_analysis.txt"),
                     ["260.000000", "340.000000"],
                     [(xs, gauss(10.0, 500.0)),
                      (xs, gauss(10.0, 300.0))])
    hs10 = B.charger_uv_hystar(os.path.join(d10, "std.mzXML"))
    check("S0b : .unt de nom different A COTE du mzXML (PAS dans"
          " un .d) -> REJETE (ne jamais confondre deux analyses)",
          hs10 is None)
    # --- UV-first : pic UV le plus proche du XIC ---
    check("S0b : pic_uv_cible XIC proche du pic MINEUR -> mineur",
          B.pic_uv_cible([(10.0, 100.0), (12.0, 50.0)], 11.9, 10.0)
          == 12.0)
    check("S0b : pic_uv_cible XIC loin de tout -> pic MAJEUR",
          B.pic_uv_cible([(10.0, 100.0), (12.0, 50.0)], 13.0, 10.0)
          == 10.0)
    check("S0b : pic_uv_cible sans pic detecte -> majeur",
          B.pic_uv_cible([], 11.0, 9.5) == 9.5)
    check("S0b : pic_uv_cible XIC SUR le majeur -> majeur",
          B.pic_uv_cible([(10.0, 100.0)], 9.98, 10.0) == 10.0)
    # --- la trace somme (cle 0) ne peut pas etre chrom de reference
    lam, snr = B.choisir_lambda_reference({0: serie})
    check("S0b : choisir_lambda_reference IGNORE la trace somme",
          lam is None)
    shutil.rmtree(tmp, ignore_errors=True)


# ==================================================================
# S0c — spectre UV complet du cube .u2 + front de solvant
# ==================================================================
def _u2_bandes(chemin, n_scans=1400, dt_ms=500, date=b"20180115080000",
               debut=4096, solv_h=200.0, std_h=1000.0,
               k1=60, k2=170, std_t=9.9, solv_t=1.0,
               inverse=(), instable=None):
    """Cube .u2 HyStar synthetique a SPECTRE, solvant MAJEUR :
    pic de SOLVANT a 1,0 min (tous canaux, h solv_h) + STANDARD a
    9,9 min UV (bandes : canal k=60 -> lambda 250 nm h 1,0 ; canal
    k=170 -> lambda 360 nm h 1,1 ; sigma 4 canaux). Paires doubles
    (v, v). dt_ms = 500 -> 1400 scans sur ~11,7 min : le solvant
    DOMINE la somme (cas reel myricetine) -> UV-first requis.
    solv_t (61e) : position du pic systeme (1,0 = front ; 19,0 =
    wash de re-equilibration, n_scans >= 2400 pour couvrir 20 min).
    inverse : canaux DAD 2018 a GAIN INVERSE (la contribution du
    standard est SOUSTRAITE : le signal descend quand le pic
    monte) ; instable : {canal : facteur} — le profil du canal
    est MULTIPLIE (zone erratique du DAD)."""
    with open(chemin, "wb") as f:
        f.write(B.MAGIC_HYSTAR)
        f.write(b"\x00" * 8)
        f.write(date)
        f.write(b"\x00" * 4)
        f.write(b"\x00" * 2)
        f.write(struct.pack("<dd", 210.0, 400.0))
        f.write(struct.pack("<d", 0.05))
        f.write(b"\x00" * (1792 - 64))
        for i in range(191):
            f.write(struct.pack("<f", 210.0 + i))
        f.write(b"\x00" * (debut - 2556))
        sz = 6 + 2 * 380
        for r in range(n_scans):
            t_min = r * dt_ms / 60000.0
            solv = solv_h * math.exp(-((t_min - solv_t) ** 2) / 0.002)
            std = std_h * math.exp(-((t_min - std_t) ** 2) / 0.02)
            corps = []
            for k in range(190):
                prof = (1.0 * math.exp(-((k - k1) ** 2) / 32.0)
                        + 1.1 * math.exp(-((k - k2) ** 2) / 32.0))
                if instable and k in instable:
                    prof = prof * instable[k]
                v = (int(5 + solv - std * prof) if k in inverse
                     else int(5 + solv + std * prof))
                corps.extend((v, v))
            f.write(struct.pack("<I", r * dt_ms))
            f.write(struct.pack("<H", sz))
            f.write(struct.pack("<I", r))
            f.write(struct.pack("<380h", *corps))


def sc_spectre_u2():
    titre("S0c — spectre UV complet du cube .u2 + front de solvant")
    tmp = tempfile.mkdtemp(prefix="s0c_")
    # --- unites : calibration lambda + spectre ---
    u2 = os.path.join(tmp, "cube.u2")
    _u2_bandes(u2)
    with open(u2, "rb") as f:
        data_u2 = f.read()
    check("S0c : _lambda0_cube_u2 en-tete 210/400 -> 190",
          B._lambda0_cube_u2(data_u2) == 190.0)
    sp = B.spectre_uv_cube_u2(u2, 10.0, 0.0)
    check("S0c : spectre 140 points, lambda 240 a 379 (solvant exclu)",
          sp is not None and len(sp) == 140 and sp[0][0] == 240.0
          and sp[-1][0] == 379.0
          and abs(sp[1][0] - sp[0][0] - 1.0) < 1e-9)
    check("S0c : cube SAIN -> diag vide (retournes/exclus None)",
          B._U2_SPECTRE_DIAG == {"retournes": None, "exclus": None})
    maxima, _norm = B.analyser_uv(sp)
    check("S0c : lambda_max des DEUX bandes (360;250 +/-2), sans epaulement",
          len(maxima) == 2
          and all(not sh for _l, _a, sh in maxima)
          and abs(maxima[0][0] - 360.0) <= 2.0
          and abs(maxima[1][0] - 250.0) <= 2.0)
    sp2 = B.spectre_uv_cube_u2(u2, 10.1, 6.0)
    v250a = dict((round(l), a) for l, a in sp).get(250)
    v250b = dict((round(l), a) for l, a in sp2).get(250)
    check("S0c : offset UV gere (10,1 min - 6 s = meme spectre)",
          v250b is not None and v250a is not None
          and abs(v250b - v250a) < 1.0)
    u2b = os.path.join(tmp, "cubeb.u2")
    _u2_synthetique(u2b, dedouble=False)
    spb = B.spectre_uv_cube_u2(u2b, 0.05, 0.0)
    check("S0c : sans paires -> 280 canaux de 0,5 nm (240-379,5)",
          spb is not None and len(spb) == 280
          and spb[0][0] == 240.0 and abs(spb[-1][0] - 379.5) < 1e-9
          and abs(spb[1][0] - spb[0][0] - 0.5) < 1e-9)
    u2c = os.path.join(tmp, "cubec.u2")
    _u2_synthetique(u2c, entete_reel=False)
    with open(u2c, "rb") as f:
        data_c = f.read()
    spc = B.spectre_uv_cube_u2(u2c, 0.05, 0.0)
    check("S0c : en-tete inconnu -> repli nominal (210 + k, coupe 240)",
          B._lambda0_cube_u2(data_c) == 210.0
          and spc is not None and len(spc) == 160
          and spc[0][0] == 240.0 and spc[-1][0] == 399.0)
    # --- UV_SRC_HYSTAR : le .u2 memorise meme si .unt prioritaire ---
    d1 = os.path.join(tmp, "r1")
    os.makedirs(d1)
    open(os.path.join(d1, "std.mzXML"), "w").write("<x/>")
    os.makedirs(os.path.join(d1, "std.d"))
    p_u2 = os.path.join(d1, "std.d", "std.u2")
    _u2_synthetique(p_u2)
    hs1 = B.charger_uv_hystar(os.path.join(d1, "std.mzXML"))
    check("S0c : .u2 dans le .d -> trace somme + UV_SRC_HYSTAR",
          hs1 is not None and list(hs1[0]) == [0]
          and B.UV_SRC_HYSTAR == p_u2)
    xs = [0.05 * (i + 1) for i in range(2400)]
    def gauss_c(centre, h):
        return [h * math.exp(-((x - centre) ** 2) / 0.02) + 1.0
                for x in xs]
    _unt_synthetique(os.path.join(d1, "std.d", "std.txt"),
                     ["260.000000", "340.000000"],
                     [(xs, gauss_c(10.0, 500.0)),
                      (xs, gauss_c(10.0, 300.0))])
    hs1b = B.charger_uv_hystar(os.path.join(d1, "std.mzXML"))
    check("S0c : .unt PRIORITAIRE (chrom) mais .u2 garde (spectre)",
          hs1b is not None and sorted(hs1b[0]) == [260.0, 340.0]
          and B.UV_SRC_HYSTAR == p_u2)
    d2 = os.path.join(tmp, "r2")
    os.makedirs(d2)
    open(os.path.join(d2, "std.mzXML"), "w").write("<x/>")
    hs2 = B.charger_uv_hystar(os.path.join(d2, "std.mzXML"))
    check("S0c : sans compagnon -> UV_SRC_HYSTAR vide",
          hs2 is None and B.UV_SRC_HYSTAR is None)
    # --- front de solvant ---
    check("S0c : note_solvant RT 1,97 -> SOLVENT FRONT (texte)",
          B.note_solvant(1.97)
          == ('RT 1.97 min = SOLVENT FRONT suspected (failed'
              ' injection or compound not retained)'
              ' — check this run'))
    check("S0c : note_solvant limite 2,5 / 9,68 -> None",
          B.note_solvant(2.5) is None
          and B.note_solvant(9.68) is None)
    # --- detection UV d'abord sur la somme du cube (solvant majeur) ---
    _d, serie_sum, _n, _c, _dd = B.lire_cube_u2(u2)
    pics = B.pics_uv_chrom({0: serie_sum}, 6.0)
    check("S0c : pics_uv_chrom somme -> solvant ~1,1 + standard ~10,0",
          len(pics) == 2
          and abs(pics[0][0] - 1.1) < 0.05
          and abs(pics[1][0] - 10.0) < 0.05)
    check("S0c : pic_uv_cible XIC 10,06 -> pic UV du standard",
          B.pic_uv_cible(pics, 10.0583, pics[0][0]) == pics[1][0])
    # --- DAD 2018 defaillant : canaux inverses + zone instable ---
    check("S0c : _plage_diag vide -> None",
          B._plage_diag([], 190.0, 1.0) is None)
    check("S0c : _plage_diag un canal -> (lambda, lambda, 1)",
          B._plage_diag([5], 190.0, 1.0) == (195.0, 195.0, 1))
    u2i = os.path.join(tmp, "cube_inv.u2")
    _u2_bandes(u2i, inverse=range(55, 66))
    spi = B.spectre_uv_cube_u2(u2i, 10.0, 0.0)
    mxi, _ni = B.analyser_uv(spi)
    check("S0c : cube INVERSE -> bandes RÉCUPÉRÉES ~360;~250",
          spi is not None and len(spi) == 140
          and len(mxi) == 2
          and abs(mxi[0][0] - 360.0) <= 2.0
          and abs(mxi[1][0] - 250.0) <= 2.0)
    check("S0c : cube INVERSE -> diag retournes (245, 255, 11)",
          B._U2_SPECTRE_DIAG.get("retournes") == (245.0, 255.0, 11)
          and B._U2_SPECTRE_DIAG.get("exclus") is None)
    u2n = os.path.join(tmp, "cube_ins.u2")
    _u2_bandes(u2n, instable={166: 6.0})
    spn = B.spectre_uv_cube_u2(u2n, 10.0, 0.0)
    mxn, _nn = B.analyser_uv(spn)
    check("S0c : cube INSTABLE -> spectre CONTINU 140 points",
          spn is not None and len(spn) == 140
          and spn[0][0] == 240.0 and spn[-1][0] == 379.0)
    check("S0c : cube INSTABLE -> diag exclus (353, 357, 5)",
          B._U2_SPECTRE_DIAG.get("exclus") == (353.0, 357.0, 5)
          and B._U2_SPECTRE_DIAG.get("retournes") is None)
    check("S0c : cube INSTABLE -> lambda_max INTACTS ~360;~250",
          len(mxn) == 2
          and abs(mxn[0][0] - 360.0) <= 2.0
          and abs(mxn[1][0] - 250.0) <= 2.0)
    shutil.rmtree(tmp, ignore_errors=True)
    # --- run complet : cube .u2 DANS le .d compagnon du mzXML ---
    d = scenario("spectre_u2")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0),
                         (MZ_HCOO, MU_MS, 3500.0),
                         (MZ_MH, 15.5583333, 9000.0)],
                    calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH,
                       (10.0, 20.0, 40.0, 60.0), num0=len(scans))
    scans += scans_ms2(MU_MS, "%.6f" % MZ_HCOO,
                       (10.0, 20.0, 40.0, 60.0), num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    d_d = os.path.join(d, os.path.splitext(fic)[0] + ".d")
    os.makedirs(d_d)
    _u2_bandes(os.path.join(
        d_d, os.path.splitext(fic)[0] + ".u2"))
    con, err, journal = lancer(B, d)
    verifier_communs("S0c", con, err, journal, n_std=1)
    check("S0c : journal « UV HyStar .u2 ... DAD cube »",
          "UV HyStar .u2" in journal and "DAD cube" in journal)
    check("S0c : journal « major UV peak ... = SYSTEM PEAK (solvent "
          "front ...) -> ignored » (61e)",
          "major UV peak at" in journal
          and "= SYSTEM PEAK (solvent front (< 2.50 min),"
          " UV-only artifact: no compound elutes there) -> ignored"
          in journal)
    check("S0c : journal « 1 system UV peak(s) dropped ... (1 genuine "
          "UV peak(s) kept) » (61e)",
          "1 system UV peak(s) dropped from the detection list"
          in journal
          and "(1 genuine UV peak(s) kept)" in journal)
    check("S0c : journal « genuine UV peak retained as the anchor "
          "at 10.000 min » + major compound à 10,000 (61e)",
          "genuine UV peak retained as the anchor at 10.000 min"
          in journal
          and "UV peak of the major compound at 10.000 min"
          " (chrom sum of traces)" in journal)
    check("S0c : journal « UV spectrum from the .u2 DAD cube at"
          " 10.00 min: 140 wavelength(s), 240-379 nm »",
          "UV spectrum from the .u2 DAD cube at 10.00 min:"
          " 140 wavelength(s), 240-379 nm (full spectrum -> bank)"
          in journal)
    check("S0c : PLUS de « RT of the CLOSEST UV peak retained » — "
          "l'ancre ré-élue (61e) EST le pic du standard",
          "RT of the CLOSEST UV peak retained" not in journal)
    rows = lire_master(B.MASTER_CSV)
    mh = [r for r in rows if abs(float(r['measured_mz']) - MZ_MH)
          < 0.001] if rows and rows[0].get('measured_mz') else []
    check("S0c : master 2 lignes (2 adduits)", len(rows) == 2)
    check("S0c : [M-H]- RT = 10,00 source UV",
          bool(mh) and mh[0]['RT_min'] == "10.00"
          and mh[0]['RT_source'] == "UV")
    lms = (mh[0]['uv_lambda_max'].split(";")
           if mh and mh[0].get('uv_lambda_max') else [])
    check("S0c : [M-H]- uv_lambda_max : 2 bandes ~360;~250 (+/-2)",
          len(lms) == 2
          and abs(float(lms[0]) - 360.0) <= 2.0
          and abs(float(lms[1]) - 250.0) <= 2.0)
    bon = None
    for b in blocs_mgf(B.UV_MGF):
        m_l = re.search(r"LMAX=([0-9.]+);([0-9.]+)", b)
        if m_l and abs(float(m_l.group(1)) - 360.0) <= 2.0 \
                and abs(float(m_l.group(2)) - 250.0) <= 2.0:
            bon = b
    check("S0c : mgf UV : bloc LMAX ~360;~250, spectre SANS aucune "
          "ligne zéro (37e) et >= 30 lignes non nulles",
          bon is not None
          and not [l for l in bon.splitlines()
                   if re.match(r"^\d+ 0\.0+$", l)]
          and len([l for l in bon.splitlines()
                   if re.match(r"^\d+ 0\.\d{4}$", l)]) >= 30)
    feuil = feuille_xlsx(B.SYNTHESE_XLSX)
    m_x = re.search(r"([0-9.]+);([0-9.]+)", feuil)
    check("S0c : synthèse xlsx : uv_lambda_max ~360;~250 (+/-2)",
          m_x is not None
          and abs(float(m_x.group(1)) - 360.0) <= 2.0
          and abs(float(m_x.group(2)) - 250.0) <= 2.0)
    # --- run complet 2 : cube DAD DEFAILLANT (gain inverse + instable) ---
    d = scenario("spectre_u2_inv")
    configurer(B, d)
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    d_d = os.path.join(d, os.path.splitext(fic)[0] + ".d")
    os.makedirs(d_d)
    _u2_bandes(os.path.join(d_d, os.path.splitext(fic)[0] + ".u2"),
               inverse=range(55, 66), instable={166: 6.0})
    con, err, journal = lancer(B, d)
    verifier_communs("S0c-inv", con, err, journal, n_std=1)
    check("S0c-inv : journal « DAD cube: ... sign-corrected ... "
          "interpolated »",
          "DAD cube: 11 inverted channel(s) 245-255 nm "
          "sign-corrected, 5 unstable 353-357 nm interpolated"
          in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S0c-inv : master 2 lignes (2 adduits)", len(rows) == 2)
    lms = (rows[0]['uv_lambda_max'].split(";")
           if rows and rows[0].get('uv_lambda_max') else [])
    check("S0c-inv : uv_lambda_max : 2 bandes ~360;~250 (+/-2)",
          len(lms) == 2
          and abs(float(lms[0]) - 360.0) <= 2.0
          and abs(float(lms[1]) - 250.0) <= 2.0)
    nt = (rows[0].get('notes') or "") if rows else ""
    check("S0c-inv : notes master sign-corrected + interpolated",
          "sign-corrected" in nt
          and "interpolated (defective DAD zone)" in nt
          and "lambda_max in a defective DAD zone" in nt)


# ==================================================================
# S0d — cohérence des moyennes (front de solvant + injections propres)
# ==================================================================
def sc_coherence():
    titre("S0d — cohérence des moyennes (blancs MeOH + injections propres)")
    # --- unites : CAS a 3 chiffres au milieu + helpers ---
    check("S0d : parse CAS 3 chiffres au milieu (209-430-5)",
          B.parse_nom_fichier(
              "Apigen-7-Glu_209-430-5_POS10eV_RB5_01_22496.d")
          == {"cas": "209-430-5", "suffixe_injection": "",
              "melange": "", "polarity": "POS", "sequence": "",
              "analyse": "22496"})
    check("S0d : parse CAS 3 chiffres au milieu (208-322-5)",
          B.parse_nom_fichier(
              "Quercitrin_208-322-5_POS60eV_RA8_01_22552.d")
          ["cas"] == "208-322-5" and B.cas_valide("208-322-5"))
    check("S0d : conventions antérieures inchangées",
          B.parse_nom_fichier(
              "Acacetin_480-44-4_POS10eV_RB3_01_22486.d")["cas"]
          == "480-44-4"
          and B.parse_nom_fichier(
              "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML")
          ["cas"] == "153-18-4"
          and B.parse_nom_fichier("MeOH-_RA1_01_22554.d")["cas"] == "")
    check("S0d : analyse_fiable (front de solvant JAMAIS dans les"
          " moyennes)",
          not B.analyse_fiable({"notes": "RT 1.41 min = SOLVENT FRONT"
                                     " suspected", "RT_min": "1.41"})
          and not B.analyse_fiable({"notes": "", "RT_min": "1.97"})
          and B.analyse_fiable({"notes": "", "RT_min": "2.50"})
          and B.analyse_fiable({"notes": "", "RT_min": "9.68"})
          and B.analyse_fiable({"notes": "", "RT_min": ""}))
    check("S0d : injection_propre (CAS du composé dans le nom du"
          " fichier)",
          B.injection_propre({"cas": "480-44-4", "raw_file":
                              "Acacetin_480-44-4_POS10eV_RB3_01_22486.d"})
          and not B.injection_propre({"cas": "480-44-4", "raw_file":
                              "Apigen-7-Glu_209-430-5_POS10eV_RB5_01_22496.d"})
          and B.injection_propre({"cas": "153-18-4", "raw_file":
                              "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"})
          and B.injection_propre({"cas": "153-18-4", "raw_file":
                              "153-18-4-2_10ugmL_NEG_1_28994.mzXML"})
          and not B.injection_propre({"cas": "", "raw_file": "x.d"})
          and not B.injection_propre({"cas": "480-44-4",
                                      "raw_file": ""}))

    # --- unites : ecrire_synthese sur lignes polluees ---
    def _l(cas, pol, adduits, mz, rt, fichier, qual="B",
           frags="", uv="", notes=""):
        return {B.COL["feature_id"]: "%s_%s" % (cas, pol),
                "name": "composé %s" % cas, B.COL["cas"]: cas,
                "formula": "C16H12O5", B.COL["mass"]: "284.0685",
                B.COL["inchikey"]: "IK", B.COL["iupac"]: "iupac",
                B.COL["smiles"]: "C", B.COL["measured_mz"]: mz,
                B.COL["polarity"]: pol, B.COL["adduct"]: adduits,
                B.COL["tr_min"]: rt, B.COL["RT_ms"]: rt,
                B.COL["RT_source"]: "UV", B.COL["ms_sat"]: "no",
                B.COL["purete"]: "", B.COL["ri"]: "",
                B.COL["ms2_energies"]: "", B.COL["nb_frags"]: "0",
                B.COL["top_frags"]: frags,
                B.COL["raw_file"]: fichier,
                B.COL["date_acq"]: "2026-10-25",
                B.COL["method"]: "LCMS_test", B.COL["quality"]: qual,
                B.COL["confiance"]: "1", B.COL["uv_max"]: uv,
                B.COL["notes"]: notes}
    mz_h = "%.4f" % B.masse_theorique(284.0685, "[M+H]+")
    lignes = [
        _l("480-44-4", "POS", "[M+H]+;[M+Na]+", mz_h, "10.00",
           "Acacetin_480-44-4_POS10eV_RB3_01_22486.d",
           qual="B", frags="153.0179 (100.0)", uv="270;325"),
        _l("480-44-4", "POS", "[M+H]+;[M+Na]+", mz_h, "10.10",
           "Acacetin_480-44-4_POS20eV_RB3_01_22487.d", qual="B"),
        # détection dans le fichier d'un AUTRE composé (in-source)
        _l("480-44-4", "POS", "[M+H]+;[M+Na]+", mz_h, "9.37",
           "Apigen-7-Glu_209-430-5_POS40eV_RB5_01_22498.d",
           qual="C", frags="287.0553 (100.0)", uv="999"),
        # blanc MeOH : front de solvant
        _l("480-44-4", "POS", "[M+H]+;[M+Na]+", mz_h, "1.41",
           "MeOH+_RA1_01_22477.d", qual="B",
           frags="111.0000 (100.0)", uv="555",
           notes="RT 1.41 min = SOLVENT FRONT suspected (failed"
                 " injection or compound not retained)"
                 " — check this run"),
        # composé mesuré SEULEMENT dans le fichier d'un autre
        _l("999-99-9", "POS", "[M+H]+", mz_h, "9.38",
           "Apigen-7-Glu_209-430-5_POS10eV_RB5_01_22496.d", qual="B"),
        # composé vu uniquement sur un front de solvant (blanc)
        _l("888-88-8", "POS", "[M+H]+", mz_h, "1.11",
           "MeOH-_RA1_01_22554.d", qual="C",
           notes="RT 1.11 min = SOLVENT FRONT suspected"),
    ]
    syn = B.ecrire_synthese(lignes)
    par_cas = {s["cas"]: s for s in syn}
    s_ac = par_cas.get("480-44-4", {})
    check("S0d : RT_mean/variation/n sur les injections PROPRES"
          " seules (10,05 / 0,10 / 2)",
          s_ac.get("RT_mean") == "10.05"
          and s_ac.get("RT_variation") == "0.10"
          and s_ac.get("RT_n_analyses") == "2")
    check("S0d : uv_lambda_max et fragments PROPRES (pas la mixture,"
          " pas le blanc)",
          s_ac.get("uv_lambda_max") == "270;325"
          and s_ac.get("ms2_top_fragments_pos_consensus")
          == "153.0179 (100.0)")
    s_fb = par_cas.get("999-99-9", {})
    check("S0d : sans injection propre -> repli sur les analyses"
          " fiables (RT 9,38)",
          s_fb.get("RT_mean") == "9.38"
          and s_fb.get("RT_variation") == ""
          and s_fb.get("RT_n_analyses") == "1")
    s_bl = par_cas.get("888-88-8", {})
    check("S0d : composé vu sur un front de solvant seulement ->"
          " AUCUNE moyenne",
          s_bl.get("RT_mean") == "" and s_bl.get("RT_n_analyses") == ""
          and s_bl.get("statut") == "not detected")

    # --- run complet : 2 runs soeurs + 1 blanc MeOH (sans CAS) ---
    d = scenario("coherence_moyennes")
    configurer(B, d)
    scans_ref = None
    for ana, k1, k2, std_t in ((28994, 60, 170, 9.9),
                               (28995, 70, 180, 10.1)):
        mu_uv = std_t + 6.0 / 60.0        # pic UV (offset 6 s)
        mu = mu_uv + 3.5 / 60.0          # apex MS
        fic = ("153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_%d.mzXML"
               % ana)
        g = grille(0.05, 20.0, 0.1, mu)
        scans = scans_ms1(g, [(MZ_MH, mu, 5000.0),
                             (MZ_HCOO, mu, 3500.0),
                             (MZ_MH, 15.5583333, 9000.0)],
                         calibrant=CAL_PICS)
        scans += scans_ms2(mu, "%.6f" % MZ_MH,
                           (10.0, 20.0, 40.0, 60.0), num0=len(scans))
        scans += scans_ms2(mu, "%.6f" % MZ_HCOO,
                           (10.0, 20.0, 40.0, 60.0), num0=len(scans))
        ecrire_mzxml(os.path.join(d, fic), scans)
        scans_ref = scans
        d_d = os.path.join(d, os.path.splitext(fic)[0] + ".d")
        os.makedirs(d_d)
        _u2_bandes(os.path.join(
            d_d, os.path.splitext(fic)[0] + ".u2"),
            k1=k1, k2=k2, std_t=std_t)
    # blanc MeOH : AUCUN CAS dans le nom -> aucun standard cherché
    ecrire_mzxml(os.path.join(d, "MeOH-_RA1_01_28996.mzXML"),
                 scans_ref)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    con, err, journal = lancer(B, d)
    verifier_communs("S0d", con, err, journal, n_std=1, n_fichiers=3)
    check("S0d : message « no CAS in the file name: no standard"
          " searched » (blanc MeOH, print du milieu de run ->"
          " journal)",
          "no CAS in the file name: no standard searched"
          in journal)
    check("S0d : journal « NO standard searched » (blanc MeOH)",
          "no CAS in the file name of MeOH-_RA1_01_28996.mzXML"
          in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S0d : master 4 lignes (2 analyses x 2 adduits),"
          " AUCUNE ligne du blanc MeOH",
          len(rows) == 4
          and not any((r.get("raw_file") or "")
                      .startswith("MeOH") for r in rows))
    mh = {(r.get("raw_file") or "")[-10:-6]: r for r in rows
          if r.get("adduct", "").startswith("[M-H]")}
    check("S0d : chaque run soeur garde SON RT (10,00 / 10,20)",
          len(mh) == 2
          and any(r["RT_min"] == "10.00" for r in mh.values())
          and any(r["RT_min"] == "10.20" for r in mh.values()))
    l_94 = [r for r in rows if "28994" in (r.get("raw_file") or "")]
    l_95 = [r for r in rows if "28995" in (r.get("raw_file") or "")]
    m94 = re.search(r"([0-9.]+);([0-9.]+)",
                    (l_94[0].get("uv_lambda_max") if l_94 else "")
                    or "")
    m95 = re.search(r"([0-9.]+);([0-9.]+)",
                    (l_95[0].get("uv_lambda_max") if l_95 else "")
                    or "")
    check("S0d : spectre UV PAR RUN : 28994 -> ~360;~250,"
          " 28995 -> ~370;~260 (l'ancienne clé laissait la dernière"
          " détection écraser toutes les lignes)",
          m94 is not None and abs(float(m94.group(1)) - 360.0) <= 2.0
          and abs(float(m94.group(2)) - 250.0) <= 2.0
          and m95 is not None and abs(float(m95.group(1)) - 370.0) <= 2.0
          and abs(float(m95.group(2)) - 260.0) <= 2.0)
    feuil = feuille_xlsx(B.SYNTHESE_XLSX)
    check("S0d : synthèse : RT_mean 10,10 / variation 0,20 / n=4"
          " (moyenne des 2 injections propres)",
          ">10.10<" in feuil and ">0.20<" in feuil
          and ">4<" in feuil)


# ==================================================================
# S0e — rapport de run automatique (standards_bank_report.md)
# ==================================================================
def montage_rutine_blanc(d):
    """Montage S0d : 2 runs sœurs rutin (mzXML + .d/.u2 compagnon)
    + blanc MeOH — réutilisé par les scénarios de rapport
    (S0e/S0f/S0g)."""
    scans_ref = None
    for ana, k1, k2, std_t in ((28994, 60, 170, 9.9),
                               (28995, 70, 180, 10.1)):
        mu_uv = std_t + 6.0 / 60.0        # pic UV (offset 6 s)
        mu = mu_uv + 3.5 / 60.0          # apex MS
        fic = ("153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_%d.mzXML"
               % ana)
        g = grille(0.05, 20.0, 0.1, mu)
        scans = scans_ms1(g, [(MZ_MH, mu, 5000.0),
                              (MZ_HCOO, mu, 3500.0)],
                          calibrant=CAL_PICS)
        scans += scans_ms2(mu, "%.6f" % MZ_MH,
                           (10.0, 20.0, 40.0, 60.0), num0=len(scans))
        ecrire_mzxml(os.path.join(d, fic), scans)
        scans_ref = scans
        d_d = os.path.join(d, os.path.splitext(fic)[0] + ".d")
        os.makedirs(d_d)
        _u2_bandes(os.path.join(
            d_d, os.path.splitext(fic)[0] + ".u2"),
            k1=k1, k2=k2, std_t=std_t)
    # blanc MeOH : AUCUN CAS -> listé dans le rapport (pas analysé)
    ecrire_mzxml(os.path.join(d, "MeOH-_RA1_01_28996.mzXML"),
                 scans_ref)
    ecrire_master(B.MASTER_CSV, [ligne_master()])


def sc_rapport():
    titre("S0e — rapport de run automatique (standards_bank_report.md)")
    d = scenario("rapport_run")
    configurer(B, d)
    montage_rutine_blanc(d)
    con, err, journal = lancer(B, d)
    verifier_communs("S0e", con, err, journal, n_std=1, n_fichiers=3)
    check("S0e : fichier standards_bank_report.md écrit",
          os.path.exists(B.RAPPORT_MD))
    rep = (open(B.RAPPORT_MD, encoding="utf-8").read()
           if os.path.exists(B.RAPPORT_MD) else "")
    check("S0e : en-tête du rapport (titre + dossier + version)",
          "# Standards bank — run report" in rep
          and "rapport_run" in rep and B.VERSION_SCRIPT in rep)
    check("S0e : ligne « Report file: » AUTO-DOCUMENTÉE (chemin "
          "réel écrit, cas normal SANS fallback)",
          "- Report file:" in rep
          and "standards_bank_report.md" in rep
          and "fallback" not in rep)
    check("S0e : ligne « Bank folder » (dossier FIXE du script — "
          "la banque ne suit PAS le dossier de données)",
          ("- Bank folder: %s" % d) in rep)
    check("S0e : ligne « LC method » (dossier sans .m) + registre "
          "sans changement",
          "- LC method: (no method folder)" in rep
          and "no change detected" in rep)
    check("S0e : section « Bank safety (rollback) » : backup AVANT "
          "le run + retour arrière + historique",
          "## Bank safety (rollback)" in rep
          and "Backup of the bank BEFORE this run" in rep
          and "To roll back" in rep
          and "Bank as written by this run" in rep
          and B.DOSSIER_HISTORIQUE in rep
          and "History of all runs" in rep
          and B.HISTORIQUE_INDEX in rep)
    check("S0e : infos du run (3 fichiers, 1 composé, durée)",
          "Files processed: 3" in rep
          and "compounds measured: 1" in rep
          and "duration:" in rep)
    check("S0e : ligne rutine du tableau (10,10 / 0,20 / 4)",
          re.search(r"153-18-4 \| measured \| 10\.10 \| "
                    r"0\.20 \| 4 \|", rep) is not None)
    check("S0e : blanc MeOH listé « no standard searched »",
          "MeOH-_RA1_01_28996.mzXML" in rep
          and "no standard searched" in rep)
    check("S0e : RI parabènes NON calculé signalé",
          "RI (parabens): NOT calculated" in rep)
    check("S0e : PAS de recalibration (données déjà calibrées)",
          "NO correction applied" in rep)
    check("S0e : dérive post-run du calibrant rapportée",
          "Post-run calibrant drift" in rep)
    check("S0e : flag CHECK variation 0,20 > seuil 0,15 "
          "(Points to verify)",
          "[CHECK]" in rep and "RT variation 0.20" in rep)
    check("S0e : bandeau final liste le rapport .md",
          "standards_bank_report.md" in con
          and "(run report" in con)


# ==================================================================
# S0f — rapport INPERDABLE : .md refusé -> .txt dans la banque
# ==================================================================
def sc_rapport_secours():
    titre("S0f — rapport de secours : .md refusé"
          " -> .txt dans la banque")
    d = scenario("rapport_secours")
    configurer(B, d)
    montage_rutine_blanc(d)
    # le .md est un RÉPERTOIRE : Windows ne peut JAMAIS l'écrire
    # (cas réel du 27/10 : la création du .md seul est refusée
    # sur le poste de Stéphane, le dossier est sain —
    # master/Excel/MGF s'écrivent normalement)
    B.RAPPORT_MD = os.path.join(d, "rapport_bloque.md")
    os.makedirs(B.RAPPORT_MD)
    con, err, journal = lancer(B, d)
    verifier_communs("S0f", con, err, journal, n_std=1, n_fichiers=3,
                     rapport="secours")
    check("S0f : bandeau « NOT written in the bank folder "
          "(Windows: ...) » avec la VRAIE erreur",
          "NOT written in the bank folder (Windows:" in con)
    secours = os.path.join(d, "rapport_bloque.txt")
    check("S0f : bandeau « run report written INSTEAD in: » avec "
          "le chemin COMPLET du .txt de la banque",
          "run report written INSTEAD in:" in con
          and secours in con)
    check("S0f : rapport de secours .txt ÉCRIT dans le dossier "
          "de la banque (en-tête complet du rapport)",
          os.path.exists(secours)
          and "# Standards bank — run report" in open(
              secours, encoding="utf-8").read())
    check("S0f : le run ne meurt JAMAIS à cause du rapport "
          "(master amendé quand même)",
          os.path.exists(B.MASTER_CSV))


# ==================================================================
# S0g — rapport INPERDABLE : .md ET .txt refusés -> .csv dans la banque
# ==================================================================
def sc_rapport_csv():
    titre("S0g — rapport de secours : .md ET .txt refusés"
          " -> .csv dans la banque")
    d = scenario("rapport_csv")
    configurer(B, d)
    montage_rutine_blanc(d)
    # .md ET .txt sont des RÉPERTOIRES : les deux écritures
    # refusées -> 4e essai .csv DANS LA BANQUE (cas réel 27/10 :
    # antivirus refusant .md ET .txt, mais .csv passe)
    B.RAPPORT_MD = os.path.join(d, "rapport_bloque.md")
    os.makedirs(B.RAPPORT_MD)
    os.makedirs(os.path.join(d, "rapport_bloque.txt"))
    con, err, journal = lancer(B, d)
    verifier_communs("S0g", con, err, journal, n_std=1, n_fichiers=3,
                     rapport="secours")
    secours = os.path.join(d, "rapport_bloque.csv")
    check("S0g : bandeau « run report written INSTEAD in: » avec "
          "le chemin COMPLET du .csv de la banque",
          "run report written INSTEAD in:" in con
          and secours in con)
    check("S0g : rapport de secours .csv ÉCRIT dans le dossier "
          "de la banque (en-tête complet du rapport)",
          os.path.exists(secours)
          and "# Standards bank — run report" in open(
              secours, encoding="utf-8").read())
    check("S0g : le run ne meurt JAMAIS à cause du rapport "
          "(master amendé quand même)",
          os.path.exists(B.MASTER_CSV))


# ==================================================================
# S0h — rapport INPERDABLE : .md, .txt ET .csv refusés -> AUTRE NOM
# ==================================================================
def sc_rapport_autre_nom():
    titre("S0h — rapport de secours : .md, .txt ET .csv refusés"
          " -> standards_bank_bilan.md")
    d = scenario("rapport_autre_nom")
    configurer(B, d)
    montage_rutine_blanc(d)
    # .md, .txt ET .csv sont des RÉPERTOIRES (blocage par le NOM
    # rapport_bloque, cas réel 27/10 : le master .csv passait)
    # -> 5e essai AUTRE NOM standards_bank_bilan.md — SANS les
    # mots « report »/« rapport » (refusés aussi au run 06:31)
    B.RAPPORT_MD = os.path.join(d, "rapport_bloque.md")
    os.makedirs(B.RAPPORT_MD)
    os.makedirs(os.path.join(d, "rapport_bloque.txt"))
    os.makedirs(os.path.join(d, "rapport_bloque.csv"))
    con, err, journal = lancer(B, d)
    verifier_communs("S0h", con, err, journal, n_std=1, n_fichiers=3,
                     rapport="secours")
    secours = os.path.join(d, "standards_bank_bilan.md")
    check("S0h : bandeau « run report written INSTEAD in: » avec "
          "le chemin COMPLET du rapport de secours",
          "run report written INSTEAD in:" in con
          and secours in con)
    contenu = (open(secours, encoding="utf-8").read()
               if os.path.exists(secours) else "")
    check("S0h : rapport de secours ÉCRIT sous un AUTRE NOM "
          "dans la banque (en-tête complet)",
          os.path.exists(secours)
          and "# Standards bank — run report" in contenu)
    check("S0h : ligne « Report file: » AUTO-DOCUMENTÉE dans le "
          "rapport de secours (chemin réel écrit + raison)",
          "- Report file:" in contenu
          and "standards_bank_bilan.md" in contenu
          and "fallback" in contenu)


# ==================================================================
# S0i — rapport INPERDABLE : + rapport.md refusé -> rapport.csv
# ==================================================================
def sc_rapport_autre_nom_csv():
    titre("S0i — rapport de secours : + bilan.md refusé"
          " -> standards_bank_bilan.csv")
    d = scenario("rapport_autre_nom_csv")
    configurer(B, d)
    montage_rutine_blanc(d)
    # .md, .txt, .csv ET bilan.md : les QUATRE écritures
    # refusées -> 6e essai standards_bank_bilan.csv
    B.RAPPORT_MD = os.path.join(d, "rapport_bloque.md")
    os.makedirs(B.RAPPORT_MD)
    os.makedirs(os.path.join(d, "rapport_bloque.txt"))
    os.makedirs(os.path.join(d, "rapport_bloque.csv"))
    os.makedirs(os.path.join(d, "standards_bank_bilan.md"))
    con, err, journal = lancer(B, d)
    verifier_communs("S0i", con, err, journal, n_std=1, n_fichiers=3,
                     rapport="secours")
    secours = os.path.join(d, "standards_bank_bilan.csv")
    rep = (open(secours, encoding="utf-8").read()
           if os.path.exists(secours) else "")
    check("S0i : rapport de secours ÉCRIT en standards_bank_"
          "bilan.csv (bandeau + en-tête complet)",
          secours in con
          and os.path.exists(secours)
          and "# Standards bank — run report" in rep)
    check("S0i : ligne « Report file: » AUTO-DOCUMENTÉE dans le "
          "rapport de secours .csv (chemin réel + raison)",
          "- Report file:" in rep
          and "standards_bank_bilan.csv" in rep
          and "fallback" in rep)


# ==================================================================
# S0j — rapport INPERDABLE : tout refusé -> %TEMP%
# ==================================================================
def sc_rapport_temp():
    titre("S0j — rapport de dernier recours : TOUT refusé"
          " -> %TEMP%")
    d = scenario("rapport_temp")
    configurer(B, d)
    montage_rutine_blanc(d)
    # les CINQ noms de la chaîne v6 (rapport_bloque.md/.txt/.csv
    # puis standards_bank_bilan.md/.csv) sont des RÉPERTOIRES ->
    # DERNIER recours %TEMP%
    B.RAPPORT_MD = os.path.join(d, "rapport_bloque.md")
    os.makedirs(B.RAPPORT_MD)
    os.makedirs(os.path.join(d, "rapport_bloque.txt"))
    os.makedirs(os.path.join(d, "rapport_bloque.csv"))
    os.makedirs(os.path.join(d, "standards_bank_bilan.md"))
    os.makedirs(os.path.join(d, "standards_bank_bilan.csv"))
    con, err, journal = lancer(B, d)
    verifier_communs("S0j", con, err, journal, n_std=1, n_fichiers=3,
                     rapport="secours")
    check("S0j : bandeau « run report written INSTEAD in: » avec "
          "le chemin COMPLET du %TEMP%",
          "run report written INSTEAD in:" in con
          and os.path.join(tempfile.gettempdir(),
                           "rapport_bloque.md") in con)
    secours = os.path.join(tempfile.gettempdir(),
                           "rapport_bloque.md")
    rep = (open(secours, encoding="utf-8").read()
           if os.path.exists(secours) else "")
    check("S0j : rapport de dernier recours ÉCRIT dans %TEMP% "
          "(en-tête complet du rapport)",
          os.path.exists(secours)
          and "# Standards bank — run report" in rep)
    check("S0j : ligne « Report file: » AUTO-DOCUMENTÉE dans le "
          "rapport %TEMP% (chemin réel + raison)",
          "- Report file:" in rep
          and "fallback" in rep)
    if os.path.exists(secours):
        os.remove(secours)


# ==================================================================
# S1 — ancrage_uv : UV 280 -> fenêtre MS ciblée, RT = pic UV
# ==================================================================
def sc_ancrage_uv():
    titre('S1 — ancrage UV : pic 280 nm -> targeted MS reading, RT = UV')
    d = scenario("ancrage_uv")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0),
                         (MZ_HCOO, MU_MS, 3500.0),
                         (MZ_MH, 15.5583333, 9000.0)],   # leurre hors fen.
                    calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH,
                       (10.0, 20.0, 40.0, 60.0), num0=len(scans))
    scans += scans_ms2(MU_MS, "%.6f" % MZ_HCOO,
                       (10.0, 20.0, 40.0, 60.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    ecrire_parabens_ri(d)
    ecrire_chrom(B.DOSSIER_UV_CHROM,
                 os.path.splitext(fic)[0], traces_uv_std())
    con, err, journal = lancer(B, d)
    verifier_communs("S1", con, err, journal, n_std=1)
    check('S1 : journal « UV peak of the major compound at 10.000 min '
          "(chrom 280 nm) »",
          'UV peak of the major compound at 10.000 min (chrom 280 nm)'
          in journal)
    check('S1 : journal « -> targeted MS reading (± 0.75 min, '
          "calibrant inclus) »",
          'targeted MS reading (± 0.75 min, calibrant included)' in journal)
    check("S1 : le leurre hors fenêtre n'est PAS décodé (pas de "
          'NOT RETAINED pour [M-H]-)',
          'NOT RETAINED' not in journal)
    rows = lire_master(B.MASTER_CSV)
    mh = [r for r in rows if abs(float(r['measured_mz']) - 609.1461)
          < 0.001] if rows and rows[0].get('measured_mz') else []
    check("S1 : master 2 lignes mesurées (2 adduits)", len(rows) == 2)
    check("S1 : [M-H]- présent", len(mh) == 1)
    if mh:
        r = mh[0]
        check("S1 : [M-H]- RT = 10.06 (pic UV ré-ancré, offset mesuré 9,5 s)", r['RT_min'] == "10.06")
        check("S1 : [M-H]- RT_ms = 10.06", r['RT_ms_min'] == "10.06")
        check("S1 : [M-H]- RT_source = UV", r['RT_source'] == "UV")
        check("S1 : [M-H]- erreur ppm < 0.05 (float32)",
              abs(float(r['error_ppm'])) < 0.05)
        check("S1 : [M-H]- RI interpolé = 869 (ancrages 800@8, 900@11, RT 10,06)",
              r["RI"] == "869")
        check("S1 : [M-H]- pureté UV = 100.0 %",
              r['uv_purity_pct'] == "100.0")
        check("S1 : [M-H]- qualité A", r['quality'] == "A")
        check("S1 : [M-H]- énergies 5-10;10-20;20-40;30-60",
              r["ms2_energies_eV"] == "5-10;10-20;20-40;30-60")
        check("S1 : [M-H]- uv_lambda_max = 280",
              r["uv_lambda_max"] == "280")
        check('S1 : [M-H]- uv_fichier ABSENTE (column supprimée)',
              "uv_fichier" not in r)
        check("S1 : feature_id master enrichi = "
              "153-18-4_NEG_28994_[M-H]-",
              r["feature_id"] == "153-18-4_NEG_28994_[M-H]-")
        check("S1 : [M-H]- ms_sature = non", r['ms_saturated'] == 'no')
    hcoo = [r for r in rows if r.get('measured_mz')
            and abs(float(r['measured_mz']) - 655.1511) < 0.001]
    check("S1 : [M+HCOO]- mesuré à 655.1511", len(hcoo) == 1)
    blocs = blocs_mgf(B.MGF_SORTIE)
    check("S1 : MGF = 10 blocs (2 adduits x 4 énergies + composites)",
          len(blocs) == 11)   # split -> 1 vide + 10 blocs
    txt = open(B.MGF_SORTIE, encoding="utf-8").read()
    check("S1 : MGF FEATURE_ID par énergie "
          "(CAS_POL_analyse_ADDUIT_FENÊTRE)",
          "FEATURE_ID=153-18-4_NEG_28994_[M-H]-_5-10" in txt
          and "FEATURE_ID=153-18-4_NEG_28994_[M-H]-_30-60" in txt
          and "FEATURE_ID=153-18-4_NEG_28994_[M+HCOO]-_5-10" in txt)
    check("S1 : MGF bloc composite (1 par adduit)",
          "FEATURE_ID=153-18-4_NEG_28994_[M-H]-_composite" in txt
          and "FEATURE_ID=153-18-4_NEG_28994_[M+HCOO]-_composite"
          in txt)
    check("S1 : MGF PEPMASS distingue les adduits",
          "PEPMASS=609.1461" in txt and "PEPMASS=655.1511" in txt)
    check("S1 : MGF SCANS= rempli",
          all(re.search(r"SCANS=\d", b) for b in blocs[1:]))
    check("S1 : MGF ION= + CAS= + INSTRUMENT=",
          "ION=[M-H]-" in txt and "CAS=153-18-4" in txt
          and "INSTRUMENT=Bruker impact II Q-ToF, ESI, CID" in txt)
    check("S1 : banque_uv.mgf écrit (1 bloc COMPOUND)",
          os.path.exists(B.UV_MGF)
          and "FEATURE_ID=153-18-4" in open(
              B.UV_MGF, encoding="utf-8").read()
          and "LMAX=280" in open(B.UV_MGF, encoding="utf-8").read())
    check("S1 : journal Calibrant (3 clusters)",
          re.search(r"Calibrant .+ \[NEG\]: 3 clusters", journal)
          is not None)
    check("S1 : PAS d'alerte dérive du calibrant",
          'CALIBRANT DRIFT' not in con)
    check("S1 : RUN 1/1 unique",
          set(re.findall(r"RUN (\d+)/(\d+)", con)) == {("1", "1")})
    check("S1 : entête UV/DAD chrom AUTO 1/10 (défaut) / pureté auto",
          any('UV/DAD      : reference chrom auto (1/10);'
              ' purity: auto' in l for l in bandeau_entete(con)))


# ==================================================================
# S2 — uv_sans_standard : pic UV mais rien dans la fenêtre -> PAS de
# rescan
# ==================================================================
def sc_uv_sans_standard():
    titre("S2 — UV sans standard dans la fenêtre : RELECTURE MS "
          "COMPLÈTE (63e) ; ancien chemin NO rescan via la constante")
    d = scenario("uv_sans_standard")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, 15.5583333)
    scans = scans_ms1(g, [(MZ_MH, 15.5583333, 5000.0)],
                      calibrant=CAL_PICS)
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    con, err, journal = lancer(B, d)
    verifier_communs("S2", con, err, journal, n_std=1, n_fichiers=1)
    check("S2 : journal « no standard in ANY UV window ... -> "
          "COMPLETE MS re-reading » (63e)",
          'no standard in ANY UV window of' in journal
          and 'COMPLETE MS re-reading' in journal)
    check("S2 : journal « misleading major UV peak (rescan) -> RT "
          "pris sur le XIC »",
          'misleading major UV peak (rescan)' in journal
          and 'RT taken from the MS XIC' in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S2 : le standard HORS de toute fenêtre UV est quand même "
          "mesuré (RT 15.56 source MS, relecture complète)",
          len(rows) == 1 and rows[0].get("RT_min") == "15.56"
          and rows[0].get("RT_source") == "MS")
    # --- ancien chemin : RESCAN_COMPLET = False -> NO rescan
    d = scenario("uv_sans_standard_norescan")
    configurer(B, d)
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    B.RESCAN_COMPLET = False
    try:
        con, err, journal = lancer(B, d)
    finally:
        B.RESCAN_COMPLET = True
    verifier_communs("S2b", con, err, journal, n_std=0, n_fichiers=1)
    check("S2b : RESCAN_COMPLET False -> console « NO rescan » "
          "conservé",
          'no standard in the UV window of' in con
          and 'NO rescan' in con)
    check("S2b : journal « NO rescan (the major UV peak is the "
          "référence) »",
          'NO rescan (the major UV peak is the reference)'
          in journal)
    check("S2b : PAS de MGF (rien détecté)",
          not os.path.exists(B.MGF_SORTIE))
    check("S2b : PAS de banque_uv.mgf",
          not os.path.exists(B.UV_MGF))
    rows = lire_master(B.MASTER_CSV)
    check("S2b : master non mesuré (aucune ligne mz_mesure)",
          all(not (r.get('measured_mz') or "").strip() for r in rows))
    check("S2b : ligne RUN explicite « 0 standard DETECTED: 11 "
          "target(s) searched, none found — see the report » "
          "(69e : périmètre complet NEG)",
          re.search(r"RUN 1/1: .+ — 0 standard DETECTED: "
                    r"11 target\(s\) searched, none found"
                    r" — see the report$", con, re.MULTILINE)
          is not None)


# ==================================================================
# S3 — sans_uv_alerte : pas d'UV -> lecture MS COMPLETE, RT sur XIC
# ==================================================================
def sc_sans_uv_alerte():
    titre("S3 — sans UV : lecture MS complète, RT sur le XIC")
    d = scenario("sans_uv_alerte")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    con, err, journal = lancer(B, d)
    verifier_communs("S3", con, err, journal, n_std=1)
    check('S3 : console « ! NO UV chromatogram »',
          'NO UV chromatogram' in con)
    check('S3 : console « -> COMPLETE MS reading (le RT sera pris sur '
          "le XIC) »",
          'COMPLETE MS reading (RT will be taken from the XIC)' in con)
    check('S3 : console « expected UV : UV/chrom/... »',
          'expected UV: UV/chrom/' in con)
    rows = lire_master(B.MASTER_CSV)
    check("S3 : master 1 ligne mesurée", len(rows) == 1)
    if rows:
        r = rows[0]
        check("S3 : RT_source = MS", r['RT_source'] == "MS")
        check("S3 : RT = 10.06 (XIC)", r['RT_min'] == "10.06")
        check("S3 : RT_ms = 10.06", r['RT_ms_min'] == "10.06")
        check("S3 : RI vide (aucune ancre)", r["RI"] == "")
        check("S3 : pureté vide (pas d'UV)", r['uv_purity_pct'] == "")
    check('S3 : console ATTENTION « aucun RI standard (fichier '
          "'parabens') dans le dossier »",
          "WARNING: no RI standard ('parabens' file) in"
          in con)


# ==================================================================
# S4 — adduit_hors_fenetre : leurre non décodé (fenêtre ciblée)
# ==================================================================
def sc_adduit_hors_fenetre():
    titre("S4 — adduit hors fenêtre UV : non décodé, standard seul")
    d = scenario("adduit_hors_fenetre")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0),
                          (MZ_HCOO, 15.5583333, 3500.0)],
                      calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0, 60.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    con, err, journal = lancer(B, d)
    verifier_communs("S4", con, err, journal, n_std=1)
    rows = lire_master(B.MASTER_CSV)
    check("S4 : master 1 seule ligne ([M-H]-)", len(rows) == 1)
    if rows:
        check("S4 : [M-H]- mesuré à 609.1461",
              abs(float(rows[0]['measured_mz']) - 609.1461) < 0.001)
        check("S4 : RT = 10.06 (UV ré-ancré)", rows[0]['RT_min'] == "10.06")
    check('S4 : PAS de « NOT RETAINED » (leurre jamais décodé)',
          'NOT RETAINED' not in journal)
    check("S4 : ligne RUN « — 1 standard(s) »",
          re.search(r"RUN 1/1 : .+ — 1 standard\(s\)$", con,
                    re.MULTILINE) is not None)


# ==================================================================
# S5 — adduit_rejete : sans UV, leurre plus intense -> NON RETENU
# ==================================================================
def sc_adduit_rejete():
    titre("S5 — adduit rejeté : leurre plus intense que le vrai pic")
    d = scenario("adduit_rejete")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0),
                          (MZ_HCOO, 15.5583333, 9000.0)],
                      calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0, 60.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    ecrire_parabens_ri(d)
    con, err, journal = lancer(B, d)
    verifier_communs("S5", con, err, journal, n_std=1)
    check('S5 : journal « NOT RETAINED » pour [M+HCOO]-',
          '[M+HCOO]- NOT RETAINED' in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S5 : master 1 ligne ([M-H]- seul)", len(rows) == 1)
    if rows:
        check("S5 : RT = 10.06 (XIC, sans UV)",
              rows[0]['RT_min'] == "10.06")
        check("S5 : RT_source = MS", rows[0]['RT_source'] == "MS")
        check("S5 : RI = 869 (XIC 10.058 entre 800@8 et 900@11)",
              rows[0]["RI"] == "869")


# ==================================================================
# S6 — un_seul_standard + parabène SANS UV (repli scan complet)
# ==================================================================
def sc_un_seul_standard():
    titre('S6 — 1 standard + 1 RI standard SANS UV : repli scan complet')
    d = scenario("un_seul_standard")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_GE4_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0, 60.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    # étalon RI sans UV : 2 scans MS1 VIDES -> repli scan complet
    pb = "parabens_std_NEG_SEQ01.mzXML"
    vides = [{"num": 1, "ms_level": 1, "polarity": "-",
              "rt_min": 1.0, "peaks": []},
             {"num": 2, "ms_level": 1, "polarity": "-",
              "rt_min": 2.0, "peaks": []}]
    ecrire_mzxml(os.path.join(d, pb), vides)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    con, err, journal = lancer(B, d)
    verifier_communs("S6", con, err, journal, n_std=1)
    bandeau = "\n".join(bandeau_entete(con))
    check('S6 : en-tête « + 1 RI standard(s) (parabens) IN ADDITION des '
          "standards »",
          '+ 1 RI standard(s) (parabens) IN ADDITION to the standards'
          in bandeau)
    check('S6 : en-tête « -> RI anchors measured on this run »',
          'RI anchors measured on this run' in bandeau)
    check('S6 : PLUS JAMAIS « dont N standard(s) »',
          re.search('dont \\d+ standard', con) is None)
    check("S6 : journal « etalons RI (paraben) EN PLUS des "
          "standards : 1 »",
          'RI standards (paraben) IN ADDITION to standards: 1' in journal)
    check('S6 : progression « RI STANDARDS 1/1 »',
          'RI STANDARDS 1/1' in con)
    check('S6 : 0 anchor(s) (standard vide, repli complet sans erreur)',
          re.search('RI STANDARDS 1/1: .+ — 0 anchor\\(s\\)', con)
          is not None)
    check('S6 : PAS de « targeted MS reading » (repli scan complet)',
          'peak(s) UV -> TARGETED MS reading' not in journal)
    check("S6 : RUN 1/1 pour le standard SEUL (parabène pas un run)",
          set(re.findall(r"RUN (\d+)/(\d+)", con)) == {("1", "1")})
    rows = lire_master(B.MASTER_CSV)
    check("S6 : master 1 ligne mesurée", len(rows) == 1)
    if rows:
        check("S6 : standard RT = 10.06 (UV ré-ancré)", rows[0]['RT_min']
              == "10.06")
        check("S6 : RI vide (aucune ancre)", rows[0]["RI"] == "")


# ==================================================================
# S7 — na_ms2_zappe : [M+Na]+ détecté mais MS2 zappés
# ==================================================================
def sc_na_ms2_zappe():
    titre("S7 — [M+Na]+ : MS2 zappés, qualité B + note, MS1 gardé")
    d = scenario("na_ms2_zappe")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_POS_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_H, MU_MS, 3000.0),
                          (MZ_NA, MU_MS, 5000.0)], pol="+",
                     calibrant=[(m, 1000.0)
                                for m in B.generer_masses_reference()
                                ["POS"][:3]])
    scans += scans_ms2(MU_MS, "%.6f" % MZ_H, (10.0, 20.0, 40.0, 60.0),
                       pol="+", num0=len(scans))
    scans += scans_ms2(MU_MS, "%.6f" % MZ_NA, (10.0, 20.0, 40.0, 60.0),
                       pol="+", num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master(
        pol="POS", adduits="[M+H]+;[M+Na]+")])
    con, err, journal = lancer(B, d)
    verifier_communs("S7", con, err, journal, n_std=1)
    rows = lire_master(B.MASTER_CSV)
    check("S7 : master 2 lignes (POS, 2 adduits)", len(rows) == 2)
    na = [r for r in rows if r.get('measured_mz')
          and abs(float(r['measured_mz']) - 633.1426) < 0.001]
    h = [r for r in rows if r.get('measured_mz')
         and abs(float(r['measured_mz']) - 611.1607) < 0.001]
    check("S7 : [M+Na]+ mesuré à 633.1426 (MS1 conservé)",
          len(na) == 1)
    if na:
        check("S7 : [M+Na]+ qualité B (C masqué)", na[0]['quality']
              == "B")
        check('S7 : [M+Na]+ note « MS2 skipped for [M+Na]+ »',
              'MS2 skipped for [M+Na]+' in (na[0].get("notes") or ""))
        check("S7 : [M+Na]+ ms2_nb_fragments = 0",
              na[0]['ms2_fragment_count'] == "0")
    check("S7 : [M+H]+ mesuré, qualité A", len(h) == 1
          and h[0]['quality'] == "A")
    txt = open(B.MGF_SORTIE, encoding="utf-8").read()
    check("S7 : MGF : AUCUN bloc [M+Na]+",
          "ION=[M+Na]+" not in txt)
    check("S7 : MGF : 5 blocs [M+H]+ (4 énergies + composite)",
          txt.count("ION=[M+H]+") == 5)


# ==================================================================
# S8 — bruit_temps_mort : spikes temps mort + pics d'un scan ignorés
# ==================================================================
def sc_bruit_temps_mort():
    titre("S8 — bruit du temps mort et pics mono-scan ignorés")
    d = scenario("bruit_temps_mort")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    especes = [(MZ_MH, MU_MS, 5000.0)]
    scans = scans_ms1(g, especes, calibrant=CAL_PICS)
    # spikes : temps mort (0.1583) + pics d'UN seul scan plus intenses
    for t_spike, h in ((0.1583333, 20000.0), (5.0583333, 9000.0),
                       (12.3583333, 8000.0)):
        scans.append({"num": len(scans) + 1, "ms_level": 1,
                      "polarity": "-", "rt_min": t_spike,
                      "peaks": [(MZ_MH, h)]})
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0, 60.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    con, err, journal = lancer(B, d)
    verifier_communs("S8", con, err, journal, n_std=1)
    rows = lire_master(B.MASTER_CSV)
    check("S8 : master 1 ligne (bruit ignoré)", len(rows) == 1)
    if rows:
        check("S8 : RT = 10.06 (le vrai pic, pas un spike)",
              rows[0]['RT_min'] == "10.06")
        check("S8 : RT_source = MS", rows[0]['RT_source'] == "MS")
    check("S8 : PAS de dérive faussée par le spike temps mort",
          'CALIBRANT DRIFT' not in con)


# ==================================================================
# S9 — baseline_solvant : 254 = rampe sans maximum -> repli somme
# ==================================================================
def sc_baseline_solvant():
    titre('S9 — baseline 254 nm (rampe) : repli sur la sum of traces')
    d = scenario("baseline_solvant")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0, 60.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    g_uv = grille(0.0, 20.0, 0.05, MU_UV)
    traces = {
        254: [(t, 0.0025 * t) for t in g_uv],          # RAMPE pure
        360: [(t, gauss(t, MU_UV, 0.15, 0.5)) for t in g_uv],
    }
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0], traces)
    # AUTO est le DÉFAUT depuis ce tour : ce scénario teste le repli
    # « somme des traces » du chemin NON-AUTO -> AUTO forcé à False
    old_auto = B.UV_CHROM_AUTO
    B.UV_CHROM_AUTO = False
    try:
        con, err, journal = lancer(B, d)
    finally:
        B.UV_CHROM_AUTO = old_auto
    verifier_communs("S9", con, err, journal, n_std=1)
    check('S9 : journal major peak « (chrom sum of traces) »',
          'UV peak of the major compound at 10.000 min '
          '(chrom sum of traces)' in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S9 : master 1 ligne", len(rows) == 1)
    if rows:
        check("S9 : RT = 10.06 (UV via somme, ré-ancré)", rows[0]['RT_min']
              == "10.06")
        check("S9 : RT_source = UV", rows[0]['RT_source'] == "UV")


# ==================================================================
# S10 — chrom_280 : boumbe 254 nm perd contre la trace 280 nm
# ==================================================================
def sc_chrom_280():
    titre("S10 — chrom 280 : boumbe de solvant 254 nm ignorée")
    d = scenario("chrom_280")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0, 60.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    g_uv = grille(0.0, 20.0, 0.05, MU_UV)
    traces = {
        254: [(t, gauss(t, 1.4416667, 0.15, 1.5)) for t in g_uv],
        280: [(t, gauss(t, MU_UV, 0.15, 1.0)) for t in g_uv],
    }
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0], traces)
    con, err, journal = lancer(B, d)
    verifier_communs("S10", con, err, journal, n_std=1)
    check('S10 : journal major peak « (chrom 280 nm) »',
          'UV peak of the major compound at 10.000 min (chrom 280 nm)'
          in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S10 : master 1 ligne", len(rows) == 1)
    if rows:
        check("S10 : RT = 10.06 (280 nm ré-ancré, PAS la boumbe 254 à 1,5)",
              rows[0]['RT_min'] == "10.06")


# ==================================================================
# S11 — purete_lambdas + pureté en % : [280,320] configurées vs auto
# ==================================================================
def sc_purete_lambdas():
    titre("S11 — pureté UV en % : lambdas paramétrables vs auto")
    g_uv = grille(0.0, 20.0, 0.05, MU_UV)

    def traces():
        return {
            254: [(t, gauss(t, MU_UV - 0.1, 0.08, 1.0)
                   + gauss(t, MU_UV + 0.1, 0.08, 1.0)) for t in g_uv],
            280: [(t, gauss(t, MU_UV, 0.15, 1.0)) for t in g_uv],
            320: [(t, gauss(t, MU_UV, 0.15, 0.8)) for t in g_uv],
        }

    def fixtures(d):
        fic = ("153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994"
               ".mzXML")
        g = grille(0.05, 20.0, 0.1, MU_MS)
        scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)],
                          calibrant=CAL_PICS)
        ecrire_mzxml(os.path.join(d, fic), scans)
        ecrire_master(B.MASTER_CSV, [ligne_master()])
        ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                     traces())

    # --- run A : PURETE_LAMBDAS = [280, 320] -> pureté 100.0 %
    dA = scenario("purete_lambdas_A")
    configurer(B, dA)
    fixtures(dA)
    B.PURETE_LAMBDAS = [280, 320]
    try:
        conA, errA, journalA = lancer(B, dA)
    finally:
        B.PURETE_LAMBDAS = []
    check("S11A : run sans erreur", errA is None)
    check('S11A : en-tête « purity: 280/320 »',
          any("purity: 280/320" in l for l in bandeau_entete(conA)))
    rowsA = lire_master(B.MASTER_CSV)
    check("S11A : pureté UV = 100.0 % (lambdas configurées)",
          rowsA and rowsA[0]['uv_purity_pct'] == "100.0")
    xmlA = feuille_xlsx(B.SYNTHESE_XLSX)
    check("S11A : PAS de note « pureté UV ... % » dans le xlsx",
          "UV purity" not in xmlA)
    # --- run B : auto -> 254 (la plus absorbante) -> pureté < 95 %
    dB = scenario("purete_lambdas_B")
    configurer(B, dB)
    fixtures(dB)
    conB, errB, journalB = lancer(B, dB)
    check("S11B : run sans erreur", errB is None)
    check('S11B : en-tête « purity: auto »',
          any("purity: auto" in l for l in bandeau_entete(conB)))
    rowsB = lire_master(B.MASTER_CSV)
    check("S11B : pureté UV < 95 % (auto = 2 plus absorbantes : 254/280)",
          rowsB and 0.0 <= float(rowsB[0]['uv_purity_pct']) < 95.0)
    xmlB = feuille_xlsx(B.SYNTHESE_XLSX)
    check("S11B : synthèse simplifiée : « pureté UV » ABSENTE "
          "du xlsx (le détail reste dans le master)",
          "UV purity" not in xmlB)


# ==================================================================
# S12 — dad_cube_280 : mode natif mocké, cube DAD lu dans le .d
# ==================================================================
def sc_dad_cube_280():
    titre("S12 — cube DAD 280 nm lu DIRECTEMENT dans le .d (natif)")
    d = scenario("dad_cube_280")
    configurer(B, d)
    natif = os.path.join(d, "native_data")
    os.makedirs(natif)
    nom_d = ("153-18-4_10ugmL_Eau-MeOH_NEG_10uL_GE4_1_28994")
    dp = os.path.join(natif, nom_d + ".d")
    os.makedirs(dp)
    # --- cube DAD factice : 201 lambdas (200..400), pas 0,5 s
    lams = [float(l) for l in range(200, 401)]
    n_lam = len(lams)
    axes = struct.pack("<%dd" % n_lam, *lams)
    con_sql = __import__("sqlite3").connect(
        os.path.join(dp, "chromatography-data.sqlite"))
    cur = con_sql.cursor()
    cur.execute("CREATE TABLE SpectrumSources (Id INTEGER, "
                "Description TEXT, XAxis BLOB)")
    cur.execute("INSERT INTO SpectrumSources VALUES (1, 'DAD', ?)",
                (axes,))
    cur.execute("CREATE TABLE Spectra (Time REAL, Source INTEGER, "
                "Intensities BLOB)")

    def profil(lam):
        return (0.02 + 1.0 * gauss(lam, 280, 6)
                + 0.65 * gauss(lam, 320, 6))

    prof = [profil(l) for l in lams]
    t_pic = MU_UV * 60.0          # 594 s (le pic UV mène de 0,1 min)
    t_bump = 90.0                 # boumbe de solvant à 1,5 min
    for k in range(2401):
        t = 0.5 * k
        a_pic = gauss(t, t_pic, 12.0)
        a_bump = gauss(t, t_bump, 12.0)
        vals = [prof[i] * a_pic
                + (1.5 * gauss(lams[i], 254, 6)) * a_bump
                for i in range(n_lam)]
        cur.execute("INSERT INTO Spectra VALUES (?, 1, ?)",
                    (t, struct.pack("<%df" % n_lam, *vals)))
    con_sql.commit()
    con_sql.close()
    # --- scans MS factices (mock de iterer_scans_baf)
    g = grille(0.05, 20.0, 0.1, MU_MS)

    def scans_mock(dossier_d, avancement=None, fenetre=None, ms1_seul=False):
        num = 0
        for t in g:
            if not B.dans_fenetre(t, fenetre):
                continue
            num += 1
            peaks = ([(MZ_MH, 5000.0 * gauss(t, MU_MS, 0.1))]
                     if 5000.0 * gauss(t, MU_MS, 0.1) > 1.0 else [])
            if 0.10 <= t <= 0.25:
                peaks = peaks + CAL_PICS
            yield {"num": num, "ms_level": 1, 'polarity': "NEG",
                   "rt_min": t, "collision_energy": None,
                   "activation": None, "window": None,
                   "precursor_mz": None, "precursor_charge": None,
                   "peaks": peaks}
        for ce in (10.0, 20.0, 40.0, 60.0):
            if ms1_seul:
                continue
            yield {"num": 1000 + int(ce), "ms_level": 2,
                   'polarity': "NEG", "rt_min": MU_MS,
                   "collision_energy": ce, "activation": "CID",
                   "window": 4.0, "precursor_mz": MZ_MH,
                   "precursor_charge": 1,
                   "peaks": [(150.1 + 50.0 * i, 900.0 - 40.0 * i)
                             for i in range(8)]}

    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-")])
    # --- patches du mode natif ; AUTO forcé à False : ce scénario
    # teste le chrom de référence 280 IMPOSÉ depuis le cube (le
    # chemin AUTO du cube l'est en S0/S25)
    orig = (B.installer_pybaf2sql, B.trouver_dossiers_baf,
            B.iterer_scans_baf, B.DOSSIER_BAF, B.UV_CHROM_AUTO)
    try:
        B.installer_pybaf2sql = lambda: True
        B.trouver_dossiers_baf = lambda cible=None: {nom_d: dp}
        B.iterer_scans_baf = scans_mock
        B.DOSSIER_BAF = natif
        B.UV_CHROM_AUTO = False
        con, err, journal = lancer(B, d)
    finally:
        (B.installer_pybaf2sql, B.trouver_dossiers_baf,
         B.iterer_scans_baf, B.DOSSIER_BAF, B.UV_CHROM_AUTO) = orig
    verifier_communs("S12", con, err, journal, n_std=1, natif=True)
    check('S12 : journal « Native MS : 1 .d folder(s) »',
          'Native MS: 1 .d folder(s) in' in journal)
    check('S12 : journal « .d folders processed (Native MS) : 1 »',
          '.d folders processed (native MS): 1' in journal)
    check("S12 : journal « cube DAD (...28994.d) : 4 trace(s) @ "
          "254/280/320/360 nm »",
          "DAD cube (%s.d): 4 trace(s) @ 254/280/320/360 nm"
          % nom_d in journal)
    check('S12 : journal major peak 280 nm à 10.000 min',
          'UV peak of the major compound at 10.000 min (chrom 280 nm)'
          in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S12 : master 1 ligne", len(rows) == 1)
    if rows:
        r = rows[0]
        check("S12 : RT = 10.06 (cube 280 nm, ré-ancré)", r['RT_min'] == "10.06")
        check("S12 : RT_source = UV", r['RT_source'] == "UV")
        check("S12 : pureté UV = 100.0 %",
              r['uv_purity_pct'] == "100.0")
        check("S12 : uv_lambda_max = 280;320 (spectre du cube)",
              r["uv_lambda_max"] == "280;320")
        check('S12 : uv_fichier ABSENTE (column supprimée)',
              "uv_fichier" not in r)
        check("S12 : feature_id master enrichi = "
              "153-18-4_NEG_28994_[M-H]- (fichier .d)",
              r["feature_id"] == "153-18-4_NEG_28994_[M-H]-")
        check("S12 : qualité A", r['quality'] == "A")
    check("S12 : journal « lambda_max = 280;320 »",
          "lambda_max = 280;320" in journal)
    check("S12 : banque_uv.mgf LMAX=280;320, ACQUISITION = le .d",
          os.path.exists(B.UV_MGF)
          and "LMAX=280;320" in open(B.UV_MGF, encoding="utf-8").read()
          and ("ACQUISITION=%s.d" % nom_d)
          in open(B.UV_MGF, encoding="utf-8").read())
    check("S12 : MGF 5 blocs [M-H]-",
          open(B.MGF_SORTIE, encoding="utf-8").read()
          .count("ION=[M-H]-") == 5)


# ==================================================================
# S13 — double-clic : tout est ancré au dossier du script (cwd≠)
# ==================================================================
def sc_double_clic():
    titre("S13 — double-clic : sorties ancrées au dossier du script")
    d = scenario("double_clic")
    copie = os.path.join(d, 'standards_bank_extraction.py')
    shutil.copyfile(SCRIPT, copie)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0, 60.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(os.path.join(d, 'standards_bank_master.csv'),
                  [ligne_master()])
    os.makedirs(os.path.join(d, "UV", "chrom"))
    ecrire_chrom(os.path.join(d, "UV", "chrom"),
                 os.path.splitext(fic)[0], traces_uv_std())
    spec2 = importlib.util.spec_from_file_location("banque2", copie)
    B2 = importlib.util.module_from_spec(spec2)
    sys.modules["banque2"] = B2
    spec2.loader.exec_module(B2)
    # AUCUN réseau dans le harnais : la copie B2 n'est pas passée
    # par configurer() -> sans cela, enrichir_librairie tourne
    # VRAIMENT (téléchargements MassBank/GNPS + MoNA REST) dès que
    # l'environnement a un accès réseau.
    B2.ENRICHIR_LIBRAIRIE = False
    # capture journal pour B2 aussi
    cap2 = {}
    orig2 = B2.supprimer_journal

    def sup2():
        try:
            with open(B2.JOURNAL_TXT, "r", encoding="utf-8") as f:
                cap2["txt"] = f.read()
        except (OSError, ValueError):
            pass
        orig2()

    B2.supprimer_journal = sup2
    cwd_avant = os.getcwd()
    ailleurs = tempfile.mkdtemp(prefix="cwd_test_")
    os.chdir(ailleurs)
    try:
        con, err, journal = lancer(B2, None, capture=cap2)
    finally:
        os.chdir(cwd_avant)
        shutil.rmtree(ailleurs, ignore_errors=True)
        del sys.modules["banque2"]
    # verifier_communs lit B.MASTER_CSV / B.RAPPORT_MD /
    # B.JOURNAL_TXT (ancrés au DOSSIER DU SCRIPT = racine) : la
    # copie B2 écrit dans SON dossier (d) — B est redirigé vers d
    # le temps des checks (les anciens fichiers racine ne sont
    # PAS garantis après un reset d'environnement).
    master_vrai, rapport_vrai = B.MASTER_CSV, B.RAPPORT_MD
    journal_vrai = B.JOURNAL_TXT
    B.MASTER_CSV = os.path.join(d, 'standards_bank_master.csv')
    B.RAPPORT_MD = os.path.join(d, 'standards_bank_report.md')
    B.JOURNAL_TXT = os.path.join(d, 'journal_extraction.txt')
    verifier_communs("S13", con, err, journal, n_std=1)
    B.MASTER_CSV, B.RAPPORT_MD = master_vrai, rapport_vrai
    B.JOURNAL_TXT = journal_vrai
    check('S13 : journal « mzXML/mzML files detected: 1 » '
          '(message étendu aux mzML, 72e)',
          'mzXML/mzML files detected: 1' in (journal or ""))
    check("S13 : master amendé DANS le dossier du script (pas du cwd)",
          os.path.exists(os.path.join(d, 'standards_bank_master.csv')))
    rows = lire_master(os.path.join(d, 'standards_bank_master.csv'))
    check("S13 : master mesuré (mz 609.1461)",
          rows and rows[0].get('measured_mz') == "609.1461")
    check("S13 : MGF dans le dossier du script",
          os.path.exists(os.path.join(d, 'standards_bank_ms.mgf')))
    check("S13 : RIEN écrit dans le dossier de lancement (cwd)",
          not os.path.exists(os.path.join(ailleurs,
                                          'standards_bank_ms.mgf')))
    check("S13 : en-tête Master lu et amendé",
          any("Master      : standards_bank_master.csv"
              in l for l in bandeau_entete(con)))
    check("S13 : xlsx synthèse dans le dossier du script",
          os.path.exists(os.path.join(
              d, 'standards_bank_summary.xlsx')))


# ==================================================================
# S14 — parabens_uv_cible : étalons RI lus UV d'abord -> MS ciblé
# ==================================================================
def sc_parabens_uv_cible():
    titre('S14 — RI standards : pics UV -> targeted MS reading, ancrages')
    d = scenario("parabens_uv_cible")
    configurer(B, d)
    # --- standard NEG sans séquence (repli ancrages parabènes SEQ01)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_GE4_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0),
                          (MZ_HCOO, MU_MS, 3500.0)],
                      calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0, 60.0),
                       num0=len(scans))
    scans += scans_ms2(MU_MS, "%.6f" % MZ_HCOO,
                       (10.0, 20.0, 40.0, 60.0), num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    # --- étalon RI : 6 étalons + 1 leurre à 9,0 min (hors fenêtres)
    pb = "parabens_std_NEG_SEQ01.mzXML"
    trs = [2.6, 5.8, 8.0, 11.0, 13.0, 15.0]
    especes = [(B.masse_theorique(m, "[M-H]-"), t, 4000.0)
               for (_n, m, _r), t in zip(B.ETALONS_RI, trs)]
    especes.append((B.masse_theorique(180.07864, "[M-H]-"),
                    9.0, 3000.0))    # leurre propyl hors fenêtres UV
    gp = grille(0.0, 20.0, 0.1, 0.0)
    scans_pb = scans_ms1(gp, especes, calibrant=CAL_PICS)
    ecrire_mzxml(os.path.join(d, pb), scans_pb)
    # UV du parabène : 6 gaussiennes, pics à RT_ms - 0,1 min
    g_uv = grille(0.0, 20.0, 0.05, trs[0] - 6.0 / 60.0)
    hauteurs = [1.0, 0.9, 1.1, 1.0, 0.95, 1.05]
    traces_pb = {
        280: [(t, sum(gauss(t, mu - 6.0 / 60.0, 0.15, h)
                      for mu, h in zip(trs, hauteurs))) for t in g_uv],
        320: [(t, 0.5 * sum(gauss(t, mu - 6.0 / 60.0, 0.15, h)
                            for mu, h in zip(trs, hauteurs)))
              for t in g_uv],
    }
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(pb)[0], traces_pb)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    con, err, journal = lancer(B, d)
    verifier_communs("S14", con, err, journal, n_std=1)
    bandeau = "\n".join(bandeau_entete(con))
    check('S14 : en-tête « + 1 RI standard(s) (parabens) IN ADDITION des '
          "standards »",
          '+ 1 RI standard(s) (parabens) IN ADDITION to the standards'
          in bandeau)
    check("S14 : journal « etalons RI (paraben) EN PLUS : 1 »",
          'RI standards (paraben) IN ADDITION to standards: 1' in journal)
    check('S14 : journal « 6 peak(s) UV -> TARGETED MS1-ONLY reading '
          "sur les pics (± 0.75 min) »",
          'RI standards (%s): 6 UV peak(s) -> TARGETED on the '
          "peaks (± 0.75 min) MS1-ONLY reading" % pb in journal)
    check('S14 : console progression « RI STANDARDS 1/1 »',
          'RI STANDARDS 1/1' in con)
    check('S14 : console « — 6 anchor(s) »',
          re.search('RI STANDARDS 1/1: .+ — 6 anchor\\(s\\)', con)
          is not None)
    check("S14 : journal ancrages RI=600 @ 2.600 min",
          "RI=600 @ 2.600 min" in journal)
    check("S14 : journal ancrages RI=800 @ 8.000 min",
          "RI=800 @ 8.000 min" in journal)
    check("S14 : journal ancrages RI=1100 @ 15.000 min",
          "RI=1100 @ 15.000 min" in journal)
    check("S14 : leurre 9,0 min PAS décodé (RI=1000 @ 9.000 absent)",
          "RI=1000 @ 9.000 min" not in journal)
    check("S14 : journal repli séquence « ancrages parabenes de "
          "'SEQ01' utilises »",
          "parabens anchors of 'SEQ01' used" in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S14 : master 2 lignes", len(rows) == 2)
    mh = [r for r in rows if r.get('measured_mz')
          and abs(float(r['measured_mz']) - 609.1461) < 0.001]
    if mh:
        r = mh[0]
        check("S14 : RI du standard = 869 (interpolation parabènes "
              "800@8 / 900@11)",
              r["RI"] == "869")
        check("S14 : RT = 10.06 (UV du standard ré-ancré)", r['RT_min']
              == "10.06")
        check("S14 : RT_source = UV", r['RT_source'] == "UV")
        check("S14 : pureté UV = 100.0 %", r['uv_purity_pct'] == "100.0")
        check("S14 : uv_lambda_max = 280 (reconstruit 3 traces)",
              r["uv_lambda_max"] == "280")
    else:
        check("S14 : [M-H]- mesuré", False)
    check('S14 : journal « UV spectrum rebuilt at the major peak : 3 '
          'wavelength(s) »',
          'UV spectrum rebuilt at the major peak: 3 wavelength(s)'
          in journal)
    check("S14 : RUN 1/1 (le parabène n'est pas un run standard)",
          set(re.findall(r"RUN (\d+)/(\d+)", con)) == {("1", "1")})
    check("S14 : MGF 10 blocs", len(blocs_mgf(B.MGF_SORTIE)) == 11)


# ==================================================================
# S15 — cas_par_fichier : 1 fichier = 1 composé (CAS du nom), les
# autres composés détectés (impuretés) IGNORÉS
# ==================================================================
def sc_cas_par_fichier():
    titre("S15 — 1 fichier = 1 composé : impuretés d'autres composés "
          "ignorées")
    d = scenario("cas_par_fichier")
    configurer(B, d)
    mz_quer = B.masse_theorique(302.0427, "[M-H]-")   # ~301.0354
    # --- fichier A : rutine + IMPURETÉ quercétine PLUS INTENSE
    ficA = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scansA = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0),
                           (MZ_HCOO, MU_MS, 3500.0),
                           (mz_quer, MU_MS, 8000.0)],   # impureté !
                       calibrant=CAL_PICS)
    scansA += scans_ms2(MU_MS, "%.6f" % MZ_MH,
                        (10.0, 20.0, 40.0, 60.0), num0=len(scansA))
    scansA += scans_ms2(MU_MS, "%.6f" % MZ_HCOO,
                        (10.0, 20.0, 40.0, 60.0), num0=len(scansA))
    ecrire_mzxml(os.path.join(d, ficA), scansA)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(ficA)[0],
                 traces_uv_std())
    # --- fichier B : quercétine à 8,0 min + IMPURETÉ rutine
    ficB = "117-39-5_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28995.mzXML"
    muB_ms = 8.0 + 3.5 / 60.0
    gB = grille(0.05, 20.0, 0.1, muB_ms)
    scansB = scans_ms1(gB, [(mz_quer, muB_ms, 4000.0),
                            (MZ_MH, muB_ms, 9000.0)],  # impureté !
                       calibrant=CAL_PICS)
    scansB += scans_ms2(muB_ms, "%.6f" % mz_quer,
                        (10.0, 20.0, 40.0, 60.0), num0=len(scansB))
    ecrire_mzxml(os.path.join(d, ficB), scansB)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(ficB)[0],
                 traces_uv_std(mu_uv=8.0 - 6.0 / 60.0))
    # --- master : 2 molécules
    ecrire_master(B.MASTER_CSV, [ligne_master(),
                                  ligne_master(cas="117-39-5",
                                               masse="302.0427",
                                               adduits="[M-H]-",
                                               nom="quercetin")])
    con, err, journal = lancer(B, d)
    verifier_communs("S15", con, err, journal, n_std=2, n_fichiers=2)
    check('S15 : journal « expected compound (CAS from name) : 153-18-4 '
          '-> 11 target(s) » (69e : périmètre complet NEG)',
          'expected compound (CAS from name): 153-18-4 -> 11 target(s)'
          in journal)
    check('S15 : journal « 11 target(s) of OTHER compounds IGNORED '
          "(impuretés...) »",
          '11 target(s) of OTHER compounds IGNORED' in journal)
    check('S15 : journal « expected compound (CAS from name) : 117-39-5 '
          '-> 11 target(s) »',
          'expected compound (CAS from name): 117-39-5 -> 11 target(s)'
          in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S15 : master 3 lignes (2 rutine + 1 quercétine)", len(rows)
          == 3)
    faux_A = [r for r in rows
              if r["feature_id"].startswith("117-39-5_NEG_28995")
              and r.get('raw_file') == ficA]
    faux_B = [r for r in rows
              if r["feature_id"].startswith("153-18-4_NEG_28994")
              and r.get('raw_file') == ficB]
    check("S15 : PAS de ligne quercétine « mesurée » dans le fichier "
          "de la rutine",
          not faux_A)
    check("S15 : PAS de ligne rutine « mesurée » dans le fichier de "
          "la quercétine",
          not faux_B)
    rut = [r for r in rows
           if r["feature_id"].startswith("153-18-4_NEG_28994")]
    check("S15 : rutine mesurée 2x (2 adduits) depuis SON fichier",
          len(rut) == 2 and all(r['raw_file'] == ficA for r in rut))
    if rut:
        mh = [r for r in rut if abs(float(r['measured_mz'])
                                    - 609.1461) < 0.001]
        check("S15 : rutine [M-H]- RT = 10.06 (ré-ancré), qualité A, "
              "pureté 100.0 %",
              len(mh) == 1 and mh[0]['RT_min'] == "10.06"
              and mh[0]['quality'] == "A"
              and mh[0]['uv_purity_pct'] == "100.0")
    quer = [r for r in rows
            if r["feature_id"].startswith("117-39-5_NEG_28995")]
    check("S15 : quercétine mesurée 1x depuis SON fichier",
          len(quer) == 1 and quer[0]['raw_file'] == ficB)
    if quer:
        check("S15 : quercétine m/z = 301.0354, RT = 8.06 (ré-ancré), "
              "qualité A",
              abs(float(quer[0]['measured_mz']) - 301.0354) < 0.001
              and quer[0]['RT_min'] == "8.06"
              and quer[0]['quality'] == "A")
    check("S15 : RUN 1/2 puis RUN 2/2",
          set(re.findall(r"RUN (\d+)/(\d+)", con))
          == {("1", "2"), ("2", "2")})
    txt_mgf = open(B.MGF_SORTIE, encoding="utf-8").read()
    check("S15 : MGF 15 blocs (rutine 10 + quercétine 5)",
          txt_mgf.count("BEGIN IONS") == 15)
    check("S15 : PAS de bloc MGF pour l'impureté (quercétine dans le "
          "fichier A)",
          txt_mgf.count("CAS=117-39-5") == 5)   # seulement SON run
    uv_txt = open(B.UV_MGF, encoding="utf-8").read()
    check("S15 : banque_uv.mgf : 1 bloc par composé (2 blocs)",
          uv_txt.count("BEGIN COMPOUND") == 2
          and "FEATURE_ID=153-18-4" in uv_txt
          and "FEATURE_ID=117-39-5" in uv_txt)


# ==================================================================
# S16 — mgf_bruit : ions à l'intensité plancher (8) supprimés des MGF
# ==================================================================
def sc_mgf_bruit():
    titre('S16 — MGF : ions de bruit at floor intensity (8) '
          "supprimés")
    d = scenario("mgf_bruit")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    # MS2 : vrais fragments + plancher de bruit à 8.0 DANS TOUS les
    # scans (sans le filtre AVANT sommation, 4 scans -> faux 32.0)
    bruit = [(50.12, 8.0), (50.24, 8.0), (50.66, 8.0)]
    vrai = [(301.0354, 500.0), (609.1461, 3000.0)]
    for k, ce in enumerate((10.0, 20.0, 40.0, 60.0), 1):
        peaks = vrai + bruit + [(50.99, 9.0)]   # 9.0 = au-dessus -> gardé
        if ce == 40.0:
            peaks = peaks + [(51.17, 8.0)]      # bruit d'un seul scan
        scans.append({"num": len(scans) + k, "ms_level": 2,
                      "polarity": "-", "rt_min": MU_MS, "ce": ce,
                      "precursor": "%.6f" % MZ_MH, "peaks": peaks})
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-")])
    ecrire_ri_csv(B.RI_CSV, [["SEQ01", "NEG", "8.0", "800"],
                             ["SEQ01", "NEG", "11.0", "900"]])
    con, err, journal = lancer(B, d)
    verifier_communs("S16", con, err, journal, n_std=1)
    check('S16 : journal « MGF noise (rutine) : 13 ion(s) à '
          "l'intensité plancher »",
          'MGF noise (rutine): 13 ion(s) at floor intensity'
          in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S16 : master 1 ligne, RT = 10.06 (ré-ancré), qualité A",
          len(rows) == 1 and rows[0]['RT_min'] == "10.06"
          and rows[0]['quality'] == "A")
    txt = open(B.MGF_SORTIE, encoding="utf-8").read()
    check("S16 : MGF 5 blocs (4 énergies + composite)",
          txt.count("BEGIN IONS") == 5)
    check("S16 : MGF : AUCUNE ligne d'intensité 8.0",
          not re.search(r" 8\.0\n", txt))
    for mz_noise in ("50.12", "50.24", "50.66", "51.17"):
        check("S16 : MGF : m/z de bruit %s ABSENT (pas sommé en 16/24/"
              "32)" % mz_noise,
              mz_noise not in txt)
    check("S16 : MGF : ion à 9.0 GARDÉ (4 blocs énergie) et sommé en "
          "36.0 dans le composite",
          txt.count("50.9900 9.0") == 4
          and "50.9900 36.0" in txt)
    check("S16 : MGF : vrais fragments gardés (bins 0,01 Da : "
          "609.1500 + 301.0400)",
          "609.1500 3000.0" in txt and "301.0400 500.0" in txt
          and "609.1500 12000.0" in txt)   # composite : 4 x 3000
    check("S16 : MGF : chaque bloc = 3 ions (2 vrais + 1 à 9.0), "
          "zéro bruit",
          all(sum(1 for l in b.splitlines()
                  if re.match(r"^\d+\.\d{4} \d", l)) == 3
              for b in blocs_mgf(B.MGF_SORTIE) if b.strip()))


# ==================================================================
# S17 — paraben_pos : étalons RI POS détectés comme [M+H]+
# ==================================================================
def sc_paraben_pos():
    titre('S17 — RI standards POS : détection [M+H]+ (plus [M+Na]+)')
    d = scenario("paraben_pos")
    configurer(B, d)
    # --- standard POS SEQ01 (ancres RI = les parabènes POS)
    fic = "153-18-4_10ugmL_Eau-MeOH_POS_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    cal_pos = [(m, 1000.0)
               for m in B.generer_masses_reference()["POS"][:3]]
    scans = scans_ms1(g, [(MZ_H, MU_MS, 5000.0)], pol="+",
                      calibrant=cal_pos)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_H, (10.0, 20.0, 40.0, 60.0),
                       pol="+", num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    # --- étalon RI POS : 6 étalons en [M+H]+ (PARABEN_ADDUITS["POS"])
    pb = "parabens_std_POS_SEQ01.mzXML"
    trs = [2.6, 5.8, 8.0, 11.0, 13.0, 15.0]
    especes = [(B.masse_theorique(m, B.PARABEN_ADDUITS["POS"]),
                t, 4000.0)
               for (_n, m, _r), t in zip(B.ETALONS_RI, trs)]
    gp = grille(0.0, 20.0, 0.1, 0.0)
    scans_pb = scans_ms1(gp, especes, pol="+", calibrant=cal_pos)
    ecrire_mzxml(os.path.join(d, pb), scans_pb)
    g_uv = grille(0.0, 20.0, 0.05, trs[0] - 6.0 / 60.0)
    hauteurs = [1.0, 0.9, 1.1, 1.0, 0.95, 1.05]
    traces_pb = {
        280: [(t, sum(gauss(t, mu - 6.0 / 60.0, 0.15, h)
                      for mu, h in zip(trs, hauteurs))) for t in g_uv],
        320: [(t, 0.5 * sum(gauss(t, mu - 6.0 / 60.0, 0.15, h)
                            for mu, h in zip(trs, hauteurs)))
              for t in g_uv],
    }
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(pb)[0],
                 traces_pb)
    ecrire_master(B.MASTER_CSV, [ligne_master(pol="POS",
                                              adduits="[M+H]+")])
    con, err, journal = lancer(B, d)
    verifier_communs("S17", con, err, journal, n_std=1)
    check('S17 : console « — 6 anchor(s) » (standards POS trouvés '
          "en [M+H]+ — 0 avec l'ancien [M+Na]+)",
          re.search('RI STANDARDS 1/1: .+ — 6 anchor\\(s\\)', con)
          is not None)
    check('S17 : journal « 6 peak(s) UV -> TARGETED MS1-ONLY reading »',
          'RI standards (%s): 6 UV peak(s) -> TARGETED on the '
          "peaks (± 0.75 min) MS1-ONLY reading" % pb in journal)
    check("S17 : journal ancrage RI=600 @ 2.600 min",
          "RI=600 @ 2.600 min" in journal)
    check("S17 : journal ancrage RI=1100 @ 15.000 min",
          "RI=1100 @ 15.000 min" in journal)
    rows = lire_master(B.MASTER_CSV)
    mh = [r for r in rows if r.get('measured_mz')
          and abs(float(r['measured_mz']) - 611.1607) < 0.001]
    check("S17 : [M+H]+ mesuré (611.1607)", len(mh) == 1)
    if mh:
        check("S17 : RI du standard = 869 (interpolation parabènes "
              "POS 800@8 / 900@11)",
              mh[0]["RI"] == "869")
        check("S17 : RT = 10.06 (UV du standard ré-ancré)",
              mh[0]['RT_min'] == "10.06")


# ==================================================================
# S18 — adduit_tolerance : fenêtre adduits ± 0.5 min autour du pic UV
# ==================================================================
def sc_adduit_tolerance():
    titre("S18 — adduits OBLIGATOIREMENT co-élus avec l'ion "
          "principal (± 0.1 min — 57e)")
    d = scenario("adduit_tolerance")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    m_na = B.masse_theorique(610.1534, "[M+NaCl-H]-")
    t_hcoo = MU_MS         # EXACTEMENT le sommet de l'ion
                            # principal : co-élution vraie ->
                            # RETENU (57e)
    t_na = MU_MS + 0.6      # +0.658 min : adduit NON co-élus ->
                            # NOT RETAINED (57e : la valeur est
                            # OUBLIÉE, elle sort de la gamme de RT
                            # de l'ion principal)
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0),
                          (MZ_HCOO, t_hcoo, 3500.0),
                          (m_na, t_na, 3000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0, 60.0),
                       num0=len(scans))
    scans += scans_ms2(t_hcoo, "%.6f" % MZ_HCOO,
                       (10.0, 20.0, 40.0, 60.0), num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    ecrire_master(B.MASTER_CSV, [ligne_master(
        adduits="[M-H]-;[M+HCOO]-;[M+NaCl-H]-")])
    con, err, journal = lancer(B, d)
    verifier_communs("S18", con, err, journal, n_std=1, n_fichiers=1)
    check('S18 : RUN « 1 standard(s), 2 adduct(s) »',
          re.search(r"RUN 1/1: .+ — 1 standard\(s\), 2 adduct\(s\)$",
                    con, re.MULTILINE) is not None)
    rows = lire_master(B.MASTER_CSV)
    check("S18 : master 2 lignes (le [M+NaCl-H]- non co-élus est "
          "OUBLIÉ)", len(rows) == 2)
    hcoo = [r for r in rows if r.get('measured_mz')
            and abs(float(r['measured_mz']) - 655.1511) < 0.001]
    check("S18 : [M+HCOO]- mesuré à 655.1511", len(hcoo) == 1)
    if hcoo:
        check("S18 : [M+HCOO]- RT_ms = 10.06 (vrai sommet = sommet "
              "de l'ion principal : co-élution)",
              hcoo[0]['RT_ms_min'] == "10.06")
        check("S18 : [M+HCOO]- RT = 10.06 (le pic UV ré-ancré reste LA "
              "référence)", hcoo[0]['RT_min'] == "10.06")
    na = [r for r in rows if r.get('measured_mz')
          and abs(float(r['measured_mz'])
                  - B.masse_theorique(610.1534, "[M+NaCl-H]-")) < 0.001]
    check("S18 : [M+NaCl-H]- NOT RETAINED (+0.658 min de l'ion "
          "principal : adduit NON co-élus -> valeur oubliée — 57e)",
          len(na) == 0)
    check('S18 : journal « NOT RETAINED » pour [M+NaCl-H]- (et pas '
          'pour [M+HCOO]-)',
          '[M+NaCl-H]- NOT RETAINED' in journal
          and '[M+HCOO]- NOT RETAINED' not in journal)
    check("S18 : journal : message co-élution obligatoire (57e)",
          'co-eluting' in journal)
    check('S18 : PAS de garde-fou « inconsistent RTs »',
          'inconsistent RTs' not in journal)
    txt = open(B.MGF_SORTIE, encoding="utf-8").read()
    check("S18 : MGF : 5 blocs [M+HCOO]- (MS2 à son sommet, "
          "co-élus)", txt.count("ION=[M+HCOO]-") == 5)
    check("S18 : MGF : PAS de bloc [M+NaCl-H]- (adduit oublié)",
          "ION=[M+NaCl-H]-" not in txt)


# ==================================================================
# S19 — top_frags_precision : 4 décimales réelles, isotopes skippés,
#      énergie 40-80 eV, FEATURE_ID avec numéro d'analyse
# ==================================================================
def sc_top_frags_precision():
    titre("S19 — ms2_top_fragments : m/z pondérés (4 décimales "
          "réelles), isotopes M+1/M+2 ignorés, 40-80 eV, FEATURE_ID "
          "CAS_POL_analyse_énergie")
    d = scenario("top_frags_precision")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    # MS2 custom : fragments + isotope M+1 du fragment majoritaire
    frags = [(301.0354, 900.0), (302.0388, 350.0),   # isotope M+1
             (271.0245, 800.0), (255.0299, 700.0), (163.0021, 100.0)]
    for k, ce in enumerate((10.0, 20.0, 40.0, 80.0), 1):
        scans.append({"num": len(scans) + k, "ms_level": 2,
                      "polarity": "-", "rt_min": MU_MS, "ce": ce,
                      "precursor": "%.6f" % MZ_MH, "peaks": frags})
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-")])
    con, err, journal = lancer(B, d)
    verifier_communs("S19", con, err, journal, n_std=1)
    rows = lire_master(B.MASTER_CSV)
    check("S19 : master 1 ligne", len(rows) == 1)
    if rows:
        r = rows[0]
        check("S19 : ms2_top_fragments = 163.0021 (11.1);"
              "255.0299 (77.8);271.0245 (88.9);301.0354 (100.0) "
              "(TRI m/z croissant, % RELATIF AU PIC MAJEUR — "
              "isotope 302.0388 SKIPPÉ de l'élection, SANS le "
              "sigle %, précurseur EXCLU, 4 décimales réelles)",
              r["ms2_top_fragments"] == "163.0021 (11.1);"
              "255.0299 (77.8);271.0245 (88.9);"
              "301.0354 (100.0)")
        check("S19 : ms2_energies_eV = 5-10;10-20;20-40;40-80 "
              "(fenêtre 80 eV ajoutée)",
              r["ms2_energies_eV"] == "5-10;10-20;20-40;40-80")
        check('S19 : column uv_fichier ABSENTE du master',
              "uv_fichier" not in r)
        check("S19 : feature_id master enrichi = "
              "153-18-4_NEG_28994_[M-H]-",
              r["feature_id"] == "153-18-4_NEG_28994_[M-H]-")
    entete = open(B.MASTER_CSV, encoding="utf-8-sig").readline()
    check("S19 : en-tête master sans uv_fichier",
          "uv_fichier" not in entete)
    txt = open(B.MGF_SORTIE, encoding="utf-8").read()
    check("S19 : MGF FEATURE_ID 40-80 avec numéro d'analyse et "
          'adduct',
          "FEATURE_ID=153-18-4_NEG_28994_[M-H]-_40-80" in txt)
    check("S19 : MGF FEATURE_ID composite avec numéro d'analyse et "
          'adduct',
          "FEATURE_ID=153-18-4_NEG_28994_[M-H]-_composite" in txt)
    check("S19 : MGF 5 blocs (4 énergies + composite)",
          txt.count("BEGIN IONS") == 5)


# ==================================================================
# S20 — master_partiel : feature_id enrichi dans le master + lignes
#      NON mesurées CONSERVÉES (bug de perte corrigé)
# ==================================================================
def sc_master_partiel():
    titre("S20 — master partiel : molécule absente du dossier "
          "conservée, feature_id enrichi sur la ligne mesurée")
    d = scenario("master_partiel")
    configurer(B, d)
    ficA = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH,
                       (10.0, 20.0, 40.0), num0=len(scans))
    ecrire_mzxml(os.path.join(d, ficA), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(ficA)[0],
                 traces_uv_std())
    # master : rutine (fichier présent) + quercétine (ABSENTE du
    # dossier) — la quercétine ne doit PAS disparaître du master
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-"),
                                  ligne_master(cas="117-39-5",
                                               masse="302.0427",
                                               adduits="[M-H]-",
                                               nom="quercetin")])
    # la ligne quercétine porte des VALEURS HÉRITÉES d'un ancien
    # run au format 1 décimale (« 9.5 ») -> le run réécrit le
    # master avec RT TOUJOURS à 2 décimales (« 9.50 »)
    with open(B.MASTER_CSV, "r", encoding="utf-8-sig",
              newline="") as f:
        lg = list(csv.DictReader(f, delimiter=";"))
    for r in lg:
        if r.get("cas") == "117-39-5":
            r['RT_min'] = "9.5"
            r['RT_ms_min'] = "9.5"
    champs = []
    for r in lg:
        for k in r:
            if k not in champs:
                champs.append(k)
    with open(B.MASTER_CSV, "w", encoding="utf-8-sig",
              newline="") as f:
        w = csv.DictWriter(f, fieldnames=champs, delimiter=";")
        w.writeheader()
        w.writerows(lg)
    con, err, journal = lancer(B, d)
    verifier_communs("S20", con, err, journal, n_std=1)
    rows = lire_master(B.MASTER_CSV)
    check("S20 : master 2 lignes (la quercétine ABSENTE du dossier "
          "n'est PAS perdue — ancien bug : seule la ligne mesurée "
          "était écrite)",
          len(rows) == 2)
    rut = [r for r in rows if r.get("cas") == "153-18-4"]
    quer = [r for r in rows if r.get("cas") == "117-39-5"]
    check("S20 : rutine mesurée : feature_id ENRICHI "
          "153-18-4_NEG_28994_[M-H]-",
          len(rut) == 1
          and rut[0]["feature_id"] == "153-18-4_NEG_28994_[M-H]-"
          and rut[0].get('raw_file') == ficA)
    check("S20 : quercétine non mesurée : feature_id d'ORIGINE "
          "conservé (pas de n° d'analyse), mz VIDE, RT hérités "
          "conservés et REFORMATÉS à 2 décimales (« 9.5 » -> "
          "« 9.50 »)",
          len(quer) == 1 and quer[0]["feature_id"] == "117-39-5"
          and not (quer[0].get('measured_mz') or "").strip()
          and quer[0].get('RT_min') == "9.50"
          and quer[0].get('RT_ms_min') == "9.50")
    check('S20 : entête « 2 molecule(s), 2 line(s) »',
          '2 molecule(s), 2 line(s)' in con)
    txt = open(B.MGF_SORTIE, encoding="utf-8").read()
    check("S20 : MGF FEATURE_ID enrichi (MGF : "
          "CAS_POL_analyse_ADDUIT_énergie)",
          "FEATURE_ID=153-18-4_NEG_28994_[M-H]-_5-10" in txt
          and "FEATURE_ID=153-18-4_NEG_28994_[M-H]-_20-40" in txt)
    check("S20 : AUCUN bloc MGF pour la quercétine (pas de fichier)",
          "CAS=117-39-5" not in txt)


# ==================================================================
# S21 — ri_moyen : RI moyen POS/NEG + variation observée (synthèse)
# ==================================================================
def sc_ri_moyen():
    titre("S21 — synthèse : RT moyen + RI_parabens_moyen "
          "des deux polarités (méthodes équivalentes)")
    d = scenario("ri_moyen")
    configurer(B, d)
    # la MÊME molécule (rutine) mesurée en NEG et en POS : 2 fichiers
    cal_pos = [(m, 1000.0)
               for m in B.generer_masses_reference()["POS"][:3]]
    for fic, mz, pol, cal in (
            ("153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML",
             MZ_MH, "-", CAL_PICS),
            ("153-18-4_10ugmL_Eau-MeOH_POS_10uL_SEQ01_1_28995.mzXML",
             MZ_H, "+", cal_pos)):
        g = grille(0.05, 20.0, 0.1, MU_MS)
        scans = scans_ms1(g, [(mz, MU_MS, 5000.0)], pol=pol,
                          calibrant=cal)
        scans += scans_ms2(MU_MS, "%.6f" % mz, (10.0, 20.0, 40.0),
                           pol=pol, num0=len(scans))
        ecrire_mzxml(os.path.join(d, fic), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                     traces_uv_std())
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-"),
                                  ligne_master(pol="POS",
                                               adduits="[M+H]+")])
    # ancrages RI DIFFÉRENTS par polarité : NEG 800@8/900@11 ->
    # RI 869 ; POS 810@8/910@11 -> RI 879 (RT 10,0583 : +68,61 sur
    # la plage 3 min) -> RI_parabens_moyen 874.0, variation 10
    ecrire_parabens_ri(d)
    ecrire_ri_csv(B.RI_CSV, [["SEQ01", "NEG", "8.0", "800"],
                             ["SEQ01", "NEG", "11.0", "900"],
                             ["SEQ01", "POS", "8.0", "810"],
                             ["SEQ01", "POS", "11.0", "910"]])
    con, err, journal = lancer(B, d)
    # TERMINÉ compte en MOLÉCULES (cibles construites AVANT
    # enrichissement : feature_id d'origine, identique pour les 2
    # polarités) -> 1 standard mesuré sur 2 fichiers
    verifier_communs("S21", con, err, journal, n_std=1, n_fichiers=2)
    check("S21 : 2 RUN (fichiers NEG et POS)", "RUN 2/2" in con)
    rows = lire_master(B.MASTER_CSV)
    check("S21 : master 2 lignes (1 par polarité)", len(rows) == 2)
    rneg = [r for r in rows if r.get('polarity') == "NEG"]
    rpos = [r for r in rows if r.get('polarity') == "POS"]
    if len(rneg) == 1 and len(rpos) == 1:
        check("S21 : RI_neg = 869 (ancrages NEG 800@8 / 900@11, RT 10,06)",
              rneg[0]["RI"] == "869")
        check("S21 : RI_pos = 879 (ancrages POS 810@8 / 910@11, RT 10,06)",
              rpos[0]["RI"] == "879")
    txt = open(B.MGF_SORTIE, encoding="utf-8").read()
    check("S21 : MGF FEATURE_ID POS avec n° d'analyse et adduit "
          "(153-18-4_POS_28995_[M+H]+)",
          "FEATURE_ID=153-18-4_POS_28995_[M+H]+_5-10" in txt
          and "FEATURE_ID=153-18-4_POS_28995_[M+H]+_composite" in txt)
    check("S21 : MGF FEATURE_ID NEG conservé "
          "(153-18-4_NEG_28994_[M-H]-)",
          "FEATURE_ID=153-18-4_NEG_28994_[M-H]-_5-10" in txt
          and "FEATURE_ID=153-18-4_NEG_28994_[M-H]-_composite" in txt)
    feuille = feuille_xlsx(B.SYNTHESE_XLSX)
    check("S21 : synthèse UNE SEULE ligne (regroupement par "
          "composé : NEG + POS fusionnés)", feuille.count("<row r=") == 3)
    check("S21 : colonnes RT_moyen et RI_parabens_moyen dans la synthèse "
          "simplifiée (RT MOYEN : l'ancien en-tête RT_min est "
          "retiré)",
          'RT_mean' in feuille and 'RI_parabens_mean' in feuille
          and ">RT_min<" not in feuille)
    check("S21 : colonnes VARIATION (RT_variation + RI_parabens_variation) "
          "présentes dans la synthèse simplifiée",
          'RT_variation' in feuille and "RI_parabens_variation" in feuille)
    check("S21 : colonnes NB D'ANALYSES (RT_nb_analyses / "
          "RI_parabens_nb_analyses) = 2 acquisitions chacune (NEG + POS)",
          'RT_n_analyses' in feuille
          and 'RI_parabens_n_analyses' in feuille
          and feuille.count("<v>2</v>") == 2)
    check("S21 : RI_parabens_moyen = 874 ((869 + 879) / 2, à l'unité)",
          "<v>874</v>" in feuille)
    check("S21 : RI_parabens_variation = 10 (|879 - 869| : un écart fort "
          "signalerait un pb de méthode ou un mauvais pic)",
          "<v>10</v>" in feuille)
    check("S21 : RT_variation = 0.00 (les 2 polarités au même "
          "pic UV)",
          "<v>0.00</v>" in feuille)
    check("S21 : RT_moyen = 10.06 (MOYEN des deux polarités)",
          "<v>10.06</v>" in feuille)
    check("S21 : RI par polarité (869/879) FUSIONNÉS dans "
          "RI_parabens_moyen (colonnes RI_neg/RI_pos SUPPRIMÉES)",
          "<v>869</v>" not in feuille and "<v>879</v>" not in feuille)


# ==================================================================
# S22 — ri_extrapolation : RI extrapolé hors plage des étalons
#      (avant le 1er — acide gallique — ou après le dernier), note
# ==================================================================
def sc_ri_extrapolation():
    titre('S22 — RI EXTRAPOLATED avant/après the standards range '
          "(note « extrapolé »)")
    d = scenario("ri_extrapolation")
    configurer(B, d)
    m_quer = B.masse_theorique(302.0427, "[M-H]-")   # ~301.0354
    # rutine à 5,0 min (AVANT le 1er ancrage 8,0 min) + quercétine à
    # 14,0 min (APRÈS le dernier ancrage 11,0 min)
    for fic, masse, mz, t_uv in (
            ("153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML",
             610.1534, MZ_MH, 5.0),
            ("117-39-5_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28995.mzXML",
             302.0427, m_quer, 14.0)):
        mu_ms = t_uv + 3.5 / 60.0
        g = grille(0.05, 20.0, 0.1, mu_ms)
        scans = scans_ms1(g, [(mz, mu_ms, 5000.0)], calibrant=CAL_PICS)
        scans += scans_ms2(mu_ms, "%.6f" % mz, (10.0, 20.0, 40.0),
                           num0=len(scans))
        ecrire_mzxml(os.path.join(d, fic), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                     traces_uv_std(mu_uv=t_uv - 6.0 / 60.0))
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-"),
                                  ligne_master(cas="117-39-5",
                                               masse="302.0427",
                                               adduits="[M-H]-",
                                               nom="quercetin")])
    ecrire_parabens_ri(d)
    con, err, journal = lancer(B, d)
    verifier_communs("S22", con, err, journal, n_std=2)
    rows = lire_master(B.MASTER_CSV)
    check("S22 : master 2 lignes", len(rows) == 2)
    rut = [r for r in rows if r.get("cas") == "153-18-4"]
    quer = [r for r in rows if r.get("cas") == "117-39-5"]
    if len(rut) == 1 and len(quer) == 1:
        check('S22 : RI rutine = 702 (extrapolé AVANT le 1er standard '
              "800@8/900@11 : 800 - (8-5,06)/3 x 100)",
              rut[0]["RI"] == "702")
        check("S22 : RI quercétine = 1002 (extrapolé APRÈS le "
              'dernier standard : 900 + (14,06-11)/3 x 100)',
              quer[0]["RI"] == "1002")
        check('S22 : note « RI extrapolated (avant la plage des '
              'standards) » sur la rutine',
              'RI extrapolated (before the standards range)'
              in (rut[0].get("notes") or ""))
        check('S22 : note « RI extrapolated (après la plage des '
              'standards) » sur la quercétine',
              'RI extrapolated (after the standards range)'
              in (quer[0].get("notes") or ""))
    check('S22 : journal « RI ... EXTRAPOLATED ... avant la plage »',
          'EXTRAPOLATED' in journal and "before the standards range" in journal)
    check("S22 : journal « après la plage » (quercétine)",
          "after the standards range" in journal)
    feuille = feuille_xlsx(B.SYNTHESE_XLSX)
    check("S22 : synthèse 2 lignes", feuille.count("<row r=") == 4)
    check('S22 : xlsx simplifié : column notes SUPPRIMÉE '
          "(les notes extrapolées restent dans le master)",
          'RI extrapolated (before the standards range)' not in feuille
          and "notes" not in feuille)
    check("S22 : xlsx : RI 702 et 1002 affichés",
          "<v>702</v>" in feuille and "<v>1002</v>" in feuille)


# ==================================================================
# S23 — confiance : niveau_confiance (Schymanski et al. 2014) —
#      1 = standard injecté (CAS du nom de fichier), 2a/2b
#      renseignés a posteriori dans le master (priorité)
# ==================================================================
def sc_confiance():
    titre("S23 — niveau_confiance : standard mesuré = 1, "
          "annotation a posteriori = 2a")
    d = scenario("confiance")
    configurer(B, d)
    ficA = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH,
                       (10.0, 20.0, 40.0), num0=len(scans))
    ecrire_mzxml(os.path.join(d, ficA), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(ficA)[0],
                 traces_uv_std())
    # master : rutine MESURÉE (niveau 1 automatique) + quercétine
    # ABSENTE du dossier annotée A POSTÉRIORI 2a (le type de ligne
    # que Stéphane ajoutera depuis ses propres données traitées)
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-"),
                                  ligne_master(cas="117-39-5",
                                               masse="302.0427",
                                               adduits="[M-H]-",
                                               nom="quercetin",
                                               confiance="2a")])
    con, err, journal = lancer(B, d)
    verifier_communs("S23", con, err, journal, n_std=1)
    rows = lire_master(B.MASTER_CSV)
    check("S23 : master 2 lignes (quercétine non mesurée conservée)",
          len(rows) == 2)
    rut = [r for r in rows if r.get("cas") == "153-18-4"]
    quer = [r for r in rows if r.get("cas") == "117-39-5"]
    check("S23 : rutine MESURÉE -> niveau_confiance = 1 (standard "
          "injecté, N° CAS du nom de fichier)",
          len(rut) == 1 and rut[0]['confidence_level'] == "1")
    check("S23 : quercétine non mesurée -> niveau_confiance = 2a "
          "PRÉSERVÉ (l'annotation a posteriori PRIME sur le défaut)",
          len(quer) == 1 and quer[0]['confidence_level'] == "2a")
    feuille = feuille_xlsx(B.SYNTHESE_XLSX)
    check("S23 : synthèse 2 lignes", feuille.count("<row r=") == 4)
    check('S23 : xlsx simplifié : column niveau_confiance '
          "SUPPRIMÉE (toujours dans le master)",
          'confidence_level' not in feuille
          and ">2a<" not in feuille)


# ==================================================================
# S24 — ce_negatif : énergies de collision NÉGATIVES en NEG (export
#      mzXML) -> abs() -> qualité A (pas C), fenêtres 5-10/10-20/20-40
# ==================================================================
def sc_ce_negatif():
    titre("S24 — CE négatives en NEG : qualité A (pas C), fenêtres "
          "correctes, synthèse sans feature_id/statut/ms2_energies")
    d = scenario("ce_negatif")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    # énergies NÉGATIVES (export réel en polarité négative) : sans
    # le abs() du lecteur mzXML, le filtre « e >= 0 » vidait la
    # liste -> note_qualite rendait « C » pour de bons spectres
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH,
                       (-10.0, -20.0, -40.0), num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-")])
    con, err, journal = lancer(B, d)
    verifier_communs("S24", con, err, journal, n_std=1)
    rows = lire_master(B.MASTER_CSV)
    check("S24 : master 1 ligne", len(rows) == 1)
    if rows:
        r = rows[0]
        check("S24 : qualité = A (PAS C — 3 énergies abs(-x) + 8 "
              "fragments : le bug « bons spectres NEG classés C » "
              "est corrigé)",
              r['quality'] == "A")
        check("S24 : ms2_energies_eV = 5-10;10-20;20-40 (abs des "
              "CE négatives -> fenêtres stepping)",
              r["ms2_energies_eV"] == "5-10;10-20;20-40")
        check("S24 : ms2_nb_fragments = 8", r['ms2_fragment_count'] == "8")
    txt = open(B.MGF_SORTIE, encoding="utf-8").read()
    check("S24 : MGF COLLISION_ENERGY=5-10 (étiquette de fenêtre, "
          "pas -10)",
          "COLLISION_ENERGY=5-10" in txt and "=-10" not in txt)
    check("S24 : MGF FEATURE_ID=153-18-4_NEG_28994_[M-H]-_5-10",
          "FEATURE_ID=153-18-4_NEG_28994_[M-H]-_5-10" in txt)
    check("S24 (32e) : MGF option A : les blocs PAR ÉNERGIE "
          "portent SPECTRUM=energy_sum (3 énergies)",
          txt.count("SPECTRUM=energy_sum") == 3)
    check("S24 (32e) : MGF option A : le bloc COMPOSITE porte "
          "SPECTRUM=consensus + un TITLE « (consensus: sum of N "
          "scans over M energies) »",
          "SPECTRUM=consensus" in txt
          and "consensus: sum of " in txt
          and "scans over 3 energies)" in txt)
    feuille = feuille_xlsx(B.SYNTHESE_XLSX)
    check("S24 : synthèse : colonnes feature_id/statut/ms2_energies "
          "SUPPRIMÉES (le CAS identifie la molécule)",
          ">feature_id<" not in feuille and ">statut<" not in feuille
          and ">ms2_energies<" not in feuille)
    check("S24 : synthèse : top fragments CONSENSUS PAR "
          "POLARITÉ (ms2_top_fragments_neg_consensus / "
          "_pos_consensus), l'ancienne column unique "
          "ms2_top_fragments retirée",
          ">ms2_top_fragments_neg_consensus<" in feuille
          and ">ms2_top_fragments_pos_consensus<" in feuille
          and ">ms2_top_fragments<" not in feuille)
    check("S24 : synthèse : colonnes NB D'ANALYSES présentes "
          "(RT_nb_analyses / RI_parabens_nb_analyses)",
          'RT_n_analyses' in feuille
          and 'RI_parabens_n_analyses' in feuille)
    check("S24 : synthèse : RT_moyen à 2 décimales "
          "(<v>10.06</v>)",
          "<v>10.06</v>" in feuille)
    check("S24 : synthèse : mz_neg à 4 décimales (<v>609.1461</v>)",
          "<v>609.1461</v>" in feuille)


# ==================================================================
# S25 — chrom_auto : chromatogramme de référence choisi EN AMONT
# ==================================================================
def sc_chrom_auto():
    titre('S25 — reference chrom AUTO : λ choisie en amont par SNR '
          "(360 détrône 280 ; boumbe/rampe 254 tenues à l'écart)")
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0),
                       num0=len(scans))
    g_uv = grille(0.0, 20.0, 0.05, MU_UV)
    old_auto, old_pas = B.UV_CHROM_AUTO, B.UV_CHROM_AUTO_PAS
    B.UV_CHROM_AUTO = True
    B.UV_CHROM_AUTO_PAS = 0    # bandeau « auto (toutes) » (défaut 10)
    try:
        # --- (a) 360 nm net x4 et co-élué -> DÉTRÔNE le 280 configuré
        d = scenario("chrom_auto_a")
        configurer(B, d)
        ecrire_mzxml(os.path.join(d, fic), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                     traces_uv_std(mus_lams={254: 0.3, 280: 0.3,
                                             360: 1.2}))
        ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-")])
        con, err, journal = lancer(B, d)
        verifier_communs("S25", con, err, journal, n_std=1)
        check('S25 : bandeau « reference chrom auto (toutes) »',
              any('reference chrom auto (all)' in l
                  for l in bandeau_entete(con)))
        check('S25 : journal « reference chrom AUTO : 360 nm »',
              'AUTO reference chrom: 360 nm' in journal)
        check('S25 : major peak « (chrom 360 nm) » — le 280 configuré '
              "détrôné (SNR x4 + co-élution)",
              "10.000 min (chrom 360 nm)" in journal
              and "(chrom 280 nm)" not in journal)
        rows = lire_master(B.MASTER_CSV)
        check("S25 : master 1 ligne, RT = 10.06 (pic 360 nm, ré-ancré)",
              len(rows) == 1 and rows[0]['RT_min'] == "10.06"
              and rows[0]['RT_source'] == "UV")
        # --- (b) boumbe de solvant 254 : gardes -> 280 conservé
        d = scenario("chrom_auto_b")
        configurer(B, d)
        ecrire_mzxml(os.path.join(d, fic), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                     {254: [(t, gauss(t, 1.4416667, 0.15, 1.5))
                            for t in g_uv],
                      280: [(t, gauss(t, MU_UV, 0.15, 1.0))
                            for t in g_uv]})
        ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-")])
        con, err, journal = lancer(B, d)
        check("S25 : boumbe 254 nm (SNR x1,5 seulement, non co-élue) : "
              "l'AUTO GARDE le 280 configuré",
              err is None
              and 'AUTO reference chrom: 280 nm' in journal
              and "10.000 min (chrom 280 nm)" in journal)
        # --- (c) rampe 254 + pic 360, PAS de 280 : auto choisit 360
        #     (avant ce tour : repli « somme des traces »)
        d = scenario("chrom_auto_c")
        configurer(B, d)
        ecrire_mzxml(os.path.join(d, fic), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                     {254: [(t, 0.0025 * t) for t in g_uv],
                      360: [(t, gauss(t, MU_UV, 0.15, 0.5))
                            for t in g_uv]})
        ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-")])
        con, err, journal = lancer(B, d)
        check("S25 : rampe 254 exclue, 280 absent -> l'AUTO prend 360 "
              '(plus de repli « sum of traces »)',
              err is None
              and 'AUTO reference chrom: 360 nm' in journal
              and "10.000 min (chrom 360 nm)" in journal
              and 'sum of traces' not in journal)
    finally:
        B.UV_CHROM_AUTO = old_auto
        B.UV_CHROM_AUTO_PAS = old_pas


# ==================================================================
# S26 — recalibration auto : dérive mesurée, m/z corrigés si décalés
# ==================================================================
def sc_recalibration():
    titre("S26 — recalibration auto : dérive calibrant mesurée, "
          "corrigée si décalée (+20 ppm -> erreur < 2 ppm)")
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    refs_neg = B.generer_masses_reference()["NEG"]
    shift = 20e-6          # dérive simulée : +20 ppm sur tout le run
    mz_std = MZ_MH * (1.0 + shift)   # le standard est décalé pareil

    def fixtures(d, calibrant, mz_cible):
        g = grille(0.05, 20.0, 0.1, MU_MS)
        scans = scans_ms1(g, [(mz_cible, MU_MS, 5000.0)],
                          calibrant=calibrant)
        scans += scans_ms2(MU_MS, "%.6f" % mz_cible,
                           (10.0, 20.0, 40.0), num0=len(scans))
        ecrire_mzxml(os.path.join(d, fic), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                     traces_uv_std())
        ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-")])

    # --- (a) dérive +20 ppm -> recalibration APPLIQUÉE
    d = scenario("recalibration_a")
    configurer(B, d)
    fixtures(d, [(m * (1.0 + shift), 1000.0) for m in refs_neg[:8]],
             mz_std)
    con, err, journal = lancer(B, d)
    verifier_communs("S26", con, err, journal, n_std=1)
    check('S26 : journal « AUTO RECALIBRATION [NEG] » -> m/z corrigés '
          "(dérive +20 ppm > seuil 5)",
          'AUTO RECALIBRATION [NEG]' in journal
          and 'run m/z corrected' in journal)
    check("S26 : PAS d'alerte dérive après correction (le contrôle "
          "post-run mesure l'APRÈS)",
          'CALIBRANT DRIFT' not in con)
    rows = lire_master(B.MASTER_CSV)
    check("S26 : master 1 ligne", len(rows) == 1)
    if rows:
        check("S26 : erreur ppm après recalibration < 2 (le standard "
              "décalé de +20 ppm est ramené à sa masse théorique)",
              abs(float(rows[0]['error_ppm'])) < 2.0)
        check("S26 : m/z mesuré ~ 609.1461",
              abs(float(rows[0]['measured_mz']) - 609.1461) < 0.002)
    m = re.search('Calibrant .+ \\[NEG\\]: (\\d+) clusters, median ppm '
                  r"([+-]\d+\.\d+)", journal)
    check('S26 : contrôle post-run : 8 clusters, median ppm ~ 0 '
          "(l'APRÈS-correction est mesuré)",
          bool(m) and m.group(1) == "8"
          and abs(float(m.group(2))) < 2.0)
    # --- (b) dérive nulle -> « déjà calibrées », PAS de recalibration
    d = scenario("recalibration_b")
    configurer(B, d)
    fixtures(d, [(m, 1000.0) for m in refs_neg[:8]], MZ_MH)
    con, err, journal = lancer(B, d)
    check("S26b : dérive nulle -> « données déjà calibrées, pas de "
          "recalibration » (mesure seule, par sécurité)",
          err is None and "data already calibrated" in journal
          and 'AUTO RECALIBRATION' not in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S26b : master 1 ligne, erreur ppm ~ 0",
          len(rows) == 1 and abs(float(rows[0]['error_ppm'])) < 1.0)
    # --- (c) garde : seulement 3 clusters (< 5) -> PAS de correction
    d = scenario("recalibration_c")
    configurer(B, d)
    fixtures(d, [(m * (1.0 + shift), 1000.0) for m in refs_neg[:3]],
             mz_std)
    con, err, journal = lancer(B, d)
    check('S26c : garde « only 3 cluster(s) matched » -> PAS '
          "de correction (jamais un modèle sur 2-3 points)",
          err is None and 'only 3 cluster(s)' in journal
          and 'AUTO RECALIBRATION' not in journal)
    check("S26c : sans correction le standard décalé +20 ppm n'est "
          "PAS détecté (0 mesuré — la garde est le bon comportement)",
          'FINISHED — 0 standard(s) measured over 1 file(s)' in con)


# ==================================================================
# S27 — suffixe_injection : « -2 » APRÈS le CAS dans le nom du .d
# ==================================================================
def sc_suffixe_injection():
    titre('S27 — injection suffix après le CAS (22688-78-4-2_...) : '
          "CAS nettoyé, standard quand même cherché")
    d = scenario("suffixe_injection")
    configurer(B, d)
    # --- nom copié des captures de Stéphane : « -2 » collé au CAS
    fic = ("22688-78-4-2_9ugmL_Eau-MeOH_NEG_5uL_GD4_1_29051.mzXML")
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    # --- master : le CAS SANS suffixe, comme dans le vrai master
    ecrire_master(B.MASTER_CSV, [ligne_master(cas="22688-78-4",
                                              adduits="[M-H]-")])
    con, err, journal = lancer(B, d)
    verifier_communs("S27", con, err, journal, n_std=1)
    check("S27 : journal « injection suffix '-2' après le CAS "
          "22688-78-4 : IGNORÉ »",
          "injection suffix '-2' after CAS 22688-78-4: IGNORED"
          in journal)
    check("S27 : standard QUAND MÊME cherché (« composé attendu "
          '(CAS du nom) : 22688-78-4 -> 11 target(s) » 69e)',
          'expected compound (CAS from name): 22688-78-4 -> 11 target(s)'
          in journal)
    check('S27 : PLUS JAMAIS « CAS 22688-78-4-2 missing from master : '
          'no standard »',
          'missing from master' not in journal
          and 'missing from master' not in con)
    check('S27 : file name shown IN FULL in the console '
          '(complete analysis number, NO truncation «...»)',
          fic in con and (fic[:45] + "...") not in con)
    rows = lire_master(B.MASTER_CSV)
    check("S27 : master 1 ligne mesurée", len(rows) == 1)
    if rows:
        check("S27 : feature_id = 22688-78-4_NEG_29051_[M-H]- "
              "(CAS PROPRE + polarité + n° d'analyse + adduit, "
              "PAS de -2)",
              rows[0]["feature_id"] == "22688-78-4_NEG_29051_[M-H]-"
              and rows[0].get('raw_file') == fic)
        check("S27 : m/z mesuré ~ 609.1461, RT = 10.06 (UV ré-ancré), "
              "qualité A",
              abs(float(rows[0]['measured_mz']) - 609.1461) < 0.002
              and rows[0]['RT_min'] == "10.06"
              and rows[0]['quality'] == "A")
    txt_mgf = open(B.MGF_SORTIE, encoding="utf-8").read()
    check("S27 : MGF « FEATURE_ID=22688-78-4_NEG_29051 » et "
          "« CAS=22688-78-4 »",
          "FEATURE_ID=22688-78-4_NEG_29051" in txt_mgf
          and "CAS=22688-78-4" in txt_mgf)
    check("S27 : PAS de « -4-2 » ni « -2_ » dans le MGF (suffixe "
          "jamais propagé)",
          "-4-2" not in txt_mgf and "_2_" not in txt_mgf)


# ==================================================================
# S28 — ms2_bruit_defaut : fragments à défaut de masse NON plausible
#      (bruit d'adduit faible, cas réels [M+HCOO]- du master mesuré)
#      -> qualité C + note, données conservées
# ==================================================================
def sc_ms2_bruit_defaut():
    titre('S28 — MS2 noise : non-plausible mass defects '
          '(negative defects, cas réels [M+HCOO]-) -> qualité C')
    d = scenario("ms2_bruit_defaut")
    configurer(B, d)
    fic = "22149-35-5_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_29017.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    # MS2 bruit copiées du VRAI master de Stéphane (22149-35-5
    # [M+HCOO]- NEG 29017) : défauts NÉGATIFS chimiquement impossibles
    # pour des fragments C/H/O, sauf 281.0452 (plausible) ; les 2 ions
    # AU-DESSUS du précurseur (609.6475, 639.7306) sont retirés par le
    # 65e AVANT l'heuristique -> 2/3 suspects parmi les 3 restants
    frags = [(102.9572, 900.0), (174.9544, 800.0), (281.0452, 750.0),
             (609.6475, 700.0), (639.7306, 650.0)]
    for k, ce in enumerate((10.0, 20.0, 40.0), 1):
        scans.append({"num": len(scans) + k, "ms_level": 2,
                      "polarity": "-", "rt_min": MU_MS, "ce": ce,
                      "precursor": "%.6f" % MZ_MH, "peaks": frags})
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    ecrire_master(B.MASTER_CSV,
                  [ligne_master(cas="22149-35-5",
                                nom="kaempferol 3-gentiobioside",
                                adduits="[M-H]-")])
    con, err, journal = lancer(B, d)
    verifier_communs("S28", con, err, journal, n_std=1)
    check("S28 : alerte console « 2/3 fragments MS2 à défaut de "
          "masse non plausible (weak-adduct noise?) -> qualité C » "
          "(les 2 ions au-dessus du précurseur sont retirés par le "
          "65e AVANT l'heuristique)",
          '2/3 MS2 fragments with non-plausible mass defect'
          in con and '-> quality C' in con)
    rows = lire_master(B.MASTER_CSV)
    check("S28 : master 1 ligne mesurée", len(rows) == 1)
    if rows:
        r = rows[0]
        check("S28 : qualité C (dégradée depuis A par l'heuristique "
              "anti-bruit, PAS par note_qualite)",
              r['quality'] == "C")
        check("S28 : note « MS2 suspects (2/3 fragments à défaut de "
              "masse non plausible) »",
              'MS2 suspects (2/3 fragments with '
              'non-plausible mass defect)' in (r.get("notes") or ""))
        check("S28 : top-fragments CONSERVÉS sans les chimériques "
              "du 65e (609.6475/639.7306 absents, le spectre reste "
              "dans la banque, seule la qualité est dégradée)",
              r["ms2_top_fragments"] == "102.9572 (100.0);"
              "174.9544 (88.9);281.0452 (83.3)")


# ==================================================================
# S29 — epaulement_uv : bosse sur le flanc d'une bande plus intense
#      -> « sh » à côté du lambda dans uv_lambda_max
# ==================================================================
def sc_epaulement_uv():
    titre('S29 — shoulder UV : pic secondaire à faible '
           "prominence -> « sh » dans uv_lambda_max "
           '(global maximum jamais marqué)')
    d = scenario("epaulement_uv")
    configurer(B, d)
    fic = "22149-35-5_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_29017.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)],
                      calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    # spectre UV EXPORT (dossier UV/, nommé par CAS) : bande II à
    # 255 (vrai max), épaulement à 300 (prominence 12,5 % -> sh),
    # bande I à 347 (max global, jamais « sh »)
    spectre = [(200, 0.010), (210, 0.012), (220, 0.020),
               (230, 0.060), (240, 0.180), (250, 0.420),
               (255, 0.450), (260, 0.360), (270, 0.200),
               (275, 0.100), (280, 0.060), (285, 0.110),
               (290, 0.190), (295, 0.300), (300, 0.400),
               (305, 0.350), (310, 0.380), (315, 0.460),
               (320, 0.560), (330, 0.780), (337, 0.950),
               (347, 1.000), (357, 0.820), (367, 0.520),
               (377, 0.260), (387, 0.120), (397, 0.050),
               (400, 0.030)]
    with open(os.path.join(B.DOSSIER_UV, "22149-35-5.txt"), "w",
              encoding="ascii") as f:
        for lam, ab in spectre:
            f.write("%d %.3f\n" % (lam, ab))
    ecrire_master(B.MASTER_CSV,
                  [ligne_master(cas="22149-35-5",
                                nom="kaempferol 3-gentiobioside",
                                adduits="[M-H]-")])
    con, err, journal = lancer(B, d)
    verifier_communs("S29", con, err, journal, n_std=1)
    check("S29 : console « lambda_max = 347;255;300sh (export) »",
          "lambda_max = 347;255;300sh (export)" in con)
    rows = lire_master(B.MASTER_CSV)
    check("S29 : master 1 ligne mesurée", len(rows) == 1)
    if rows:
        r = rows[0]
        check("S29 : uv_lambda_max = 347;255;300sh "
              '(347 max global SANS sh, 255 true max (prominence '
              '87 %) SANS sh, 300 shoulder (prominence 12,5 %) '
              "AVEC sh)",
              r["uv_lambda_max"] == "347;255;300sh")
        check("S29 : qualité A (l'shoulder ne dégrade PAS la "
              "qualité, c'est une info descriptive)",
              r['quality'] == "A"
              and r['RT_min'] == "10.06")
    txt_uv = open(B.UV_MGF, encoding="utf-8").read()
    check("S29 : MGF UV « LMAX=347;255;300sh » (le « sh » est "
          "propagé partout où uv_lambda_max est reporté)",
          "LMAX=347;255;300sh" in txt_uv)


# ==================================================================
# S30 — ri_sans_parabens : ancienne acquisition SANS fichier
#      'parabens' dans le dossier -> RI VIDE (pas de confusion),
#      table ri_calibrations.csv IGNORÉE
# ==================================================================
def sc_ri_sans_parabens():
    titre("S30 — RI vide sans standard 'parabens' : table "
           "ri_calibrations.csv IGNORÉE (anciennes acquisitions)")
    d = scenario("ri_sans_parabens")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    ecrire_ri_csv(B.RI_CSV, [["SEQ01", "NEG", "8.0", "800"],
                             ["SEQ01", "NEG", "11.0", "900"]])
    con, err, journal = lancer(B, d)
    verifier_communs("S30", con, err, journal, n_std=1)
    check("S30 : bandeau « Ancres RI : AUCUN standard 'parabens' dans "
          'le dossier -> RI not calculated »',
          any("  RI anchors  : NO 'parabens' standard in"
              ' the folder -> RI not calculated' in l
              for l in bandeau_entete(con)))
    check('S30 : console ATTENTION « aucun RI standard (fichier '
          "'parabens') dans le dossier »",
          "WARNING: no RI standard ('parabens' file) in"
          in con)
    check("S30 : console « ri_calibrations.csv présent mais IGNORÉ "
          "sans fichier 'parabens' »",
          'ri_calibrations.csv present but IGNORED without' in con)
    rows = lire_master(B.MASTER_CSV)
    check("S30 : master 1 ligne mesurée", len(rows) == 1)
    if rows:
        check("S30 : RI VIDE dans le master (pas d'standard dans le "
              "dossier : aucune valeur importée de la table)",
              rows[0]["RI"] == "")
        check("S30 : qualité A (le RI vide ne dégrade pas)",
              rows[0]['quality'] == "A")


# ==================================================================
# S31 — date_acquisition : startTimeStamp du mzXML, sinon date du
#      fichier -> colonne date_acquisition du master + synthèse
# ==================================================================
def sc_date_acquisition():
    titre("S31 — date d'acquisition : startTimeStamp mzXML, sinon "
          'file date')
    d = scenario('acquisition_date')
    configurer(B, d)
    m_quer = B.masse_theorique(302.0427, "[M-H]-")
    # rutine AVEC startTimeStamp ; quercétine SANS (-> date du fichier)
    for fic, mz in (("153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1"
                     "_28994.mzXML", MZ_MH),
                    ("117-39-5_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1"
                     "_28995.mzXML", m_quer)):
        g = grille(0.05, 20.0, 0.1, MU_MS)
        scans = scans_ms1(g, [(mz, MU_MS, 5000.0)], calibrant=CAL_PICS)
        scans += scans_ms2(MU_MS, "%.6f" % mz, (10.0, 20.0, 40.0),
                           num0=len(scans))
        date = ("2026-10-24T10:15:32Z"
                if "153-18-4" in fic else None)
        ecrire_mzxml(os.path.join(d, fic), scans, date=date)
        ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                     traces_uv_std())
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-"),
                                  ligne_master(cas="117-39-5",
                                               masse="302.0427",
                                               adduits="[M-H]-",
                                               nom="quercetin")])
    con, err, journal = lancer(B, d)
    verifier_communs("S31", con, err, journal, n_std=2, n_fichiers=2)
    check("S31 : console « date d'acquisition : 2026-10-24 "
          "(startTimeStamp mzXML) »",
          'acquisition date: 2026-10-24 (startTimeStamp mzXML)'
          in con)
    check("S31 : console « (date du fichier) » pour le mzXML sans "
          "startTimeStamp",
          '(file date)' in con)
    rows = lire_master(B.MASTER_CSV)
    check("S31 : master 2 lignes mesurées", len(rows) == 2)
    rut = [r for r in rows if r.get("cas") == "153-18-4"]
    quer = [r for r in rows if r.get("cas") == "117-39-5"]
    if len(rut) == 1 and len(quer) == 1:
        check("S31 : master date_acquisition = 2026-10-24 "
              "(startTimeStamp)",
              rut[0].get('acquisition_date') == "2026-10-24")
        check("S31 : master date_acquisition = date du fichier "
              "(YYYY-MM-DD) sans startTimeStamp",
              re.match(r"^\d{4}-\d{2}-\d{2}$",
                       quer[0].get('acquisition_date') or ""))
    feuille = feuille_xlsx(B.SYNTHESE_XLSX)
    check("S31 : synthèse simplifiée : dates d'acquisition "
          "SUPPRIMÉES du classeur (elles restent dans le master)",
          'acquisition_date_neg' not in feuille
          and 'acquisition_date_pos' not in feuille
          and "2026-10-24" not in feuille)


# ==================================================================
# S32 — methode : dossier .m (hystar.method) -> flux, colonne,
#      gradient dans la colonne methode du master + synthèse
# ==================================================================
def sc_methode():
    titre("S32 — méthode (dossier .m / hystar.method) : flux, "
           'colonne, gradient -> column methode')
    d = scenario('method')
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    # run 1 : PAS de dossier .m -> methode vide, message explicite
    con, err, journal = lancer(B, d)
    verifier_communs("S32", con, err, journal, n_std=1)
    check("S32 : console « PAS de dossier de méthode (dossier .m de "
          "l'acquisition absent) »",
          'NO method folder (acquisition .m'
          ' folder missing)' in con)
    rows = lire_master(B.MASTER_CSV)
    check('S32 : master column methode PRESENTE et vide (run 1)',
          len(rows) == 1 and 'method' in rows[0]
          and rows[0]['method'] == "")
    # run 2 : hystar.method SANS paramètres reconnus
    ecrire_methode_hystar(
        d, contenu="<?xml version=\"1.0\"?>"
                   "<HyStarMethod></HyStarMethod>")
    con, err, journal = lancer(B, d)
    verifier_communs("S32", con, err, journal, n_std=1)
    check("S32 : console « hystar.method trouvé mais paramètres non "
          'reconnus (column / flow / gradient) »',
          'hystar.method found but parameters'
          ' not recognized (column / flow / gradient)' in con)
    rows = lire_master(B.MASTER_CSV)
    check("S32 : master methode vide (paramètres non reconnus)",
          len(rows) == 1 and rows[0]['method'] == "")
    # run 3 : dossier .m complet (flux, colonne, gradient)
    shutil.rmtree(os.path.join(d, "29098.m"))
    ecrire_methode_hystar(d)
    con, err, journal = lancer(B, d)
    verifier_communs("S32", con, err, journal, n_std=1)
    attendu = ('flow 0.300 mL/min ; column Acquity UPLC BEH C18 '
               "150 x 2.1 mm 1.7 um ; gradient 0.0 min 5.0 %B, "
               "20.0 min 95.0 %B, 23.0 min 95.0 %B, "
               "24.0 min 5.0 %B")
    check('S32 : console « méthode : flow ... ; column ... ; '
          "gradient ... »",
          ('  method: ' + attendu) in con)
    rows = lire_master(B.MASTER_CSV)
    check("S32 : master methode = résumé flux/colonne/gradient",
          len(rows) == 1 and rows[0]['method'] == attendu)
    feuille = feuille_xlsx(B.SYNTHESE_XLSX)
    check("S32 : synthèse simplifiée : méthodes SUPPRIMÉES du "
          "classeur (elles restent dans le master)",
          'method_neg' not in feuille
          and 'method_pos' not in feuille
          and "0.0 min 5.0 %B" not in feuille)
    # run 4 : méthode ÉCRASÉE (même dossier .m « 29098.m », flux
    # 0.300 -> 0.400 + température 45) -> ALERTE du REGISTRE
    shutil.rmtree(os.path.join(d, "29098.m"))
    ecrire_methode_hystar(
        d, contenu='<?xml version="1.0" encoding="utf-8"?>\n'
                   "<HyStarMethod>\n <Pump>\n"
                   '  <FlowRate Value="0.400"/>\n'
                   "  <ColumnConfiguration>\n"
                   "   <ColumnName>Acquity UPLC BEH C18 150 x 2.1 mm"
                   " 1.7 um</ColumnName>\n  </ColumnConfiguration>\n"
                   "  <GradientTable>\n"
                   '   <Row Time="0.0" PctB="5.0"/>\n'
                   '   <Row Time="20.0" PctB="95.0"/>\n'
                   "  </GradientTable>\n"
                   '  <ColumnTemperature Value="45"/>\n'
                   " </Pump>\n</HyStarMethod>\n")
    con, err, journal = lancer(B, d)
    verifier_communs("S32", con, err, journal, n_std=1)
    check("S32 : méthode ÉCRASÉE (même .m, 0.300 -> 0.400) : "
          "ALERTE registre au bandeau",
          "METHOD REGISTRY" in con
          and "DIFFERENT parameters" in con
          and "OVERWRITTEN" in con)
    rep32 = open(B.RAPPORT_MD, encoding="utf-8").read()
    check("S32 : report : LC method 0.400 + température 45 + "
          "dossier .m + ALERTE registre dans Points to verify",
          "- LC method: flow 0.400 mL/min" in rep32
          and "- Column temperature: 45 °C" in rep32
          and "- Method folder (.m): 29098.m" in rep32
          and "[ALERT] LC method registry" in rep32
          and "DIFFERENT parameters" in rep32
          and "- LC method registry (standards_bank_methods.csv): "
          in rep32
          and "ALERT(S)" in rep32)
    mc = open(B.METHODS_CSV, encoding="utf-8").read()
    check("S32 (31e) : registre 7 colonnes : les runs "
          "enregistrés (flux 0.300 puis 0.400 SANS UNITÉS + "
          "four 45 + nom .m), PAS de date d'acquisition, PAS de "
          "version",
          mc.startswith("data_folder;method_folder;")
          and ";0.300;" in mc and ";0.400;" in mc
          and ";45" in mc
          and "29098.m" in mc
          and "mL/min" not in mc
          and all(l.endswith(";")
                  for l in mc.splitlines()[1:])
          and B.VERSION_SCRIPT not in mc
          and re.search(r"\n\d{2}-\d{2}-\d{4};", mc)
          is None)
    # run 5 (11e) : le registre est REMPLACÉ par l'ANCIEN format
    # (celui du run réel 11:53 version j) -> MIGRÉ au run suivant
    with open(B.METHODS_CSV, "w", encoding="utf-8") as f:
        f.write("timestamp;data_folder;method_folder;parameters;"
                "script_version\n")
        f.write("2026-10-27 11:53;Z:/datas/tests;29098.m;"
                "flow 0.300 mL/min ; column Acquity UPLC BEH C18 "
                "150 x 2.1 mm 1.7 um ; gradient 0.0 min 5.0 %B, "
                "20.0 min 95.0 %B;2026-10-27j\n")
    con, err, journal = lancer(B, d)
    verifier_communs("S32", con, err, journal, n_std=1)
    mig = open(B.METHODS_CSV,
               encoding="utf-8").read().splitlines()
    check("S32 (54e/55e) : ANCIEN format (5 colonnes) du registre "
          "MIGRÉ au format 9 colonnes : entête réécrite, "
          "ancienne ligne conservée avec son code (chromato/"
          "colonne VIDES, flux et gradient DÉCODÉS du résumé, "
          "timestamp/version ABANDONNÉS) + nouvelle ligne avec "
          "un code DIFFÉRENT (flux 0.400 et four 45 diffèrent "
          "de la ligne migrée -> AUTRE famille chromatographique "
          "55e), colonne et flux explicites SANS unités, "
          "solvants ajoutés",
          mig[0] == "data_folder;method_folder;"
          "chromatographic_method;method_code;column;flow;"
          "gradient;Oven temperature (°C);solvents;"
          "acquisition_date"
          and len(mig) == 3
          and mig[1].startswith(
              "Z:/datas/tests;29098.m;;M1;;0.300;")
          and "2026-10-27j" not in mig[1]
          and ";M2;" in mig[2]
          and "Acquity UPLC BEH C18 150 x 2.1 mm 1.7 um"
          in mig[2]
          and ";0.400;" in mig[2]
          and mig[2].endswith(";45;Water / ACN;"))
    check("S32 (11e) : run 5 : l'ancienne ligne (0.300) différente "
          "de la méthode courante (0.400) -> ALERTE méthode "
          "écrasée au bandeau",
          "METHOD REGISTRY" in con
          and "DIFFERENT parameters" in con)
    # run 6 (11e) : SEULE la COLONNE change (même flux 0.400, même
    # gradient, même température) -> alerte [COLUMN:] sans [FLOW:]
    shutil.rmtree(os.path.join(d, "29098.m"))
    ecrire_methode_hystar(
        d, contenu='<?xml version="1.0" encoding="utf-8"?>\n'
                   "<HyStarMethod>\n <Pump>\n"
                   '  <FlowRate Value="0.400"/>\n'
                   "  <ColumnConfiguration>\n"
                   "   <ColumnName>Phenomenex Kinetex C18 100 x "
                   "2.1 mm 1.7 um</ColumnName>\n"
                   "  </ColumnConfiguration>\n"
                   "  <GradientTable>\n"
                   '   <Row Time="0.0" PctB="5.0"/>\n'
                   '   <Row Time="20.0" PctB="95.0"/>\n'
                   "  </GradientTable>\n"
                   '  <ColumnTemperature Value="45"/>\n'
                   " </Pump>\n</HyStarMethod>\n")
    con, err, journal = lancer(B, d)
    verifier_communs("S32", con, err, journal, n_std=1)
    check("S32 (11e) : colonne SEULE changée -> ALERTE registre "
          "avec la cause [COLUMN:] au bandeau (flux inchangé -> "
          "pas de [FLOW:])",
          "METHOD REGISTRY" in con
          and "[COLUMN:" in con
          and "Phenomenex Kinetex C18 100 x 2.1 mm 1.7 um" in con
          and "[FLOW:" not in con)
    rep32c = open(B.RAPPORT_MD, encoding="utf-8").read()
    check("S32 (11e) : report : lignes LC column + LC flow + "
          "alerte [COLUMN:] dans Points to verify",
          "- LC column: Phenomenex Kinetex C18 100 x 2.1 mm "
          "1.7 um" in rep32c
          and "- LC flow: 0.400 mL/min" in rep32c
          and "[COLUMN:" in rep32c)
    mc6 = open(B.METHODS_CSV, encoding="utf-8").read()
    check("S32 (31e) : e2e : registre SANS dates (31e) mais le "
          "report GARDE la ligne « Acquisition date(s): » datée "
          "(13e)",
          re.search(r"\n\d{2}-\d{2}-\d{4};", mc6) is None
          and re.search(r"- Acquisition date\(s\): \d{2}-"
                        r"\d{2}-\d{4}", rep32c) is not None)


# ==================================================================
# S33 — methode_dossier_test : TOUS les fichiers d'un dossier partagent
#      la MÊME méthode (lue UNE fois, héritée) ; fichier 'test' exclu
# ==================================================================
def sc_methode_dossier_test():
    titre("S33 — méthode commune au DOSSIER : héritage pour tous les "
           "fichiers non-'test' ; fichier 'test' sans héritage")
    d = scenario("methode_dossier_test")
    configurer(B, d)
    m_quer = B.masse_theorique(302.0427, "[M-H]-")
    m_lutglu = B.masse_theorique(462.0798, "[M-H]-")
    especes = [
        ("153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML",
         MZ_MH, "153-18-4"),
        ("117-39-5_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28995.mzXML",
         m_quer, "117-39-5"),
        ("29741-10-4_10ugmL_Eau-MeOH_NEG_10uL_TEST01_1_28998.mzXML",
         m_lutglu, "29741-10-4"),
    ]
    for fic, mz, cas in especes:
        g = grille(0.05, 20.0, 0.1, MU_MS)
        scans = scans_ms1(g, [(mz, MU_MS, 5000.0)], calibrant=CAL_PICS)
        scans += scans_ms2(MU_MS, "%.6f" % mz, (10.0, 20.0, 40.0),
                           num0=len(scans))
        ecrire_mzxml(os.path.join(d, fic), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                     traces_uv_std())
    ecrire_master(B.MASTER_CSV,
                  [ligne_master(adduits="[M-H]-"),
                   ligne_master(cas="117-39-5", masse="302.0427",
                                adduits="[M-H]-", nom="quercetin"),
                   ligne_master(cas="29741-10-4", masse="462.0798",
                                adduits="[M-H]-",
                                nom="luteolin-7-O-glucuronide")])
    ecrire_methode_hystar(d)
    con, err, journal = lancer(B, d)
    verifier_communs("S33", con, err, journal, n_std=3, n_fichiers=3)
    attendu = ('flow 0.300 mL/min ; column Acquity UPLC BEH C18 '
               "150 x 2.1 mm 1.7 um ; gradient 0.0 min 5.0 %B, "
               "20.0 min 95.0 %B, 23.0 min 95.0 %B, "
               "24.0 min 5.0 %B")
    check("S33 : méthode lue UNE fois pour le dossier -> affichée "
          "pour les 2 fichiers non-'test' (héritage)",
          con.count('  method: ' + attendu) == 2)
    check("S33 : fichier 'test' : PAS de dossier de méthode, méthode "
          "du dossier NON héritée",
          "  method: NO method folder ('test' file"
          ': folder method NOT inherited)' in con)
    rows = lire_master(B.MASTER_CSV)
    check("S33 : master 3 lignes mesurées", len(rows) == 3)
    par_cas = {r.get("cas"): r for r in rows}
    if len(par_cas) == 3:
        check("S33 : méthode héritée pour les 2 fichiers non-'test' "
              "(master)",
              par_cas["153-18-4"]['method'] == attendu
              and par_cas["117-39-5"]['method'] == attendu)
        check("S33 : master methode VIDE pour le fichier 'test'",
              par_cas["29741-10-4"]['method'] == "")
    feuille = feuille_xlsx(B.SYNTHESE_XLSX)
    check("S33 : synthèse simplifiée 3 composés + légende, "
          "méthodes ABSENTES du classeur",
          feuille.count("<row r=") == 5
          and "0.0 min 5.0 %B" not in feuille)


# ==================================================================
# S34 — methode_submethods : hystar.method NON décodé -> REPLI sur le
#      nom de la méthode LC du submethods.xml (VRAI dossier .m)
# ==================================================================
def sc_methode_submethods():
    titre("S34 — méthode : hystar.method illisible -> REPLI "
           "submethods.xml (nom de la méthode LC)")
    d = scenario("methode_submethods")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    # run 1 : hystar.method SANS paramètres reconnus + VRAI
    # submethods.xml -> nom de la méthode LC
    ecrire_methode_hystar(
        d, contenu="<?xml version=\"1.0\"?>"
                   "<HyStarMethod></HyStarMethod>")
    ecrire_submethods(d)
    con, err, journal = lancer(B, d)
    verifier_communs("S34", con, err, journal, n_std=1)
    nom_lc = "240219B_LCMS_Phenomenex_XBC18_BEEMED_150-21-17_40_ACN045"
    check("S34 : console « méthode : <nom LC du submethods.xml> »",
          ('  method: ' + nom_lc) in con)
    rows = lire_master(B.MASTER_CSV)
    check("S34 : master methode = nom LC (repli submethods.xml)",
          len(rows) == 1 and rows[0]['method'] == nom_lc)
    feuille = feuille_xlsx(B.SYNTHESE_XLSX)
    check("S34 : synthèse simplifiée : nom LC ABSENT du classeur "
          "(la méthode reste dans le master)",
          'method_neg' not in feuille and nom_lc not in feuille)
    # run 2 : hystar.method décodable -> résumé flux/colonne/gradient
    # PRIORITAIRE sur le nom LC du submethods.xml
    shutil.rmtree(os.path.join(d, "29098.m"))
    ecrire_methode_hystar(d)
    ecrire_submethods(d)
    con, err, journal = lancer(B, d)
    verifier_communs("S34", con, err, journal, n_std=1)
    attendu = ('flow 0.300 mL/min ; column Acquity UPLC BEH C18 '
               "150 x 2.1 mm 1.7 um ; gradient 0.0 min 5.0 %B, "
               "20.0 min 95.0 %B, 23.0 min 95.0 %B, "
               "24.0 min 5.0 %B")
    check("S34 : hystar.method décodé -> PRIORITAIRE sur le nom LC "
          "(résumé affiché)",
          ('  method: ' + attendu) in con
          and ('  method: ' + nom_lc) not in con)
    rows = lire_master(B.MASTER_CSV)
    check("S34 : master methode = résumé hystar.method (priorité "
          "conservée)",
          len(rows) == 1 and rows[0]['method'] == attendu)


# ==================================================================
# S35 — synthese_ri_methodes : RI_parabens_moyen affiché SEULEMENT si les
#      méthodes des acquisitions sont équivalentes
# ==================================================================
# S35 — synthese_ri_methodes : RI_parabens_moyen si MÊME méthode
#      CHROMATOGRAPHIQUE (code de SÉRIE du nom LC ignoré)
# ==================================================================
def sc_synthese_ri_methodes():
    titre("S35 — synthèse simplifiée : RI_parabens_moyen si "
           "MÊME méthode CHROMATOGRAPHIQUE (code de SÉRIE ignoré)")
    d = scenario("synthese_ri_methodes")
    configurer(B, d)
    cal_pos = [(m, 1000.0)
               for m in B.generer_masses_reference()["POS"][:3]]
    a1 = os.path.join(d, "acq1")
    a2 = os.path.join(d, "acq2")
    a3 = os.path.join(d, "acq3")
    for ad in (a1, a2, a3):
        os.makedirs(ad)
    # le MÊME composé (rutine) : NEG dans acq1, POS dans acq2
    # (MÊME chromatographie, noms LC de SÉRIES différentes) puis
    # POS re-mesuré dans acq3 (AUTRE chromatographie : flux 0.400)
    for ad, fic, mz, pol, cal in (
            (a1, "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML",
             MZ_MH, "-", CAL_PICS),
            (a2, "153-18-4_10ugmL_Eau-MeOH_POS_10uL_SEQ01_1_28995.mzXML",
             MZ_H, "+", cal_pos),
            # 24e : le run 3 re-mesure la MÊME analyse POS
            # (28995) -> chemin REMPLACEMENT (priorité 2 du
            # dédoublonnage) ; une autre analyse serait désormais
            # AJOUTÉE sans écraser l'ancienne ligne (S46)
            (a3, "153-18-4_10ugmL_Eau-MeOH_POS_10uL_SEQ01_1_28995.mzXML",
             MZ_H, "+", cal_pos)):
        g = grille(0.05, 20.0, 0.1, MU_MS)
        scans = scans_ms1(g, [(mz, MU_MS, 5000.0)], pol=pol,
                          calibrant=cal)
        scans += scans_ms2(MU_MS, "%.6f" % mz, (10.0, 20.0, 40.0),
                           pol=pol, num0=len(scans))
        ecrire_mzxml(os.path.join(ad, fic), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                     traces_uv_std())
        ecrire_parabens_ri(ad)
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-"),
                                  ligne_master(pol="POS",
                                               adduits="[M+H]+")])
    ecrire_ri_csv(B.RI_CSV, [["SEQ01", "NEG", "8.0", "800"],
                             ["SEQ01", "NEG", "11.0", "900"],
                             ["SEQ01", "POS", "8.0", "810"],
                             ["SEQ01", "POS", "11.0", "910"]])
    # acq1 + acq2 : hystar.method NON décodable -> REPLI
    # submethods.xml ; noms LC de SÉRIES différentes (« 240219B_ » /
    # « 240220A_ ») mais MÊME chromatographie -> RI moyen ;
    # acq3 : flux 0.400 = VRAIE différence chromatographique
    for ad in (a1, a2):
        ecrire_methode_hystar(
            ad, contenu='<?xml version="1.0"?>'
                       '<HyStarMethod></HyStarMethod>')
    ecrire_submethods(a1)
    ecrire_submethods(
        a2, contenu=CONTENU_SUBMETHODS.replace("240219B_LCMS",
                                               "240220A_LCMS"))
    ecrire_methode_hystar(
        a3, contenu='<?xml version="1.0" encoding="utf-8"?>\n'
                    "<HyStarMethod>\n"
                    " <Pump>\n"
                    '  <FlowRate Value="0.400"/>\n'
                    " </Pump>\n"
                    "</HyStarMethod>\n")
    nom1 = "240219B_LCMS_Phenomenex_XBC18_BEEMED_150-21-17_40_ACN045"
    nom2 = "240220A_LCMS_Phenomenex_XBC18_BEEMED_150-21-17_40_ACN045"
    chromato = "LCMS_Phenomenex_XBC18_BEEMED_150-21-17_40_ACN045"
    # runs 1-2 : acquisitions de MÊME méthode chromatographique
    # (codes de SÉRIE ignorés) -> RI moyen
    for ad in (a1, a2):
        con, err, journal = lancer(B, ad)
        verifier_communs("S35", con, err, journal, n_std=1)
    feuille = feuille_xlsx(B.SYNTHESE_XLSX)
    check("S35 : MÊME méthode chromatographique (noms LC de "
          "SÉRIES différentes) -> RI_parabens_moyen affiché "
          "(874 = (869 + 879) / 2)",
          'RI_parabens_mean' in feuille and "<v>874</v>" in feuille)
    check("S35 : variations RT/RI présentes (RT_variation 0.00 : "
          "même pic ; RI_parabens_variation 10 = |879 - 869|)",
          'RT_variation' in feuille and "<v>0.00</v>" in feuille
          and "RI_parabens_variation" in feuille and "<v>10</v>" in feuille)
    check("S35 : nombre d'analyses AFFICHÉ (RT_nb_analyses / "
          "RI_parabens_nb_analyses = 2 : acquisitions NEG + POS)",
          'RT_n_analyses' in feuille
          and 'RI_parabens_n_analyses' in feuille
          and feuille.count("<v>2</v>") == 2)
    check("S35 : top fragments CONSENSUS PAR POLARITÉ "
          "(ms2_top_fragments_neg_consensus + "
          "_pos_consensus) : polarité identifiable, les 2 "
          "cellules remplies",
          ">ms2_top_fragments_neg_consensus<" in feuille
          and ">ms2_top_fragments_pos_consensus<" in feuille
          and feuille.count("(100.0)") >= 2)
    rows = lire_master(B.MASTER_CSV)
    check("S35 : master 2 lignes mesurées (NEG + POS), noms LC "
          "BRUTS de séries différentes, MÊME chromatographie",
          len(rows) == 2
          and chromato in rows[0]['method']
          and chromato in rows[1]['method']
          and {r['method'] for r in rows} == {nom1, nom2})
    # run 3 : le POS re-mesuré avec une VRAIE différence
    # chromatographique (flux 0.400) -> RI non moyenné (vide)
    con, err, journal = lancer(B, a3)
    verifier_communs("S35", con, err, journal, n_std=1)
    feuille = feuille_xlsx(B.SYNTHESE_XLSX)
    check('S35 : méthode chromatographique DIFFÉRENTE (flow '
          "0.400) sur la 3e acquisition -> RI NON moyenné "
          "(cellule VIDE, 874 absent)",
          'RI_parabens_mean' in feuille and "<v>874</v>" not in feuille)
    check("S35 : RI_parabens_moyen VIDE mais RI_parabens_variation AFFICHÉE (10) : "
          "un pb de méthode ou un mauvais pic reste identifiable",
          "<v>10</v>" in feuille)
    check("S35 : RI_parabens_moyen VIDE mais RI_parabens_nb_analyses AFFICHÉ "
          "(2 : le re-mesurage a REMPLACÉ la ligne POS, le nombre "
          "suit la moyenne) ; RT_nb_analyses = 1 (RT GROUPÉ PAR "
          "MÉTHODE : les 2 lignes du run 3 sont de méthodes "
          "chromatographiques DIFFÉRENTES, groupe du premier vu)",
          'RI_parabens_n_analyses' in feuille
          and feuille.count("<v>2</v>") == 1
          and feuille.count("<v>1</v>") == 1)
    check("S35 : RT_moyen TOUJOURS affiché (10.06, "
          "indépendant des méthodes)",
          "<v>10.06</v>" in feuille)
    check("S35 : colonnes méthodes ABSENTES du classeur (le "
          "master seul les garde)",
          "mL/min" not in feuille
          and chromato not in feuille)
    rows = lire_master(B.MASTER_CSV)
    check("S35 : master 2 lignes (NEG + POS re-mesuré), méthode "
          'décodée (flow 0.400) DISTINCTE du nom LC de série',
          len(rows) == 2
          and any("240219B_LCMS" in r['method'] for r in rows)
          and any("0.400" in r['method'] for r in rows))



# ==================================================================
# S36 — historique : sauvegarde de reprise avant/après run
# ==================================================================
def sc_historique():
    titre("S36 — historique : version datée, « avant » figé, "
          "« outputs » à jour, historique.csv")
    d = scenario('history')
    configurer(B, d)
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0),
                       num0=len(scans))
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-")])
    # anciens fichiers de banque : la sauvegarde « avant » du run
    # doit les conserver intacts (point de reprise)
    open(B.MGF_SORTIE, "w").write("ANCIEN_MGF")
    open(B.SYNTHESE_XLSX, "wb").write(b"ANCIEN_XLSX")
    con, err, journal = lancer(B, d)
    verifier_communs("S36", con, err, journal, n_std=1, n_fichiers=1)
    versions = [v for v in os.listdir(B.DOSSIER_HISTORIQUE)
                if os.path.isdir(os.path.join(B.DOSSIER_HISTORIQUE, v))]
    check("S36 : une version datée unique créée "
          "(AAAAMMJJ_HHMMSS_ + nom du dossier)",
          len(versions) == 1
          and re.match(r"^\d{8}_\d{6}_", versions[0])
          and versions[0].endswith("_" + os.path.basename(d)))
    v = os.path.join(B.DOSSIER_HISTORIQUE, versions[0])
    check("S36 : « avant » conserve l'ANCIEN mgf + l'ancienne "
          "synthèse (point de reprise)",
          open(os.path.join(v, 'before', 'standards_bank_ms.mgf')).read()
          == "ANCIEN_MGF"
          and open(os.path.join(v, 'before',
                                'standards_bank_summary.xlsx'),
                   "rb").read() == b"ANCIEN_XLSX")
    check("S36 : « outputs » contient la banque amendée "
          "(mgf NOUVEAU + master + synthèse réelle)",
          open(os.path.join(v, "outputs",
                            'standards_bank_ms.mgf')).read() != "ANCIEN_MGF"
          and os.path.isfile(os.path.join(v, "outputs",
                                          'standards_bank_master.csv'))
          and os.path.getsize(os.path.join(
              v, "outputs", 'standards_bank_summary.xlsx')) > 100)
    lignes = open(B.HISTORIQUE_INDEX).read().splitlines()
    check("S36 : historique.csv 2 lignes : début puis OK "
          "(version_script + version datée)",
          len(lignes) == 3
          and lignes[1].split(";")[3] == 'start'
          and lignes[2].split(";")[3] == "OK"
          and lignes[2].split(";")[2] == B.VERSION_SCRIPT
          and versions[0] in lignes[1])
    check("S36 : console « Sauvegarde préalable » + « Historique : "
          "version »",
          'Backup before run' in con
          and 'History: version' in con)


# ==================================================================
# S37 — noms « Molécule_CAS_... » (dossier A du 26/10) : CAS trouvé
# APRÈS le nom + master vide (état laissé par le run raté) RÉGÉNÉRÉ
# ==================================================================
def sc_noms_cas_apres_nom():
    titre("S37 — noms « Molécule_CAS_... » (dossier A 26/10) : CAS "
          "trouvé + master vide RÉGÉNÉRÉ")
    # --- unitaires : le CAS peut être APRÈS le nom de la molécule
    infos = B.parse_nom_fichier(
        "Acacetin_480-44-4_POS10eV_RB3_01_22486.d")
    check("S37 : parse « Molécule_CAS_POS..._analyse » -> cas "
          "480-44-4, POS, analyse 22486",
          infos["cas"] == "480-44-4" and infos["polarity"] == "POS"
          and infos["analyse"] == "22486")
    infos = B.parse_nom_fichier(
        "Myricetin_529-44-2_NEG10eV_RC4_01_22570.d")
    check("S37 : parse « Nom_CAS_NEG... » -> 529-44-2, NEG, 22570",
          infos["cas"] == "529-44-2" and infos["polarity"] == "NEG"
          and infos["analyse"] == "22570")
    infos = B.parse_nom_fichier(
        "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML")
    check("S37 : ancien format « CAS_... » inchangé (cas + SEQ01)",
          infos["cas"] == "153-18-4" and infos["sequence"] == "SEQ01"
          and infos["suffixe_injection"] == "")
    infos = B.parse_nom_fichier("123456-78-9-2_NEG_1_28999.mzXML")
    check("S37 : suffixe d'injection « CAS-2 » conservé",
          infos["cas"] == "123456-78-9"
          and infos["suffixe_injection"] == "2")
    # --- unitaire : les 8 VRAIS noms du dossier A -> 4 composés
    huit = ["Acacetin_480-44-4_POS10eV_RB3_01_22486.d",
            "Acacetin_480-44-4_POS20eV_RB3_01_22487.d",
            "Acacetin_480-44-4_POS40eV_RB3_01_22488.d",
            "Apigenin_520-36-5_POS60eV_RB1_01_22553.d",
            "Apigenin_520-36-5_POS80eV_RB1_01_22480.d",
            "Catechin_154-23-4_POS10eV_RB4_01_22491.d",
            "Catechin_154-23-4_POS20eV_RB4_01_22492.d",
            "Myricetin_529-44-2_NEG10eV_RC4_01_22570.d"]
    m_sauve = B.MASTER_CSV
    B.MASTER_CSV = os.path.join(
        tempfile.mkdtemp(prefix="s37_"), "master_test.csv")
    try:
        lignes8 = B.generer_master_initial(huit)
    finally:
        B.MASTER_CSV = m_sauve
    check("S37 : dossier A réel (8 fichiers) -> master 4 lignes "
          "(4 composés)", len(lignes8) == 4)
    check("S37 : les 4 composés corrects (CAS, polarité, adduits "
          "= périmètre COMPLET de leur polarité, 68e)",
          {(r["cas"], r["polarity"]) for r in lignes8}
          == {("480-44-4", "POS"), ("520-36-5", "POS"),
              ("154-23-4", "POS"), ("529-44-2", "NEG")}
          and all(r["adduct"] == ";".join(B.adduits_pol(r["polarity"]))
                  for r in lignes8))
    # --- e2e : dossier avec master VIDE (état exact laissé par le
    # run raté du 26/10 sur le dossier A) -> régénéré + standards
    # mesurés malgré des noms « Molécule_CAS_... »
    d = scenario("noms_cas_apres_nom")
    configurer(B, d)
    c_sauve = B.CACHE_PUBCHEM
    B.CACHE_PUBCHEM = os.path.join(d, "cache_pubchem.json")
    try:
        # master « header only » : ce que le run raté a réellement
        # laissé dans le dossier de Stéphane
        with open(B.MASTER_CSV, "w", encoding="utf-8-sig",
                  newline="") as f:
            csv.writer(f, delimiter=";").writerow(
                ["feature_id", "name", "formula", "exact_mass",
                 "inchikey", "smiles", "cas", "adduct", "polarity"])
        # cache PubChem pré-rempli (pas d'internet dans le harnais)
        with open(B.CACHE_PUBCHEM, "w", encoding="utf-8") as f:
            json.dump({
                "480-44-4": {"name": "acacetin",
                             "formula": "C16H12O5",
                             "mass": 284.0685,
                             "inchikey": "CLEFTEST-ACACETINE-00",
                             "smiles": "Cc1ccccc1",
                             "iupac": "acacetin (test)"},
                "529-44-2": {"name": "myricetin",
                             "formula": "C15H10O8",
                             "mass": 318.0376,
                             "inchikey": "CLEFTEST-MYRICETINE-0",
                             "smiles": "Oc1ccccc1O",
                             "iupac": "myricetin (test)"}}, f)
        # run 1 : acacetine POS (nom « Molécule_CAS_... »)
        mz_aca = B.masse_theorique(284.0685, "[M+H]+")
        ficA = "Acacetin_480-44-4_POS10eV_RB3_01_22486.mzXML"
        g = grille(0.05, 20.0, 0.1, MU_MS)
        scansA = scans_ms1(
            g, [(mz_aca, MU_MS, 5000.0)], pol="+",
            calibrant=[(m, 1000.0)
                       for m in B.generer_masses_reference()
                       ["POS"][:3]])
        scansA += scans_ms2(MU_MS, "%.6f" % mz_aca,
                            (10.0, 20.0, 40.0, 60.0), pol="+",
                            num0=len(scansA))
        ecrire_mzxml(os.path.join(d, ficA), scansA)
        ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(ficA)[0],
                     traces_uv_std())
        # run 2 : myricétine NEG (nom « Molécule_CAS_... »)
        mz_myr = B.masse_theorique(318.0376, "[M-H]-")
        ficM = "Myricetin_529-44-2_NEG10eV_RC4_01_22570.mzXML"
        scansM = scans_ms1(g, [(mz_myr, MU_MS, 5000.0)], pol="-",
                          calibrant=CAL_PICS)
        scansM += scans_ms2(MU_MS, "%.6f" % mz_myr,
                            (10.0, 20.0, 40.0, 60.0), num0=len(scansM))
        ecrire_mzxml(os.path.join(d, ficM), scansM)
        ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(ficM)[0],
                     traces_uv_std())
        con, err, journal = lancer(B, d)
        verifier_communs("S37", con, err, journal, n_std=2,
                         n_fichiers=2)
        check("S37 : journal « existing master EMPTY ... regenerated "
              "from the file names »",
              "existing master EMPTY (header only, failed first "
              "run?) -> regenerated from the file names" in journal)
        check("S37 : journal « Master automatically generated "
              "(2 lines) »",
              "Master automatically generated: standards_bank_master"
              ".csv (2 lines)" in journal)
        check("S37 : PAS d'avertissement « no CAS at the start of "
              "the name »",
              "no CAS at the start of the name" not in journal)
        check("S37 : journal « expected compound (CAS from name): "
              "480-44-4 -> 13 target(s) » (POS complet, 69e)",
              "expected compound (CAS from name): 480-44-4"
              " -> 13 target(s)" in journal)
        check("S37 : journal « expected compound (CAS from name): "
              "529-44-2 -> 11 target(s) » (NEG complet, 69e)",
              "expected compound (CAS from name): 529-44-2"
              " -> 11 target(s)" in journal)
        check("S37 : identités complétées via le cache PubChem "
              "(2 molecules)",
              "PubChem 480-44-4:" in journal
              and "PubChem 529-44-2:" in journal
              and "Identity completed via PubChem/ChEBI/"
              "LIPID MAPS/Wikidata: 2 molecule(s)" in journal)
        rows = lire_master(B.MASTER_CSV)
        aca = [r for r in rows
               if r["feature_id"].startswith("480-44-4_POS_22486")]
        myr = [r for r in rows
               if r["feature_id"].startswith("529-44-2_NEG_22570")]
        check("S37 : acacetine mesurée 1x (seul [M+H]+ présent)",
              len(aca) == 1)
        check("S37 : identité PubChem reportée dans le master "
              "(name + formule)",
              bool(aca) and aca[0]["name"] == "acacetin"
              and aca[0]["formula"] == "C16H12O5")
        if aca:
            check("S37 : acacetine [M+H]+ RT = 10.06 (ré-ancré), qualité A, "
                  "pureté 100.0 %",
                  abs(float(aca[0]["measured_mz"]) - mz_aca) < 0.001
                  and aca[0]["RT_min"] == "10.06"
                  and aca[0]["quality"] == "A"
                  and aca[0]["uv_purity_pct"] == "100.0")
        check("S37 : myricétine mesurée 1x (seul [M-H]- présent)",
              len(myr) == 1)
        if myr:
            check("S37 : myricétine [M-H]- RT = 10.06 (ré-ancré), qualité A",
                  abs(float(myr[0]["measured_mz"]) - mz_myr) < 0.001
                  and myr[0]["RT_min"] == "10.06"
                  and myr[0]["quality"] == "A")
        txt_mgf = open(B.MGF_SORTIE, encoding="utf-8").read()
        check("S37 : MGF 10 blocs (1 MS1 + 4 MS2 par composé)",
              txt_mgf.count("BEGIN IONS") == 10)
    finally:
        B.CACHE_PUBCHEM = c_sauve


# ==================================================================
# S38 — AMENDEMENT de la banque : MGF MS INCRÉMENTÉ (spectres des
#      autres dossiers CONSERVÉS) + analyses déjà traitées PASSÉES
# ==================================================================
def sc_amendement_mgf_saut():
    titre("S38 — banque incrémentée : MGF MS conservé + analyses "
          "déjà traitées passées (SAUTER_ANALYSES_BANQUE)")
    d = scenario("amendement_mgf")
    configurer(B, d)
    montage_rutine_blanc(d)
    # bloc MS « étranger » (analyse d'un AUTRE dossier) déjà dans le
    # MGF : il doit SURVIVRE à chaque run — la banque s'incrémente
    with open(B.MGF_SORTIE, "w", encoding="utf-8") as f:
        f.write("BEGIN IONS\n"
                "FEATURE_ID=999-99-9_POS_11111_[M+H]+_MS1\n"
                "NAME=fake compound | [M+H]+\n"
                "PEAKMASS=100.0000\n"
                "END IONS\n\n")
    # run 1 : mesure les 2 rutine -> MGF = bloc étranger + blocs neufs
    con, err, journal = lancer(B, d)
    verifier_communs("S38", con, err, journal, n_std=1, n_fichiers=3)
    mgf1 = open(B.MGF_SORTIE, encoding="utf-8").read()
    check("S38 : run 1 — le bloc MS de l'analyse ÉTRANGÈRE est "
          "CONSERVÉ (le MGF n'est plus effacé)",
          "999-99-9_POS_11111" in mgf1
          and "153-18-4" in mgf1)
    n_run1 = mgf1.count("BEGIN IONS")
    # 11 blocs mesuré : 2 analyses × (MS1 + composite + 3 énergies
    # MS2) + 1 bloc ÉTRANGER seedé = le MGF n'est PAS effacé en
    # début de run (v9) donc l'étranger SURVIT au run 1
    check("S38 : run 1 — MGF amendé : étranger (1) + 10 blocs du "
          "run SANS duplication",
          n_run1 == 11
          and mgf1.count("999-99-9") == 1)
    # run 2 : re-mesure -> les blocs re-mesurés REMPLACENT leurs
    # anciens (pas de duplication), l'étranger reste
    con, err, journal = lancer(B, d)
    verifier_communs("S38", con, err, journal, n_std=1, n_fichiers=3)
    mgf2 = open(B.MGF_SORTIE, encoding="utf-8").read()
    check("S38 : run 2 (re-mesure) — MGF STABLE : remplacement SANS "
          "duplication, l'étranger toujours là",
          mgf2.count("BEGIN IONS") == n_run1
          and mgf2.count("999-99-9") == 1
          and "MS MGF amended" in con)
    master_avant = open(B.MASTER_CSV,
                        encoding="utf-8-sig").read()
    # run 3 : SAUTER_ANALYSES_BANQUE = True -> les 2 analyses rutine
    # déjà dans la banque sont PASSÉES (seul le blanc est traité)
    B.SAUTER_ANALYSES_BANQUE = True
    try:
        con, err, journal = lancer(B, d)
    finally:
        B.SAUTER_ANALYSES_BANQUE = False
    # bandeau : chaque fichier passé est annoncé par une ligne
    # « ! <fichier>: analysis already in the bank -> SKIPPED »
    # (le print « ALREADY IN THE BANK: skipped » va au JOURNAL,
    # pas à la console — piège connu du harnais)
    check("S38 : run 3 (SAUTER) — les 2 analyses rutine déjà dans "
          "la banque sont PASSÉES (bandeau)",
          con.count("analysis already in the bank -> "
                    "SKIPPED (not re-measured)") == 2
          and "file(s) skipped — analysis already in the bank" in con)
    rep38 = open(B.RAPPORT_MD, encoding="utf-8").read()
    check("S38 : run 3 — report : « Files processed: 1 (+2 skipped "
          "— already in the bank) » + ligne Global checks",
          "(+2 skipped — already in the bank)" in rep38
          and "Files processed: 1" in rep38
          and "Files already in the bank (skipped): 2" in rep38
          and "SAUTER_ANALYSES_BANQUE = False" in rep38)
    check("S38 : run 3 — master et MGF INCHANGÉS (aucune re-mesure : "
          "les données restent, le temps est gagné)",
          open(B.MASTER_CSV,
               encoding="utf-8-sig").read() == master_avant
          and open(B.MGF_SORTIE,
                   encoding="utf-8").read() == mgf2)


# ==================================================================
# ==================================================================
# S39 — INVITE INTERACTIVE : le script DEMANDE le chemin du dossier
#      de données quand le double-clic ne trouve rien (retour de
#      Stéphane : « je ne peux pas sélectionner le chemin »)
# ==================================================================
def sc_invite_dossier():
    titre("S39 — invite interactive : chemin demandé au clavier")
    d = scenario('invite')
    configurer(B, d)
    montage_rutine_blanc(d)

    class FauxStdin:
        def __init__(self, lignes):
            self.lignes = list(lignes)
        def isatty(self):
            return True
        def readline(self, *a):
            return self.lignes.pop(0) if self.lignes else chr(10)

    vrai_stdin = sys.stdin
    # -- stdin NON interactif (harnais, redirections) -> None
    sys.stdin = io.StringIO("")
    try:
        check("S39 : stdin non interactif -> None "
              "(harnais jamais bloqué)",
              B.demander_dossier(d) is None)
    finally:
        sys.stdin = vrai_stdin

    # -- chemin GLISSÉ-COLLÉ dans la console : guillemets Windows
    #    + espaces -> nettoyé
    sous = os.path.join(d, "sous dossier avec espaces")
    os.makedirs(sous, exist_ok=True)
    sys.stdin = FauxStdin(['  "%s"  %s' % (sous, chr(10))])
    try:
        check("S39 : chemin glissé-collé (guillemets + espaces) "
              "NETTOYÉ", B.demander_dossier(d) == sous)

        # -- un dossier .d collé : accepté tel quel (le run le
        #    résout en dossier parent, comme le glisser-déposer)
        dd = os.path.join(d, "Commercial_Std.d")
        os.makedirs(dd, exist_ok=True)
        sys.stdin = FauxStdin(['"%s"%s' % (dd, chr(10))])
        check("S39 : dossier .d accepté tel quel",
              B.demander_dossier(d) == dd)

        # -- chemin inexistant puis Entrée vide -> None
        sys.stdin = FauxStdin([r"C:\nexiste\pas" + chr(10), chr(10)])
        check("S39 : chemin inexistant (« folder not found ») puis "
              "Entrée vide -> None",
              B.demander_dossier(d) is None)
    finally:
        sys.stdin = vrai_stdin

    # -- run COMPLET : double-clic dans un dossier VIDE (comme le
    #    NEW de Stéphane), l'invite donne le dossier rutine+blanc
    new = os.path.join(d, "NEW")
    os.makedirs(new, exist_ok=True)
    con_buf = io.StringIO()
    vrai_stdout = sys.stdout
    B.DOSSIER_MZXML = new
    B._CONSOLE = None
    B._JOURNAL_FH = None
    B._DERNIERE_LIGNE = ""
    B.sys.argv = [SCRIPT]
    err39 = "PAS_DE_SYSTEMEXIT"
    sys.stdout = con_buf
    B.DECISION_FIN = True
    sys.stdin = FauxStdin([d + chr(10), 'a' + chr(10)])
    try:
        B.main()
    except SystemExit as e:
        err39 = e
    finally:
        B._CONSOLE = None          # AVANT de restaurer (piège)
        B._JOURNAL_FH = None
        sys.stdout = vrai_stdout
        sys.stdin = vrai_stdin
        B.DOSSIER_MZXML = d
        B.DECISION_FIN = False
    con39 = con_buf.getvalue()
    check("S39 : invite affichée (« No data found in: » + "
          "« Enter the data folder path »)",
          'No data found in:' in con39
          and 'Enter the data folder path' in con39)
    check("S39 : run sans erreur (pas d'exception)",
          err39 == "PAS_DE_SYSTEMEXIT")
    rows39 = lire_master(B.MASTER_CSV)
    check("S39 : dossier DONNÉ INTERACTIVEMENT traité (master 4 "
          "lignes rutine)", len(rows39) == 4
          and {r["cas"] for r in rows39} == {"153-18-4"})
    check("S39 : bandeau Data : 3 mzXML file(s)",
          "Data        : 3 mzXML file(s)" in con39)

    # -- Entrée vide immédiatement : l'erreur de configuration
    #    normale reste INCHANGÉE (sys.exit(1))
    con_buf2 = io.StringIO()
    B.DOSSIER_MZXML = new
    B._CONSOLE = None
    B._JOURNAL_FH = None
    B._DERNIERE_LIGNE = ""
    err40 = "PAS_DE_SYSTEMEXIT"
    sys.stdout = con_buf2
    B.DECISION_FIN = False
    sys.stdin = FauxStdin([chr(10)])
    try:
        B.main()
    except SystemExit as e:
        err40 = e
    finally:
        B._CONSOLE = None
        B._JOURNAL_FH = None
        sys.stdout = vrai_stdout
        sys.stdin = vrai_stdin
        B.DOSSIER_MZXML = d
    con40 = con_buf2.getvalue()
    check("S39 : Entrée vide -> « CONFIGURATION TO FIX » + "
          "sys.exit(1) INCHANGÉS",
          'CONFIGURATION TO FIX' in con40
          and isinstance(err40, SystemExit)
          and err40.code == 1)


# ==================================================================
# S40 — PREVIEW : pré-visualisation des écarts RT / ppm vs banque
#      pour décider d'amender ou non (RIEN n'est écrit)
# ==================================================================
def sc_preview_ecarts():
    titre("S40 — PREVIEW : écarts RT / ppm vs banque, rien n'est "
           "écrit")
    d = scenario('preview')
    configurer(B, d)
    montage_rutine_blanc(d)
    # master seedé : rutine RT 12.00 / 2.50 ppm AVEC raw_file
    # (le couple (CAS, analyse) est dans la banque -> en PREVIEW le
    # SAUTER doit être IGNORÉ) + quercétine ABSENTE du dossier
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-"),
                                  ligne_master(cas="117-39-5",
                                               masse="302.0427",
                                               adduits="[M-H]-",
                                               nom="quercetin")])
    with open(B.MASTER_CSV, "r", encoding="utf-8-sig",
              newline="") as f:
        lg = list(csv.DictReader(f, delimiter=";"))
    for r in lg:
        if r.get("cas") == "153-18-4":
            r['RT_min'] = "12.00"
            r['error_ppm'] = "2.50"
            r['raw_file'] = ("153-18-4_10ugmL_Eau-MeOH_NEG_10uL_"
                             "SEQ01_1_28994.mzXML")
    with open(B.MASTER_CSV, "w", encoding="utf-8-sig",
              newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lg[0]),
                           delimiter=";")
        w.writeheader()
        w.writerows(lg)
    master_avant = open(B.MASTER_CSV,
                        encoding="utf-8-sig").read()
    # chemins RÉELS de la banque (le run PREVIEW redirige les
    # sorties vers un dossier temporaire -> il faut les tester
    # séparément et les RESTAURER pour le run 2)
    sy, rp, me, mgf, uv = (B.SYNTHESE_XLSX, B.RAPPORT_MD,
                           B.METHODS_CSV, B.MGF_SORTIE, B.UV_MGF)

    # -- run 1 : PREVIEW = True (SAUTER=True doit être IGNORÉ)
    B.PREVIEW = True
    B.SAUTER_ANALYSES_BANQUE = True
    try:
        con, err, journal = lancer(B, d)
    finally:
        B.PREVIEW = False
        B.SAUTER_ANALYSES_BANQUE = False
        B.SYNTHESE_XLSX, B.RAPPORT_MD = sy, rp
        B.METHODS_CSV, B.MGF_SORTIE, B.UV_MGF = me, mgf, uv
    check("S40 : run PREVIEW sans erreur", err is None)
    check("S40 : bandeau final « PREVIEW — NOTHING WRITTEN TO THE "
          "BANK »", 'PREVIEW — NOTHING WRITTEN TO THE BANK' in con)
    check("S40 : bandeau d'en-tête « PREVIEW MODE: nothing will "
          "be written (comparison only) »",
          'PREVIEW MODE: nothing will be written' in con)
    check("S40 : SAUTER ignoré en PREVIEW (tout re-mesuré pour la "
          "comparaison, AUCUN « ALREADY IN THE BANK », bandeau "
          "« SAUTER ignored » SUPPRIMÉ)",
          'ALREADY IN THE BANK' not in con
          and 'SAUTER_ANALYSES_BANQUE ignored' not in con)
    check("S40 : TABLEAU aligné des composés en banque (17e) —"
          " ligne rutin « 12.00 / 10.10 / dRT 1.90 » avec verdict"
          " « ALERT » en colonne dédiée",
          any(("12.00" in l and "10.10" in l and "1.90" in l
               and "ALERT" in l)
              for l in con.splitlines()))
    check("S40 : explication du verdict ALERT conservée"
          " (méthode LC différente / mauvais pic)",
          'different LC method or bad peak' in con)
    check("S40 : écarts de masse en colonne « 2.50 -> 0.01 »",
          '2.50 -> 0.01' in con)
    check("S40 : ligne des flags O (17e) — tous les composés"
          " mesurés sont flaggués -> « O would write NOTHING »",
          'ALL with an ALERT flag' in con
          and 'O would write NOTHING' in con)
    check("S40 : consigne d'amendement « run again and answer A »"
          " étendue au choix O (amend ONLY the compounds without"
          " alert flag)",
          'To AMEND the bank for real: run again and answer A'
          in con
          and 'O (amend ONLY the compounds without alert flag)'
          in con)
    check("S40 : master INCHANGÉ octet pour octet",
          open(B.MASTER_CSV, encoding="utf-8-sig").read()
          == master_avant)
    check("S40 : PAS de summary / report / registre écrits dans "
          "la banque",
          not os.path.exists(sy) and not os.path.exists(rp)
          and not os.path.exists(me))
    check("S40 : PAS de MGF MS / MGF UV écrits dans la banque",
          not os.path.exists(mgf) and not os.path.exists(uv))
    check("S40 : PAS d'historique en PREVIEW",
          not os.path.exists(B.HISTORIQUE_INDEX))
    check("S40 : la ligne « PREVIEW: no backup/history needed » "
          "n'est PLUS affichée (26e correctif : demande de "
          "Stéphane, ligne devenue redondante)",
          'no backup/history needed' not in con)
    check("S40 : quercétine ABSENTE du dossier intacte dans le "
          "master", any(r.get("cas") == "117-39-5"
                         for r in lire_master(B.MASTER_CSV)))

    # -- run 2 : PREVIEW = False -> amendement réel normal
    con, err, journal = lancer(B, d)
    rows = lire_master(B.MASTER_CSV)
    check("S40 : run normal -> master AMENDÉ (rutine re-mesurée, "
          "le 12.00 a disparu, quercétine conservée)",
          err is None
          and not any(r.get('RT_min') == "12.00" for r in rows)
          and any(r.get("cas") == "153-18-4"
                  and r.get("RT_min") not in ("", None)
                  for r in rows)
          and any(r.get("cas") == "117-39-5" for r in rows))
    check("S40 : run normal -> report écrit au côté du master",
          os.path.exists(rp))


# ==================================================================
# S41 — SOURCES WEB DE SECOURS : PubChem introuvable -> ChEBI puis
#      LIPID MAPS puis WIKIDATA (requete_url SIMULÉE, pas
#      d'internet au harnais)
# ==================================================================
# ==================================================================
# S42 — DÉCISION À LA FIN : vision RT globale puis question
#      A (amend maintenant) / [Entrée] (rien) ; console épurée
#      pendant la mesure (le harnais ne doit jamais être bloqué)
# ==================================================================
def sc_mode_interactif():
    titre("S42 — décision à la fin : vision RT puis A (amend) ou"
           " [Entrée] (rien)")
    d = scenario('mode_interactif')
    configurer(B, d)
    montage_rutine_blanc(d)

    class FauxStdin:
        def __init__(self, lignes):
            self.lignes = list(lignes)

        def isatty(self):
            return True

        def readline(self, *a):
            return (self.lignes.pop(0) if self.lignes
                    else chr(10))

    vrai_stdin = sys.stdin
    # -- stdin NON interactif -> None (harnais jamais bloqué)
    sys.stdin = io.StringIO("")
    try:
        check("S42 : stdin non interactif -> None "
              "(lancements automatisés jamais bloqués)",
              B.decision_amendement(0) is None)
    finally:
        sys.stdin = vrai_stdin
    # -- Entrée -> False (RIEN écrit, le choix sûr)
    sys.stdin = FauxStdin([chr(10)])
    try:
        check("S42 : [Entrée] -> rien écrire (choix sûr)",
              B.decision_amendement(3) is False)
    finally:
        sys.stdin = vrai_stdin
    # -- a -> True (AMEND maintenant)
    sys.stdin = FauxStdin(['a' + chr(10)])
    try:
        check("S42 : A -> amender la banque maintenant",
              B.decision_amendement(3) is True)
    finally:
        sys.stdin = vrai_stdin
    # -- o (17e) -> 'OK' : amender SEULEMENT les composés SANS
    #    alerte (1 flaggué / 1 sain dans le dict des verdicts)
    sys.stdin = FauxStdin(['o' + chr(10)])
    try:
        check("S42 : O -> 'OK' (amend ONLY the compound(s)"
              " WITHOUT alert flag — 1 passed)",
              B.decision_amendement(
                  3, {"153-18-4": True, "117-39-5": False})
              == 'OK')
    finally:
        sys.stdin = vrai_stdin
    # -- o SANS aucun flaggué -> True (rien à passer, comme A)
    sys.stdin = FauxStdin(['o' + chr(10)])
    try:
        check("S42 : O sans alerte -> True (rien à passer,"
              " comme A)", B.decision_amendement(3) is True)
    finally:
        sys.stdin = vrai_stdin
    # -- o avec TOUT flaggué -> False + message explicite
    sys.stdin = FauxStdin(['o' + chr(10)])
    try:
        check("S42 : O tous flaggués -> False (« nothing would"
              " be written »)",
              B.decision_amendement(3, {"153-18-4": True}) is False)
    finally:
        sys.stdin = vrai_stdin
    # -- oui n'est PLUS un synonyme de A (17e) : réponse
    #    incomprise -> re-demandée puis n -> False
    sys.stdin = FauxStdin(['oui' + chr(10), 'n' + chr(10)])
    try:
        check("S42 : OUI n'est PLUS accepté comme A (O = choix"
              " sélectif désormais) -> re-demandée puis N ->"
              " rien écrire",
              B.decision_amendement(3, {"117-39-5": False})
              is False)
    finally:
        sys.stdin = vrai_stdin
    # -- réponse incomprise puis n -> False
    sys.stdin = FauxStdin(['x' + chr(10), 'n' + chr(10)])
    try:
        check("S42 : réponse incomprise -> re-demandée, puis N -> "
              "rien écrire", B.decision_amendement(3) is False)
    finally:
        sys.stdin = vrai_stdin
    # -- 3 réponses incomprises -> False par défaut
    sys.stdin = FauxStdin(['x' + chr(10)] * 3)
    try:
        check("S42 : 3 réponses incomprises -> RIEN par défaut",
              B.decision_amendement(3) is False)
    finally:
        sys.stdin = vrai_stdin

    # -- filtre console ÉPURÉE (unit checks _visible_console)
    buf_ep = io.StringIO()
    B._CONSOLE_EPUREE = True
    B._CONSOLE = buf_ep
    try:
        B.dire("  method: routine mzXML export")
        check("S42 : console épurée — « method: » MASQUÉ",
              "method:" not in buf_ep.getvalue())
        B.dire("  ! attention: alerte par fichier")
        check("S42 : console épurée — alerte « ! » d’un fichier "
              "MASQUÉE (28e : journal seul, l’essentiel part au "
              "report de fin)",
              "! attention" not in buf_ep.getvalue())
        B.dire("  ! data storage UNREACHABLE (link down)")
        check("S42 : console épurée — pause de stockage "
              "« UNREACHABLE » TOUJOURS VISIBLE",
              "UNREACHABLE" in buf_ep.getvalue())
        B.dire("    PAUSED — the run will CONTINUE by itself")
        check("S42 : console épurée — « PAUSED » TOUJOURS VISIBLE",
              "PAUSED" in buf_ep.getvalue())
        B.dire("  ! standards_bank_master.csv: original file "
              "open/locked (close it before the run)")
        check("S42 : console épurée — alerte ACTIONNABLE "
              "« open/locked » VISIBLE (l’utilisateur peut "
              "agir : fermer le fichier)",
              "open/locked" in buf_ep.getvalue())
        B.dire("[####------]  40 %  RUN 1/3: file")
        check("S42 : console épurée — progression « [ » VISIBLE",
              "RUN 1/3" in buf_ep.getvalue())
    finally:
        B._CONSOLE = None
        B._CONSOLE_EPUREE = False

    # -- master seedé comme S40 (rutine RT 12.00 / 2.50 ppm +
    #    raw_file : la comparaison PREVIEW a quelque chose à dire)
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-"),
                                 ligne_master(cas="117-39-5",
                                              masse="302.0427",
                                              adduits="[M-H]-",
                                              nom="quercetin")])
    with open(B.MASTER_CSV, "r", encoding="utf-8-sig",
              newline="") as f:
        lg = list(csv.DictReader(f, delimiter=";"))
    for r in lg:
        if r.get("cas") == "153-18-4":
            r['RT_min'] = "12.00"
            r['error_ppm'] = "2.50"
            r['raw_file'] = ("153-18-4_10ugmL_Eau-MeOH_NEG_10uL_"
                             "SEQ01_1_28994.mzXML")
    with open(B.MASTER_CSV, "w", encoding="utf-8-sig",
              newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lg[0]),
                           delimiter=";")
        w.writeheader()
        w.writerows(lg)
    master_avant = open(B.MASTER_CSV,
                        encoding="utf-8-sig").read()
    sy, rp, me, mgf, uv = (B.SYNTHESE_XLSX, B.RAPPORT_MD,
                           B.METHODS_CSV, B.MGF_SORTIE, B.UV_MGF)

    # -- RUN COMPLET interactif [Entrée] : mesure d'abord, RIEN
    #    écrit
    B.PREVIEW = False
    B.DECISION_FIN = True
    sys.stdin = FauxStdin([chr(10)])
    try:
        con, err, journal = lancer(B, d)
    finally:
        B.PREVIEW = False
        B.DECISION_FIN = False
        sys.stdin = vrai_stdin
        B.SYNTHESE_XLSX, B.RAPPORT_MD = sy, rp
        B.METHODS_CSV, B.MGF_SORTIE, B.UV_MGF = me, mgf, uv
    check("S42 : run interactif [Entrée] -> run sans erreur "
          "(rien écrit)", err is None)
    check("S42 : bandeau « MEASUREMENT FIRST: the AMEND decision "
          "comes at the END of the run »",
          'MEASUREMENT FIRST: the AMEND decision comes'
          ' at the END of the run' in con)
    check("S42 : console ÉPURÉE — « method: » et « acquisition "
          "date: » ABSENTS de la console",
          'method:' not in con and 'acquisition date:' not in con)
    check("S42 : progression des fichiers VISIBLE (barre RUN)",
          'RUN 2/3' in con)
    check("S42 : vision globale « RT SUMMARY of this run » "
          "affichée à la fin", 'RT SUMMARY of this run' in con)
    check("S42 : question « AMEND the bank with these N "
          "analysis(es)? » affichée",
          'AMEND the bank with these' in con)
    check("S42 : [Entrée] -> « Nothing written — the bank is "
          "unchanged. »",
          'Nothing written — the bank is unchanged.' in con)
    check("S42 : master INCHANGÉ octet pour octet (rien écrit)",
          open(B.MASTER_CSV, encoding="utf-8-sig").read()
          == master_avant)
    check("S42 : messages « Bank still untouched » (brouillon"
          " en construction, master en attente de la réponse)",
          'building the DRAFT report' in con
          and 'the master is written only if you answer A'
          in con)
    m_draft = re.search(r"DRAFT report \(bank NOT amended yet"
                        r" — read it at your own pace, the question"
                        r" waits\): (\S+)", con)
    check("S42 : rapport BROUILLON généré — chemin affiché et"
          " fichier EXISTANT dans le temporaire",
          m_draft is not None
          and os.path.exists(m_draft.group(1)))
    check("S42 : le brouillon porte la ligne DRAFT en en-tête",
          m_draft is not None
          and os.path.exists(m_draft.group(1))
          and 'DRAFT — generated BEFORE the AMEND question'
          in open(m_draft.group(1),
                  encoding='utf-8').read())
    check("S42 : rapport réel ABSENT de la banque après"
          " [Entrée] (rien écrit)", not os.path.exists(rp))
    check("S42 : consigne « run again and answer A » affichée "
          "après la comparaison",
          'run again and answer A' in con)

    # -- RUN COMPLET interactif A : AMEND SANS RELANCE, la banque
    #    est écrite avec les mesures de ce run
    B.PREVIEW = False
    B.DECISION_FIN = True
    sys.stdin = FauxStdin(['a' + chr(10)])
    try:
        con2, err2, journal2 = lancer(B, d)
    finally:
        B.PREVIEW = False
        B.DECISION_FIN = False
        sys.stdin = vrai_stdin
        B.SYNTHESE_XLSX, B.RAPPORT_MD = sy, rp
        B.METHODS_CSV, B.MGF_SORTIE, B.UV_MGF = me, mgf, uv
    rows = lire_master(B.MASTER_CSV)
    check("S42 : run interactif A -> AMEND sans erreur ni "
          "relance", err2 is None)
    check("S42 : bandeau « AMEND NOW: writing the bank »",
          'AMEND NOW: writing the bank' in con2)
    check("S42 : master AMENDÉ (rutine re-mesurée, le 12.00 a "
          "disparu, quercétine conservée)",
          not any(r.get('RT_min') == "12.00" for r in rows)
          and any(r.get("cas") == "153-18-4"
                  and r.get("RT_min") not in ("", None)
                  for r in rows)
          and any(r.get("cas") == "117-39-5" for r in rows))
    check("S42 : report écrit au côté du master après AMEND",
          os.path.exists(rp))
    check("S42 : MGF MS écrit au côté du master (migration du "
          "MGF temporaire au commit)", os.path.exists(mgf))
    check("S42 : rapport BROUILLON aussi généré AVANT la question"
          " du run A (rapport d’abord, décision ensuite)",
          'DRAFT report' in con2)


# ==================================================================
# S43 — PAUSE ET REPRISE : coupure du lien de stockage des données
# ==================================================================
def sc_reprise_stockage():
    titre("S43 — pause et reprise : lien de stockage coupé")
    d = scenario("reprise_stockage")
    d_ok = os.path.join(d, "serveur_ok")
    os.makedirs(d_ok)
    d_ko = os.path.join(d, "serveur_perdu")
    reels_sleep = B.time.sleep

    def bug_logiciel():
        raise ValueError("bug logiciel")

    # 1. erreur logicielle (dossier joignable) -> remontée immédiate
    dort = {"n": 0}

    def sommeil_compteur(x):
        dort["n"] += 1

    B.time.sleep = sommeil_compteur
    try:
        try:
            B.reprise_stockage(os.path.join(d_ok, "a.d"),
                               bug_logiciel)
            check("S43 : erreur logicielle remontée", False)
        except ValueError:
            check("S43 : erreur logicielle (dossier joignable) -> "
                  "remontée IMMÉDIATE, aucune pause",
                  dort["n"] == 0)
    finally:
        B.time.sleep = reels_sleep

    # 2. REPRISE_STOCKAGE = False -> remontée immédiate
    B.REPRISE_STOCKAGE = False
    B.time.sleep = sommeil_compteur
    try:
        try:
            B.reprise_stockage(os.path.join(d_ko, "b.d"),
                               bug_logiciel)
            check("S43 : reprise désactivée remontée", False)
        except ValueError:
            check("S43 : REPRISE_STOCKAGE = False -> remontée "
                  "IMMÉDIATE même dossier injoignable",
                  dort["n"] == 0)
    finally:
        B.REPRISE_STOCKAGE = True
        B.time.sleep = reels_sleep

    # 3. coupure -> pause -> reconnexion au 1er contrôle -> relecture
    etat = {"appels": 0}

    def lecture_capricieuse():
        etat["appels"] += 1
        if etat["appels"] == 1:
            raise OSError("network path unavailable")
        return 42

    def sommeil_reco(x):
        etat.setdefault("controles", 0)
        etat["controles"] = etat["controles"] + 1
        os.makedirs(d_ko)  # le lien revient au 1er contrôle

    console = io.StringIO()
    c_sauve = B._CONSOLE
    B._CONSOLE = console
    B.time.sleep = sommeil_reco
    try:
        r = B.reprise_stockage(os.path.join(d_ko, "c.d"),
                               lecture_capricieuse)
        txt = console.getvalue()
        check("S43 : coupure -> PAUSE puis reconnexion -> fichier "
              "RELU (résultat 42, 2 appels)",
              r == 42 and etat["appels"] == 2
              and etat["controles"] == 1)
        check("S43 : bandeaux console UNREACHABLE / PAUSED / "
              "storage back / RE-READ",
              "UNREACHABLE" in txt and "PAUSED" in txt
              and "storage back" in txt and "RE-READ" in txt)
    finally:
        B._CONSOLE = c_sauve
        B.time.sleep = reels_sleep

    # 4. still waiting après >= 1 min de contrôles (31 x 2 s)
    d_ko2 = os.path.join(d, "serveur_perdu_2")
    etat2 = {"controles": 0, "appels": 0}

    def lecture_ko2():
        etat2["appels"] += 1
        if etat2["appels"] == 1:
            raise OSError("network path unavailable")
        return 42

    def sommeil_compteur2(x):
        etat2["controles"] = etat2["controles"] + 1
        if etat2["controles"] == 31:
            os.makedirs(d_ko2)  # reconnexion après 31 contrôles

    s_sauve = B.REPRISE_STOCKAGE_S
    B.REPRISE_STOCKAGE_S = 2
    console2 = io.StringIO()
    B._CONSOLE = console2
    B.time.sleep = sommeil_compteur2
    try:
        r2 = B.reprise_stockage(os.path.join(d_ko2, "e.d"),
                                lecture_ko2)
        txt2 = console2.getvalue()
        check("S43 : still waiting affiché chaque minute, attente "
              "totale 1 min 02 s (31 contrôles à 2 s)",
              r2 == 42 and "still waiting (" in txt2
              and "storage back after 1 min 02 s" in txt2)
    finally:
        B.REPRISE_STOCKAGE_S = s_sauve
        B._CONSOLE = c_sauve
        B.time.sleep = reels_sleep

    # 5. 2e échec dossier redevenu joignable -> remontée après UNE pause
    d_ko3 = os.path.join(d, "serveur_perdu_3")
    etat3 = {"appels": 0, "controles": 0}

    def toujours_ko():
        etat3["appels"] += 1
        raise OSError("toujours mort")

    def sommeil_reco3(x):
        etat3["controles"] += 1
        os.makedirs(d_ko3)

    B.time.sleep = sommeil_reco3
    try:
        try:
            B.reprise_stockage(os.path.join(d_ko3, "f.d"),
                               toujours_ko)
            check("S43 : 2e échec remontée", False)
        except OSError:
            check("S43 : 2e échec dossier redevenu joignable -> "
                  "remontée après UNE seule pause",
                  etat3["appels"] == 2 and etat3["controles"] == 1)
    finally:
        B.time.sleep = reels_sleep

    # 6. 41e — pause BORNÉE : REPRISE_STOCKAGE_MAX_S dépassé ->
    #    StockageInjoignable + message GIVEN UP (run continue)
    d_ko4 = os.path.join(d, "serveur_perdu_4")
    etat4 = {"controles": 0, "appels": 0}

    def toujours_ko4():
        etat4["appels"] += 1
        raise OSError("network path unavailable")

    def sommeil_jamais(x):
        etat4["controles"] += 1        # le lien ne revient JAMAIS

    m_sauve = B.REPRISE_STOCKAGE_MAX_S
    s_sauve2 = B.REPRISE_STOCKAGE_S
    B.REPRISE_STOCKAGE_MAX_S = 4
    B.REPRISE_STOCKAGE_S = 2
    console4 = io.StringIO()
    B._CONSOLE = console4
    B.time.sleep = sommeil_jamais
    try:
        try:
            B.reprise_stockage(os.path.join(d_ko4, "g.d"),
                               toujours_ko4)
            check("S43 : pause bornée exception levée", False)
        except B.StockageInjoignable:
            txt4 = console4.getvalue()
            check("S43 : 41e pause BORNÉE -> StockageInjoignable "
                  "après REPRISE_STOCKAGE_MAX_S (message GIVEN UP, "
                  "1 lecture, 1 contrôle)",
                  "GIVEN UP" in txt4 and "UNREACHABLE" in txt4
                  and etat4["appels"] == 1
                  and etat4["controles"] == 1)
    finally:
        B.REPRISE_STOCKAGE_MAX_S = m_sauve
        B.REPRISE_STOCKAGE_S = s_sauve2
        B._CONSOLE = c_sauve
        B.time.sleep = reels_sleep

    # 7. 41e — un .d dont la copie locale a ÉCHOUÉ n'est plus
    #    JAMAIS recopié ce run (memo _COPIE_LOCALE_ECHECS)
    copie_appels = {"n": 0}
    reels_copytree = B.shutil.copytree

    def copytree_ko(s, dst):
        copie_appels["n"] += 1
        raise OSError("WiFi coupé pendant la copie")

    B.shutil.copytree = copytree_ko
    try:
        d_src = os.path.join(d, "MonInj_123-45-6_NEG_01_12345.d")
        os.makedirs(d_src)
        r1 = B.preparer_copie_d(d_src)
        r2 = B.preparer_copie_d(d_src)
        check("S43 : 41e échec de copie -> repli (original, None) "
              "puis re-copie ÉVITÉE au 2e appel (nom mémorisé)",
              r1 == (d_src, None) and r2 == (d_src, None)
              and copie_appels["n"] == 1
              and os.path.basename(d_src)
              in B._COPIE_LOCALE_ECHECS)
    finally:
        B.shutil.copytree = reels_copytree
        B._COPIE_LOCALE_ECHECS.clear()


def sc_sources_secours():
    titre("S41 — sources de secours ChEBI / LIPID MAPS / Wikidata "
           "(PubChem introuvable)")
    d = scenario("sources_secours")
    configurer(B, d)
    c_sauve = B.CACHE_PUBCHEM
    r_sauve = B.requete_url
    B.CACHE_PUBCHEM = os.path.join(d, "cache_pubchem.json")

    def faux(url, binaire=False, source="PubChem", tentatives=2):
        # PubChem : 404 PARTOUT ; ChEBI : la quercétine (par CAS) ;
        # LIPID MAPS : le lipide (par CAS) ; le reste : introuvable
        if "ebi.ac.uk" in url and "117-39-5" in url:
            return json.dumps({"results": [{"_source": {
                "chebi_accession": "CHEBI:16243",
                "name": "quercetin", "ascii_name": "quercetin",
                "stars": 3, "formula": "C15H10O7",
                "monoisotopicmass": 302.0426,
                "inchikey": "REFJWTPEDVJJIY-UHFFFAOYSA-N",
                "smiles": "O=c1c(O)"}}], "total": 1})
        if "lipidmaps" in url and "1234-56-7" in url:
            return json.dumps({"lm_id": "LMGP01010005",
                               "name": "PC(16:0/18:1)",
                               "formula": "C44H80NO8P",
                               "exact_mass": "759.5778",
                               "inchi_key":
                                   "LIPIDTEST-KEY-000000"})
        if "wikidata" in url and "999-99-9" in url:
            return json.dumps({"results": {"bindings": [{
                "item": {"value":
                    "http://www.wikidata.org/entity/Q22775"},
                "itemLabel": {"value": "quercetin"},
                "formula": {"value": "C15H10O7"},
                "inchikey": {"value":
                    "REFJWTPEDVJJIY-UHFFFAOYSA-N"},
                "smiles": {"value": "O=c1c(O)"},
                "mass": {"value": "+302.04265"}}]}})
        return b"" if binaire else ""
    B.requete_url = faux
    try:
        # master « header only » -> régénéré depuis les noms,
        # identités à compléter par les sources web
        with open(B.MASTER_CSV, "w", encoding="utf-8-sig",
                  newline="") as f:
            csv.writer(f, delimiter=";").writerow(
                ["feature_id", "name", "formula", "exact_mass",
                 "inchikey", "smiles", "cas", "adduct",
                 "polarity"])
        mz_q = B.masse_theorique(302.0426, "[M-H]-")
        ficQ = "Quercetin_117-39-5_NEG10eV_RB3_01_22486.mzXML"
        g = grille(0.05, 20.0, 0.1, MU_MS)
        scans = scans_ms1(g, [(mz_q, MU_MS, 5000.0)], pol="-",
                          calibrant=CAL_PICS)
        scans += scans_ms2(MU_MS, "%.6f" % mz_q,
                           (10.0, 20.0, 40.0), num0=len(scans))
        ecrire_mzxml(os.path.join(d, ficQ), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM,
                     os.path.splitext(ficQ)[0], traces_uv_std())
        mz_l = B.masse_theorique(759.5778, "[M-H]-")
        ficL = "LipideX_1234-56-7_NEG10eV_RB3_01_22572.mzXML"
        scans = scans_ms1(g, [(mz_l, MU_MS, 5000.0)], pol="-",
                          calibrant=CAL_PICS)
        scans += scans_ms2(MU_MS, "%.6f" % mz_l,
                           (10.0, 20.0, 40.0), num0=len(scans))
        ecrire_mzxml(os.path.join(d, ficL), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM,
                     os.path.splitext(ficL)[0], traces_uv_std())
        mz_z = B.masse_theorique(302.0426, "[M-H]-")
        ficZ = "ComposéZ_999-99-9_NEG10eV_RB3_01_22573.mzXML"
        scans = scans_ms1(g, [(mz_z, MU_MS, 5000.0)], pol="-",
                          calibrant=CAL_PICS)
        scans += scans_ms2(MU_MS, "%.6f" % mz_z,
                           (10.0, 20.0, 40.0), num0=len(scans))
        ecrire_mzxml(os.path.join(d, ficZ), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM,
                     os.path.splitext(ficZ)[0], traces_uv_std())
        con, err, journal = lancer(B, d)
        verifier_communs("S41", con, err, journal, n_std=3,
                         n_fichiers=3)
        check("S41 : journal « existing master EMPTY ... "
              "regenerated »",
              "existing master EMPTY (header only, failed first "
              "run?) -> regenerated from the file names" in journal)
        check("S41 : quercétine complétée via CHEBI (source "
              "NOMMÉE dans le journal)",
              "ChEBI (CHEBI:16243) 117-39-5:" in journal)
        check("S41 : lipide complété via LIPID MAPS (source "
              "NOMMÉE dans le journal)",
              "LIPID MAPS (LMGP01010005) 1234-56-7:" in journal)
        check("S41 : composéZ complété via WIKIDATA (4e source "
              "de secours, source NOMMÉE dans le journal)",
              "Wikidata (Q22775) 999-99-9:" in journal)
        check("S41 : bandeau « Identity completed via PubChem/"
              "ChEBI/LIPID MAPS/Wikidata: 3 molecule(s) »",
              "Identity completed via PubChem/ChEBI/LIPID "
              "MAPS/Wikidata: 3 molecule(s)" in journal)
        rows = lire_master(B.MASTER_CSV)
        que = [r for r in rows
               if (r.get("cas") or "").startswith("117-39-5")]
        lip = [r for r in rows
               if (r.get("cas") or "").startswith("1234-56-7")]
        check("S41 : identités de SECOURS dans le master "
              "(quercétine ChEBi + lipide LIPID MAPS)",
              any(r.get("name") == "quercetin"
                  and r.get("formula") == "C15H10O7"
                  and r.get("inchikey")
                  == "REFJWTPEDVJJIY-UHFFFAOYSA-N"
                  for r in que)
              and any(r.get("name") == "PC(16:0/18:1)"
                      and r.get("formula") == "C44H80NO8P"
                      for r in lip))
        wik = [r for r in rows
               if (r.get("cas") or "").startswith("999-99-9")]
        check("S41 : composéZ sauvé par WIKIDATA dans le master "
              "(formule C15H10O7 du secours)",
              any(r.get("formula") == "C15H10O7" for r in wik))
        cache_txt = open(B.CACHE_PUBCHEM,
                         encoding="utf-8").read()
        check("S41 : cache des sources : la SOURCE est mémorisée "
              "(ChEBI + LIPID MAPS, PAS d'écrasement du cache "
              "existant)",
              "ChEBI (CHEBI:16243)" in cache_txt
              and "LIPID MAPS (LMGP01010005)" in cache_txt
              and "Wikidata (Q22775)" in cache_txt)
    finally:
        B.CACHE_PUBCHEM = c_sauve
        B.requete_url = r_sauve


def sc_nouveaux_composes():
    titre("S44 — nouveaux composés du dossier AJOUTÉS au master "
          "(run réel de Stéphane 27/10 : 117 fichiers, banque de "
          "2 molécules -> 0 standard mesuré ; désormais AJOUTÉS)")
    d = scenario("nouveaux_composes")
    configurer(B, d)
    # --- unitaire : ajouter_composes_dossier (dédoublonnage,
    # adduits par défaut, composé déjà en banque non ré-ajouté,
    # nom sans POS/NEG ignoré)
    m = [{"cas": "153-18-4", "polarity": "NEG"}]
    fic = ["Rutin_153-18-4_NEG10eV_RB1_01_22486.mzXML",
           "Quercetin_117-39-5_NEG10eV_RB3_01_22486.mzXML",
           "Quercetin_117-39-5_POS10eV_RB3_01_22487.mzXML",
           "Quercetin_117-39-5_NEG20eV_RB3_01_22488.mzXML",
           "Quercetin_117-39-5_sans_pol_01_22489.mzXML"]
    m2, n_aj = B.ajouter_composes_dossier(m, fic)
    check("S44 : unitaire — quercétine NEG + POS ajoutées (20 eV "
          "dédoublonné), rutine PAS ré-ajoutée, fichier sans "
          "polarité ignoré -> 2 ajouts",
          n_aj == 2 and len(m2) == 3)
    nouv = [r for r in m2 if r.get("cas") == "117-39-5"]
    check("S44 : unitaire — adduits par défaut = périmètre COMPLET "
          "de la polarité (68e), feature_id = CAS, identité vide",
          {(r["polarity"], r["adduct"]) for r in nouv}
          == {("NEG", ";".join(B.adduits_pol("NEG"))),
              ("POS", ";".join(B.adduits_pol("POS")))}
          and all(r["feature_id"] == "117-39-5"
                  and not r.get("name") for r in nouv))
    # --- 45e : le composé DÉJÀ en banque en NEG SEULEMENT ->
    # la ligne POS DOIT être ajoutée (run réel 28/10 : 30 fichiers
    # POS 22481-22515 « 0 standard(s) » alors que les données
    # existaient ; avant le 45e le test « cas in cas_banque »
    # refusait l'ajout POS)
    m3 = [{"cas": "491-70-3", "polarity": "NEG"}]
    fic3 = ["Luteolin_491-70-3_POS10eV_RB2_01_22481.mzXML",
             "Luteolin_491-70-3_NEG10eV_RB2_01_22482.mzXML"]
    m3b, n_aj3 = B.ajouter_composes_dossier(m3, fic3)
    check("S44 : unitaire 45e — lutéoline déjà en NEG : la ligne "
          "POS est AJOUTÉE (le test d'appartenance est par "
          "(CAS, polarité), plus par CAS seul)",
          n_aj3 == 1 and len(m3b) == 2
          and any(r.get("polarity") == "POS"
                  and r.get("cas") == "491-70-3" for r in m3b))
    # --- 46e : polarité du NOM != polarité RÉELLE des scans
    # (retour hyperoside 28/10 : « le 21771 est un POS, pas un
    # NEG » — cible NEG jamais mesurable dans des scans POS)
    B._FICHIER_COURANT = "Hyperoside_482-36-0_NEG10eV_RA4_01_21771.d"
    B._POLARITE_MISMATCH_RUN.clear()
    cible_neg = [{"cle": "482-36-0_NEG_[M-H]-", "feature_id": "x",
                  "name": "", "inchikey": "", "smiles": "",
                  "cas": "482-36-0", "adduct": "[M-H]-",
                  "polarity": "NEG", "masse_m": 464.0955,
                  "mz_theo": 463.0878, "row": {}}]
    scans_pos = [{"polarity": "POS", "ms_level": 1, "rt_min": 8.19,
                  "peaks": [(465.1139, 150000.0)], "num": 1}]
    B.analyser_scans(scans_pos, cible_neg)
    B._controler_polarite_nom(
        "Hyperoside_482-36-0_NEG10eV_RA4_01_21771.d")
    check("S44 : unitaire 46e — nom NEG + scans POS -> "
          "POLARITY MISMATCH capturé (fichier, name NEG, "
          "scans POS)",
          len(B._POLARITE_MISMATCH_RUN) == 1
          and "21771" in B._POLARITE_MISMATCH_RUN[0]
          and "name NEG" in B._POLARITE_MISMATCH_RUN[0]
          and "POS" in B._POLARITE_MISMATCH_RUN[0])
    B._POLARITE_MISMATCH_RUN.clear()
    scans_neg = [{"polarity": "NEG", "ms_level": 1, "rt_min": 8.20,
                  "peaks": [(463.0884, 150000.0)], "num": 1}]
    B.analyser_scans(scans_neg, cible_neg)
    B._controler_polarite_nom(
        "Hyperoside_482-36-0_NEG10eV_RA4_01_21771.d")
    check("S44 : unitaire 46e — scans NEG cohérents avec le nom "
          "-> PAS de mismatch",
          not B._POLARITE_MISMATCH_RUN)
    B._FICHIER_COURANT = None
    # --- 47e : liste d'exclusion manuelle — le fichier posé à
    # côté du script ; ABSENT -> ensemble VIDE (run inchangé)
    inex = B.lire_exclusions_manuelles(
        os.path.join(d, "exclusions_absentes.txt"))
    check("S44 : unitaire 47e — sans liste d'exclusion -> "
          "ensemble VIDE (comportement inchangé)", not inex)
    p_excl = os.path.join(d, "exclusions_test.txt")
    with open(p_excl, "w", encoding="utf-8") as f:
        f.write("# commentaire ignoré\n"
                "\n"
                "  Hyperoside_482-36-0_NEG10eV_RA4_01_21772.d  \n"
                "hyperoside_482-36-0_pos10ev_ra4_01_21772\n"
                '"C:\\dossier\\Rutine_153-18-4_NEG.mzXML"\n')
    exclus_lus = B.lire_exclusions_manuelles(p_excl)
    check("S44 : unitaire 47e — lecture : commentaires/lignes "
          "vides ignorés, casse et guillemets neutralisés, "
          "chemin réduit au nom de fichier",
          exclus_lus == {
              "hyperoside_482-36-0_neg10ev_ra4_01_21772.d",
              "hyperoside_482-36-0_pos10ev_ra4_01_21772",
              "rutine_153-18-4_neg.mzxml"})
    check("S44 : unitaire 47e — _fichier_exclu : nom exact OU "
          "sans extension (.d comme .mzXML), non-exclu respecté",
          B._fichier_exclu(
              "x/Hyperoside_482-36-0_NEG10eV_RA4_01_21772.d",
              exclus_lus)
          and B._fichier_exclu(
              "x/QUERCETIN_117-39-5_NEG.MZXML",
              {"quercetin_117-39-5_neg.mzxml"})
          and not B._fichier_exclu(
              "x/Rutine_153-18-4_NEG.mzXML",
              {"rutine_153-18-4_pos.mzxml"}))
    # --- 48e : polarité DÉTECTÉE des scans quand le nom n'a
    # pas de POS/NEG (run réel 210411 : « 121-32-4_MS2_10e_
    # BA5_01_17052.d », CAS valide sans polarité -> jamais intégré)
    # fixtures posées dans un SOUS-DOSSIER (jamais comptées
    # comme fichiers de données du run e2e qui suit)
    d_u48 = os.path.join(d, "unite48")
    os.makedirs(d_u48, exist_ok=True)
    p_det = os.path.join(d_u48, "detect_neg.mzXML")
    ecrire_mzxml(p_det, scans_ms1(grille(0.05, 1.0, 0.1, 0.15),
                                  [(301.0354, 0.15, 5000.0)],
                                  pol="-"))
    p_pos = os.path.join(d_u48, "detect_pos.mzXML")
    ecrire_mzxml(p_pos, scans_ms1(grille(0.05, 1.0, 0.1, 0.15),
                                  [(303.0499, 0.15, 5000.0)],
                                  pol="+"))
    check("S44 : unitaire 48e — detecter_polarites : NEG/POS "
          "lus depuis les attributs polarity du mzXML",
          B.detecter_polarites(p_det) == {"NEG"}
          and B.detecter_polarites(p_pos) == {"POS"})
    fic48 = "121-32-4_MS2_10e_BA5_01_17052.d"
    m48b, n_48 = B.ajouter_composes_dossier(
        [{"cas": "153-18-4", "polarity": "NEG"}],
        [fic48], {fic48: ["NEG"]})
    check("S44 : unitaire 48e — nom SANS polarité + polarités "
          "détectées -> ligne créée (adduits = périmètre complet "
          "NEG, 68e) ; sans détection -> 0 ajout (comportement 22e)",
          n_48 == 1 and len(m48b) == 2
          and m48b[1]["polarity"] == "NEG"
          and m48b[1]["adduct"] == ";".join(B.adduits_pol("NEG"))
          and B.ajouter_composes_dossier(
              [{"cas": "153-18-4", "polarity": "NEG"}],
              [fic48])[1] == 0)
    check("S44 : unitaire 48e — _cibles_de_ligne : 2 cibles "
          "(une par adduit) avec masse et mz théorique",
          len(B._cibles_de_ligne({
              "feature_id": "117-39-5", "cas": "117-39-5",
              "adduct": "[M-H]-;[M+HCOO]-", "polarity": "NEG",
              "exact_mass": "302.0427",
              "name": "quercetin"})) == 2)
    # --- e2e : master rutine SEULEMENT + dossier rutine + QUERCÉTINE
    # (CAS absent de la banque) -> ajoutée depuis le NOM, identité
    # ChEBI, MESURÉE, master amendé
    c_sauve = B.CACHE_PUBCHEM
    r_sauve = B.requete_url
    B.CACHE_PUBCHEM = os.path.join(d, "cache_pubchem.json")

    def faux(url, binaire=False, source="PubChem", tentatives=2):
        # PubChem : 404 partout ; ChEBI : la quercétine (par CAS)
        if "ebi.ac.uk" in url and "117-39-5" in url:
            return json.dumps({"results": [{"_source": {
                "chebi_accession": "CHEBI:16243",
                "name": "quercetin", "ascii_name": "quercetin",
                "stars": 3, "formula": "C15H10O7",
                "monoisotopicmass": 302.0426,
                "inchikey": "REFJWTPEDVJJIY-UHFFFAOYSA-N",
                "smiles": "O=c1c(O)"}}], "total": 1})
        return b"" if binaire else ""
    B.requete_url = faux
    try:
        montage_rutine_blanc(d)
        mz_q = B.masse_theorique(302.0426, "[M-H]-")
        ficQ = "Quercetin_117-39-5_NEG10eV_RB3_01_22486.mzXML"
        g = grille(0.05, 20.0, 0.1, MU_MS)
        scans = scans_ms1(g, [(mz_q, MU_MS, 5000.0)], pol="-",
                          calibrant=CAL_PICS)
        scans += scans_ms2(MU_MS, "%.6f" % mz_q,
                           (10.0, 20.0, 40.0), num0=len(scans))
        ecrire_mzxml(os.path.join(d, ficQ), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM,
                     os.path.splitext(ficQ)[0], traces_uv_std())
        con, err, journal = lancer(B, d)
        verifier_communs("S44", con, err, journal, n_std=2,
                         n_fichiers=4)
        check("S44 : journal « CAS ... NOT in the bank -> compound "
              "ADDED automatically » (quercétine ajoutée depuis le "
              "NOM du fichier)",
              "compound ADDED automatically" in journal
              and "117-39-5" in journal)
        check("S44 : bandeau « ! New compound(s) added to the master "
              "from the file names: 1 »",
              "New compound(s) added to the master from the file "
              "names: 1" in journal)
        check("S44 : identité quercétine complétée via CHEBI "
              "(source NOMMÉE dans le journal)",
              "ChEBI (CHEBI:16243) 117-39-5:" in journal)
        check("S44 : bandeau « Identity completed via PubChem/"
              "ChEBI/LIPID MAPS/Wikidata: 1 molecule(s) » "
              "(rutine déjà complète -> seule la quercétine)",
              "Identity completed via PubChem/ChEBI/LIPID "
              "MAPS/Wikidata: 1 molecule(s)" in journal)
        check("S44 : message trompeur « no standard in the UV "
              "window ... : NO rescan » ABSENT (un standard a "
              "vraiment été cherché et TROUVÉ dans chaque fichier)",
              "NO rescan" not in journal
              and "no standard in the UV window" not in journal
              and "no standard in the UV window" not in con)
        check("S44 : « missing » ABSENT (plus de faux « CAS "
              "missing from master » pour un composé ajouté)",
              "missing from master" not in journal
              and "missing from master" not in con)
        rows = lire_master(B.MASTER_CSV)
        que = [r for r in rows
               if (r.get("cas") or "").startswith("117-39-5")]
        check("S44 : master final — quercétine MESURÉE (identité "
              "ChEBI : nom + formule + RT_min non vide)",
              any(r.get("name") == "quercetin"
                  and r.get("formula") == "C15H10O7"
                  and (r.get("RT_min") or "").strip()
                  for r in que))
    finally:
        B.CACHE_PUBCHEM = c_sauve
        B.requete_url = r_sauve


def msp_librairie_fixture(path):
    """Fixture MSP NIST : 6 records — quercétine (flavonoïde,
    retenu), acide caféique (ni motif ni InChIKey banque -> exclu),
    glycoside à InChIKey de la RUTINE banque (retenu SANS ligne
    master), apigénine MS1 (exclu), apigénine 3 pics (exclu),
    hespéritine POS (retenu)."""
    def bloc(name, ik, add, mz, pol, n_pics, acc, ms="MS2",
             instr="LC-ESI-QTOF", ce="30 eV",
             formula="C15H10O7", mass="302.0477",
             smiles="Oc1cc(O)ccc1"):
        txt = ["Name: %s" % name, "DB#: %s" % acc,
               "MS_type: %s" % ms,
               "Instrument_type: %s" % instr,
               "Ion_mode: %s" % pol,
               "Collision_energy: %s" % ce,
               "Formula: %s" % formula,
               "ExactMass: %s" % mass, "SMILES: %s" % smiles,
               "InChIKey: %s" % ik,
               "Precursor_type: %s" % add,
               "PrecursorMZ: %.4f" % mz, "Num Peaks: %d" % n_pics]
        txt += ["%d.0000 %.1f" % (151 + 17 * k, 900.0 - 100 * k)
                for k in range(n_pics)]
        return "\n".join(txt) + "\n\n"
    txt = bloc("Quercetin", "REFJWTPEDVJIY-UHFFFAOYSA-N",
               "[M-H]-", 301.0354, "NEGATIVE", 6,
               "MSBNK-NAIST-BKD00001")
    txt += bloc("Caffeic acid", "YUPBXVWKDQQDMQ-UHFFFAOYSA-N",
                "[M-H]-", 179.0341, "NEGATIVE", 6,
                "MSBNK-NAIST-BKD00002", formula="C9H8O4",
                mass="180.0423")
    txt += bloc("Glycoside XX", "IKFEXGXHQNNCCE-UHFFFAOYSA-N",
                "[M-H]-", 609.1456, "NEGATIVE", 6,
                "MSBNK-NAIST-BKD00003", formula="C27H30O16",
                mass="610.1534")
    txt += bloc("Apigenin MS1", "KZNIFHPLHGYIPG-UHFFFAOYSA-N",
                "[M-H]-", 269.0455, "NEGATIVE", 6,
                "MSBNK-NAIST-BKD00004", ms="MS1")
    txt += bloc("Apigenin peu de pics",
                "KZNIFHPLHGYIPG-UHFFFAOYSA-N",
                "[M-H]-", 269.0455, "NEGATIVE", 3,
                "MSBNK-NAIST-BKD00005")
    txt += bloc("Hesperetin", "AIRONFALNSFWJAS-UHFFFAOYSA-N",
                "[M+H]+", 303.0863, "POSITIVE", 6,
                "MSBNK-NAIST-BKD00006", formula="C16H14O6",
                mass="302.0790")
    txt += bloc("Spermine", "PFNFFQAPHRNGJQ-UHFFFAOYSA-N",
                "[M+H]+", 203.2230, "POSITIVE", 6,
                "MSBNK-NAIST-BKD00007", formula="C10H26N4",
                mass="202.2153", smiles="NCCCNCCCNCCCCN")
    txt += bloc("Quercetin 3-O-glucoside",
                "XAFXQFSFBQGLMK-UHFFFAOYSA-N",
                "[M-H]-", 463.0882, "NEGATIVE", 6,
                "MSBNK-NAIST-BKD00008", formula="C21H20O12",
                mass="464.0955")
    with open(path, "w", encoding="utf-8") as f:
        f.write(txt)


def gnps_fixture(path):
    """Fixture MGF GNPS : 3 blocs — quercétine « M+H » SANS
    InChIKey (retenue : spectre MGF-only, PAS de ligne master),
    acide caféique (exclu : hors périmètre), spermidine (retenue,
    adduit déduit de la polarité Positive -> [M+H]+)."""
    def bloc(name, acc, mz, ionmode, n_pics, formula=""):
        txt = ["BEGIN IONS", "NAME=%s" % name,
               "SPECTRUMID=%s" % acc]
        if formula:
            txt.append("FORMULA=%s" % formula)
        txt += ["IONMODE=%s" % ionmode,
                "PRECURSORMZ=%.4f" % mz,
                "PRECURSORCHARGE=1"]
        txt += ["%d.0000\t%.1f" % (151 + 17 * k, 900.0 - 100 * k)
                for k in range(n_pics)]
        txt.append("END IONS")
        return "\n".join(txt) + "\n\n"
    txt = bloc("Quercetin M+H", "CCMSLIB00000000001",
               303.0499, "Positive", 6, formula="C15H10O7")
    txt += bloc("Caffeic acid M+H", "CCMSLIB00000000003",
                181.0495, "Positive", 6)
    txt += bloc("Spermidine", "CCMSLIB00000000002", 146.1653,
                "Positive", 6, formula="C7H19N3")
    with open(path, "w", encoding="utf-8") as f:
        f.write(txt)


def mona_fixture():
    """Fixture records MoNA au FORMAT RÉEL de l'API REST (vérifié
    en direct le 28/10/2026 : library = OBJET {library,
    description}, compound = LISTE, inchiKey au NIVEAU COMPOSÉ,
    polarité « ionization mode », accession = id) : quercétine
    Vaniya/Fiehn AVEC InChIKey (retenue -> FUSION des sources
    avec la quercétine MassBank : 1 seule ligne master, note
    « sources: MassBank; MoNA »), kaempférol In-Silico (exclue),
    quercétine GC-MS (exclue par la règle GC)."""
    def record(rid, lib, noms, ik, md, pics):
        return {"id": rid,
                "library": {"library": lib, "description": lib,
                            "link": ""},
                "compound": [{"names": [{"name": n} for n in noms],
                              "inchiKey": ik, "kind": "biological"}],
                "metaData": [{"name": k, "value": v}
                             for k, v in md],
                "spectrum": " ".join(
                    "%d.0000:%.1f" % (151 + 17 * i,
                                      900.0 - 100 * i)
                    for i in range(pics))}
    return [
        record("VF-NPL-QTOF009452",
               "Vaniya/Fiehn Natural Products Library",
               ["Quercetin"], "REFJWTPEDVJIY-UHFFFAOYSA-N",
               [("instrument type", "LC-ESI-QTOF"),
                ("ms level", "MS2"),
                ("ionization mode", "negative"),
                ("precursor m/z", "301.0354"),
                ("precursor type", "[M-H]-")], 6),
        record("IS-000000002",
               "In-Silico LC-MS/MS",
               ["Kaempferol"], "",
               [("instrument type", "LC-ESI-QTOF"),
                ("ms level", "MS2"),
                ("ionization mode", "positive"),
                ("precursor m/z", "287.0550"),
                ("precursor type", "[M+H]+")], 6),
        record("GC-000000003",
               "Fiehn GC Library",
               ["Quercetin TMS"], "",
               [("instrument type", "GC-EI-TOF"),
                ("ms level", "MS2"),
                ("ionization mode", "positive"),
                ("precursor m/z", "647.1000"),
                ("precursor type", "[M]+")], 6),
    ]


def sc_librairie():
    titre("S46 — librairies publiques MassBank + GNPS + "
          "MoNA (origines conservées) : MGF séparé + "
          "lignes master LIB_ (confiance 2a), exclusion des "
          "cibles/synthèse, idempotence, offline gracieux")
    d = scenario("librairie")
    configurer(B, d)
    B.ENRICHIR_LIBRAIRIE = True
    msp = os.path.join(d, "MassBank_NISTformat.msp")
    msp_librairie_fixture(msp)
    tel_vrai = B.telecharger_librairie
    req_vrai = B.requete_url
    B.telecharger_librairie = lambda avancement=None: msp
    gnps = os.path.join(d, "gnps_fixture.mgf")
    gnps_fixture(gnps)
    mona = mona_fixture()
    gnps_vrai = B.telecharger_gnps
    mona_vrai = B.collecter_mona
    B.telecharger_gnps = lambda avancement=None: [gnps]
    B.collecter_mona = lambda avancement=None: mona

    def req_hors_ligne(url, binaire=False, source="PubChem",
                       tentatives=2):
        return b"" if binaire else ""
    try:
        # --- unitaires : reconnaissance des flavonoïdes
        check("S46 : unitaire — motif flavonoïde reconnu "
              "(quercetin)",
              B.est_compose_librairie(["Quercetin"], "", set()))
        check("S46 : unitaire — polyamine reconnue (spermine, "
              "putrescine — famille étendue)",
              B.est_compose_librairie(["Spermine"], "", set())
              and B.est_compose_librairie(
                  ["N1-acetylspermidine"], "", set())
              and B.est_compose_librairie(["Putrescine"], "",
                                         set()))
        check("S46 : unitaire — PIÈGE castanospermine : "
              "indolizidine qui CONTIENT « spermine » mais "
              "n'est PAS une polyamine -> rejetée "
              "(POLYAMINE_EXCLUSIONS)",
              not B.est_compose_librairie(
                  ["Castanospermine"], "", set())
              and not B.est_compose_librairie(
                  ["Alexine"], "", set()))
        check("S46 : unitaire — InChIKey de la banque reconnu "
              "même sans motif de nom",
              B.est_compose_librairie(["Glycoside XX"],
                                       "IKFEXGXHQNNCCE-"
                                       "UHFFFAOYSA-N",
                                       {"IKFEXGXHQNNCCE-"
                                        "UHFFFAOYSA-N"}))
        check("S46 : unitaire — composé ni flavonoïde, ni "
              "polyamine, ni en banque rejeté (acide caféique)",
              not B.est_compose_librairie(
                  ["Caffeic acid"], "YUPBXVWKDQQDMQ-"
                  "UHFFFAOYSA-N", {"IKFEXGXHQNNCCE-"
                                   "UHFFFAOYSA-N"}))
        # --- unitaires : GNPS (adduit par suffixe, parseur MGF)
        check("S46 : unitaire — _adduit_gnps : suffixe du nom "
              "« M+H » -> [M+H], « M+Na » -> [M+Na], sinon "
              "[M+H]+ par défaut",
              B._adduit_gnps("SPERMIDINE M+H") == "[M+H]"
              and B._adduit_gnps("X M+Na") == "[M+Na]"
              and B._adduit_gnps("Y") == "[M+H]+")
        g_recs = list(B.parser_mgf_gnps(
            gnps, {"IKFEXGXHQNNCCE-UHFFFAOYSA-N"}))
        check("S46 : unitaire — parseur GNPS : 2 records "
              "retenus (quercétine M+H et spermidine SANS "
              "InChIKey), caféine exclue, adduit déduit, "
              "SPECTRUMID = accession, pics TAB",
              len(g_recs) == 2
              and {r["accession"] for r in g_recs}
              == {"CCMSLIB00000000001",
                  "CCMSLIB00000000002"}
              and all(r["precursor_type"] and r["polarity"]
                      and len(r["peaks"])
                      >= B.LIBRAIRIE_MIN_PICS
                      and not r.get("inchikey")
                      for r in g_recs)
              and [r["precursor_type"]
                   for r in sorted(
                       g_recs, key=lambda r: r["accession"])]
              == ["[M+H]", "[M+H]+"])
        gnps2 = os.path.join(d, "gnps_pepmass.mgf")
        with open(gnps2, "w", encoding="utf-8") as f:
            f.write("BEGIN IONS\nPEPMASS=131.118 100.0\n"
                    "MSLEVEL=2\n"
                    "SOURCE_INSTRUMENT=ESI-Orbitrap\n"
                    "IONMODE=Positive\n"
                    "NAME=N-ACETYLPUTRESCINE M+H\n"
                    "SPECTRUMID=CCMSLIB00000000009\n"
                    + "".join("%d.5\t100.0\n" % i
                              for i in range(20))
                    + "END IONS\n")
        g2 = list(B.parser_mgf_gnps(gnps2, set()))
        check("S46 : unitaire — parseur GNPS : PEPMASS seul "
              "(PRECURSORMZ ABSENT — format RÉEL de "
              "external.gnps2.org, vérifié le 28/10/2026) -> "
              "précurseur lu depuis PEPMASS, record retenu",
              len(g2) == 1
              and abs(g2[0]["precursor_mz"] - 131.118) < 1e-6)
        m_recs = list(B.parser_mona_records(
            mona, {"IKFEXGXHQNNCCE-UHFFFAOYSA-N"}))
        check("S46 : unitaire — parseur MoNA : 1 record retenu "
              "(quercétine Vaniya/Fiehn AVEC InChIKey), "
              "In-Silico EXCLU, GC-MS EXCLU, LIBRARY = origine "
              "fine, accession splash",
              len(m_recs) == 1
              and m_recs[0]["library"]
              == "Vaniya/Fiehn Natural Products Library"
              and m_recs[0]["inchikey"]
              == "REFJWTPEDVJIY-UHFFFAOYSA-N"
              and m_recs[0]["accession"]
              == "VF-NPL-QTOF009452"
              and m_recs[0]["polarity"] == "NEG"
              and m_recs[0]["precursor_type"] == "[M-H]-")
        # --- unitaires : GNPS IUPAC (43e correctif) — les
        # flavonoïdes GNPS (NIH-NP, ROUND2) sont nommés en IUPAC
        # (« 2-(3,4-dihydroxyphenyl)-...-chromen-4-one ») : retenus
        # par GNPS_IUPAC_MOTIFS si une liaison PHENYL figure dans
        # le nom ; une chromone SANS phenyl (2-méthyl...) reste
        # EXCLUE (117 records réels GNPS ainsi écartés)
        gnps_iupac = os.path.join(d, "gnps_iupac.mgf")
        with open(gnps_iupac, "w", encoding="utf-8") as f:
            f.write("BEGIN IONS\n"
                    "NAME=2-(3,4-dihydroxyphenyl)-5,7-"
                    "dihydroxychromen-4-one M+H\n"
                    "SPECTRUMID=CCMSLIB00000000021\n"
                    "SOURCE_INSTRUMENT=LC-ESI-ITFT\n"
                    "MSLEVEL=2\nPEPMASS=303.0499\n"
                    "SMILES=Oc1cc(O)ccc1O\n"
                    + "".join("%d.5\t100.0\n" % i
                              for i in range(12))
                    + "END IONS\n\n")
            f.write("BEGIN IONS\n"
                    "NAME=5-hydroxy-2-methylchromen-4-one M+H\n"
                    "SPECTRUMID=CCMSLIB00000000022\n"
                    "SOURCE_INSTRUMENT=LC-ESI-ITFT\n"
                    "MSLEVEL=2\nPEPMASS=177.0546\n"
                    + "".join("%d.5\t100.0\n" % i
                              for i in range(12))
                    + "END IONS\n")
        gi = list(B.parser_mgf_gnps(gnps_iupac, set()))
        check("S46 : unitaire — GNPS IUPAC : flavonoïde nommé en "
              "IUPAC RETENU par les motifs IUPAC (SMILES lu, "
              "précurseur PEPMASS), chromone SANS phenyl EXCLUE",
              len(gi) == 1
              and gi[0]["accession"] == "CCMSLIB00000000021"
              and gi[0].get("smiles") == "Oc1cc(O)ccc1O"
              and abs(gi[0]["precursor_mz"] - 303.0499) < 1e-6)
        # --- unitaires : identité PubChem (43e correctif) —
        # SMILES -> InChIKey + nom usuel (le nom brut GNPS est
        # IUPAC illisible), échec -> record MGF-only INTACT,
        # cache disque (le succès n'est JAMAIS re-demandé)
        d_pc = os.path.join(d, "pc_test")
        if os.path.isdir(d_pc):
            shutil.rmtree(d_pc)
        os.makedirs(d_pc, exist_ok=True)
        sauve_cache_pc = B.LIBRAIRIE_CACHE
        sauve_ip = B.identite_pubchem
        sauve_pp = B.proprietes_pubchem
        appels = {"ok": 0}
        def faux_identite(sm):
            if sm == "Oc1cc(O)ccc1O":
                appels["ok"] += 1
                return 5282102
            return None
        def faux_props(cid):
            return {"cid": cid,
                    "inchikey":
                        "SOPQXMDAUPAGOX-UHFFFAOYSA-N",
                    "name": "Kaempferol 3-O-glucoside",
                    "formula": "C21H20O11",
                    "mass": 448.1006}
        B.identite_pubchem = faux_identite
        B.proprietes_pubchem = faux_props
        B.LIBRAIRIE_CACHE = d_pc
        try:
            r_ok = {"smiles": "Oc1cc(O)ccc1O",
                    "name": "astragalin", "source": "GNPS",
                    "accession": "A"}
            r_ko = {"smiles": "CCCCCCCC", "name": "inconnu",
                    "source": "GNPS", "accession": "B"}
            n_a = B.resoudre_pubchem_librairie(
                [r_ok, r_ko])
            # 2e appel : le SUCCÈS vient du CACHE (pas de
            # nouvelle requête pour ce SMILES)
            r_ok2 = dict(r_ok); r_ok2.pop("inchikey", None)
            n_b = B.resoudre_pubchem_librairie([r_ok2])
        finally:
            B.identite_pubchem = sauve_ip
            B.proprietes_pubchem = sauve_pp
            B.LIBRAIRIE_CACHE = sauve_cache_pc
        check("S46 : unitaire — resoudre_pubchem_librairie : "
              "record sans InChIKey AVEC SMILES résolu (InChIKey "
              "+ nom usuel + formule + masse), échec laissé "
              "MGF-only, le SUCCÈS est CACHÉ (jamais "
              "re-demandé, cache écrit)",
              n_a == 1
              and r_ok["inchikey"]
              == "SOPQXMDAUPAGOX-UHFFFAOYSA-N"
              and r_ok.get("nom_usuel")
              == "Kaempferol 3-O-glucoside"
              and r_ok.get("formula") == "C21H20O11"
              and not r_ko.get("inchikey")
              and appels["ok"] == 1
              and n_b == 1
              and r_ok2.get("nom_usuel")
              == "Kaempferol 3-O-glucoside"
              and os.path.exists(os.path.join(
                  d_pc, "pubchem_library.json")))
        # --- unitaires : collecter_mona ROBUSTE (43e correctif) —
        # piège réel du 28/10 : la requête « quercet » fait
        # répondre le serveur par une ERREUR (500) -> AVANT tout
        # MoNA était PERDU (abort global) ; maintenant le motif
        # est PASSÉ (les autres motifs sont collectés) et les
        # spectres matchant PLUSIEURS motifs sont dédoublonnés
        # par accession ; serveur injoignable dès le PREMIER
        # motif -> [] net (pas de boucle sur 83 motifs)
        def faux_requete_mona(url, binaire=False,
                              source="PubChem", tentatives=2):
            if "quercet'" in url:
                return None
            if "flavon'" in url:
                return json.dumps([
                    {"id": "XA0001", "library": {},
                     "compound": []},
                    {"id": "XA0002", "library": {},
                     "compound": []}])
            if "kaempferol'" in url:
                return json.dumps([
                    {"id": "XA0001", "library": {},
                     "compound": []},
                    {"id": "XA0003", "library": {},
                     "compound": []}])
            return json.dumps([])
        sauve_rq = B.requete_url
        sauve_pause = B.MONA_PAUSE
        d_mona = os.path.join(d, "mona_test")
        if os.path.isdir(d_mona):
            shutil.rmtree(d_mona)
        os.makedirs(d_mona, exist_ok=True)
        B.requete_url = faux_requete_mona
        B.MONA_PAUSE = 0.0
        B.LIBRAIRIE_CACHE = d_mona
        try:
            # mona_vrai = la VRAIE fonction (B.collecter_mona est
            # monkeypatchée plus haut par le fixture du scénario)
            bruts = mona_vrai(None)
            ids = [e.get("id") for e in (bruts or [])]
            # hors-ligne : TOUT échoue -> [] (et pas 83 motifs
            # × 3 tentatives de perdues)
            B.requete_url = lambda *a, **k: None
            vide = mona_vrai(None)
        finally:
            B.requete_url = sauve_rq
            B.MONA_PAUSE = sauve_pause
            B.LIBRAIRIE_CACHE = sauve_cache_pc
        check("S46 : unitaire — collecter_mona ROBUSTE : le "
              "motif défaillant (quercet -> erreur serveur "
              "RÉELLE du 28/10) est PASSÉ sans perdre les "
              "autres motifs, DÉDOUBLONNAGE par accession "
              "(XA0001 collecté sur flavon ET kaempferol ne "
              "compte qu'UNE fois), serveur injoignable dès "
              "le 1er motif -> []",
              sorted(ids) == ["XA0001", "XA0002", "XA0003"]
              and vide == [])
        # --- unitaires : génériquation des sucres (MS seul
        # ne distingue pas glucose/galactose/mannose : 162 Da)
        cases = [
            ("Kaempferol 3-O-glucoside",
             "Kaempferol 3-O-hexoside"),
            ("Quercetin digalactoside", "Quercetin dihexoside"),
            ("Quercetin 3-O-rutinoside",
             "Quercetin 3-O-hexosyl-deoxyhexoside"),
            ("Quercetin arabinoside", "Quercetin pentoside"),
            ("Kaempferol rhamnoside",
             "Kaempferol deoxyhexoside"),
        ]
        check("S46 : unitaire — genericiser_sucre : glucoside/"
              "galactoside -> hexoside, digalactoside -> "
              "dihexoside, rutinoside -> hexosyl-"
              "deoxyhexoside, arabinoside -> pentoside, "
              "rhamnoside -> deoxyhexoside",
              all(B.genericiser_sucre(a) == (b, True)
                  for a, b in cases))
        check("S46 : unitaire — genericiser_sucre INCHANGÉ "
              "quand il n'y a pas de sucre ambigu (aglycone, "
              "polyamine)",
              B.genericiser_sucre("Quercetin") == ("Quercetin",
                                                   False)
              and B.genericiser_sucre("Spermine")
              == ("Spermine", False))
        # --- unitaires : parseur + filtres
        recs = list(B.parser_msp_librairie(
            msp, {"IKFEXGXHQNNCCE-UHFFFAOYSA-N"}))
        accs = {r["accession"] for r in recs}
        check("S46 : unitaire — parseur : 5 spectres retenus "
              "(quercétine + InChIKey banque + hespéritine + "
              "SPERMINE + quercétine glucoside), MS1 / 3 pics / "
              "non-flavonoïde-non-polyamine exclus",
              len(recs) == 5 and accs == {
                  "MSBNK-NAIST-BKD00001",
                  "MSBNK-NAIST-BKD00003",
                  "MSBNK-NAIST-BKD00006",
                  "MSBNK-NAIST-BKD00007",
                  "MSBNK-NAIST-BKD00008"})
        check("S46 : unitaire — chaque record retenu a ses "
              "pics, son précurseur et sa polarité",
              all(len(r["peaks"]) >= B.LIBRAIRIE_MIN_PICS
                  and r.get("precursor_mz")
                  and r.get("precursor_type")
                  and r.get("polarity") for r in recs))
        # --- unitaires : hors-ligne gracieux (cache VIDE forcé :
        # un MassBank_NISTformat.msp > 10 Mo déjà téléchargé dans
        # %TEMP% rendrait le test non significatif)
        B.telecharger_librairie = tel_vrai
        B.telecharger_gnps = gnps_vrai
        B.collecter_mona = mona_vrai
        B.requete_url = req_hors_ligne

        def urlopen_hors_ligne(*a, **k):
            raise OSError("offline (urlopen blocked by harness)")
        urlopen_vrai = B.urllib.request.urlopen
        B.urllib.request.urlopen = urlopen_hors_ligne
        cache_vide = os.path.join(d, "cache_librairie_vide")
        cache_vrai = B.LIBRAIRIE_CACHE
        B.LIBRAIRIE_CACHE = cache_vide
        check("S46 : unitaire — hors-ligne : MassBank retourne "
              "None, GNPS [] et MoNA [] (jamais d'exception, "
              "sources INDÉPENDANTES)",
              B.telecharger_librairie(None) is None
              and B.telecharger_gnps(None) == []
              and B.collecter_mona(None) == [])
        n_c, n_s, msg = B.enrichir_librairie([])
        check("S46 : unitaire — hors-ligne : enrichir_librairie "
              "retourne (0, 0, message) — la banque est "
              "amendée SANS la librairie",
              (n_c, n_s) == (0, 0)
              and "unavailable this run" in (msg or ""))
        B.LIBRAIRIE_CACHE = cache_vrai
        B.urllib.request.urlopen = urlopen_vrai
        B.requete_url = req_vrai
        B.telecharger_librairie = lambda avancement=None: msp
        B.telecharger_gnps = lambda avancement=None: [gnps]
        B.collecter_mona = lambda avancement=None: mona
        # --- e2e : run d'amendement rutine + librairie ;
        # une ligne LIB_ ANCIENNE (nom de sucre PRÉCIS, créée
        # par la version n) est seedée dans le master pour
        # vérifier la RÉTRO-APPLICATION de la génériquation
        montage_rutine_blanc(d)
        rows0 = lire_master(B.MASTER_CSV)
        rows0.append({"feature_id": "LIB_RETRO-UHFFFAOYSA-N",
                     "name": "Kaempferol 3-O-glucoside",
                     "formula": "C21H20O11",
                     "exact_mass": "448.1006",
                     "inchikey": "RETRO-UHFFFAOYSA-N",
                     "smiles": "", "cas": "",
                     "adduct": "[M-H]-", "polarity": "NEG",
                     "iupac_name": "",
                     "confidence_level": "2a"})
        ecrire_master(B.MASTER_CSV, rows0)
        con, err, journal = lancer(B, d)
        verifier_communs("S46", con, err, journal, n_std=1,
                         n_fichiers=3)
        check("S46 : journal « Public libraries (MassBank, "
              "GNPS, MoNA): 8 public reference spectra "
              "(flavonoids/polyamines) ... 4 new library "
              "compound(s) added to the master (confidence "
              "2a) »",
              "Public libraries (MassBank, GNPS, MoNA): 8 "
              "public reference spectra" in journal
              and "4 new library compound(s) added to the "
              "master" in journal)
        check("S46 : journal « Public library spectra: GNPS 2, "
              "MassBank 5, MoNA 1 » (comptes PAR SOURCE, "
              "l'origine de chaque spectre est conservée)",
              "Public library spectra: GNPS 2, MassBank 5, "
              "MoNA 1" in journal)
        # (le bandeau d'en-tête est affiché en DÉBUT de run avec
        # le master TEL QUE LU : la ligne « + 2 public library
        # compound(s) » n'y apparaît qu'au 2e run, vérifiée
        # ci-dessous sur S46b)
        check("S46 : bandeau final — standards_bank_library.mgf "
              "annoncé (public MS2 libraries: MassBank, GNPS, "
              "MoNA)",
              "standards_bank_library.mgf (public MS2 libraries"
              in con)
        # --- MGF librairie : 3 blocs, format public
        lib_txt = ""
        with open(B.LIBRAIRIE_MGF, "r", encoding="utf-8") as f:
            lib_txt = f.read()
        check("S46 : MGF librairie écrit : 8 blocs BEGIN IONS "
              "(5 MassBank + 2 GNPS + 1 MoNA), SOURCE= par "
              "ORIGINE, SPECTRUM=library, ACCESSION, PAS de "
              "RTINSECONDS",
              lib_txt.count("BEGIN IONS") == 8
              and lib_txt.count("SOURCE=MassBank") == 5
              and lib_txt.count("SOURCE=GNPS") == 2
              and lib_txt.count("SOURCE=MoNA") == 1
              and lib_txt.count("SPECTRUM=library") == 8
              and "ACCESSION=MSBNK" in lib_txt
              and "ACCESSION=CCMSLIB00000000001" in lib_txt
              and "RTINSECONDS" not in lib_txt)
        check("S46 : MGF librairie — LIBRARY= origine fine "
              "(Vaniya/Fiehn...) pour MoNA, adduit/suffixe GNPS "
              "[M+H] présent, INCHIKEY seulement quand connu",
              "LIBRARY=Vaniya/Fiehn Natural Products Library"
              in lib_txt
              and "ION=[M+H]" in lib_txt
              and lib_txt.count("NAME=Spermidine") == 1)
        check("S46 : MGF librairie — le nom du glycoside est "
              "GÉNÉRIQUÉ (NAME=Quercetin 3-O-hexoside) et le "
              "nom EXACT de MassBank conservé (NAME_ORIGINAL), "
              "le spermine est présent",
              "NAME=Quercetin 3-O-hexoside" in lib_txt
              and "NAME_ORIGINAL=Quercetin 3-O-glucoside"
              in lib_txt
              and lib_txt.count("NAME_ORIGINAL=") == 1
              and "NAME=Spermine" in lib_txt)
        check("S46 : MGF librairie — FEATURE_ID préfixé LIB_, "
              "ION/PEPMASS/INCHIKEY présents, pics «mz "
              "intensité »",
              "FEATURE_ID=LIB_" in lib_txt
              and "ION=[M-H]-" in lib_txt
              and "PEPMASS=301.0354" in lib_txt
              and "INCHIKEY=REFJWTPEDVJIY-UHFFFAOYSA-N"
              in lib_txt
              and "151.0000 900.0" in lib_txt)
        # --- master : 2 lignes LIB_ confiance 2a, non mesurées
        rows = lire_master(B.MASTER_CSV)
        lib = [r for r in rows
               if (r.get("feature_id") or "")
               .startswith("LIB_")]
        check("S46 : master — 5 lignes LIB_ (quercétine + "
              "hespéritine + spermine + quercétine glucoside + "
              "ligne rétro seedée), PAS de ligne pour "
              "l'InChIKey rutine déjà en banque",
              len(lib) == 5
              and {(r.get("feature_id") or "") for r in lib}
              == {"LIB_REFJWTPEDVJIY-UHFFFAOYSA-N",
                  "LIB_AIRONFALNSFWJAS-UHFFFAOYSA-N",
                  "LIB_PFNFFQAPHRNGJQ-UHFFFAOYSA-N",
                  "LIB_XAFXQFSFBQGLMK-UHFFFAOYSA-N",
                  "LIB_RETRO-UHFFFAOYSA-N"})
        que = [r for r in lib if (r.get("feature_id") or "")
               .startswith("LIB_REFJWTPEDVJIY")]
        check("S46 : ligne LIB_ quercétine — nom AGYLYCONE "
              "conservé tel quel (pas de sucre), confiance 2a, "
              "note « external library spectrum (MassBank) », "
              "adduit [M-H]-, masse exacte, RIEN de mesuré",
              que and que[0].get("confidence_level") == "2a"
              and "external library spectra (sources: "
              "MassBank; MoNA)"
              in (que[0].get("notes") or "")
              and (que[0].get("adduct") or "") == "[M-H]-"
              and (que[0].get("exact_mass") or "")
              == "302.0477"
              and not (que[0].get("measured_mz") or "").strip()
              and not (que[0].get("RT_min") or "").strip())
        check("S46 : master — AUCUNE ligne LIB_ pour les "
              "spectres GNPS/MoNA sans composé propre "
              "(feature_id CCMSLIB/VF-NPL inexistants : "
              "records MGF-only, PAS de ligne master)",
              not any("CCMSLIB" in (r.get("feature_id") or "")
                      or "VF-NPL" in (r.get("feature_id") or "")
                      for r in rows))
        hes = [r for r in lib if (r.get("feature_id") or "")
               .startswith("LIB_AIRONFALNSFWJAS")]
        check("S46 : ligne LIB_ hespéritine — polarité/adduit "
              "POS [M+H]+ (issus du record public)",
              hes and (hes[0].get("polarity") or "") == "POS"
              and (hes[0].get("adduct") or "") == "[M+H]+")
        glu = [r for r in lib if (r.get("feature_id") or "")
               .startswith("LIB_XAFXQFSFBQGLMK")]
        check("S46 : ligne LIB_ quercétine-GLUCOSIDE — nom "
              "GÉNÉRIQUÉ « Quercetin 3-O-hexoside », note "
              "« sugar identity not confirmed by MS alone » + "
              "nom EXACT de MassBank, confiance 2a, RIEN de "
              "mesuré",
              glu and glu[0].get("name")
              == "Quercetin 3-O-hexoside"
              and "sugar identity not confirmed by MS alone"
              in (glu[0].get("notes") or "")
              and 'original library name: '
              '"Quercetin 3-O-glucoside"'
              in (glu[0].get("notes") or "")
              and glu[0].get("confidence_level") == "2a"
              and not (glu[0].get("measured_mz") or "").strip())
        spe = [r for r in lib if (r.get("feature_id") or "")
               .startswith("LIB_PFNFFQAPHRNGJQ")]
        check("S46 : ligne LIB_ SPERMINE — polyamine ajoutée "
              "(nom inchangé, confiance 2a, POS [M+H]+, "
              "formule C10H26N4)",
              spe and spe[0].get("name") == "Spermine"
              and spe[0].get("confidence_level") == "2a"
              and (spe[0].get("polarity") or "") == "POS"
              and (spe[0].get("adduct") or "") == "[M+H]+"
              and (spe[0].get("formula") or "") == "C10H26N4")
        ret = [r for r in lib if (r.get("feature_id") or "")
               .startswith("LIB_RETRO")]
        check("S46 : RÉTRO-APPLICATION — la ligne LIB_ ancienne "
              "« Kaempferol 3-O-glucoside » devient "
              "« Kaempferol 3-O-hexoside », note avec le nom "
              "d'origine UNE SEULE fois, aucune nouvelle ligne "
              "LIB_ pour son InChIKey",
              ret and ret[0].get("name")
              == "Kaempferol 3-O-hexoside"
              and (ret[0].get("notes") or "")
              .count("Kaempferol 3-O-glucoside") == 1
              and len([r for r in lib
                       if (r.get("inchikey") or "")
                       == "RETRO-UHFFFAOYSA-N"]) == 1)
        # --- exclusions : synthèse Excel
        xlsx = feuille_xlsx(B.SYNTHESE_XLSX)
        check("S46 : synthèse Excel — AUCUNE ligne LIB_ (le "
              "summary liste les composés INJECTÉS seulement)",
              "LIB_" not in xlsx
              and "public library" not in xlsx.lower())
        # --- idempotence : 2e run -> 0 nouveau composé
        con2, err2, journal2 = lancer(B, d)
        verifier_communs("S46b", con2, err2, journal2, n_std=1,
                         n_fichiers=3)
        check("S46b : bandeau d'en-tête du 2e run « + 5 public "
              "library compound(s) (MassBank/GNPS/MoNA, 2a) » "
              "(master amendé LU au démarrage)",
              any("+ 5 public library compound(s) "
                  "(MassBank/GNPS/MoNA, 2a)" in l
                  for l in bandeau_entete(con2)))
        check("S46b : idempotence — « 0 new library "
              "compound(s) » au 2e run (InChIKey déjà en "
              "banque)",
              "0 new library compound(s) added to the master"
              in journal2)
        rows2 = lire_master(B.MASTER_CSV)
        check("S46b : idempotence — master toujours à 5 lignes "
              "LIB_ (pas de doublon), la ligne rétro garde son "
              "nom générique et sa note UNE SEULE fois",
              sum(1 for r in rows2
                  if (r.get("feature_id") or "")
                  .startswith("LIB_")) == 5
              and any(r.get("feature_id")
                      == "LIB_RETRO-UHFFFAOYSA-N"
                      and r.get("name")
                      == "Kaempferol 3-O-hexoside"
                      and (r.get("notes") or "")
                      .count("Kaempferol 3-O-glucoside") == 1
                      for r in rows2))
    finally:
        B.telecharger_librairie = tel_vrai
        B.telecharger_gnps = gnps_vrai
        B.collecter_mona = mona_vrai
        B.requete_url = req_vrai
        B.ENRICHIR_LIBRAIRIE = False


def sc_collage_multiple():
    titre("S45 — COLLAGE MULTIPLE de chemins à l'invite : "
          "« dossier1\"dossier2\" » -> dossiers enchaînés un par "
          "un")
    d = scenario("collage_multiple")
    configurer(B, d)

    class FauxStdin:
        def __init__(self, lignes):
            self.lignes = list(lignes)
        def isatty(self):
            return True
        def readline(self, *a):
            return self.lignes.pop(0) if self.lignes else chr(10)

    vrai_stdin = sys.stdin
    sous1 = os.path.join(d, "dossier flavo 2017")
    sous2 = os.path.join(d, "dossier flavo 2018")
    dd = os.path.join(d, "Commercial_Std.d")
    os.makedirs(sous1, exist_ok=True)
    os.makedirs(sous2, exist_ok=True)
    os.makedirs(dd, exist_ok=True)

    # -- collage de 2 chemins cités CONCATÉNÉS (capture de
    #    Stéphane : « "Z:\...flavonoides""Z:\...flavo" »)
    sys.stdin = FauxStdin(['"%s""%s"%s' % (sous1, sous2, chr(10))])
    try:
        check("S45 : collage de 2 chemins concaténés -> LISTE "
              "[dossier1, dossier2]",
              B.demander_dossier(d) == [sous1, sous2])

        # -- 3 chemins, un INVALIDE au milieu -> les 2 valides
        #    gardés + l'introuvable SIGNALÉ
        con_u = io.StringIO()
        v_stdout = sys.stdout
        sys.stdout = con_u
        sys.stdin = FauxStdin(
            ['"%s""C:\\nexiste\\pas""%s"%s'
             % (sous1, sous2, chr(10))])
        try:
            rep = B.demander_dossier(d)
        finally:
            sys.stdout = v_stdout
        check("S45 : chemin invalide au milieu IGNORÉ (les 2 "
              "valides gardés, message « folder not found "
              "(ignored) »)",
              rep == [sous1, sous2]
              and "folder not found (ignored)" in con_u.getvalue())

        # -- dossier .d accepté dans un collage multiple
        sys.stdin = FauxStdin(['"%s""%s"%s' % (sous1, dd, chr(10))])
        check("S45 : dossier .d accepté dans un collage multiple",
              B.demander_dossier(d) == [sous1, dd])

        # -- TOUS invalides puis Entrée vide -> None
        sys.stdin = FauxStdin(['"C:\\nq1""C:\\nq2"%s' % chr(10),
                               chr(10)])
        check("S45 : tous les chemins invalides puis Entrée vide "
              "-> None",
              B.demander_dossier(d) is None)

        # -- saisie simple (1 seul chemin cité) -> TOUJOURS une
        #    CHAÎNE (comportement 22e inchangé)
        sys.stdin = FauxStdin(['  "%s" %s' % (sous1, chr(10))])
        check("S45 : saisie simple (1 chemin) -> chaîne unique "
              "INCHANGÉE",
              B.demander_dossier(d) == sous1)
    finally:
        sys.stdin = vrai_stdin

    # -- RUN COMPLET : double-clic dans NEW vide + collage de
    #    DEUX dossiers rutine -> le 1er est mesuré, le 2e
    #    enchaîné comme le fait le __main__
    d1 = os.path.join(d, "acq_2017")
    d2 = os.path.join(d, "acq_2018")
    os.makedirs(d1)
    os.makedirs(d2)
    montage_rutine_blanc(d1)
    montage_rutine_blanc(d2)
    new = os.path.join(d, "NEW")
    os.makedirs(new, exist_ok=True)
    con_buf = io.StringIO()
    vrai_stdout = sys.stdout
    B.DOSSIER_MZXML = new
    B._CONSOLE = None
    B._JOURNAL_FH = None
    B._DERNIERE_LIGNE = ""
    B.sys.argv = [SCRIPT]
    B._DOSSIERS_A_TRAITER = []
    err45 = "PAS_DE_SYSTEMEXIT"
    sys.stdout = con_buf
    sys.stdin = FauxStdin(['"%s""%s"%s' % (d1, d2, chr(10))])
    try:
        B.main()
    except SystemExit as e:
        err45 = e
    finally:
        B._CONSOLE = None          # AVANT de restaurer (piège)
        B._JOURNAL_FH = None
        sys.stdout = vrai_stdout
        sys.stdin = vrai_stdin
        B.DOSSIER_MZXML = d
    con45 = con_buf.getvalue()
    check("S45 : run 1 sans erreur, bandeau « 2 folder(s) pasted "
          "at once » + « (1 after this one) »",
          err45 == "PAS_DE_SYSTEMEXIT"
          and "2 folder(s) pasted at once" in con45
          and "(1 after this one)" in con45)
    check("S45 : run 1 = le PREMIER dossier collé (FINISHED "
          "1 standard / 3 files)",
          "FINISHED — 1 standard(s) measured over 3 file(s)"
          in con45)
    check("S45 : les dossiers suivants mis en file "
          "(_DOSSIERS_A_TRAITER)",
          list(B._DOSSIERS_A_TRAITER) == [d2])

    # -- le __main__ enchaîne : run 2 sur le dossier suivant
    con_buf2 = io.StringIO()
    B._CONSOLE = None
    B._JOURNAL_FH = None
    B._DERNIERE_LIGNE = ""
    err45b = "PAS_DE_SYSTEMEXIT"
    sys.stdout = con_buf2
    try:
        while B._DOSSIERS_A_TRAITER:
            B.main(B._DOSSIERS_A_TRAITER.pop(0))
    except SystemExit as e:
        err45b = e
    finally:
        B._CONSOLE = None
        B._JOURNAL_FH = None
        sys.stdout = vrai_stdout
    con45b = con_buf2.getvalue()
    check("S45 : run 2 = le DEUXIÈME dossier enchaîné (FINISHED "
          "sans nouvelle invite)",
          err45b == "PAS_DE_SYSTEMEXIT"
          and "FINISHED — 1 standard(s) measured over 3 file(s)"
          in con45b
          and "Enter the data folder path" not in con45b)
    check("S45 : file VIDE après le 2e run",
          list(B._DOSSIERS_A_TRAITER) == [])
    rows = lire_master(B.MASTER_CSV)
    check("S45 : master amendé par les DEUX runs (rutine, "
          "4 lignes)",
          len(rows) == 4
          and {r["cas"] for r in rows} == {"153-18-4"})


# ==================================================================
# S46 — DÉDOUBLONNAGE DES CIBLES PAR (polarité, adduit) + MESSAGE
#      DAD UNE FOIS PAR FICHIER (capture de Stéphane du run réel
#      28/10 00:18 : console inondée de « DAD cube défaillant »
#      2 à 8 fois par fichier, et anciennes mesures d'autres
#      analyses ÉCRASÉES à l'écriture)
# ==================================================================
def sc_dedup_cibles():
    titre("S46 — dédoublonnage des cibles (polarité, adduit) : "
          "l'ancienne mesure d'une AUTRE analyse est CONSERVÉE + "
          "message DAD une fois par fichier")
    d = scenario("dedup_cibles")
    configurer(B, d)
    montage_rutine_blanc(d)
    # cube DAD DÉFAILLANT sur le fichier 28994 uniquement (copie
    # du run S0c-inv : canaux 55-65 gain inversé + canal 166
    # instable) -> le message doit sortir UNE SEULE fois pour ce
    # fichier, malgré ses 2 cibles ([M-H]- et [M+HCOO]-)
    d_d = os.path.join(d, "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_"
                       "SEQ01_1_28994.d")
    _u2_bandes(os.path.join(d_d, "153-18-4_10ugmL_Eau-MeOH_NEG_"
                            "10uL_SEQ01_1_28994.u2"),
               inverse=range(55, 66), instable={166: 6.0})
    # master seedé : ligne IDENTITÉ rutine (adduits NEG par défaut)
    # + ligne MESURÉE rutine d'une AUTRE analyse (28777, ABSENTE
    # du dossier) qui partage (CAS, polarité, adduit [M-H]-) avec
    # les fichiers 28994/28995 — AVANT le 24e le filtre par CAS la
    # prenait comme cible et l'ÉCRASAIT à l'écriture
    ecrire_master(B.MASTER_CSV,
                  [ligne_master(),
                   ligne_master(cas="153-18-4", pol="NEG",
                                adduits="[M-H]-")])
    with open(B.MASTER_CSV, "r", encoding="utf-8-sig",
              newline="") as f:
        lg = list(csv.DictReader(f, delimiter=";"))
    for r in lg:
        if r.get("adduct") == "[M-H]-" and r.get("polarity") == "NEG":
            r['RT_min'] = "12.00"
            r['RT_ms_min'] = "12.00"
            r['raw_file'] = ("153-18-4_10ugmL_Eau-MeOH_NEG_10uL_"
                             "SEQ01_1_28777.mzXML")
    champs = []
    for r in lg:
        for k in r:
            if k not in champs:
                champs.append(k)
    with open(B.MASTER_CSV, "w", encoding="utf-8-sig",
              newline="") as f:
        w = csv.DictWriter(f, fieldnames=champs, delimiter=";")
        w.writeheader()
        w.writerows(lg)
    con, err, journal = lancer(B, d)
    verifier_communs("S46", con, err, journal, n_std=1, n_fichiers=3)
    check("S46 : dédoublonnage annoncé dans le journal (1 doublon "
          "PAR FICHIER rutine : identité + ancienne mesure 28777 "
          "partagent le couple NEG [M-H]-)",
          journal.count("duplicate target(s) of the bank "
                        "DEDUPLICATED") == 2)
    check("S46 : « expected compound ... -> 11 target(s) » APRES "
          "dédou (69e : périmètre complet NEG)",
          'expected compound (CAS from name): 153-18-4 -> 11 '
          'target(s)' in journal)
    check("S46 : le message « DAD cube défaillant » sort UNE SEULE "
          "FOIS dans la console (fichier 28994, 2 cibles -> "
          "1 message)",
          con.count('DAD cube défaillant') == 1)
    check("S46 : le journal garde « sign-corrected » UNE SEULE "
          "fois (print dédoublé par fichier)",
          journal.count('sign-corrected') == 1)
    rows = lire_master(B.MASTER_CSV)
    check("S46 : l'ancienne ligne MESURÉE 28777 (RT 12.00) est "
          "CONSERVÉE — avant le 24e elle était CONSOMMÉE/écrasée "
          "par le fichier courant (fid enrichi sans adduit : la "
          "ligne seedée n'a pas de measured_mz, adduit_mesure "
          "comportement inchangé)",
          any("28777" in (r.get('raw_file') or "")
              and r.get('RT_min') == "12.00" for r in rows)
          and any(r.get('feature_id')
                  == "153-18-4_NEG_28777" for r in rows))
    check("S46 : master final 5 lignes SANS doublon : 2 analyses "
          "neuves × 2 adduits + l'ancienne 28777",
          len(rows) == 5
          and sum("28994" in (r.get('raw_file') or "")
                  for r in rows) == 2
          and sum("28995" in (r.get('raw_file') or "")
                  for r in rows) == 2
          and sum("28777" in (r.get('raw_file') or "")
                  for r in rows) == 1)
    rep46 = open(B.RAPPORT_MD, encoding="utf-8").read()
    check("S46 : le REPORT .md liste le DAD cube défaillant — "
          "CHECK « DAD cube defective » dans Points to verify + "
          "compte des lignes dans Global checks (29e : tout ce "
          "que la console épurée ne montre plus est au rapport)",
          "DAD cube defective on" in rep46
          and "DAD cube defective (channels sign-corrected/"
              "interpolated)" in rep46)


# ==================================================================
# S47 — bilan des NOUVEAUX composés : cohérence interne des injections
# ==================================================================
def sc_bilan_nouveaux():
    titre("S47 — PREVIEW : les NOUVEAUX composés sont comparés à "
          "leurs propres injections (delta RT / delta m/z)")
    d = scenario("bilan_nouveaux")
    configurer(B, d)
    # master : 3 lignes d'IDENTITÉ SANS mesure (ni RT ni ppm ->
    # absentes de banque_avant -> comptées NOUVELLES au bilan) :
    # rutine (ABSENTE du dossier), quercétine et catéchine (dans
    # le dossier) ; AUCUN UV ni cube .u2 -> le RT vient du XIC
    ecrire_master(B.MASTER_CSV,
                  [ligne_master(),
                   ligne_master(cas="117-39-5", masse="302.0427",
                                adduits="[M-H]-", nom="quercetin"),
                   ligne_master(cas="154-23-4", masse="290.0790",
                                adduits="[M-H]-", nom="catechin")])
    mz_q = B.masse_theorique(302.0427, "[M-H]-")
    mz_c = B.masse_theorique(290.0790, "[M-H]-")
    for fic, mz, mu in (
            ("Quercetin_117-39-5_NEG10eV_RB1_01_28994.mzXML",
             mz_q, 10.00),
            ("Quercetin_117-39-5_NEG10eV_RB1_01_28995.mzXML",
             mz_q, 10.30),
            ("Catechin_154-23-4_NEG10eV_RB4_01_28996.mzXML",
             mz_c, 10.00)):
        g = grille(0.05, 20.0, 0.1, mu)
        scans = scans_ms1(g, [(mz, mu, 5000.0)], calibrant=CAL_PICS)
        scans += scans_ms2(mu, "%.6f" % mz, (10.0, 20.0, 40.0),
                           num0=len(scans))
        ecrire_mzxml(os.path.join(d, fic), scans)
    master_avant = open(B.MASTER_CSV,
                        encoding="utf-8-sig").read()
    B.PREVIEW = True
    try:
        con, err, journal = lancer(B, d)
    finally:
        B.PREVIEW = False
    check("S47 : run PREVIEW sans erreur", err is None)
    check("S47 : bandeau final « PREVIEW — NOTHING WRITTEN TO "
          "THE BANK »",
          'PREVIEW — NOTHING WRITTEN TO THE BANK' in con)
    check("S47 : TABLEAU des nouveaux « 2 NEW compound(s) of "
          "this folder (not in the bank) — detection check » + "
          "sous-titre « averaged over ALL detected adducts »",
          '2 NEW compound(s) of this folder (not in the bank)'
          in con
          and 'averaged over ALL detected adducts' in con)
    check("S47 : entête du tableau « m/z err avg/max » (17e :"
          " colonnes alignées, verdict en colonne dédiée)",
          'm/z err avg/max' in con)
    check("S47 : ligne quercétine du tableau : « quercetin "
          "(117-39-5) » avec dRT inj « 0.30 », verdict « CHECK »"
          " et une cellule delta m/z « X.XX avg/X.XX max »",
          'quercetin (117-39-5)' in con
          and any(('quercetin (117-39-5)' in l and '0.30' in l
                   and 'CHECK' in l)
                  for l in con.splitlines())
          and re.search(r'\d+\.\d\d avg/\d+\.\d\d max',
                        con) is not None)
    check("S47 : TOUTES les erreurs de masse du tableau < 5 ppm "
          "(m/z mesuré collé à la masse exacte attendue : le "
          "job de détection du pic est validé, c'est le but du "
          "tableau)",
          all(float(a) < 5.0 and float(b) < 5.0
              for a, b in re.findall(
                  r'(\d+\.\d\d) avg/(\d+\.\d\d) max',
                  con)))
    check("S47 : ligne catéchine à injection UNIQUE dans le "
          "tableau (« single inj »)",
          'single inj' in con and 'catechin (154-23-4)' in con)
    check("S47 : récapitulatif « 1 compound(s) compared: 0 OK / "
          "1 CHECK / 0 ALERT » (le nouveau multi-injections EST "
          "compté)",
          '1 compound(s) compared: 0 OK / 1 CHECK / 0 ALERT'
          in con)
    check("S47 : PAS de comparaison ancien/nouveau (« RT bank » "
          "ABSENT : la rutine du master n'est pas mesurée dans "
          "ce dossier)",
          'RT bank' not in con)
    check("S47 : master INCHANGÉ octet pour octet (PREVIEW)",
          open(B.MASTER_CSV, encoding="utf-8-sig").read()
          == master_avant)



# ==================================================================
# S52 — AMENDEMENT ONLY-OK (17e) : réponse O à la question finale
#      -> les composés SANS alerte entrent, les composés avec
#      alerte (RT ALERT ou m/z > 5 ppm) sont PASSÉS (mesures du
#      run non écrites, données déjà en banque conservées)
# ==================================================================
def sc_dossier_baf_par_run():
    titre("S54 — multi-dossiers natif : DOSSIER_BAF RECALCULÉ à "
          "chaque dossier (42e)")
    d = scenario("dossier_baf_par_run")
    d1 = os.path.join(d, "dossier1")
    d2 = os.path.join(d, "dossier2")
    os.makedirs(d1)
    os.makedirs(d2)
    configurer(B, d1)
    # dossier 1 : rutine + blanc, PLUS un vrai dossier .d (avec
    # analysis.baf) -> DOSSIER_BAF posé ; sans pyBaf2Sql le run
    # replie sur les mzXML du dossier 1
    montage_rutine_blanc(d1)
    d_d = os.path.join(
        d1, "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.d")
    os.makedirs(d_d, exist_ok=True)
    open(os.path.join(d_d, "analysis.baf"), "w").close()
    con1, err1, _ = lancer(B, d1)
    check("S54 : run 1 sans erreur, DOSSIER_BAF == dossier 1 "
          "(détection native, bandeau drag-and-dropped)",
          err1 is None and B.DOSSIER_BAF == os.path.abspath(d1)
          and "Native mode: .d folder provided "
          "(drag-and-dropped)" in con1)
    # dossier 2 : quercétine seule, SANS .d -> DOSSIER_BAF doit être
    # REMIS À VIDE et le run 2 doit mesurer le dossier 2 (avant le
    # 42e : il re-mesurait le dossier 1 !)
    mz_q = B.masse_theorique(302.0427, "[M-H]-")
    fic = "Quercetin_117-39-5_NEG10eV_RB1_01_28998.mzXML"
    g = grille(0.05, 20.0, 0.1, mz_q)
    scans = scans_ms1(g, [(mz_q, mz_q, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(mz_q, "%.6f" % mz_q, (10.0, 20.0, 40.0),
                      num0=len(scans))
    ecrire_mzxml(os.path.join(d2, fic), scans)
    con2, err2, _ = lancer(B, d2)
    check("S54 : 42e run 2 -> DOSSIER_BAF REMIS À VIDE (repli "
          "mzXML du dossier 2, PAS du dossier 1)",
          err2 is None and B.DOSSIER_BAF == ""
          and "28998.mzXML" in con2
          and "28994" not in con2 and "28995" not in con2)


def sc_pause_bornee_run():
    titre("S53 — fichier ABANDONNÉ (stockage injoignable trop "
          "long) : le run CONTINUE et FINIT (41e)")
    d = scenario("pause_bornee_run")
    configurer(B, d)
    montage_rutine_blanc(d)
    vrai_as = B.analyser_source

    def as_ko(fpath, *a, **k):
        if os.path.basename(fpath).endswith("28995.mzXML"):
            raise B.StockageInjoignable(fpath)
        return vrai_as(fpath, *a, **k)

    B.analyser_source = as_ko
    try:
        con, err, journal = lancer(B, d)
    finally:
        B.analyser_source = vrai_as
        B._STOCKAGE_PASSES_RUN.clear()
    check("S53 : run FINI sans erreur malgré le fichier "
          "abandonné", err is None)
    check("S53 : console « file SKIPPED, the run CONTINUES »",
          "file SKIPPED, the run CONTINUES" in con)
    with open(B.RAPPORT_MD, "r", encoding="utf-8") as f:
        rap = f.read()
    check("S53 : report Global checks + ALERT listent le fichier "
          "abandonné",
          "- File(s) SKIPPED (data storage unreachable "
          "too long): 1" in rap
          and "28995" in rap
          and "NOT measured this run" in rap)
    rows = lire_master(B.MASTER_CSV)
    check("S53 : master SANS les lignes du fichier sauté "
          "(28994 mesuré, 28995 absent)",
          any((r.get("raw_file") or "").endswith("28994.mzXML")
              for r in rows)
          and not any((r.get("raw_file") or "")
                      .endswith("28995.mzXML") for r in rows))
    check("S53 : bandeau FINISHED 1 standard mesuré",
          "1 standard(s) measured" in con)


def sc_amend_only_ok():
    titre("S52 — réponse O : amender SEULEMENT les composés sans"
          " alerte, les composés [ALERT] sont PASSÉS (17e)")
    d = scenario("amend_only_ok")
    configurer(B, d)
    montage_rutine_blanc(d)
    # master : rutine seedée RT 12.00 (banque AVANT le run ->
    # comparaison ancien/nouveau : delta ~1.90 = ALERT) + ligne
    # identité quercétine (NOUVEAU : cohérence interne entre
    # ses 2 injections)
    with open(B.MASTER_CSV, "r", encoding="utf-8-sig",
              newline="") as f:
        lg = list(csv.DictReader(f, delimiter=";"))
    lg.append(ligne_master(cas="117-39-5", masse="302.0427",
                           adduits="[M-H]-", nom="quercetin"))
    for r in lg:
        if r.get("cas") == "153-18-4":
            r['RT_min'] = "12.00"
            r['error_ppm'] = "2.50"
            r['raw_file'] = ("153-18-4_10ugmL_Eau-MeOH_NEG_10uL_"
                             "SEQ01_1_28994.mzXML")
    with open(B.MASTER_CSV, "w", encoding="utf-8-sig",
              newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lg[0]),
                           delimiter=";")
        w.writeheader()
        w.writerows(lg)
    # 2 injections quercétine SANS UV (RT du XIC) : delta RT
    # interne 0.10 min <= 0.15 -> verdict OK -> PAS d'alerte
    mz_q = B.masse_theorique(302.0427, "[M-H]-")
    for ana, mu in ((28998, 10.00), (28999, 10.10)):
        fic = ("Quercetin_117-39-5_NEG10eV_RB1_01_%d.mzXML"
               % ana)
        g = grille(0.05, 20.0, 0.1, mu)
        scans = scans_ms1(g, [(mz_q, mu, 5000.0)],
                         calibrant=CAL_PICS)
        scans += scans_ms2(mu, "%.6f" % mz_q, (10.0, 20.0, 40.0),
                          num0=len(scans))
        ecrire_mzxml(os.path.join(d, fic), scans)
    sy, rp, me, mgf, uv = (B.SYNTHESE_XLSX, B.RAPPORT_MD,
                           B.METHODS_CSV, B.MGF_SORTIE, B.UV_MGF)

    class FauxStdin:
        def __init__(self, lignes):
            self.lignes = list(lignes)

        def isatty(self):
            return True

        def readline(self, *a):
            return (self.lignes.pop(0) if self.lignes
                    else chr(10))

    vrai_stdin = sys.stdin
    B.PREVIEW = False
    B.DECISION_FIN = True
    sys.stdin = FauxStdin(['o' + chr(10)])
    try:
        con, err, journal = lancer(B, d)
    finally:
        B.PREVIEW = False
        B.DECISION_FIN = False
        sys.stdin = vrai_stdin
        B.SYNTHESE_XLSX, B.RAPPORT_MD = sy, rp
        B.METHODS_CSV, B.MGF_SORTIE, B.UV_MGF = me, mgf, uv
    rows = lire_master(B.MASTER_CSV)
    check("S52 : run interactif O -> sans erreur ni relance",
          err is None)
    check("S52 : question affichant le choix O « O = amend ONLY"
          " the compound(s) WITHOUT alert flag (1 passed) »",
          'O = amend ONLY the compound(s) WITHOUT alert flag'
          in con and '(1 passed)' in con)
    check("S52 : bandeau des passés « PASSED compound(s)"
          " (alert flag on RT or m/z): 153-18-4 »",
          'PASSED compound(s) (alert flag on RT or m/z):'
          ' 153-18-4' in con)
    check("S52 : bandeau « AMEND (ONLY the compounds WITHOUT"
          " alert flag) » (commit sélectif)",
          'AMEND (ONLY the compounds WITHOUT alert flag):'
          in con)
    check("S52 : master — rutine PASSEE : sa ligne seedée RT"
          " 12.00 est CONSERVÉE (données déjà en banque"
          " intactes) et AUCUNE ligne rutine re-mesurée"
          " (~10.0x) n'est écrite",
          any(r.get("cas") == "153-18-4"
              and r.get("RT_min") == "12.00" for r in rows)
          and not any(r.get("cas") == "153-18-4"
                      and r.get("RT_min") not in ("", "12.00",
                                                  None)
                      for r in rows))
    check("S52 : master — quercétine SANS alerte AMENDÉE"
          " (lignes mesurées RT_min non vide)",
          any(r.get("cas") == "117-39-5"
              and r.get("RT_min") not in ("", None)
              for r in rows))
    contenu_mgf = (open(mgf, encoding="utf-8").read()
                   if os.path.exists(mgf) else "")
    check("S52 : MGF MS — AUCUN bloc rutine migré (spectres du"
          " composé passé NON écrits, les anciens blocs du MGF"
          " réel resteraient intacts), blocs quercétine PRÉSENTS",
          'FEATURE_ID=153-18-4' not in contenu_mgf
          and 'FEATURE_ID=117-39-5' in contenu_mgf)
    check("S52 : bandeau FINISHED « 1 standard(s) measured »"
          " (n_std_fin RECALCULÉ sur les seuls composés non"
          " passés)",
          'FINISHED — 1 standard(s) measured' in con)
    check("S52 : rapport réel écrit au côté du master après le"
          " commit sélectif", os.path.exists(rp))



def sc_report_uv():
    titre("S48 — REPORT .md complet : tout ce que la console "
          "épurée ne montre plus y est listé (diagnostics DAD "
          "cube + fichiers 0 standard, 29e)")
    d = scenario("report_uv")
    configurer(B, d)
    B._ZERO_STANDARDS_RUN.clear()
    try:
        # -- unit : fichier 0 standard capturé -> Global checks
        #    + ALERT Points to verify (cas acacétine du run
        #    réel du dossier A)
        B._ZERO_STANDARDS_RUN.append(
            "Acacetin_480-44-4_POS80eV_RB3_01_22490.d")
        rep = B._contenu_rapport([], [], "dossier_test", 5, 0,
                                 {}, [], B.time.time() - 5)
        check("S48 : fichier 0 standard listé dans Global checks "
              "+ ALERT « Points to verify » (fenêtre UV / "
              "détection à diagnostiquer)",
              "Files with NO standard measured" in rep
              and "Acacetin_480-44-4_POS80eV_RB3_01_22490.d"
                  in rep
              and "0 standard measured" in rep)
        # -- unit : ligne master avec les 3 notes DAD cube ->
        #    CHECK DAD cube defective + CHECK zone + compte
        note_dad = ("DAD cube: 53 inverted channel(s) 240-316 "
                    "nm sign-corrected; DAD cube: 16 unstable "
                    "channel(s) 246-353 nm interpolated "
                    "(defective DAD zone); lambda_max in a "
                    "defective DAD zone (±3 nm)")
        ligs = [{B.COL["cas"]: "480-44-4",
                 B.COL["measured_mz"]: "285.0757",
                 B.COL["quality"]: "B",
                 B.COL["error_ppm"]: "1.0",
                 B.COL["notes"]: note_dad,
                 B.COL["raw_file"]: "acacetin.d",
                 B.COL["uv_max"]: "268;336"}]
        syn = [{"cas": "480-44-4", "name": "acacetin",
                "statut": "measured", "RT_mean": "10.50",
                "RT_variation": "", "RT_n_analyses": "2",
                "uv_lambda_max": "268;336",
                "detected_adducts": "[M+H]+",
                "RI_parabens_mean": ""}]
        rep2 = B._contenu_rapport(ligs, syn, "dossier_test", 5,
                                  1, {}, [], B.time.time() - 5)
        check("S48 : diagnostics DAD cube du master rendus dans le "
              "report (CHECK « DAD cube defective » + CHECK « λmax "
              "within a defective DAD zone » + ligne Global checks "
              "avec le compte)",
              "DAD cube defective on 1 line(s)" in rep2
              and "λmax within a defective DAD zone" in rep2
              and "DAD cube defective (channels sign-corrected/"
                  "interpolated): 1 line(s)" in rep2)
    finally:
        B._ZERO_STANDARDS_RUN.clear()


# ==================================================================
# S49 — PLUSIEURS DOSSIERS : UNE SEULE QUESTION D'AMENDEMENT
# POUR L'ENSEMBLE (30e)
# ==================================================================
def sc_decision_ensemble():
    titre("S49 — plusieurs dossiers : le script ne s’arrête"
          " pas pour valider chaque dossier — UNE SEULE "
          "question d’amendement pour l’ENSEMBLE (30e)")
    dk = scenario("decision_ensemble_banque")
    configurer(B, dk)
    d1 = scenario("decision_ensemble_d1")
    d2 = scenario("decision_ensemble_d2")
    # dossier 1 : montage rutine (2 runs + blanc MeOH)
    montage_rutine_blanc(d1)
    # master : identité rutine + identité quercétine (la rutine
    # est mesurée par le dossier 1, la quercétine par le dossier 2)
    ecrire_master(B.MASTER_CSV,
                  [ligne_master(),
                   ligne_master(cas="117-39-5", masse="302.0427",
                                adduits="[M-H]-", nom="quercetin")])
    # dossier 2 : une injection quercétine (XIC + UV chrom),
    # montage du S44 (CAS DIFFÉRENT de la rutine : le commit
    # doit porter les mesures des DEUX dossiers)
    mz_q = B.masse_theorique(302.0427, "[M-H]-")
    ficQ = "Quercetin_117-39-5_NEG10eV_RB3_01_22486.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(mz_q, MU_MS, 5000.0)], pol="-",
                      calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % mz_q,
                       (10.0, 20.0, 40.0), num0=len(scans))
    ecrire_mzxml(os.path.join(d2, ficQ), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM,
                 os.path.splitext(ficQ)[0], traces_uv_std())
    master_avant = open(B.MASTER_CSV,
                        encoding="utf-8-sig").read()
    sy, rp, me, mgf, uv = (B.SYNTHESE_XLSX, B.RAPPORT_MD,
                           B.METHODS_CSV, B.MGF_SORTIE, B.UV_MGF)

    class FauxStdin:
        def __init__(self, lignes):
            self.lignes = list(lignes)

        def isatty(self):
            return True

        def readline(self, *a):
            return (self.lignes.pop(0) if self.lignes
                    else chr(10))

    vrai_stdin = sys.stdin
    B.PREVIEW = False
    B.DECISION_FIN = True
    sys.stdin = FauxStdin(["a" + chr(10)])
    try:
        # -- dossier 1 avec le dossier 2 EN FILE : DIFFÉRÉ
        B._DOSSIERS_A_TRAITER = [d2]
        con1, err1, journal1 = lancer(B, d1)
        check("S49 : dossier 1 mesuré SANS erreur (question "
              "différée à la toute fin de la session)",
              err1 is None)
        check("S49 : bandeau « folder(s) still queued -> "
              "measurement CONTINUES » en fin de dossier 1",
              "still queued" in con1
              and "measurement CONTINUES" in con1)
        check("S49 : AUCUNE question d’amendement au dossier "
              "1 (ni résumé RT : le dossier est différé)",
              "AMEND the bank" not in con1
              and "RT SUMMARY" not in con1)
        check("S49 : master RÉEL inchangé octet pour octet "
              "après le dossier 1 (rien écrit)",
              open(B.MASTER_CSV, encoding="utf-8-sig").read()
              == master_avant)
        # -- dossier 2 = DERNIER : réunion de la session puis
        #    UNE SEULE question pour l'ENSEMBLE, réponse A
        B._DOSSIERS_A_TRAITER = []
        con2, err2, journal2 = lancer(B, d2)
        rows = lire_master(B.MASTER_CSV)
        rut = [r for r in rows if r.get("cas") == "153-18-4"]
        que = [r for r in rows if r.get("cas") == "117-39-5"]
        check("S49 : dossier 2 (dernier) -> UNE SEULE "
              "question pour l'ENSEMBLE des dossiers",
              err2 is None
              and con2.count("AMEND the bank with these") == 1)
        check("S49 : bandeau « AMEND NOW: writing the bank » "
              "au commit unique",
              "AMEND NOW: writing the bank" in con2)
        check("S49 : master amendé avec les mesures des DEUX "
              "dossiers (rutine dossier 1 MESURÉE analyses "
              "28994/28995, 4 lignes toutes mesurées + "
              "quercétine dossier 2 MESURÉE, aucune ligne "
              "d'identité ressuscitée)",
              len(rut) == 4
              and all((r.get("raw_file") or "").strip()
                      and r.get("RT_min") not in ("", None)
                      for r in rut)
              and all(any(a in (r.get("feature_id") or "")
                          for a in ("28994", "28995"))
                      for r in rut)
              and len(que) == 1
              and (que[0].get("raw_file") or "").strip()
              and que[0].get("RT_min") not in ("", None)
              and all((r.get("raw_file") or "").strip()
                      for r in rows))
        check("S49 : bandeau « FINISHED — 2 standard(s) "
              "measured over 4 file(s) » (l'ENSEMBLE des "
              "dossiers)",
              "FINISHED — 2 standard(s) measured over 4 "
              "file(s)" in con2)
        rep = (open(rp, encoding="utf-8").read()
               if os.path.exists(rp) else "")
        check("S49 : report réel écrit au dernier dossier, "
              "couvrant l'ENSEMBLE (rutine + quercétine, "
              "« Files processed: 4 — compounds measured: 2 »)",
              "rutine" in rep and "quercetin" in rep
              and "Files processed: 4" in rep
              and "compounds measured: 2" in rep)
        check("S49 : MGF UV réel écrit avec les spectres UV "
              "des DEUX dossiers (rutine cube DAD du dossier "
              "1 + quercétine chrom du dossier 2)",
              os.path.exists(uv)
              and "153-18-4" in open(uv,
                                       encoding="utf-8")
              .read()
              and "117-39-5" in open(uv,
                                       encoding="utf-8")
              .read())
        check("S49 : session purgée après la décision "
              "(prête pour la suivante)",
              not B._SESSION_MULTIDOSSIERS
              and not B._SESSION_MESURES
              and B._TMP_PREVIEW_SESSION is None)
    finally:
        B.PREVIEW = False
        B.DECISION_FIN = False
        B._DOSSIERS_A_TRAITER = []
        if hasattr(B, "_finir_session_amendement"):
            B._finir_session_amendement()
        sys.stdin = vrai_stdin
        B.SYNTHESE_XLSX, B.RAPPORT_MD = sy, rp
        B.METHODS_CSV, B.MGF_SORTIE, B.UV_MGF = me, mgf, uv


# main
# ==================================================================

# ==================================================================
# S50 — registre_31e : nom chromatographique décodé du .m, colonne
#      déduite du nom, valeurs sans unités, idempotence
# ==================================================================
def sc_registre_31e():
    titre("S50 — registre 31e : nom chromatographique (MethodName)"
          " + colonne DÉDUITE du nom + valeurs sans unités + "
          "idempotence")
    d = scenario("registre_31e")
    configurer(B, d)
    montage_rutine_blanc(d)
    NOM50 = "160608b_lcms_thermo_acclaim_c18_150-21-22uv"
    GRAD50 = ("0.000 min 5.0 %B, 2.000 min 5.0 %B, 15.000 min "
              "60.0 %B, 17.000 min 60.0 %B, 17.100 min 100.0 %B, "
              "19.000 min 100.0 %B, 19.010 min 5.0 %B, "
              "22.000 min 5.0 %B")
    ecrire_methode_hystar(
        d, contenu='<?xml version="1.0" encoding="utf-8"?>\n'
                   "<root>\n"
                   "<MethodName>" + NOM50 + "</MethodName>\n"
                   "<Pump>\n"
                   '  <FlowRate Value="0.5"/>\n'
                   "  <GradientTable>\n"
                   '   <Row Time="0.000" PctB="5.0"/>\n'
                   '   <Row Time="2.000" PctB="5.0"/>\n'
                   '   <Row Time="15.000" PctB="60.0"/>\n'
                   '   <Row Time="17.000" PctB="60.0"/>\n'
                   '   <Row Time="17.100" PctB="100.0"/>\n'
                   '   <Row Time="19.000" PctB="100.0"/>\n'
                   '   <Row Time="19.010" PctB="5.0"/>\n'
                   '   <Row Time="22.000" PctB="5.0"/>\n'
                   "  </GradientTable>\n"
                   '  <ColumnTemperature Value="45"/>\n'
                   " </Pump>\n</root>\n")
    con, err, journal = lancer(B, d)
    verifier_communs("S50", con, err, journal, n_std=1,
                     n_fichiers=3)
    mc = open(B.METHODS_CSV,
              encoding="utf-8").read().splitlines()
    check("S50 (54e) : registre : 1 ligne avec le NOM "
          "chromatographique décodé du <MethodName> + code M1 "
          "+ colonne DÉDUITE du nom + flux 0.5 SANS unités + "
          "gradient 8 points + four 45 SANS unités + solvants",
          len(mc) == 2
          and mc[0] == "data_folder;method_folder;"
          "chromatographic_method;method_code;column;flow;"
          "gradient;Oven temperature (°C);solvents;"
          "acquisition_date"
          and mc[1].startswith(d + ";29098.m;" + NOM50
                               + ";M1;Acclaim C18 150 x 2.1 mm "
                               "2.2 um;0.5;")
          and mc[1].endswith(GRAD50 + ";45;Water / ACN;"))
    rep50 = open(B.RAPPORT_MD, encoding="utf-8").read()
    check("S50 : report : « - Chromatographic method: » + colonne "
          "déduite + flux et four",
          ("- Chromatographic method: " + NOM50) in rep50
          and "- LC column: Acclaim C18 150 x 2.1 mm 2.2 um"
          in rep50
          and "- LC flow: 0.5 mL/min" in rep50
          and "- Column temperature: 45 °C" in rep50)
    avant50 = open(B.METHODS_CSV, encoding="utf-8").read()
    con2, err2, journal2 = lancer(B, d)
    check("S50 : re-run -> registre INCHANGÉ octet pour octet "
          "(idempotence), AUCUN bandeau METHOD REGISTRY",
          err2 is None
          and open(B.METHODS_CSV,
                   encoding="utf-8").read() == avant50
          and "METHOD REGISTRY" not in con2)


# ==================================================================
# S51 — qualite_energies : 3 analyses MONO-ÉNERGIE d'énergies
#      différentes -> qualité B monte en A (32e)
# ==================================================================
def sc_qualite_energies():
    titre("S51 — qualité A MONO-ÉNERGIE : 3 analyses d'énergies "
          "différentes cumulées -> B passe en A (32e)")
    d = scenario("qualite_energies")
    configurer(B, d)
    for ana, ce in ((28994, 10.0), (28995, 20.0), (28996, 40.0)):
        fic = ("153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_%d.mzXML"
               % ana)
        g = grille(0.05, 20.0, 0.1, MU_MS)
        scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)],
                          calibrant=CAL_PICS)
        scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (ce,),
                           num0=len(scans))
        ecrire_mzxml(os.path.join(d, fic), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM,
                     os.path.splitext(fic)[0], traces_uv_std())
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-")])
    con, err, journal = lancer(B, d)
    verifier_communs("S51", con, err, journal, n_std=1,
                     n_fichiers=3)
    rows = lire_master(B.MASTER_CSV)
    check("S51 : master 3 lignes (1 par analyse), TOUTES en "
          "qualité A (3 énergies DISTINCTES cumulées à travers "
          "les analyses + 8 fragments -> B monte en A)",
          len(rows) == 3
          and all(r["quality"] == "A" for r in rows))
    check("S51 : note « quality A (merged 3 collision energies "
          "over 3 analyses) » sur CHAQUE ligne",
          all("quality A (merged 3 collision energies over 3 "
              "analyses)" in (r["notes"] or "") for r in rows))
    check("S51 : console « quality A: 3 line(s) upgraded — 3+ "
          "collision energies merged ACROSS analyses »",
          "quality A: 3 line(s) upgraded" in con)
    rep51 = open(B.RAPPORT_MD, encoding="utf-8").read()
    check("S51 : report « - Quality A upgraded (3+ collision "
          "energies merged across analyses): 3 line(s) »",
          "- Quality A upgraded (3+ collision energies merged "
          "across analyses): 3 line(s)" in rep51)
    txt51 = open(B.MGF_SORTIE, encoding="utf-8").read()
    check("S51 : MGF : 3 blocs PAR ÉNERGIE SPECTRUM=energy_sum "
          "(option A)",
          txt51.count("SPECTRUM=energy_sum") == 3)


# ==================================================================
# S55 — exclusions_manuelles : standards_bank_exclusions.txt
#      (47e) : le fichier listé est PASSÉ — ni mesuré, ni
#      compté, ni alerté ; l'entrée fantôme est signalée
# ==================================================================
def sc_exclusions_manuelles():
    titre("S55 — exclusion manuelle : le fichier listé est "
          "PASSÉ (ni mesuré, ni compté, ni alerté)")
    d = scenario("exclusions_manuelles")
    configurer(B, d)
    fic_rut = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    fic_que = "117-39-5_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28995.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)],
                      calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0, 60.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic_rut), scans)
    mz_q = B.masse_theorique(302.0427, "[M-H]-")
    scans_q = scans_ms1(g, [(mz_q, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans_q += scans_ms2(MU_MS, "%.6f" % mz_q,
                         (10.0, 20.0, 40.0, 60.0),
                         num0=len(scans_q))
    ecrire_mzxml(os.path.join(d, fic_que), scans_q)
    ecrire_master(B.MASTER_CSV,
                  [ligne_master(),
                   ligne_master(cas="117-39-5", masse="302.0427",
                                adduits="[M-H]-", nom="quercetin")])
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic_rut)[0],
                 traces_uv_std())
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic_que)[0],
                 traces_uv_std())
    # liste d'exclusion DANS le scénario (le fichier par défaut
    # vit à côté du script et ne doit JAMAIS être lu par le
    # harnais) : la quercétine SANS extension, un commentaire,
    # une ligne vide et une entrée FANTÔME
    p_excl = os.path.join(d, "exclusions.txt")
    with open(p_excl, "w", encoding="utf-8") as f:
        f.write("# fichier renommé, à exclure des runs\n"
                "\n"
                "117-39-5_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28995\n"
                "Fichier_Inexistant_999-99-9_NEG_01_99999.d\n")
    ex_sauve = B.FICHIER_EXCLUSIONS
    B.FICHIER_EXCLUSIONS = p_excl
    try:
        con, err, journal = lancer(B, d)
    finally:
        B.FICHIER_EXCLUSIONS = ex_sauve
    verifier_communs("S55", con, err, journal, n_std=1, n_fichiers=1)
    check("S55 : bandeau « 1 file(s) EXCLUDED manually » avec le "
          "nom du fichier",
          "1 file(s) EXCLUDED manually (exclusions.txt)" in journal
          and "28995.mzXML" in journal)
    check("S55 : entrée fantôme signalée (« matched NO file "
          "this run »)",
          "fichier_inexistant_999-99-9_neg_01_99999.d" in journal
          and "matched NO file this run" in journal)
    with open(B.RAPPORT_MD, "r", encoding="utf-8") as f:
        rap = f.read()
    check("S55 : report Global checks « File(s) excluded "
          "manually (...) : 1 » avec le nom",
          "- File(s) excluded manually (exclusions.txt): 1" in rap
          and "117-39-5_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28995.mzXML"
          in rap)
    check("S55 : report « Files processed: 1 » (la quercétine "
          "exclue n'est pas comptée)",
          "- Files processed: 1 " in rap)
    rows = lire_master(B.MASTER_CSV)
    check("S55 : rutine MESURÉE, quercétine PAS mesurée",
          any(r.get("cas") == "153-18-4"
              and (r.get("measured_mz") or "").strip() for r in rows)
          and not any(r.get("cas") == "117-39-5"
                      and (r.get("measured_mz") or "").strip()
                      for r in rows))
    check("S55 : le fichier exclu est ABSENT des lignes RUN de la "
          "console (aucune mesure lancée sur lui)",
          re.search(r"RUN \d+/\d+ : .*28995", con) is None)
    check("S55 : PAS d'alerte « NO standard measured » (le fichier "
          "exclu n'est ni mesuré ni alerté)",
          "- Files with NO standard measured (standard searched): 0"
          in rap)


# ==================================================================
# S56 — polarite_detectee : nom SANS POS/NEG (48e) — la polarité
#      RÉELLE des scans crée la ligne de banque, le composé est
#      ajouté, identifié et MESURÉ dans le même run
# ==================================================================
def sc_polarite_detectee():
    titre("S56 — nom SANS POS/NEG : polarité DÉTECTÉE des scans, "
          "composé ajouté et mesuré (48e)")
    d = scenario("polarite_detectee")
    configurer(B, d)
    c_sauve = B.CACHE_PUBCHEM
    B.CACHE_PUBCHEM = os.path.join(d, "cache_pubchem.json")
    try:
        ecrire_master(B.MASTER_CSV, [ligne_master()])
        # cache PubChem pré-rempli (pas d'internet dans le harnais)
        with open(B.CACHE_PUBCHEM, "w", encoding="utf-8") as f:
            json.dump({
                "117-39-5": {"name": "quercetin",
                             "formula": "C15H10O7",
                             "mass": 302.0427,
                             "inchikey": "CLEFTEST-QUERCETINE-0",
                             "smiles": "Oc1ccccc1O",
                             "iupac": "quercetin (test)"}}, f)
        # fichier CAS en tête SANS POS/NEG (run réel 210411)
        fic = "117-39-5_MS2_10e_BA5_01_17052.mzXML"
        g = grille(0.05, 20.0, 0.1, MU_MS)
        mz_q = B.masse_theorique(302.0427, "[M-H]-")
        scans = scans_ms1(g, [(mz_q, MU_MS, 5000.0)],
                          calibrant=CAL_PICS)
        scans += scans_ms2(MU_MS, "%.6f" % mz_q,
                           (10.0, 20.0, 40.0, 60.0),
                           num0=len(scans))
        ecrire_mzxml(os.path.join(d, fic), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                     traces_uv_std())
        con, err, journal = lancer(B, d)
        verifier_communs("S56", con, err, journal, n_std=1,
                         n_fichiers=1)
        check("S56 : journal « polarity DETECTED from the MS "
              "scans (NEG) »",
              "polarity DETECTED from the MS scans (NEG)" in journal)
        check("S56 : bandeau « expected compound (CAS from "
              "name): 117-39-5 -> 11 target(s) » (69e)",
              "expected compound (CAS from name): 117-39-5"
              " -> 11 target(s)" in journal)
        rows = lire_master(B.MASTER_CSV)
        q = [r for r in rows if r.get("cas") == "117-39-5"]
        check("S56 : master : ligne 117-39-5 polarité NEG créée, "
              "identité depuis le cache PubChem, MESURÉE",
              len(q) == 1 and q[0].get("polarity") == "NEG"
              and (q[0].get("measured_mz") or "").strip()
              and q[0].get("name") == "quercetin")
        check("S56 : PAS de ligne POS fantôme (fichier acquis en "
              "NEG seul)",
              not any(r.get("cas") == "117-39-5"
                      and r.get("polarity") == "POS"
                      for r in rows))
    finally:
        B.CACHE_PUBCHEM = c_sauve


# ==================================================================
# S57 — ligne_run_zero_explicite : un zéro de la ligne RUN dit
#      TOUJOURS sa cause (49e) — composé absent de la banque !=
#      échec de détection
# ==================================================================
def sc_ligne_run_zero_explicite():
    titre("S57 — ligne RUN : un zéro dit sa CAUSE "
          "(not in the bank != nothing detected)")
    d = scenario("ligne_run_zero_explicite")
    configurer(B, d)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    # fichier SANS POS/NEG dans le nom et SANS scan lisible
    # (mzXML vide) : CAS reconnu, composé absent de la banque,
    # polarité INDÉTECTABLE -> aucune cible -> la ligne RUN doit
    # dire « CAS ... not in the bank, standard not searched »
    # et JAMAIS « 0 standard(s) » nu (le piège du run 210411)
    fic = "117-39-5_10ugmL_Eau-MeOH_10uL_SEQ01_1_28995.mzXML"
    ecrire_mzxml(os.path.join(d, fic), [])
    con, err, journal = lancer(B, d)
    verifier_communs("S57", con, err, journal, n_std=0, n_fichiers=1)
    check("S57 : ligne RUN « CAS 117-39-5 not in the bank, "
          "standard not searched »",
          re.search(r"RUN 1/1: .+ — CAS 117-39-5 not in the "
                    r"bank, standard not searched$",
                    con, re.MULTILINE) is not None)
    check("S57 : JAMAIS « — 0 standard(s) » nu dans les lignes RUN",
          not re.search(r"RUN \d+/\d+: .+ — 0 standard\(s\)", con))
    check("S57 : journal « no POS/NEG in the name and NO MS scan "
          "readable »",
          "no POS/NEG in the name and NO MS scan readable"
          in journal)
    with open(B.RAPPORT_MD, "r", encoding="utf-8") as f:
        rap = f.read()
    check("S57 : report « Files with NO standard measured "
          "(standard searched): 0 » (pas une fausse alerte)",
          "- Files with NO standard measured (standard "
          "searched): 0" in rap)


# ==================================================================
# S58 — purete_inversee : canaux DAD à GAIN INVERSÉ (défaut réel
#      2018, cas catéchine du run réel : 20 lignes sans pureté) —
#      la pureté se calcule sur les traces CORRIGÉES (50e) et une
#      pureté non calculable est EXPLIQUÉE (note + CHECK)
# ==================================================================
def sc_purete_inversee():
    titre("S58 — pureté : traces UV inversées corrigées ; case "
          "vide expliquée (50e)")
    # --- run 1 : λ 254/360 en DIPS NÉGATIFS (gain inversé — la
    # trace DESCEND au sommet), λ 280 saine (référence du pic UV)
    d = scenario("purete_inversee")
    configurer(B, d)
    fic = "Rutin_153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0, 60.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    g_uv = grille(0.0, 20.0, 0.05, MU_UV)
    traces = {
        280: [(t, gauss(t, MU_UV, 0.15, 1.0)) for t in g_uv],
        254: [(t, -40.0 * gauss(t, MU_UV, 0.15, 1.0)) for t in g_uv],
        360: [(t, -30.0 * gauss(t, MU_UV, 0.15, 1.0)) for t in g_uv],
    }
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0], traces)
    con, err, journal = lancer(B, d)
    verifier_communs("S58", con, err, journal, n_std=1)
    check("S58 : journal « inverted λ trace(s) sign-corrected »",
          "inverted λ trace(s) sign-corrected" in journal)
    rows = lire_master(B.MASTER_CSV)
    pur = [(r.get("uv_purity_pct") or "").strip() for r in rows]
    check("S58 : pureté REMPLIE (traces inversées corrigées — "
          "avant le 50e la case restait vide)",
          bool(pur) and all(p for p in pur))
    # --- run 2 : UNE SEULE λ -> pureté NON CALCULABLE (RSD
    # impossible) mais EXPLIQUÉE : note master + CHECK report +
    # ligne Global checks (avant le 50e : case vide MUETTE)
    d2 = scenario("purete_incalculable")
    configurer(B, d2)
    ecrire_mzxml(os.path.join(d2, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    traces2 = {280: [(t, gauss(t, MU_UV, 0.15, 1.0)) for t in g_uv]}
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces2)
    con, err, journal = lancer(B, d2)
    verifier_communs("S58b", con, err, journal, n_std=1)
    rows = lire_master(B.MASTER_CSV)
    check("S58b : pureté VIDE (1 seule λ : RSD impossible)",
          bool(rows)
          and not (rows[0].get("uv_purity_pct") or "").strip())
    check("S58b : note master « UV purity not computable »",
          bool(rows) and "UV purity not computable"
          in (rows[0].get("notes") or ""))
    with open(B.RAPPORT_MD, "r", encoding="utf-8") as f:
        rap = f.read()
    check("S58b : report CHECK « UV purity not computable on 1 "
          "line(s) »", "UV purity not computable on 1 line(s)"
          in rap)
    check("S58b : report Global checks « UV purity not computable "
          "...: 1 line(s) »",
          "UV purity not computable (unusable UV traces, "
          "defective DAD zone): 1 line(s)" in rap)


# ==================================================================
# S59 — rt_par_famille : un composé mesuré sur PLUSIEURS méthodes
#      chromatographiques (familles réelles 5-60%B/22min vs
#      2-100%B/20min) — les RT ne se mélangent JAMAIS : colonne
#      RT_by_method + point INFO du report (50e)
# ==================================================================
def sc_rt_par_famille():
    titre("S59 — RT par famille de méthode chromato : RT_by_method "
          "+ report INFO (50e)")
    # (54e) les codes M1/M2/M3... vivent dans une globale du
    # module : les tests UNITAIRES la réinitialisent pour
    # tester le REPLI (code_methode_courte) hors run réel
    B._CODES_METHODES = {}
    B._CODE_METHODE_RUN = ""
    mA = ("flow 0.5 mL/min ; gradient 0.000 min 5.0 %B, "
          "2.000 min 5.0 %B, 15.000 min 60.0 %B, "
          "17.100 min 100.0 %B, 19.010 min 5.0 %B, "
          "22.000 min 5.0 %B")
    mB = ("flow 0.5 mL/min ; gradient 0.000 min 2.0 %B, "
          "2.000 min 2.0 %B, 14.000 min 100.0 %B, "
          "17.010 min 2.0 %B, 20.000 min 2.0 %B")
    # --- unitaire : code_methode_courte (code de SÉRIE ignoré)
    check("S59 : unitaire — code_methode_courte distingue les "
          "familles (« 21811_ » ignoré)",
          B.code_methode_courte("21811_" + mA) == "5-100%B/22min"
          and B.code_methode_courte(mB) == "2-100%B/20min")
    # --- unitaire : ecrire_synthese multi-familles
    def ligne(rt, mth, fid, fraw):
        return {"feature_id": fid,
                "name": "rutine", "formula": "C27H30O16",
                "exact_mass": "610.1534", "inchikey": "x",
                "smiles": "x", "cas": "153-18-4",
                "adduct": "[M-H]-;[M+HCOO]-", "polarity": "NEG",
                "iupac_name": "x", "measured_mz": "609.1461",
                "error_ppm": "0.00", "RT_min": rt,
                "RT_ms_min": rt, "RT_source": "UV",
                "ms_saturated": "no", "uv_purity_pct": "98.0",
                "method": mth, "quality": "A",
                "confidence_level": "1",
                "uv_lambda_max": "254;355", "notes": "",
                "raw_file": fraw,
                "acquisition_date": "2026-10-27",
                "ms2_energies_eV": "10-20",
                "ms2_fragment_count": "5",
                "ms2_top_fragments": "301.0 (100.0)"}
    lignes = [ligne("10.00", mA, "153-18-4_NEG_21811_[M-H]-",
                    "Rutin_153-18-4_NEG10eV_RB1_01_21811.d"),
              ligne("10.10", mA, "153-18-4_NEG_21812_[M-H]-",
                    "Rutin_153-18-4_NEG20eV_RB1_01_21812.d"),
              ligne("10.05", mA, "153-18-4_NEG_21813_[M-H]-",
                    "Rutin_153-18-4_NEG40eV_RB1_01_21813.d"),
              ligne("13.20", mB, "153-18-4_NEG_22486_[M-H]-",
                    "Rutin_153-18-4_NEG10eV_RB1_01_22486.d")]
    s0 = B.ecrire_synthese(lignes)[0]
    check("S59 : unitaire — RT_mean/variation/n = famille "
          "MAJORITAIRE (10.05 / 0.10 / 3), PAS un mélange 10-13",
          s0["RT_mean"] == "10.05" and s0["RT_variation"] == "0.10"
          and s0["RT_n_analyses"] == "3")
    check("S59 : unitaire — RT_by_method liste CHAQUE famille",
          s0["RT_by_method"] == "5-100%B/22min: 10.05 "
          "(var 0.10, n=3) ; 2-100%B/20min: 13.20 "
          "(var 0.00, n=1)")
    check("S59 : unitaire — UNE seule famille -> RT_by_method "
          "vide (pas de bruit)",
          B.ecrire_synthese(lignes[:2])[0]["RT_by_method"] == "")
    # --- e2e : master seedé multi-familles + fichier d'un CAS
    # ABSENT (rien cherché, les lignes rutine restent telles
    # quelles) -> report INFO + summary xlsx avec la colonne
    d = scenario("rt_par_famille")
    configurer(B, d)
    champs = ["feature_id", "name", "formula", "exact_mass",
              "inchikey", "smiles", "cas", "adduct", "polarity",
              "iupac_name", "measured_mz", "error_ppm", "RT_min",
              "RT_ms_min", "RT_source", "ms_saturated",
              "uv_purity_pct", "RI", "ms2_energies_eV",
              "ms2_fragment_count", "ms2_top_fragments",
              "raw_file", "acquisition_date", "method", "quality",
              "confidence_level", "uv_lambda_max", "notes"]
    with open(B.MASTER_CSV, "w", encoding="utf-8-sig",
              newline="") as f:
        w = csv.DictWriter(f, fieldnames=champs, delimiter=";",
                           restval="")
        w.writeheader()
        w.writerows(lignes)
    fic2 = "117-39-5_10ugmL_Eau-MeOH_10uL_SEQ01_1_28995.mzXML"
    ecrire_mzxml(os.path.join(d, fic2), [])
    con, err, journal = lancer(B, d)
    verifier_communs("S59", con, err, journal, n_std=0,
                     n_fichiers=1)
    with open(B.RAPPORT_MD, "r", encoding="utf-8") as f:
        rap = f.read()
    check("S59 : report INFO « measured with 2 chromatographic "
          "method(s) » + RT per method",
          "measured with 2 chromatographic method(s)" in rap
          and "RT per method: 5-100%B/22min: 10.05 (var 0.10, "
          "n=3) ; 2-100%B/20min: 13.20" in rap)
    check("S59 : report Global checks « UV purity not computable "
          "...: 0 line(s) »",
          "UV purity not computable (unusable UV traces, "
          "defective DAD zone): 0 line(s)" in rap)
    with zipfile.ZipFile(B.SYNTHESE_XLSX) as z:
        feuille = z.read("xl/worksheets/sheet1.xml").decode(
            "utf-8")
    check("S59 : summary xlsx — colonne RT_by_method présente et "
          "remplie (2 familles listées)",
          "RT_by_method" in feuille and "5-100%B/22min"
          in feuille and "2-100%B/20min" in feuille)


# ==================================================================
# S60 — parse_glue_cas : conventions du dossier réel 260123 (run
#      n°4) — mode collé au CAS par +/- ou CAS en tête de nom :
#      450 fichiers étaient ignorés « no CAS in the name »
# ==================================================================
def sc_parse_glue_cas():
    titre("S60 — noms à CAS collé par +/- (260123) : CAS trouvé, "
          "standard cherché (53e)")
    # --- unitaires : les 4 conventions réelles du dossier 260123
    infos = B.parse_nom_fichier(
        "Acacetin_480-44-4+MS2_2040_RD2_01_12694.d")
    check("S60 : « Molécule_CAS+MS2_... » -> cas 480-44-4",
          infos["cas"] == "480-44-4")
    infos = B.parse_nom_fichier(
        "121-32-4+MS2_10e_RA5_01_12722.d")
    check("S60 : « CAS+MS2_... » en tête -> cas 121-32-4",
          infos["cas"] == "121-32-4")
    infos = B.parse_nom_fichier(
        "1-4DicaffQuinAc_1182-34-9-MS2_10e_RA6_01_10631.d")
    check("S60 : « Molécule_CAS-MS2_... » -> cas 1182-34-9",
          infos["cas"] == "1182-34-9")
    infos = B.parse_nom_fichier(
        "Spiraeosid_20229-56-5+_RE5_01_10136.d")
    check("S60 : « Molécule_CAS+_... » -> cas 20229-56-5",
          infos["cas"] == "20229-56-5")
    infos = B.parse_nom_fichier(
        "22688-78-4-2_9ugmL_Eau-MeOH_NEG_5uL_GD4_1_29033.d")
    check("S60 : suffixe d'injection « CAS-2 » intact après "
          "l'élargissement",
          infos["cas"] == "22688-78-4"
          and infos["suffixe_injection"] == "2"
          and infos["polarity"] == "NEG")
    # --- e2e : 3 fichiers rutine à CAS collé (sans POS/NEG dans
    # le nom -> polarité DÉTECTÉE des scans, 48e) + 1 blanc MeOH
    d = scenario("parse_glue_cas")
    configurer(B, d)
    noms = ["Rutin_153-18-4+MS2_2040_RD2_01_12694.mzXML",
            "153-18-4+MS2_10e_RA5_01_12722.mzXML",
            "1-4DicaffQuinAc_153-18-4-MS2_10e_RA6_01_10631.mzXML",
            "MeOH+_RA1_01_21841.mzXML"]
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0),
                       num0=len(scans))
    for n in noms:
        ecrire_mzxml(os.path.join(d, n), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    ecrire_methode_hystar(
        d, contenu='<?xml version="1.0"?>'
                   "<HyStarMethod><Pump><ColumnConfiguration>"
                   "<ColumnName>Acclaim C18 150 x 2.1 mm 2.2 um"
                   "</ColumnName></ColumnConfiguration></Pump>"
                   "</HyStarMethod>")
    con, err, journal = lancer(B, d)
    verifier_communs("S60", con, err, journal, n_std=1,
                     n_fichiers=4)
    rows = lire_master(B.MASTER_CSV)
    ruts = [r for r in rows if r.get("raw_file", "")
            .startswith(("Rutin_153-18-4+MS2",
                         "153-18-4+MS2",
                         "1-4DicaffQuinAc_153-18-4-MS2"))]
    check("S60 : master lignes écrites pour les 3 fichiers à CAS "
          "collé (feature_id CAS_POL_analyse)",
          len(ruts) >= 3)
    with open(B.RAPPORT_MD, "r", encoding="utf-8") as f:
        rap = f.read()
    check("S60 : report « LC method parameters: flow and gradient "
          "could not be read from the method folder »",
          "LC method parameters: flow and gradient could not "
          "be read from the method folder" in rap)


# ==================================================================
# S61 — 54e correctif : familles chimiques, codes de méthode
#      chromatographique (M1/M2...), colonne master
#      chromatographic_method (mesurée + backfill), liste des
#      composés en ALERT/CHECK en fin de report, seuil ppm 10
#      sous 200 m/z, CAS collé SANS séparateur
# ==================================================================
def sc_familles_codes():
    titre("S61 — Familles chimiques + codes chromato M1/M2 + "
          "colonne chromatographic_method + liste ALERT/CHECK + "
          "seuil ppm bas m/z (54e)")
    # --- familles chimiques (54e) : noms réels de la banque
    check("S61 : famille_chimique — glycosides explicites et "
          "aglycones des vrais noms de la banque",
          B.famille_chimique("Rutin") == "Flavonol glycoside"
          and B.famille_chimique("Quercetin 3-O-glucoside")
          == "Flavonol glycoside"
          and B.famille_chimique("Hesperidin")
          == "Flavanone glycoside"
          and B.famille_chimique("Catechin") == "Flavan-3-ol"
          and B.famille_chimique("Acacetin") == "Flavone")
    check("S61 : famille_chimique — phénols simples, "
          "phénolamides, acides, vide",
          B.famille_chimique("Catechol") == "Simple phenol"
          and B.famille_chimique(
              "N1,N10-Bis(p-coumaroyl)spermidine")
          == "Phenolamide"
          and B.famille_chimique("Malic Acid") == "Organic acid"
          and B.famille_chimique("") == "")
    # --- seuil ppm adapté aux petits m/z (54e)
    check("S61 : seuil_ppm — 10 ppm SOUS 200 m/z, 5 ppm "
          "au-dessus (demande de Stéphane : 5 c'est trop bas "
          "sous 200)",
          B.seuil_ppm(150.0) == 10.0
          and B.seuil_ppm(250.0) == 5.0)
    # --- CAS collé SANS séparateur (54e, le fichier ignoré du
    #     run n°5 : « 1-4DicaffQuinAc1182-34-9_NEG_MS2_... »)
    infos = B.parse_nom_fichier(
        "1-4DicaffQuinAc1182-34-9_NEG_MS2_40e_RA6_01_10633.d")
    check("S61 : « MoléculeCAS_NEG_... » collé SANS séparateur "
          "-> cas 1182-34-9 (le fichier du run n°5 n'est plus "
          "ignoré)",
          infos["cas"] == "1182-34-9"
          and infos["polarity"] == "NEG")
    # --- codes M1/M2 par famille chromatographique (54e) :
    #     2 familles -> 2 codes ; re-run -> MÊME code, registre
    #     idempotent (aucun doublon)
    with tempfile.TemporaryDirectory() as td61:
        _mc = B.METHODS_CSV
        B.METHODS_CSV = os.path.join(td61, "methods.csv")
        try:
            gradA61 = ("0.000 min 2.0 %B, 2.000 min 2.0 %B, "
                       "14.000 min 100.0 %B, 17.010 min 2.0 %B, "
                       "20.000 min 2.0 %B")
            gradB61 = ("0.000 min 5.0 %B, 22.000 min 60.0 %B")
            resA61 = ("flow 0.5 mL/min ; gradient %s" % gradA61)
            resB61 = ("flow 0.5 mL/min ; gradient %s" % gradB61)
            a61 = B.enregistrer_methode(
                td61, resA61, "ok", "17052.m", "40 °C",
                "Acclaim C18 150 x 2.1 mm 2.2 um",
                "0.5 mL/min", gradA61)
            b61 = B.enregistrer_methode(
                os.path.join(td61, "autre"), resB61, "ok",
                "21814.m", "40 °C",
                "Acclaim C18 150 x 2.1 mm 2.2 um",
                "0.5 mL/min", gradB61)
            a62 = B.enregistrer_methode(
                td61, resA61, "ok", "17052.m", "40 °C",
                "Acclaim C18 150 x 2.1 mm 2.2 um",
                "0.5 mL/min", gradA61)
            lignes61 = open(
                B.METHODS_CSV,
                encoding="utf-8").read().splitlines()
        finally:
            B.METHODS_CSV = _mc
    check("S61 : registre — 2 familles chromatographiques -> "
          "codes M1 et M2 distincts, la même méthode "
          "ré-exécutée garde SON code, AUCUN doublon "
          "(idempotence)",
          a61 == [] and b61 == [] and a62 == []
          and len(lignes61) == 3
          and lignes61[1].split(";")[3] == "M1"
          and lignes61[2].split(";")[3] == "M2"
          and lignes61[1].endswith(
              gradA61 + ";40;Water / ACN;")
          and lignes61[2].endswith(
              gradB61 + ";40;Water / ACN;"))
    # --- e2e : colonne chromatographic_method du master (lignes
    #     mesurées + BACKFILL d'une ligne héritée) + liste des
    #     composés en ALERT à la fin du report (2 fichiers à RT
    #     écartés -> RT variation > 0.50)
    B._CODES_METHODES = {}
    B._CODE_METHODE_RUN = ""
    d = scenario("familles_codes")
    configurer(B, d)
    meth61 = ("flow 0.5 mL/min ; column Acclaim C18 150 x "
              "2.1 mm 2.2 um ; gradient 0.000 min 2.0 %B, "
              "2.000 min 2.0 %B, 14.000 min 100.0 %B, "
              "17.010 min 2.0 %B, 20.000 min 2.0 %B ; "
              "column temp 40 °C")
    champs61 = ["feature_id", "name", "formula", "exact_mass",
                "inchikey", "smiles", "cas", "adduct", "polarity",
                "iupac_name", "measured_mz", "error_ppm",
                "RT_min", "RT_ms_min", "RT_source",
                "ms_saturated", "uv_purity_pct", "RI",
                "ms2_energies_eV", "ms2_fragment_count",
                "ms2_top_fragments", "raw_file",
                "acquisition_date", "method", "quality",
                "confidence_level", "uv_lambda_max", "notes"]
    lhe = ligne_master(cas="117-39-5", nom="quercetin",
                       masse="302.0427",
                       adduits="[M-H]-")
    lhe["formula"] = "C15H10O7"
    lhe["inchikey"] = "REFJWTPEDVJJIY-UHFFFAOYSA-N"
    lhe["smiles"] = "C1=CC(=C(C=C1O)O)C2=C(C(=O)C3=C(" \
                    "C=C(C=C3O2)O)O)O"
    lhe["iupac_name"] = "quercetin (test)"
    lhe["feature_id"] = "117-39-5_NEG_17052_[M-H]-"
    lhe["method"] = meth61
    with open(B.MASTER_CSV, "w", encoding="utf-8-sig",
              newline="") as f:
        w = csv.DictWriter(f, fieldnames=champs61,
                           delimiter=";", restval="")
        w.writeheader()
        w.writerow(lhe)
    ecrire_methode_hystar(
        d, contenu='<?xml version="1.0" encoding="utf-8"?>\n'
                   "<HyStarMethod>\n <Pump>\n"
                   '  <FlowRate Value="0.5"/>\n'
                   "  <ColumnConfiguration>\n"
                   "   <ColumnName>Acclaim C18 150 x 2.1 mm "
                   "2.2 um</ColumnName>\n"
                   "  </ColumnConfiguration>\n"
                   "  <GradientTable>\n"
                   '   <Row Time="0.000" PctB="2.0"/>\n'
                   '   <Row Time="2.000" PctB="2.0"/>\n'
                   '   <Row Time="14.000" PctB="100.0"/>\n'
                   '   <Row Time="17.010" PctB="2.0"/>\n'
                   '   <Row Time="20.000" PctB="2.0"/>\n'
                   "  </GradientTable>\n"
                   '  <ColumnTemperature Value="40"/>\n'
                   " </Pump>\n</HyStarMethod>\n")
    g = grille(0.05, 20.0, 0.1, MU_MS)
    for nom61, dec in (("Rutin_153-18-4_NEG_MS2_10e_RB1_01_"
                        "10633.mzXML", 0.0),
                       ("Rutin_153-18-4_NEG_MS2_20e_RB1_01_"
                        "10634.mzXML", 2.0)):
        scans = scans_ms1(g, [(MZ_MH, MU_MS + dec, 5000.0)],
                          calibrant=CAL_PICS)
        scans += scans_ms2(MU_MS + dec, "%.6f" % MZ_MH,
                           (10.0, 20.0, 40.0),
                           num0=len(scans))
        ecrire_mzxml(os.path.join(d, nom61), scans)
    con, err, journal = lancer(B, d)
    verifier_communs("S61", con, err, journal, n_std=1,
                     n_fichiers=2)
    mc61 = open(B.METHODS_CSV,
                encoding="utf-8").read().splitlines()
    check("S61 : e2e registre — la famille du run porte le code "
          "M1 (1re famille du registre)",
          len(mc61) == 2
          and mc61[1].split(";")[3] == "M1"
          and mc61[1].endswith(";40;Water / ACN;"))
    rows = lire_master(B.MASTER_CSV)
    mes61 = [r for r in rows
             if ("10633" in r.get("raw_file", "")
                 or "10634" in r.get("raw_file", ""))]
    her61 = [r for r in rows
             if r.get("feature_id", "")
             == "117-39-5_NEG_17052_[M-H]-"]
    check("S61 : e2e master — colonne chromatographic_method : "
          "les lignes MESURÉES portent le code M1 du run",
          len(mes61) >= 2
          and all(r.get("chromatographic_method", "")
                  == "M1" for r in mes61))
    check("S61 : e2e master — BACKFILL : la ligne HÉRITÉE (code "
          "chromato vide, méthode de la même famille) reçoit "
          "aussi M1",
          len(her61) == 1
          and her61[0].get("chromatographic_method", "")
          == "M1"
          and her61[0].get("method", "") == meth61)
    with open(B.RAPPORT_MD, "r", encoding="utf-8") as f:
        rap61 = f.read()
    check("S61 : e2e report — liste des composés à la fin : "
          "« Compounds with ALERT checks (1): Rutin "
          "(153-18-4) » (RT variation 2.00 min > 0.50)",
          "Compounds with ALERT checks (1): Rutin (153-18-4)"
          in rap61
          and "RT variation 2.00 min > 0.50" in rap61)
    with zipfile.ZipFile(B.SYNTHESE_XLSX) as z:
        feuille61 = z.read(
            "xl/worksheets/sheet1.xml").decode("utf-8")
    check("S61 : e2e summary xlsx — colonne chemical_family "
          "présente et remplie (rutine -> Flavonol glycoside)",
          "chemical_family" in feuille61
          and "Flavonol glycoside" in feuille61)


# ==================================================================
# S62 — 55e correctif : la famille chromatographique = les 5
#      paramètres (colonne, flux, gradient, température de
#      colonne, solvants) — si l'UN change, la méthode est
#      DIFFÉRENTE (demande de Stéphane : « d'où la nécessité
#      de pouvoir comparer ces données entre elles »)
# ==================================================================
def sc_famille_5_parametres():
    titre("S62 — famille chromatographique = 5 paramètres : "
          "colonne + flux + gradient + température + solvants "
          "(55e)")
    col62 = "Acclaim C18 150 x 2.1 mm 2.2 um"
    grad62 = "0.000 min 5.0 %B, 20.000 min 95.0 %B"
    k62 = B.cle_famille_methode(col62, "0.300", grad62, "40",
                                "Water / ACN")
    texte62 = ("flow 0.300 mL/min ; column %s ; gradient %s ; "
               "column temp 40 °C" % (col62, grad62))
    check("S62 : la clé des 5 paramètres est LISIBLE depuis le "
          "texte de méthode du master (avec température — 55e : "
          "le texte gagne « column temp N °C »)",
          B.cle_famille_methode("", "", "", "", "", texte62)
          == k62)
    check("S62 : texte HÉRITÉ sans température -> clé SANS four, "
          "variante exacte de la clé complète "
          "(_code_famille_connue la retrouve)",
          B._cle_sans_four(k62)
          == B.cle_famille_methode(
              "", "", "", "", "",
              "flow 0.300 mL/min ; column %s ; gradient %s"
              % (col62, grad62)))
    check("S62 : UN SEUL paramètre qui change -> famille "
          "DIFFÉRENTE (colonne, flux, gradient, température, "
          "solvants)",
          k62 != B.cle_famille_methode(
              "Acclaim C18 100 x 2.1 mm 1.7 um", "0.300",
              grad62, "40", "Water / ACN")
          and k62 != B.cle_famille_methode(
              col62, "0.400", grad62, "40", "Water / ACN")
          and k62 != B.cle_famille_methode(
              col62, "0.300", "0.000 min 2.0 %B", "40",
              "Water / ACN")
          and k62 != B.cle_famille_methode(
              col62, "0.300", grad62, "45", "Water / ACN")
          and k62 != B.cle_famille_methode(
              col62, "0.300", grad62, "40", "Water / MeOH"))
    # --- registre : seule la TEMPÉRATURE change -> AUTRE code
    with tempfile.TemporaryDirectory() as td62:
        _mc = B.METHODS_CSV
        B.METHODS_CSV = os.path.join(td62, "methods.csv")
        try:
            res62 = ("flow 0.300 mL/min ; column %s ; gradient "
                     "%s" % (col62, grad62))
            r62 = B.enregistrer_methode(
                td62, res62, "ok", "17052.m", "40 °C", col62,
                "0.300 mL/min", grad62)
            r62b = B.enregistrer_methode(
                td62, res62, "ok", "17052.m", "45 °C", col62,
                "0.300 mL/min", grad62)
            r62c = B.enregistrer_methode(
                td62, res62, "ok", "17052.m", "40 °C", col62,
                "0.300 mL/min", grad62)
            lignes62 = open(
                B.METHODS_CSV,
                encoding="utf-8").read().splitlines()
        finally:
            B.METHODS_CSV = _mc
    check("S62 : registre — seule la TEMPÉRATURE de colonne "
          "change -> méthode DIFFÉRENTE (codes M1/M2) + alerte "
          "[OVEN:] ; retour à 40 °C -> alerte [OVEN:] en sens "
          "inverse mais le code M1 de la famille est RETROUVÉ "
          "et AUCUNE ligne dupliquée n'est ajoutée",
          r62 == []
          and len(r62b) >= 1
          and "[OVEN: '40' -> '45']" in r62b[0]
          and len(r62c) >= 1
          and "[OVEN: '45' -> '40']" in r62c[0]
          and len(lignes62) == 3
          and lignes62[1].split(";")[3] == "M1"
          and lignes62[2].split(";")[3] == "M2")


# ==================================================================
# S63 — 56e correctif : le RI (comme le RT) est calculé par
#      FAMILLE de méthode chromatographique — colonne
#      RI_by_method du summary + RI du tableau figé sur UNE
#      seule famille (la concaténation inter-méthodes se fera
#      plus tard en comparant les familles de RI_by_method)
# ==================================================================
def sc_ri_par_famille():
    titre("S63 — RI par famille de méthode chromato : "
          "RI_by_method + RI figé sur UNE famille (56e)")
    B._CODES_METHODES = {}
    B._CODE_METHODE_RUN = ""
    mA = ("flow 0.5 mL/min ; gradient 0.000 min 5.0 %B, "
          "2.000 min 5.0 %B, 15.000 min 60.0 %B, "
          "17.100 min 100.0 %B, 19.010 min 5.0 %B, "
          "22.000 min 5.0 %B")
    mB = ("flow 0.5 mL/min ; gradient 0.000 min 2.0 %B, "
          "2.000 min 2.0 %B, 14.000 min 100.0 %B, "
          "17.010 min 2.0 %B, 20.000 min 2.0 %B")
    mA40 = mA + " ; column temp 40 °C"
    mA45 = mA + " ; column temp 45 °C"

    def ligne(rt, ri, mth, fid, fraw):
        return {"feature_id": fid, "name": "rutine",
                "formula": "C27H30O16", "exact_mass": "610.1534",
                "inchikey": "x", "smiles": "x", "cas": "153-18-4",
                "adduct": "[M-H]-", "polarity": "NEG",
                "iupac_name": "x", "measured_mz": "609.1461",
                "error_ppm": "0.00", "RT_min": rt,
                "RT_ms_min": rt, "RT_source": "UV",
                "ms_saturated": "no", "uv_purity_pct": "98.0",
                "RI": ri, "method": mth, "quality": "A",
                "confidence_level": "1",
                "uv_lambda_max": "254;355", "notes": "",
                "raw_file": fraw,
                "acquisition_date": "2026-10-27",
                "ms2_energies_eV": "10-20",
                "ms2_fragment_count": "5",
                "ms2_top_fragments": "301.0 (100.0)"}
    lignes = [ligne("10.00", "870", mA, "f1", "a.d"),
              ligne("10.10", "874", mA, "f2", "b.d"),
              ligne("10.05", "872", mA, "f3", "c.d"),
              ligne("13.20", "890", mB, "f4", "d.d")]
    s0 = B.ecrire_synthese(lignes)[0]
    check("S63 : RI du tableau VIDÉ quand le RI couvre PLUSIEURS "
          "familles (variation et n restent affichés)",
          s0["RI_parabens_mean"] == ""
          and s0["RI_parabens_variation"] == "20"
          and s0["RI_parabens_n_analyses"] == "4")
    check("S63 : NOUVELLE colonne RI_by_method — chaque famille "
          "listée (repli code_methode_courte en unitaire)",
          s0["RI_by_method"] == "5-100%B/22min: 872 (var 4, n=3) ; "
          "2-100%B/20min: 890 (var 0, n=1)")
    check("S63 : RT_by_method INCHANGÉ par le correctif RI "
          "(famille majoritaire + liste par famille)",
          s0["RT_by_method"] == "5-100%B/22min: 10.05 "
          "(var 0.10, n=3) ; 2-100%B/20min: 13.20 "
          "(var 0.00, n=1)")
    s1 = B.ecrire_synthese(lignes[:3])[0]
    check("S63 : UNE seule famille -> RI moyen AFFICHÉ et "
          "RI_by_method vide (pas de bruit)",
          s1["RI_parabens_mean"] == "872"
          and s1["RI_by_method"] == "")
    s2 = B.ecrire_synthese(
        [ligne("10.00", "870", mA, "f1", "a.d"),
         ligne("10.10", "874", mA40, "f2", "b.d")])[0]
    check("S63 : ligne HÉRITÉE sans température + ligne avec -> "
          "UNE SEULE famille (règle de fusion) et RI moyen "
          "affiché",
          s2["RI_parabens_mean"] == "872"
          and s2["RI_by_method"] == "")
    s3 = B.ecrire_synthese(
        [ligne("10.00", "870", mA40, "f1", "a.d"),
         ligne("10.10", "874", mA45, "f2", "b.d")])[0]
    check("S63 : deux TEMPÉRATURES différentes -> DEUX familles "
          "-> RI vidé + RI_by_method liste les 2",
          s3["RI_parabens_mean"] == ""
          and s3["RI_by_method"] == "5-100%B/22min: 870 "
          "(var 0, n=1) ; 5-100%B/22min: 874 (var 0, n=1)")
    s4 = B.ecrire_synthese(
        [ligne("10.00", "870", "", "f1", "a.d"),
         ligne("10.10", "874", "", "f2", "b.d")])[0]
    check("S63 : méthode INCONNUE (texte vide) ne bloque PAS le "
          "RI moyen",
          s4["RI_parabens_mean"] == "872"
          and s4["RI_by_method"] == "")


# ==================================================================
# S64 — 57e correctif : en mode UV, un adduit ne peut PLUS être
#      retenu sur un pic lointain porté par une impureté UV
#      co-éluante (régression du bug réel 260123 : faux
#      [M+HCOO]- à ~16 min des analyses NEG 29007/29016/29018/
#      29021/29025/29035/29038) — les adduits sont
#      OBLIGATOIREMENT co-élus avec l'ion principal (± 0.1 min)
# ==================================================================
def sc_adduits_coelution_uv():
    titre("S64 — leurre UV à 16 min : adduit rejeté, co-élution "
          "obligatoire (57e)")
    d = scenario("adduits_coelution_uv")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0),
                          (MZ_HCOO, 16.0, 9000.0)],
                      calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0, 60.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    g_uv = grille(0.0, 20.0, 0.05, MU_UV)
    traces = {lam: [(t, gauss(t, MU_UV, 0.15, h)
                     + 0.5 * gauss(t, 16.0, 0.15, h)) for t in g_uv]
              for lam, h in {254: 0.9, 280: 1.0, 320: 0.7}.items()}
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0], traces)
    ecrire_master(B.MASTER_CSV, [ligne_master(
        adduits="[M-H]-;[M+HCOO]-")])
    con, err, journal = lancer(B, d)
    verifier_communs("S64", con, err, journal, n_std=1)
    check("S64 : journal « [M+HCOO]- NOT RETAINED » (le faux pic "
          "à 16.0 min, porté par une impureté UV, est rejeté — "
          "l'adduit est OBLIGATOIREMENT co-élus avec le [M-H]-)",
          '[M+HCOO]- NOT RETAINED' in journal
          and 'co-eluting' in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S64 : master 1 seule ligne ([M-H]- ; PAS de ligne "
          "[M+HCOO]- à ~16 min)", len(rows) == 1)
    if rows:
        check("S64 : [M-H]- RT = 10.06 (UV du standard, ré-ancré avec l'offset mesuré)",
              rows[0]['RT_min'] == "10.06"
              and abs(float(rows[0]['measured_mz'])
                      - 609.1461) < 0.001)
        check("S64 : PAS de ligne master au-delà de 11 min (la "
              "valeur hors gamme de RT de l'ion principal est "
              "oubliée)",
              all(float(r['RT_min']) < 11.0 for r in rows))
    check("S64 : ligne RUN « — 1 standard(s) » (pas 2)",
          re.search(r"RUN 1/1 : .+ — 1 standard\(s\)$", con,
                    re.MULTILINE) is not None)
    txt = open(B.MGF_SORTIE, encoding="utf-8").read()
    check("S64 : MGF sans bloc [M+HCOO]- (aucun MS2 du faux pic)",
          "ION=[M+HCOO]-" not in txt)


def sc_offset_uv_mesure():
    titre("S65 — offset UV->MS MESURÉ une fois par dossier "
          "(58e : pic UV majeur <-> XIC majeur)")
    d = scenario("offset_uv_mesure")
    configurer(B, d)
    ecrire_parabens_ri(d)
    fic1 = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    scans = scans_ms1(grille(0.05, 20.0, 0.1, MU_MS),
                      [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0, 60.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic1), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic1)[0],
                 traces_uv_std())
    MU2 = 12.0 + 3.5 / 60.0
    fic2 = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28995.mzXML"
    scans2 = scans_ms1(grille(0.05, 20.0, 0.1, MU2),
                       [(MZ_MH, MU2, 5000.0)], calibrant=CAL_PICS)
    ecrire_mzxml(os.path.join(d, fic2), scans2)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic2)[0],
                 traces_uv_std(mu_uv=12.0 - 6.0 / 60.0))
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-")])
    con, err, journal = lancer(B, d)
    verifier_communs("S65", con, err, journal, n_std=1, n_fichiers=2)
    check("S65 : journal « UV->MS offset measured on ... 9.5 s "
          "(major UV peak <-> major XIC) »",
          "UV->MS offset measured on" in journal
          and "9.5 s (major UV peak <-> major XIC)" in journal)
    check("S65 : fichier-calibration RÉ-ANCRÉ "
          "« RE-ANCHORED with the measured offset (6.0 s -> 9.5 s) »",
          "RE-ANCHORED with the measured offset" in journal
          and "(6.0 s -> 9.5 s)" in journal)
    check("S65 : fichier 2 lu AVEC l'offset mesuré "
          "(bannière « chromatogrammes UV : 3 trace(s), offset 9.5 s »)",
          "chromatogrammes UV : 3 trace(s), offset 9.5 s" in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S65 : master 2 lignes (le même composé mesuré sur ses "
          "2 analyses)", len(rows) == 2)
    if len(rows) == 2:
        rts = sorted(r["RT_min"] for r in rows)
        check("S65 : fichier 1 ré-ancré RT = 10.06 ; fichier 2 "
              "offset appliqué dès la lecture RT = 12.06",
              rts == ["10.06", "12.06"])
        ris = sorted(r["RI"] for r in rows)
        check("S65 : RI recalculés sur les RT alignés "
              "(869 interpolé ; 935 extrapolé après 11 min)",
              ris == ["869", "935"])
    d2 = scenario("offset_uv_hors_garde")
    configurer(B, d2)
    ecrire_parabens_ri(d2)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    scans = scans_ms1(grille(0.05, 20.0, 0.1, MU_MS),
                      [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d2, fic), scans)
    g_uv = grille(0.0, 20.0, 0.05, MU_UV)
    traces = {lam: [(t, gauss(t, MU_UV, 0.15, h)
                     + 3.0 * gauss(t, 5.0, 0.15, h)) for t in g_uv]
              for lam, h in {254: 0.9, 280: 1.0, 320: 0.7}.items()}
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0], traces)
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-")])
    con2, err2, journal2 = lancer(B, d2)
    verifier_communs("S65b", con2, err2, journal2, n_std=1)
    check("S65b : delta hors garde (> 30 s : le pic UV MAJEUR est "
          "l'impurété à 5 min, pas le standard) -> mesure "
          "ÉCARTÉE, repli 6,0 s",
          "UV->MS offset NOT measurable in folder" in journal2
          and "default 6.0 s kept" in journal2)
    check("S65b : PAS d'offset mesuré, PAS de ré-ancrage",
          "UV->MS offset measured" not in journal2
          and "RE-ANCHORED" not in journal2)
    rows2 = lire_master(B.MASTER_CSV)
    check("S65b : repli 6,0 s -> RT du standard = 10.00 (PAS "
          "ré-ancré)", len(rows2) == 1
          and rows2[0]['RT_min'] == "10.00")


def sc_offset_marqueurs_ignores():
    titre("S66 \u2014 marqueurs offset_on/offset_off SUPPRIM\u00c9S "
          "(59e : l'export UV est TOUJOURS brut)")
    d = scenario("offset_marqueurs")
    configurer(B, d)
    ecrire_parabens_ri(d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    scans = scans_ms1(grille(0.05, 20.0, 0.1, MU_MS),
                      [(MZ_MH, MU_MS, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0, 60.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM,
                 os.path.splitext(fic)[0] + "_offset_on", traces_uv_std())
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-")])
    con, err, journal = lancer(B, d)
    verifier_communs("S66", con, err, journal, n_std=1)
    check("S66 : marqueur offset_on IGNOR\u00c9 \u2014 offset par "
          "d\u00e9faut 6,0 s \u00e0 la lecture (l'export UV est "
          "TOUJOURS brut, m\u00eame si un offset a \u00e9t\u00e9 "
          "appliqu\u00e9 dans DataAnalysis)",
          "chromatogrammes UV : 3 trace(s), offset 6.0 s" in journal)
    check("S66 : la mesure 58e s'applique AUSSI aux fichiers marqu\u00e9s "
          "(9,5 s mesur\u00e9s + r\u00e9-ancrage)",
          "UV->MS offset measured on" in journal
          and "9.5 s (major UV peak <-> major XIC)" in journal
          and "RE-ANCHORED with the measured offset" in journal)
    check("S66 : PLUS de message \u00ab mixed offset markers \u00bb "
          "(m\u00e9canisme supprim\u00e9)",
          "mixed offset markers" not in journal
          and "mixed offset markers" not in con)
    rows = lire_master(B.MASTER_CSV)
    check("S66 : RT align\u00e9 sur le XIC (10.06) comme tout fichier "
          "UV non marqu\u00e9", len(rows) == 1
          and rows[0]['RT_min'] == "10.06")


# ==================================================================
# S67 — 60e : colonne acquisition_date AMENDABLE du registre —
#      la date du mzXML/des fichiers d'une vieille série
#      reconvertie est la date de CONVERSION ; la date VRAIE
#      s'amende à la main et PRIME sur tout le run
# ==================================================================
def sc_registre_date_amende():
    titre("S67 — registre : acquisition_date amendée à la main "
          "(60e) -> master + report datés de la vraie injection")
    with tempfile.TemporaryDirectory() as td:
        _mc = B.METHODS_CSV
        B.METHODS_CSV = os.path.join(td, "methods.csv")
        try:
            with open(B.METHODS_CSV, "w", encoding="utf-8") as f:
                f.write("data_folder;method_folder;"
                        "chromatographic_method;method_code;column;"
                        "flow;gradient;Oven temperature (°C);"
                        "solvents\n")
                f.write("Z:/Datas/171213;21811.m;;M1;;0.5;;45;"
                        "Water / ACN\n")
            a1 = B.enregistrer_methode(
                "Z:/Datas/171213", "flow 0.5 mL/min", "ok",
                "21811.m", "45 °C", "", "0.5 mL/min", "", "")
            lignes1 = open(
                B.METHODS_CSV,
                encoding="utf-8").read().splitlines()
            date_vide = B.date_registre_dossier("Z:/Datas/171213")
            with open(B.METHODS_CSV, "w", encoding="utf-8") as f:
                f.write(lignes1[0] + "\n")
                f.write(lignes1[1] + "2017-12-13\n")
                f.write("Z:/Datas/171213;22486.m;;M2;;0.5;;45;"
                        "Water / ACN\n")
            date_amende = B.date_registre_dossier(
                "Z:/Datas/171213")
            a2 = B.enregistrer_methode(
                "Z:/Datas/171213", "flow 0.5 mL/min", "ok",
                "21811.m", "45 °C", "", "0.5 mL/min", "", "")
            lignes2 = open(
                B.METHODS_CSV,
                encoding="utf-8").read().splitlines()
            date_conservee = B.date_registre_dossier(
                "Z:/Datas/171213")
            date_inconnue = B.date_registre_dossier(
                "Z:/Datas/inexistant")
        finally:
            B.METHODS_CSV = _mc
    check("S67 : registre 9 colonnes (celui du run réel de "
          "Stéphane) MIGRÉ en 10 : entête + acquisition_date, "
          "ligne existante conservée avec la date VIDE, aucune "
          "alerte (enrichissement en place)",
          lignes1[0].endswith(";solvents;acquisition_date")
          and len(lignes1) == 2
          and lignes1[1].endswith(";Water / ACN;")
          and a1 == [])
    check("S67 : date_registre_dossier : VIDE quand la colonne "
          "n'est pas amendée (comportement inchangé) et VIDE "
          "pour un dossier absent du registre",
          date_vide == "" and date_inconnue == "")
    check("S67 : date_registre_dossier : la date AMENDÉE est "
          "lue (dernière ligne du dossier avec valeur non vide) "
          "et SURVIT à un re-run (le script ne l'écrase JAMAIS)",
          date_amende == "2017-12-13"
          and date_conservee == "2017-12-13"
          and lignes2[1].endswith(";Water / ACN;2017-12-13")
          and a2 == [] and len(lignes2) == 3)
    d = scenario("registre_date_amende")
    configurer(B, d)
    ecrire_methode_hystar(d)
    fic = ("153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994"
           ".mzXML")
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)],
                     calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans,
                 date="2026-10-24T10:15:32Z")
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    con, err, journal = lancer(B, d)
    verifier_communs("S67", con, err, journal, n_std=1)
    mc = open(B.METHODS_CSV,
              encoding="utf-8").read().splitlines()
    check("S67 : e2e run 1 : registre 1 ligne avec la colonne "
          "acquisition_date VIDE (jamais remplie "
          "automatiquement)",
          len(mc) == 2 and mc[1].endswith(";Water / ACN;"))
    rows = lire_master(B.MASTER_CSV)
    check("S67 : e2e run 1 : master daté du startTimeStamp du "
          "mzXML (repli inchangé)",
          len(rows) == 1
          and rows[0].get("acquisition_date") == "2026-10-24")
    lignes = open(B.METHODS_CSV,
                  encoding="utf-8").read().splitlines()
    with open(B.METHODS_CSV, "w", encoding="utf-8") as f:
        f.write(lignes[0] + "\n")
        f.write(lignes[1] + "2017-12-13\n")
    con2, err2, journal2 = lancer(B, d)
    verifier_communs("S67", con2, err2, journal2, n_std=1)
    check("S67 : e2e run 2 (date amendée 2017-12-13) : console "
          "« acquisition date: 2017-12-13 (registry) »",
          "acquisition date: 2017-12-13 (registry)" in con2)
    rows2 = lire_master(B.MASTER_CSV)
    check("S67 : e2e run 2 : master daté de la date AMENDÉE "
          "(elle prime sur le startTimeStamp du mzXML)",
          len(rows2) == 1
          and rows2[0].get("acquisition_date") == "2017-12-13")
    rep = open(B.RAPPORT_MD, encoding="utf-8").read()
    check("S67 : e2e run 2 : report « - Acquisition date(s): "
          "13-12-2017 » (format jour-mois-année)",
          "- Acquisition date(s): 13-12-2017" in rep)
    mc2 = open(B.METHODS_CSV,
               encoding="utf-8").read().splitlines()
    con3, err3, journal3 = lancer(B, d)
    mc3 = open(B.METHODS_CSV,
               encoding="utf-8").read().splitlines()
    check("S67 : e2e run 3 : re-run IDEMPOTENT — la date "
          "amendée conservée, le registre inchangé octet pour "
          "octet",
          mc2 == mc3 and mc3[1].endswith(
              ";Water / ACN;2017-12-13"))


def sc_pic_systeme():
    titre("S68 — pics SYSTÈME UV (front / ré-équilibration) "
          "ignorés : ancre ré-élue ou lecture MS complète (61e)")
    m2 = ("flow 0.300 mL/min ; gradient 0.000 min 2.0 %B, "
          "2.000 min 2.0 %B, 14.000 min 100.0 %B, 17.000 min "
          "100.0 %B, 17.010 min 2.0 %B, 20.000 min 2.0 %B ; "
          "column Acquity")
    m1 = ("flow 0.500 mL/min ; gradient 0.000 min 5.0 %B, "
          "2.000 min 5.0 %B, 15.000 min 60.0 %B, 17.000 min "
          "60.0 %B, 17.100 min 100.0 %B, 19.000 min 100.0 %B, "
          "19.010 min 5.0 %B, 22.000 min 5.0 %B")
    check("S68 : unitaire zone_reequilibrage M2 -> (17.01, 20.0), "
          "M1 -> (19.01, 22.0)",
          B.zone_reequilibrage(m2) == (17.01, 20.0)
          and B.zone_reequilibrage(m1) == (19.01, 22.0))
    check("S68 : unitaire zone_reequilibrage : méthode VIDE / sans "
          "gradient / sans retour au %B initial -> None",
          B.zone_reequilibrage("") is None
          and B.zone_reequilibrage("flow 0.3 ; column X") is None
          and B.zone_reequilibrage(
              "gradient 0.000 min 2.0 %B, 14.000 min 100.0 %B")
          is None)
    check("S68 : unitaire pic_uv_systeme : front < 2,5 / dans la "
          "zone de ré-équilibration causés, pic genuin -> None",
          B.pic_uv_systeme(1.1, None) is not None
          and B.pic_uv_systeme(19.1, (17.01, 20.0)) is not None
          and B.pic_uv_systeme(10.0, (17.01, 20.0)) is None
          and B.pic_uv_systeme(20.5, (17.01, 20.0)) is None)
    # --- e2e WASH : UV = pic de ré-équilibration SEUL, MS à 2,1 min ---
    d = scenario("pic_systeme_wash")
    configurer(B, d)
    ecrire_methode_hystar(d, contenu=(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<HyStarMethod>\n"
        " <Pump>\n"
        '  <FlowRate Value="0.300"/>\n'
        "  <ColumnConfiguration>\n"
        "   <ColumnName>Acquity UPLC BEH C18 150 x 2.1 mm"
        " 1.7 um</ColumnName>\n"
        "  </ColumnConfiguration>\n"
        "  <GradientTable>\n"
        '   <Row Time="0.0" PctB="2.0"/>\n'
        '   <Row Time="2.0" PctB="2.0"/>\n'
        '   <Row Time="14.0" PctB="100.0"/>\n'
        '   <Row Time="17.0" PctB="100.0"/>\n'
        '   <Row Time="17.01" PctB="2.0"/>\n'
        '   <Row Time="20.0" PctB="2.0"/>\n'
        "  </GradientTable>\n"
        " </Pump>\n"
        "</HyStarMethod>\n"))
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    mu = 2.1
    g = grille(0.05, 20.0, 0.05, mu)
    scans = scans_ms1(g, [(MZ_MH, mu, 5000.0),
                          (MZ_HCOO, mu, 3500.0)],
                     calibrant=CAL_PICS)
    scans += scans_ms2(mu, "%.6f" % MZ_MH,
                       (10.0, 20.0, 40.0, 60.0), num0=len(scans))
    scans += scans_ms2(mu, "%.6f" % MZ_HCOO,
                       (10.0, 20.0, 40.0, 60.0), num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    d_d = os.path.join(d, os.path.splitext(fic)[0] + ".d")
    os.makedirs(d_d)
    _u2_bandes(os.path.join(
        d_d, os.path.splitext(fic)[0] + ".u2"),
        n_scans=2400, solv_t=19.0, std_h=0.0)
    con, err, journal = lancer(B, d)
    verifier_communs("S68", con, err, journal, n_std=1)
    check("S68 : wash : journal « SYSTEM PEAK (gradient "
          "re-equilibration (17.01-20.00 min)) » + COMPLETE MS "
          "reading",
          "= SYSTEM PEAK (gradient re-equilibration (17.01-20.00"
          " min), UV-only artifact: no compound elutes there)"
          " -> ignored" in journal
          and "NO genuine UV peak -> COMPLETE MS reading" in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S68 : wash : master 2 lignes RT = 2.10 source MS (le "
          "composé non retenu mesuré sur le XIC, le wash ignoré)",
          len(rows) == 2
          and all(r.get("RT_min") == "2.10"
                  and r.get("RT_source") == "MS" for r in rows))
    check("S68 : wash : lignes NOTÉES system peak + UV purity not "
          "computable, λmax et pureté VIDES (rien de mesuré en UV)",
          rows
          and all("system peak" in (r.get("notes") or "")
                  and "UV purity not computable" in
                  (r.get("notes") or "")
                  and not (r.get("uv_lambda_max") or "").strip()
                  and not (r.get("uv_purity_pct") or "").strip()
                  for r in rows))
    check("S68 : wash : PAS de spectre UV du cube, PAS de mesure "
          "d'offset sur le pic système",
          "UV spectrum from the .u2 DAD cube" not in journal
          and "UV->MS offset measured" not in journal
          and "RE-ANCHORED" not in journal)
    # --- e2e FRONT : UV = front de solvant SEUL, MS à 9,5 min ---
    d2 = scenario("pic_systeme_front")
    configurer(B, d2)
    mu2 = 9.5
    g2 = grille(0.05, 20.0, 0.05, mu2)
    scans2 = scans_ms1(g2, [(MZ_MH, mu2, 5000.0),
                            (MZ_HCOO, mu2, 3500.0)],
                       calibrant=CAL_PICS)
    scans2 += scans_ms2(mu2, "%.6f" % MZ_H,
                        (10.0, 20.0, 40.0), num0=len(scans2))
    ecrire_mzxml(os.path.join(d2, fic), scans2)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    d_d2 = os.path.join(d2, os.path.splitext(fic)[0] + ".d")
    os.makedirs(d_d2)
    _u2_bandes(os.path.join(
        d_d2, os.path.splitext(fic)[0] + ".u2"), std_h=0.0)
    con2, err2, journal2 = lancer(B, d2)
    verifier_communs("S68", con2, err2, journal2, n_std=1)
    rows2 = lire_master(B.MASTER_CSV)
    check("S68 : front : RT = 9.50 source MS + note system peak "
          "(l'ancre UV était le front, pas le composé)",
          len(rows2) == 2
          and all(r.get("RT_min") == "9.50"
                  and r.get("RT_source") == "MS"
                  and "system peak" in (r.get("notes") or "")
                  for r in rows2))


def sc_calibration_emprunt():
    titre("S69 — calibration MS manquante/défectueuse : emprunt "
          "même dossier+même mode, sinon autre dossier (62e) ; "
          "composé JAMAIS cherché dans la zone calibrant")
    refs_neg = B.generer_masses_reference()["NEG"]
    shift = 20e-6
    mz_std = MZ_MH * (1.0 + shift)

    p3 = [(m * (1.0 + shift), 1000.0) for m in refs_neg[:3]]
    check("S69 : unitaire etat_zone_calibrant : 3 clusters -> "
          "(3, None) : zone MANQUANTE",
          B.etat_zone_calibrant(p3, refs_neg) == (3, None))
    p8 = [(m, 1000.0) for m in refs_neg[:8]]
    n8, aj8 = B.etat_zone_calibrant(p8, refs_neg)
    check("S69 : unitaire etat_zone_calibrant : 8 clusters sains -> "
          "(8, ajust non None)",
          n8 == 8 and aj8 is not None)
    p_def = ([(m, 1000.0) for m in refs_neg[:4]]
             + [(m * (1.0 + 40e-6), 1000.0) for m in refs_neg[4:6]])
    n_def, aj_def = B.etat_zone_calibrant(p_def, refs_neg)
    check("S69 : unitaire etat_zone_calibrant : 6 paires dont 2 à "
          "+40 ppm -> MAD rejette tout -> (6, None) : DÉFECTUEUSE",
          n_def == 6 and aj_def is None)

    bank = dict(B._CALIBRATIONS_RUN)
    empr = list(B._EMPRUNTS_CALIBRATION_RUN)
    B._CALIBRATIONS_RUN.clear()
    B._EMPRUNTS_CALIBRATION_RUN.clear()
    try:
        r1 = B.gerer_calibration_run((2.0, 0.5), p8, refs_neg,
                                     "NEG", dossier="/d1",
                                     fichier="a.mzXML")
        check("S69 : unitaire gerer : correction appliquée -> "
              "modèle retourné ET mémorisé (dossier, mode)",
              r1 == (2.0, 0.5)
              and B._CALIBRATIONS_RUN.get(("/d1", "NEG"))
              == (2.0, 0.5, "a.mzXML"))
        r2 = B.gerer_calibration_run(None, p8, refs_neg, "NEG",
                                     dossier="/d2",
                                     fichier="a.mzXML")
        check("S69 : unitaire gerer : zone SAINE (decider None mais "
              "fittable) -> modèle (0, 0) mémorisé, PAS de correction",
              r2 is None
              and B._CALIBRATIONS_RUN.get(("/d2", "NEG"))
              == (0.0, 0.0, "a.mzXML"))
        B._CALIBRATIONS_RUN[("/d3", "POS")] = (9.9, 0.0, "pos.mzXML")
        r3 = B.gerer_calibration_run(
            None, [(m * (1.0 + shift), 1000.0)
                    for m in refs_neg[:3]], refs_neg, "NEG",
            dossier="/d1", fichier="b.mzXML")
        check("S69 : unitaire gerer : zone MANQUANTE -> calibration "
              "EMPRUNTÉE du même dossier, même mode (le POS d'un "
              "AUTRE dossier n'est JAMAIS pris)",
              r3 == (2.0, 0.5)
              and len(B._EMPRUNTS_CALIBRATION_RUN) == 1
              and B._EMPRUNTS_CALIBRATION_RUN[0][2]
              == 'same folder, same mode'
              and B._EMPRUNTS_CALIBRATION_RUN[0][3] == 'a.mzXML'
              and B._EMPRUNTS_CALIBRATION_RUN[0][4] is True)
        r4 = B.gerer_calibration_run(
            None, [(m * (1.0 + shift), 1000.0)
                    for m in refs_neg[:3]], refs_neg, "NEG",
            dossier="/d2", fichier="c.mzXML")
        check("S69 : unitaire gerer : emprunt d'un modèle (0, 0) "
              "(fichier source déjà calibré) -> AUCUNE correction "
              "mais l'emprunt est compté",
              r4 is None
              and len(B._EMPRUNTS_CALIBRATION_RUN) == 2
              and B._EMPRUNTS_CALIBRATION_RUN[1][4] is False)
        r5 = B.gerer_calibration_run(
            None, [(m * (1.0 + shift), 1000.0)
                    for m in refs_neg[:3]], refs_neg, "NEG",
            dossier="/d9", fichier="d.mzXML")
        check("S69 : unitaire gerer : RIEN dans le dossier -> "
              "dernier recours AUTRE DOSSIER même mode",
              r5 == (2.0, 0.5)
              and B._EMPRUNTS_CALIBRATION_RUN[2][2]
              == 'another folder, same mode')
        B._CALIBRATIONS_RUN.clear()
        r6 = B.gerer_calibration_run(
            None, [(m * (1.0 + shift), 1000.0)
                    for m in refs_neg[:3]], refs_neg, "NEG",
            dossier="/dz", fichier="e.mzXML")
        check("S69 : unitaire gerer : banque VIDE -> m/z laissés non "
              "corrigés (« NO calibration to borrow yet this run »)",
              r6 is None
              and len(B._EMPRUNTS_CALIBRATION_RUN) == 3)
        B._CALIBRATIONS_RUN.clear()
        B._CALIBRATIONS_RUN[("/dx", "POS")] = (9.9, 0.0, "p.mzXML")
        r7 = B.gerer_calibration_run(
            None, [(m * (1.0 + shift), 1000.0)
                    for m in refs_neg[:3]], refs_neg, "NEG",
            dossier="/dx", fichier="f.mzXML")
        check("S69 : unitaire gerer : un fichier POS n'est JAMAIS "
              "emprunté pour un NEG (mode différent)",
              r7 is None
              and len(B._EMPRUNTS_CALIBRATION_RUN) == 3)
    finally:
        B._CALIBRATIONS_RUN.clear()
        B._CALIBRATIONS_RUN.update(bank)
        del B._EMPRUNTS_CALIBRATION_RUN[:]
        B._EMPRUNTS_CALIBRATION_RUN.extend(empr)

    rt_old = B.RT_MIN_XIC
    B.RT_MIN_XIC = 0.05
    try:
        scs = []
        for i, t in enumerate([0.10, 0.15, 0.20, 0.25,
                               0.30, 0.35, 0.40, 0.45], 1):
            h = 500.0 * gauss(t, 0.20, 0.06) \
                + 500.0 * gauss(t, 0.40, 0.06)
            scs.append({"num": i, "ms_level": 1,
                        "polarity": "NEG",
                        "rt_min": t,
                        "peaks": [(MZ_MH, h)] if h > 1.0 else []})
        cible = {"cle": "PS1", "feature_id": "F1", "name": "ps",
                 "inchikey": "", "smiles": "", "cas": "153-18-4",
                 "adduct": "[M-H]-", "polarity": "NEG",
                 "masse_m": 609.1811, "mz_theo": MZ_MH, "row": {}}
        resultats, n_ms2, pics_cal = B.analyser_scans(scs, [cible])
        xic = resultats["PS1"]["xic"]
        check("S69 : PS : un pic du composé DANS la zone calibrant "
              "(0,20 min) n'est JAMAIS cherché (XIC vide), le pic "
              "à 0,40 min l'est (RT_MIN_XIC monkeypatché à 0,05)",
              all(abs(x[0] - 0.20) > 0.05 for x in xic)
              and any(abs(x[0] - 0.40) < 0.05 for x in xic))
    finally:
        B.RT_MIN_XIC = rt_old

    def fixtures(d, fic, calibrant, mz_cible):
        g = grille(0.05, 20.0, 0.1, MU_MS)
        scans = scans_ms1(g, [(mz_cible, MU_MS, 5000.0)],
                          calibrant=calibrant)
        scans += scans_ms2(MU_MS, "%.6f" % mz_cible,
                           (10.0, 20.0, 40.0), num0=len(scans))
        ecrire_mzxml(os.path.join(d, fic), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                     traces_uv_std())

    d = scenario("calibration_emprunt")
    configurer(B, d)
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-")])
    fixtures(d, "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML",
             [(m * (1.0 + shift), 1000.0) for m in refs_neg[:8]],
             mz_std)
    fixtures(d, "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_2_28995.mzXML",
             [(m * (1.0 + shift), 1000.0) for m in refs_neg[:3]],
             mz_std)
    con, err, journal = lancer(B, d)
    verifier_communs("S69", con, err, journal, n_std=1, n_fichiers=2)
    check("S69 : fichier A calibrant sain-décalé -> AUTO "
          "RECALIBRATION (modèle mémorisé pour le dossier)",
          "AUTO RECALIBRATION [NEG]" in journal)
    check("S69 : fichier B zone calibrant MANQUANTE -> "
          "« calibration BORROWED from ...28994.mzXML (same folder, "
          "same mode) » + « m/z corrected with its model »",
          ("calibration BORROWED from 153-18-4_10ugmL_Eau-MeOH_NEG_"
           "10uL_SEQ01_1_28994.mzXML (same folder, same mode)")
          in journal
          and "m/z corrected with its model" in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S69 : les 2 lignes mesurées avec la calibration "
          "empruntée : erreur ppm < 2 (sans emprunt le standard "
          "décalé de +20 ppm n'était PAS détectable)",
          len(rows) == 2
          and all(abs(float(r['error_ppm'])) < 2.0 for r in rows))
    check("S69 : RT identique sur les 2 analyses (ancre UV genuin)",
          len(rows) == 2
          and all(r.get("RT_min") == rows[0].get("RT_min")
                  and r.get("RT_source") == rows[0].get("RT_source")
                  for r in rows))
    rep = ""
    if os.path.exists(B.RAPPORT_MD):
        with open(B.RAPPORT_MD, "r", encoding="utf-8") as f:
            rep = f.read()
    check("S69 : report « Calibration borrowed ... 1 file(s) ... "
          "(1 with m/z correction applied) »",
          "Calibration borrowed (calibrant zone missing or "
          "defective): 1 file(s) borrowed the calibration of "
          "another file (1 with m/z correction applied)" in rep)




# ==================================================================
# S71 — ms2_absent : commentaire MS2 ABSENT (64e, cas phloridzine)
# ==================================================================
def sc_ms2_absent_commentaire():
    titre("S71 — MS2 ABSENT : commentaire console + note master "
          "(64e, cas phloridzine : bon MS1, aucun MS2)")
    d = scenario("ms2_absent")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)],
                      calibrant=CAL_PICS)
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    con, err, journal = lancer(B, d)
    verifier_communs("S71", con, err, journal, n_std=1)
    check("S71 : journal « NO MS2 spectrum ... -> MS1-only bank "
          "entry » (64e)",
          'NO MS2 spectrum' in journal
          and 'MS1-only bank entry' in journal)
    check("S71 : console française « MS2 ABSENT »",
          'MS2 ABSENT' in con)
    rows = lire_master(B.MASTER_CSV)
    check("S71 : master 1 ligne mesurée, qualité C (sans MS2)",
          len(rows) == 1 and rows[0].get("quality") == "C"
          and rows[0].get("ms2_fragment_count") == "0")
    if rows:
        check("S71 : note master « MS2 absent ... MS1-only entry »",
              "MS2 absent" in (rows[0].get("notes") or ""))




# ==================================================================
# S72 — ions chimériques MS2 (65e) : m/z > précurseur retirés
# ==================================================================
def sc_ms2_chimeriques():
    titre("S72 — ions CHIMÉRIQUES MS2 (au-dessus du précurseur) "
          "retirés du MGF et des top_frags (65e, cas SalAc 17056)")
    pics_vrais = [(271.0245, 500.0), (255.0299, 450.0),
                  (301.0354, 400.0)]
    pics_chim = [(700.2890, 900.0), (750.3001, 850.0)]
    som = B.sommer_spectres([pics_vrais + pics_chim],
                            precursor_mz=MZ_MH)
    check("S72 : sommer_spectres AVEC précurseur retire les "
          "chimériques (700.29/750.30 absents)",
          [m for m, _ in som] == [255.03, 271.02, 301.04])
    som_sans = B.sommer_spectres([pics_vrais + pics_chim])
    check("S72 : sommer_spectres SANS précurseur inchangé "
          "(comptage brut conservé)",
          len(som_sans) == 5)
    top = B.top_fragments_precis([pics_vrais + pics_chim],
                                  precursor_mz=MZ_MH)
    check("S72 : top_fragments_precis filtre AUSSI les chimériques",
          all(mz < MZ_MH for mz, _it, _pct in top)
          and len(top) == 3)
    d = scenario("ms2_chimeriques")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)],
                      calibrant=CAL_PICS)
    for k, ce in enumerate((20.0, 40.0), 1):
        scans.append({"num": len(scans) + k, "ms_level": 2,
                      "polarity": "-", "rt_min": MU_MS, "ce": ce,
                      "precursor": "%.6f" % MZ_MH,
                      "peaks": pics_vrais + pics_chim})
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    con, err, journal = lancer(B, d)
    verifier_communs("S72", con, err, journal, n_std=1)
    check("S72 : journal « MGF chimeric ions ... ABOVE the "
          "precursor ... removed » (65e)",
          'MGF chimeric ions' in journal
          and 'ABOVE the precursor' in journal)
    check("S72 : console française « ion(s) MS2 CHIMÉRIQUES »",
          'CHIMÉRIQUES' in con)
    txt = open(B.MGF_SORTIE, encoding="utf-8").read()
    check("S72 : MGF SANS les chimériques (700.2/750.3 absents, "
          "vrais fragments présents)",
          '700.2' not in txt and '750.3' not in txt
          and '271.02' in txt and '301.04' in txt)
    check("S72 : composite SANS chimériques",
          txt.count('composite') >= 1 and '750.3' not in txt)
    rows = lire_master(B.MASTER_CSV)
    check("S72 : top_frags master sans chimériques, avec vrais "
          "fragments (271.0245)",
          len(rows) == 1 and '700.' not in (rows[0].get(
              "ms2_top_fragments") or "")
          and '271.0245' in (rows[0].get("ms2_top_fragments") or ""))




# ==================================================================
# S73 — seuil UV sur la zone UTILE (66e) : front écrasant
# ==================================================================
def sc_seuil_uv_zone_utile():
    titre("S73 — front UV écrasant : seuil de détection calculé "
          "sur la ZONE UTILE (66e, cas 83048-35-5 GC7 29028)")
    g_u = grille(0.0, 20.0, 0.05, 10.0)
    tr_unit = {280: [(t, gauss(t, 1.4, 0.12, 40.0)
                      + gauss(t, 10.0, 0.15, 1.0))
                     for t in g_u]}
    pics_u = B.pics_uv_chrom(tr_unit, offset_sec=0)
    check("S73 : unitaire — le pic composé (h 1,0) est détecté "
          " malgré un front 40× plus intense",
          any(abs(t - 10.0) < 0.06 for t, _ in pics_u))
    check("S73 : unitaire — le front reste détecté (retiré plus "
          " tard par pic_uv_systeme)",
          any(t < 2.5 for t, _ in pics_u))
    d = scenario("uv_front_ecrasant")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0)],
                      calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (20.0, 40.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    hauteurs = {280: (40.0, 1.0), 254: (30.0, 0.8),
                320: (35.0, 0.6)}
    traces = {lam: [(t, gauss(t, 1.4, 0.12, h_front)
                    + gauss(t, 10.0, 0.15, h_std)) for t in g_u]
              for lam, (h_front, h_std) in hauteurs.items()}
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces)
    con, err, journal = lancer(B, d)
    verifier_communs("S73", con, err, journal, n_std=1)
    check("S73 : journal « peak(s) saved by the USEFUL-zone "
          "threshold » (66e)",
          'saved by the USEFUL-zone threshold' in journal)
    check("S73 : console française « seuil UV calculé sur la "
          "zone UTILE »",
          'seuil UV calculé sur la zone UTILE' in con)
    check("S73 : AUCUNE relecture complète (la fenêtre du pic "
          "sauvé a suffi)",
          'COMPLETE MS re-reading' not in journal)
    check("S73 : ancre UV ré-élue sur le pic du standard",
          'genuine UV peak retained as the anchor' in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S73 : master RT 10.10 (ancre UV du standard) source "
          "UV, RT_ms 10.06 (le composé écrasé par le front est "
          "mesuré sur SON pic)",
          len(rows) == 1 and rows[0].get("RT_min") == "10.10"
          and rows[0].get("RT_source") == "UV"
          and rows[0].get("RT_ms_min") == "10.06")



# ==================================================================
# S74 — calibrant en MAUVAIS MODE (67e, cas 17650-84-9 29036 NEG)
# ==================================================================
def sc_calibration_mauvais_mode():
    titre("S74 — calibrant en MAUVAIS MODE (POS sur NEG, 67e) : "
          "zone propre REJETÉE -> calibration EMPRUNTÉE même "
          "dossier même mode (cas 17650-84-9 29036)")
    refs = B.generer_masses_reference()
    refs_neg = refs["NEG"]
    refs_pos = refs["POS"]
    shift = 20e-6
    mz_std = MZ_MH * (1.0 + shift)

    zone_pos = [(m * (1.0 + shift), 1000.0) for m in refs_pos[:8]]
    zone_neg = [(m * (1.0 + shift), 1000.0) for m in refs_neg[:8]]
    check("S74 : unitaire mauvais_mode_zone : clusters POS dans "
          "une zone NEG -> True",
          B.mauvais_mode_zone(zone_pos, refs, "NEG",
                              "a.mzXML") is True)
    check("S74 : unitaire : clusters NEG dans un NEG -> False "
          "(bon mode)",
          B.mauvais_mode_zone(zone_neg, refs, "NEG",
                              "a.mzXML") is False)
    check("S74 : unitaire : clusters NEG dans un POS -> True "
          "(mauvais mode inverse)",
          B.mauvais_mode_zone(zone_neg, refs, "POS",
                              "a.mzXML") is True)
    check("S74 : unitaire : zone VIDE -> False",
          B.mauvais_mode_zone([], refs, "NEG", "a.mzXML") is False)
    check("S74 : unitaire : 3 clusters POS (< RECALIBRER_MIN_"
          "CLUSTERS) -> False",
          B.mauvais_mode_zone(
              [(m * (1.0 + shift), 1000.0) for m in refs_pos[:3]],
              refs, "NEG", "a.mzXML") is False)

    def fixtures(d, fic, calibrant, mz_cible):
        g = grille(0.05, 20.0, 0.1, MU_MS)
        scans = scans_ms1(g, [(mz_cible, MU_MS, 5000.0)],
                          calibrant=calibrant)
        scans += scans_ms2(MU_MS, "%.6f" % mz_cible,
                           (10.0, 20.0, 40.0), num0=len(scans))
        ecrire_mzxml(os.path.join(d, fic), scans)
        ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                     traces_uv_std())

    d = scenario("calibration_mauvais_mode")
    configurer(B, d)
    ecrire_master(B.MASTER_CSV, [ligne_master(adduits="[M-H]-")])
    fixtures(d, "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994"
                ".mzXML", zone_neg, mz_std)
    fixtures(d, "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_2_28995"
                ".mzXML", zone_pos, mz_std)
    con, err, journal = lancer(B, d)
    verifier_communs("S74", con, err, journal, n_std=1, n_fichiers=2)
    check("S74 : fichier B zone calibrant en MAUVAIS MODE -> "
          "« calibrant zone in the WRONG MODE in ...28995.mzXML » "
          "+ « match the POS references better than the NEG ones » "
          "+ « REJECTED »",
          ("calibrant zone in the WRONG MODE in "
           "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_2_28995"
           ".mzXML") in journal
          and "match the POS references better than the NEG ones"
          in journal
          and "REJECTED" in journal)
    check("S74 : AUCUN modèle propre du fichier B n'est appliqué "
          "(UNE SEULE AUTO RECALIBRATION : celle du fichier A)",
          journal.count("AUTO RECALIBRATION") == 1)
    check("S74 : fichier B -> « calibration BORROWED from "
          "...28994.mzXML (same folder, same mode) » + « m/z "
          "corrected with its model »",
          ("calibration BORROWED from 153-18-4_10ugmL_Eau-MeOH_NEG_"
           "10uL_SEQ01_1_28994.mzXML (same folder, same mode)")
          in journal
          and "m/z corrected with its model" in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S74 : les 2 lignes mesurées avec la calibration "
          "empruntée : erreur ppm < 2 (sans rejet du mauvais mode "
          "le modèle fitté sur les masses POS faussait le fichier)",
          len(rows) == 2
          and all(abs(float(r['error_ppm'])) < 2.0 for r in rows))
    rep = ""
    if os.path.exists(B.RAPPORT_MD):
        with open(B.RAPPORT_MD, "r", encoding="utf-8") as f:
            rep = f.read()
    check("S74 : report « Calibration borrowed ... 1 file(s) ... "
          "(1 with m/z correction applied) »",
          "Calibration borrowed (calibrant zone missing or "
          "defective): 1 file(s) borrowed the calibration of "
          "another file (1 with m/z correction applied)" in rep)



# ==================================================================
# S75 — 68e : scan de TOUS les adduits, seuls ceux qui EXISTENT
# ==================================================================
def sc_adduits_decouverte():
    titre("S75 — 68e : le script scanne TOUS les adduits supportés, "
          "seuls ceux qui EXISTENT (intensité décroissante, seuil "
          "de bruit) entrent dans le master")
    neg = B.adduits_pol("NEG")
    pos = B.adduits_pol("POS")
    check("S75 : unitaire adduits_pol NEG : 11 adduits (69e) dont "
          "[M+2HCOONa-H]- et [M+Fe-4H]-, [M-H]- en tête",
          len(neg) == 11 and neg[0] == "[M-H]-"
          and "[M+2HCOONa-H]-" in neg and "[M+Fe-4H]-" in neg
          and all(a.endswith("-") for a in neg))
    check("S75 : unitaire adduits_pol POS : 13 adduits (69e) +, "
          "[M+H]+ en tête", len(pos) == 13 and pos[0] == "[M+H]+"
          and all(a.endswith("+") for a in pos))
    check("S75 : unitaire [M+Fe-4H]- : écart de 52,913 du [M-H]- "
          "(« écart 52.91 » de Stéphane)",
          abs((B.masse_theorique(610.1534, "[M+Fe-4H]-")
               - B.masse_theorique(610.1534, "[M-H]-")) - 52.913)
          < 0.001)
    check("S75 : unitaire [M+2HCOONa-H]- = M + 2×(Na+HCOO) − H",
          abs(B.masse_theorique(610.1534, "[M+2HCOONa-H]-")
              - (610.1534 + 2 * (B.NA + B.HCOO) - B.PROTON))
          < 1e-6)

    d = scenario("adduits_decouverte")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    ecrire_master(B.MASTER_CSV, [ligne_master(),
                      ligne_master(cas="83-88-5",
                                  nom="inconnu_test")])
    mz_2m = B.masse_theorique(610.1534, "[2M-H]-")
    mz_nahcoo = B.masse_theorique(610.1534, "[M+NaHCOO-H]-")
    mz_hcoo = B.masse_theorique(610.1534, "[M+HCOO]-")
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(
        g, [(MZ_MH, MU_MS, 5000.0), (mz_2m, MU_MS, 2000.0),
            (mz_nahcoo, MU_MS, 1500.0), (mz_hcoo, MU_MS, 20.0)],
        calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0),
                       num0=len(scans))
    scans += scans_ms2(MU_MS, "%.6f" % mz_2m, (10.0, 20.0, 40.0),
                       num0=len(scans))
    scans += scans_ms2(MU_MS, "%.6f" % mz_nahcoo, (10.0, 20.0, 40.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    con, err, journal = lancer(B, d)
    verifier_communs("S75", con, err, journal, n_std=1, n_fichiers=1)
    check("S75 : migration — « 68e adduct scope: 2 compound line(s) "
          "migrated to the FULL supported adduct list of their "
          "polarity » au journal",
          "68e adduct scope: 2 compound line(s) migrated"
          in journal)
    check("S75 : message « adducts FOUND by decreasing intensity: "
          "[M-H]- (100%), [2M-H]- (40%), [M+NaHCOO-H]- (30%) »",
          ("adducts FOUND by decreasing intensity: [M-H]- (100%), "
           "[2M-H]- (40%), [M+NaHCOO-H]- (30%)") in journal)
    check("S75 : le [M+HCOO]- à 0,4 % du [M-H]- est reconnu comme "
          "bruit de fond -> « [M+HCOO]- NOT a real adduct » "
          "console + journal",
          "[M+HCOO]- NOT a real adduct" in journal
          and "[M+HCOO]- NOT a real adduct" in con)
    rows = lire_master(B.MASTER_CSV)
    adducts_rows = sorted(r.get("adduct") for r in rows
                          if (r.get("raw_file") or "").strip())
    check("S75 : EXACTEMENT 3 lignes d'analyse ([M-H]-, [2M-H]-, "
          "[M+NaHCOO-H]-) — le [M+HCOO]- bruité est ABSENT, les "
          "adduits jamais observés ne créent PAS de ligne",
          adducts_rows == ["[2M-H]-", "[M+NaHCOO-H]-",
                           "[M-H]-"])
    check("S75 : la ligne composé NON mesurée (83-88-5, sans "
          "raw_file, jamais détectée) reste dans le master et est "
          "MIGRÉE vers le périmètre complet NEG (contient les "
          "nouveaux [M+Fe-4H]- et [M+2HCOONa-H]-)",
          any((r.get("cas") == "83-88-5")
              and (r.get("adduct") or "").startswith("[M-H]-;")
              and "[M+Fe-4H]-" in (r.get("adduct") or "")
              and "[M+2HCOONa-H]-" in (r.get("adduct") or "")
              and not (r.get("raw_file") or "").strip()
              for r in rows))
    check("S75 : les adduits jamais observés ne déclenchent PAS "
          "de NOT RETAINED (silence 68e — sans ça 10 adduits = "
          "inondation)",
          "NOT RETAINED" not in journal)
    check("S75 : MS2 attachées à [2M-H]- et [M+NaHCOO-H]- (les "
          "ions qui existent vraiment ont leurs MS2)",
          any((r.get("adduct") == "[2M-H]-"
               and (r.get("ms2_energies_eV") or "").strip())
              for r in rows)
          and any((r.get("adduct") == "[M+NaHCOO-H]-"
                   and (r.get("ms2_energies_eV") or "").strip())
                  for r in rows))




def sc_adduits_machine():
    titre("S76 — 69e : liste des IONS POSSIBLES de la machine (capture "
          "image-45) : acétate [M+CH3COO]-, multi-sodium et solvants "
          "scannés, pertes neutres EXCLUES, EIC OBLIGATOIREMENT "
          "corrélés (±0,1 min)")
    neg = B.adduits_pol("NEG")
    pos = B.adduits_pol("POS")
    check("S76 : unitaire adduits_pol NEG — 11 adduits dont le "
          "NOUVEAU acétate [M+CH3COO]- (69e), [M-H]- en tête",
          len(neg) == 11 and neg[0] == "[M-H]-"
          and "[M+CH3COO]-" in neg
          and all(a.endswith("-") for a in neg))
    check("S76 : unitaire adduits_pol POS — 13 adduits dont les 4 "
          "solvants [M+CH3OH+H]+ [M+CH3CN+H]+ [M+CH3OH+Na]+ "
          "[M+CH3CN+Na]+ et les multi-sodium [M+2Na-H]+ "
          "[M+3Na-2H]+",
          len(pos) == 13 and pos[0] == "[M+H]+"
          and all(a in pos for a in ("[M+CH3OH+H]+",
                                     "[M+CH3CN+H]+",
                                     "[M+CH3OH+Na]+",
                                     "[M+CH3CN+Na]+",
                                     "[M+2Na-H]+",
                                     "[M+3Na-2H]+"))
          and all(a.endswith("+") for a in pos))
    mz_h = B.masse_theorique(100.0, "[M+H]+")
    check("S76 : unitaire shifts des solvants POS = capture "
          "image-45 (32.0262 / 41.0265 / 54.0082 / 63.0085 du "
          "[M+H]+)",
          abs(B.masse_theorique(100.0, "[M+CH3OH+H]+")
              - mz_h - 32.0262) < 1e-3
          and abs(B.masse_theorique(100.0, "[M+CH3CN+H]+")
                  - mz_h - 41.0265) < 1e-3
          and abs(B.masse_theorique(100.0, "[M+CH3OH+Na]+")
                  - mz_h - 54.0082) < 1e-3
          and abs(B.masse_theorique(100.0, "[M+CH3CN+Na]+")
                  - mz_h - 63.0085) < 1e-3)
    check("S76 : unitaire acétate [M+CH3COO]- = M + CH3COO (écart "
          "CH3COO + H du [M-H]-)",
          abs((B.masse_theorique(100.0, "[M+CH3COO]-")
               - B.masse_theorique(100.0, "[M-H]-"))
              - (B.CH3COO + B.PROTON)) < 1e-6)
    check("S76 : unitaire pertes neutres EXCLUES sur décision "
          "(aucun H2O / CO / CO2 / SO3 dans les adduits scannés)",
          not any(("-H2O]" in a) or ("-CO]" in a)
                  or ("-CO2]" in a) or ("-SO3]" in a)
                  for a in neg + pos))

    # --- e2e NEG : rutine + acétate co-éluant + formate DÉCALÉ
    # (+0,4 min : présent dans le fichier mais EIC NON corrélé)
    d = scenario("adduits_machine_neg")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    mz_ac = B.masse_theorique(610.1534, "[M+CH3COO]-")
    mz_hcoo = B.masse_theorique(610.1534, "[M+HCOO]-")
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(
        g, [(MZ_MH, MU_MS, 5000.0), (mz_ac, MU_MS, 2000.0),
            (mz_hcoo, MU_MS + 0.4, 800.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0),
                       num0=len(scans))
    scans += scans_ms2(MU_MS, "%.6f" % mz_ac, (10.0, 20.0, 40.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    con, err, journal = lancer(B, d)
    verifier_communs("S76", con, err, journal, n_std=1, n_fichiers=1)
    check("S76 NEG : message « adducts FOUND by decreasing "
          "intensity: [M-H]- (100%), [M+CH3COO]- (40%) »",
          ("adducts FOUND by decreasing intensity: [M-H]- (100%), "
           "[M+CH3COO]- (40%)") in journal)
    check("S76 NEG : le [M+HCOO]- à +0,4 min du pic [M-H]- = EIC "
          "NON corrélé -> « NOT RETAINED » (un adduit est "
          "OBLIGATOIREMENT co-éluant)",
          "[M+HCOO]- NOT RETAINED" in journal)
    rows = lire_master(B.MASTER_CSV)
    adducts_rows = sorted(r.get("adduct") for r in rows
                          if (r.get("raw_file") or "").strip())
    check("S76 NEG : EXACTEMENT 2 lignes d'analyse ([M-H]- et le "
          "NOUVEL acétate [M+CH3COO]-), le [M+HCOO]- non corrélé "
          "ne crée PAS de ligne",
          adducts_rows == ["[M+CH3COO]-", "[M-H]-"])
    check("S76 NEG : MS2 attachée à la ligne acétate [M+CH3COO]-",
          any(r.get("adduct") == "[M+CH3COO]-"
              and (r.get("ms2_energies_eV") or "").strip()
              for r in rows))

    # --- e2e POS : rutine + adduit SOLVANT [M+CH3CN+Na]+ co-éluant
    d2 = scenario("adduits_machine_pos")
    configurer(B, d2)
    fic2 = "153-18-4_10ugmL_Eau-MeOH_POS_10uL_SEQ01_1_28994.mzXML"
    ecrire_master(B.MASTER_CSV, [ligne_master(pol="POS")])
    cal_pos = [(m, 1000.0)
               for m in B.generer_masses_reference()["POS"][:3]]
    mz_acn = B.masse_theorique(610.1534, "[M+CH3CN+Na]+")
    g2 = grille(0.05, 20.0, 0.1, MU_MS)
    scans2 = scans_ms1(g2, [(MZ_H, MU_MS, 5000.0),
                            (mz_acn, MU_MS, 2000.0)],
                       pol="+", calibrant=cal_pos)
    scans2 += scans_ms2(MU_MS, "%.6f" % MZ_H, (10.0, 20.0, 40.0),
                        pol="+", num0=len(scans2))
    scans2 += scans_ms2(MU_MS, "%.6f" % mz_acn, (10.0, 20.0, 40.0),
                        pol="+", num0=len(scans2))
    ecrire_mzxml(os.path.join(d2, fic2), scans2)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic2)[0],
                 traces_uv_std())
    con2, err2, journal2 = lancer(B, d2)
    verifier_communs("S76", con2, err2, journal2, n_std=1, n_fichiers=1)
    check("S76 POS : message « adducts FOUND by decreasing "
          "intensity: [M+H]+ (100%), [M+CH3CN+Na]+ (40%) » (adduit "
          "solvant ACN réellement présent -> il ENTRE)",
          ("adducts FOUND by decreasing intensity: [M+H]+ (100%), "
           "[M+CH3CN+Na]+ (40%)") in journal2)
    rows2 = lire_master(B.MASTER_CSV)
    check("S76 POS : le solvant [M+CH3CN+Na]+ co-éluant a SA ligne "
          "d'analyse avec SA MS2 (scanner oui, ne rien au master "
          "que si reel)",
          any(r.get("adduct") == "[M+CH3CN+Na]+"
              and (r.get("ms2_energies_eV") or "").strip()
              and (r.get("raw_file") or "").strip()
              for r in rows2))

def sc_melanges_mx():
    titre("S77 — 70e : FICHIERS MÉLANGES (NEG_MX_014_STD_1_28994.d) : "
          "table melanges.csv, TOUS les composés du mélange mesurés, "
          "hors-mélange = impuretés ignorées")
    B._TABLE_MELANGES = None
    info = B.parse_nom_fichier("NEG_MX_014_STD_1_28994.d")
    check("S77 : unitaire parse nom NEG_MX_014_STD_1_28994.d -> melange "
          "MX_014, polarité NEG, pas de CAS",
          info["melange"] == "MX_014" and info["polarity"] == "NEG"
          and info["cas"] == "")
    d0 = scenario("melanges_unit")
    with open(os.path.join(d0, "melanges.csv"), "w",
              encoding="utf-8-sig") as f:
        f.write("melange;cas;ph_code\n")
        f.write("MX_014;117-39-5;PH_A\n")
        f.write("MX_014;153-18-4;PH_B\n")
    B._TABLE_MELANGES = None
    t = B.table_melanges(d0)
    check("S77 : unitaire table_melanges lit melanges.csv -> MX_014 = "
          "[117-39-5, 153-18-4] ordonnés",
          t.get("MX_014") == ["117-39-5", "153-18-4"])

    # --- e2e : NEG_MX_001 avec 2 composés du mélange + 1 impureté ---
    d = scenario("melanges_mx")
    configurer(B, d)
    B._TABLE_MELANGES = None
    with open(os.path.join(d, "melanges.csv"), "w",
              encoding="utf-8-sig") as f:
        f.write("melange;cas;ph_code\n")
        f.write("MX_001;117-39-5;PH_095\n")
        f.write("MX_001;153-18-4;PH_096\n")
    ecrire_master(B.MASTER_CSV, [
        ligne_master(cas="153-18-4", masse="610.1534", nom="rutine"),
        ligne_master(cas="117-39-5", masse="302.0426", nom="quercetine"),
        ligne_master(cas="110-86-1", masse="79.0422", nom="pyridine"),
    ])
    fic = "NEG_MX_001_STD_1_28994.mzXML"
    mz_q = B.masse_theorique(302.0426, "[M-H]-")
    mz_p = B.masse_theorique(79.0422, "[M-H]-")
    g = grille(0.05, 20.0, 0.1, MU_MS)
    scans = scans_ms1(g, [(MZ_MH, MU_MS, 5000.0), (mz_q, MU_MS, 3000.0),
                          (mz_p, MU_MS, 2000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(MU_MS, "%.6f" % MZ_MH, (10.0, 20.0, 40.0),
                       num0=len(scans))
    scans += scans_ms2(MU_MS, "%.6f" % mz_q, (10.0, 20.0, 40.0),
                       num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0],
                 traces_uv_std())
    con, err, journal = lancer(B, d)
    verifier_communs("S77", con, err, journal, n_std=2, n_fichiers=1)
    check("S77 : table lue « mixture table ... read: 1 mixture(s) »",
          "mixture table" in journal and "1 mixture(s)" in journal)
    check("S77 : « mixture MX_001: 2 compound(s) expected » avec les CAS",
          "mixture MX_001: 2 compound(s) expected" in journal
          and "117-39-5" in journal and "153-18-4" in journal)
    check("S77 : « mixture MX_001 -> 22 target(s) » (2 composés × 11 "
          "adduits NEG)",
          "mixture MX_001 -> 22 target(s)" in journal)
    check("S77 : impureté hors mélange IGNORÉE : « 11 target(s) of OTHER "
          "compounds IGNORED (impurities of this file, not in mixture "
          "MX_001) » (pyridine × 11 adduits)",
          "11 target(s) of OTHER compounds IGNORED" in journal
          and "not in mixture MX_001" in journal)
    rows = lire_master(B.MASTER_CSV)
    mesures = sorted(r.get("cas") for r in rows
                     if (r.get("raw_file") or "").strip())
    check("S77 : les 2 composés du mélange MESURÉS (lignes avec raw_file), "
          "l'impureté pyridine SANS ligne d'analyse",
          mesures == ["117-39-5", "153-18-4"])
    check("S77 : MS2 attachées aux 2 lignes mesurées",
          all(any(r.get("cas") == c
                  and (r.get("ms2_energies_eV") or "").strip()
                  for r in rows)
              for c in ("117-39-5", "153-18-4")))

    # --- unitaire ajouter_composes_dossier avec nom MX ---
    B._TABLE_MELANGES = None
    master2 = []
    m2, n2 = B.ajouter_composes_dossier(master2, [os.path.join(d, fic)])
    ajoutes = sorted((r.get("cas"), r.get("polarity")) for r in m2)
    check("S77 : unitaire ajouter_composes_dossier sur NEG_MX_001 -> ajoute "
          "les 2 CAS du mélange en polarité NEG (du nom)",
          n2 == 2 and ajoutes == [("117-39-5", "NEG"),
                                   ("153-18-4", "NEG")])


def sc_parabens_majuscules():
    titre("S78 — 71e : PARABÈNES en majuscule (est_fichier_paraben "
          "insensible à la casse) + ancienne nomenclature CAS toujours "
          "gérée (melange vide)")
    check("S78 : unitaire est_fichier_paraben('parabens_std_NEG_SEQ01."
          "mzXML') -> True (minuscule)",
          B.est_fichier_paraben("parabens_std_NEG_SEQ01.mzXML"))
    check("S78 : unitaire est_fichier_paraben('PARABENS_STD_NEG_SEQ01."
          "mzXML') -> True (MAJUSCULES, 71e)",
          B.est_fichier_paraben("PARABENS_STD_NEG_SEQ01.mzXML"))
    check("S78 : unitaire est_fichier_paraben('Parabens_2026_POS."
          "mzXML') -> True (casse mixte)",
          B.est_fichier_paraben("Parabens_2026_POS.mzXML"))
    check("S78 : unitaire est_fichier_paraben('153-18-4_10ugmL_NEG_1_"
          "28994.mzXML') -> False (fichier standard CAS, pas un parabène)",
          not B.est_fichier_paraben(
              "153-18-4_10ugmL_NEG_1_28994.mzXML"))
    check("S78 : unitaire ancienne nomenclature CAS : parse_nom_fichier "
          "d'un nom CAS -> cas renseigné et melange VIDE (la branche "
          "mélange 70e ne s'active PAS)",
          B.parse_nom_fichier(
              "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
          )["cas"] == "153-18-4"
          and B.parse_nom_fichier(
              "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
          )["melange"] == "")


def sc_lecteur_mzml():
    titre("S79 — 72e : LECTEUR mzML (série HighEnergies d2mz) — "
          "unitaires + e2e standard CAS mesuré depuis un .mzML")
    d = scenario("lecteur_mzml")
    # --- fixture : 2 MS1 + 2 MS2 (une NEG pour la polarité)
    scans = scans_ms1(grille(8.0, 8.5, 0.1, 8.62),
                      [(MZ_MH, 8.62, 5000.0)], pol="-")
    scans += scans_ms1(grille(8.0, 8.5, 0.1, 8.62),
                       [(MZ_MH, 8.62, 100.0)], pol="+")
    scans += scans_ms2(8.62, "%.6f" % MZ_MH, (20.0, 40.0),
                       pol="-", num0=len(scans))
    p = os.path.join(d, "Isolated_A1_POS_01uL_0-100eV_BD3_1_37320"
                       ".mzML")
    ecrire_mzml(p, scans, date="2026-11-06T09:41:12")
    check("S79 : unitaire compter_scans_mzml -> 14 spectres "
          "(6 MS1 NEG + 6 MS1 POS + 2 MS2)",
          B.compter_scans_mzml(p) == 14)
    lus = list(B.iterer_scans_mzml(p))
    check("S79 : unitaire iterer_scans_mzml -> 14 scans, champs du "
          "contrat mzXML (num/ms_level/polarity/rt_min/peaks)",
          len(lus) == 14
          and [s["ms_level"] for s in lus]
          == [1] * 6 + [1] * 6 + [2, 2]
          and [s["polarity"] for s in lus]
          == ["NEG"] * 6 + ["POS"] * 6 + ["NEG", "NEG"]
          and abs(lus[0]["rt_min"] - 8.02) < 1e-6
          and len(lus[5]["peaks"]) > 0
          and lus[5]["peaks"][0][0] > 600.0)
    ms2 = lus[12]
    check("S79 : unitaire MS2 mzML : précurseur, CE (haut de la "
          "rampe d2mz), activation CID, window = 1,0 + 1,0",
          abs(ms2["precursor_mz"] - MZ_MH) < 1e-4
          and ms2["collision_energy"] == 20.0
          and ms2["activation"] == "CID"
          and abs(ms2["window"] - 2.0) < 1e-6
          and ms2["precursor_charge"] == 1)
    ms1_seuls = list(B.iterer_scans_mzml(p, ms1_seul=True))
    check("S79 : unitaire ms1_seul -> les 12 MS1 seulement",
          [s["ms_level"] for s in ms1_seuls] == [1] * 12)
    check("S79 : unitaire detecter_polarites sur mzML (cvParams "
          "positive/negative scan) -> {POS, NEG}",
          B.detecter_polarites(p) == {"POS", "NEG"})
    dat, src = B.date_acquisition_fichier(p)
    check("S79 : unitaire date_acquisition_fichier mzML -> "
          "startTimeStamp 2026-11-06",
          dat == "2026-11-06" and "startTimeStamp" in src)
    # --- e2e : run complet sur un dossier NE CONTENANT QUE le
    # .mzML (pas de UV) — le standard CAS est mesuré, RT source MS
    d = scenario("lecteur_mzml_e2e")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_37320.mzML"
    g = grille(0.05, 20.0, 0.1, 8.62)
    sc = scans_ms1(g, [(MZ_MH, 8.62, 5000.0)], calibrant=CAL_PICS)
    sc += scans_ms2(8.62, "%.6f" % MZ_MH, (20.0, 40.0),
                    pol="-", num0=len(sc))
    ecrire_mzml(os.path.join(d, fic), sc)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    con, err, journal = lancer(B, d)
    verifier_communs("S79", con, err, journal, n_std=1,
                    n_fichiers=1)
    check("S79 : journal « mzXML/mzML files detected: 1 » "
          "(glob *.mzML accepté)",
          "mzXML/mzML files detected: 1" in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S79 : standard mesuré depuis le mzML — master RT "
          "8.62 source MS",
          len(rows) == 1 and rows[0].get("RT_min") == "8.62"
          and rows[0].get("RT_source") == "MS")
    txt_mgf = (open(B.MGF_SORTIE, encoding="utf-8").read()
               if os.path.exists(B.MGF_SORTIE) else "")
    check("S79 : MGF écrit avec les spectres MS2 du mzML "
          "(fenêtres d'énergie 10-20 et 20-40 eV)",
          "COLLISION_ENERGY=10-20" in txt_mgf
          and "COLLISION_ENERGY=20-40" in txt_mgf)


def sc_provenance():
    titre("S80 — 73e : PROVENANCE COMMERCIALE (standards_provenance."
          "csv) — unitaires + e2e master/synthèse/xlsx")
    d = scenario("provenance")
    # --- fichier de provenance du scénario (2 standards dont
    # rutine 153-18-4 ; l'autre CAS sert aux unitaires)
    B.PROVENANCE_CSV = os.path.join(d, "standards_provenance.csv")
    with open(B.PROVENANCE_CSV, "w", encoding="utf-8-sig",
              newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["cas", "name", "status", "provider",
                    "provider_ref", "producer_lot_purity",
                    "documentation"])
        w.writerow(["153-18-4", "rutine", "commercial", "Sigma",
                    "R5143", "Sigma; lot 123; >= 94%",
                    "coa=x"])
        w.writerow(["77-09-8", "propylparaben", "commercial",
                    "Extrasynthese", "3512",
                    "Extrasynthese; lot 456; >= 99%", "coa=y"])
    # --- unitaires : lecture
    prov = B.charger_provenance()
    check("S80 : unitaire charger_provenance -> 2 standards lus",
          len(prov) == 2)
    # --- unitaires : complétion (vide rempli, saisie manuelle
    # CONSERVÉE, CAS inconnu non touché, feature_id replié)
    m = [{"feature_id": "153-18-4", "cas": "153-18-4"},
         {"feature_id": "99999-99-9", "cas": ""},
         {"feature_id": "x", "cas": "77-09-8",
          "provider": "manuel"}]
    m, n = B.completer_master_provenance(m, prov)
    check("S80 : unitaire complétion : 2 lignes remplies",
          n == 2)
    check("S80 : unitaire provider/provider_ref/lot remplis pour "
          "153-18-4",
          m[0].get("provider") == "Sigma"
          and m[0].get("provider_ref") == "R5143"
          and m[0].get("producer_lot_purity").startswith("Sigma;"))
    check("S80 : unitaire saisie MANUELLE conservée (77-09-8 "
          "provider 'manuel' non écrasé, réf remplie)",
          m[2].get("provider") == "manuel"
          and m[2].get("provider_ref") == "3512")
    # --- unitaires : fichier ABSENT -> {} sans erreur
    B.PROVENANCE_CSV = os.path.join(d, "absent.csv")
    check("S80 : unitaire provenance ABSENTE -> dict vide",
          B.charger_provenance() == {})
    # --- e2e : rutine mesurée + provenance dans le master, la
    # synthèse CSV et le xlsx (rouge si vide)
    B.PROVENANCE_CSV = os.path.join(d, "standards_provenance.csv")
    scans = scans_ms1(grille(8.0, 8.5, 0.1, 8.62),
                      [(MZ_MH, 8.62, 5000.0)], pol="-")
    scans += scans_ms2(8.62, "%.6f" % MZ_MH, (20.0, 40.0),
                       pol="-", num0=len(scans))
    ecrire_mzxml(os.path.join(
        d, "153-18-4_10ugmL_NEG_1_28994.mzXML"), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    con, err, journal = lancer(B, d)
    verifier_communs("S80", con, err, journal, n_std=1,
                    n_fichiers=1)
    check("S80 : console « Provenance file ... read: 2 standards "
          "(ou 1, CAS hors mélange) »",
          "Provenance file" in con)
    rows = lire_master(B.MASTER_CSV)
    check("S80 : master AMENDÉ avec les 3 colonnes provenance "
          "remplies (Sigma / R5143)",
          len(rows) == 1 and rows[0].get("provider") == "Sigma"
          and rows[0].get("provider_ref") == "R5143"
          and "lot 123" in (rows[0].get("producer_lot_purity")
                            or ""))
    xml = feuille_xlsx(B.SYNTHESE_XLSX)
    check("S80 : xlsx synthèse — colonnes provider/provider_ref/"
          "producer_lot_purity présentes avec la valeur Sigma",
          "provider_ref" in xml and "producer_lot_purity" in xml
          and "R5143" in xml)
    # --- re-run : la provenance est STABLE (idempotente)
    con2, err2, journal2 = lancer(B, d)
    check("S80 : re-run idempotent — provenance toujours présente",
          err2 is None and lire_master(B.MASTER_CSV)[0]
          .get("provider") == "Sigma")


def sc_uv_pics_toutes_lambdas():



    titre("S70 — pics UV sur TOUTES les λ (union 63e) : un standard "
          "écrasé sur la λ de référence obtient SA fenêtre MS "
          "(cas myricétine RB8)")
    d = scenario("uv_union_multilambda")
    configurer(B, d)
    fic = "153-18-4_10ugmL_Eau-MeOH_NEG_10uL_SEQ01_1_28994.mzXML"
    g = grille(0.05, 20.0, 0.1, 8.62)
    scans = scans_ms1(g, [(MZ_MH, 8.62, 5000.0)], calibrant=CAL_PICS)
    scans += scans_ms2(8.62, "%.6f" % MZ_MH,
                       (10.0, 20.0, 40.0), num0=len(scans))
    ecrire_mzxml(os.path.join(d, fic), scans)
    ecrire_master(B.MASTER_CSV, [ligne_master()])
    g_uv = grille(0.0, 20.0, 0.05, 8.52)
    traces = {
        280: [(t, gauss(t, 7.46, 0.15, 1.0)) for t in g_uv],
        254: [(t, gauss(t, 7.46, 0.15, 0.3)
               + gauss(t, 8.52, 0.15, 0.1)) for t in g_uv],
    }
    ecrire_chrom(B.DOSSIER_UV_CHROM, os.path.splitext(fic)[0], traces)
    con, err, journal = lancer(B, d)
    verifier_communs("S70", con, err, journal, n_std=1)
    check("S70 : journal « UV-first detection: 2 UV peak(s) » "
          "(l'union a ajouté le pic du standard, invisible sur la "
          "λ de référence 280)",
          "UV-first detection: 2 UV peak(s)" in journal)
    check("S70 : PAS de relecture complète — la fenêtre du pic "
          "unionisé a suffi (« COMPLETE MS re-reading » ABSENT)",
          "COMPLETE MS re-reading" not in journal)
    check("S70 : journal « RT of the CLOSEST UV peak retained "
          "(8.620 min » (ancre = le pic du standard, pas le pic "
          "étranger majeur)",
          "RT of the CLOSEST UV peak retained (8.620 min" in journal)
    rows = lire_master(B.MASTER_CSV)
    check("S70 : master RT 8.62 source UV (le standard écrasé sur "
          "la λ de référence est mesuré sur SON pic grâce à "
          "l'union multi-λ)",
          len(rows) == 1 and rows[0].get("RT_min") == "8.62"
          and rows[0].get("RT_source") == "UV")


def main():
    if os.path.isdir(SCENS):
        shutil.rmtree(SCENS)
    os.makedirs(SCENS)
    sc_unitaires()
    sc_lecteurs_hystar()
    sc_spectre_u2()
    sc_coherence()
    sc_rapport()
    sc_rapport_secours()
    sc_rapport_csv()
    sc_rapport_autre_nom()
    sc_rapport_autre_nom_csv()
    sc_rapport_temp()
    sc_ancrage_uv()
    sc_uv_sans_standard()
    sc_sans_uv_alerte()
    sc_adduit_hors_fenetre()
    sc_adduit_rejete()
    sc_un_seul_standard()
    sc_na_ms2_zappe()
    sc_bruit_temps_mort()
    sc_baseline_solvant()
    sc_chrom_280()
    sc_purete_lambdas()
    sc_dad_cube_280()
    sc_double_clic()
    sc_parabens_uv_cible()
    sc_cas_par_fichier()
    sc_mgf_bruit()
    sc_paraben_pos()
    sc_adduit_tolerance()
    sc_top_frags_precision()
    sc_master_partiel()
    sc_ri_moyen()
    sc_ri_extrapolation()
    sc_confiance()
    sc_ce_negatif()
    sc_chrom_auto()
    sc_recalibration()
    sc_suffixe_injection()
    sc_ms2_bruit_defaut()
    sc_epaulement_uv()
    sc_ri_sans_parabens()
    sc_date_acquisition()
    sc_methode()
    sc_methode_dossier_test()
    sc_methode_submethods()
    sc_synthese_ri_methodes()
    sc_historique()
    sc_noms_cas_apres_nom()
    sc_amendement_mgf_saut()
    sc_invite_dossier()
    sc_preview_ecarts()
    sc_mode_interactif()
    sc_sources_secours()
    sc_reprise_stockage()
    sc_nouveaux_composes()
    sc_collage_multiple()
    sc_dedup_cibles()
    sc_bilan_nouveaux()
    sc_report_uv()
    sc_decision_ensemble()
    sc_registre_31e()
    sc_qualite_energies()
    sc_librairie()
    sc_amend_only_ok()
    sc_pause_bornee_run()
    sc_dossier_baf_par_run()
    sc_exclusions_manuelles()
    sc_ligne_run_zero_explicite()
    sc_polarite_detectee()
    sc_purete_inversee()
    sc_rt_par_famille()
    sc_parse_glue_cas()
    sc_familles_codes()
    sc_famille_5_parametres()
    sc_ri_par_famille()
    sc_adduits_coelution_uv()
    sc_offset_uv_mesure()
    sc_offset_marqueurs_ignores()
    sc_registre_date_amende()
    sc_pic_systeme()
    sc_calibration_emprunt()
    sc_uv_pics_toutes_lambdas()
    sc_ms2_absent_commentaire()
    sc_ms2_chimeriques()
    sc_seuil_uv_zone_utile()
    sc_calibration_mauvais_mode()
    sc_adduits_decouverte()
    sc_adduits_machine()
    sc_melanges_mx()
    sc_parabens_majuscules()
    sc_lecteur_mzml()
    sc_provenance()
    n_ok = sum(1 for _, ok in RESULTATS if ok)
    n = len(RESULTATS)
    print("\n" + "=" * 72)
    print("RÉSULTAT : %d / %d checks PASS" % (n_ok, n))
    print("=" * 72)
    echecs = [nom for nom, ok in RESULTATS if not ok]
    if echecs:
        print("ÉCHECS :")
        for e in echecs:
            print("  - %s"% e)
    sys.exit(0 if n_ok == n else 1)


if __name__ == "__main__":
    main()
