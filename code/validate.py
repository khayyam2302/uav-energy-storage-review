"""Check the model against published flight data (Section 5.4).

Three checks, each against a different part of the model:
  V1  Power law, Eq. (6): the DJI Matrice 100 regression of measured average
      power on m^1.5 (Rodrigues2021; Rodrigues2022) has the same form as Eq. (6).
      The fitted slope gives the electrical-to-ideal efficiency of the rotor
      system, which is then used to test the Case A power assumption.
  V2  Hydrogen energy chain, Eq. (10): the Ion Tiger PEMFC flight
      (SwiderLyons2013) is recomputed from its hydrogen mass and average power.
  V3  Fixed-wing power level: Case B power is compared with the measured
      level-flight power of AtlantikSolar (Oettershagen2017), scaled by Eq. (2).
"""
import numpy as np
import params as P

G = P.G
LB = 0.45359237


def disc_area(d_in, n):
    r = d_in * 0.0254 / 2
    return n * np.pi * r ** 2


def v1_power_law():
    v = P.VALIDATION["M100"]
    A = disc_area(v["rotor_d_in"], v["n_rotors"])
    b1_ideal = G ** 1.5 / np.sqrt(2 * A)          # W per (kg^1.5 / sqrt(kg/m3))
    eff = b1_ideal / v["b1"]                       # figure of merit x motor/ESC efficiency
    eff_lo = b1_ideal / (v["b1"] + 2 * v["b1_se"])
    eff_hi = b1_ideal / (v["b1"] - 2 * v["b1_se"])
    p = [v["b1"] * m ** 1.5 / np.sqrt(v["rho"]) + v["b0"] for m in v["masses"]]
    # Eq. (6) anchored at the lightest point predicts the heaviest:
    m0, m1 = v["masses"][0], v["masses"][-1]
    p_eq6 = (p[0] - v["b0"]) * (m1 / m0) ** 1.5 + v["b0"]
    # Case A power from the M100 efficiency and a bracket of propeller sizes
    c = P.CASES["A"]
    pa = {}
    for d in P.VALIDATION["caseA_prop_in"]:
        Aa = disc_area(d, 4)
        p_ind = (c["mtom"] * G) ** 1.5 / np.sqrt(2 * P.RHO_SL * Aa)
        pa[d] = p_ind / eff + c["p_aux"]
    return dict(A=A, b1_ideal=b1_ideal, eff=eff, eff_lo=eff_lo, eff_hi=eff_hi, p_m100=p,
                p_heavy_eq6=p_eq6, caseA_power=pa, caseA_pref=c["p_ref"])


def v2_hydrogen_chain():
    v = P.VALIDATION["IonTiger"]
    m_h2 = v["h2_lb"] * LB
    m_tank = v["tank_lb"] * LB
    e_lhv = m_h2 * P.PEMFC["lhv_h2"]               # kWh
    t_model = e_lhv * P.PEMFC["eta_fc_sys"] * P.ETA_DIST * 1000 / v["p_avg"]
    t_rep = e_lhv * v["eta_fc_reported"] * P.ETA_DIST * 1000 / v["p_avg"]
    idx = m_h2 / (m_h2 + m_tank)
    return dict(m_h2=m_h2, m_tank=m_tank, t_model=t_model, t_reported_eta=t_rep, t_meas=v["endurance_h"],
                err_model=(t_model - v["endurance_h"]) / v["endurance_h"],
                err_rep=(t_rep - v["endurance_h"]) / v["endurance_h"], tank_index=idx,
                mto=v["mto_lb"] * LB)


def v3_fixed_wing_power():
    v = P.VALIDATION["AtlantikSolar"]
    S = v["span"] ** 2 / v["aspect"]
    c = P.CASES["B"]
    p_meas = max(v["p_level"])
    # Eq. (2): P ~ W^1.5 / sqrt(S) at the same C_D / C_L^1.5
    p_scaled = p_meas * (c["mtom"] / v["mto"]) ** 1.5 * np.sqrt(S / c["wing_area"])
    p_prop_B = c["p_ref"] - c["p_aux"]
    return dict(S=S, p_meas=p_meas, p_scaled=p_scaled, p_prop_B=p_prop_B, ratio=p_prop_B / p_scaled,
                w_per_n_atl=p_meas / (v["mto"] * G), w_per_n_B=p_prop_B / (c["mtom"] * G))


def run():
    return dict(v1=v1_power_law(), v2=v2_hydrogen_chain(), v3=v3_fixed_wing_power())


if __name__ == "__main__":
    import json
    print(json.dumps(run(), indent=1, default=float))
