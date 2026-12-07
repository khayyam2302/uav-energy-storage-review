"""PRISMA 2020 counts, computed from the screening log and the bibliography.

Database route : screening_log.csv (PubMed, three queries, run 6 Dec 2026).
Other routes   : entries in references.bib tagged source = {other}, plus the
                 records from other routes that were removed because their
                 bibliographic details could not be verified (DROPPED).
"""
import csv, json, re, pathlib

HERE = pathlib.Path(__file__).resolve().parent
BIB = HERE.parents[1] / "paper" / "references.bib"
# The public repository ships bib_sources.csv (citation key and source tag of
# every included record) in place of the manuscript bibliography.
SOURCES = HERE / "bib_sources.csv"

DROPPED = ["Abdulrahman2025", "Wang2025LiS", "He2026", "UAVPack2024", "Lokhande2026",
           "SolarDrones2026", "SolarUAVEnergy2026", "FCSC2026", "HybridFW2026", "FCMultirotor2024"]
METHODS = {"Page2021", "Hwang1981", "Behzadian2012", "Leishman2006", "Anderson1999"}
INDUSTRY = {"Amprius2025SiCore450", "Amprius2026SiCore500"}


def counts():
    log = list(csv.DictReader(open(HERE / "screening_log.csv")))
    q = {k: sum(1 for r in log if r["query"] == k) for k in ("Q1", "Q2", "Q3")}
    dec = lambda d: sum(1 for r in log if r["decision"] == d)
    if BIB.exists():
        text = BIB.read_text()
        src = dict(re.findall(r"@\w+\{([^,]+),[\s\S]*?source\s*=\s*\{(\w+)\}", text))
    else:
        src = {r["key"]: r["source"] for r in csv.DictReader(open(SOURCES))}
    other = [k for k, s in src.items() if s == "other"]
    db_in_bib = [k for k, s in src.items() if s == "database"]
    n_methods = sum(1 for k in other if k in METHODS)
    n_industry = sum(1 for k in other if k in INDUSTRY)
    c = dict(
        db_identified=len(log), db_q=q, db_duplicates=dec("duplicate"),
        db_screened=len(log) - dec("duplicate"), db_excluded_ta=dec("excluded_title_abstract"),
        db_assessed=dec("included") + dec("excluded_eligibility"),
        db_excluded_elig=dec("excluded_eligibility"), db_included=dec("included"),
        ot_identified=len(other) + len(DROPPED), ot_methods=n_methods, ot_industry=n_industry,
        ot_literature=len(other) - n_methods - n_industry + len(DROPPED),
        ot_excluded_unverified=len(DROPPED), ot_included=len(other),
    )
    c["total_included"] = c["db_included"] + c["ot_included"]
    assert c["db_included"] == len(db_in_bib), (c["db_included"], len(db_in_bib))
    assert c["db_screened"] == c["db_excluded_ta"] + c["db_assessed"]
    assert c["total_included"] == len(src)
    return c


if __name__ == "__main__":
    c = counts()
    json.dump(c, open(HERE / "prisma_counts.json", "w"), indent=1)
    print(json.dumps(c, indent=1))
