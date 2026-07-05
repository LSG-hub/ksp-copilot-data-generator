"""
config.py — the NCRB-grounded "world model" for the KSP synthetic FIR generator.

Every distribution here is DELIBERATE and traceable to real data (see
../docs/crime-research.md): NCRB "Crime in India" crime-rate ratios, Karnataka's
cybercrime concentration, real charge-sheet/conviction rates, and the IPC->BNS
(1 July 2024) legal transition. The generator (generate.py) reads this to plant
patterns the KSP Copilot app is meant to rediscover.

Nothing here correlates crime with caste/religion — that is deliberately avoided.
"""

# ----------------------------------------------------------------------------
# Global parameters
# ----------------------------------------------------------------------------
SEED = 20260705              # fixed -> reproducible demos
NUM_CASES = 4000             # "a few thousand", inspectable, pattern-rich
YEAR_START = 2022            # 5-year window shows the cyber explosion + BNS switch
YEAR_END = 2026              # cases registered Jan 2022 .. Jun 2026

# IPC -> BNS transition. Cases registered on/after this date cite BNS sections.
BNS_CUTOVER = "2024-07-01"

# Cybercrime year multiplier (NCRB: KA cyber ~doubled yearly; national +217% '18-'23).
CYBER_YEAR_MULTIPLIER = {2022: 0.55, 2023: 1.0, 2024: 1.45, 2025: 1.9, 2026: 2.1}
# Mild organic growth for everything else.
BASE_YEAR_MULTIPLIER = {2022: 0.9, 2023: 0.95, 2024: 1.0, 2025: 1.05, 2026: 1.1}

# Festival months boost festival-sensitive crime (Dussehra/Deepavali/year-end).
FESTIVAL_MONTHS = {9: 1.3, 10: 1.7, 11: 1.5, 12: 1.25}
# Weekend multiplier for weekend-sensitive crime (assault/violence/drunk driving).
WEEKEND_MULTIPLIER = 1.5

# ----------------------------------------------------------------------------
# Nationality / States
# ----------------------------------------------------------------------------
NATIONALITIES = {1: "Indian", 2: "Bangladeshi", 3: "Nigerian", 4: "Nepali"}
STATES = [
    (29, "Karnataka", 1), (33, "Tamil Nadu", 1), (32, "Kerala", 1),
    (36, "Telangana", 1), (27, "Maharashtra", 1), (28, "Andhra Pradesh", 1),
    (30, "Goa", 1),
]
HOME_STATE_ID = 29

# ----------------------------------------------------------------------------
# Districts — real Karnataka districts with approx centroids + profile.
# pop_weight ~ relative case volume; urban (0 rural .. 1 metro) drives crime mix
# (esp. cybercrime concentration).  DistrictID is 4 digits (used in CrimeNo).
# ----------------------------------------------------------------------------
KA_DISTRICTS = [
    # id, name, lat, lon, pop_weight, urban
    (4301, "Bengaluru Urban", 12.9716, 77.5946, 34.0, 1.00),
    (4302, "Bengaluru Rural", 13.1500, 77.6000, 3.0, 0.45),
    (4303, "Mysuru", 12.2958, 76.6394, 6.0, 0.70),
    (4304, "Mandya", 12.5220, 76.9000, 3.0, 0.30),
    (4305, "Hassan", 13.0050, 76.1000, 3.0, 0.30),
    (4306, "Tumakuru", 13.3400, 77.1000, 4.0, 0.40),
    (4307, "Kolar", 13.1300, 78.1300, 2.5, 0.30),
    (4308, "Chikkaballapura", 13.4300, 77.7200, 2.0, 0.25),
    (4309, "Ramanagara", 12.7200, 77.2800, 2.0, 0.30),
    (4310, "Chitradurga", 14.2300, 76.4000, 2.5, 0.25),
    (4311, "Davanagere", 14.4700, 75.9200, 3.5, 0.50),
    (4312, "Ballari", 15.1400, 76.9200, 3.5, 0.45),
    (4313, "Vijayanagara", 15.3300, 76.4600, 2.0, 0.30),
    (4314, "Koppal", 15.3500, 76.1500, 2.0, 0.25),
    (4315, "Raichur", 16.2000, 77.3600, 2.5, 0.30),
    (4316, "Kalaburagi", 17.3300, 76.8300, 4.0, 0.55),
    (4317, "Yadgir", 16.7700, 77.1400, 1.5, 0.20),
    (4318, "Bidar", 17.9100, 77.5200, 2.5, 0.35),
    (4319, "Vijayapura", 16.8300, 75.7100, 3.0, 0.35),
    (4320, "Bagalkote", 16.1800, 75.7000, 2.5, 0.30),
    (4321, "Belagavi", 15.8500, 74.5000, 5.0, 0.55),
    (4322, "Dharwad", 15.4600, 75.0100, 4.5, 0.65),   # Hubballi-Dharwad
    (4323, "Gadag", 15.4300, 75.6300, 1.5, 0.30),
    (4324, "Haveri", 14.7900, 75.4000, 2.0, 0.25),
    (4325, "Uttara Kannada", 14.8000, 74.1300, 2.5, 0.30),
    (4326, "Dakshina Kannada", 12.8700, 74.8800, 5.0, 0.78),  # Mangaluru: cyber + narcotics hub
    (4327, "Udupi", 13.3400, 74.7400, 2.5, 0.58),
    (4328, "Chikkamagaluru", 13.3200, 75.7700, 2.0, 0.25),
    (4329, "Shivamogga", 13.9300, 75.5700, 3.0, 0.45),
    (4330, "Chamarajanagara", 11.9200, 76.9400, 1.5, 0.20),
    (4331, "Kodagu", 12.4200, 75.7400, 1.5, 0.25),
]

