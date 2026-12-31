"""Point de vérité unique pour les constantes BVC Analyzer."""

from datetime import datetime, timedelta, timezone

# ── Noms officiels des sociétés cotées BVC ──────────────────────────────────
# Source de vérité : ces noms priment sur tout ce que retournent les scrapers.
COMPANY_NAMES: dict = {
    # ── Grandes capitalisations ─────────────────────────────────────────────
    # ⚠️ SOURCE DES LIBELLÉS, ET CE QU'ELLE N'EST PAS (17/09/2026).
    #
    # Ces noms sont confrontés au relevé de la cote
    # (`datasets/referentiel/cote_bvc.json`) par un test bloquant, mais ils ne
    # sont PAS recopiés depuis lui : ses libellés sont des noms d'affichage,
    # tronqués. L'export de l'opérateur lui-même écrit « MUTANDIS SCA » et
    # « TOTALENERGIES MARKETING MAROC » là où le relevé dit « Mutandis » et
    # « TotalEnergies Maroc ».
    #
    # La règle retenue : on adopte le libellé du relevé UNIQUEMENT là où le
    # nôtre était un sigle nu ou une raison sociale que le marché n'emploie
    # pas. Cinq cas, chacun commenté. Partout ailleurs le nôtre est plus
    # complet, et c'est lui qui reste.
    "IAM":  "Maroc Telecom",  # raison sociale Itissalat Al-Maghrib ; la cote, la presse et le public disent Maroc Telecom
    "ATW":  "Attijariwafa Bank",
    "BCP":  "Banque Populaire",  # le sigle nu ne disait rien au lecteur
    "BOA":  "Bank of Africa",
    "CIH":  "CIH Bank",  # sigle nu — la banque se nomme CIH Bank
    "CDM":  "Crédit du Maroc",
    "WAF":  "Wafa Assurance",
    "LHM":  "Holcim Maroc SA",
    "GAZ":  "Afriquia Gaz",
    "ATL":  "AtlantaSanad",
    "HPS":  "HPS",
    "LBV":  "Label Vie",
    "LES":  "Lesieur Cristal",
    "TQA":  "Taqa Morocco",
    "MRL":  "Maroc Leasing",
    "TMA":  "TotalEnergies Marketing Maroc",
    "CMT":  "Minière Touissit",
    "MNG":  "Managem",
    "SMI":  "Société Métallurgique d'Imiter",  # sigle nu
    # ── Moyennes capitalisations ─────────────────────────────────────────────
    "AKD":  "Akdital",
    "ARD":  "Aradei Capital",
    "SAF":  "Sanlam Maroc",
    "OUL":  "Oulmès",
    "CIM":  "Ciments du Maroc",
    "CTM":  "CTM",
    "ZLD":  "Zellidja",
    "SOT":  "Sothema",
    "MSA":  "Sodep-Marsa Maroc",
    "ADI":  "Alliances",
    "ADH":  "Douja Prom Addoha",
    "TGCC": "TGCC SA",
    "CFGB": "CFG Bank",
    "CASH": "Cash Plus SA",
    "SGTM": "SGTM SA",
    "CMGP": "CMGP Group",
    "VCNE": "Vicenne",
    "RIS":  "Risma",
    "CSR":  "Cosumar",
    "SNA":  "Sonasid",
    "SRM":  "Société de Réalisations Mécaniques",  # la forme sociale était amputée
    "RDS":  "Résidences Dar Saada",
    "ALU":  "Aluminium du Maroc",
    "MGL":  "Maghrebail",
    "DAR":  "Dari Couspate",
    "IMI":  "Immorente Invest",
    "DTT":  "Disty Technologies",
    # ── Petites capitalisations ──────────────────────────────────────────────
    "DSW":  "Disway",
    "MOX":  "Maghreb Oxygène",
    "STR":  "Stroc Industrie",
    "TIM":  "Timar",
    "SNP":  "SNEP",
    "SLM":  "Salafin",
    "JET":  "Jet Contractors",
    "NRJ":  "Jet Energy",        # introduite le 16/11/2026 — ne pas confondre avec JET
    "LPH":  "Laprophan",         # introduite le 25/11/2026 (libellé de l'avis AV-2026-137)
    "WTC":  "Watec",             # admise le 24/12/2026 (libellé de la note d'opération, p. 18)
    # Label Vie Groupe (ex-Retail Holding) — cotée à partir du 15/12/2026 en
    # remplacement de Label'Vie (CONVERSIONS). Libellé : avis AV-2026-147, p. 2.
    "LBG":  "Label Vie Groupe",
    "M2M":  "M2M Group",
    "INV":  "Involys",
    "S2M":  "S2M",  # « S.M Monétique » était une troncature de screener ; le relevé de la cote et le marché disent S2M
    "COL":  "Colorado",
    "AFM":  "AFMA",
    "AGM":  "Agma",
    "FNB":  "Fénie Brossette",
    "BAL":  "Balima",
    "NEJ":  "Auto Nejma",
    "HAL":  "Auto Hall",
    "BMC":  "BMCI",
    "CAR":  "Cartier Saada",
    "AFI":  "Afric Industries SA",
    "MIC":  "Microdata",
    "MUT":  "Mutandis SCA",
    "ENK":  "Ennakl",
    "EQD":  "Crédit Eqdom",
    "DHO":  "Delta Holding",
    "PPM":  "Promopharm SA",
    "REB":  "Rebab",
    "SBS":  "Société des Boissons du Maroc",
    "STK":  "Stokvis Nord Afrique",
    "UNI":  "Unimer",
    "IBM":  "IB Maroc.com",
    # ── Ajouts du 10/08/2026 : cotés à la BVC mais absents de notre univers.
    # ISIN vérifiés chacun sur au moins deux sources indépendantes ; détail
    # dans ISIN_MAP plus bas.
    "T2S":  "T2S Group Holding",
    "MDP":  "Med Paper",
    "DLM":  "Delattre Levivier Maroc",
    "DIS":  "Diac Salaf",
}

# ── Secteurs ────────────────────────────────────────────────────────────────
# Taxonomie canonique, 22 secteurs pour 81 sociétés (moyenne 3,7 par secteur).
#
# Elle remplace une table qui comptait 43 libellés — dont « Technologies »,
# « Technologies & Paiement » et « Distribution IT » comme trois secteurs
# distincts, et 19 secteurs à membre unique. À cette granularité un filtre
# sectoriel ne filtre rien et une moyenne sectorielle n'a aucun sens
# statistique (l'ancien module NLP en tirait un sector_rank et des agrégats
# par secteur ; supprimé le 29/10/2026).
#
# Méthode : croisement de notre table historique avec celle de casabourse.app
# (82 sociétés, relevé du 09/08/2026). Aucune des deux ne fait autorité — les
# deux contenaient des erreurs, corrigées ici :
#   VCNE  était « Distribution pétrolière » chez nous, « Immobilier » chez eux
#   NEJ   était « Pétrole & Gaz » chez nous — Auto Nejma distribue des voitures
#   BAL   était « Assurances » chez nous — Balima est une foncière
#   AFI   était « Industrie » chez nous — Afric Industries produit des abrasifs
#
# ⚠️ Le référentiel officiel BVC (casablanca-bourse.com) n'était pas joignable
# au moment de cette révision. Les six classements ci-dessous restent à valider
# contre la fiche officielle : VCNE, REB, BAL, NEJ, AFI, SRM.
COMPANY_SECTORS: dict = {
    # ⚠️ SECTEURS ALIGNÉS SUR LE RÉFÉRENTIEL DE LA COTE (17/09/2026).
    #
    # Trois taxonomies coexistaient et se contredisaient : celle-ci (22 valeurs),
    # `SECTOR_MAP` du module NLP (supprimé le 29/10/2026), et le champ `secteur`
    # de fondamentaux.json — 45 libellés libres, du type « Mines - Plomb/Argent/
    # Zinc » ou « Fintech / Paiements SaaS ». 55 titres sur 77 divergeaient du
    # relevé officiel. Un secteur écrit trois fois de trois façons n'est pas un
    # classement, c'est trois classements.
    #
    # La source est désormais `datasets/referentiel/cote_bvc.json`, et un test
    # bloquant vérifie la concordance.
    #
    # ⚠️ Le secteur n'entre dans AUCUN calcul de score — vérifié avant la bascule.
    # Aucune note ne bouge (R8).
    "ADH": "Immobilier",
    "ADI": "Immobilier",
    "AFI": "Industrie",
    "AFM": "Assurance",
    "AGM": "Assurance",
    "AKD": "Santé",
    "ALU": "Matériaux",
    "ARD": "Immobilier",
    "ATL": "Assurance",
    "ATW": "Banque",
    "BAL": "Immobilier",
    "BCP": "Banque",
    "BMC": "Banque",
    "BOA": "Banque",
    "CAR": "Agroalimentaire",
    "CASH": "Finance",
    "CDM": "Banque",
    "CFGB": "Banque",
    "CIH": "Banque",
    "CIM": "Matériaux",
    "CMGP": "Industrie",
    "CMT": "Mines",  # absent du relevé du 16/09 — Minière Touissit — plomb, zinc, argent
    "COL": "Matériaux",
    "CSR": "Agroalimentaire",
    "CTM": "Transport",
    "DAR": "Agroalimentaire",
    "DHO": "Holding",
    "DIS": "Finance",  # absent du relevé du 16/09 — Diac Salaf — société de financement
    "DLM": "Industrie",  # absent du relevé du 16/09 — Delattre Levivier Maroc — chaudronnerie et montage industriel
    "DSW": "Technologie",
    "DTT": "Technologie",
    "ENK": "Automobile",
    "EQD": "Finance",
    "FNB": "Distribution",
    "GAZ": "Énergie",
    "HAL": "Distribution",
    "HPS": "Technologie",
    "IAM": "Télécom",
    "IBM": "Technologie",
    "IMI": "Immobilier",
    "INV": "Technologie",
    "JET": "Construction",
    "NRJ": "Énergie",            # « Electricité » (note d'opération, p. 17), comme TQA
    "LPH": "Santé",              # « Industrie Pharmaceutique » (note d'opération, p. 24), comme SOT
    "WTC": "Industrie",          # « Ingénieries et Biens d'équipements industriels » (note d'opération, p. 18), comme STR, SRM, DLM
    "LBV": "Distribution",
    "LBG": "Distribution",       # « Distributeurs » (avis AV-2026-147, p. 1 ; prospectus p. 17), comme LBV
    "LES": "Agroalimentaire",
    "LHM": "Matériaux",
    "M2M": "Technologie",
    "MDP": "Industrie",
    "MGL": "Finance",
    "MIC": "Technologie",
    "MNG": "Mines",
    "MOX": "Matériaux",
    "MRL": "Finance",
    "MSA": "Transport",
    "MUT": "Agroalimentaire",
    "NEJ": "Distribution",
    "OUL": "Agroalimentaire",
    "PPM": "Santé",
    "RDS": "Immobilier",
    "REB": "Industrie",
    "RIS": "Tourisme",
    "S2M": "Technologie",
    "SAF": "Assurance",
    "SBS": "Agroalimentaire",
    "SGTM": "Construction",
    "SLM": "Finance",
    "SMI": "Mines",
    "SNA": "Matériaux",
    "SNP": "Matériaux",
    "SOT": "Santé",
    "SRM": "Industrie",
    "STK": "Distribution",
    "STR": "Industrie",
    "T2S": "Santé",
    "TGCC": "Construction",
    "TMA": "Énergie",
    "TQA": "Énergie",
    "UNI": "Agroalimentaire",
    "VCNE": "Santé",
    "WAF": "Assurance",
    "ZLD": "Industrie",
}

# ── Sigles ambigus ──────────────────────────────────────────────────────────
# Tickers qui sont aussi des mots courants en français ou en darija. Partout où
# l'on cherche un sigle dans du texte libre — les actualités — ils
# ne comptent qu'en MAJUSCULES, et encore : « une DAR à Marrakech » ou « paiement
# CASH » restent des faux positifs. On les exclut donc de la reconnaissance par
# sigle ; leur nom complet suffit à les retrouver (« dari couspate », « cash plus »).
#
# Liste établie en mesurant, sur un corpus français réel, combien de fois chaque
# ticker apparaît comme mot isolé : « les » sortait 140 fois sur 300 articles.
# Ne pas l'allonger par précaution — chaque entrée coûte du rappel.
SIGLES_AMBIGUS: set = {
    "LES", "CAR", "DAR", "GAZ", "BAL", "SOT", "COL", "UNI",
    "CASH", "RIS", "SAF", "TIM", "MIC", "MUT", "ADI", "NEJ",
    "DIS", "MDP",
    # 26/12/2026, mesuré sur 300 articles : « SRM » y est toujours une société
    # régionale multiservices (eau, électricité), « AGM » une assemblée générale.
    "SRM", "AGM",
}

ISIN_MAP: dict = {
    "ADH": "MA0000011512", "AFM": "MA0000012296", "AFI": "MA0000012114",
    "GAZ": "MA0000010951", "AGM": "MA0000010944", "AKD": "MA0000012585",
    "ADI": "MA0000011819", "ALU": "MA0000010936", "ARD": "MA0000012460",
    "ATL": "MA0000011710", "ATW": "MA0000012445", "HAL": "MA0000010969",
    "NEJ": "MA0000011009", "BAL": "MA0000011991", "BOA": "MA0000012437",
    "BCP": "MA0000011884", "BMC": "MA0000010811", "CAR": "MA0000011868",
    "CDM": "MA0000010381", "CIH": "MA0000011454", "CIM": "MA0000010506",
    "CMT": "MA0000011793", "COL": "MA0000011934", "CSR": "MA0000012247",
    "CTM": "MA0000010340", "DAR": "MA0000011421", "DHO": "MA0000011850",
    "DTT": "MA0000012536", "DSW": "MA0000011637", "ENK": "MA0000011942",
    "EQD": "MA0000010357", "FNB": "MA0000011587", "HPS": "MA0000012619",
    "IBM": "MA0000011132", "IMI": "MA0000012387", "INV": "MA0000011579",
    "NRJ": "MA0000012874",  # Jet Energy — note d'opération AMMC VI/EM/030/2026, p. 17 ; clé de contrôle vérifiée
    "LPH": "MA0000012882",  # Laprophan — note d'opération AMMC VI/EM/033/2026, p. 23 ; clé de contrôle vérifiée
    "WTC": "MA0000012924",  # Watec — note d'opération AMMC VI/EM/036/2026, p. 18 ; clé de contrôle vérifiée
    # Label Vie Groupe (ex-Retail Holding) — prospectus AMMC VI/EM/035/2026, p. 15 ;
    # clé de contrôle vérifiée (8). Accord R2 d'Abd Moutalib du 01/12/2026. Cotée
    # à partir du 15/12/2026 seulement : l'univers collecté bascule PAR LA DATE
    # (CONVERSIONS, univers_au). L'entrée LBV ci-dessous est gardée, comme celle
    # de TIM : on archive une valeur radiée, on ne la supprime pas.
    "LBG": "MA0000012908",
    "JET": "MA0000012080", "LBV": "MA0000011801", "LHM": "MA0000012320",
    "LES": "MA0000012031", "M2M": "MA0000011678", "MOX": "MA0000010985",
    "MGL": "MA0000011215", "MNG": "MA0000012866",
    # MRL — Maroc Leasing. Corrigé le 01/09/2026 : portait MA0000012270, que le
    # journal du 02/07 signalait déjà comme « absent du référentiel BVC officiel »
    # sans savoir par quoi le remplacer.
    # Source : fiche société CDG Capital Bourse (société de bourse agréée),
    # /Bourse/market/MLE?tab=FicheSociete, relevée le 01/09/2026 — « MLE ·
    # MAROC LEASING · MA0000010035 ».
    # Recoupement arithmétique, c'est lui qui emporte la décision : capital
    # social 277 676 800 ÷ valeur nominale 100 = 2 776 768 titres ; la
    # capitalisation de la fiche, 1 081 689 974,40, divisée par ce nombre donne
    # 389,55 — au centime le cours que nous publions. Même instrument, donc.
    "MRL": "MA0000010035",
    "IAM": "MA0000011488", "MIC": "MA0000012163", "MUT": "MA0000012395",
    "OUL": "MA0000010415", "PPM": "MA0000011660", "REB": "MA0000010993",
    "RDS": "MA0000012239", "RIS": "MA0000011462", "S2M": "MA0000012106",
    "SLM": "MA0000011744", "SAF": "MA0000012007", "SMI": "MA0000010068",
    "STK": "MA0000012700", "SNP": "MA0000011728", "MSA": "MA0000012312",
    "SON": "MA0000010019", "SOT": "MA0000012833", "SRM": "MA0000011595",
    "SBS": "MA0000010365", "STR": "MA0000012056", "TQA": "MA0000012205",
    "TGC": "MA0000012528", "TIM": "MA0000011686", "TMA": "MA0000012262",
    "UNI": "MA0000012023", "WAF": "MA0000010928", "ZLD": "MA0000010571",
    # IPOs
    "CFGB": "MA0000012627", "CMGP": "MA0000012718", "VCNE": "MA0000012759",
    "CASH": "MA0000012767", "SGTM": "MA0000012783",
    # Aliases utilisés par le pipeline v9
    "TGCC": "MA0000012528",  # alias de TGC
    "SNA":  "MA0000010019",  # alias de SON
    # ── Ajouts du 10/08/2026 ────────────────────────────────────────────────
    # Sociétés cotées qui manquaient à notre univers. Chaque ISIN est recoupé
    # sur deux sources au moins, conformément à la règle d'audit croisé (R2) :
    #   T2S  note d'information AMMC (« Code ISIN MA0000012858 · Ticker T2S »)
    #        + capitalisation IDBourse = 240,20 × 21 785 174 au centime près
    #   MDP  URL instrument CDG Capital Bourse + fiche BVC codevaleur 6500
    #   DLM  URL instrument CDG Capital Bourse (profil société)
    #   DIS  URL instrument CDG Capital Bourse ET ebourse CIH Bank
    "T2S":  "MA0000012858",
    "MDP":  "MA0000012593",
    "DLM":  "MA0000012551",
    "DIS":  "MA0000010639",
}

TICKERS_DEFAUT: list = [
    "SMI", "MNG", "RIS", "RDS", "CSR", "SOT",
    "ADI", "MSA", "ADH", "TGC", "CMT", "SRM",
    "CFGB", "CMGP", "VCNE", "CASH", "SGTM",
]

IDB_NAME_MAP: dict = {"MTO": "CMT", "ALLI": "ADI", "TGC": "TGCC", "GTM": "SGTM"}

# ── Mapping OFFICIEL IDBourse ↔ nos tickers ─────────────────────────────────
# IDBourse (DATA+ / screener) utilise sa propre nomenclature de tickers.
# Cette table fait AUTORITÉ : en cas d'anomalie nom/ticker, IDBourse prime.
# clé = NOTRE ticker (bvc_config) → valeur = ticker IDBourse.
# ⚠️ Inversions critiques à ne jamais confondre :
#   - IDBourse "SNA" = STOKVIS NORD AFRIQUE  → notre STK
#   - IDBourse "SID" = SONASID               → notre SNA
#   - IDBourse "SBM" = STE DES BOISSONS MAROC → notre SBS
IDB_TICKER_MAP: dict = {
    "ADH": "ADH",   "ADI": "ADI",   "AFI": "AFI",   "AFM": "AFM",
    "AGM": "AGM",   "AKD": "AKT",   "ALU": "ALM",   "ARD": "ARD",
    "ATL": "ATL",   "ATW": "ATW",   "BCP": "BCP",   "BMC": "BCI",
    "BOA": "BOA",   "CAR": "CRS",   "CASH": "CAP",  "CDM": "CDM",
    "CFGB": "CFG",  "CIH": "CIH",   "CIM": "CMA",   "CMGP": "CMG",
    "CMT": "CMT",   "COL": "COL",   "CSR": "CSR",   "CTM": "CTM",
    "DAR": "DRI",   "DHO": "DHO",   "DSW": "DWY",   "DTT": "DYT",
    "ENK": "NKL",   "EQD": "EQD",   "FNB": "FBR",   "GAZ": "GAZ",
    "HAL": "ATH",   "HPS": "HPS",   "IAM": "IAM",   "IBM": "IBC",
    "IMI": "IMO",   "INV": "INV",   "JET": "JET",   "NRJ": "NRJ",   "LBV": "LBV",
    "LES": "LES",   "LHM": "LHM",   "M2M": "M2M",   "MGL": "MAB",
    # BAL et REB — ajoutés le 02/09/2026. Le CLAUDE.md les notait « sans
    # ticker IDBourse » depuis le 02/07, et `fetch_all_cdg` les écartait donc
    # en silence faute de traduction. CDG les sert pourtant sous leur propre
    # code : « BALIMA » et « REBAB COMPANY », vérifiés sur la charge utile, et
    # aucun de nos autres titres ne revendiquait ces codes.
    # ⚠️ L'identité n'est PAS supposée par égalité de chaîne — c'est le piège
    # SNA/Stokvis. Elle est lue dans le libellé servi par la source.
    "BAL": "BAL",   "REB": "REB",
    "MIC": "MIC",   "MNG": "MNG",   "MOX": "MOX",   "MRL": "MLE",
    "MSA": "MSA",   "MUT": "MUT",   "NEJ": "NEJ",   "OUL": "OUL",
    "PPM": "PRO",   "RDS": "RDS",   "RIS": "RIS",   "S2M": "S2M",
    "SAF": "SAH",   "SBS": "SBM",   "SGTM": "GTM",  "SLM": "SLF",
    "SMI": "SMI",   "SNA": "SID",   "SNP": "SNP",   "SOT": "SOT",
    "SRM": "SRM",   "STK": "SNA",   "STR": "STR",   "TGCC": "TGC",
    "TMA": "TMA",   "TQA": "TQM",   "UNI": "UMR",   "VCNE": "VCN",
    "WAF": "WAA",   "ZLD": "ZDJ",
    "T2S": "T2S",   "MDP": "MDP",   "DLM": "DLM",   "DIS": "DIS",
    # LPH (Laprophan, 25/11/2026) : code de CDG vérifié (« LPH », libellé
    # « LAPROPHAN S.A », relevé hors registre du 25/11) ; code IDBourse NON vérifié.
    "LPH": "LPH",
    # WTC (Watec, 24/12/2026) : ticker officiel de l'avis AV-2026-153 (p. 2) et de
    # la note d'opération (p. 18). Codes CDG et IDBourse NON vérifiés — la valeur
    # ne cote pas avant le 24/12 ; à relire dans la charge utile ce jour-là.
    "WTC": "WTC",
    # LBG (Label Vie Groupe, 15/12/2026) : ticker officiel de l'avis AV-2026-147
    # (p. 2) et du prospectus (p. 17). Code CDG et code IDBourse NON vérifiés —
    # la valeur ne cote pas avant le 15/12 ; à relire dans la charge utile ce jour-là.
    "LBG": "LBG",
    # ZLD ajouté le 10/08/2026. La colonne "-" observée le 02/07 venait de la
    # page idbourse.com/masi, qui ne liste que les composantes de l'indice —
    # Zellidja n'en fait pas partie. L'API la renvoie bien :
    #     {"name": "ZELLIDJA S.A", "url": ".../instruments/ZDJ", "dernier_cours": 345}
    # Sans cette entrée, la ligne était rejetée et ZLD retombait sur le
    # statique (243 DH au lieu de 345, soit -30%).
    #
    # Sociétés SANS ticker IDBourse : BAL (Balima), REB (Rebab Company)
    # → laissées telles quelles. TIM (Timar) : absente du listing.
}


