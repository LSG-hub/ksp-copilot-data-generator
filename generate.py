"""
generate.py — KSP synthetic FIR generator.

Reads config.py (the NCRB-grounded world model) and produces a fully
referential FIR dataset: master/lookup tables + CaseMaster and all related
transactional tables, with DELIBERATELY PLANTED patterns (hotspots, co-offender
gangs, repeat offenders, seasonal/temporal spikes, cyber year-ramp, IPC->BNS
timeline). Emits CSV + a SQLite DB + a ground-truth PATTERN_MANIFEST.md.

Usage:  python generate.py [num_cases]
Output: ./output/*.csv, ./output/ksp_crime.db, ./output/PATTERN_MANIFEST.md
"""
import csv, os, sys, json, math, random, sqlite3, datetime
import numpy as np
import config as C

# ---------------------------------------------------------------------------
# Infrastructure: id counters + table store
# ---------------------------------------------------------------------------
T = {}                      # table_name -> list[dict]
def add(table, row):
    T.setdefault(table, []).append(row)
    return row

_counters = {}
def nid(key, start=1):
    _counters[key] = _counters.get(key, start - 1) + 1
    return _counters[key]

CUTOVER = datetime.date.fromisoformat(C.BNS_CUTOVER)

def rng_setup():
    random.seed(C.SEED)
    np.random.seed(C.SEED % (2**32 - 1))

def wchoice(items, weights):
    return random.choices(items, weights=weights, k=1)[0]

def clamp_date(d):
    lo = datetime.date(C.YEAR_START, 1, 1)
    hi = datetime.date(C.YEAR_END, 6, 30)
    return max(lo, min(hi, d))

# ---------------------------------------------------------------------------
# Names / people
# ---------------------------------------------------------------------------
def person_name(gender_id, foreign=False):
    if foreign:
        return random.choice(C.FOREIGN_NAMES)
    first = random.choice(C.MALE_FIRST if gender_id == 1 else C.FEMALE_FIRST)
    return f"{first} {random.choice(C.SURNAMES)}"

# Planted-offender names (gangs + career criminals) are reserved so random
# auto-generated people never accidentally reuse them — keeps the ground-truth
# manifest exact. (Deliberate aliases can be added later as an edge case.)
RESERVED = set()
def gen_name(gender_id, foreign=False, reserve=False):
    for _ in range(60):
        nm = person_name(gender_id, foreign)
        if nm not in RESERVED:
            if reserve:
                RESERVED.add(nm)
            return nm
    nm = f"{person_name(gender_id, foreign)} {random.randint(1, 9999)}"
    if reserve:
        RESERVED.add(nm)
    return nm

def dob_for_age(age, ref_year):
    by = ref_year - age
    return datetime.date(by, random.randint(1, 12), random.randint(1, 28))