# Out-of-state districts, used ONLY as arrest/surrender locations (cross-border).
OTHER_STATE_DISTRICTS = [
    # id, name, state_id, lat, lon
    (5001, "Chennai", 33, 13.0827, 80.2707),
    (5002, "Hyderabad", 36, 17.3850, 78.4867),
    (5003, "Ernakulam", 32, 9.9816, 76.2999),
    (5004, "Mumbai", 27, 19.0760, 72.8777),
    (5005, "Panaji", 30, 15.4909, 73.8278),
    (5006, "Hosur", 33, 12.7409, 77.8253),   # TN, just across the Bengaluru border
]

# ----------------------------------------------------------------------------
# Police org
# ----------------------------------------------------------------------------
UNIT_TYPES = [
    (1, "State Police Headquarters", "State", 1),
    (2, "Commissionerate", "City", 2),
    (3, "Police Range", "State", 3),
    (4, "District Police Office", "District", 4),
    (5, "Sub-Division", "District", 5),
    (6, "Circle Office", "District", 6),
    (7, "Police Station", "City", 7),
]
RANKS = [
    (1, "Director General of Police", 1), (2, "Additional Director General of Police", 2),
    (3, "Inspector General of Police", 3), (4, "Deputy Inspector General of Police", 4),
    (5, "Superintendent of Police", 5), (6, "Additional Superintendent of Police", 6),
    (7, "Deputy Superintendent of Police", 7), (8, "Police Inspector", 8),
    (9, "Police Sub-Inspector", 9), (10, "Assistant Sub-Inspector", 10),
    (11, "Head Constable", 11), (12, "Police Constable", 12),
]
DESIGNATIONS = [
    (1, "Station House Officer", 1), (2, "Investigating Officer", 2),
    (3, "Circle Inspector", 3), (4, "Sub-Divisional Police Officer", 4),
    (5, "District SP", 5),
]
BLOOD_GROUPS = {1: "O+", 2: "O-", 3: "A+", 4: "A-", 5: "B+", 6: "B-", 7: "AB+", 8: "AB-"}
GENDERS = {1: "Male", 2: "Female", 3: "Transgender"}

# ----------------------------------------------------------------------------
# Crime taxonomy
# ----------------------------------------------------------------------------
CRIME_HEADS = [
    (1, "Crimes Against Human Body"), (2, "Crimes Against Women"),
    (3, "Crimes Against Property"), (4, "Economic Offences"),
    (5, "Cyber Crime"), (6, "Crimes Against Public Order"),
    (7, "Narcotic Crimes"), (8, "Traffic & Negligence"),
    (9, "Other / Miscellaneous"),
]