# ⚠️ `COUVERTURE_VERDICT_MIN` (0,75 — règle de prudence du 15/10/2026 : sous
# cette couverture applicable, aucun verdict de palier, signal « Couverture
# partielle ») est RETIRÉ le 06/11/2026 avec le signal de la note v5.3 (lot 2).
# La couverture applicable reste publiée dans `note_fond.couverture_applicable`.

# ⚠️ SEUIL DE LIQUIDITÉ, UNIQUE (décision du 29/12/2026) : 100 000 DH par séance,
# pour tous les titres. Lu par la technique (`pipeline/technique_fiable.py` :
# montant médian des 20 dernières séances échangées), la règle A ci-dessous, la
# confiance (`update_data.py`) et l'écran (`tools/compiler_terminal.js` l'écrit
# dans index.html : recompiler après l'avoir changé).
#   ⚠️ C'est une CONVENTION choisie, pas un résultat de mesure. Du 03/10 au
#   29/12/2026, la technique avait son propre seuil, 125 947 DH : la borne du tiers
#   le moins liquide à l'étape 0 du calibrage. Ce calibrage reste en archive, non
#   réécrit (`datasets/calibrage_technique/LISEZ_MOI_SEUIL.md`).
#   Les fréquences publiées gardent leur seuil calculé (`pipeline/frequences.py`).
SEUIL_LIQUIDITE_DH = 100_000

# Bande autour du seuil, pour la LECTURE de la technique seulement (29/12/2026,
# accord d'Abd Moutalib) : un titre devient lisible à partir de 110 000 DH, cesse
# de l'être sous 90 000 DH, garde son état entre les deux. Sans elle, un titre
# proche du seuil changeait d'état jusqu'à 6 fois en 60 séances. Convention, comme
# le seuil. La confiance et la liquidité du jour restent jugées à 100 000 DH.
SEUIL_LISIBLE_DH = 110_000
SEUIL_NON_LISIBLE_DH = 90_000

# ⚠️ RÈGLE A — TITRES TRÈS PEU LIQUIDES NON COMPARABLES (27/10/2026, accord R8
# d'Abd Moutalib). Quand le pilier technique est neutralisé faute d'échanges
# (`technique_neutralise` publié) ET que son `montant_median_dh` est sous ce
# seuil, le titre n'est PAS comparable à un titre liquide : champ
# `_meta.non_comparable` (lu par la vue PER du terminal). Un titre suspendu,
# en reprise récente, sans comptes ou sans note n'en reçoit pas
# (`update_data.non_comparable_publie`). ⚠️ 06/11/2026 : le signal « Non
# comparable (liquidité) » de la note v5.3 est retiré avec elle (lot 2).
#   · La médiane est celle de `pipeline/technique_fiable.py` : montant (cours ×
#     titres) des 20 dernières séances ÉCHANGÉES — convention de la mesure
#     préalable, gardée telle quelle. Ce n'est pas `_meta.echange_median_dh`
#     (point « liquidité » de la confiance), calculé autrement.
#   · Sans aucune séance échangée, la médiane est absente : traitée comme 0.
#   · Même seuil que la technique et la confiance, depuis le 29/12/2026.
SEUIL_NON_COMPARABLE_DH = SEUIL_LIQUIDITE_DH


def code_affiche(sym: str) -> str:
    """Le code OFFICIEL BVC d'un symbole interne — celui que la fiche affiche
    (`data.json › code_bvc`). Tout texte publié l'emploie (14/10/2026) : notre
    clé interne « SNA » est Sonasid, le code officiel « SNA » est Stokvis."""
    return IDB_TICKER_MAP.get(sym, sym)

# ── Opérations sur titres : splits (divisions de valeur nominale) ───────────
# Les sources historiques (XLSX, BVCscrap) identifient les sociétés par NOM et
# renvoient des cours NON ajustés : après un split, tout l'historique antérieur
# reste à l'ancienne échelle → fausse chute de -90% dans le graphe, indicateurs
# (MA, Bollinger, 52w) faussés, et variation calculée hors limite BVC ±10% (R10).
#
# Chaque entrée : date d'effet + ratio. Les cours ANTÉRIEURS à la date d'effet
# sont divisés par le ratio. Ne s'applique qu'aux données FRAÎCHEMENT
# téléchargées — les candles déjà stockées sont ajustées (cf. adjust_splits).
# ─────────────────────────────────────────────────────────────────────────────
# JOURS FÉRIÉS À DATE FIXE
# ─────────────────────────────────────────────────────────────────────────────
# UNIQUEMENT les fêtes du calendrier grégorien : leur date ne bouge jamais,
# donc cette table ne périme pas. Les fêtes religieuses (Aïd al-Fitr, Aïd
# al-Adha, Nouvel an hégirien, Mawlid) suivent le calendrier lunaire et ne sont
# confirmées par décret que quelques jours à l'avance — les inscrire ici
# produirait une liste fausse au bout d'un an, et une liste fausse est pire
# que pas de liste : elle donne une confiance injustifiée.
#
# ⚠️ Ce calendrier n'est PAS l'autorité. Il ne fait qu'abaisser le seuil de
# `_recaler_seance_fantome()`, qui reste le juge : c'est la donnée du marché
# qui décide si une séance a eu lieu, pas une table écrite d'avance. Si la
# Bourse cotait un jour férié, la détection statistique ne s'y tromperait pas.
#
# Le 14/08/2026 (Allégeance Oued Eddahab) est le cas qui a motivé cette table :
# 71 bougies écrites pour un jour sans cotation.
JOURS_FERIES_FIXES: set = {
    (1,  1),   # Nouvel An
    (1, 11),   # Manifeste de l'Indépendance
    (1, 14),   # Nouvel An amazigh (Yennayer) — férié officiel depuis 2024
    (5,  1),   # Fête du Travail
    (7, 30),   # Fête du Trône
    (8, 14),   # Allégeance Oued Eddahab
    (8, 20),   # Révolution du Roi et du Peuple
    (8, 21),   # Fête de la Jeunesse
    (11, 6),   # Marche Verte
    (11, 18),  # Fête de l'Indépendance
}

# ─────────────────────────────────────────────────────────────────────────────
# CALENDRIER ANNUEL PUBLIÉ PAR LA BOURSE (23/12/2026)
# ─────────────────────────────────────────────────────────────────────────────
# La liste ci-dessus ne connaît que les fêtes grégoriennes ; la Bourse publie
# chaque mois de décembre celle de l'année suivante, fêtes religieuses comprises.
# On la recopie SUR PIÈCE (R11), une année à la fois : elle ne se déduit pas.
#
# ⚠️ `mobile` : l'avis marque ces fêtes « mobile à un jour près ». Il n'étoile que
# le premier jour ; le second est marqué ici aussi, parce qu'il suit le premier —
# c'est notre lecture, pas le texte de l'avis. Une date mobile annonce une
# fermeture PROBABLE. Elle ne fait donc jamais jeter une donnée : elle abaisse le
# seuil de `_recaler_seance_fantome` et dit quelle séance attendre, et si le
# marché cote ce jour-là, ses cours sont gardés. Dès que la date officielle est
# connue (la veille ou l'avant-veille), corriger la ligne ici.
#
# ⚠️ La Fête de l'Unité (31/10) n'est PAS dans `JOURS_FERIES_FIXES` : le
# 31/10/2025 a coté, l'y mettre rendrait fausses 75 séries.
CALENDRIER_BOURSE: dict = {
    "2027": {
        "source": "avis de la Bourse de Casablanca AV-2026-151 du 07/12/2026, article 1",
        "url": "https://www.casablanca-bourse.com/sites/default/files/avis/2026-12/av-2026-151_fr.pdf",
        "piece": "datasets/pieces_reglementaires/av-2026-151_fr.pdf",
        "jours": {
            "2027-01-01": {"fete": "Nouvel an"},
            "2027-01-11": {"fete": "Présentation du manifeste de l'indépendance"},
            "2027-01-14": {"fete": "Nouvel an Amazigh"},
            "2027-03-10": {"fete": "Aïd Al Fitr", "mobile": True},
            "2027-03-11": {"fete": "Aïd Al Fitr", "mobile": True},
            "2027-05-01": {"fete": "Fête du travail"},
            "2027-05-17": {"fete": "Aïd Al Adha", "mobile": True},
            "2027-05-18": {"fete": "Aïd Al Adha", "mobile": True},
            "2027-06-06": {"fete": "1er Moharam", "mobile": True},
            "2027-07-30": {"fete": "Fête du trône"},
            "2027-08-14": {"fete": "Fête de l'allégeance d'Oued Eddahab"},
            "2027-08-15": {"fete": "Aïd Al Mawlid Annabaoui", "mobile": True},
            "2027-08-16": {"fete": "Aïd Al Mawlid Annabaoui", "mobile": True},
            "2027-08-20": {"fete": "La Révolution du Roi et du Peuple"},
            "2027-08-21": {"fete": "Fête de la Jeunesse"},
            "2027-10-31": {"fete": "Fête de l'Unité"},
            "2027-11-06": {"fete": "Fête de la Marche Verte"},
            "2027-11-18": {"fete": "Fête de l'indépendance"},
        },
    },
}


# ⚠️ DES SÉANCES QUI ONT EU LIEU, PUIS N'ONT PLUS EXISTÉ.
#
# Un jour férié est connu d'avance. Une séance ANNULÉE ne l'est pas : elle
# s'ouvre, elle cote, et l'opérateur la retire après coup. Les cours ont été
# réellement échangés, et pourtant ils ne comptent pas.
#
# ⚠️ AUCUNE DE NOS TROIS SOURCES NE DIT QU'UNE SÉANCE A ÉTÉ ANNULÉE. Elles
# servent des cours, pas leur statut. Le 17/09/2026, BMCE a continué de servir
# 55 titres datés du jour, avec leurs volumes, des heures d'échange réparties de
# 09h30 à 11h18 — une séance parfaitement crédible pour qui ne lit que les
# chiffres. C'est un angle mort du moteur, et il ne se comble que par une
# déclaration écrite à la main.
#
# Cette table est donc une INSTRUCTION, au même titre que SUSPENSIONS : elle
# n'est pas déduite, elle est reçue.
# ─────────────────────────────────────────────────────────────────────────
# DÉCALAGE HORAIRE DU MAROC — un fait réglementaire, donc un registre
# ─────────────────────────────────────────────────────────────────────────
#
# ⚠️ POURQUOI CE REGISTRE EXISTE, ET CE QU'IL A COÛTÉ
#
# Le 23/09/2026, tout le raisonnement horaire du projet était faux d'une heure.
# Le Maroc a changé d'heure le DIMANCHE 20/09 À MINUIT et est passé à UTC+0 ;
# la base de fuseaux du conteneur, figée en avril 2025, l'ignorait et
# répondait encore UTC+1.
#
# Conséquences mesurées, toutes en production :
#   — le cron « 45 14 » présenté comme le run de 15h45 tombait en réalité à
#     14h45 locales, soit QUARANTE-CINQ MINUTES AVANT la clôture de 15h30 ;
#   — le contrôle d'horodatage plaçait la clôture une heure trop tôt et
#     acceptait donc un fichier qui ne la contenait pas ;
#   — le champ `updated` de data.json avançait d'une heure.
#
# ⚠️ ET J'AVAIS EU L'AVERTISSEMENT SANS LE COMPRENDRE. La veille, deux tests
# passaient en local et échouaient en intégration, avec exactement une heure
# d'écart. J'en ai conclu que le runner GitHub avait une base périmée et j'ai
# FORCÉ UTC+1 en dur. C'était l'inverse : le runner était à jour, et c'est moi
# qui ai inscrit l'erreur dans le code.
#
# La leçon tient en une ligne : **un décalage horaire est un fait déclaré par
# un État, pas une constante à deviner.** Il se constate sur pièce, comme un
# split ou une suspension — voir R11.
#
# Chaque entrée vaut À PARTIR de sa date, jusqu'à la suivante. Le Maroc est à
# UTC+1 depuis 2018, sauf pendant le Ramadan où il revient à UTC+0.
DECALAGES_MAROC: list = [
    {"depuis": "2018-10-28", "offset": 1,
     "source": "décret 2.18.855 — heure légale UTC+1 permanente"},
    {"depuis": "2026-02-08", "offset": 0,
     "source": "retour à UTC+0 pour le Ramadan 1447"},
    {"depuis": "2026-03-29", "offset": 1,
     "source": "fin du Ramadan, retour à UTC+1"},
    {"depuis": "2026-09-20", "offset": 0,
     "source": "changement d'heure du dimanche 20/09 à minuit, constaté sur "
               "place par Abd Moutalib le 23/09/2026 ; la base de fuseaux du "
               "conteneur (avril 2025) l'ignorait encore"},
]


def decalage_maroc(jour) -> int:
    """Le décalage horaire du Maroc, en heures, à la date donnée.

    `jour` est une chaîne « AAAA-MM-JJ » ou tout objet dont `str()` commence
    par une telle date. Renvoie 0 ou 1.

    ⚠️ Le registre FAIT FOI. On n'interroge pas la base de fuseaux du système :
    elle peut être plus ancienne que le dernier décret, et c'est exactement ce
    qui s'est produit le 23/09/2026.
    """
    d = str(jour)[:10]
    offset = DECALAGES_MAROC[0]["offset"]
    for e in DECALAGES_MAROC:
        if d >= e["depuis"]:
            offset = e["offset"]
        else:
            break
    return offset


def heure_maroc(instant: datetime | None = None) -> datetime:
    """L'heure légale marocaine, selon le registre `DECALAGES_MAROC`.

    `instant` : un datetime AVEC fuseau (maintenant si absent). Renvoie le même
    instant exprimé à l'heure du Maroc.

    ⚠️ C'EST LA SEULE HORLOGE DU PROJET. Relevé par l'audit indépendant du
    26/09 : la porte de rattrapage lisait `ZoneInfo("Africa/Casablanca")`,
    la garde shell du workflow `TZ=Africa/Casablanca date`, et le reste du
    moteur ce registre. Les deux premières répondaient UTC+1, le registre
    UTC+0 : la porte jugeait l'âge d'un fichier écrit à l'heure du registre
    avec une montre qui avançait d'une heure.
    """
    n = (instant or datetime.now(timezone.utc)).astimezone(timezone.utc)
    return n.astimezone(timezone(timedelta(hours=decalage_maroc(n.date()))))


SEANCES_ANNULEES: dict = {
    "2026-09-17": {
        "motif": "séance définitivement arrêtée par la Bourse de Casablanca pour "
                 "incident technique. Toutes les transactions, saisies, "
                 "modifications et annulations d'ordres de la journée sont "
                 "annulées. La reprise se fera sur la base des carnets d'ordres "
                 "arrêtés à la clôture du mercredi 16 septembre, en tenant compte "
                 "de la validité des ordres.",
        "source": "communication de la Bourse de Casablanca relayée par Abd "
                  "Moutalib le 17/09/2026 ; incident signalé le matin même par "
                  "Alphabourse, « Bourse de Casablanca : la séance suspendue », "
                  "publié le 17/09/2026 à 10h39",
        "constate": "échanges observés de 09h30 à 11h18 puis plus rien ; "
                    "47 484 titres au total contre 216,3 MDH pour la séance "
                    "complète du 16/09",
        "⚠️": "Les cours de cette journée ont réellement été cotés. Ils sont "
              "néanmoins SANS OBJET : la Bourse les a annulés. Ne pas les "
              "republier, ne pas les conserver comme clôture, ne pas les "
              "utiliser comme référence de variation.",
    },
}


SEANCES_SANS_COTATION: dict = {
    "2026-07-30": {
        "motif": "Fête du Trône — la Bourse de Casablanca n'a pas ouvert. "
                 "Aucune séance n'a eu lieu ce jour-là.",
        "source": "(7, 30) figure dans JOURS_FERIES_FIXES depuis l'origine du "
                  "projet ; et les 27 exports « Cours » de l'opérateur reçus "
                  "les 22-23/09/2026 omettent tous cette date, alors qu'ils "
                  "listent les séances SANS ÉCHANGE. Deux pièces "
                  "indépendantes, dont une émanant de l'opérateur lui-même.",
        "constate": "34 titres portaient encore une bougie ce jour-là au "
                    "23/09/2026, dont 15 MASI 1. Leurs valeurs ne suivent "
                    "aucun motif unique : 3 des 15 valent la clôture de la "
                    "VEILLE, 5 celle du LENDEMAIN, les 7 autres ne "
                    "correspondent à aucune séance connue.",
        "⚠️": "À ne pas confondre avec une séance ANNULÉE. Le 17/09 a "
              "réellement été coté puis annulé par la Bourse ; le 30/07 n'a "
              "jamais eu lieu. La conséquence sur les séries est la même — la "
              "bougie n'a pas lieu d'être — mais la cause diffère, et c'est "
              "elle qu'un registre doit consigner.",
    },
}


def seance_sans_cotation(date_iso: str) -> bool:
    """Vrai si la Bourse n'a pas ouvert ce jour-là.

    ⚠️ DISTINCT DE `seance_annulee()`, ET CE N'EST PAS UNE NUANCE D'ÉCRITURE.
    Une séance annulée A EU LIEU puis a été effacée par l'opérateur ; une
    séance sans cotation n'a jamais existé. Les deux sortent des séries, mais
    seule la première a pu servir de référence de variation à quelqu'un.

    ⚠️ ET CE REGISTRE NE REMPLACE PAS `JOURS_FERIES_FIXES` : celui-là dit quels
    jours du calendrier sont fériés, celui-ci quelles DATES précises n'ont pas
    coté — y compris les fériés mobiles, que le calendrier lunaire rend
    impossibles à déduire d'une règle.

    Même prudence que `seance_annulee` sur les entrées nulles.
    """
    try:
        return date_iso[:10] in SEANCES_SANS_COTATION
    except (TypeError, IndexError):
        return False


def seance_annulee(date_iso: str) -> bool:
    """Vrai si cette séance a été annulée par l'opérateur après coup.

    ⚠️ Même prudence que `est_ferie_fixe` sur les entrées nulles : `date_iso`
    vaut None dès qu'un titre n'a pas de séance connue.
    """
    try:
        return date_iso[:10] in SEANCES_ANNULEES
    except (TypeError, IndexError):
        return False


def est_ferie_fixe(date_iso: str) -> bool:
    """Vrai si la date « AAAA-MM-JJ » tombe sur un férié à date fixe."""
    # ⚠️ `TypeError` fait partie des cas à absorber : `date_iso` vaut None dès
    # qu'un titre n'a pas de séance connue (`_meta.prix_asof` peut être nul), et
    # `None[:10]` lève TypeError et non AttributeError. Sans lui, un appel sur
    # un titre non coté faisait tomber le run entier. Trouvé par les tests.
    try:
        _, m, j = date_iso[:10].split("-")
        return (int(m), int(j)) in JOURS_FERIES_FIXES
    except (ValueError, AttributeError, TypeError):
        return False


def est_ferie_prevu(date_iso: str) -> bool:
    """Vrai si la Bourse prévoit d'être fermée : férié à date fixe, ou jour inscrit
    au calendrier annuel de l'opérateur (`CALENDRIER_BOURSE`, fêtes mobiles comprises).

    ⚠️ Une PRÉVISION : « mobile à un jour près ». À employer pour dire quelle séance
    attendre, jamais pour écarter un cours ou une bougie — pour cela,
    `est_ferie_fixe`, ou les registres de séances constatées."""
    if est_ferie_fixe(date_iso):
        return True
    d = str(date_iso or "")[:10]
    return d in CALENDRIER_BOURSE.get(d[:4], {}).get("jours", {})