# ---------------------------------------------------------------------------
# 1. Reference / master tables
# ---------------------------------------------------------------------------
def build_reference():
    ref = {}

    # States
    for sid, name, nat in C.STATES:
        add("State", dict(StateID=sid, StateName=name, NationalityID=nat, Active=1))
    ref["state_ids"] = [s[0] for s in C.STATES]

    # Districts (KA + other-state)
    ka_ids = []
    for did, name, lat, lon, w, urban in C.KA_DISTRICTS:
        add("District", dict(DistrictID=did, DistrictName=name, StateID=C.HOME_STATE_ID, Active=1))
        ka_ids.append(did)
    for did, name, sid, lat, lon in C.OTHER_STATE_DISTRICTS:
        add("District", dict(DistrictID=did, DistrictName=name, StateID=sid, Active=1))
    ref["ka_district_ids"] = ka_ids
    ref["district_meta"] = {d[0]: dict(name=d[1], lat=d[2], lon=d[3], w=d[4], urban=d[5]) for d in C.KA_DISTRICTS}
    ref["other_district_meta"] = {d[0]: dict(name=d[1], state=d[2], lat=d[3], lon=d[4]) for d in C.OTHER_STATE_DISTRICTS}

    # Unit types, ranks, designations
    for uid, name, lvl, hier in C.UNIT_TYPES:
        add("UnitType", dict(UnitTypeID=uid, UnitTypeName=name, CityDistState=lvl, Hierarchy=hier, Active=1))
    for rid, name, hier in C.RANKS:
        add("Rank", dict(RankID=rid, RankName=name, Hierarchy=hier, Active=1))
    for did, name, so in C.DESIGNATIONS:
        add("Designation", dict(DesignationID=did, DesignationName=name, Active=1, SortOrder=so))

    # Socio-demographic lookups
    for cid, name, w in C.CASTES:
        add("CasteMaster", dict(caste_master_id=cid, caste_master_name=name))
    for rid, name, w in C.RELIGIONS:
        add("ReligionMaster", dict(ReligionID=rid, ReligionName=name))
    for oid, name in C.OCCUPATIONS:
        add("OccupationMaster", dict(OccupationID=oid, OccupationName=name))
    for sid, name in C.CASE_STATUSES:
        add("CaseStatusMaster", dict(CaseStatusID=sid, CaseStatusName=name))
    ref["status_id"] = {name: sid for sid, name in C.CASE_STATUSES}
    for cid, name, code in C.CASE_CATEGORIES:
        add("CaseCategory", dict(CaseCategoryID=cid, LookupValue=name))
    ref["cat"] = {name: dict(id=cid, code=code) for cid, name, code in C.CASE_CATEGORIES}
    for gid, name in C.GRAVITY:
        add("GravityOffence", dict(GravityOffenceID=gid, LookupValue=name))
    ref["gravity_id"] = {name: gid for gid, name in C.GRAVITY}

    # Acts + Sections
    for code, desc, short in C.ACTS:
        add("Act", dict(ActCode=code, ActDescription=desc, ShortName=short, Active=1))
    for (act, sec), desc in C.SECTION_DESCRIPTIONS.items():
        add("Section", dict(ActCode=act, SectionCode=sec, SectionDescription=desc, Active=1))

    # Crime heads / sub-heads
    for hid, name in C.CRIME_HEADS:
        add("CrimeHead", dict(CrimeHeadID=hid, CrimeGroupName=name, Active=1))
    sub_id = {}
    seq = 0
    for name, sh in C.CRIME_SUBHEADS.items():
        seq += 1
        sid = nid("subhead")
        sub_id[name] = sid
        add("CrimeSubHead", dict(CrimeSubHeadID=sid, CrimeHeadID=sh["head"], CrimeHeadName=name, SeqID=seq))
    ref["subhead_id"] = sub_id

    # CrimeHeadActSection (union of each subhead's sections under its head)
    seen = set()
    for name, sh in C.CRIME_SUBHEADS.items():
        for act, sec in (sh["ipc"] + sh["bns"]):
            key = (sh["head"], act, sec)
            if key in seen:
                continue
            seen.add(key)
            add("CrimeHeadActSection", dict(CrimeHeadID=sh["head"], ActCode=act, SectionCode=sec))

    return ref

# ---------------------------------------------------------------------------
# 2. Units (police stations) with hotspot geography + Employees + Courts
# ---------------------------------------------------------------------------
KA_AREA_NAMES = ["City","Town","Rural","North","South","East","West","Market","Extension",
    "Nagar","Layout","Cross","Circle","Gate","Peth","Colony","Halli","Road"]

