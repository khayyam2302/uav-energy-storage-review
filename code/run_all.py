"""Regenerate every figure, table and the results summary used in the paper.
Usage:  python run_all.py
"""
import make_figures
import make_tables

if __name__ == "__main__":
    base, mc, inp = make_figures.main()
    s, _ = make_tables.main(base, mc, inp)
    import wordcount; print("Main-text words:", wordcount.main())
    print("Figures written to ../paper/figures, tables to ../paper/tables")
    for c, d in s["endurance"].items():
        print(c, d)