# ─── Groupes de cotation et seuils statiques de variation ──────────────────
# Constaté sur pièce le 12/11/2026 (R11 : un fait réglementaire se constate,
# il ne se déduit pas d'une série de prix) :
#   · Décision AMMC DE/BO/03/2026 du 23/06/2026 — « La variation maximale […]
#     ne peut excéder […] 10% du cours de référence pour les titres de capital
#     dont la cotation est en mode continu ; 6% […] en mode fixing ; […] 20%
#     […] pendant les 5 premières séances qui suivent l'admission d'un titre
#     à la cote » (https://www.ammc.ma/fr/decisions/autres).
#   · Instruction de la Bourse IN-2026-001 « Seuils de réservation », en
#     vigueur le 26/06/2026, art. 1 : groupe 01 actions, continu, 10 % ;
#     groupe 03 actions, fixing, 6 %.
#   · Affectation de chaque titre : fiche instrument de la Bourse, ligne
#     « Cycle de négociation », relevée sur les 81 actions le 12/11/2026
#     (66 groupe 1, 15 groupe 3 ; le bulletin de la cote du 12/11 donne le même
#     décompte : 66 C, 15 F). Appariement par ISIN via ISIN_MAP. SAMIR (groupe
#     3) est hors de notre univers.
# ⚠️ L'affectation est « révisée au moins une fois par semestre » (Règlement
# général, art. 4.3.49) : à relever de nouveau à chaque révision. Un titre
# absent de ce registre est en groupe 1. Pièces conservées :
# datasets/pieces_reglementaires/ (index.json, sha256) ; le relevé des 81
# fiches est groupes_cotation_2026-11-12.json. Un test échoue quand le relevé
# a plus de six mois (tests/test_niveaux.py).
GROUPES_COTATION_RELEVE = "2026-11-12"
GROUPES_COTATION: dict = {
    # notre ticker : groupe   (code officiel quand il diffère)
    "AFM": 3, "AGM": 3, "BAL": 3, "DAR": 3,   # DAR = DRI
    "DIS": 3, "EQD": 3, "MGL": 3,             # MGL = MAB
    "MRL": 3,                                  # MRL = MLE
    "NEJ": 3, "OUL": 3, "PPM": 3,             # PPM = PRO
    "REB": 3, "SRM": 3, "UNI": 3,             # UNI = UMR
}
# Seuil statique, en % du cours de référence, par groupe (décision AMMC).
SEUILS_STATIQUES_PCT: dict = {1: 10.0, 3: 6.0}
CYCLE_GROUPE: dict = {1: "continu", 3: "fixing"}


def groupe_cotation(ticker: str) -> int:
    """Groupe de cotation du titre (1 par défaut)."""
    return GROUPES_COTATION.get(ticker, 1)


def seuil_statique_pct(ticker: str) -> float:
    """Seuil statique de variation du titre, en % du cours de référence."""
    return SEUILS_STATIQUES_PCT[groupe_cotation(ticker)]


# ─────────────────────────────────────────────────────────────────────────────
# Introductions en bourse — registre créé le 17/11/2026
# ─────────────────────────────────────────────────────────────────────────────
#
# ⚠️ Le plafond de variation n'est PAS ±10 % pendant les cinq premières séances
# d'une admission : il est de ±20 % (décision AMMC du 23/06/2026,
# datasets/pieces_reglementaires/). JET ENERGY a ouvert le 16/11 à 171,55 DH
# pour une référence de 143,00, soit +19,97 % — un cours réel que nos trois
# garde-fous R10 auraient remplacé par 0,00 % (R9 l'interdit). Comme pour R11,
# on ne relâche pas le contrôle : on porte le FAIT dans le registre, avec sa
# pièce, et le contrôle le consulte.
SEANCES_ADMISSION = 5
SEUIL_ADMISSION_PCT = 20.0
INTRODUCTIONS: dict = {
    "NRJ": {
        "date": "2026-11-16", "prix": 143.0, "actions": 13_125_000,
        "source": ("note d'opération visée par l'AMMC le 21/10/2026 (VI/EM/030/2026), "
                   "p. 17 (ISIN, ticker, date de 1ère cotation) et p. 37 (10 500 000 + "
                   "2 625 000 = 13 125 000 actions) ; avis de la Bourse de Casablanca "
                   "AV-2026-142 (prix 143,00 MAD) et AV-2026-144 (résultats)"),
        "url": "https://www.casablanca-bourse.com/sites/default/files/avis/2026-11/av-2026-142_fr.pdf",
        "piece": "datasets/pieces/NRJ/index.json",
    },
    # Laprophan : 4 105 500 actions nouvelles + 2 412 200 cédées, au prix de
    # 341,00 MAD (les salariés ont bénéficié d'une décote, à 273 MAD sur 329 700
    # actions de la cession). Recoupé : 6 517 700 × 341 − 329 700 × 68 =
    # 2 200 116 100 MAD, le montant alloué de l'avis AV-2026-145.
    # ⚠️ Première séance du 25/11 : 300,00 DH, soit −12,02 % sur 341 — au-delà
    # de ±10 %, dans le plafond de ±20 % : sans cette entrée, R10 publiait 0,00 %.
    "LPH": {
        "date": "2026-11-25", "prix": 341.0, "actions": 17_315_725,
        "source": ("note d'opération visée par l'AMMC le 28/10/2026 (VI/EM/033/2026), "
                   "p. 23 (ISIN), p. 24 (ticker, date de 1ère cotation, secteur) et "
                   "p. 50 (17 315 725 actions après l'opération) ; avis de la Bourse de "
                   "Casablanca AV-2026-137 (prix 341,00 MAD, ticker, date de cotation) "
                   "et AV-2026-145 (résultats : 6 517 700 actions attribuées)"),
        "url": "https://www.casablanca-bourse.com/sites/default/files/avis/2026-10/av-2026-137_fr.pdf",
        "piece": "datasets/pieces/LPH/index.json",
    },
    # Watec : 1 132 040 actions nouvelles + 1 937 362 cédées = 3 069 402, au prix
    # de 255,00 MAD, soit 782 697 510 MAD (le montant de l'opération, p. 17) ;
    # 4 500 000 + 1 132 040 = 5 632 040 actions après l'opération (p. 43, la
    # division du nominal de 100 à 10 MAD étant antérieure à la cotation).
    # INSCRITE AVANT la première cotation (24/12) : elle n'est pas dans la liste
    # écrite de TICKERS_ALL, `univers_au` l'y ajoute à sa date d'admission.
    "WTC": {
        "date": "2026-12-24", "prix": 255.0, "actions": 5_632_040,
        "source": ("note d'opération visée par l'AMMC le 07/12/2026 (VI/EM/036/2026), "
                   "p. 17 (prix, nombre d'actions offertes), p. 18 (ISIN, ticker, date de "
                   "cotation, secteur) et p. 43 (5 632 040 actions après l'opération) ; avis "
                   "de la Bourse de Casablanca AV-2026-153 du 08/12/2026, p. 1-2 (prix "
                   "255,00 MAD, ticker WTC, date de cotation 24/12/2026)"),
        "url": "https://www.casablanca-bourse.com/sites/default/files/avis/2026-12/av-2026-153_fr.pdf",
        "piece": "datasets/pieces/WTC/index.json",
    },
    # Label Vie Groupe (ex-Retail Holding) — ADMISSION À LA COTE le 15/12/2026
    # par cotation directe, en rémunération de l'apport de Label'Vie (fusion-
    # absorption, voir CONVERSIONS). C'est une admission au sens de la décision
    # AMMC du 23/06/2026 (« les 5 premières séances de bourse qui suivent
    # l'admission d'un titre à la cote ») : plafond de ±20 % pendant les cinq
    # séances du MARDI 15 au LUNDI 21/12 (15, 16, 17, 18 et 21 ; samedi 19 et
    # dimanche 20 ne sont pas des séances), ±10 % à partir du mardi 22/12.
    #
    # `prix` : le cours d'admission, « Dernier cours de clôture de Label'Vie
    # précédent sa suspension de cotation x 11/8 » (avis AV-2026-147, p. 1),
    # LU sur l'avis AV-2026-149 du 04/12/2026, p. 1 : « le prix ressort à
    # 5.019,00 MAD par action ». ⚠️ Ce n'est PAS le produit exact : 3 650 × 11/8
    # = 5 018,75 (clôture du 03/12, bulletin de la cote n° 224). La Bourse
    # arrondit ; 5 018,75 aurait faussé de 0,005 % la variation du 15/12 et tout
    # ce qui se compare au cours d'admission. Inscrit sur la pièce (R11).
    #
    # ⚠️ `actions` : 2 225 131 = nombre d'actions COMPOSANT LE CAPITAL après
    # l'opération (prospectus p. 21 et p. 25 ; prospectus de fusion p. 26). La
    # Bourse, elle, n'« admet » que les 1 056 736 actions nouvelles (avis p. 1,
    # prospectus p. 14 et p. 17), « totalement assimilables aux actions
    # existantes » (p. 21). Le nombre que la Bourse retiendra pour la
    # capitalisation n'est PAS établi : à relire sur sa fiche le 15/12.
    "LBG": {
        "date": "2026-12-15", "prix": 5019.0, "actions": 2_225_131,
        "prix_formule": "dernière clôture de Label'Vie avant suspension (séance du 03/12/2026) × 11/8",
        "actions_admises": 1_056_736,
        "source": ("prospectus visé par l'AMMC le 26/11/2026 (VI/EM/035/2026), p. 14 (8 actions "
                   "Retail Holding pour 11 Label'Vie, 1 056 736 actions admises, formule du cours "
                   "d'admission), p. 15 (ISIN), p. 17 (ticker LBG, admission le 15/12/2026, secteur "
                   "Distributeurs), p. 21 et p. 25 (1 168 395 → 2 225 131 actions) ; avis de la Bourse "
                   "de Casablanca AV-2026-147 du 27/11/2026, p. 1-2 ; avis AV-2026-149 du 04/12/2026, "
                   "p. 1 (cours d'admission 5 019,00 MAD)"),
        "url": "https://www.casablanca-bourse.com/sites/default/files/avis/2026-12/av-2026-149_fr.pdf",
        "piece": "datasets/pieces/LBV/index.json",
        "prix_sha256": "5cb94d560592d84d7f2e16a985fae85c1a975e06c27e39c465c2a339c01ce53e",
        "prix_citation": {"page": 1, "texte": "le prix ressort à 5.019,00 MAD par action."},
    },
}


def seances_depuis_introduction(ticker: str, seance: str) -> int | None:
    """Rang de `seance` parmi les séances du titre depuis son introduction (1 =
    jour de la première cotation), en jours ouvrés hors fériés prévus.
    None si le titre n'est pas au registre ou si `seance` précède l'admission."""
    e = INTRODUCTIONS.get(ticker)
    if not e or not seance or str(seance)[:10] < e["date"]:
        return None
    from datetime import date, timedelta
    d, fin, n = date.fromisoformat(e["date"]), date.fromisoformat(str(seance)[:10]), 0
    while d <= fin:
        if d.weekday() < 5 and not est_ferie_prevu(d.isoformat()):
            n += 1
        d += timedelta(days=1)
    return n


def plafond_variation_pct(ticker: str, seance: str | None = None) -> float:
    """Plafond de variation d'une séance (R10) : 20 % pendant les cinq premières
    séances d'une introduction inscrite au registre, 10 % sinon."""
    rang = seances_depuis_introduction(ticker, seance) if seance else None
    if rang is not None and rang <= SEANCES_ADMISSION:
        return SEUIL_ADMISSION_PCT
    return 10.0


SPLITS: dict = {
    # Managem : VN 100 → VN 10 le 27/07/2026. Actions 11 864 676 → 118 646 760.
    # Nouvel ISIN MA0000012866 (ancien MA0000011058 radié).
    "MNG": [{"date": "2026-07-27", "ratio": 10}],

    # Sothema : VN 50 → VN 10 le 05/05/2026. Actions ×5 : 7 606 728 → 38 033 640
    # (capital 380 336 400 DH, Sothema_RFA_2025.pdf p.66 et CP_Sothema_post_AGE_25_03.pdf).
    # ⚠️ Corrigé le 09/11/2026 : ce commentaire écrivait « ×5 → 38 309 500 ». Les
    # 38 309 500 actions d'aujourd'hui sont 38 033 640 + 275 860 actions d'une
    # augmentation de capital de 80 MMAD au premier semestre 2026 (Sothema_S1_26.pdf
    # p.2) — une émission en numéraire, PAS un effet du split ; le communiqué
    # post-AGE mêle lui-même les deux nombres (38 309 500 actions pour un capital
    # de 380 336 400 MAD).
    # AGE du 25/03/2026. Ajouté le 08/09/2026 — le split avait été appliqué à
    # la main dans `bpa.json` et dans les chandelles, mais JAMAIS déclaré ici.
    # ⚠️ Sans cette entrée, un re-téléchargement complet de l'historique
    # réintroduisait des cours pré-split : c'est exactement le défaut du 01/08
    # sur Managem, « l'ajustement split ne tenait qu'un run ». Sothema était
    # juste par chance, pas par construction.
    # ⚠️ Les chandelles stockées sont DÉJÀ ajustées (aucune rupture détectée le
    # 08/09). `adjust_splits()` ne s'applique qu'aux séries fraîchement
    # téléchargées, avant fusion : aucun risque de double division.
    # ⚠️ ISIN À TRANCHER : la presse donne MA0000012833 comme code POST-split,
    # ce que porte notre ISIN_MAP ; le référentiel Maroclear des valeurs
    # actives, relevé le 05/09, donne MA0000012502. Les deux ne peuvent pas
    # être vrais. Ne rien changer sans recoupement — R2.
    "SOT": [{"date": "2026-05-05", "ratio": 5}],

    # Bank of Africa — ATTRIBUTION GRATUITE d'1 action pour 43, droit détaché le
    # 22/10/2026, établie sur pièce le 09/11/2026 et DÉCLARÉE ICI le 13/11/2026.
    # Pièces (Bourse de Casablanca, datasets/pieces/BOA/index.json) : avis
    # AV-2026-131 du 15/10/2026 (« Date de détachement 22/10/2026 », « ajustement
    # du cours de l'instrument ») et AV-2026-136 du 29/10/2026 (220.281.881 titres
    # avant, 225.404.715 après). Au sens de R11 c'est un fait de même nature qu'un
    # split : le nombre d'actions change, la série est rétro-ajustée.
    # Ratio = 225 404 715 / 220 281 881 = 1,0232558119 (1 + 1/43 au milliardième
    # près). Clôture du 21/10 : 180,00 → 175,91 ; référence servie le 22/10 :
    # 175,90 (arrondi de la Bourse).
    # ⚠️ `pipeline/candles/BOA.json` a été ajusté UNE FOIS, à la main, le 13/11/2026
    # (829 séances antérieures au 22/10, cours ÷ ratio arrondis au centime, volumes
    # inchangés — même convention que MNG). Ne pas le refaire.
    # ⚠️ L'attribution de 2025 (1 pour 48) n'est PAS déclarée : date de
    # détachement non lue sur pièce. La série garde donc une fausse marche
    # d'environ −2 % à cette date, inconnue.
    "BOA": [{"date": "2026-10-22", "ratio": 1.0232558119476018,  # = 225 404 715 / 220 281 881
             "nature": "attribution", "parite": "1 action nouvelle pour 43 détenues",
             "source": "Bourse de Casablanca, avis AV-2026-131 du 15/10/2026 (date de détachement) "
                       "et AV-2026-136 du 29/10/2026 (220 281 881 titres avant, 225 404 715 après)",
             "url": "https://www.casablanca-bourse.com/sites/default/files/avis/2026-10/av-2026-136_fr.pdf",
             "piece": "datasets/pieces/BOA/av-2026-136_fr.pdf",
             "sha256": "f53d28f2416b138c2e24bf31669c3eeb59a3477c77776914017f67416a98c7df"}],
}


# ─────────────────────────────────────────────────────────────────────────────
# Suspensions de cotation
# ─────────────────────────────────────────────────────────────────────────────
#
# Ouvert le 09/09/2026, après CMT.
#
# CE QUE LE MOTEUR NE SAVAIT PAS FAIRE
# ────────────────────────────────────
# Un titre suspendu ne cote plus. La source, elle, continue de rediffuser le
# dernier cours connu, estampillé du jour. Le moteur y voyait donc une séance
# normale à variation nulle : il a écrit 28 chandelles fantômes sur CMT, du
# 17/07 au 01/09, toutes à 4 350 DH et volume zéro — et il a publié dessus un
# signal **ACHETER ★★** sur un instrument que personne n'a le droit d'acheter.
#
# POURQUOI LES GARDE-FOUS EXISTANTS N'ONT PAS SUFFI
# ─────────────────────────────────────────────────
# Trois s'en sont approchés sans conclure :
#   · R9 (chg=0 ET vol=0) a bien reconnu la donnée comme stale — c'est même
#     exactement sa signature — mais « stale » veut dire « pas rafraîchi », pas
#     « ne cote plus ». Le titre était marqué stale ET portait un signal.
#   · le plafond de liquidité du 01/09 a ramené la confiance à 2, parce que le
#     volume médian est nul. Mais le garde-fou d'affichage se déclenche à 1.
#   · l'étape 6c refuse d'écrire une bougie depuis un prix stale — elle a bien
#     joué ; les 28 bougies viennent d'avant, quand la source datait encore le
#     cours du jour.
# Aucun ne pouvait conclure, parce qu'aucun ne dispose de l'information : la
# suspension est un FAIT JURIDIQUE publié par le régulateur, pas une propriété
# statistique de la série. Elle ne se déduit pas des cours — un titre suspendu
# et un titre simplement illiquide produisent exactement les mêmes nombres.
# D'où ce registre, tenu à la main comme SPLITS, et sourcé.
#
# ⚠️ Une suspension a une FIN, et elle n'est pas connue d'avance. Laisser
# `reprise` à None signifie « toujours suspendu ». À relire à chaque avis AMMC.
COTATION_AU_FIXING: dict = {
    # ⚠️ Inscrit le 03/10/2026, sur pièce. Les titres peu liquides ne cotent
    # pas en continu (09h30-15h30) mais au FIXING de 14h30 : un seul prix par
    # séance, donc ouverture = plus haut = plus bas = clôture. Les figures qui
    # lisent les mèches (marteau, avalement, doji) et l'amplitude des séances
    # (ATR) n'y ont pas de sens.
    #
    # ⚠️ LE MODE CHANGE DANS LE TEMPS : la Bourse reclasse selon la liquidité.
    # Mesuré dans nos chandelles (part des séances plates, O=H=B=C) :
    #   SRM  continu jusqu'en juillet 2026, fixing depuis août (18/18)
    #   EQD  fixing depuis février 2026 environ
    #   AFM  fixing depuis février 2026 environ
    #   SLM  fixing d'août 2025 à juin 2026, REVENU en continu en juillet 2026
    # Cette liste n'établit donc le mode que pour la séance qu'elle date. Pour
    # l'historique, c'est la bougie elle-même qui dit si elle porte des
    # extrêmes réels — jamais cette liste appliquée à reculons.
    "seance": "2026-10-02",
    "source": ("CDG Capital Bourse, « Indices du samedi 3 octobre 2026 » "
               "(séance du vendredi 02/10, transactions horodatées 14:30-14:32), "
               "sha256 5ae9c28a…, fourni par Abd Moutalib"),
    # Nos tickers. Codes officiels du bulletin : AFM AGM BAL DIS DLM DRI EQD
    # MAB MLE NEJ OUL PRO REB SAM SRM UMR. SAM (Samir) est hors univers.
    "tickers": ["AFM", "AGM", "BAL", "DIS", "DLM", "DAR", "EQD", "MGL",
                "MRL", "NEJ", "OUL", "PPM", "REB", "SRM", "UNI"],
}