def build_units_employees_courts(ref):
    state_hq = add("Unit", dict(UnitID=nid("unit", 1000), UnitName="Karnataka State Police HQ",
        TypeID=1, ParentUnit=None, NationalityID=1, StateID=C.HOME_STATE_ID, DistrictID=4301, Active=1))
    hq_id = state_hq["UnitID"]

    stations_by_district = {}
    hotspots_by_district = {}
    for did, meta in ref["district_meta"].items():
        # District police office (parent of stations)
        dpo = add("Unit", dict(UnitID=nid("unit"), UnitName=f"{meta['name']} District Police Office",
            TypeID=4, ParentUnit=hq_id, NationalityID=1, StateID=C.HOME_STATE_ID, DistrictID=did, Active=1))
        # Hotspot centres for this district (clusters incidents visibly)
        n_hot = 2 + int(round(meta["urban"] * 3))
        hotspots = [(meta["lat"] + np.random.normal(0, 0.035), meta["lon"] + np.random.normal(0, 0.035))
                    for _ in range(n_hot)]
        hotspots_by_district[did] = hotspots
        # Stations ~ proportional to population weight
        n_stations = max(3, int(round(meta["w"] / 2.0)))
        stns = []
        for i in range(n_stations):
            hc = random.choice(hotspots)
            slat = hc[0] + np.random.normal(0, 0.01)
            slon = hc[1] + np.random.normal(0, 0.01)
            area = random.choice(KA_AREA_NAMES)
            u = add("Unit", dict(UnitID=nid("unit"),
                UnitName=f"{meta['name']} {area} Police Station",
                TypeID=7, ParentUnit=dpo["UnitID"], NationalityID=1,
                StateID=C.HOME_STATE_ID, DistrictID=did, Active=1))
            u["_lat"], u["_lon"] = slat, slon   # transient geo (not a schema column)
            stns.append(u)
        stations_by_district[did] = stns

        # Court per district
        add("Court", dict(CourtID=nid("court"), CourtName=f"{meta['name']} District & Sessions Court",
            DistrictID=did, StateID=C.HOME_STATE_ID, Active=1))

    ref["court_by_district"] = {r["DistrictID"]: r["CourtID"] for r in T["Court"]}

    # Employees per station (SHO + IOs + constables); keep IO pool per district
    ios_by_district = {}
    for did, stns in stations_by_district.items():
        ios_by_district.setdefault(did, [])
        for st in stns:
            # SHO (Inspector)
            for rank_id, desig_id, count in [(8, 1, 1), (9, 2, 2), (10, 2, 1), (12, None, 3)]:
                for _ in range(count):
                    g = 1 if random.random() < 0.85 else 2
                    emp = add("Employee", dict(EmployeeID=nid("emp", 5000),
                        DistrictID=did, UnitID=st["UnitID"], RankID=rank_id,
                        DesignationID=desig_id if desig_id else 2,
                        KGID=f"KG{nid('kgid', 100000)}",
                        FirstName=person_name(g).split()[0],
                        EmployeeDOB=str(dob_for_age(random.randint(28, 55), 2024)),
                        GenderID=g, BloodGroupID=random.randint(1, 8),
                        PhysicallyChallenged=0,
                        AppointmentDate=str(dob_for_age(random.randint(1, 25), 2024))))
                    if rank_id in (8, 9, 10):    # investigating ranks
                        ios_by_district[did].append(emp["EmployeeID"])

    ref["stations_by_district"] = stations_by_district
    ref["hotspots_by_district"] = hotspots_by_district
    ref["ios_by_district"] = ios_by_district

# ---------------------------------------------------------------------------
# 3. Offender pool (gangs + career criminals)
# ---------------------------------------------------------------------------
class Person:
    __slots__ = ("name", "gender", "dob_year", "home", "gang", "leader", "foreign")
    def __init__(self, name, gender, dob_year, home, gang=None, leader=False, foreign=False):
        self.name, self.gender, self.dob_year, self.home = name, gender, dob_year, home
        self.gang, self.leader, self.foreign = gang, leader, foreign

def build_offender_pool(ref):
    gang_members = {}     # gang_name -> [Person]
    for g in C.GANGS:
        members = []
        for i in range(g["members"]):
            gender = 1 if random.random() < 0.92 else 2
            foreign = (random.random() < 0.12 and "Cyber" in g["name"]) or \
                      (random.random() < 0.10 and "Narcotics" in g["name"])
            p = Person(gen_name(gender, foreign, reserve=True), gender,
                       random.randint(1985, 2003), random.choice(g["districts"]),
                       gang=g["name"], leader=(i == 0), foreign=foreign)
            members.append(p)
        gang_members[g["name"]] = members

    career = []
    for _ in range(C.NUM_CAREER_CRIMINALS):
        gender = 1 if random.random() < 0.9 else 2
        career.append(Person(gen_name(gender, reserve=True), gender,
                      random.randint(1980, 2004), random.choice(ref["ka_district_ids"])))
    ref["gang_members"] = gang_members
    ref["career"] = career

# ---------------------------------------------------------------------------
# 4. Time / geo / narrative helpers
# ---------------------------------------------------------------------------
TIME_SLOTS = [("Night", range(0, 5)), ("Morning", range(5, 12)),
              ("Afternoon", range(12, 17)), ("Evening", range(17, 21)), ("Night", range(21, 24))]