ACTS = [
    ("IPC", "Indian Penal Code, 1860", "IPC"),
    ("BNS", "Bharatiya Nyaya Sanhita, 2023", "BNS"),
    ("ITACT", "Information Technology Act, 2000", "IT Act"),
    ("NDPS", "Narcotic Drugs and Psychotropic Substances Act, 1985", "NDPS Act"),
    ("MVACT", "Motor Vehicles Act, 1988", "MV Act"),
    ("ARMS", "Arms Act, 1959", "Arms Act"),
    ("CRPC", "Code of Criminal Procedure, 1973", "CrPC"),
    ("BNSS", "Bharatiya Nagarik Suraksha Sanhita, 2023", "BNSS"),
]

SECTION_DESCRIPTIONS = {
    # --- IPC ---
    ("IPC", "302"): "Punishment for murder",
    ("IPC", "307"): "Attempt to murder",
    ("IPC", "323"): "Voluntarily causing hurt",
    ("IPC", "324"): "Voluntarily causing hurt by dangerous weapons",
    ("IPC", "326"): "Voluntarily causing grievous hurt by dangerous weapons",
    ("IPC", "354"): "Assault on woman with intent to outrage modesty",
    ("IPC", "354D"): "Stalking",
    ("IPC", "363"): "Punishment for kidnapping",
    ("IPC", "366"): "Kidnapping/abducting woman to compel marriage",
    ("IPC", "376"): "Punishment for rape",
    ("IPC", "379"): "Punishment for theft",
    ("IPC", "380"): "Theft in dwelling house",
    ("IPC", "392"): "Punishment for robbery",
    ("IPC", "395"): "Punishment for dacoity",
    ("IPC", "397"): "Robbery/dacoity with attempt to cause death",
    ("IPC", "406"): "Punishment for criminal breach of trust",
    ("IPC", "419"): "Cheating by personation",
    ("IPC", "420"): "Cheating and dishonestly inducing delivery of property",
    ("IPC", "457"): "House-breaking by night",
    ("IPC", "498A"): "Husband/relative subjecting woman to cruelty",
    ("IPC", "304A"): "Causing death by negligence",
    ("IPC", "304B"): "Dowry death",
    ("IPC", "147"): "Punishment for rioting",
    ("IPC", "148"): "Rioting, armed with deadly weapon",
    # --- BNS (2023, in force 1 Jul 2024) ---
    ("BNS", "103"): "Punishment for murder",
    ("BNS", "109"): "Attempt to murder",
    ("BNS", "115"): "Voluntarily causing hurt",
    ("BNS", "118"): "Voluntarily causing grievous hurt by dangerous weapons",
    ("BNS", "74"): "Assault on woman with intent to outrage modesty",
    ("BNS", "78"): "Stalking",
    ("BNS", "137"): "Kidnapping",
    ("BNS", "87"): "Kidnapping/abducting woman to compel marriage",
    ("BNS", "64"): "Punishment for rape",
    ("BNS", "303"): "Theft",
    ("BNS", "305"): "Theft in dwelling / of means of transport",
    ("BNS", "309"): "Robbery",
    ("BNS", "310"): "Dacoity",
    ("BNS", "304"): "Snatching (new offence)",
    ("BNS", "316"): "Criminal breach of trust",
    ("BNS", "318"): "Cheating",
    ("BNS", "319"): "Cheating by personation",
    ("BNS", "331"): "House-trespass / house-breaking",
    ("BNS", "85"): "Cruelty by husband or relative",
    ("BNS", "80"): "Dowry death",
    ("BNS", "106"): "Causing death by negligence",
    ("BNS", "191"): "Rioting",
    ("BNS", "111"): "Organised crime",
    ("BNS", "112"): "Petty organised crime",
    # --- Special / procedural (unchanged across transition) ---
    ("ITACT", "66C"): "Identity theft",
    ("ITACT", "66D"): "Cheating by personation using computer resource",
    ("ITACT", "67"): "Publishing obscene material in electronic form",
    ("NDPS", "20"): "Contravention involving cannabis",
    ("NDPS", "21"): "Contravention involving manufactured drugs (incl. MDMA)",
    ("NDPS", "22"): "Contravention involving psychotropic substances",
    ("MVACT", "185"): "Driving under influence of alcohol/drugs",
    ("MVACT", "279"): "Rash and negligent driving",
    ("ARMS", "25"): "Illegal possession of arms",
    ("CRPC", "174"): "Police enquiry & report on unnatural death",
    ("BNSS", "194"): "Police enquiry & report on unnatural death (BNSS)",
}

