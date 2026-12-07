"""Count words in the main text (Introduction to Conclusions), excluding
tables, figures, captions, equations and references. Writes paper/wordcount.tex."""
import re, subprocess, pathlib

PAPER = pathlib.Path(__file__).resolve().parents[1] / "paper"


def main():
    if not (PAPER / "main.tex").exists():
        return "skipped (manuscript source not included)"
    s = (PAPER / "main.tex").read_text()
    body = s[s.index(r"\section{Introduction}"):s.index(r"\section*{CRediT")]
    body = re.sub(r"(?s)\\begin\{(table|figure|equation)\*?\}.*?\\end\{\1\*?\}", " ", body)
    body = re.sub(r"\\cite\{[^}]*\}", " ", body)
    txt = subprocess.run(["detex", "-n"], input=body, capture_output=True, text=True).stdout
    n = len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'.,%-]*", txt))
    (PAPER / "wordcount.tex").write_text(f"{n:,}\n")
    return n


if __name__ == "__main__":
    print(main())
