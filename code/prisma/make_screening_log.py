"""Writes screening_log.csv from the PubMed search results (records.json, ids.py).

Searches were run in PubMed on 6 December 2026 through the NCBI E-utilities
interface, publication years 2015-2026. Title/abstract decisions and the
eligibility decision are recorded below; the reasons use the criteria in
Section 2 of the paper.
"""
import csv, json, pathlib
from ids import Q1, Q2, Q3

HERE = pathlib.Path(__file__).resolve().parent
INCLUDED_TA = {  # passed title/abstract screening
 "Q1": "36687780,37571720,38404887,38330999,35544606,37514721,38446091,42355130,40937450,33235928,41388014,41407800,35744592,39979451,37162459,42270707,41872449,42986933,42478740,38051481,36556576,37637792,41535695,42397026,34833617",
 "Q2": "34784102,31588280,36398496,38554399,39177678,34526508,30887635,42912252,42376896,39171953,41971238,35475585,41800931,36920421,42153982,42382256,42657433,34770750,41532653",
 "Q3": "41237649,40863863,38644694,35602951,39264359,37195252,38427022,36915691,41010165,34990672,31695206,37191036,41108814,41550728,39816623,37374448,41195646,39728727,39471089",
}
EXCLUDED_ELIG = {"38404887": "hydrogen generator studied on a bench; no UAV system evaluated (criterion i)"}
REASON_TA = {"Q1": "outside scope: no onboard energy, power or endurance data for UAVs (criteria i-ii)",
             "Q2": "outside scope: not a cell- or pack-level high-energy chemistry relevant to aircraft (criterion ii)",
             "Q3": "outside scope: not life-cycle or recycling evidence for rechargeable Li/Na batteries (criterion ii)"}

def main():
    recs = json.load(open(HERE / "records.json"))
    seen, rows = set(), []
    for q, ids in (("Q1", Q1), ("Q2", Q2), ("Q3", Q3)):
        inc = set(INCLUDED_TA[q].split(","))
        for p in ids:
            a = recs[p]
            row = {"query": q, "pmid": p, "year": a["publication_date"]["year"],
                   "journal": a["journal"]["iso_abbreviation"], "title": a["title"]}
            if p in seen:
                row.update(decision="duplicate", reason="retrieved by an earlier query")
            elif p in inc:
                if p in EXCLUDED_ELIG:
                    row.update(decision="excluded_eligibility", reason=EXCLUDED_ELIG[p])
                else:
                    row.update(decision="included", reason="")
            else:
                row.update(decision="excluded_title_abstract", reason=REASON_TA[q])
            seen.add(p); rows.append(row)
    with open(HERE / "screening_log.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    from collections import Counter
    print(len(rows), Counter(r["decision"] for r in rows))

if __name__ == "__main__":
    main()