SUSPENSIONS: dict = {
    # Diac Salaf — société de financement EN LIQUIDATION JUDICIAIRE.
    # ⚠️ Inscrit le 03/10/2026. Abd Moutalib : « sous liquidation judiciaire
    # depuis 2013 » — le jugement n'a pas encore été lu, la date de 2013 reste
    # donc une déclaration. Ce qui est ÉTABLI sur pièce : l'export « Cours » de
    # l'opérateur (casablanca-bourse.com, 03/10/2023 → 02/10/2026, sha256
    # 5f5c0167…, datasets/historiques_importes/DIS.json) ne compte AUCUNE
    # transaction en trois ans ; sa seule ligne cotée est la séance annulée du
    # 17/09/2026, à 0 titre. Le terminal publiait pourtant 26,25 DH, une note
    # de 5,0 et le signal ATTENDRE : un titre qui ne cote pas n'a ni signal ni
    # note. La suspension court depuis la première date de la pièce.
    "DIS": [{
        "depuis": "2023-10-03",
        "motif": "liquidation judiciaire (depuis 2013 selon Abd Moutalib, jugement non lu) — aucune transaction",
        "source": "casablanca-bourse.com, export « Cours » 03/10/2023 → 02/10/2026 : 0 titre échangé, 0 transaction",
        "url": "datasets/historiques_importes/DIS.json",
    }],
    # Delattre Levivier Maroc — EN LIQUIDATION.
    # ⚠️ Inscrit le 03/10/2026. Abd Moutalib : « suspendu depuis le 09/01/2023,
    # liquidation » — date déclarée, pièce juridique non lue. Ce qui est ÉTABLI
    # sur pièce : l'export « Cours » de l'opérateur (04/10/2023 → 02/10/2026,
    # sha256 ecba3872…, datasets/historiques_importes/DLM.json) ne compte AUCUNE
    # transaction en trois ans. Même traitement que DIS : la suspension court
    # depuis la première date de la pièce, pas depuis la date déclarée.
    "DLM": [{
        "depuis": "2023-10-04",
        "motif": "liquidation (suspendu depuis le 09/01/2023 selon Abd Moutalib, pièce non lue) — aucune transaction",
        "source": "casablanca-bourse.com, export « Cours » 04/10/2023 → 02/10/2026 : 0 titre échangé, 0 transaction",
        "url": "datasets/historiques_importes/DLM.json",
    }],
    # Compagnie Minière de Touissit — MASI 1.
    # OPA obligatoire d'AYRAD GROUP LIMITED, OSEAD Fund, OSEAD MAROC MINING et
    # la CIMR agissant de concert, déposée le 16/07/2026 après le franchissement
    # du seuil de 40 % des droits de vote (pacte d'actionnaires du 13/07/2026).
    # L'AMMC a demandé la suspension à la Bourse le 17/07 — avis DO/EM/07/2026.
    "CMT": [{
        "depuis": "2026-07-17",
        # ⚠️ REPRISE CONSTATÉE, PAS SUPPOSÉE. Le bulletin « Indices du mercredi
        # 16 septembre 2026 » de CDG Capital Bourse — sha256
        # 55f7c0790efc62435f45fa4ad63e83e1c471b9e033f4c935593df7fcefdb4a97 —
        # cote CMT à 2 438,00, +9,97 %, 1 titre échangé à 15:30:00. Les
        # bulletins des 14 et 15/09 la donnaient encore entièrement à zéro :
        # la reprise a donc eu lieu CE jour-là.
        #
        # ⚠️ LE COURS DE RÉFÉRENCE A ÉTÉ REMIS À ZÉRO PAR L'OPÉRATEUR. Le
        # +9,97 % implique une veille à 2 216,97, alors que la dernière séance
        # cotée du 16/07 fermait à 4 350. Ce n'est PAS un split et la série
        # historique ne doit pas être ajustée : c'est une reprise après OPA,
        # avec une nouvelle référence fixée par la Bourse.
        "reprise": "2026-09-16",
        "reprise_source": ("bulletin CDG « Indices du mercredi 16 septembre 2026 », "
                           "sha256 55f7c079…, CMT 2 438,00 +9,97 % à 15:30:00"),
        "cours_de_reprise": 2438.0,
        "reference_impliquee": 2217.0,
        # ⚠️ CHIFFRE LU CHEZ LE RÉGULATEUR, PLUS DÉDUIT D'UN BULLETIN.
        # Il valait 2216.97, obtenu en divisant le cours de reprise par sa
        # variation (2 438 ÷ 1,0997). La décision AMMC DO/EM/010/2026 du
        # 15/09/2026 fixe le prix de l'offre à 2 217 MAD exactement :
        # moyenne à parts égales du cours moyen pondéré 12 mois (2 523) et
        # de la transaction de référence (1 910). La variation publiée est
        # la même dans les deux cas — +9,97 % — mais un nombre déduit n'a
        # pas le statut d'un nombre établi par l'autorité.
        "reference_source": "AMMC, décision de recevabilité DO/EM/010/2026 du 15/09/2026, section 4 : cours moyen pondéré 12 mois 2 523 MAD (50 %) + transaction de référence 1 910 MAD (50 %) = 2 217 MAD",
        "reference_piece": "datasets/pieces_ammc/AMMC_recevabilite_OPA_CMT_2026-09-15.pdf",
        "reference_piece_sha256": "8240a798df3c4ef0d2c144e527beec377ce006ff19922181d1cd22ec15c028fa",
        "motif": "OPA obligatoire (Ayrad / OSEAD / CIMR)",
        "source": "AMMC, avis de dépôt DO/EM/07/2026 du 17/07/2026",
        "url": "https://www.ammc.ma/sites/default/files/OPA_Avis%20d%C3%A9p%C3%B4t_CMT_%20FR.pdf",
        # Dernière séance portant un VOLUME réel : 67 515 titres échangés.
        # ⚠️ La source diffuse depuis le 17/07 un cours de 4 350 DH, que le
        # moteur a recopié en 28 bougies à volume nul. On ne sait pas trancher
        # entre un dernier échange réel le matin du 17 avant la suspension et
        # un simple cours de référence : aucune de ces 28 lignes ne porte de
        # volume, et le bulletin CDG donne le titre entièrement à zéro. Le
        # chiffre est donc consigné tel qu'observé, sans lui prêter un sens
        # qu'aucune source ne confirme.
        "dernier_cours_cote": {"date": "2026-07-16", "valeur": 4501.0, "volume": 67515},
        "cours_diffuse_depuis_suspension": 4350.0,
    }],
    # Managem — MASI 1. Inscrit le 03/11/2026.
    # Suspension À LA DEMANDE DE L'AMMC (sollicitée par l'émetteur, d'après son
    # communiqué), « en attente de publication d'informations importantes »,
    # après des rumeurs nées de la révision annuelle du MASI entrée en vigueur
    # le 29/10 (avis AV-2026-133), reportée le 30/10 (AV-2026-139).
    #
    # ⚠️ CE N'EST PAS UNE OPÉRATION SUR CAPITAL (R11). Les deux avis de la
    # Bourse sont des « Suspension de cotation » / « Reprise de cotation », sans
    # nouvelle référence de cours ; le communiqué de Managem du 02/11 déclare
    # « aucun événement significatif ». Le nombre d'actions reste 118 646 760
    # (liste officielle des émetteurs, datasets/bourse_emetteurs.json,
    # 20/10/2026 ; SPLITS n'a que le split du 27/07). Pas de
    # `reference_impliquee` : le jour de la reprise, la variation se calcule
    # sur la dernière clôture cotée (29/10, 1 490 DH) et R10 s'applique telle
    # quelle.
    #
    # Constaté dans nos données : dernière bougie au 29/10 (5 297 titres),
    # aucune au 30/10 ni au 02/11 alors que le marché a coté ces deux jours ;
    # bulletin CDG « Indices du lundi 2 novembre 2026 » (séance du 02/11,
    # 65/65 cours concordants avec nos chandelles, sha256 8f7ed5ee…) : ligne
    # MNG entièrement à zéro.
    "MNG": [{
        "depuis": "2026-10-30",
        "motif": ("suspension à la demande de l'AMMC, en attente de publication "
                  "d'informations importantes (rumeurs après la révision du MASI)"),
        "source": "Bourse de Casablanca, avis n° AV-2026-138 du 30/10/2026",
        "url": "https://www.casablanca-bourse.com/sites/default/files/avis/2026-10/av-2026-138_fr.pdf",
        "piece": "datasets/pieces_ammc/BVC_avis_AV-2026-138_suspension_MNG_2026-10-30.pdf",
        "piece_sha256": "5afdead8a83d2a766eb274c2e1b15fa8b314d9424462dcdbbb757ef16bc5f471",
        "citations": [
            {"page": 1, "texte": "Suite à la demande de l''Autorité Marocaine du Marché des Capitaux, "
                                 "la cotation des titres de capital de la société MANAGEM est suspendue "
                                 "à partir du 30/10/2026 , et ce en attente de publication "
                                 "d''informations importantes."},
        ],
        # ⚠️ REPRISE ÉTABLIE SUR PIÈCE (avis de la Bourse du 03/11) ET
        # CONSTATÉE : data.json du 03/11 à 11h55 (source CDG) cote MNG à
        # 1 390 DH, −6,71 % sur la clôture du 29/10, 60 394 titres ; bougie du
        # 03/11 écrite (o 1 343, h 1 430). Séance en cours à l'inscription :
        # pas de `cours_de_reprise` tant qu'elle n'est pas close.
        #
        # Pas de `reference_impliquee` → pas d'abstention de reprise ni de
        # relance de la fenêtre de risque (règle du 03/11/2026,
        # `derniere_reprise_remise_a_neuf`) : signal et indicateurs reviennent
        # dès la reprise.
        "reprise": "2026-11-03",
        "reprise_source": "Bourse de Casablanca, avis n° AV-2026-141 du 03/11/2026",
        "reprise_url": "https://www.casablanca-bourse.com/sites/default/files/avis/2026-11/av-2026-141_fr-002%29.pdf",
        "reprise_piece": "datasets/pieces_ammc/BVC_avis_AV-2026-141_reprise_MNG_2026-11-03.pdf",
        "reprise_piece_sha256": "81386279f13c6d9637c4bd87eaa9d89fbf9c0ff6745ecdb053e8538226d5198a",
        "reprise_citations": [
            {"page": 1, "texte": "Suite à la demande de l''Autorité Marocaine du Marché des Capitaux, "
                                 "la cotation des titres de capital de MANAGEM reprend le 03/11/2026."},
        ],
        # Le communiqué de l'émetteur, référencé par l'AMMC (copie identique,
        # même sha256, sur casablanca-bourse.com/sites/default/files/pemetteur/2026-11/cp_managem_02_11_26.pdf).
        "communique": "Managem, communiqué de presse du 02/11/2026",
        "communique_url": "https://www.ammc.ma/sites/default/files/CP_Managem_02_11_26.pdf",
        "communique_piece": "datasets/pieces_ammc/AMMC_CP_Managem_2026-11-02.pdf",
        "communique_piece_sha256": "39c01b2afa1c524d521dfce9fc811a8fb6a295a08aef2338c612e5960feef1b2",
        "communique_citations": [
            {"page": 1, "texte": "Managem a sollicité la suspension de la cotation de son titre "
                                 "à compter du 30 octobre 2026 inclus."},
            {"page": 1, "texte": "aucun événement significatif susceptible d'avoir une incidence sur "
                                 "le cours de son titre n’est intervenu ou n'a été porté à sa connaissance."},
            {"page": 1, "texte": "Managem a par ailleurs demandé la reprise de la cotation de son titre "
                                 "à compter du mardi 3 novembre 2026, dès l'ouverture de la séance."},
        ],
        "dernier_cours_cote": {"date": "2026-10-29", "valeur": 1490.0, "volume": 5297},
    }],
    # Label'Vie — inscrit le 01/12/2026, AVANT la date d'effet (accord d'Abd
    # Moutalib du 01/12 : « Ok fais le nécessaire »).
    # Fusion-absorption de Label'Vie par Retail Holding et introduction de
    # celle-ci (« LABEL VIE GROUPE », ticker LBG) : la cotation de Label'Vie est
    # suspendue le 04/12/2026 pour que les teneurs de compte arrêtent les
    # positions à convertir (8 actions Retail Holding pour 11 Label'Vie).
    #
    # ⚠️ SUSPENSION DATÉE DANS LE FUTUR. `est_suspendu` ne la voit qu'à partir
    # du 04/12 (borne incluse) ; les 01, 02 et 03/12, LBV cote normalement
    # (tests/test_suspension_lbv.py, contrôle négatif et positif).
    #
    # ⚠️ PAS DE REPRISE : Label'Vie est radiée de la cote le 15/12/2026 (même
    # avis, étape 7). Le passage à Label Vie Groupe relève d'une autre PR
    # (branche `registre/lbv-vers-label-vie-groupe`).
    #
    # Dernière séance cotée : 03/12/2026, inscrite le 04/12 après recoupement
    # au bulletin officiel de la cote (voir `dernier_cours_cote`). C'est la
    # clôture qui fixe le cours d'admission de LBG (× 11/8, arrondi par la
    # Bourse : 5 019,00 MAD, avis AV-2026-149 — registre INTRODUCTIONS).
    #
    # Pièces (PDF non commités) : datasets/pieces/LBV/index.json.
    "LBV": [{
        "depuis": "2026-12-04",
        "motif": ("fusion-absorption de Label'Vie par Retail Holding (« Label Vie Groupe », LBG) : "
                  "suspension pour l'arrêté des positions à convertir, à raison de 8 actions "
                  "Retail Holding pour 11 actions Label'Vie ; radiation de Label'Vie le 15/12/2026"),
        "source": ("Bourse de Casablanca, avis n° AV-2026-147 du 27/11/2026, p. 2 (calendrier, étape 3 : "
                   "04/12/2026) ; prospectus visé par l'AMMC le 26/11/2026 (VI/EM/035/2026), p. 1 et p. 30"),
        "url": "https://www.casablanca-bourse.com/sites/default/files/avis/2026-11/av-2026-147_fr.pdf",
        "piece": "datasets/pieces/LBV/index.json",
        "sha256": "d5c545f7f4059ad194895c157f1fde42dcf8e8393383d0f110005eb61a8e3004",
        "citations": [
            {"page": 2, "texte": "- Suspension de la cotation des titres de Label'Vie."},
            {"page": 2, "texte": "- Radiation des actions Label'Vie de la cote de la Bourse de Casablanca"},
        ],
        "prospectus": "AMMC, prospectus d'introduction en bourse de Retail Holding, visa VI/EM/035/2026 du 26/11/2026",
        "prospectus_url": "https://www.casablanca-bourse.com/sites/default/files/pemetteur/2026-11/retail-holding_ipo_035_2026.pdf",
        "prospectus_sha256": "be4645692e9e88a34bb518365109fc5ca0d764b50189f2020728812002c14624",
        "prospectus_citations": [
            {"page": 1, "texte": "Date de suspension de cotation du titre 4 décembre 2026 Label'Vie"},
            {"page": 14, "texte": "à raison de 8 actions Retail Holding pour 11 actions Label'Vie."},
        ],
        # Séance du 03/12/2026 : nos chandelles (o 3 631, h 3 690, l 3 630,
        # c 3 650, v 1 317) recoupées au centime et au titre près sur le
        # bulletin de la cote de la Bourse de Casablanca n° 224 : p. 1, ligne
        # LABEL VIE (ouverture, clôture, extrêmes, référence de la séance
        # suivante 3 650,00) ; p. 11, « Physionomie des transactions » —
        # 13 lignes de prix, 1 317 titres, 4 818 915,00 MAD, 97 contrats.
        "dernier_cours_cote": {"date": "2026-12-03", "valeur": 3650.0, "volume": 1317},
        "dernier_cours_source": ("Bourse de Casablanca, bulletin de la cote n° 224, séance du "
                                 "03/12/2026, p. 1 (cours du jour) et p. 11 (physionomie des transactions)"),
        "dernier_cours_url": "https://www.casablanca-bourse.com/sites/default/files/bulletins/2026-12/fr/BCFR_20261203.pdf",
        "dernier_cours_sha256": "35340709d61e7506f7de47fb7d7559ecc2edc890a0594a9e56631d55aac70ef6",
        "dernier_cours_citations": [
            {"page": 1, "texte": "2 893 957 100 DIS C 120,00 2025 01/07/26 3 650,00 03/12/26 3 650,00 "
                                 "MA0000011801 LABEL VIE 3 631,00 3 650,00 3 690,00 3 630,00"},
        ],
    }],
    # BMCI — inscrit le 04/12/2026, jour de la suspension (accord d'Abd
    # Moutalib relayé le 04/12). Suspension À LA DEMANDE DE L'AMMC (loi 26-03,
    # art. 30), « suite au dépôt d'un projet d'offre publique » (avis
    # AV-2026-150, p. 1). Pas de reprise connue : à relire à chaque avis.
    #
    # ⚠️ L'AVIS NE NOMME NI L'INITIATEUR NI LE PRIX. Ce qui est établi ailleurs,
    # sur pièce, et seulement cela (communiqué de la BMCI publié par l'AMMC,
    # CP_BMCI_acquisition_Holmarcom.pdf, p. 1, sha256 6941809c…) :
    #   · le 30/11/2026, Holmarcom Finance Company (HFC) a acquis sur le marché de
    #     blocs les 66,74 % du groupe BNP Paribas « sur la base d'un prix de
    #     672,10 dirhams par action » — prix de la CESSION DE BLOCS, pas un prix
    #     d'offre ;
    #   · HFC, de concert avec AtlantaSanad (8,38 %), « procédera au dépôt d'une
    #     offre publique d'achat obligatoire » sur les actions qu'elles ne
    #     détiennent pas.
    # Le prix, le nombre de titres visés et la période de l'offre ne sont PAS
    # établis : pas d'entrée OFFRES_PUBLIQUES tant que le visa et l'avis de la
    # Bourse ne les fixent pas (R11).
    #
    # ⚠️ CE N'EST PAS UNE OPÉRATION SUR CAPITAL : pas de `reference_impliquee`.
    # À la reprise, sauf pièce contraire, la variation se calcule sur la
    # dernière clôture cotée (règle MNG du 03/11).
    #
    # Pièces (PDF non commités) : datasets/pieces/BMC/index.json.
    "BMC": [{
        "depuis": "2026-12-04",
        "motif": "dépôt d'un projet d'offre publique — suspension à la demande de l'AMMC",
        "source": "Bourse de Casablanca, avis n° AV-2026-150 du 04/12/2026, p. 1",
        "url": "https://www.casablanca-bourse.com/sites/default/files/avis/2026-12/av-2026-150_fr.pdf",
        "piece": "datasets/pieces/BMC/index.json",
        "sha256": "addefd7b6e8b47e37973068e8dc4f93a05626ebcf8a324e55f3d767f1fc511fb",
        "citations": [
            {"page": 1, "texte": "Suite à la demande de l''Autorité Marocaine du Marché des Capitaux, la cotation "
                                 "des titres de capital de BANQUE MAROCAINE POUR LE COMMERCE ET L''INDUSTRIE est "
                                 "suspendue à partir du 04/12/2026, et ce suite au dépôt d''un projet d''offre "
                                 "publique."},
        ],
        "communique": "BMCI, communiqué de presse du 30/11/2026 (publié par l'AMMC)",
        "communique_url": "https://www.ammc.ma/sites/default/files/CP_BMCI_acquisition_Holmarcom.pdf",
        "communique_sha256": "6941809cfd8034b05ff436181f5ee054db2b2019b821ec60e2504ee3f5ab16a6",
        "communique_citations": [
            {"page": 1, "texte": "représentant 66,74 % des actions et des droits de vote de la BMCI, sur la base "
                                 "d'un prix de 672,10 dirhams par action"},
            {"page": 1, "texte": "agissant de concert avec AtlantaSanad qui détient 8,38% du capital social et des "
                                 "droits de vote de la BMCI et qui appartient au groupe HFC"},
            {"page": 1, "texte": "procédera au dépôt d'une offre publique d'achat obligatoire visant les actions de "
                                 "la BMCI que les deux entités ne détiennent pas."},
        ],
        # Séance du 03/12/2026 : nos chandelles (o 605, h 620, l 605, c 620,
        # v 55) recoupées au bulletin de la cote n° 224 : p. 1, ligne BMCI
        # (ouverture, clôture, extrêmes, référence de la séance suivante
        # 620,00) ; p. 7, physionomie des transactions — 6 lignes de prix,
        # 55 titres, 33 623,00 MAD, 14 contrats.
        "dernier_cours_cote": {"date": "2026-12-03", "valeur": 620.0, "volume": 55},
        "dernier_cours_source": ("Bourse de Casablanca, bulletin de la cote n° 224, séance du "
                                 "03/12/2026, p. 1 (cours du jour) et p. 7 (physionomie des transactions)"),
        "dernier_cours_url": "https://www.casablanca-bourse.com/sites/default/files/bulletins/2026-12/fr/BCFR_20261203.pdf",
        "dernier_cours_sha256": "35340709d61e7506f7de47fb7d7559ecc2edc890a0594a9e56631d55aac70ef6",
        "dernier_cours_citations": [
            {"page": 1, "texte": "13 279 286 100 BAN C 14,00 2025 17/07/26 620,00 03/12/26 620,00 "
                                 "MA0000010811 BMCI 605,00 620,00 620,00 605,00"},
        ],
    }],
}


# ⚠️ OFFRES PUBLIQUES EN COURS — registre créé le 29/10/2026.
#
# Une offre publique est un FAIT JURIDIQUE (R11) : un prix, une période, des
# initiateurs, fixés par un visa de l'AMMC et un avis de la Bourse. Aucune série
# de prix ne la porte, et aucune note ne la voit : CMT sortait n°1 du classement
# à ~3 800 DH alors qu'une OPA obligatoire à 2 217 DH allait s'ouvrir, et
# l'information ne paraissait que dans le fil d'actualités de la fiche.
#
# Publié dans `_meta.offre_publique` ; AUCUN effet sur la note ni sur le signal
# (le registre n'est lu que pour `_meta`). C'est une information affichée, pas
# une correction de la note.
#
# Ne s'inscrit qu'une offre dont la PÉRIODE est établie sur pièce. Le calendrier
# annoncé ailleurs (audit externe, presse) ne suffit pas : la recevabilité du
# 15/09 disait « calendrier définitif fixé ultérieurement ». Il l'a été le
# 26/10 (visa) et publié le 27/10 (avis de la Bourse) — les deux pièces sont
# relues et citées ci-dessous.
#
# Champs : nature, initiateurs, prix (MAD), titres_vises, part_capital_pct,
# ouverture / cloture (période d'offre, bornes INCLUSES), resultats (avis de
# résultat de la Bourse), reglement_livraison, maintien_cote, visa, avis_bourse,
# pieces (fichier local, url, sha256, citations page par page).
#
# L'entrée est publiée jusqu'au règlement-livraison inclus, puis disparaît : une
# offre réglée n'est plus une offre en cours (son résultat relèvera d'une autre
# pièce, l'avis de résultat).
OFFRES_PUBLIQUES: dict = {
    "CMT": {
        "nature": "Offre publique d'achat obligatoire",
        # Loi 26-03 art. 18 : pacte d'actionnaires du 13/07/2026 portant les
        # initiateurs au-delà de 40 % des droits de vote (voir SUSPENSIONS).
        "initiateurs": "Ayrad Group Limited, Osead Fund, Ayrad Maroc (ex-Osead Maroc Mining) "
                       "et la Caisse Interprofessionnelle Marocaine de Retraite (CIMR)",
        "prix": 2217.0,
        "titres_vises": 611898,
        # 611 898 ÷ 1 681 233 = 36,396 % — le total d'actions de la recevabilité
        # du 15/09 et de pipeline/faits_financiers.json.
        "part_capital_pct": 36.40,
        "ouverture": "2026-11-03",
        "cloture": "2026-11-17",
        "resultats": "2026-11-26",
        "reglement_livraison": "2026-12-01",
        "maintien_cote": True,
        "visa": "VI/EM/032/2026 du 26/10/2026",
        "avis_bourse": "AV-2026-134 du 27/10/2026",
        "pieces": [
            {
                "fichier": "datasets/pieces_ammc/AMMC_note_information_OPA_CMT_VI-EM-032-2026_2026-10-26.pdf",
                "url": "https://www.ammc.ma/sites/default/files/NI_CMT_OPA_032_2026.pdf",
                # Copie identique, octet pour octet, sur le site de la Bourse :
                # casablanca-bourse.com/sites/default/files/pemetteur/2026-10/ni_cmt_opa_032_2026.pdf
                "sha256": "3d6fcce6cedc03992b2e42b0835594ef1b4a1a9634c95fe2bb9e298c3cff5123",
                "titre": "Note d'information visée par l'AMMC (87 pages)",
                "citations": [
                    {"page": 1, "texte": "NOMBRE D'ACTIONS VISEES 611 898 ACTIONS ORDINAIRES"},
                    {"page": 1, "texte": "PRIX PAR ACTION 2 217 MAD"},
                    {"page": 1, "texte": "DUREE DE L'OFFRE DU 3 AU 17 NOVEMBRE 2026 INCLUS"},
                    {"page": 1, "texte": "l'original de la présente note d'information a été visé par l'AMMC "
                                         "en date du 26 octobre 2026 sous la référence VI/EM/032/2026."},
                    {"page": 41, "texte": "L'Offre portera sur une durée de 10 jours de bourse, du 3 au "
                                          "17 novembre 2026 inclus."},
                    {"page": 80, "texte": "Les Initiateurs ont l'intention de maintenir la Société à la cote "
                                          "de la Bourse des Valeurs de Casablanca."},
                ],
            },
            {
                "fichier": "datasets/pieces_ammc/BVC_avis_AV-2026-134_OPA_CMT_2026-10-27.pdf",
                "url": "https://www.casablanca-bourse.com/sites/default/files/avis/2026-10/av-2026-134_fr.pdf",
                "sha256": "46d31c68a951dbf9c1fa2a1225ff69fbebb0b726f6df8705114ac6a0609c21c6",
                "titre": "Bourse de Casablanca, avis n° AV-2026-134 du 27/10/2026 (2 pages)",
                "citations": [
                    {"page": 1, "texte": "Prix de l'offre en MAD 2217,00"},
                    {"page": 1, "texte": "Nbre de titres visée par l'offre 611.898"},
                    {"page": 1, "texte": "Date début de l'offre 03/11/2026"},
                    {"page": 1, "texte": "Date clôture de l'offre 17/11/2026"},
                    # Étape 10 du calendrier, qui réunit l'enregistrement et
                    # l'avis de résultat sur la même date.
                    {"page": 2, "texte": "Date d'enregistrement 26/11/2026"},
                    {"page": 2, "texte": "Publication par la Bourse de Casablanca de l'avis relatif aux résultats"},
                    {"page": 2, "texte": "Règlement / Livraison de l'offre 01/12/2026"},
                ],
            },
        ],
    },
}


