"""One-off bibliography maintenance used for revision 3.

Reads paper/references.bib, removes entries that could not be verified,
completes fields confirmed during verification, strips working notes, adds a
`source` field (database / other) and appends the PubMed records included in
the screening (screening_log.csv) that are not already present.
"""
import csv, json, re, unicodedata, pathlib

HERE = pathlib.Path(__file__).resolve().parent
BIB = HERE.parents[1] / "paper" / "references.bib"

DROP = {"Abdulrahman2025", "Wang2025LiS", "He2026", "UAVPack2024", "Lokhande2026",
        "SolarDrones2026", "SolarUAVEnergy2026", "FCSC2026", "HybridFW2026",
        "FCMultirotor2024"}

FIX = {
 "Page2021": {"journal": "BMJ", "volume": "372", "pages": "n71", "number": None, "doi": "10.1136/bmj.n71", "pmid": "33782057"},
 "LiS500_2025": {"author": "Feng, Xi-Xi and Tan, Shuang-Jie and Xin, Sen", "note": None},
 "Lee2024SPE": {"pages": "5860", "number": "1", "note": None},
 "SSLiMetal600_2025": {"author": "Peng, Xudong and Zhang, Yang and Wang, Qiyu and Chen, Lu and Chen, Nanshan and Jiang, Yanxin and Yang, Zhiqiang and Pan, Hongji and Li, Hongxu and Zhao, Tianshou and Li, Yiju",
                       "volume": "16", "pages": "11695", "note": None},
 "AeroJ2025": {"author": "{\\c{C}}inar, H. and Ignatyev, D. and Zolotas, A.", "number": "1336"},
 "DronesH2Review2026": {"author": "Sahin, Huseyin and Kadioglu, Ferhat"},
 "Zhao2025": {"author": "Zhao, Tianren and Zhang, Yanhui and Wang, Minghao and Feng, Wei and Cao, Shengxian and Wang, Gong"},
}

EXTRA = r"""
@article{Behzadian2012,
  author  = {Behzadian, Majid and Khanmohammadi Otaghsara, S. and Yazdani, Morteza and Ignatius, Joshua},
  title   = {A state-of the-art survey of {TOPSIS} applications},
  journal = {Expert Systems with Applications},
  volume  = {39},
  number  = {17},
  pages   = {13051--13069},
  year    = {2012},
  doi     = {10.1016/j.eswa.2012.05.056},
  source  = {other}
}
"""

ACC = {"á":"{\\'a}","à":"{\\`a}","ä":"{\\\"a}","â":"{\\^a}","ã":"{\\~a}","å":"{\\aa}","ç":"{\\c{c}}","é":"{\\'e}","è":"{\\`e}",
       "ë":"{\\\"e}","ê":"{\\^e}","í":"{\\'i}","ì":"{\\`i}","ï":"{\\\"i}","î":"{\\^i}","ñ":"{\\~n}","ó":"{\\'o}","ò":"{\\`o}",
       "ö":"{\\\"o}","ô":"{\\^o}","õ":"{\\~o}","ø":"{\\o}","ú":"{\\'u}","ù":"{\\`u}","ü":"{\\\"u}","û":"{\\^u}","ý":"{\\'y}",
       "ğ":"{\\u{g}}","ş":"{\\c{s}}","ı":"{\\i}","ł":"{\\l}","ś":"{\\'s}","ć":"{\\'c}","ń":"{\\'n}","ž":"{\\v{z}}","š":"{\\v{s}}",
       "č":"{\\v{c}}","ř":"{\\v{r}}","ě":"{\\v{e}}","ő":"{\\H{o}}","ű":"{\\H{u}}","Ç":"{\\c{C}}","Ö":"{\\\"O}","Ü":"{\\\"U}",
       "Ş":"{\\c{S}}","İ":"{\\.I}","Á":"{\\'A}","É":"{\\'E}","Ø":"{\\O}","Å":"{\\AA}","Ä":"{\\\"A}","Ł":"{\\L}","Š":"{\\v{S}}","Ž":"{\\v{Z}}"}

def tex(s):
    s = s.replace("&", "\\&").replace("%", "\\%")
    s = re.sub(r"\^(.+?)\^", r"$^{\1}$", s)       # PubMed superscripts
    s = re.sub(r"_(.+?)_", r"$_{\1}$", s)          # PubMed subscripts
    out = "".join(ACC.get(c, c) for c in s)
    out = unicodedata.normalize("NFKD", out)
    out = out.replace("–", "--").replace("—", "--").replace("‐", "-").replace("‑", "-")
    out = out.replace("’", "'").replace("‘", "'").replace("“", "``").replace("”", "''")
    out = out.replace("·", "$\\cdot$").replace("−", "-").replace("°", "\\textdegree{}")
    return "".join(c for c in out if ord(c) < 128)