def sample_month(year, festival, min_month=1):
    hi = 6 if year == C.YEAR_END else 12
    months = list(range(min(min_month, hi), hi + 1))
    w = []
    for m in months:
        base = 1.0
        if festival and m in C.FESTIVAL_MONTHS:
            base *= C.FESTIVAL_MONTHS[m]
        w.append(base)
    return wchoice(months, w)

def sample_incident_dt(sh, year, min_month=1):
    month = sample_month(year, sh.get("festival", False), min_month)
    day = random.randint(1, 28)
    # weekend bias
    d = datetime.date(year, month, day)
    if sh.get("weekend") and d.weekday() < 5 and random.random() < 0.5:
        # nudge toward the nearest weekend
        day = min(28, day + (5 - d.weekday()))
        d = datetime.date(year, month, day)
    # hour by night propensity
    if random.random() < sh.get("night_prob", 0.4):
        hour = random.choice(list(range(20, 24)) + list(range(0, 5)))
    else:
        hour = random.randint(6, 19)
    return datetime.datetime(year, month, day, hour, random.randint(0, 59))

def time_slot(hour):
    for name, rng in TIME_SLOTS:
        if hour in rng:
            return name
    return "Day"

VEHICLES = ["Royal Enfield motorcycle","Honda Activa scooter","Bajaj Pulsar","Maruti Swift car",
    "Hyundai i20","Toyota Innova","TVS Jupiter","Mahindra Bolero"]
ITEMS = ["gold ornaments","cash","mobile phone","laptop","two-wheeler","documents","jewellery"]

def brief_facts(name, sh, dmeta, dt, place, accused_names, amount):
    who = accused_names[0] if accused_names else "unknown persons"
    others = f" along with {len(accused_names)-1} associate(s)" if len(accused_names) > 1 else ""
    d = dt.strftime("%d-%m-%Y at %H:%M hrs")
    loc = f"{place}, {dmeta['name']}"
    head = C.CRIME_SUBHEADS[name]["head"]
    if name in ("Online Financial Fraud", "Identity Theft / Phishing"):
        return (f"The complainant reported that on {d} they received a fraudulent call/link and were "
                f"deceived into transferring Rs. {amount:,}. The accused ({who}){others} allegedly operated "
                f"a UPI/OTP fraud scheme. Incident traced to {loc}.")
    if name in ("Theft", "Motor Vehicle Theft", "House Burglary", "Snatching", "Robbery", "Dacoity"):
        item = random.choice(VEHICLES) if "Vehicle" in name else random.choice(ITEMS)
        return (f"On {d}, {item} worth approx. Rs. {amount:,} was {'snatched' if name=='Snatching' else 'stolen'} "
                f"at {loc}. Accused {who}{others} suspected. Investigation under progress.")
    if head == 2:   # crimes against women
        return (f"The complainant lodged a report on {d} at {loc} alleging {name.lower()} by {who}{others}. "
                f"Statement recorded; medical/legal formalities initiated.")
    if name == "Unnatural Death":
        return (f"An unnatural death was reported on {d} at {loc}. Inquest initiated under law; "
                f"cause of death under examination. No foul play established at registration.")
    if name == "Missing Person":
        return (f"A person was reported missing since {d} from {loc}. Search and enquiry initiated.")
    if head == 7:   # narcotics
        return (f"On {d}, contraband was seized at {loc}. Accused {who}{others} apprehended; "
                f"substance sent for FSL analysis.")
    if head == 8:   # traffic
        return (f"On {d} at {loc}, the accused {who} was found {name.lower()}, endangering public safety.")
    return (f"On {d}, an incident of {name.lower()} occurred at {loc} involving {who}{others}. "
            f"Case registered and investigation taken up.")

# ---------------------------------------------------------------------------
# 5. Case builder
# ---------------------------------------------------------------------------
serial_ctr = {}   # (unit, cat_code, year) -> running serial

def crime_no(cat_code, district_id, unit_id, year):
    key = (unit_id, cat_code, year)
    serial_ctr[key] = serial_ctr.get(key, 0) + 1
    s = serial_ctr[key]
    return f"{cat_code}{district_id:04d}{unit_id:04d}{year}{s:05d}", f"{year}{s:05d}"