# Outcome/disposal profiles derived from NCRB charge-sheet & conviction rates.
#   cs         = P(eventually charge-sheeted | investigated)
#   false      = P(closed as false / mistake of fact)   -> cstype 'B'
#   undetected = P(closed undetected / untraced)         -> cstype 'C'
#   conv       = P(conviction | reaches trial)           -> Disposed-Convicted vs Pending
# Remainder of probability mass stays Under-Investigation / Pending-Trial by case age.
OUTCOME_PROFILES = {
    "violent":      dict(cs=0.80, false=0.03, undetected=0.05, conv=0.40),
    "hurt":         dict(cs=0.85, false=0.06, undetected=0.04, conv=0.36),
    "women":        dict(cs=0.75, false=0.10, undetected=0.02, conv=0.25),
    "property":     dict(cs=0.45, false=0.05, undetected=0.30, conv=0.30),
    "economic":     dict(cs=0.55, false=0.08, undetected=0.15, conv=0.30),
    "cyber":        dict(cs=0.20, false=0.05, undetected=0.45, conv=0.30),  # ~35% disposal
    "publicorder":  dict(cs=0.86, false=0.05, undetected=0.03, conv=0.25),
    "special_high": dict(cs=0.95, false=0.01, undetected=0.02, conv=0.88),  # NDPS/MV/Arms
    "udr":          dict(cs=0.00, false=0.02, undetected=0.05, conv=0.00),
    "missing":      dict(cs=0.10, false=0.03, undetected=0.50, conv=0.00),
}