def offre_publique(ticker: str, date_iso: str | None = None) -> dict | None:
    """L'offre publique établie sur pièce pour ce titre, réduite à ce que
    `_meta` publie, avec sa `phase` à `date_iso` (« a_venir », « ouverte »,
    « close ») ; None si aucune, ou si son règlement-livraison est passé."""
    o = OFFRES_PUBLIQUES.get(ticker)
    if not o:
        return None
    jour = (date_iso or datetime.now().strftime("%Y-%m-%d"))[:10]
    if jour > o["reglement_livraison"]:
        return None
    phase = ("a_venir" if jour < o["ouverture"]
             else "ouverte" if jour <= o["cloture"] else "close")
    p0 = o["pieces"][0]
    return {
        "nature": o["nature"], "initiateurs": o["initiateurs"], "prix": o["prix"],
        "titres_vises": o["titres_vises"], "part_capital_pct": o["part_capital_pct"],
        "ouverture": o["ouverture"], "cloture": o["cloture"], "resultats": o["resultats"],
        "reglement_livraison": o["reglement_livraison"], "maintien_cote": o["maintien_cote"],
        "visa": o["visa"], "avis_bourse": o["avis_bourse"], "phase": phase,
        "source": p0["url"], "pages": sorted({c["page"] for c in p0["citations"]}),
        "sources": [p["url"] for p in o["pieces"]],
    }


# ⚠️ SOCIÉTÉS COTÉES SANS COMPTES DÉPOSÉS — registre créé le 06/10/2026.
#
# Un titre qui cote encore mais ne publie plus de comptes n'a pas de pilier
# fondamental : la table figée qui le remplaçait affichait une note (IBM : 5,2,
# ATTENDRE) sur des chiffres de 2022, sans rien dire. Comme une suspension, le
# fait se CONSTATE sur pièce (R11) : dernier dépôt lu au catalogue de l'AMMC.
# Effet : confiance plafonnée à 1, signal « Données insuffisantes », motif
# affiché sur la fiche. La note chiffrée reste visible, en gris.
SANS_COMPTES: dict = {
    "IBM": {
        "dernier_depot": "2023-10-31",
        "motif": "aucun compte déposé depuis l'exercice 2022 et le S1 2023 ; "
                 "demande de placement en redressement judiciaire (communiqué du 10/01/2023)",
        "source": "AMMC — IB_Maroc_2022_S1_23.pdf (31/10/2023) et "
                  "CP_IB_Maroc_redressement_judiciaire.pdf ; aucun dépôt 2023, 2024 ni 2025 "
                  "(datasets/exercice_2025_rectifie.json, _ecartes)",
    },
    # ⚠️ Inscrits le 10/10/2026 avec l'accord d'Abd Moutalib. Déjà dans
    # SUSPENSIONS (aucune transaction en trois ans). RADIATION NON ÉTABLIE :
    # aucune décision AMMC ni avis de la Bourse trouvés le 10/10 — d'où ce
    # registre et non VALEURS_RADIEES. À déplacer sur pièce de radiation.
    "DIS": {
        "dernier_depot": "2012-09-26",
        "motif": "agrément retiré par Bank Al-Maghrib le 28/02/2013, liquidation ; "
                 "dernier état : situation au 30/06/2012 (capitaux propres −160,3 MDH)",
        "source": "AMMC — Diac_S1_2012.pdf (attestation du 26/09/2012) et "
                  "CP_CDVM_Diac_Salaf_20130304.pdf ; aucun acte postérieur au catalogue",
        # Mention affichée — décision d'Abd Moutalib du 20/10/2026 : le titre
        # reste dans l'univers (la Bourse le liste encore, 20/10/2026), avec
        # son statut écrit en clair.
        "statut_juridique": "Liquidée",
    },
    "DLM": {
        "dernier_depot": "2022-04-29",
        "motif": "demande de mise en liquidation déposée le 04/11/2022 ; "
                 "derniers comptes : exercice 2021",
        "source": "AMMC — DLM_2021.pdf (29/04/2022), CP_DLM_post_CA_10_11_22.pdf ; "
                  "aucun dépôt postérieur au catalogue",
        # Mention affichée — décision d'Abd Moutalib du 20/10/2026.
        "statut_juridique": "Liquidation judiciaire",
    },
}


def sans_comptes(ticker: str) -> dict | None:
    """Le constat d'absence de comptes, ou None."""
    return SANS_COMPTES.get(ticker)


# ⚠️ FAMILLES DE LA NOTE FONDAMENTALE — 10/10/2026, décision d'Abd Moutalib :
# la note suit « les règles de l'art du marché marocain, selon la spécificité
# de chaque secteur ». Spécification de l'agent verificateur-finance.
#
# Par LISTE EXPLICITE de tickers, jamais par préfixe de `COMPANY_SECTORS` :
# ce dernier range ensemble des métiers qui ne se notent pas pareil (« Finance »
# réunit crédit-bail, paiement et crédit à la consommation ; « Assurance »
# réunit assureurs et courtiers ; « Immobilier » réunit foncières et
# promoteurs). Un titre absent de ces listes relève de la famille « autre »
# (industrie, distribution, services) — la grille d'origine.
#
# Cas à relire, laissés tels que la spécification les range :
#   · AFM, AGM — « Assurance » au référentiel, mais COURTIERS : pas de ROE
#     exploitable (`ROE_SANS_OBJET`), notés comme des sociétés de services.
#   · REB — « Industrie » au référentiel, traité en HOLDING (Rebab Company).
#   · DHO — « Holding » au référentiel (Delta Holding), laissé dans « autre ».
#   · ZLD — « Industrie » au référentiel ; groupe diversifié (Zellidja), laissé
#     dans « autre » faute de pièce tranchant son métier.
#   · DIS — « Finance », en liquidation : famille « financement », exclu des
#     médianes et de la note par `SANS_COMPTES`.
FAMILLES_NOTE: dict = {
    "banque":     ("ATW", "BCP", "BMC", "BOA", "CDM", "CFGB", "CIH"),
    "assurance":  ("ATL", "WAF", "SAF"),
    "financement": ("EQD", "MGL", "MRL", "SLM", "DIS"),
    "paiement":   ("CASH",),
    "holding":    ("REB",),
    "fonciere":   ("ARD", "IMI", "BAL"),
    "promoteur":  ("ADH", "ADI", "RDS"),
    "btp":        ("JET", "SGTM", "TGCC"),
    "mines":      ("CMT", "MNG", "SMI"),
    "telecom":    ("IAM",),
    "utility":    ("TQA",),
}

# ⚠️ MÉTHODE COMPTABLE PAR SOCIÉTÉ — registre créé le 27/10/2026, accord d'Abd
# Moutalib (idée reprise du dépôt BVC Nour, qui ne confond jamais une base
# sociale, une base IFRS et une base en normes marocaines ; AUCUN fait n'en est
# repris : chaque entrée ci-dessous est établie sur la pièce citée, relue ici).
#
# Pourquoi : un même ratio ne mesure pas la même chose selon la méthode. Une
# foncière qui évalue ses immeubles de placement à la JUSTE VALEUR (IAS 40)
# porte en résultat — donc dans son ROE — la variation de valeur du patrimoine ;
# une foncière qui les tient au COÛT HISTORIQUE (amortis) n'en porte aucune. La
# note par métier (`fond_score_sectoriel.noter`) ne suspend le ROE d'une
# foncière que si ce registre établit la juste valeur.
#
# Champs :
#   referentiel          le référentiel des comptes LUS PAR LA NOTE (la base des
#                        faits de pipeline/faits_financiers.json), cité.
#   immeubles_placement  "juste_valeur" | "cout" | "non_etabli". Jamais deviné :
#                        sans pièce, "non_etabli" — et la note garde alors la
#                        suspension prudente d'avant le registre.
#   source               fichier, url, sha256 de la copie relue, et pour chaque
#                        affirmation la page (page du PDF) et la citation exacte.
#
# ⚠️ Les rapports annuels cités ne sont PAS commités (10 à 16 Mo) : l'empreinte
# est celle de la copie relue le 27/10/2026 ; pour IMI, elle est identique à
# celle déjà enregistrée dans datasets/pieces/IMI/index.json.
METHODE_COMPTABLE: dict = {
    "ARD": {
        "exercice": 2025,
        "referentiel": "IFRS tel qu'adopté dans l'Union européenne — comptes consolidés",
        "immeubles_placement": "juste_valeur",
        "source": {
            "fichier": "Aradei_Capital_RFA_2025.pdf",
            "url": "https://www.ammc.ma/sites/default/files/Aradei_Capital_RFA_2025.pdf",
            "sha256": "272fdb3d9d6ead47bee49030106ae671774421580c0e7f4f44cf8d8fe354e658",
            "citations": [
                {"page": 7, "objet": "referentiel",
                 "texte": "La société Aradei Capital a établi les comptes consolidés au titre de l'exercice clos "
                          "le 31 Décembre 2025 en conformité avec le référentiel IFRS tel qu'adopté dans "
                          "l'Union Européenne et applicable à cette date."},
                {"page": 8, "objet": "immeubles_placement",
                 "texte": "En application de la norme IAS 40, les immeubles de placement sont valorisés à "
                          "leur valeur de marché."},
            ],
        },
    },
    "IMI": {
        "exercice": 2025,
        "referentiel": "normes comptables internationales (IFRS) adoptées dans l'Union européenne — comptes "
                       "consolidés (la société publie AUSSI des consolidés en normes marocaines ; la note lit "
                       "les IFRS : faits_financiers.json › IMI, base « consolidé IFRS »)",
        "immeubles_placement": "juste_valeur",
        "source": {
            "fichier": "Immorente_Invest_RFA_2025.pdf",
            "url": "https://www.ammc.ma/sites/default/files/Immorente_Invest_RFA_2025.pdf",
            "sha256": "a17430459e934288da9b28fe7c7a59f550bd4ecc28b74cb6af80515f0714b2b4",
            "citations": [
                {"page": 22, "objet": "referentiel",
                 "texte": "Les états financiers consolidés du Groupe Immorente Invest sont préparés en "
                          "conformité avec les normes comptables internationales adoptées au sein de l'Union "
                          "Européenne au 31 décembre 2025 et telles que publiées à cette même date."},
                {"page": 22, "objet": "immeubles_placement",
                 "texte": "Les immeubles de placement sont évalués à leur juste valeur. La périodicité de "
                          "réévaluation de la juste valeur est annuelle."},
            ],
        },
    },
    "BAL": {
        "exercice": 2025,
        "referentiel": "normes marocaines (Conseil National de Comptabilité) — comptes consolidés",
        "immeubles_placement": "cout",
        "source": {
            "fichier": "Balima_RFA_2025_0.pdf",
            "url": "https://www.ammc.ma/sites/default/files/Balima_RFA_2025_0.pdf",
            "sha256": "b81d7f5f74da6f29c27e25f04b696c3cc7c7b52a9dae7f66a93291cfcdd7c8e6",
            "citations": [
                {"page": 46, "objet": "referentiel",
                 "texte": "Les comptes consolidés du Groupe BALIMA sont établis conformément aux Normes "
                          "Marocaines telles que prescrites par le Conseil National de Comptabilité."},
                {"page": 47, "objet": "immeubles_placement",
                 "texte": "Le patrimoine immobilier n'a pas été réévalué et est inscrit au coût historique."},
                {"page": 60, "objet": "immeubles_placement",
                 "texte": "Le patrimoine immobilier n'a pas été réévalué et demeure inscrit au coût historique."},
            ],
        },
    },
}
EVALUATIONS_IMMEUBLES = ("juste_valeur", "cout", "non_etabli")


def methode_comptable(ticker: str) -> dict | None:
    """L'entrée du registre METHODE_COMPTABLE, ou None (non établie)."""
    return METHODE_COMPTABLE.get(ticker)


def immeubles_a_juste_valeur(ticker: str) -> bool | None:
    """True : juste valeur établie sur pièce ; False : coût établi sur pièce ;
    None : non établi (absent du registre, ou « non_etabli »)."""
    ev = (METHODE_COMPTABLE.get(ticker) or {}).get("immeubles_placement")
    return {"juste_valeur": True, "cout": False}.get(ev)


# ⚠️ RUPTURES DE MÉTHODE COMPTABLE — registre créé le 27/10/2026, accord d'Abd
# Moutalib. Un changement de méthode rend deux exercices NON COMPARABLES terme à
# terme, sans que rien dans la série ne le signale. R11 vaut ici aussi : il se
# CONSTATE sur pièce, il ne se déduit jamais d'un saut de chiffre d'affaires ou
# de résultat. Publié dans `_meta.rupture_methode` ; AUCUN effet sur la note.
#
# Par ticker, une LISTE d'entrées : date_effet (premier jour de la nouvelle
# méthode), premier_exercice (premiers comptes annuels publiés selon elle),
# nature, application (rétrospective, comparatifs retraités…), non_comparable
# (ce qu'on ne doit plus rapprocher), source (fichier, url, sha256 de la copie
# relue, citations page par page). Chaque citation est relue sur la pièce.
#
# Examinés et NON inscrits, faute de preuve d'un changement :
#   · ADI — RFA 2025 : « Annexe 4 : Etat de changement des méthodes » = NÉANT
#     (p.32), ligne « Effet des changements de méthodes comptables » vide au
#     tableau de variation des capitaux propres consolidés (p.23) ; rien dans le
#     rapport semestriel S1 2026 (p.15, même ligne vide). Le CA de promotion y
#     est déjà « comptabilisé selon la méthode de l'achèvement » (p.25).
#   · SAF — la fusion-absorption d'Allianz Maroc (AGE du 02/07/2026) est un
#     changement de PÉRIMÈTRE, pas de méthode : non inscrite ici (voir
#     datasets/resultats_s1_2026.json › SAF).
RUPTURES_METHODE: dict = {
    "RDS": [{
        "date_effet": "2025-01-01",
        "premier_exercice": 2025,
        "nature": "reconnaissance du chiffre d'affaires de la promotion immobilière : désormais à la signature "
                  "de l'acte notarié (mise à jour du plan comptable du secteur immobilier, avis n° 20 du CNC ; "
                  "réévaluation du transfert de contrôle au sens d'IFRS 15)",
        "application": "consolidés : rétrospective (31/12/2024 « Ajusté » dans le RFA 2025) ; sociaux : "
                       "prospective (2024 non retraité)",
        "non_comparable": "chiffre d'affaires et résultat de 2025 contre les comptes publiés avant le RFA 2025 "
                          "(RFA 2024 tel que publié) ; en SOCIAL, 2025 contre 2024 et avant",
        "source": {
            "fichier": "RDS_RFA_2025.pdf",
            "url": "https://www.ammc.ma/sites/default/files/RDS_RFA_2025.pdf",
            "sha256": "af0e17be057fcc51f43834745462b8ca07dc9c9de506cf3340ca0330ca8576fd",
            "citations": [
                {"page": 16, "texte": "En conséquence et à compter du 1er janvier 2025, le Groupe a modifié sa "
                                      "méthode de reconnaissance du chiffre d'affaires pour ses activités de "
                                      "promotion immobilière."},
                {"page": 16, "texte": "le chiffre d'affaires est désormais reconnu à la date de signature de "
                                      "l'acte notarié (livraison juridique du bien)."},
                {"page": 17, "texte": "Conformément aux règles comptables en vigueur, le changement de méthode a "
                                      "été appliqué de manière prospective."},
                {"page": 17, "texte": "Ainsi, l'adoption volontaire du changement du critère de reconnaissance "
                                      "du chiffre d'affaires et de son application de manière rétrospective"},
            ],
        },
    }],
    "WAF": [{
        "date_effet": "2024-01-01",
        "premier_exercice": 2025,
        "nature": "IFRS 17 (contrats d'assurance) et IFRS 9 (instruments financiers) remplacent IFRS 4 et IAS 39 "
                  "dans les comptes consolidés — fin du « référentiel comptable transitoire de consolidation »",
        "application": "premiers comptes annuels publiés selon IFRS 17 / IFRS 9 : exercice 2025 ; date de "
                       "transition 01/01/2024, comparatifs 2024 « retraités »",
        "non_comparable": "consolidés publiés jusqu'au 31/12/2024 (IFRS 4 / IAS 39, dont les primes émises) "
                          "contre consolidés 2025 et suivants (revenus d'assurance IFRS 17) ; seul le 2024 "
                          "« retraité » du RFA 2025 se compare à 2025",
        "source": {
            "fichier": "Wafa_Assurance_RFA_2025.pdf",
            "url": "https://www.ammc.ma/sites/default/files/Wafa_Assurance_RFA_2025.pdf",
            "sha256": "162f0a480d639cd9e19b6e44304d6170bd47f5c5ab899dc3260d7db0fc3b8ec6",
            "citations": [
                {"page": 16, "texte": "sont entrées en vigueur et appliquées par le Groupe depuis le 1er janvier "
                                      "2024. Dans le présent document, le terme « retraité » désigne les périodes "
                                      "comparatives qui ont été retraitées pour tenir compte de l'impact de "
                                      "l'application d'IFRS 17 et d'IFRS 9."},
                {"page": 20, "texte": "Pour rappel, jusqu'à la période close au 31 décembre 2024, le Groupe Wafa "
                                      "Assurance avait opté pour l'application du « référentiel comptable "
                                      "transitoire de consolidation » pour l'établissement des comptes "
                                      "consolidés."},
                {"page": 60, "texte": "2025, marqués par la première application des normes IFRS 17 « Contrats "
                                      "d'assurance » et IFRS 9"},
            ],
        },
    }],
    "SAF": [{
        "date_effet": "2025-01-01",
        "premier_exercice": 2025,
        "nature": "IFRS 17 (contrats d'assurance) remplace IFRS 4 dans les comptes consolidés",
        "application": "à compter du 1er janvier 2025 ; bilan d'ouverture 01/01/2024 « Retraité » ; date "
                       "d'application d'IFRS 9 NON relevée",
        "non_comparable": "consolidés publiés selon IFRS 4 (exercice 2024 et avant, tels que publiés) contre "
                          "consolidés 2025 et suivants",
        "source": {
            "fichier": "Sanlam_RFA_2025.pdf",
            "url": "https://www.ammc.ma/sites/default/files/Sanlam_RFA_2025.pdf",
            "sha256": "77cd2b4d50e2094e4f9a7f55a4a383f48ec6d05b64583a9016855a39767fd327",
            "citations": [
                {"page": 10, "texte": "Sanlam Maroc applique IFRS 17 - Contrats d'assurance à compter du 1er "
                                      "janvier 2025."},
                {"page": 10, "texte": "L'application d'IFRS 17 a engendré des changements significatifs donnant "
                                      "lieu à des impacts sur l'état consolidé de la situation financière"},
                {"page": 11, "texte": "La transition de la norme IFRS 4 à la norme IFRS 17 exige, en théorie, "
                                      "une application rétrospective complète de la norme"},
            ],
        },
    }],
}


def rupture_methode(ticker: str) -> list | None:
    """Les ruptures de méthode établies sur pièce pour ce titre (registre
    RUPTURES_METHODE), réduites à ce que `_meta` publie ; None si aucune."""
    r = RUPTURES_METHODE.get(ticker)
    if not r:
        return None
    out = []
    for e in r:
        src = e["source"]
        out.append({"date_effet": e["date_effet"], "premier_exercice": e["premier_exercice"],
                    "nature": e["nature"], "application": e["application"],
                    "non_comparable": e["non_comparable"], "source": src["url"],
                    "pages": sorted({c["page"] for c in src["citations"]})})
    return out