def effective_subhead_weights(district_urban, year):
    names, weights = [], []
    for name, sh in C.CRIME_SUBHEADS.items():
        if sh.get("bns_only") and year < CUTOVER.year:
            continue   # offence didn't exist yet
        w = sh["weight"]
        if sh.get("cyber"):
            w *= C.CYBER_YEAR_MULTIPLIER.get(year, 1.0) * (0.3 + district_urban)
        else:
            w *= C.BASE_YEAR_MULTIPLIER.get(year, 1.0)
        # geographic affinity: crime's urban_bias vs district urbanness
        w *= (1 - abs(sh["urban_bias"] - district_urban)) * 0.8 + 0.6
        names.append(name); weights.append(w)
    return names, weights

def pick_sections(sh, reg_date):
    return sh["bns"] if reg_date >= CUTOVER else sh["ipc"]

def resolve_disposition(sh, reg_date):
    """Return (status_name, cstype_or_None) from NCRB-style outcome profile."""
    prof = C.OUTCOME_PROFILES[sh["outcome"]]
    r = random.random()
    age_days = (datetime.date(C.YEAR_END, 6, 30) - reg_date).days
    old = age_days > 500     # older cases more likely fully disposed
    if r < prof["false"]:
        return "Closed - False / Mistake of Fact", "B"
    r -= prof["false"]
    if r < prof["undetected"]:
        return "Closed - Undetected", "C"
    r -= prof["undetected"]
    if r < prof["cs"]:
        # charge-sheeted (cstype A). Then trial progress by age.
        if not old:
            return random.choice(["Charge Sheeted", "Pending Trial"]), "A"
        if random.random() < prof["conv"]:
            return "Disposed - Convicted", "A"
        return random.choice(["Disposed - Acquitted", "Pending Trial"]), "A"
    return "Under Investigation", None

def accused_count_for(name):
    head = C.CRIME_SUBHEADS[name]["head"]
    if name in ("Unnatural Death", "Missing Person"):
        return 0
    if name in ("Dacoity", "Rioting"):
        return random.randint(3, 6)
    if head in (3, 7) or "Fraud" in name or "Phishing" in name:
        return random.randint(1, 3)
    return random.randint(1, 2)

