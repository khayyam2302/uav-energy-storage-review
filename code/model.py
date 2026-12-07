"""
Boundary-normalised endurance model for small UAV power systems.

The equations are numbered as in Section 5 of the paper.

(5)  Mass allocation. For payload m_pl the energy subsystem gets
         m_e = min(m_e,max, MTOM - m_af - m_pl),   m_TO = m_af + m_pl + m_e.
(6)  Bus power at take-off mass m_TO (W):
         P(m_TO) = (P_ref - P_aux) * (m_TO / MTOM)^1.5 + P_aux.
     The exponent 1.5 holds for hover (momentum theory) and for fixed-wing
     flight at constant lift coefficient.
(7)  Usable battery energy (Wh), after bus losses and the landing reserve r:
         E_use = e_inst * m_e * eta_dist * (1 - r).
(8)  Endurance (h). With hover time t_h (h) at hover power P_h drawn from the
     main source:
         t = t_h + (E_use - P_h,src * t_h) / (P - P_pv).
     Every term of the numerator is in Wh, the denominator in W, so t is in h.
     For a battery P_h,src = P_h. For the PEMFC hybrid the stack supplies
     P_fc during hover and the buffer battery the rest, so P_h,src = min(P_h, P_fc).
(9)  Buffer battery for the PEMFC hybrid:
         m_buf = max(m_buf,min, (P_pk - P_fc) * t_buf / (DoD * e_buf)).
(10) Tank system and hydrogen energy:
         m_tank = m_e - m_fc - m_buf - m_fix,
         E_use  = w_H2 * m_tank * LHV * eta_fc * eta_dist * (1 - r).
(11) Solar assist: P_pv = G * S * f * eta_pv * eta_mppt.

All reported endurance values exclude the reserve: the aircraft lands with
r * E_avail still on board.

Every function accepts an override dict `ov` so that sensitivity and Monte
Carlo studies can change any input without editing params.py. Recognised keys:
p_ref, m_af, e_inst, e_inst_scale, reserve, eta_dist, eta_fc, tank_index, sp_fc, irradiance.
"""
from __future__ import annotations
import numpy as np
import params as P

ARCHS = ["LiPo", "HighNi", "SiAnode", "LFP", "NaIon", "LiS", "SSLM", "Solar", "PEMFC"]
ARCH_LABELS = {
    "LiPo": "LiPo (battery only)",
    "HighNi": "High-Ni Li-ion",
    "SiAnode": "Si-anode Li-ion",
    "LFP": "LFP",
    "NaIon": "Na-ion",
    "LiS": "Li-S (projected)",
    "SSLM": "Solid-state Li-metal (projected)",
    "Solar": "Solar + Si-anode (day)",
    "PEMFC": "PEMFC + battery hybrid",
}
# Options shown in the main results figures (the full set is in the tables).
MAIN = ["LiPo", "HighNi", "SiAnode", "Solar", "PEMFC", "SSLM"]


def _g(ov, key, default):
    return default if not ov or ov.get(key) is None else ov[key]


def _alloc(case, m_pl, ov=None):
    c = P.CASES[case]
    m_af = _g(ov, "m_af", c["m_af"])
    m_e = min(c["m_e_max"], c["mtom"] - m_af - m_pl)
    return max(m_e, 0.0), m_af + m_pl + max(m_e, 0.0)


def bus_power(case, m_to, ov=None, which="cruise"):
    """Average bus power (W) at take-off mass m_to (kg), Eq. (6)."""
    c = P.CASES[case]
    p0 = c["p_hover"] if which == "hover" else c["p_ref"]
    if ov and ov.get("p_ref") is not None:          # P_ref uncertainty scales hover power too
        p0 = p0 * ov["p_ref"] / c["p_ref"]
    return (p0 - c["p_aux"]) * (m_to / c["mtom"]) ** P.POWER_EXPONENT + c["p_aux"]