# ⚠️ OPÉRATIONS SUR LE CAPITAL DE L'EXERCICE 2025 — registre créé le 13/10/2026.
#
# R11 : une opération sur titres se CONSTATE sur pièce, elle ne se déduit pas
# d'une série. Une augmentation de capital ou une introduction en bourse dans
# l'exercice change le niveau des fonds propres sans rapport avec la
# rentabilité : la MOYENNE simple (31/12/2024, 31/12/2025) sous-estime alors les
# fonds propres réellement employés et surestime le ROE. La note par famille
# (`fond_score_sectoriel._roe`) écarte la moyenne et lit la clôture, étiquetée.
# Pondérer par la date n'est pas fait : seules deux dates sont sourcées (VCNE ;
# le visa de SOT, qui n'est pas la date de l'opération), et le profil des fonds
# propres dans l'exercice (résultat, dividendes) ne l'est pour aucun titre.
# Pièces : pipeline/faits_financiers.json (notes des faits fonds propres 2024 et
# nombre d'actions) et les rapports cités. Un titre absent d'ici peut encore voir
# sa moyenne écartée par la garde de variation (> 30 %), sans cause établie.
OPERATIONS_SUR_CAPITAL: dict = {
    "TGCC": {"exercice": 2025, "date": "2025-07-02", "apport_frais_mmad": 2199.99945,
             "nature": "augmentation de capital réservée au public de 2 199 999 450 MAD, décidée le 02/07/2025 "
                       "(la société est cotée depuis décembre 2021 : ce n'est PAS une introduction en bourse)",
             "source": "TGCC RFA 2025 p.64 et p.72 (« L'augmentation de capital social réservée au public pour "
                       "un montant de 2 199 999 450 dirhams »), cotation depuis décembre 2021 p.68 ; "
                       "faits_financiers.json › TGCC"},
    "VCNE": {"exercice": 2025, "date": "2025-07-15", "apport_frais_mmad": 719.979984,
             "nature": "augmentation de capital de l'introduction en bourse",
             "source": "Vicenne RFA 2025 p.58, tableau de variation des capitaux propres (719 979 984 MAD, "
                       "boucle exactement à 1 244 927 997) ; faits_financiers.json › VCNE"},
    "SOT": {"exercice": 2025, "date": None, "apport_frais_mmad": 630.428,
            "nature": "augmentation de capital par apport en nature (capital +20,336 ; prime +610,092 MMAD) et "
                      "entrée de Soludia Maghreb",
            "source": "Sothema RFA 2025 p.43 (visa AMMC du 09/12/2025 : date du visa, pas de l'opération) et "
                      "p.65 ; faits_financiers.json › SOT"},
    "CASH": {"exercice": 2025, "date": None, "apport_frais_mmad": None,
             "nature": "introduction en bourse : division du titre puis augmentation de capital (capital "
                       "54 250 → 245 531 KMAD), toutes deux avant la clôture",
             "source": "Cash Plus RFA 2025 (capital au 31/12/2025 : 24 553 090 actions) ; faits_financiers.json › CASH"},
    # CIH — corrigé le 14/10/2026 (contre-vérification) : l'APPORT FRAIS de l'augmentation de capital en
    # numéraire est de 1 500 MMAD (« augmentation de capital de 1,5 milliard de dirhams » p.79 ;
    # « 4 108 341 nouvelles actions » p.181, avis d'émission) — pas 1 680,619. Ce dernier chiffre est la
    # ligne « Opérations sur capital » du tableau de variation (p.26), part du groupe : capital +410,834,
    # réserves +1 269,785. Il englobe l'augmentation en numéraire ET d'autres opérations sur capital de
    # l'exercice (prime comprise, souscription du personnel) ; il est conservé SOUS UN AUTRE NOM,
    # `operations_sur_capital_tableau_mmad`, et ne sert pas de seuil.
    "CIH": {"exercice": 2025, "date": None, "apport_frais_mmad": 1500.0,
            "operations_sur_capital_tableau_mmad": 1680.619,
            "nature": "augmentation de capital en numéraire de 1,5 milliard de dirhams (4 108 341 actions "
                      "nouvelles) ; le tableau de variation des fonds propres part du groupe porte 1 680,619 MMAD "
                      "sur la ligne « Opérations sur capital »",
            "source": "CIH Bank RFA 2025 p.79 (« augmentation de capital de 1,5 milliard de dirhams ») et p.181 "
                      "(« émission de 4 108 341 nouvelles actions ») ; ligne « Opérations sur capital 1 680 619 » "
                      "du tableau de variation des capitaux propres p.26 ; datasets/resultats_s1_2026.json › CIH"},
    # SGTM — examiné le 14/10/2026 (RFA 2025 p.88-89) : en juin 2025, 100 MMAD d'augmentation en
    # numéraire et 800 MMAD d'incorporation de réserves, SANS effet sur les fonds propres ; l'introduction en
    # bourse n'apporte rien aux fonds propres au 31/12/2025. Apport frais : 100 ÷ 2 619,799 = 3,8 % des
    # fonds propres 2024, sous le seuil de 5 % : opération NON SIGNIFICATIVE, la moyenne tient.
    "SGTM": {"exercice": 2025, "date": "2025-06", "apport_frais_mmad": 100.0,
             "nature": "juin 2025 : augmentation en numéraire de 100 MMAD et incorporation de réserves de 800 MMAD "
                       "(sans effet sur les fonds propres) ; capital 300 000 → 1 200 000 KMAD ; l'introduction "
                       "en bourse n'apporte rien aux fonds propres au 31/12/2025",
             "source": "SGTM RFA 2025 p.87 (capital) et p.88-89 (opérations) ; faits_financiers.json › SGTM"},
}


# ─────────────────── nombre d'actions de la période, pour le BPA (IAS 33) ───────────────────
# RÈGLE e — 20/10/2026 (verificateur-finance, tranché par Abd Moutalib : la norme prime).
# IAS 33.19-20 : le BPA de base se calcule sur le nombre MOYEN PONDÉRÉ d'actions ordinaires en
# circulation pendant la période. IAS 33.21(a) : une émission en numéraire compte à partir de sa date
# (ici la date où l'organe social CONSTATE la réalisation) ; postérieure à la clôture, elle est exclue.
# IAS 33.26-28 et 33.64 : une division du nominal ou une attribution gratuite est rétro-ajustée sur
# TOUTES les périodes présentées, même si elle intervient après la clôture.
#
# Ce registre ne porte que les titres dont le capital a varié sur les périodes lues (exercice 2025,
# douze mois au 30/06/2026) ; un titre absent garde nombre pondéré = nombre actuel. Chaque mouvement
# porte sa pièce (R11 : une opération sur titres se CONSTATE, elle ne se déduit pas d'une série).
#   nature "numeraire" : `avant` → `apres`, compté à partir de `date` (exclu si après la fin) ;
#   nature "division"  : `ratio`, appliqué à tout ce qui précède `date`, quelle que soit la période.
# `denominateur_ambigu` : la pièce ne tranche pas le traitement IAS 33 → le calcul garde le nombre
# ACTUEL et publie `reserve` (consigne du 20/10/2026 : « n'invente pas »).
HISTORIQUE_ACTIONS: dict = {
    # Nombres exprimés en actions de 10 DH : le nominal est passé de 100 à 10 DH le jour de la
    # cotation, et les 700 000 actions de septembre 2025 viennent de réserves (IAS 33.64).
    "NRJ": {"mouvements": [
        {"date": "2026-11-16", "nature": "numeraire", "avant": 10_500_000, "apres": 13_125_000,
         "source": "note d'opération VI/EM/030/2026 p.37 (10 500 000 + 2 625 000 = 13 125 000) ; document de "
                   "référence JETENERGY_IPO_DR_036_2026.pdf p.17 : « 1 050 000 actions d'un nominal de 100 MAD »"},
    ]},
    # Nombres exprimés en actions de 10 DH (175 pour une de 1 750 DH, assemblée du 26/10/2026) :
    # 54 318, 56 932 et 75 487 actions anciennes.
    "LPH": {"mouvements": [
        {"date": "2025-06-12", "nature": "numeraire", "avant": 9_505_650, "apres": 9_963_100,
         "source": "LAPROPHAN_IPO_DR_037_2026.pdf p.22 : « 12/06/2025 […] capital en numéraire […] 2 614 » actions"},
        {"date": "2026-07-13", "nature": "numeraire", "avant": 9_963_100, "apres": 13_210_225,
         "source": "LAPROPHAN_IPO_DR_037_2026.pdf p.22 : « 13/07/2026 […] 18 555 » actions, 75 487 au total"},
        {"date": "2026-11-25", "nature": "numeraire", "avant": 13_210_225, "apres": 17_315_725,
         "source": "note d'opération VI/EM/033/2026 p.50 (4 105 500 actions nouvelles, 17 315 725 au total) ; avant : "
                   "LAPROPHAN_IPO_DR_037_2026.pdf p.22 : « 75 487 actions d'une valeur nominale de 1 750 MAD »"},
    ]},
    "CIH": {"mouvements": [
        {"date": "2025-07-31", "nature": "numeraire", "avant": 31497283, "apres": 35605624,
         "source": "CIH Bank RFA 2025 p.36 note R12 (« Nombre d'actions ordinaires émises 35 605 624 "
                   "31 497 283 », déc-25 / déc-24) et p.181 (« émission de 4 108 341 nouvelles actions », "
                   "communiqué « Résultats Augmentation de Capital ») ; date : communiqué de l'émetteur relayé "
                   "par boursenews.ma le 06/08/2025 : « Le Conseil d'Administration, réuni en date du "
                   "31 juillet 2025, a constaté la réalisation effective de cette opération » (souscription "
                   "du 4 au 23 juillet 2025). Le BPA S1 2025 publié (19,5) est sur 31 497 283 : émission "
                   "postérieure au 30/06/2025, confirmée."},
        {"date": "2026-07-28", "nature": "numeraire", "avant": 35605624, "apres": 38641338,
         "source": "CP_CIH_Bank_resultats_augmentation_capital_numeraire.pdf p.1 et "
                   "CP_CIH_resultats_augmentation_reservee_personnel.pdf p.1 (AMMC) : conseil du 28/07/2026, "
                   "« Nombre d'actions anciennes 35 605 624 / Nombre d'actions nouvelles 3 035 714 / Nouveau "
                   "nombre d'action total 38 641 338 » — après la clôture du 30/06/2026 : exclu."},
    ]},
    "CDM": {"mouvements": [
        {"date": "2026-07-23", "nature": "numeraire", "avant": 10881214, "apres": 11626499,
         "source": "https://www.ammc.ma/sites/default/files/CP_CDM_cloture_augmentation_capital.pdf p.1 : "
                   "« Le Directoire, lors de sa réunion du 23 juillet 2026, a constaté que l'augmentation du "
                   "capital social par émission de 745.285 actions nouvelles […] est définitivement réalisée » ; "
                   "capital porté à 1 162 649 900 DH. Avant : 10 881 214 (avis de dividende 2025 : "
                   "522 298 272 = 48 × 10 881 214 ; capital au 30/06/2026 1 088 121 KDH, CDM_S1_26.pdf). "
                   "Après la clôture du 30/06/2026 : exclu. ⚠️ Le dépôt S1 publie un RNPG par action 2025 "
                   "de 79,44 (10 870 xxx actions) contre 79,36 ici : écart de 0,1 % non expliqué (titres "
                   "propres ?), consigné."},
    ]},
    "TGCC": {"mouvements": [
        {"date": "2025-07-24", "nature": "numeraire", "avant": 31639850, "apres": 34674332,
         "source": "TGCC RFA 2025 (https://www.ammc.ma/sites/default/files/TGCC_RFA_2025.pdf) p.64 (pages "
                   "imprimées 126-127), tableau « Travaux du Conseil d'administration » : « Réunion du 02 "
                   "juillet 2025 Décision d'augmentation du capital social d'un montant de 2 199 999 450,00 "
                   "MAD » puis « Réunion du 24 juillet 2025 Constatation de l'augmentation du capital social "
                   "d'un montant de 30 344 820 MAD » (= 3 034 482 actions × 10 MAD de nominal). Nombres : p.102 "
                   "note 13 (« Nombre total d'actions 34 674 332 31 639 850 », déc-25 / déc-24), p.72 et p.98 "
                   "(« émission de 3 034 482 actions nouvelles »), 34 674 332 − 3 034 482 = 31 639 850. "
                   "Chronologie recoupée : souscription du 14 au 18/07/2025 et résultats définitifs "
                   "(3 034 482 actions attribuées à 725 MAD) dans CP_TGCC_resultats_augmentation_capital.pdf "
                   "p.1 (le PDF ne porte pas de date ; le calendrier du RFA p.68 place le « communiqué relatif aux "
                   "résultats de l'augmentation de capital » au 01/08/2025), capital 316 398 500 → "
                   "346 743 320 DH (p.78). Émission postérieure au 30/06/2025 : le BPA S1 2025 reste sur "
                   "31 639 850 ; comptée dans le douze mois et dans l'exercice 2025 à partir du 24/07/2025. "
                   "⚠️ Le tableau du RFA (note 13) retient le nombre de FIN d'exercice (34 674 332) pour le "
                   "résultat de base par action 27,46, non le nombre pondéré : le BPA 2025 publié par "
                   "l'émetteur est donc inférieur à celui d'IAS 33.19-21 ; la règle e (20/10/2026) prime."},
    ]},
    # HAL (Auto Hall) — inscrit le 09/11/2026 (contre-vérification ms-screener). Le BPA divisait le
    # résultat 2025 et le douze mois au 30/06/2026 par les 54 140 578 actions d'APRÈS l'émission de
    # septembre 2026 : 1,84 au lieu de 1,98.
    "HAL": {"mouvements": [
        {"date": "2026-09-02", "nature": "numeraire", "avant": 50294528, "apres": 54140578,
         "source": "https://www.ammc.ma/sites/default/files/CP_Auto_Hall_rsultats_augmentation_capital.pdf p.1 "
                   "(communiqué du 04/09/2026, sha256 18ec6729…) : « le Conseil d'administration a tenu une "
                   "réunion le mercredi 2 septembre 2026 […] pour constater la réalisation de l'opération "
                   "d'augmentation de capital » ; « Nombre d'actions attribuées 3 846 050 actions » ; « cotées "
                   "depuis le 3 septembre 2026 ». Nombres : note d'opération NO_AutoHall_025_2026.pdf p.25-26 "
                   "(« Nombre d'actions (unités) 50 294 528 3 846 050 54 140 578 », situation avant au "
                   "31.12.2025) et calendrier p.28 (détachement des droits de souscription 22/07/2026, "
                   "livraison 03/09/2026) ; capital social 502 945 280 DH au 31/12/2025 ET au 30/06/2026 "
                   "(Auto_Hall_S1_26.pdf p.5), soit 50 294 528 actions de 10 DH. Après la clôture du "
                   "30/06/2026 : exclu de l'exercice 2025 et du douze mois. Élément de bonification de "
                   "l'émission à droits (IAS 33.26-27 et A2) MESURÉ : dernier cours avant détachement 65,00 "
                   "(21/07/2026, nos chandelles) = prix de souscription 65 DH, cours théorique ex-droit "
                   "(170 × 65 + 13 × 65) ÷ 183 = 65,00, facteur 1,000 : aucun rétro-ajustement."},
    ]},
    # RIS (Risma) — inscrit le 09/11/2026 (contre-vérification ms-screener). Deux émissions en numéraire
    # au premier trimestre 2026 : le capital de TOUT l'exercice 2025 est de 14 326 947 actions, et le BPA
    # 2025 publié par l'émetteur (RFA p.45 : « Nombre moyen d'actions en circulation 14 326 947 ») est
    # 269 622 000 ÷ 14 326 947 = 18,82 — pas 16,84 sur les 16 012 132 actions d'aujourd'hui (règle e).
    # ⚠️ `date_previsionnelle` : la pièce ne publie pas la date où l'organe social a CONSTATÉ la
    # réalisation ; la date retenue est celle du calendrier ou de la clôture de souscription, et c'est dit.
    "RIS": {"mouvements": [
        {"date": "2026-02-05", "date_previsionnelle": True, "nature": "numeraire",
         "avant": 14326947, "apres": 15826947,
         "source": "https://www.ammc.ma/sites/default/files/NO_RISMA_01_2026.pdf p.31, calendrier de "
                   "l'opération, étape 11 : « Tenue de la réunion de l'instance de l'Emetteur devant constater "
                   "la réalisation définitive de l'Opération 05/02/2026 » — date PRÉVISIONNELLE (étape 15 : "
                   "règlement / livraison 13/02/2026) ; p.27-28 : « Nombre d'actions (unités) 14 326 947 "
                   "1 500 000 15 826 947 ». Réalisation confirmée par "
                   "https://www.ammc.ma/sites/default/files/CP_Risma_resultats_augmentation_capital.pdf p.2 "
                   "(publié par l'AMMC le 12/02/2026, sha256 193a4228… : « Actions attribuées 1 500 000 », "
                   "souscription du 26/01 au 30/01/2026), qui ne donne pas la date du constat. Dans le douze "
                   "mois au 30/06/2026 à partir de cette date ; hors de l'exercice 2025."},
        {"date": "2026-03-06", "date_previsionnelle": True, "nature": "numeraire",
         "avant": 15826947, "apres": 16012132,
         "source": "https://www.ammc.ma/sites/default/files/CP_Risma_cloture_augmentation_capital_dirigeants_"
                   "eligibles.pdf p.1 (publié par l'AMMC le 18/03/2026, sha256 be87e078…) : augmentation "
                   "réservée aux dirigeants éligibles, « émission de 185 185 nouvelles actions », « Période de "
                   "souscription Du 02/03/2026 au 06/03/2026 », « Nombre de titres avant opération 15 826 947 "
                   "actions », « Nombre de titres après opération 16 012 132 actions », capital 1 601 213 200 "
                   "MAD (autorisation AMMC du 23/02/2026, CP_Risma_Augmentation_capital_dirigeants.pdf). La "
                   "date du constat n'est PAS publiée : retenue = clôture de la souscription, 06/03/2026 "
                   "(IAS 33.21(a), numéraire à recevoir), date PRÉVISIONNELLE bornée par la publication du "
                   "18/03/2026. Sensibilité MESURÉE sur le douze mois au 30/06/2026 (280 MDH) : dates "
                   "retenues, 14 986 308 actions pondérées, BPA 18,68 ; second mouvement au 18/03, "
                   "14 980 219 (−6 089, 0,04 %), BPA 18,69 ; premier mouvement à la livraison du 13/02 et "
                   "second au 18/03, 14 947 343, BPA 18,73."},
    ]},
    "T2S": {"denominateur_ambigu": True, "mouvements": [],
            "reserve": "BPA sur le nombre d'actions ACTUEL (22 584 118 depuis le 09/11/2026 : 21 785 174 + "
                       "798 944 actions de l'augmentation réservée au dirigeant, autorisée par l'AMMC le "
                       "23/09/2026, souscription du 30/09 au 02/10/2026, "
                       "https://www.ammc.ma/sites/default/files/CP_T2S_group_augmentation_capital_reservee_"
                       "dirigeant.pdf p.1 ; note d'opération T2S_IPO_NO_021_2026.pdf p.45), faute de pouvoir "
                       "trancher IAS 33 ; cette émission, postérieure à la clôture, en serait elle aussi exclue. "
                       "Lu le 20/10/2026 dans T2S_IPO_DR_010_2026.pdf : les 1 239 actions de priorité A et "
                       "1 239 B (« assorties de droits financiers particuliers », p.26 note 6) étaient le plan "
                       "d'intéressement du management (MIP, p.152 : « actions ordinaires gratuites » « en "
                       "contrepartie de l'atteinte des objectifs de performance ») ; converties le 08/06/2026 "
                       "en 840 042 actions ordinaires par incorporation de réserves (p.28) ; nominal divisé "
                       "par 2 au premier jour de cotation (p.21) ; 1 569 506 actions nouvelles de l'introduction "
                       "(juillet 2026, p.37). Deux lectures d'IAS 33 restent possibles et aucune n'est écrite "
                       "par l'émetteur (pas de note « résultat par action ») : attribution gratuite rétro-"
                       "ajustée (IAS 33.28 : 20 215 668 actions, BPA 12 mois 9,25) ou actions à émission "
                       "conditionnelle comptées du 08/06/2026 (IAS 33.24 et 52 : ≈ 18,64 M, ≈ 10,03). Dans les "
                       "deux, les actions de l'introduction, postérieures à la clôture, seraient exclues : le "
                       "BPA publié ici (sur 22,58 M) est donc un PLANCHER."},
}