def build_case(ref, *, district_id, subhead_name=None, gang=None, forced_accused=None,
               year=None):
    dmeta = ref["district_meta"][district_id]
    year = year or wchoice(list(range(C.YEAR_START, C.YEAR_END + 1)),
                           [C.BASE_YEAR_MULTIPLIER[y] for y in range(C.YEAR_START, C.YEAR_END + 1)])
    if subhead_name is None:
        names, weights = effective_subhead_weights(dmeta["urban"], year)
        subhead_name = wchoice(names, weights)
    sh = C.CRIME_SUBHEADS[subhead_name]
    # BNS-only offences (e.g. Snatching) exist only on/after the 2024-07-01 cutover,
    # so force their incident date into the post-cutover window.
    min_month = 1
    if sh.get("bns_only"):
        if year < CUTOVER.year:
            year = random.choice([2024, 2025, 2026])
        if year == CUTOVER.year:
            min_month = CUTOVER.month

    incident_dt = sample_incident_dt(sh, year, min_month)
    # registration delay
    if sh.get("cyber"):
        delay = random.randint(1, 30)
    elif sh["outcome"] == "property":
        delay = random.randint(0, 3)
    else:
        delay = random.randint(0, 5)
    reg_date = clamp_date(incident_dt.date() + datetime.timedelta(days=delay))
    info_date = incident_dt + datetime.timedelta(hours=random.randint(0, 12))

    # station + geo
    station = random.choice(ref["stations_by_district"][district_id])
    lat = station["_lat"] + np.random.normal(0, 0.006)
    lon = station["_lon"] + np.random.normal(0, 0.006)

    # category / crime no
    cat_name = sh["category"]
    cat = ref["cat"][cat_name]
    cno, caseno = crime_no(cat["code"], district_id, station["UnitID"], reg_date.year)

    # IO
    io_pool = ref["ios_by_district"][district_id] or [None]
    io = random.choice(io_pool)

    status_name, cstype = resolve_disposition(sh, reg_date)
    status_id = ref["status_id"][status_name]
    to_court = cstype == "A" or status_name in ("Charge Sheeted", "Pending Trial",
                                                "Disposed - Convicted", "Disposed - Acquitted")
    court_id = ref["court_by_district"][district_id] if to_court else None

    cm_id = nid("case")
    sections = list(pick_sections(sh, reg_date))
    # petty/organised-crime tagging for gang cases post-cutover
    if gang and reg_date >= CUTOVER:
        if gang.get("petty_organised"):
            sections.append(("BNS", "112"))
        elif gang["num_cases"] >= 10:
            sections.append(("BNS", "111"))

    # accused
    accused_persons = forced_accused if forced_accused is not None else []
    if not accused_persons and status_name != "Closed - Undetected":
        n = accused_count_for(subhead_name)
        for _ in range(n):
            g = 1 if random.random() < sh["male_prob"] else (3 if random.random() < 0.03 else 2)
            accused_persons.append(Person(gen_name(g), g,
                reg_date.year - int(max(16, np.random.normal(*sh["age"]))),
                district_id))
    accused_names = [p.name for p in accused_persons]

    amount = int(abs(np.random.lognormal(10.5, 1.2)))   # rupee value for property/cyber
    place = f"{random.choice(KA_AREA_NAMES)} area"

    add("CaseMaster", dict(
        CaseMasterID=cm_id, CrimeNo=cno, CaseNo=caseno,
        CrimeRegisteredDate=str(reg_date),
        PolicePersonID=io, PoliceStationID=station["UnitID"],
        CaseCategoryID=cat["id"],
        GravityOffenceID=ref["gravity_id"][sh["gravity"]],
        CrimeMajorHeadID=sh["head"],
        CrimeMinorHeadID=ref["subhead_id"][subhead_name],
        CaseStatusID=status_id, CourtID=court_id,
        IncidentFromDate=str(incident_dt),
        IncidentToDate=str(incident_dt + datetime.timedelta(
            hours=(random.randint(2, 72) if subhead_name in
                   ("Kidnapping", "Dowry Harassment", "Cheating / Fraud") else 0))),
        InfoReceivedPSDate=str(info_date),
        latitude=round(lat, 6), longitude=round(lon, 6),
        BriefFacts=brief_facts(subhead_name, sh, dmeta, incident_dt, place, accused_names, amount),
    ))

    # Inv_OccuranceTime (1:1)
    add("Inv_OccuranceTime", dict(CaseMasterID=cm_id,
        OccuranceFromDateTime=str(incident_dt),
        OccuranceToDateTime=str(incident_dt),
        DayOfWeek=incident_dt.strftime("%A"),
        TimeSlot=time_slot(incident_dt.hour),
        PlaceOfOccurance=f"{place}, {dmeta['name']}"))

    # Complainant (skip for some UDR)
    if not (subhead_name == "Unnatural Death" and random.random() < 0.3):
        cg = 1 if random.random() < 0.5 else 2
        add("ComplainantDetails", dict(ComplainantID=nid("compl"), CaseMasterID=cm_id,
            ComplainantName=gen_name(cg), AgeYear=random.randint(18, 70),
            OccupationID=random.choice([o[0] for o in C.OCCUPATIONS]),
            ReligionID=wchoice([r[0] for r in C.RELIGIONS], [r[2] for r in C.RELIGIONS]),
            CasteID=wchoice([c[0] for c in C.CASTES], [c[2] for c in C.CASTES]),
            GenderID=cg))

    # Victims
    n_vic = 0
    if sh["head"] in (1, 2) and subhead_name != "Missing Person":
        n_vic = random.randint(1, 2)
    elif subhead_name in ("Unnatural Death", "Missing Person"):
        n_vic = 1
    elif subhead_name in ("Robbery", "Dacoity", "Rash Driving / Hit and Run"):
        n_vic = random.randint(0, 2)
    for _ in range(n_vic):
        vg = 1 if random.random() < 0.5 else 2
        add("Victim", dict(VictimMasterID=nid("victim"), CaseMasterID=cm_id,
            VictimName=gen_name(vg), AgeYear=random.randint(1, 80),
            GenderID=vg, VictimPolice=1 if random.random() < 0.02 else 0))

    # Accused rows + Act/Section + arrests
    accused_rows = []
    for i, p in enumerate(accused_persons):
        age = max(15, reg_date.year - p.dob_year)
        arow = add("Accused", dict(AccusedMasterID=nid("accused"), CaseMasterID=cm_id,
            AccusedName=p.name, AgeYear=age,
            GenderID=p.gender, PersonID=f"A{i+1}"))
        accused_rows.append((arow, p))

    for oi, (act, sec) in enumerate(sections, 1):
        add("ActSectionAssociation", dict(CaseMasterID=cm_id, ActID=act, SectionID=sec,
            ActOrderID=oi, SectionOrderID=oi))

    # Chargesheet
    if cstype is not None:
        add("ChargesheetDetails", dict(CSID=nid("cs"), CaseMasterID=cm_id,
            csdate=str(clamp_date(reg_date + datetime.timedelta(days=random.randint(30, 400)))),
            cstype=cstype, PolicePersonID=io))

    # Arrests (for detected cases with accused)
    if accused_rows and status_name not in ("Closed - Undetected", "Under Investigation") or \
       (accused_rows and status_name == "Under Investigation" and random.random() < 0.4):
        arrest_states = gang["arrest_states"] if gang else [C.HOME_STATE_ID]
        for arow, p in accused_rows:
            if random.random() < 0.75:   # some abscond
                a_state = random.choice(arrest_states)
                if a_state == C.HOME_STATE_ID:
                    a_dist = district_id
                else:
                    cand = [d for d, m in ref["other_district_meta"].items() if m["state"] == a_state]
                    a_dist = random.choice(cand) if cand else district_id
                asr = add("ArrestSurrender", dict(ArrestSurrenderID=nid("arrest"), CaseMasterID=cm_id,
                    ArrestSurrenderTypeID=1 if random.random() < 0.85 else 2,
                    ArrestSurrenderDate=str(clamp_date(reg_date + datetime.timedelta(days=random.randint(1, 120)))),
                    ArrestSurrenderStateId=a_state, ArrestSurrenderDistrictId=a_dist,
                    PoliceStationID=station["UnitID"], IOID=io, CourtID=court_id,
                    AccusedMasterID=arow["AccusedMasterID"],
                    IsAccused=1, IsComplainantAccused=1 if random.random() < 0.02 else 0))
                add("inv_arrestsurrenderaccused", dict(
                    ArrestSurrenderID=asr["ArrestSurrenderID"], AccusedMasterID=arow["AccusedMasterID"]))

    return dict(id=cm_id, subhead=subhead_name, district=district_id, year=reg_date.year,
                status=status_name, accused=accused_names, gang=gang["name"] if gang else None)

