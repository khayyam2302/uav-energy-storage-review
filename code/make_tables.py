"""Write LaTeX tables, number macros and a JSON summary from the model.
Output: ../paper/tables/"""
import json
import os
import numpy as np
import params as P
import model as M
import topsis as T
import validate as V

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "paper", "tables")
os.makedirs(OUT, exist_ok=True)

SHORT = {"LiPo": "LiPo", "HighNi": "High-Ni", "SiAnode": "Si-anode", "LFP": "LFP", "NaIon": "Na-ion",
         "LiS": "Li-S", "SSLM": "SS Li-metal", "Solar": "Solar", "PEMFC": "PEMFC"}


def fmt(x, nd=1):
    return "n/a" if (x is None or not np.isfinite(x)) else f"{x:,.{nd}f}"


def write(name, lines):
    open(os.path.join(OUT, name), "w").write("\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
def results_table(base, mc):
    lines = [r"\begin{tabular}{@{}lccccccccc@{}}", r"\toprule",
             r" & \multicolumn{3}{c}{Case A (2 kg multirotor)} & \multicolumn{3}{c}{Case B (5 kg fixed-wing)} & \multicolumn{3}{c}{Case C (10 kg VTOL)}\\",
             r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(l){8-10}",
             r"Option & $t$ (min) & P10--P90 & $C_i$ (rank) & $t$ (min) & P10--P90 & $C_i$ (rank) & $t$ (min) & P10--P90 & $C_i$ (rank)\\",
             r"\midrule"]
    ranks = {c: T.rank_case(base[c]) for c in "ABC"}
    for a in M.ARCHS:
        row = [M.ARCH_LABELS[a]]
        for c in "ABC":
            v = mc[c][a]; v = v[np.isfinite(v)]
            r = ranks[c].get(a)
            best = r and r[1] == 1
            row.append(fmt(base[c][a]))
            row.append(f"{np.percentile(v,10):.0f}--{np.percentile(v,90):.0f}" if v.size else "n/a")
            row.append((r"\textbf{" if best else "") + (f"{r[0]:.2f} ({r[1]})" if r else "n/a") + ("}" if best else ""))
        lines.append(" & ".join(row) + r"\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    write("tab_results.tex", lines)
    return ranks


def pemfc_table():
    lines = [r"\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lccc@{}}", r"\toprule",
             r"Item & Case A & Case B & Case C\\", r"\midrule"]
    br = {c: M.pemfc_breakdown(c) for c in "ABC"}
    rows = [("Energy-subsystem mass $m_e$ (kg)", "m_e", 2), ("Stack with BoP $m_{\\mathrm{fc}}$ (kg)", "m_fc", 2),
            ("Buffer battery $m_{\\mathrm{buf}}$ (kg)", "m_buf", 2), ("Fixed hardware $m_{\\mathrm{fix}}$ (kg)", "m_fixed", 2),
            ("Tank system $m_{\\mathrm{tank}}$ (kg)", "m_tank", 2), ("Hydrogen on board (g)", "m_h2", 0),
            ("Rated stack power $P_{\\mathrm{fc}}$ (W)", "p_fc", 0), ("Peak bus power $P_{\\mathrm{pk}}$ (W)", "p_peak", 0),
            ("Usable energy after reserve $E_{\\mathrm{use}}$ (Wh)", "e_use", 0), ("Endurance $t$ (min)", "endurance", 1)]
    for lab, k, nd in rows:
        vals = [br[c][k] * (1000 if k == "m_h2" else 1) for c in "ABC"]
        lines.append(lab + " & " + " & ".join(fmt(v, nd) for v in vals) + r"\\")
    share = [(br[c]["m_fc"] + br[c]["m_buf"] + br[c]["m_fixed"]) / br[c]["m_e"] * 100 for c in "ABC"]
    lines.append(r"Non-tank share of $m_e$ (\%) & " + " & ".join(f"{v:.0f}" for v in share) + r"\\")
    lines += [r"\bottomrule", r"\end{tabular*}"]
    write("tab_pemfc.tex", lines)
    return br, share


def decision_table():
    crit = P.TOPSIS_CRITERIA
    short = {"power": "Power", "safety": "Safety", "cycle": "Cycle life", "trl": "TRL",
             "complexity": "Complexity", "cost": "Cost/supply", "turnaround": "Turnaround",
             "footprint": "Footprint"}
    lines = [r"\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}l" + "c" * (len(crit) - 1) + "@{}}", r"\toprule",
             "Option & " + " & ".join(short[c[0]] for c in crit[1:]) + r"\\",
             r"Weight & " + " & ".join(f"{c[2]:.2f}" for c in crit[1:]) + r"\\",
             r"Direction & " + " & ".join("max" if c[3] else "min" for c in crit[1:]) + r"\\", r"\midrule"]
    for a in M.ARCHS:
        s = T.scores(a)
        cells = []
        for c in crit[1:]:
            k = c[0]
            computed = a in P.BATTERIES and k in ("power", "cycle")
            cells.append(f"{s[k]}" + (r"$^{\dagger}$" if computed else ""))
        lines.append(M.ARCH_LABELS[a] + " & " + " & ".join(cells) + r"\\")
    lines += [r"\bottomrule", r"\end{tabular*}"]
    write("tab_decision.tex", lines)


def weight_sweep_table(base):
    w0 = np.array([c[2] for c in P.TOPSIS_CRITERIA])
    sweep = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50]
    res = {}
    lines = [r"\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}l" + "c" * (len(sweep) + 1) + "@{}}", r"\toprule",
             r"Case & \multicolumn{" + str(len(sweep)) + r"}{c}{Endurance weight $w_1$} & Equal\\",
             r"\cmidrule(lr){2-" + str(len(sweep) + 1) + "}",
             " & " + " & ".join(f"{x:.2f}" for x in sweep) + r" & weights\\", r"\midrule"]
    for c in "ABC":
        row = []
        for we in sweep:
            w = np.r_[we, w0[1:] / w0[1:].sum() * (1 - we)]
            row.append(T.first(T.rank_case(base[c], w)))
        eq = T.first(T.rank_case(base[c], np.ones(len(w0)) / len(w0)))
        res[c] = dict(sweep=dict(zip(sweep, row)), equal=eq)
        lines.append(f"{c} & " + " & ".join(SHORT[x] for x in row) + f" & {SHORT[eq]}" + r"\\")
    lines += [r"\bottomrule", r"\end{tabular*}"]
    write("tab_weight_sweep.tex", lines)
    return res


def lca_rows(base, grid=None, case="B"):
    """Screening estimate of CO2-eq per flight hour (functional unit: one
    flight hour of the Case B mission at baseline payload)."""
    L = P.LCA
    gi = L["grid_intensity"] if grid is None else grid
    c = P.CASES[case]
    rows = {}
    for k in ["LiPo", "HighNi", "SiAnode", "LFP", "NaIon"]:
        b = P.BATTERIES[k]
        t_h = base[case][k] / 60.0
        e_kwh = b["e_inst"] * c["m_e_max"] / 1000.0
        lo_c, hi_c = b["cycles"]; mid = (lo_c + hi_c) / 2
        emb = L["embodied_central"] * e_kwh / (mid * t_h)
        emb_lo = L["embodied_central"] * e_kwh / (hi_c * t_h)
        emb_hi = L["embodied_high"] * e_kwh / (lo_c * t_h)
        e_draw = b["e_inst"] * c["m_e_max"] * (1 - P.RESERVE) / 1000.0  # kWh drawn from the pack per flight (reserve stays on board)
        kwh_h = e_draw / L["eta_charge"] / t_h
        chg = kwh_h * gi
        rows[k] = dict(cycles=(lo_c, hi_c), t=base[case][k], embodied=emb, embodied_lo=emb_lo, embodied_hi=emb_hi,
                       charging=chg, total=emb + chg, kwh_per_h=kwh_h, share_mfg=emb / (emb + chg))
    br = M.pemfc_breakdown(case)
    t_h = br["endurance"] / 60.0
    # hydrogen consumed per flight hour; the reserve share stays in the tank, as for the batteries
    h2_h = br["e_use"] / (P.PEMFC["lhv_h2"] * 1000 * P.PEMFC["eta_fc_sys"] * P.ETA_DIST) / t_h
    kwh = [h2_h * P.PEMFC["lhv_h2"] / e for e in L["electrolyser_eff"][::-1]]
    rows["PEMFC"] = dict(h2_g_per_h=h2_h * 1000, kwh_per_h=kwh, use=[k_ * gi for k_ in kwh], t=br["endurance"])
    return rows


def lca_table(base):
    rows = lca_rows(base)
    lines = [r"\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lcccccc@{}}", r"\toprule",
             r"Option & Cycle life & $t$ & \multicolumn{2}{c}{Manufacturing} & Use phase & Total\\",
             r"\cmidrule(lr){4-5}",
             r" & & (min) & mid-life & range & & (mid-life)\\", r"\midrule"]
    for k in ["LiPo", "HighNi", "SiAnode", "LFP", "NaIon"]:
        r = rows[k]; lo_c, hi_c = r["cycles"]
        lines.append(f"{M.ARCH_LABELS[k]} & {lo_c:,}--{hi_c:,} & {r['t']:.0f} & {r['embodied']:.3f} & "
                     f"{r['embodied_lo']:.3f}--{r['embodied_hi']:.3f} & {r['charging']:.3f} & {r['total']:.3f}\\\\")
    p = rows["PEMFC"]
    lines.append(r"\midrule")
    lines.append(f"PEMFC hybrid (grid electrolysis) & -- & {p['t']:.0f} & excluded & excluded & "
                 f"{p['use'][0]:.3f}--{p['use'][1]:.3f} & {p['use'][0]:.3f}--{p['use'][1]:.3f}\\\\")
    lines += [r"\bottomrule", r"\end{tabular*}"]
    write("tab_lca_flight.tex", lines)
    return rows


def params_table():
    """Input provenance: every model input with value, type and basis."""
    c = P.CASES
    f = P.PEMFC; s = P.SOLAR
    R = [
        ("Aircraft and mission", None),
        ("MTOM, $m_{\\mathrm{af}}$, $m_{\\mathrm{pl}}$, $m_{e,\\max}$", "Table~\\ref{tab:cases}", "A",
         "Representative of each class; $m_{\\mathrm{af}}$ normal with 5\\% SD in the Monte Carlo"),
        ("$P_{\\mathrm{ref}}$, Case A", f"{c['A']['p_ref']:.0f} W", "A, V",
         "Checked against DJI Matrice 100 flight data (Section~\\ref{sec:validation}); normal, 10\\% SD"),
        ("$P_{\\mathrm{ref}}$, Cases B and C", f"{c['B']['p_ref']:.0f} and {c['C']['p_ref']:.0f} W", "A, V",
         "Case B compared with AtlantikSolar (Section~\\ref{sec:validation}); normal, 10\\% SD"),
        ("$P_{\\mathrm{aux}}$", "15--25 W", "A", "Avionics and payload electronics"),
        ("Hover phase, Case C", f"{c['C']['t_hover_s']:.0f} s at {c['C']['p_hover']:.0f} W", "A",
         "Take-off and landing transitions together"),
        ("Power exponent", "1.5", "L, V", "Momentum theory and constant-$C_L$ cruise \\cite{Leishman2006,Anderson1999}; flight data \\cite{Rodrigues2022}"),
        ("System", None),
        ("$\\eta_{\\mathrm{dist}}$", f"{P.ETA_DIST:.2f}", "A", "Wiring, protection and BMS losses"),
        ("Reserve $r$", f"{P.RESERVE:.2f}", "A", "Share of usable energy kept for landing; 0.10--0.30 in the sensitivity test"),
        ("Batteries", None),
        ("$e_{\\mathrm{cell}}$, $e_{\\mathrm{pack}}$", "Table~\\ref{tab:chem}", "L, R",
         "Cited sources; High-Ni and Na-ion are representative values"),
        ("$e_{\\mathrm{inst}}$", "Table~\\ref{tab:chem}", "A", "Pack value less mounting, wiring and thermal hardware; normal, 8\\% SD (15\\% for projected packs)"),
        ("PEMFC hybrid", None),
        ("$\\eta_{\\mathrm{fc}}$", f"{f['eta_fc_sys']:.2f}", "L, V", "\\cite{Pan2019,GonzalezEspasandin2014}; checked with Ion Tiger \\cite{SwiderLyons2013}; uniform 0.40--0.50"),
        ("Stack + BoP specific power", f"{f['sp_fc']:.0f} W/kg", "A", "Informed by \\cite{Pan2019}; uniform 400--600 W/kg"),
        ("Stack rating $P_{\\mathrm{fc}}$", f"{f['fc_margin']:.1f}\\,$P(m_{{\\mathrm{{TO}}}})$", "A", "Margin over cruise bus power"),
        ("$w_{\\mathrm{H_2}}$", f"{f['tank_index']:.2f}", "A, V", "Small Type IV cylinder with valve and regulator; uniform 0.03--0.05"),
        ("Buffer battery", f"{f['buffer_e']:.0f} Wh/kg, DoD {f['buffer_dod']:.1f}", "A", f"At least {f['buffer_min']:.2f} kg; {f['buffer_time_s']:.0f} s of peak power (Cases A, B)"),
        ("$m_{\\mathrm{fix}}$", f"{f['m_fixed']:.2f} kg", "A", "Regulator, valves, controller"),
        ("LHV$_{\\mathrm{H_2}}$", f"{f['lhv_h2']:.2f} kWh/kg", "C", "Physical constant"),
        ("Solar assist", None),
        ("$\\eta_{\\mathrm{pv}}$, $\\eta_{\\mathrm{mppt}}$", f"{s['eta_pv']:.2f}, {s['eta_mppt']:.2f}", "A, L",
         "Operating values; AtlantikSolar modules 23.7\\% at STC, MPPT 0.95 \\cite{Oettershagen2017}"),
        ("Module areal mass", f"{s['areal_mass']:.2f} kg/m$^2$", "L", "Measured on AtlantikSolar \\cite{Oettershagen2017}"),
        ("Fill factor $f$, irradiance $G$", f"{s['fill']:.2f}, {s['irradiance']:.0f} W/m$^2$", "A", "$G$ uniform 300--700 W/m$^2$"),
    ]
    lines = [r"\begin{tabularx}{\textwidth}{@{}P{3.5cm}P{2.4cm}P{0.9cm}L@{}}", r"\toprule",
             r"Input & Value & Type & Basis and uncertainty treatment\\", r"\midrule"]
    for r in R:
        if r[1] is None:
            lines.append(r"\multicolumn{4}{@{}l}{\textit{" + r[0] + r"}}\\")
        else:
            lines.append(" & ".join(r) + r"\\")
    lines += [r"\bottomrule", r"\end{tabularx}"]
    write("tab_params.tex", lines)


def validation_table(v):
    v1, v2, v3 = v["v1"], v["v2"], v["v3"]
    pa = v1["caseA_power"]
    m = P.VALIDATION["M100"]
    lines = [r"\begin{tabularx}{\textwidth}{@{}P{2.2cm}P{3.3cm}P{2.6cm}LP{1.9cm}@{}}", r"\toprule",
             r"Check & Published data & Published value & Model or derived value & Outcome\\", r"\midrule",
             f"V1 Power law, Eq.~\\eqref{{eq:power}} & DJI Matrice 100, 188 flights at 3.68--4.18\\,kg \\cite{{Rodrigues2021,Rodrigues2022}} & "
             f"$\\bar P = b_1 m^{{1.5}}/\\sqrt\\rho + b_0$, $R^2 = {m['r2']:.2f}$, energy error {m['energy_are']*100:.1f}\\% & "
             f"Same form as Eq.~\\eqref{{eq:power}}; implied rotor-system efficiency {v1['eff']:.2f} ({v1['eff_lo']:.2f}--{v1['eff_hi']:.2f}) & Form supported\\\\",
             f"V1 Case A power & Efficiency above applied to a 2\\,kg quadcopter with 9 to 11\\,in rotors & -- & "
             f"{pa[11.0]:.0f}--{pa[9.0]:.0f}\\,W ({pa[10.0]:.0f}\\,W at 10\\,in), against $P_{{\\mathrm{{ref}}}} = {v1['caseA_pref']:.0f}$\\,W & Assumption inside range\\\\",
             f"V2 Hydrogen chain, Eq.~\\eqref{{eq:pemfc}} & Ion Tiger (US Naval Research Laboratory), {v2['mto']:.1f}\\,kg, {v2['m_h2']:.2f}\\,kg H$_2$, 300\\,W mean \\cite{{SwiderLyons2013}} & "
             f"{v2['t_meas']:.0f}\\,h flight & {v2['t_model']:.1f}\\,h at $\\eta_{{\\mathrm{{fc}}}} = 0.45$ ({v2['err_model']*100:+.0f}\\%); {v2['t_reported_eta']:.1f}\\,h at the reported 0.50 ({v2['err_rep']*100:+.0f}\\%) & Chain reproduced\\\\",
             f"V2 Tank index & Same aircraft & {v2['tank_index']:.2f} (4.1\\,kg vessel, 345\\,bar) & Model uses 0.03--0.05 for smaller cylinders & Model conservative\\\\",
             f"V3 Fixed-wing power & AtlantikSolar AS-2, 6.93\\,kg, $S = {v3['S']:.2f}$\\,m$^2$ \\cite{{Oettershagen2017}} & "
             f"{min(P.VALIDATION['AtlantikSolar']['p_level']):.1f}--{v3['p_meas']:.1f}\\,W in level flight & Scaled to Case B by Eq.~\\eqref{{eq:cruise}}: {v3['p_scaled']:.0f}\\,W; Case B uses {v3['p_prop_B']:.0f}\\,W ({v3['ratio']:.1f}$\\times$) & Case B power conservative\\\\",
             r"\bottomrule", r"\end{tabularx}"]
    write("tab_validation.tex", lines)


def mc_driver_table(mc, inp):
    """Spearman rank correlation between each sampled input and endurance."""
    show = [("A", "SiAnode"), ("A", "PEMFC"), ("B", "SiAnode"), ("B", "PEMFC"), ("C", "SiAnode"), ("C", "PEMFC")]
    keys = ["p_ref", "m_af", "e_inst", "eta_fc", "tank_index", "sp_fc"]
    lab = {"p_ref": "Average power $P_{\\mathrm{ref}}$", "m_af": "Airframe mass $m_{\\mathrm{af}}$",
           "e_inst": "Battery $e_{\\mathrm{inst}}$", "eta_fc": "PEMFC efficiency $\\eta_{\\mathrm{fc}}$",
           "tank_index": "Tank index $w_{\\mathrm{H_2}}$", "sp_fc": "Stack + BoP specific power"}
    dist = {"p_ref": "Normal, SD 10\\%", "m_af": "Normal, SD 5\\%", "e_inst": "Normal, SD 8\\%",
            "eta_fc": "Uniform 0.40--0.50", "tank_index": "Uniform 0.03--0.05", "sp_fc": "Uniform 400--600 W/kg"}
    res = {}
    lines = [r"\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}llcccccc@{}}", r"\toprule",
             r" & & \multicolumn{2}{c}{Case A} & \multicolumn{2}{c}{Case B} & \multicolumn{2}{c}{Case C}\\",
             r"\cmidrule(lr){3-4}\cmidrule(lr){5-6}\cmidrule(l){7-8}",
             r"Input & Distribution & Si-anode & PEMFC & Si-anode & PEMFC & Si-anode & PEMFC\\", r"\midrule"]
    for k in keys:
        row = [lab[k], dist[k]]
        for c, a in show:
            x = inp[c][a].get(k)
            if x is None:
                row.append("--"); continue
            y = mc[c][a]; ok = np.isfinite(y)
            r = M.spearman(x[ok], y[ok])
            res.setdefault(f"{c}-{a}", {})[k] = round(r, 3)
            row.append(f"{r:+.2f}")
        lines.append(" & ".join(row) + r"\\")
    lines += [r"\bottomrule", r"\end{tabular*}"]
    write("tab_mc_drivers.tex", lines)
    return res


def ratio(case, ov):
    return M.endurance(case, "PEMFC", ov=ov) / M.endurance(case, "SiAnode", ov=ov)


def si(case, ov):
    return M.endurance(case, "SiAnode", ov=ov)


def oat_summary():
    return {"A_si": M.oat("A", si), "A_ratio": M.oat("A", ratio), "B_ratio": M.oat("B", ratio),
            "C_ratio": M.oat("C", ratio)}


def numbers_tex(d):
    """LaTeX macros so that the text, abstract and conclusions quote the code."""
    lines = ["% Generated by code/make_tables.py. Do not edit by hand.",
             r"\makeatletter", r"\newcommand{\val}[1]{\@ifundefined{val@#1}{\textbf{??}}{\@nameuse{val@#1}}}", r"\makeatother"]
    for k, v in d.items():
        lines.append(r"\expandafter\def\csname val@" + k + r"\endcsname{" + v + "}")
    write("numbers.tex", lines)


def breakeven(base, case):
    tp = base[case]["PEMFC"]
    lo, hi = 100.0, 2000.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if M.battery_endurance(case, "SiAnode", ov={"e_inst": mid}) < tp:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def main(base=None, mc=None, inp=None):
    base = base or M.baseline_table()
    if mc is None or inp is None:
        mc, inp = M.monte_carlo(return_inputs=True)
    ranks = results_table(base, mc)
    br, share = pemfc_table()
    decision_table()
    lca = lca_table(base)
    sweep = weight_sweep_table(base)
    params_table()
    val = V.run()
    validation_table(val)
    drivers = mc_driver_table(mc, inp)
    oat = oat_summary()
    sens = {c: T.weight_sensitivity(base[c]) for c in "ABC"}
    eta = {c: M.eta_endurance(c, "SiAnode", 0.20) for c in "ABC"}
    prob = {c: float(np.mean(mc[c]["PEMFC"] > mc[c]["SiAnode"])) for c in "ABC"}
    be = {c: breakeven(base, c) for c in "BC"}
    caai = {k: 1 - b["e_inst"] / b["e_cell"] for k, b in P.BATTERIES.items()}

    N = {}
    for c in "ABC":
        for a in M.ARCHS:
            if np.isfinite(base[c][a]):
                N[f"t{c}-{a}"] = f"{base[c][a]:.1f}"
            v = mc[c][a]; v = v[np.isfinite(v)]
            if v.size:
                N[f"p10{c}-{a}"] = f"{np.percentile(v, 10):.0f}"
                N[f"p90{c}-{a}"] = f"{np.percentile(v, 90):.0f}"
        for a, (ci, rk) in ranks[c].items():
            N[f"C{c}-{a}"] = f"{ci:.2f}"
            N[f"rank{c}-{a}"] = str(rk)
        N[f"eta{c}"] = f"{eta[c]:.2f}"
        N[f"prob{c}"] = f"{prob[c]*100:.1f}" if 0 < prob[c] < 1 else f"{prob[c]*100:.0f}"
        N[f"share{c}"] = f"{share['ABC'.index(c)]:.0f}"
        N[f"h2g{c}"] = f"{br[c]['m_h2']*1000:.0f}"
        for a, s in sens[c].items():
            N[f"wins{c}-{a}"] = f"{s*100:.0f}"
        N[f"eq{c}"] = M.ARCH_LABELS[sweep[c]["equal"]]
    for c in "BC":
        N[f"be{c}"] = f"{be[c]:.0f}"
        N[f"becell{c}"] = f"{be[c] / (1 - caai['SiAnode']):.0f}"
    for k, v in caai.items():
        N[f"caai-{k}"] = f"{v:.2f}"
        N[f"caaipct-{k}"] = f"{v*100:.0f}"
    v1, v2, v3 = val["v1"], val["v2"], val["v3"]
    N.update({"v1eff": f"{v1['eff']:.2f}", "v1efflo": f"{v1['eff_lo']:.2f}", "v1effhi": f"{v1['eff_hi']:.2f}",
              "v1pA9": f"{v1['caseA_power'][9.0]:.0f}", "v1pA10": f"{v1['caseA_power'][10.0]:.0f}",
              "v1pA11": f"{v1['caseA_power'][11.0]:.0f}",
              "v2tmodel": f"{v2['t_model']:.1f}", "v2trep": f"{v2['t_reported_eta']:.1f}",
              "v2err": f"{abs(v2['err_model'])*100:.0f}", "v2errrep": f"{abs(v2['err_rep'])*100:.0f}",
              "v2idx": f"{v2['tank_index']:.2f}", "v2h2": f"{v2['m_h2']:.2f}",
              "v3scaled": f"{v3['p_scaled']:.0f}", "v3ratio": f"{v3['ratio']:.1f}", "v3S": f"{v3['S']:.2f}"})
    for k in ["LiPo", "HighNi", "SiAnode", "LFP", "NaIon"]:
        N[f"lcaTot-{k}"] = f"{lca[k]['total']:.3f}"
        N[f"lcaMfg-{k}"] = f"{lca[k]['share_mfg']*100:.0f}"
        N[f"lcaKwh-{k}"] = f"{lca[k]['kwh_per_h']:.2f}"
    p = lca["PEMFC"]
    N.update({"lcaH2g": f"{p['h2_g_per_h']:.1f}", "lcaH2kwhlo": f"{p['kwh_per_h'][0]:.2f}",
              "lcaH2kwhhi": f"{p['kwh_per_h'][1]:.2f}",
              "lcaH2ratio": f"{np.mean(p['kwh_per_h']) / lca['SiAnode']['kwh_per_h']:.1f}"})
    for k in ["LiPo", "SiAnode", "LFP"]:   # grid intensity at which H2 use phase equals the battery total
        N[f"cross-{k}"] = f"{lca[k]['embodied'] / (np.mean(p['kwh_per_h']) - lca[k]['kwh_per_h']):.2f}"
    for key in ("B_ratio", "C_ratio"):
        vals = [x for pair in oat[key].values() for x in pair]
        N[f"oatmin{key[0]}"] = f"{min(vals):.2f}"
        N[f"oatmax{key[0]}"] = f"{max(vals):.2f}"
    a_vals = [x for pair in oat["A_si"].values() for x in pair]
    N["oatAmin"] = f"{min(a_vals):.1f}"
    N["oatAmax"] = f"{max(a_vals):.1f}"
    N["oatAratio"] = f"{max(x for pair in oat['A_ratio'].values() for x in pair):.2f}"
    N["ratioB"] = f"{base['B']['PEMFC'] / base['B']['SiAnode']:.2f}"
    N["ratioC"] = f"{base['C']['PEMFC'] / base['C']['SiAnode']:.2f}"
    numbers_tex(N)

    summary = dict(
        endurance={c: {a: (None if not np.isfinite(v) else round(v, 1)) for a, v in base[c].items()} for c in base},
        topsis={c: {a: [round(v[0], 3), v[1]] for a, v in ranks[c].items()} for c in ranks},
        topsis_weight_sensitivity_first_place=sens,
        topsis_endurance_weight_sweep=sweep,
        eta_end_20pct={c: round(v, 3) for c, v in eta.items()},
        pemfc_breakdown={c: {k: round(v, 4) for k, v in b.items()} for c, b in br.items()},
        mc_p10_p90={c: {a: (None if not np.isfinite(mc[c][a]).any() else
                            [round(float(np.nanpercentile(mc[c][a], 10)), 1), round(float(np.nanpercentile(mc[c][a], 90)), 1)])
                        for a in M.ARCHS} for c in "ABC"},
        mc_spearman=drivers, oat=oat, prob_pemfc_beats_si=prob, breakeven_e_inst=be,
        lca_case_b=lca, validation=val,
        seeds=dict(mc=P.MC_SEED, topsis=P.TOPSIS_SEED, mc_draws=P.MC_DRAWS, topsis_draws=P.TOPSIS_DRAWS),
    )
    json.dump(summary, open(os.path.join(OUT, "results_summary.json"), "w"), indent=2, default=float)
    return summary, N


if __name__ == "__main__":
    s, N = main()
    for k, v in N.items():
        print(k, v)