# CrimeSubHead definitions. weight = relative frequency (NCRB-informed; cyber
# additionally scaled by year & urbanness). ipc/bns = section lists for each era.
#   head, gravity, ipc[], bns[], age(mean,std), male_prob, urban_bias(0..1),
#   night_prob, weekend(bool), festival(bool), weight, category, outcome(profile),
#   cyber(bool), bns_only(bool, offence introduced only by BNS)
CRIME_SUBHEADS = {
    "Simple Hurt":        dict(head=1, gravity="Non-Heinous", ipc=[("IPC","323")], bns=[("BNS","115")], age=(31,11), male_prob=0.80, urban_bias=0.5, night_prob=0.45, weekend=True,  festival=True,  weight=14.0, category="FIR", outcome="hurt"),
    "Grievous Hurt":      dict(head=1, gravity="Non-Heinous", ipc=[("IPC","326"),("IPC","324")], bns=[("BNS","118")], age=(29,10), male_prob=0.85, urban_bias=0.5, night_prob=0.50, weekend=True,  festival=True,  weight=6.0,  category="FIR", outcome="hurt"),
    "Murder":             dict(head=1, gravity="Heinous",     ipc=[("IPC","302")], bns=[("BNS","103")], age=(32,10), male_prob=0.90, urban_bias=0.4, night_prob=0.60, weekend=True,  festival=False, weight=0.8,  category="FIR", outcome="violent"),
    "Attempt to Murder":  dict(head=1, gravity="Heinous",     ipc=[("IPC","307")], bns=[("BNS","109")], age=(30,9),  male_prob=0.90, urban_bias=0.5, night_prob=0.55, weekend=True,  festival=False, weight=1.5,  category="FIR", outcome="violent"),
    "Kidnapping":         dict(head=1, gravity="Heinous",     ipc=[("IPC","363"),("IPC","366")], bns=[("BNS","137"),("BNS","87")], age=(28,8), male_prob=0.85, urban_bias=0.45, night_prob=0.50, weekend=False, festival=False, weight=3.0, category="FIR", outcome="violent"),
    "Dowry Harassment":   dict(head=2, gravity="Non-Heinous", ipc=[("IPC","498A")], bns=[("BNS","85")], age=(34,8),  male_prob=0.70, urban_bias=0.5, night_prob=0.20, weekend=False, festival=False, weight=7.0,  category="FIR", outcome="women"),
    "Molestation":        dict(head=2, gravity="Non-Heinous", ipc=[("IPC","354")], bns=[("BNS","74")], age=(29,9),  male_prob=0.97, urban_bias=0.6, night_prob=0.45, weekend=True,  festival=True,  weight=5.0,  category="FIR", outcome="women"),
    "Rape":               dict(head=2, gravity="Heinous",     ipc=[("IPC","376")], bns=[("BNS","64")], age=(30,9),  male_prob=0.98, urban_bias=0.4, night_prob=0.55, weekend=False, festival=False, weight=1.4,  category="FIR", outcome="women"),
    "Dowry Death":        dict(head=2, gravity="Heinous",     ipc=[("IPC","304B"),("IPC","498A")], bns=[("BNS","80")], age=(35,8), male_prob=0.70, urban_bias=0.45, night_prob=0.25, weekend=False, festival=False, weight=0.8, category="FIR", outcome="women"),
    "Cyberstalking":      dict(head=2, gravity="Non-Heinous", ipc=[("IPC","354D"),("ITACT","67")], bns=[("BNS","78"),("ITACT","67")], age=(27,7), male_prob=0.92, urban_bias=0.9, night_prob=0.60, weekend=False, festival=False, weight=2.0, category="FIR", outcome="cyber", cyber=True),
    "Theft":              dict(head=3, gravity="Non-Heinous", ipc=[("IPC","379")], bns=[("BNS","303")], age=(26,9),  male_prob=0.85, urban_bias=0.7, night_prob=0.50, weekend=False, festival=True,  weight=16.0, category="FIR", outcome="property"),
    "Motor Vehicle Theft":dict(head=3, gravity="Non-Heinous", ipc=[("IPC","379")], bns=[("BNS","303")], age=(24,6),  male_prob=0.93, urban_bias=0.85, night_prob=0.70, weekend=False, festival=True,  weight=6.0, category="FIR", outcome="property"),
    "House Burglary":     dict(head=3, gravity="Non-Heinous", ipc=[("IPC","457"),("IPC","380")], bns=[("BNS","331"),("BNS","305")], age=(28,9), male_prob=0.90, urban_bias=0.6, night_prob=0.80, weekend=False, festival=True, weight=4.5, category="FIR", outcome="property"),
    "Robbery":            dict(head=3, gravity="Heinous",     ipc=[("IPC","392"),("IPC","397")], bns=[("BNS","309")], age=(25,7), male_prob=0.92, urban_bias=0.7, night_prob=0.65, weekend=True,  festival=True,  weight=3.0, category="FIR", outcome="property"),
    "Snatching":          dict(head=3, gravity="Non-Heinous", ipc=[("IPC","379")], bns=[("BNS","304")], age=(24,6), male_prob=0.93, urban_bias=0.8, night_prob=0.55, weekend=True, festival=True, weight=3.0, category="FIR", outcome="property", bns_only=True),
    "Dacoity":            dict(head=3, gravity="Heinous",     ipc=[("IPC","395")], bns=[("BNS","310")], age=(30,8),  male_prob=0.95, urban_bias=0.3, night_prob=0.75, weekend=False, festival=False, weight=0.6, category="FIR", outcome="property"),
    "Cheating / Fraud":   dict(head=4, gravity="Non-Heinous", ipc=[("IPC","420")], bns=[("BNS","318")], age=(35,10), male_prob=0.80, urban_bias=0.75, night_prob=0.25, weekend=False, festival=False, weight=6.0, category="FIR", outcome="economic"),
    "Criminal Breach of Trust": dict(head=4, gravity="Non-Heinous", ipc=[("IPC","406")], bns=[("BNS","316")], age=(38,10), male_prob=0.78, urban_bias=0.8, night_prob=0.15, weekend=False, festival=False, weight=2.0, category="FIR", outcome="economic"),
    "Online Financial Fraud": dict(head=5, gravity="Non-Heinous", ipc=[("ITACT","66D"),("IPC","420")], bns=[("ITACT","66D"),("BNS","318")], age=(29,8), male_prob=0.82, urban_bias=0.95, night_prob=0.40, weekend=False, festival=False, weight=12.0, category="FIR", outcome="cyber", cyber=True),
    "Identity Theft / Phishing": dict(head=5, gravity="Non-Heinous", ipc=[("ITACT","66C"),("IPC","419")], bns=[("ITACT","66C"),("BNS","319")], age=(28,7), male_prob=0.85, urban_bias=0.95, night_prob=0.45, weekend=False, festival=False, weight=5.0, category="FIR", outcome="cyber", cyber=True),
    "Rioting":            dict(head=6, gravity="Non-Heinous", ipc=[("IPC","147"),("IPC","148")], bns=[("BNS","191")], age=(28,9), male_prob=0.93, urban_bias=0.55, night_prob=0.40, weekend=True, festival=True, weight=2.0, category="FIR", outcome="publicorder"),
    "Drug Possession":    dict(head=7, gravity="Non-Heinous", ipc=[("NDPS","20")], bns=[("NDPS","20")], age=(26,7), male_prob=0.88, urban_bias=0.7, night_prob=0.55, weekend=True, festival=False, weight=3.0, category="FIR", outcome="special_high"),
    "Drug Trafficking":   dict(head=7, gravity="Heinous",     ipc=[("NDPS","21"),("NDPS","22")], bns=[("NDPS","21"),("NDPS","22")], age=(31,8), male_prob=0.90, urban_bias=0.6, night_prob=0.60, weekend=False, festival=False, weight=1.0, category="FIR", outcome="special_high"),
    "Drunk Driving":      dict(head=8, gravity="Non-Heinous", ipc=[("MVACT","185")], bns=[("MVACT","185")], age=(30,9), male_prob=0.94, urban_bias=0.8, night_prob=0.85, weekend=True, festival=True, weight=6.0, category="FIR", outcome="special_high"),
    "Rash Driving / Hit and Run": dict(head=8, gravity="Non-Heinous", ipc=[("MVACT","279"),("IPC","304A")], bns=[("MVACT","279"),("BNS","106")], age=(33,11), male_prob=0.90, urban_bias=0.7, night_prob=0.55, weekend=False, festival=False, weight=4.0, category="FIR", outcome="special_high"),
    "Arms Act Violation": dict(head=9, gravity="Non-Heinous", ipc=[("ARMS","25")], bns=[("ARMS","25")], age=(32,9), male_prob=0.95, urban_bias=0.5, night_prob=0.5, weekend=False, festival=False, weight=1.0, category="FIR", outcome="special_high"),
    "Unnatural Death":    dict(head=9, gravity="Non-Heinous", ipc=[("CRPC","174")], bns=[("BNSS","194")], age=(40,15), male_prob=0.60, urban_bias=0.5, night_prob=0.4, weekend=False, festival=False, weight=4.0, category="UDR", outcome="udr"),
    "Missing Person":     dict(head=9, gravity="Non-Heinous", ipc=[], bns=[], age=(25,15), male_prob=0.50, urban_bias=0.5, night_prob=0.3, weekend=False, festival=False, weight=3.0, category="PAR", outcome="missing"),
}