# ---------------------------------------------------------------------------
# 6. Orchestration: plant gangs, career criminals, fillers
# ---------------------------------------------------------------------------
def generate(num_cases):
    rng_setup()
    ref = build_reference()
    build_units_employees_courts(ref)
    build_offender_pool(ref)

    manifest = {"gangs": [], "hero": None, "counts": {}}
    made = 0

    # --- Gang cases (planted co-offender networks) ---
    for g in C.GANGS:
        members = ref["gang_members"][g["name"]]
        leader = members[0]
        g_case_ids = []
        for _ in range(g["num_cases"]):
            crew = [leader] if (g.get("hero") or random.random() < 0.6) else []
            crew += random.sample(members, k=min(len(members), random.randint(2, 4)))
            crew = list(dict.fromkeys(crew))   # dedup, keep order
            year = wchoice(list(range(C.YEAR_START, C.YEAR_END + 1)),
                           [1, 1.2, 1.5, 1.8, 1.5])   # escalating career
            info = build_case(ref, district_id=random.choice(g["districts"]),
                              subhead_name=random.choice(g["crimes"]), gang=g,
                              forced_accused=[Person(m.name, m.gender, m.dob_year, m.home) for m in crew],
                              year=year)
            g_case_ids.append(info["id"]); made += 1
        entry = dict(name=g["name"], leader=leader.name, members=[m.name for m in members],
                     case_ids=g_case_ids, crimes=g["crimes"],
                     districts=[ref["district_meta"][d]["name"] for d in g["districts"]])
        manifest["gangs"].append(entry)
        if g.get("hero"):
            manifest["hero"] = entry

    # --- Career criminals (power-law recurrence) ---
    for p in ref["career"]:
        k = random.randint(*C.CAREER_CASE_RANGE)
        for _ in range(k):
            if made >= num_cases:
                break
            build_case(ref, district_id=p.home if random.random() < 0.7 else random.choice(ref["ka_district_ids"]),
                       forced_accused=[Person(p.name, p.gender, p.dob_year, p.home)])
            made += 1

    # --- Filler cases ---
    dids = ref["ka_district_ids"]
    dw = [ref["district_meta"][d]["w"] for d in dids]
    while made < num_cases:
        build_case(ref, district_id=wchoice(dids, dw))
        made += 1

    # counts for manifest
    manifest["counts"] = {tbl: len(rows) for tbl, rows in sorted(T.items())}
    return ref, manifest