def _endurance(case, e_use_wh, m_to, ov=None, p_offset=0.0, hover_cap=None):
    """Endurance in minutes from usable energy (Wh), Eq. (8)."""
    c = P.CASES[case]
    p_cruise = max(bus_power(case, m_to, ov) - p_offset, 1e-6)
    if not c["t_hover_s"]:
        return e_use_wh / p_cruise * 60.0
    t_h = c["t_hover_s"] / 3600.0                    # h
    p_h = bus_power(case, m_to, ov, which="hover")   # W
    p_src = p_h if hover_cap is None else min(p_h, hover_cap)
    e_h = p_src * t_h                                # Wh
    if e_use_wh <= e_h:
        return 0.0
    return (t_h + (e_use_wh - e_h) / p_cruise) * 60.0


def battery_endurance(case, tech, m_pl=None, ov=None):
    c = P.CASES[case]
    m_pl = c["m_pl"] if m_pl is None else m_pl
    m_e, m_to = _alloc(case, m_pl, ov)
    if m_e <= 0:
        return 0.0
    e = _g(ov, "e_inst", P.BATTERIES[tech]["e_inst"]) * _g(ov, "e_inst_scale", 1.0)
    r = _g(ov, "reserve", P.RESERVE)
    e_use = e * m_e * _g(ov, "eta_dist", P.ETA_DIST) * (1 - r)
    return _endurance(case, e_use, m_to, ov)


def solar_endurance(case, tech="SiAnode", m_pl=None, ov=None):
    """Daytime, clear-sky endurance with PV assist (winged cases only)."""
    c = P.CASES[case]
    if not c["wing_area"]:
        return np.nan
    s = P.SOLAR
    m_pl = c["m_pl"] if m_pl is None else m_pl
    m_e, m_to = _alloc(case, m_pl, ov)
    a_pv = c["wing_area"] * s["fill"]
    m_batt = m_e - (a_pv * s["areal_mass"] + s["mppt_mass"])
    if m_batt <= 0:
        return 0.0
    p_pv = _g(ov, "irradiance", s["irradiance"]) * a_pv * s["eta_pv"] * s["eta_mppt"]
    e = _g(ov, "e_inst", P.BATTERIES[tech]["e_inst"]) * _g(ov, "e_inst_scale", 1.0)
    r = _g(ov, "reserve", P.RESERVE)
    e_use = e * m_batt * _g(ov, "eta_dist", P.ETA_DIST) * (1 - r)
    return _endurance(case, e_use, m_to, ov, p_offset=p_pv)


def pemfc_breakdown(case, m_pl=None, ov=None):
    """Mass breakdown, power and endurance of the PEMFC hybrid, Eqs. (9)-(10)."""
    c = P.CASES[case]
    f = P.PEMFC
    m_pl = c["m_pl"] if m_pl is None else m_pl
    m_e, m_to = _alloc(case, m_pl, ov)
    p_cruise = bus_power(case, m_to, ov)
    p_fc = f["fc_margin"] * p_cruise
    m_fc = p_fc / _g(ov, "sp_fc", f["sp_fc"])
    if c["t_hover_s"]:
        p_peak = bus_power(case, m_to, ov, which="hover")
        t_buf = c["t_hover_s"]
    else:
        p_peak = bus_power(case, m_to, ov) * c["p_peak"] / c["p_ref"]
        t_buf = f["buffer_time_s"]
    e_buf = max(p_peak - p_fc, 0.0) * t_buf / 3600.0 / f["buffer_dod"]
    m_buf = max(f["buffer_min"], e_buf / f["buffer_e"])
    m_tank = m_e - f["m_fixed"] - m_fc - m_buf
    out = dict(m_e=m_e, m_fc=m_fc, m_buf=m_buf, m_fixed=f["m_fixed"], m_tank=max(m_tank, 0.0),
               m_h2=0.0, e_use=0.0, p_fc=p_fc, p_peak=p_peak, endurance=0.0, m_to=m_to)
    if m_tank <= 0:
        return out
    m_h2 = _g(ov, "tank_index", f["tank_index"]) * m_tank
    r = _g(ov, "reserve", P.RESERVE)
    e_use = m_h2 * f["lhv_h2"] * 1000.0 * _g(ov, "eta_fc", f["eta_fc_sys"]) * _g(ov, "eta_dist", P.ETA_DIST) * (1 - r)
    out.update(m_h2=m_h2, e_use=e_use, endurance=_endurance(case, e_use, m_to, ov, hover_cap=p_fc))
    return out