def actions_ponderees(ticker: str, debut: str, fin: str, actuel: int) -> dict:
    """Nombre moyen pondéré d'actions sur [debut, fin] (dates ISO incluses) — IAS 33.19-20, 21, 26-28, 64.

    Renvoie {"nombre", "methode", "reserve"}. Titre absent du registre : nombre actuel, méthode
    « actuel (capital inchangé) ». Registre ambigu : nombre actuel et sa réserve."""
    from datetime import date as _d
    e = HISTORIQUE_ACTIONS.get(ticker)
    if not e:
        return {"nombre": actuel, "methode": "nombre actuel (capital inchangé sur la période)", "reserve": None}
    if e.get("denominateur_ambigu"):
        return {"nombre": actuel, "methode": "nombre actuel (traitement IAS 33 non établi)",
                "reserve": e.get("reserve")}
    d0, d1 = _d.fromisoformat(debut), _d.fromisoformat(fin)
    mvts = sorted(e["mouvements"], key=lambda m: m["date"])
    num = [m for m in mvts if m["nature"] == "numeraire"]

    def n_brut(j):            # actions en circulation le jour j, unités du jour j
        n = num[0]["avant"] if num else actuel
        for m in num:
            if _d.fromisoformat(m["date"]) <= j:
                n = m["apres"]
        return n

    def facteur(j):           # divisions postérieures au jour j : rétro-ajustement (IAS 33.64)
        f = 1
        for m in mvts:
            if m["nature"] == "division" and _d.fromisoformat(m["date"]) > j:
                f *= m["ratio"]
        return f

    jours = (d1 - d0).days + 1
    total = sum(n_brut(_d.fromordinal(d0.toordinal() + k)) * facteur(_d.fromordinal(d0.toordinal() + k))
                for k in range(jours))
    return {"nombre": round(total / jours), "reserve": e.get("reserve"),
            "methode": f"moyenne pondérée IAS 33 du {debut} au {fin} ({jours} jours)"}


# ─────────────────── dividendes versés dans l'exercice, lus au tableau de variation ───────────────────
# Le résidu de fonds propres R = FP2025 − FP2024 − RNPG2025 contient, en premier lieu, le dividende versé.
# Le test de la moyenne porte sur le résidu APRÈS dividende : R + D. D se lit d'abord ICI, au tableau de
# variation des capitaux propres consolidés (part du groupe), ligne « Dividendes » ; à défaut, au
# calendrier `datasets/dividendes_bvc.json` × nombre d'actions au rapport (voir `fond_score_sectoriel.
# _dividende_exercice`). Le tableau prime : il compte ce qui est réellement sorti des fonds propres
# (dividende d'avant la cotation de SGTM, qu'aucun calendrier de la BVC ne connaît ; titres propres ;
# split de MNG). Chaque entrée porte sa pièce et sa page.
DIVIDENDES_VERSES_TABLEAU: dict = {
    # CTM — corrigé le 14/10/2026 (troisième contre-vérification) : D est le dividende NET versé,
    # 30,651 MMAD. Le tableau de variation (p.68) montre le BRUT, -31 651, compensé par la ligne
    # « Distributions reçues +999 » : prendre le brut sans la ligne qui le compense surévalue D de 1,0 MMAD.
    "CTM": {"exercice": 2025, "montant_mmad": 30.651, "page": 66, "origine": "flux_de_trésorerie",
            "source": "CTM RFA 2025 p.66, flux de trésorerie consolidé : « Dividendes versés aux actionnaires de la "
                      "société mère (30 651) » KMAD ; comptes sociaux p.54 : 30 649 450 = 25 DH × 1 225 978 actions ; "
                      "le tableau de variation p.68 montre le brut « Dividendes versés (31 651) », compensé par « "
                      "Distributions reçues 999 » : -31 651 + 999 = -30 652"},
    "BCP": {"exercice": 2025, "montant_mmad": 2134.781, "page": 12,
            "source": "BCP rapport financier 2025 p.12, tableau de variation des capitaux propres : « Dividendes "
                      "-2 134 781 -2 134 781 123 273 -2 011 508 » KMAD (total part du groupe 2 134 781)"},
    "MNG": {"exercice": 2025, "montant_mmad": 475.0, "page": 87,
            "source": "Managem RFA 2025 p.87, variation des capitaux propres consolidés 2025 : « Dividendes "
                      "distribués -475 -475 -62 -536 » MMAD (475 part du groupe ; 40 DH × 11 864 676 actions "
                      "avant le split 10:1 du 27/07/2026 = 474,6)"},
    "SGTM": {"exercice": 2025, "montant_mmad": 500.0, "page": 88,
             "source": "SGTM RFA 2025 p.88, variation des capitaux propres consolidés : « Dividendes (500 000) "
                       "(500 000) (500 000) » KMAD en 2025 — versé AVANT l'introduction en bourse, donc absent du "
                       "calendrier de la BVC"},
    # RIS — le tableau de variation passe avant le calendrier (décision du 14/10/2026, règle de la PR #241).
    # ⚠️ ÉCART NON EXPLIQUÉ de 60,000 MMAD avec le calendrier : 7 DH × 14 326 947 actions (p.45) = 100,289 ;
    # le tableau imprime 160,289. La cause n'est pas établie dans le rapport lu ; on n'en suppose aucune.
    "RIS": {"exercice": 2025, "montant_mmad": 160.289, "page": 36,
            "source": "Risma RFA 2025 p.36, tableau de variation des capitaux propres consolidés : « Dividendes "
                      "distribués bruts de précompte - - (160 289) (160 289) (8 434) (168 723) » KMAD (160 289 part "
                      "du groupe ; 168 723 avec les minoritaires, flux de trésorerie « Dividendes payés (168 723) »). "
                      "Le calendrier (7 DH × 14 326 947 actions, p.14 et p.45) donne 100,289 : ÉCART de 60,000 MMAD, "
                      "cause non établie"},
    "CIH": {"exercice": 2025, "montant_mmad": 440.953, "page": 26,
            "source": "CIH Bank RFA 2025 p.26, tableau de variation des capitaux propres : « Dividendes -440 953 » "
                      "KMAD part du groupe (-485 420 avec les minoritaires)"},
}

# ─────────────────── faits d'une société à lire avant ses chiffres, établis sur pièce ───────────────────
# Publiés par `pipeline/fiche_comptes.py` (« À savoir ») et repris en tête de fiche. Le TITRE porte le fait
# à lui seul : il se lit sans rien ouvrir. Chaque montant est daté et cité ; entre guillemets, les mots de la
# pièce, jamais les nôtres. DESCRIPTIF : n'entre ni dans le Score BVC, ni dans un ratio (R8).
# À relire à chaque nouveau dépôt de comptes : `fonds_propres_mdh` doit rester le dernier chiffre relevé dans
# datasets/etats_financiers/<TICKER>.json (tests/test_faits_societe.py).
_STK_S1_26 = {"source": "Stokvis_NA_S1_26.pdf", "url": "https://www.ammc.ma/sites/default/files/Stokvis_NA_S1_26.pdf",
              "sha256": "686668d07b1e9773d964fab67f26bad4c1114c3eb9a6c4f4719bcaef73060a92", "pages": [3]}
_STR_S1_26 = {"source": "Stroc_industrie_S1_26.pdf", "url": "https://www.ammc.ma/sites/default/files/Stroc_industrie_S1_26.pdf",
              "sha256": "af7310ce400370633401cc3ea57da2276898ac9be0a72f0adc2e9c3defb75774"}
_CAR_S1_26 = {"source": "cartier-saada-communication-financiere-resultats-semestriels-au-30092026-145745.pdf",
              "url": "https://www.ammc.ma/sites/default/files/cartier-saada-communication-financiere-resultats-semestriels-au-30092026-145745.pdf",
              "sha256": "850e661f4ce62b26a0371e19f38984ced72663cc4f6fbaca4e7dc30ee309f360", "date": "2026-09-30"}
FAITS_SOCIETE: dict = {
    # Cartier Saada, 31/12/2026 : l'attestation (pages en image, lues à l'écran) ne conclut pas. Un lecteur
    # doit le savoir avant de lire la perte, les fonds propres ou le P/B qui en découle.
    "CAR": [
        {**_CAR_S1_26, "cle": "reserve_cac", "pages": [6, 7],
         "titre": "Comptes au 30/09/2026 : les commissaires aux comptes n'ont pas pu conclure",
         "texte": "Ils écrivent, le 28/12/2026 : « nous n'avons pas pu réunir tous les éléments probants nécessaires pour "
                  "formuler une conclusion ». Documents reçus « provisoires et non exhaustifs » ; pas de quoi valider la "
                  "valeur des stocks (75,3 MDH bruts) et leur dépréciation, ni « l'exhaustivité du chiffre d'affaires ».",
         "citations": ["nous n'avons pas pu réunir tous les éléments probants nécessaires pour formuler une conclusion sur "
                       "les comptes de la société CARTIER SAADA S.A arrêtés au 30/09/2026",
                       "les documents comptables mis à notre disposition étaient provisoires et non exhaustifs",
                       "stocks figurant à l'actif du bilan provisoire reçu pour un montant de : 75 310 976,29 MAD",
                       "Nous n'avons pas obtenu l'état commercial détaillé […] qui permet de valider par des procédures "
                       "alternatives l'exhaustivité du chiffre d'affaires ainsi que le cut-off (séparation des exercices)"]},
        {**_CAR_S1_26, "cle": "fonds_propres", "fonds_propres_mdh": 78.491, "pages": [1, 2, 4],
         "titre": "Perte de 88,6 MDH en six mois ; fonds propres à 78,5 MDH au 30/09/2026",
         "texte": "Les fonds propres étaient de 167,1 MDH au 31/03/2026. Ceux du 30/09/2026 comprennent 115,1 MDH de "
                  "réévaluation des terrains, qui n'est pas du bénéfice. La société attribue surtout la perte d'exploitation "
                  "(83,1 MDH) à « l'assainissement du bilan, en particulier des stocks ».",
         "citations": ["TOTAL DES CAPITAUX PROPRES ( a ) 78 491 175,83 167 108 094,68",
                       "Ecarts de reévaluation 115 122 500,00", "RESULTAT NET ( XI - XII ) 0,00 0,00 -88 616 918,85 1 450 326,99",
                       "rapport financier semestriel de la société, p.2 (sha256 "
                       "dbadcc114bacc80f09893676e113e8ecc31f76022faa956f4fb2811b88b45998) : « Cette évolution provient "
                       "principalement de l'assainissement du bilan, en particulier des stocks »"]},
        {**_CAR_S1_26, "cle": "continuite", "pages": [7],
         "titre": "Continuité d'exploitation : « des décisions s'imposent », écrivent les commissaires",
         "texte": "Ils relèvent un cumul de pertes de 114,3 MDH (exercice clos le 31/03/2026 et semestre suivant) et, vu la "
                  "situation financière, écrivent que « des décisions s'imposent concernant la continuité d'exploitation "
                  "de la société ».",
         "citations": ["un cumul de pertes de : 114 259 289,90 MAD, ainsi que de la situation financière de la société, des "
                       "décisions s'imposent concernant la continuité d'exploitation de la société"]},
    ],
    # Stroc Industrie, 28/12/2026 : même silence que Stokvis (« À savoir · rien de particulier »), alors que
    # le relevé porte ces trois faits. Comptes de la société seule : elle ne publie pas de consolidé.
    "STR": [
        {**_STR_S1_26, "date": "2026-06-30", "cle": "fonds_propres", "fonds_propres_mdh": -339.514, "pages": [2],
         "titre": "Fonds propres négatifs : −339,5 MDH au 30/06/2026",
         "texte": "Total des capitaux propres de la société seule : −339,5 MDH au 30/06/2026, contre −340,9 MDH au "
                  "31/12/2025. Au bilan, ses dettes dépassent ce qu'elle possède. Stroc ne publie pas de comptes consolidés.",
         "citations": ["Total des capitaux propres (A) -339 513 768,18",
                       "Stroc_RFA_2025.pdf p.15 (sha256 694046731cc6e8e43b72ee7a777c727393af72269d9643d31b68ebe3174666ee) : "
                       "« Total des capitaux propres (A) -340892435,83 »"]},
        {**_STR_S1_26, "date": "2026-06-30", "cle": "reserve_cac", "pages": [3],
         "titre": "Comptes au 30/06/2026 : réserve des commissaires aux comptes",
         "texte": "Les commissaires relèvent une incertitude sur la continuité d'exploitation. La vérification des dettes "
                  "déclarées est « toujours en cours », et ses effets éventuels sur les comptes « ne sont pas encore pris en "
                  "compte ». Leur conclusion est donnée « sous réserve de l'incidence de la situation décrite ».",
         "citations": ["toujours en cours", "Les éventuels impacts sur les comptes […] ne sont pas encore pris en compte",
                       "Sous réserve de l'incidence de la situation décrite"]},
        {**_STR_S1_26, "pages": [3], "date": "2022-12-22", "cle": "redressement",
         "titre": "Redressement judiciaire : plan sur dix ans depuis le 22/12/2022",
         "texte": "Procédure ouverte le 17/02/2022 ; plan de redressement sur dix ans accepté par le tribunal le 22/12/2022. "
                  "Au 30/06/2026, les réalisations sont « nettement inférieures au plan de redressement prévisionnel », "
                  "écrivent les commissaires aux comptes ; la direction dit garder confiance.",
         "citations": ["Le tribunal a accepté en date du 22 décembre 2022 par un jugement définitif, le plan de redressement "
                       "dont la durée d'exécution est prévue sur dix ans",
                       "Au 30 juin 2026, les réalisations de l'entreprise sont nettement inférieures au plan de redressement "
                       "prévisionnel"]},
    ],
    "STK": [
        {**_STK_S1_26, "date": "2026-06-30", "cle": "fonds_propres", "fonds_propres_mdh": -135.278,
         "titre": "Fonds propres négatifs : −135,3 MDH au 30/06/2026",
         "texte": "Capitaux propres part du groupe : −135,3 MDH au 30/06/2026, contre −97,2 MDH au 31/12/2025 "
                  "(ensemble consolidé : −134,8 MDH, contre −96,5). Les commissaires aux comptes écrivent, le "
                  "28/09/2026 : « du fait des pertes constatées […], la situation nette consolidée du groupe "
                  "demeure négative. Une recapitalisation du groupe s'avère nécessaire. »",
         "citations": ["Capitaux propres de l'ensemble consolidé (134.816) (96.517)",
                       "Capitaux propres part du groupe (135.278) (97.214)"]},
        {**_STK_S1_26, "date": "2026-06-30", "cle": "reserve_cac",
         "titre": "Comptes au 30/06/2026 : réserve des commissaires aux comptes",
         "texte": "Les rapports d'audit 2025 de cinq filiales font état d'une « insuffisance de provision » : "
                  "10 MDH sur les stocks et 32,7 MDH sur les créances clients. Les commissaires formulent leur "
                  "conclusion sur les comptes au 30/06/2026 « sous réserve de l'impact » de ces situations. Leur "
                  "opinion sur les comptes 2025 porte la même réserve (rapport financier 2025, p. 42) ; le "
                  "bénéfice consolidé publié pour 2025 est de 26,5 MDH.",
         "citations": ["réserves pour insuffisance de provision se rapportant aux stocks pour un total de MAD 10 "
                       "millions et aux créances clients pour un montant total de MAD 32,7 millions",
                       "Stokvis_RFA_2025.pdf p.42 (sha256 c8a56cfe59a517c6dcc42ad52ab113833fa82a33ff6967910876595e53a66b2c) : "
                       "« capitaux propres consolidés négatifs de KMAD 96 517 dont un bénéfice consolidé de KMAD 26 460 »"]},
        {**_STK_S1_26, "date": "2026-06-30", "cle": "continuite",
         "titre": "Stokvis Automotive (filiale) : continuité d'exploitation incertaine",
         "texte": "Le rapport d'audit 2025 de cette filiale, détenue à 100 %, « relate une incertitude significative liée "
                  "à la continuité d'exploitation de la société ». Les commissaires du groupe le rappellent dans leur "
                  "attestation sur les comptes au 30/06/2026.",
         "citations": ["Le rapport d'audit de la filiale STOKVIS AUTOMOTIVE, au titre de l'exercice 2025, relate une "
                       "incertitude significative liée à la continuité d'exploitation de la société."]},
    ],
}

# ─────────────────── mouvements de fonds propres hors résultat, établis sur pièce ───────────────────
# Quand le résidu APRÈS dividende dépasse 5 % des fonds propres 2024, la moyenne est écartée. Si le
# rapport nomme la cause, elle est inscrite ici et l'étiquette dit « cause portée sur pièce » ; sinon
# l'étiquette est « mouvement hors résultat et hors dividende non expliqué ». R11 : un fait se
# constate sur pièce, il ne se déduit pas du chiffre.
# TEST DU RESTE (14/10/2026) : la cause est « portée » si, une fois retranchée, il ne reste pas plus de
# 5 % des fonds propres 2024 : |R + D - C| <= 5 %. Le reste se juge sur UNE SEULE BASE : `tableau` donne
# les fonds propres 2024, 2025 et le résultat tels qu'ils sont imprimés au tableau de variation, la
# même page que C ; R = FP2025 - FP2024 - RNPG se calcule sur ces trois chiffres, jamais mêlé à ceux
# du bilan (BCP : le tableau porte 41 452 MMAD de fonds propres part du groupe, le bilan en lit 36 975).
CAUSES_RESIDU_FONDS_PROPRES: dict = {
    "CTM": {"exercice": 2025, "montant_mmad": -144.434, "page": 68,
            "libelle": "« Autres retraitements » de consolidation",
            "tableau": {"fonds_propres_2024": 362.360, "fonds_propres_2025": 243.479, "rnpg": 56.204, "page": 68},
            "source": "CTM RFA 2025 p.68, capitaux propres consolidés : « Autres retraitements - - (144 434) - (144 433) "
                      "142 469 (1 963) » KMAD (réserves consolidées, part du groupe) ; boucle avec les « Distributions "
                      "reçues » +999 KMAD : -31 651 + 56 204 + 999 - 144 433 = -118 881 = 243 479 - 362 360"},
    "BCP": {"exercice": 2025, "montant_mmad": -2119.062, "page": 12,
            "libelle": "« Variation de périmètre »",
            "tableau": {"fonds_propres_2024": 41068.956, "fonds_propres_2025": 41452.033, "rnpg": 4503.361, "page": 12},
            "source": "BCP rapport financier 2025 p.12, tableau de variation des capitaux propres : « Variation de "
                      "périmètre -2 106 834 -11 572 -656 -2 119 062 -7 207 -2 126 269 » KMAD (total part du groupe "
                      "-2 119 062) ; fonds propres part du groupe du tableau : « Capitaux propres clôture 31/12/2024 "
                      "... 41 068 956 », « 31/12/2025 ... 41 452 033 »"},
    "MNG": {"exercice": 2025, "montant_mmad": -1747.0, "page": 87,
            "libelle": "autres éléments du résultat global, part du groupe -1 747 (couverture -1 158, conversion "
                       "-408, autres -280, impôts +108, actuariels -9)",
            "tableau": {"fonds_propres_2024": 10688.0, "fonds_propres_2025": 11478.0, "rnpg": 3002.0, "page": 87},
            "source": "Managem RFA 2025 p.87, variation des capitaux propres consolidés 2025 : « Résultat global total de "
                      "l'année - -1 339 -408 3 002 1 255 » MMAD part du groupe, soit 1 255 - 3 002 = -1 747 = « Résultat "
                      "couverture des flux de trésorerie -1 158 » + « Pertes et profits de conversion -408 » + « Autres "
                      "éléments du résultat global -280 » + « Impôts relatifs aux autres éléments du résultat global +108 » "
                      "+ « Gains / pertes actuariels -9 » (tableau en millions de dirhams, arrondi à l'unité)"},
}


FAMILLE_NOTE_PAR_DEFAUT: str = "autre"


def famille_note(ticker: str) -> str:
    """La famille de notation fondamentale d'un titre (liste explicite)."""
    for fam, titres in FAMILLES_NOTE.items():
        if ticker in titres:
            return fam
    return FAMILLE_NOTE_PAR_DEFAUT


def est_suspendu(ticker: str, date_iso: str | None = None) -> dict | None:
    """Renvoie la suspension en vigueur à `date_iso`, ou None.

    `date_iso` par défaut : aujourd'hui. Le dict renvoyé est celui du registre —
    ne pas le muter, il est partagé.
    """
    periodes = SUSPENSIONS.get(ticker)
    if not periodes:
        return None
    jour = (date_iso or datetime.now().strftime("%Y-%m-%d"))[:10]
    for p in periodes:
        if jour < p["depuis"]:
            continue
        reprise = p.get("reprise")
        if reprise is None or jour < reprise:
            return p
    return None


def derniere_reprise_remise_a_neuf(ticker: str, jusqu_au: str | None = None) -> str | None:
    """La dernière reprise de cotation, au plus tard à `jusqu_au`, qui porte une
    RÉFÉRENCE REMISE À NEUF au registre (`reference_impliquee`), ou None.

    ⚠️ Règle du 03/11/2026 (accord d'Abd Moutalib, R8/R11). L'abstention de
    reprise (20 séances sans indicateurs ni signal) et la relance de la fenêtre
    de risque supposent que les cours d'avant décrivent un AUTRE régime de prix
    — vrai pour CMT, repartie sur 2 217 DH au lieu de 4 501 après OPA. Une
    reprise sans nouvelle référence (MNG le 03/11 : deux séances suspendues
    « en attente d'informations », nombre d'actions inchangé, variation calculée
    sur la clôture d'avant) ne change pas de régime : le titre retrouve signal,
    indicateurs et risque dès qu'il cote.

    `jusqu_au` (date d'analyse ou dernière séance close) : une reprise
    postérieure est ignorée — sans cette borne, un rejeu daté pendant la
    suspension publiait à la fois `suspendu` et `reprise_recente`.
    """
    dates = [p["reprise"] for p in SUSPENSIONS.get(ticker, [])
             if p.get("reprise") and p.get("reference_impliquee")
             and (jusqu_au is None or p["reprise"] <= str(jusqu_au)[:10])]
    return max(dates) if dates else None


def adjust_splits(ticker: str, candles: list, date_key: str = "d") -> list:
    """Ajuste les cours pré-split d'une série FRAÎCHEMENT téléchargée.

    `candles` : liste de dicts façon {"d": "YYYY-MM-DD", "o","h","l","c","v"}.
    Les champs de prix antérieurs à chaque date d'effet sont divisés par le ratio.
    Le volume n'est PAS touché (unité non homogène entre sources).

    ⚠️ Ne JAMAIS appliquer à des candles déjà stockées/ajustées : le second
    passage re-diviserait les cours (double split). À n'utiliser que sur la
    sortie brute d'une source externe, avant fusion avec l'existant.
    """
    splits = SPLITS.get(ticker)
    if not splits or not candles:
        return candles
    for sp in splits:
        eff, ratio = sp["date"], sp["ratio"]
        for k in candles:
            if str(k.get(date_key, ""))[:10] < eff:
                for f in ("o", "h", "l", "c"):
                    if isinstance(k.get(f), (int, float)):
                        k[f] = round(k[f] / ratio, 2)
    return candles