# ---------------------------------------------------------------------------
# 7. Output: CSV + SQLite + manifest
# ---------------------------------------------------------------------------
OUT = os.path.join(os.path.dirname(__file__), "output")

def write_outputs(ref, manifest):
    os.makedirs(OUT, exist_ok=True)
    # strip transient keys (leading underscore) before writing
    def clean(rows):
        return [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]

    # CSV
    for tbl, rows in T.items():
        rows = clean(rows)
        cols = sorted({k for r in rows for k in r})
        with open(os.path.join(OUT, f"{tbl}.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader(); w.writerows(rows)

    # SQLite
    dbp = os.path.join(OUT, "ksp_crime.db")
    if os.path.exists(dbp):
        os.remove(dbp)
    con = sqlite3.connect(dbp)
    for tbl, rows in T.items():
        rows = clean(rows)
        if not rows:
            continue
        cols = sorted({k for r in rows for k in r})
        col_defs = ", ".join('"%s"' % c for c in cols)
        placeholders = ", ".join("?" for _ in cols)
        con.execute('CREATE TABLE "%s" (%s)' % (tbl, col_defs))
        con.executemany('INSERT INTO "%s" (%s) VALUES (%s)' % (tbl, col_defs, placeholders),
                        [[r.get(c) for c in cols] for r in rows])
    con.commit(); con.close()

    # Manifest
    lines = ["# Ground-Truth Pattern Manifest",
             "_Auto-generated by generate.py. Documents the patterns DELIBERATELY planted, "
             "so the KSP Copilot demo can point to verifiable ground truth._\n",
             f"- Seed: `{C.SEED}` · Cases: **{manifest['counts'].get('CaseMaster', 0)}** · "
             f"Window: {C.YEAR_START}-{C.YEAR_END} · IPC→BNS cutover: {C.BNS_CUTOVER}\n",
             "## Row counts", ]
    for tbl, n in manifest["counts"].items():
        lines.append(f"- {tbl}: {n}")
    lines.append("\n## Planted co-offender gangs (for network-reconstruction demo)")
    for g in manifest["gangs"]:
        tag = " **(HERO)**" if manifest["hero"] and g["name"] == manifest["hero"]["name"] else ""
        lines.append(f"\n### {g['name']}{tag}")
        lines.append(f"- Leader: **{g['leader']}**")
        lines.append(f"- Members: {', '.join(g['members'])}")
        lines.append(f"- Specialises in: {', '.join(g['crimes'])}")
        lines.append(f"- Territory: {', '.join(g['districts'])}")
        lines.append(f"- Case IDs ({len(g['case_ids'])}): {g['case_ids']}")
    if manifest["hero"]:
        lines.append(f"\n## Hero demo offender\nAsk the app about **{manifest['hero']['leader']}** "
                     f"→ it should surface {len(manifest['hero']['case_ids'])} linked cases and the "
                     f"'{manifest['hero']['name']}' network ({len(manifest['hero']['members'])} members).")
    with open(os.path.join(OUT, "PATTERN_MANIFEST.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

# ---------------------------------------------------------------------------
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else C.NUM_CASES
    ref, manifest = generate(n)
    write_outputs(ref, manifest)
    print(f"Generated {manifest['counts'].get('CaseMaster', 0)} cases.")
    print("Tables:", ", ".join(f"{t}={n}" for t, n in manifest["counts"].items()))
    print(f"Output → {OUT}  (CSV + ksp_crime.db + PATTERN_MANIFEST.md)")
