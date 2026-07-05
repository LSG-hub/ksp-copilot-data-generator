"""
verify.py — quality/pattern checks on the generated SQLite DB.

Confirms (a) referential integrity, (b) that the planted patterns are actually
present and discoverable, and (c) that distributions roughly match NCRB reality.
Run after generate.py:  python verify.py
"""
import os, sqlite3, collections, json, datetime
import config as C

OUT = os.path.join(os.path.dirname(__file__), "output")
DB = os.path.join(OUT, "ksp_crime.db")


def main():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    q = lambda s, *a: con.execute(s, a).fetchall()
    ok, warn = [], []

    def check(cond, msg):
        (ok if cond else warn).append(msg)

    ncases = q("SELECT COUNT(*) n FROM CaseMaster")[0]["n"]
    print(f"=== KSP synthetic FIR dataset — verification ({ncases} cases) ===\n")

    # ---- Referential integrity ----
    orphans = q("""SELECT COUNT(*) n FROM Accused a
                   LEFT JOIN CaseMaster c ON a.CaseMasterID=c.CaseMasterID
                   WHERE c.CaseMasterID IS NULL""")[0]["n"]
    check(orphans == 0, f"[FK] Accused→CaseMaster orphans: {orphans}")
    orphans = q("""SELECT COUNT(*) n FROM ActSectionAssociation x
                   LEFT JOIN CaseMaster c ON x.CaseMasterID=c.CaseMasterID
                   WHERE c.CaseMasterID IS NULL""")[0]["n"]
    check(orphans == 0, f"[FK] ActSection→CaseMaster orphans: {orphans}")
    badsec = q("""SELECT COUNT(*) n FROM ActSectionAssociation x
                  LEFT JOIN Section s ON x.ActID=s.ActCode AND x.SectionID=s.SectionCode
                  WHERE s.SectionCode IS NULL""")[0]["n"]
    check(badsec == 0, f"[FK] ActSection rows with unknown section: {badsec}")
    badstn = q("""SELECT COUNT(*) n FROM CaseMaster c
                  LEFT JOIN Unit u ON c.PoliceStationID=u.UnitID
                  WHERE u.UnitID IS NULL""")[0]["n"]
    check(badstn == 0, f"[FK] CaseMaster→Unit orphans: {badstn}")

    # ---- CrimeNo format (cat[1]+district[4]+unit[4]+year[4]+serial[5] = 18) ----
    bad = q("SELECT COUNT(*) n FROM CaseMaster WHERE LENGTH(CrimeNo)<>18")[0]["n"]
    check(bad == 0, f"[FMT] CrimeNo not 18 digits: {bad}")

    # ---- Distribution: theft should vastly outnumber murder (NCRB ~25x) ----
    def cnt(sub):
        return q("""SELECT COUNT(*) n FROM CaseMaster c JOIN CrimeSubHead s
                    ON c.CrimeMinorHeadID=s.CrimeSubHeadID WHERE s.CrimeHeadName=?""", sub)[0]["n"]
    theft, murder = cnt("Theft"), cnt("Murder")
    check(theft > murder * 5, f"[DIST] Theft({theft}) >> Murder({murder}) ratio={theft/max(murder,1):.1f}x")

    # ---- Cyber concentration in Bengaluru Urban ----
    cyber_blr = q("""SELECT COUNT(*) n FROM CaseMaster c JOIN CrimeSubHead s
        ON c.CrimeMinorHeadID=s.CrimeSubHeadID JOIN Unit u ON c.PoliceStationID=u.UnitID
        WHERE s.CrimeHeadID=5 AND u.DistrictID=4301""")[0]["n"]
    cyber_all = q("SELECT COUNT(*) n FROM CaseMaster c JOIN CrimeSubHead s ON c.CrimeMinorHeadID=s.CrimeSubHeadID WHERE s.CrimeHeadID=5")[0]["n"]
    frac = cyber_blr / max(cyber_all, 1)
    check(frac > 0.30, f"[GEO] Bengaluru Urban cyber share: {frac*100:.0f}% ({cyber_blr}/{cyber_all})")

    # ---- Cyber year-ramp (2026H1 rate should exceed 2022) ----
    def cyber_year(y):
        return q("""SELECT COUNT(*) n FROM CaseMaster c JOIN CrimeSubHead s
            ON c.CrimeMinorHeadID=s.CrimeSubHeadID
            WHERE s.CrimeHeadID=5 AND substr(CrimeRegisteredDate,1,4)=?""", str(y))[0]["n"]
    c22, c25 = cyber_year(2022), cyber_year(2025)
    check(c25 > c22, f"[TREND] Cyber cases 2025({c25}) > 2022({c22})")

    # ---- IPC vs BNS by date ----
    ipc_after = q("""SELECT COUNT(*) n FROM ActSectionAssociation x JOIN CaseMaster c
        ON x.CaseMasterID=c.CaseMasterID WHERE x.ActID='IPC' AND c.CrimeRegisteredDate>=?""", C.BNS_CUTOVER)[0]["n"]
    bns_before = q("""SELECT COUNT(*) n FROM ActSectionAssociation x JOIN CaseMaster c
        ON x.CaseMasterID=c.CaseMasterID WHERE x.ActID='BNS' AND c.CrimeRegisteredDate<?""", C.BNS_CUTOVER)[0]["n"]
    check(ipc_after == 0 and bns_before == 0,
          f"[LAW] IPC-after-cutover: {ipc_after}, BNS-before-cutover: {bns_before} (both should be 0)")

    # ---- Planted gangs discoverable via shared accused names ----
    manifest = json.load(open(os.path.join(OUT, "manifest.json")))
    hero = manifest["hero"]
    hero_cases = q("SELECT COUNT(DISTINCT CaseMasterID) n FROM Accused WHERE AccusedName=?", hero["leader"])[0]["n"]
    check(hero_cases >= 3, f"[NET] Hero '{hero['leader']}' appears in {hero_cases} cases (network reconstructable)")

    # co-offending edges: pairs of names sharing >=2 cases
    rows = q("SELECT CaseMasterID, AccusedName FROM Accused")
    bycase = collections.defaultdict(set)
    for r in rows:
        bycase[r["CaseMasterID"]].add(r["AccusedName"])
    pair = collections.Counter()
    for names in bycase.values():
        names = sorted(names)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                pair[(names[i], names[j])] += 1
    strong = sum(1 for v in pair.values() if v >= 2)
    check(strong >= 10, f"[NET] Co-offender pairs sharing >=2 cases: {strong}")

    # ---- Case outcome spread (should be leaky, not all solved) ----
    statuses = q("""SELECT m.CaseStatusName s, COUNT(*) n FROM CaseMaster c
        JOIN CaseStatusMaster m ON c.CaseStatusID=m.CaseStatusID GROUP BY 1 ORDER BY 2 DESC""")
    print("Case status spread:")
    for r in statuses:
        print(f"   {r['s']:<38} {r['n']}")
    n_status = len(statuses)
    check(n_status >= 4, f"[OUT] Distinct case statuses present: {n_status}")

    # ---- Cross-border arrests present ----
    xborder = q("SELECT COUNT(*) n FROM ArrestSurrender WHERE ArrestSurrenderStateId<>29")[0]["n"]
    check(xborder > 0, f"[XBORDER] Out-of-state arrests: {xborder}")

    # ---- Top crime types printout ----
    print("\nTop crime sub-heads:")
    for r in q("""SELECT s.CrimeHeadName t, COUNT(*) n FROM CaseMaster c
        JOIN CrimeSubHead s ON c.CrimeMinorHeadID=s.CrimeSubHeadID GROUP BY 1 ORDER BY 2 DESC LIMIT 10"""):
        print(f"   {r['t']:<28} {r['n']}")

    print("\n--- CHECKS PASSED ---")
    for m in ok:
        print("  ✓", m)
    if warn:
        print("\n--- WARNINGS ---")
        for m in warn:
            print("  ✗", m)
    else:
        print("\nAll checks passed. ✅")
    con.close()


if __name__ == "__main__":
    main()