# 19 tickers actifs du pipeline BVC (MASI 1)
TICKERS_ACTIFS: list = [
    "ADH", "ADI", "AKD", "CASH", "CFGB", "CMGP", "CMT", "CSR",
    "MNG", "MSA", "RDS", "RIS", "SGTM", "SMI", "SNA", "SOT",
    "SRM", "TGCC", "VCNE",
]

# Tous les tickers uniques de la BVC (TGCC/SNA = formes canoniques, TGC/SON exclus)
# 77 valeurs — ordre : grande cap → moyenne → petite
# ⚠️ Valeurs RADIÉES de la cote — exclues de toute analyse.
# Une société radiée n'a plus de cours : aucune source ne la sert, elle tombe
# jusqu'au dernier repli qui la recopie d'un run à l'autre, indéfiniment. Le
# terminal affichait ainsi Timar à 195 DH avec un PER, vingt-sept mois après sa
# sortie de cote — et son cours de retrait était de 660 DH, pas 195.
#
#   SAM  SAMIR   suspendue depuis le 06/08/2015, cours figé à 127,80,
#                liquidation judiciaire depuis 2016 — jamais intégrée
#   TIM  Timar   radiée le 10/06/2024, après une offre publique de retrait
#                obligatoire de Financière Clasquin Euromed à 660 DH
#                (franchissement du seuil de 95 %)
#
# Vérifié le 01/09/2026 : Timar est absente du bulletin officiel de la BVC
# (81 instruments) comme du flux CDG en direct (81 instruments).
VALEURS_RADIEES: dict = {
    "SAM": {"date": "2015-08-06", "motif": "suspension prolongée, liquidation judiciaire"},
    "TIM": {"date": "2024-06-10", "motif": "offre publique de retrait obligatoire à 660 DH"},
}

TICKERS_ALL: list = [
    # Grandes capitalisations
    "IAM", "ATW", "BCP", "BOA", "CIH", "CDM", "WAF",
    "LHM", "GAZ", "ATL", "HPS", "LBV", "LES", "TQA", "MRL", "TMA",
    "CMT", "MNG", "SMI",
    # Moyennes capitalisations
    "AKD", "ARD", "SAF", "OUL", "CIM", "CTM", "ZLD",
    "SOT", "MSA", "ADI", "ADH", "TGCC", "CFGB", "CASH", "SGTM",
    "CMGP", "VCNE", "RIS", "CSR", "SNA", "SRM", "RDS",
    "ALU", "MGL", "DAR", "IMI", "DTT",
    # Petites capitalisations
    "DSW", "MOX", "STR", "SNP", "SLM", "JET", "M2M",   # TIM retiré : radiée le 10/06/2024
    "INV", "S2M", "COL", "AFM", "AGM", "FNB", "BAL", "NEJ",
    "HAL", "BMC", "CAR", "AFI", "MIC", "MUT", "ENK", "EQD",
    "DHO", "PPM", "REB", "SBS", "STK", "UNI", "IBM",
    # Ajouts du 10/08/2026 — T2S est l'introduction du 27/07/2026
    "T2S", "MDP", "DLM", "DIS",
    # Ajout du 17/11/2026, accord d'Abd Moutalib (R2) — introduction du 16/11/2026
    "NRJ",
    # Ajout du 26/11/2026, accord d'Abd Moutalib (R2) — introduction du 25/11/2026
    "LPH",
]


# ─────────────────────────────────────────────────────────────────────────────
# Conversions de valeurs — registre créé le 01/12/2026 (Label'Vie → LBG)
# ─────────────────────────────────────────────────────────────────────────────
#
# Une valeur RADIÉE le jour même où une autre est ADMISE en échange de ses
# actions (fusion-absorption, IPO-fusion). Fait juridique, constaté sur pièce
# (R11) : il ne se déduit pas de ce qu'une source cesse de servir un code.
#
# ⚠️ LE BASCULEMENT SE FAIT PAR LA DATE, JAMAIS AVANT. `TICKERS_ALL` (l'univers
# collecté et publié) et `VALEURS_RADIEES` sont calculés à l'import pour le
# jour de référence (`jour_univers`) : avant `date`, l'ancienne valeur est dans
# l'univers et la nouvelle n'y est pas ; à partir de `date`, la nouvelle prend
# la place de l'ancienne, qui passe aux radiées. Un rejeu daté
# (`BVC_DATE_ANALYSE`) voit l'univers de sa date.
#
# ⚠️ HISTORIQUE (R11) — décision du 01/12/2026, voir `historique` :
#   · le NOMBRE D'ACTIONS par porteur change (8 LBG pour 11 LBV, prospectus
#     p. 14) et le cours d'admission vaut clôture LBV × 11/8 (p. 14 et p. 18,
#     avis p. 1) : la valeur de la position est inchangée À L'ADMISSION
#     (8 × 11/8 × P = 11 × P). Une série qui ferait suivre LBV par LBG DOIT donc
#     multiplier les cours de LBV par 11/8 ; la rattacher telle quelle
#     inventerait un saut de +37,5 % le 15/12.
#   · mais LBG n'est PAS le même émetteur : Label'Vie est dissoute (prospectus
#     de fusion, p. 25), LBG est Retail Holding — 1 168 395 actions existantes
#     (52,5 % du capital après l'opération, p. 25), d'autres filiales (Modes &
#     Nuances…, prospectus de fusion p. 39), un nouvel ISIN. Les cours de LBV ne
#     sont pas des cours de LBG ; les recopier, même ajustés, ferait calculer
#     MM200, RSI et Score BVC de LBG sur un autre titre — un changement de
#     méthode du score publié, qui relève de R8 (mesure + accord).
#   ⇒ `historique: "non_rattache"` : la série de LBV reste ce qu'elle était,
#     close au 03/12, archivée sous LBV ; LBG commence sa propre série le 15/12
#     (le 15/12, Score BVC NON_CALCULABLE : la semaine close au 11/12 ne
#     contient aucune séance de LBG — tests/test_conversion_lbv_lbg.py). `facteur_cours`
#     est inscrit pour qu'un rattachement, s'il est décidé, ne se fasse qu'ajusté.
CONVERSIONS: dict = {
    "LBV": {
        "vers": "LBG",
        "date": "2026-12-15",
        "nature": "fusion-absorption de Label'Vie par Retail Holding (« Label Vie Groupe »), "
                  "introduite par cotation directe",
        "parite": {"nouvelles": 8, "anciennes": 11},
        "facteur_cours": 11 / 8,
        "historique": "non_rattache",
        "rompus": "au plus 10 actions Label'Vie non converties, rachetées de gré à gré le 15/12/2026 "
                  "(prospectus p. 23 et p. 32)",
        "radiation_maroclear": "2026-12-29",
        "source": ("Bourse de Casablanca, avis AV-2026-147 du 27/11/2026, p. 1-2 (formule du cours "
                   "d'admission ; étape 7 du 15/12/2026 : admission de LBG et « Radiation des actions "
                   "Label'Vie de la cote ») ; prospectus VI/EM/035/2026, p. 14 (parité), p. 18 (parité "
                   "induite 5 928 / 4 307), p. 30-31 (calendrier, radiation Maroclear le 29/12/2026) ; "
                   "prospectus de fusion VI/EM/034/2026, p. 25 (dissolution sans liquidation de Label'Vie)"),
        "url": "https://www.casablanca-bourse.com/sites/default/files/avis/2026-11/av-2026-147_fr.pdf",
        "piece": "datasets/pieces/LBV/index.json",
        "citations": [
            {"piece": "av-2026-147_fr.pdf", "page": 1,
             "texte": "Dernier cours de clôture de Label'Vie précédent sa suspension d'admission de cotation x 11/8"},
            {"piece": "av-2026-147_fr.pdf", "page": 2, "texte": "Ticker LBG"},
            {"piece": "av-2026-147_fr.pdf", "page": 2,
             "texte": "- Radiation des actions Label'Vie de la cote de la Bourse de Casablanca"},
            {"piece": "retail-holding_ipo_035_2026.pdf", "page": 14,
             "texte": "à raison de 8 actions Retail Holding pour 11 actions Label'Vie."},
            {"piece": "retail-holding_ipo_035_2026.pdf", "page": 15, "texte": "Code ISIN MA0000012908"},
            {"piece": "Fusion_LBV RH_034_2026.pdf", "page": 25,
             "texte": "La fusion entrainera la dissolution sans liquidation de Label'Vie."},
        ],
    },
}


def jour_univers() -> str:
    """Le jour (AAAA-MM-JJ) pour lequel l'univers est construit : celui de
    `BVC_DATE_ANALYSE` quand il est bien formé (rejeu), sinon aujourd'hui à
    l'heure du Maroc. La validation stricte de cette variable reste celle du
    moteur (`update_data.date_analyse`)."""
    import os
    import re as _re
    v = (os.environ.get("BVC_DATE_ANALYSE") or "").strip()
    if _re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        return v
    return heure_maroc().strftime("%Y-%m-%d")


def univers_au(jour: str, base: list | None = None) -> list:
    """L'univers collecté à `jour` : `base` (par défaut la liste écrite
    ci-dessus) où chaque valeur convertie à cette date est REMPLACÉE, à la même
    place, par celle qui lui succède, et où une introduction inscrite d'avance
    est AJOUTÉE le jour de son admission. Avant la date, rien ne change."""
    out = list(_TICKERS_ALL_ECRITS if base is None else base)
    for ancien, c in CONVERSIONS.items():
        if str(jour)[:10] >= c["date"] and ancien in out:
            out[out.index(ancien)] = c["vers"]
    # Une introduction inscrite AVANT sa première cotation (Watec, 24/12/2026)
    # entre dans l'univers le jour de son admission, jamais plus tôt. Les valeurs
    # d'une conversion sont déjà placées ci-dessus.
    admises = {c["vers"] for c in CONVERSIONS.values()}
    out += [t for t, e in INTRODUCTIONS.items()
            if t not in out and t not in admises and str(jour)[:10] >= e["date"]]
    return out


JOURS_ATTENTE_PREMIERE_COTATION = 5


def titres_attendus(publies, jour: str | None = None) -> set:
    """Les titres qu'un data.json du `jour` doit contenir, vu ceux qu'il publie.

    C'est l'univers entier, sauf UN cas (24/12/2026) : une introduction du
    registre que personne n'a encore cotée. Watec entre dans l'univers le 24/12
    à minuit ; sa première cotation est à 9h30 et les sources peuvent tarder.
    Sans cours, le moteur ne publie rien (jamais un cours inventé), et la garde
    refusait alors les 82 autres titres pour celui-là.

    L'absence n'est admise que pendant `JOURS_ATTENTE_PREMIERE_COTATION` jours
    et tant qu'aucune chandelle du titre n'existe : ensuite, un titre manquant
    redevient une erreur (R1)."""
    from datetime import date, timedelta
    from pathlib import Path as _Path
    j = date.fromisoformat(str(jour or jour_univers())[:10])
    publies = set(publies)
    chandelles = _Path(__file__).resolve().parent / "pipeline" / "candles"
    en_attente = {
        t for t, e in INTRODUCTIONS.items()
        if t not in publies
        and timedelta(0) <= j - date.fromisoformat(e["date"]) < timedelta(days=JOURS_ATTENTE_PREMIERE_COTATION)
        and not (chandelles / f"{t}.json").exists()}
    return set(univers_au(j.isoformat())) - en_attente


def radiees_au(jour: str) -> dict:
    """`VALEURS_RADIEES` augmentées des valeurs radiées par conversion à `jour`."""
    out = dict(_VALEURS_RADIEES_ECRITES)
    for ancien, c in CONVERSIONS.items():
        if str(jour)[:10] >= c["date"]:
            out[ancien] = {"date": c["date"],
                           "motif": f"{c['nature']} — remplacée par {c['vers']} "
                                    f"({c['parite']['nouvelles']} pour {c['parite']['anciennes']})",
                           "source": c["source"]}
    return out


def conversion(ticker: str) -> dict | None:
    """L'entrée de CONVERSIONS qui concerne `ticker`, comme ancienne valeur
    (« radiee ») ou comme nouvelle (« admise »), avec son rôle ; None sinon."""
    for ancien, c in CONVERSIONS.items():
        if ticker == ancien:
            return {**c, "ancien": ancien, "role": "radiee"}
        if ticker == c["vers"]:
            return {**c, "ancien": ancien, "role": "admise"}
    return None


_TICKERS_ALL_ECRITS: list = list(TICKERS_ALL)
_VALEURS_RADIEES_ECRITES: dict = dict(VALEURS_RADIEES)
TICKERS_ALL = univers_au(jour_univers())
VALEURS_RADIEES = radiees_au(jour_univers())


# ─────────────────────────────────────────────────────────────────────────────
# Événements de cote — VUE UNIQUE, lot 1c (19/12/2026)
# ─────────────────────────────────────────────────────────────────────────────
#
# Un changement de code (introduction, conversion LBV → LBG, radiation,
# suspension et reprise, split) est inscrit dans SON registre, sur pièce (R11) :
# INTRODUCTIONS, CONVERSIONS, VALEURS_RADIEES, SUSPENSIONS, SPLITS. Ces
# registres ne changent pas. Ce qui manquait, c'est un endroit unique qui dise
# « que se passe-t-il à la cote, et quand » : le 15/12 (LBG) et le 16/11 (NRJ),
# la publication s'est arrêtée 27 et 16 heures parce que le jour J n'avait été
# répété nulle part. `evenements_cote()` est la seule lecture chronologique des
# cinq registres ; `tools/repetition_evenement.py` la lit pour rejouer la garde
# de publication au jour J. Procédure : docs/PROCEDURE_CHANGEMENT_DE_CODE.md.

def evenements_cote(depuis: str | None = None, jusqu_au: str | None = None) -> list[dict]:
    """Tous les événements datés des registres de cote, triés par date.

    Chaque entrée : {"date", "ticker", "nature", "registre"} et, selon la
    nature, "vers" / "depuis_ticker" (conversion), "prix" (introduction),
    "ratio" (split). Natures : introduction, conversion_radiation,
    conversion_admission, radiation, suspension, reprise, split.
    """
    ev: list[dict] = []
    for tk, e in INTRODUCTIONS.items():
        ev.append({"date": e["date"], "ticker": tk, "nature": "introduction",
                   "prix": e.get("prix"), "registre": "INTRODUCTIONS"})
    for ancien, c in CONVERSIONS.items():
        ev.append({"date": c["date"], "ticker": ancien, "nature": "conversion_radiation",
                   "vers": c["vers"], "registre": "CONVERSIONS"})
        ev.append({"date": c["date"], "ticker": c["vers"], "nature": "conversion_admission",
                   "depuis_ticker": ancien, "registre": "CONVERSIONS"})
    for tk, e in _VALEURS_RADIEES_ECRITES.items():
        ev.append({"date": e["date"], "ticker": tk, "nature": "radiation",
                   "registre": "VALEURS_RADIEES"})
    for tk, lst in SUSPENSIONS.items():
        for e in lst:
            if e.get("depuis"):
                ev.append({"date": e["depuis"], "ticker": tk, "nature": "suspension",
                           "registre": "SUSPENSIONS"})
            if e.get("reprise"):
                ev.append({"date": e["reprise"], "ticker": tk, "nature": "reprise",
                           "registre": "SUSPENSIONS"})
    for tk, lst in SPLITS.items():
        for e in lst:
            ev.append({"date": e["date"], "ticker": tk, "nature": "split",
                       "ratio": e.get("ratio"), "registre": "SPLITS"})
    ev = [e for e in ev if (depuis is None or e["date"] >= depuis)
          and (jusqu_au is None or e["date"] <= jusqu_au)]
    return sorted(ev, key=lambda e: (e["date"], e["ticker"], e["nature"]))


# ⚠️ SCORE CANONIQUE — 29/09/2026 → 06/11/2026. `SCORE_VERSION` était la
# version de la formule qui produisait la note publiée (`v53`) et son signal
# (`sig`), émise sur chaque titre et sur chaque séance de
# pipeline/score_history.json. La note v5.3 est RETIRÉE le 06/11/2026 (lot 2,
# décision d'Abd Moutalib : « l'ancien scoring doit disparaître ») et la
# constante avec elle ; la version du score publié est `score_bvc.version`
# (pipeline/score_bvc.py::VERSION). Historique des versions, pour relire les
# séances de score_history.json :
#   v5.3-gel-nlp-2026-09-29 : Fond 65,28 / Tech 34,72 / NLP 0 (25/09), six
#   bonus du corpus retirés et ACHAT FORT suspendu (29/09).
#   v5.3-sans-note-figee-2026-09-29 : la pénalité « Upside négatif » se
#   déclenche sur la note calculée, plus sur la table saisie le 03/06.
#   v5.3-sans-invention-2026-09-30 : plus aucun indicateur technique
#   inventé (RSI 50, MA = cours, extrêmes ±15 %, recopie du run précédent) ;
#   la pénalité « Upside négatif » lit l'upside PUBLIÉ, objectifs périmés
#   retirés.
#   v5.3-sans-malus-figes-2026-09-30 : « Red flags » et « Upside négatif »
#   gelés (table FOND_DATA écrite en dur) ; les alertes sont calculées,
#   expliquées et affichées, sans effet sur la note.
#   v5.3-seances-echangees-2026-09-30 : le RSI ne compte que les séances
#   réellement échangées (un jour sans transaction n'est pas une cotation).
#   v5.3-ratios-publies-2026-10-01 : ROIC, dette nette / EBITDA et
#   conversion de trésorerie lus dans les ratios calculés sur comptes
#   publiés quand ils existent, à la place de la saisie de juin (MSA tenu à
#   l'écart jusqu'au recoupement de son ROIC).
#   v5.3-per-publie-2026-10-01 : la valorisation lit le PER sur douze mois
#   des comptes publiés (cours ÷ BPA 12 mois) au lieu du `forward_per` saisi.
#   v5.3-financieres-roe-2026-10-02 : banques, assurances et sociétés de
#   financement notées sur le ROE publié (vérifié à la main), plus jamais sur
#   un ROIC, une dette / EBITDA ou une conversion saisis.
#   v5.3-sans-saisie-2026-10-02 : plus aucune saisie lue par la note — WACC
#   de référence unique (10 %), modificateurs momentum / rerating / cycle
#   retirés (33 titres bonifiés de +0,25 à +1,0, aucun pénalisé), croissance
#   et PER seulement tirés des comptes, sinon non évalués.
#   v5.3-fond-sectoriel-2026-10-10 : la note fondamentale suit la FAMILLE du
#   titre (banque, assurance, foncière, promoteur, mines…, voir FAMILLES_NOTE),
#   valorisations relatives à la médiane de la famille ; un critère sans donnée
#   s'abstient ; moins de la moitié du poids : « Données insuffisantes ». Les
#   poids des piliers (65,28 / 34,72 / 0) ne changent pas.
#   v5.3-croissance-pb-2026-10-27 : accord R8 d'Abd Moutalib du 22/10/2026
#   (audit verificateur-finance, lot B). Croissance : une partie absente (BPA
#   ou CA) est retirée et le poids restant remis à l'échelle, plus jamais
#   comptée 0 % (B1) ; base S1 2025 négative → pas de croissance BPA, même
#   quand l'émetteur publie un pourcentage (B2, HPS). P/B : nombre d'actions
#   de la capitalisation (B3, T2S) et fonds propres les plus récents relevés
#   sur pièce, 30/06/2026 quand ils existent (B4). Poids des piliers inchangés.
#   v5.3-non-comparable-2026-10-27 : accord R8 d'Abd Moutalib du 27/10/2026.
#   Aucune note ne change. Règle A : titre très peu liquide (technique
#   neutralisée ET montant médian < SEUIL_NON_COMPARABLE_DH) → signal « Non
#   comparable (liquidité) », `_meta.non_comparable`, classé après les titres
#   comparables. Règle B : foncière sans note par métier → « Couverture
#   partielle » (étiquette seule).
#   v5.3-poids-sans-heure-2026-11-03 : accord R8 d'Abd Moutalib du 03/11/2026.
#   La pondération ne dépend plus de l'heure du run : le bonus « marché
#   fermé » (+0,05 fond / −0,05 tech) s'applique quel que soit
#   `market_status`. Base Fond 72,22 / Tech 27,78 (était 65,28 / 34,72 en
#   séance). La note du soir ne change pas ; celle des runs en séance s'y
#   aligne (MNG suspendu : 6,63 en séance, 6,76 le soir, les 30/10 et 02/11).
#   (fin) dernière version publiée : v5.3-poids-sans-heure-2026-11-03.
# ⚠️ MODE COMPARAISON (11/10/2026). Abd Moutalib a validé le principe d'une note
# par métier (10/10) mais exige des corrections avant toute bascule : tant que
# cet interrupteur est FAUX, la confiance et le plancher de publication restent
# ceux de la grille ACTUELLE ; la note par famille est calculée et publiée À
# CÔTÉ (`note_fond_metier`), et sa panne n'interrompt pas le run. Le passer à
# vrai est une décision, pas un correctif : il change les deux points
# d'application (update_data.appliquer_note_sectorielle et
# pipeline/collect_financial_data.py). ⚠️ Depuis le 06/11/2026 (retrait de la
# note v5.3), il ne touche plus aucune note publiée : `score_fond`, `v53` et le
# signal qu'il remplaçait n'existent plus.
NOTE_METIER_PUBLIEE: bool = False