def endurance(case, arch, m_pl=None, ov=None):
    if arch == "Solar":
        return solar_endurance(case, m_pl=m_pl, ov=ov)
    if arch == "PEMFC":
        return pemfc_breakdown(case, m_pl=m_pl, ov=ov)["endurance"]
    return battery_endurance(case, arch, m_pl=m_pl, ov=ov)


def baseline_table():
    """Endurance (min) of every option at baseline payload for each case."""
    return {case: {a: endurance(case, a) for a in ARCHS} for case in P.CASES}


def eta_endurance(case, tech, frac):
    """Net Endurance Yield, Eq. (4), for a fractional increase `frac` of battery
    mass above m_e,max (MTOM limit relaxed for this sensitivity)."""
    c = P.CASES[case]
    e = P.BATTERIES[tech]["e_inst"]

    def t(m_e):
        m_to = c["m_af"] + c["m_pl"] + m_e
        return _endurance(case, e * m_e * P.ETA_DIST * (1 - P.RESERVE), m_to)

    t0 = t(c["m_e_max"])
    t1 = t(c["m_e_max"] * (1 + frac))
    return ((t1 - t0) / t0) / frac


# ---------------------------------------------------------------------------
# Monte Carlo (Section 5.5). Distributions are listed in params.MC_INPUTS.
# ---------------------------------------------------------------------------
def _draw(rng, spec, nominal, n):
    kind = spec["dist"]
    if kind == "normal_rel":
        return rng.normal(nominal, spec["sd"] * nominal, n)
    if kind == "uniform":
        return rng.uniform(spec["lo"], spec["hi"], n)
    raise ValueError(kind)


def monte_carlo(n=P.MC_DRAWS, seed=P.MC_SEED, return_inputs=False):
    """Paired Monte Carlo: within one draw, shared inputs (power, airframe mass,
    reserve) take the same value for every option. Returns {case: {arch: array}}
    and, optionally, {case: {arch: {input: array}}} for driver analysis."""
    rng = np.random.default_rng(seed)
    out, inputs = {}, {}
    for case in P.CASES:
        c = P.CASES[case]
        shared = {
            "p_ref": _draw(rng, P.MC_INPUTS["p_ref"], c["p_ref"], n),
            "m_af": _draw(rng, P.MC_INPUTS["m_af"], c["m_af"], n),
        }
        out[case], inputs[case] = {}, {}
        for a in ARCHS:
            own = {}
            if a == "PEMFC":
                for k in ("eta_fc", "tank_index", "sp_fc"):
                    own[k] = _draw(rng, P.MC_INPUTS[k], None, n)
            else:
                tech = "SiAnode" if a == "Solar" else a
                e0 = P.BATTERIES[tech]["e_inst"]
                spec = P.MC_INPUTS["e_inst_projected" if P.BATTERIES[tech]["tier"] == "Projected" else "e_inst"]
                own["e_inst"] = _draw(rng, spec, e0, n)
                if a == "Solar":
                    own["irradiance"] = _draw(rng, P.MC_INPUTS["irradiance"], None, n)
            vals = np.empty(n)
            for i in range(n):
                ov = {k: v[i] for k, v in shared.items()}
                ov.update({k: v[i] for k, v in own.items()})
                vals[i] = endurance(case, a, ov=ov)
            out[case][a] = vals
            inputs[case][a] = {**shared, **own}
    return (out, inputs) if return_inputs else out


def spearman(x, y):
    """Spearman rank correlation without SciPy."""
    rx = np.argsort(np.argsort(x)); ry = np.argsort(np.argsort(y))
    return float(np.corrcoef(rx, ry)[0, 1])


# ---------------------------------------------------------------------------
# One-at-a-time sensitivity (Section 5.6). Ranges are in params.OAT_RANGES.
# ---------------------------------------------------------------------------
def oat(case, metric):
    """Return {input: (low_value, high_value)} of `metric(case, ov)` when each
    input in params.OAT_RANGES moves to its low and high end."""
    res = {}
    c = P.CASES[case]
    for key, spec in P.OAT_RANGES.items():
        vals = []
        for end in ("lo", "hi"):
            v = spec[end]
            if spec.get("relative"):
                v = c[key] * v
            vals.append(metric(case, {key: v}))
        res[key] = tuple(vals)
    return res