# ----------------------------------------------------------------------------
# Socio-demographic lookups (Karnataka-representative). caste/religion are
# sampled INDEPENDENTLY of crime and only for complainants — a deliberate
# no-profiling choice, defensible to judges.
# ----------------------------------------------------------------------------
CASTES = [
    (1, "General", 22), (2, "OBC", 40), (3, "Scheduled Caste", 20),
    (4, "Scheduled Tribe", 8), (5, "Lingayat", 14), (6, "Vokkaliga", 12),
    (7, "Brahmin", 6), (8, "Kuruba", 8), (9, "Not Stated", 5),
]
RELIGIONS = [
    (1, "Hindu", 84), (2, "Muslim", 13), (3, "Christian", 2), (4, "Jain", 1), (5, "Other", 1),
]
OCCUPATIONS = [
    (1, "Farmer"), (2, "Daily Wage Labourer"), (3, "Business"), (4, "Government Employee"),
    (5, "Private Employee"), (6, "Student"), (7, "Homemaker"), (8, "Driver"),
    (9, "Unemployed"), (10, "Software Professional"), (11, "Shopkeeper"),
    (12, "Teacher"), (13, "Auto/Cab Driver"), (14, "Self Employed"),
]
CASE_STATUSES = [
    (1, "Under Investigation"), (2, "Charge Sheeted"), (3, "Pending Trial"),
    (4, "Disposed - Convicted"), (5, "Disposed - Acquitted"),
    (6, "Closed - Undetected"), (7, "Closed - False / Mistake of Fact"),
]
CASE_CATEGORIES = [  # id, lookup, code(1st digit of CrimeNo)
    (1, "FIR", "1"), (2, "UDR", "3"), (3, "PAR", "4"), (4, "Zero FIR", "8"),
]
GRAVITY = [(1, "Heinous"), (2, "Non-Heinous")]
ARREST_TYPES = {1: "Arrest", 2: "Surrender"}
CS_TYPES = {"A": "Chargesheet", "B": "False Case", "C": "Undetected"}