def jname(j):
    j = re.sub(r"\s*\(.*?\)", "", j).strip()
    j = j.split(" : ")[0]
    j = j.title()
    for a, b in [(" Of ", " of "), (" And ", " and "), (" The ", " the "), (" In ", " in "), (" For ", " for "),
                 ("Acs ", "ACS "), ("Iscience", "iScience"), ("Plos One", "PLoS ONE"), ("Hardwarex", "HardwareX"),
                 ("Chemphyschem", "ChemPhysChem"), ("Rsc ", "RSC ")]:
        j = j.replace(a, b)
    j = {"Angewandte Chemie": "Angewandte Chemie International Edition",
         "Environmental Science. Processes & Impacts": "Environmental Science: Processes & Impacts",
         "The Science of the Total Environment": "Science of the Total Environment"}.get(j, j)
    return tex(j)

def split_entries(text):
    parts = re.split(r"(?m)^(?=@)", text)
    head, entries = parts[0], parts[1:]
    return head, entries

def key_of(e):
    return re.match(r"@\w+\{([^,]+),", e).group(1).strip()

def set_field(e, f, v):
    pat = re.compile(r"(?m)^\s*" + f + r"\s*=\s*\{.*\},?\s*\n")
    e = pat.sub("", e)
    if v is None:
        return e
    body = re.sub(r"\s*\}\s*$", "", e.rstrip()).rstrip().rstrip(",")
    return body + f",\n  {f:<7} = {{{v}}}\n}}\n"

def clean(e):
    e = re.sub(r"(?m)^\s*note\s*=\s*\{.*\},?\s*\n", "", e)
    e = re.sub(r",(\s*\n\})", r"\1", e)            # trailing comma before }
    return e.rstrip() + "\n"

def main():
    records = json.load(open(HERE / "records.json"))
    log = list(csv.DictReader(open(HERE / "screening_log.csv")))
    included = [row["pmid"] for row in log if row["decision"] == "included"]
    head, entries = split_entries("\n".join(l for l in BIB.read_text().splitlines() if not l.lstrip().startswith("%")))
    kept, dois, keys = [], set(), set()
    for e in entries:
        k = key_of(e)
        if k in DROP:
            continue
        for f, v in FIX.get(k, {}).items():
            e = set_field(e, f, v)
        e = clean(e)
        mj = re.search(r"journal\s*=\s*\{(.*)\},?\n", e)
        if mj and k != "Page2021":
            j0 = mj.group(1).replace("\\&", "&")
            special = {"TheScientificWorldJournal": "The Scientific World Journal", "PloS one": "PLoS ONE",
                       "Innovation (Cambridge (Mass.))": "The Innovation"}
            e = set_field(e, "journal", special.get(j0) or jname(j0))
        m = re.search(r"doi\s*=\s*\{([^}]*)\}", e)
        d = m.group(1).lower() if m else ""
        src = "other"
        for p in included:
            if d and (records[p]["identifiers"].get("doi") or "").lower() == d:
                src = "database"
        e = set_field(e, "source", src)
        kept.append(e); dois.add(d); keys.add(k)
    new = []
    for p in included:
        a = records[p]; d = (a["identifiers"].get("doi") or "").lower()
        if d in dois:
            continue
        last = a["authors"][0]["last_name"]
        base = re.sub(r"[^A-Za-z]", "", unicodedata.normalize("NFKD", last).encode("ascii", "ignore").decode())
        k = f"{base}{a['publication_date']['year']}"
        suf = "abcdefgh"; i = 0; kk = k
        while kk in keys:
            kk = k + suf[i]; i += 1
        keys.add(kk)
        auth = " and ".join(tex(f"{x['last_name']}, {x.get('fore_name','')}".strip(", ")) for x in a["authors"][:15])
        if len(a["authors"]) > 15:
            auth += " and others"
        c = a.get("citation", {})
        title = tex(a["title"].rstrip("."))
        title = re.sub(r"\b(UAVs?|PEM|Li|Na|NaBH|LiFePO|PFAS|SOC|MPC|GRNN|DP|LCA|PV|AI)\b", r"{\1}", title)
        fields = [("author", auth), ("title", title), ("journal", jname(a["journal"]["title"])),
                  ("volume", c.get("volume")), ("number", c.get("issue")), ("pages", (c.get("pages") or "").replace("-", "--")),
                  ("year", a["publication_date"]["year"]), ("doi", a["identifiers"].get("doi")), ("pmid", p), ("source", "database")]
        body = ",\n".join(f"  {f:<7} = {{{v}}}" for f, v in fields if v)
        new.append(f"@article{{{kk},\n{body}\n}}\n")
    head = ("% Bibliography for the small-UAV energy review (revision 3).\n"
            "% source = database: record included from the documented PubMed search (code/prisma).\n"
            "% source = other: record identified through other routes (original manuscript,\n"
            "% citation tracking, web search, textbooks, methods references).\n"
            "% Every entry was checked against PubMed or a publisher/repository record.\n\n")
    BIB.write_text(head + "\n".join(kept) + "\n" + "\n".join(new) + EXTRA)
    print(len(kept), "kept,", len(new), "added, +1 extra")
    # key map for the manuscript
    km = {}
    for e in (BIB.read_text().split("\n@")):
        m = re.search(r"\{([^,]+),[\s\S]*?pmid\s*=\s*\{(\d+)\}", e)
    return

if __name__ == "__main__":
    main()
