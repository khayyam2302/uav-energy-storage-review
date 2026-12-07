"""Second-reviewer check of the screening (Section 2.2).

Step 1:  python verification_sample.py draw
         Draws a stratified random sample (20% of each decision class, seed 11)
         from screening_log.csv and writes verification_sample.csv with an empty
         column `reviewer2_decision`. The second reviewer screens these records
         blind to the first decision (hide the `decision` column while screening).
Step 2:  python verification_sample.py score
         Reads the completed file and reports raw agreement and Cohen's kappa
         for include/exclude decisions.
"""
import csv, random, sys, pathlib
from collections import defaultdict

HERE = pathlib.Path(__file__).resolve().parent
LOG, OUT = HERE / "screening_log.csv", HERE / "verification_sample.csv"
SEED, SHARE = 11, 0.20


def draw():
    rows = [r for r in csv.DictReader(open(LOG)) if r["decision"] != "duplicate"]
    by = defaultdict(list)
    for r in rows:
        by[r["decision"]].append(r)
    rng = random.Random(SEED)
    sample = []
    for d, rs in sorted(by.items()):
        k = max(1, round(SHARE * len(rs)))
        sample += rng.sample(rs, k)
    rng.shuffle(sample)
    fields = list(sample[0].keys()) + ["reviewer2_decision"]
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in sample:
            w.writerow({**r, "reviewer2_decision": ""})
    print(f"Wrote {len(sample)} records to {OUT.name}")


def score():
    rows = [r for r in csv.DictReader(open(OUT)) if r["reviewer2_decision"].strip()]
    inc = lambda d: d.strip().lower().startswith("incl")
    a = [inc(r["decision"]) for r in rows]
    b = [inc(r["reviewer2_decision"]) for r in rows]
    n = len(rows)
    if n == 0:
        print("No second-reviewer decisions yet."); return
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
    print(f"n = {n}, agreement = {po:.3f}, Cohen's kappa = {kappa:.3f}")


if __name__ == "__main__":
    {"draw": draw, "score": score}[sys.argv[1] if len(sys.argv) > 1 else "draw"]()