# ----------------------------------------------------------------------------
# Name pools (Karnataka-weighted, multi-community). Recurring offenders reuse a
# fixed name so the app can do entity resolution to reconstruct networks.
# ----------------------------------------------------------------------------
MALE_FIRST = ["Manjunath","Ravi","Suresh","Prakash","Mahesh","Girish","Naveen","Kiran",
    "Santosh","Basavaraj","Shivakumar","Ramesh","Ganesh","Prasad","Vinay","Arun","Anil",
    "Nagaraj","Chandru","Umesh","Lokesh","Harish","Vijay","Praveen","Yogesh","Darshan",
    "Nikhil","Rakesh","Sunil","Venkatesh","Madhu","Srinivas","Deepak","Ashok","Gopala",
    "Mallikarjun","Siddharth","Abdul","Imran","Riyaz","Faizal","Johnson","Thomas","Ibrahim"]
FEMALE_FIRST = ["Lakshmi","Savitha","Geetha","Roopa","Divya","Ananya","Pavithra","Deepa",
    "Kavya","Shwetha","Rekha","Sushma","Nagarathna","Bhavya","Sowmya","Chaitra","Ashwini",
    "Vidya","Manjula","Padma","Sunitha","Ramya","Anitha","Shobha","Nayana","Ayesha",
    "Fathima","Mary","Shilpa","Bhagya"]
SURNAMES = ["Gowda","Hegde","Shetty","Rao","Reddy","Naik","Patil","Kulkarni","Desai",
    "Hebbar","Bhat","Acharya","Kamath","Nayak","Poojary","Murthy","Setty","Prabhu",
    "Kadam","Angadi","Biradar","Hiremath","Swamy","Rai","Ballal","Gurram","Jain","Shaikh"]
FOREIGN_NAMES = ["Emeka Okafor","Chinedu Obi","Rahman Sheikh","Tariq Alam","Bikash Thapa"]

# ----------------------------------------------------------------------------
# GANGS — the co-offender networks the app should rediscover. Grounded in
# documented Karnataka archetypes (see ../docs/crime-research.md §6).
# Members recur (as accused) across the gang's cases with a consistent name so
# entity resolution can reconstruct the network. `petty_organised` => cases on/
# after BNS cutover also carry BNS 112 (petty organised crime).
# ----------------------------------------------------------------------------
GANGS = [
    dict(name="Silk Board Interstate Bike-Lifting Ring", hero=True,
         crimes=["Motor Vehicle Theft","Theft","Snatching"],
         districts=[4301, 4302, 4303], members=7, num_cases=15,
         arrest_states=[29, 33], petty_organised=True),
    dict(name="Coastal Cyber Syndicate", hero=False,
         crimes=["Online Financial Fraud","Identity Theft / Phishing","Cheating / Fraud"],
         districts=[4326, 4327, 4301], members=6, num_cases=14,
         arrest_states=[29, 36], petty_organised=False),
    dict(name="Hubballi Chain-Snatching Gang", hero=False,
         crimes=["Snatching","Robbery","Theft"],
         districts=[4322, 4321, 4320], members=5, num_cases=10,
         arrest_states=[29], petty_organised=True),
    dict(name="North Karnataka Dacoity Group", hero=False,
         crimes=["Dacoity","Robbery","House Burglary"],
         districts=[4316, 4315, 4314], members=8, num_cases=8,
         arrest_states=[29, 36], petty_organised=False),
    dict(name="Ghost UPI Digital-Arrest Network", hero=False,
         crimes=["Online Financial Fraud","Identity Theft / Phishing"],
         districts=[4301, 4326], members=5, num_cases=12,
         arrest_states=[29, 27, 36], petty_organised=False),
    dict(name="Coastal MDMA Narcotics Cartel", hero=False,
         crimes=["Drug Trafficking","Drug Possession"],
         districts=[4326, 4327, 4301], members=6, num_cases=9,
         arrest_states=[29, 30], petty_organised=False),
]

# Non-gang "career criminals": lone repeat offenders (power-law recurrence).
NUM_CAREER_CRIMINALS = 70
CAREER_CASE_RANGE = (3, 8)   # each recurs in this many cases
