"""
Input parameters for the small-UAV energy-system model.

Every number used by the model lives in this file. Each entry carries a
`source` string: either a citation key from paper/references.bib, or
"assumption" when the value is an engineering assumption made by the authors.
Change a value here and rerun `python run_all.py` to regenerate every figure
and table in the paper.
"""

# ---------------------------------------------------------------------------
# Global modelling assumptions
# ---------------------------------------------------------------------------
G = 9.81                 # m/s^2
RHO_SL = 1.225           # kg/m^3, ISA sea level
RESERVE = 0.20           # fraction of usable energy kept as landing reserve (Table 4 policy)
ETA_DIST = 0.97          # bus efficiency: wiring, BMS, protection (assumption)
POWER_EXPONENT = 1.5     # P ~ W^1.5 for hover (momentum theory) and cruise at constant C_L

# ---------------------------------------------------------------------------
# Energy-storage technologies (installed level). Units: Wh/kg, W/kg.
# e_cell, e_pack: literature values; e_inst: pack value minus installation
# overhead (mounting, wiring, thermal hardware). See Table 2 of the paper.
# ---------------------------------------------------------------------------
BATTERIES = {
    "LiPo": dict(label="LiPo (high-rate)", e_cell=185, e_pack=155, e_inst=132,
                 p_inst=2200, cycles=(250, 500), tier="Flight-tested",
                 source="Townsend2020; Zhao2025; manufacturer data (assumption for e_inst)"),
    "HighNi": dict(label="High-Ni Li-ion", e_cell=269, e_pack=240, e_inst=208,
                   p_inst=650, cycles=(500, 1000), tier="Pack",
                   source="Manthiram2020; Tu2026; representative cell/pack values (author estimate); e_inst assumption"),
    "SiAnode": dict(label="Si-anode Li-ion", e_cell=320, e_pack=275, e_inst=238,
                    p_inst=620, cycles=(400, 800), tier="Pack",
                    source="Chae2020; Obrovac2014; conservative relative to Amprius2025SiCore450"),
    "LFP": dict(label="LFP", e_cell=160, e_pack=135, e_inst=115,
                p_inst=750, cycles=(2000, 3000), tier="Pack",
                source="Manthiram2020; Dunn2011"),
    "NaIon": dict(label="Na-ion", e_cell=145, e_pack=112, e_inst=96,
                  p_inst=350, cycles=(1500, 3000), tier="Pack",
                  source="Zhang2026; Hwang2017; Yu2026; representative cell/pack values (author estimate)"),
    "LiS": dict(label="Li-S (projected pack)", e_cell=500, e_pack=330, e_inst=275,
                p_inst=280, cycles=(100, 250), tier="Projected",
                source="Chen2022; Bi2022; Dorfler2020"),
    "SSLM": dict(label="Solid-state Li-metal (projected pack)", e_cell=604, e_pack=390, e_inst=325,
                 p_inst=310, cycles=(100, 300), tier="Projected",
                 source="SSLiMetal600_2025; Janek2023; Lee2024SPE"),
}

SUPERCAP = dict(label="Supercapacitor (module)", e_inst=4.0, p_inst=5000, tier="Pack",
                source="Simon2008; values for commercial EDLC modules (assumption, see text)")

# ---------------------------------------------------------------------------
# Hydrogen PEMFC hybrid (Case A to C)
# ---------------------------------------------------------------------------
PEMFC = dict(
    lhv_h2=33.33,           # kWh/kg, lower heating value of hydrogen (physical constant)
    eta_fc_sys=0.45,        # net system efficiency incl. BoP parasitics (Borup2007; Pan2019 range 0.40-0.55)
    sp_fc=500.0,            # W/kg, stack + BoP specific power (assumption; Pan2019; GonzalezEspasandin2014)
    fc_margin=1.1,          # stack rated at 1.1 x cruise bus power (assumption)
    buffer_dod=0.8,         # usable depth of discharge of the buffer battery (assumption)
    m_fixed=0.10,           # kg, regulator, valves, plumbing, controller (assumption)
    tank_index=0.04,        # kg H2 per kg of tank system incl. valve, 300-350 bar Type IV (assumption)
    buffer_e=150.0,         # Wh/kg, high-power LiPo buffer battery (assumption)
    buffer_min=0.10,        # kg minimum buffer pack (assumption)
    buffer_time_s=90.0,     # s of peak-minus-FC power the buffer must supply (assumption)
    source="Pan2019; GonzalezEspasandin2014; Borup2007; Tak2026; assumptions noted",
)

# ---------------------------------------------------------------------------
# Solar PV assist (daytime, clear sky)
# ---------------------------------------------------------------------------
SOLAR = dict(
    irradiance=500.0,       # W/m^2 mean daytime plane-of-array irradiance (assumption)
    eta_pv=0.18,            # operating module efficiency incl. temperature and curvature loss
                            # (assumption; Oettershagen2017 measured 23.7% at STC)
    eta_mppt=0.95,          # MPPT efficiency (assumption)
    fill=0.65,              # fraction of wing planform covered by cells (assumption)
    areal_mass=0.59,        # kg/m^2 solar module (Oettershagen2017, measured on AtlantikSolar)
    mppt_mass=0.08,         # kg (assumption)
    source="Oettershagen2017; assumptions noted",
)

# ---------------------------------------------------------------------------
# Reference aircraft (Table 4). P_ref is the average electrical bus power at
# MTOM; P_aux is the weight-independent avionics + payload load inside P_ref.
# ---------------------------------------------------------------------------
CASES = {
    "A": dict(name="Case A: 2 kg quadcopter", mtom=2.0, m_af=0.85, m_pl=0.25, m_e_max=0.90,
              p_ref=240.0, p_peak=550.0, p_aux=15.0, t_hover_s=None, p_hover=None,
              wing_area=None, payload_sweep=(0.0, 0.55)),
    "B": dict(name="Case B: 5 kg fixed-wing", mtom=5.0, m_af=2.20, m_pl=0.80, m_e_max=2.00,
              p_ref=115.0, p_peak=260.0, p_aux=15.0, t_hover_s=None, p_hover=None,
              wing_area=0.90, payload_sweep=(0.2, 1.6)),
    "C": dict(name="Case C: 10 kg lift+cruise VTOL", mtom=10.0, m_af=4.60, m_pl=1.50, m_e_max=3.90,
              p_ref=240.0, p_peak=950.0, p_aux=25.0, t_hover_s=180.0, p_hover=950.0,
              wing_area=1.50, payload_sweep=(0.5, 2.5)),
}

# ---------------------------------------------------------------------------
# TOPSIS decision matrix (author scoring, 1 = worst, 5 = best unless stated).
# Endurance column is filled per case from the model output.
# ---------------------------------------------------------------------------
TOPSIS_CRITERIA = [
    # (key, label, weight, benefit?)
    ("endurance", "Mission endurance (model)", 0.25, True),
    ("power", "Installed specific power", 0.15, True),
    ("safety", "Safety and thermal stability", 0.15, True),
    ("cycle", "Cycle life and reliability", 0.10, True),
    ("trl", "Technology readiness level", 0.10, True),
    ("complexity", "Integration complexity", 0.10, False),
    ("cost", "Cost and supply availability", 0.05, True),
    ("turnaround", "Recharge/refuel turnaround", 0.05, True),
    ("footprint", "Life-cycle footprint", 0.05, True),
]

# Power and cycle-life scores of the batteries are not judged: topsis.py
# computes them from p_inst and the cycle-life midpoint with the thresholds of
# the rubric (Table 9). The hybrids (Solar, PEMFC) carry judged power and cycle
# scores because their power depends on the buffer and their life on stack hours.
TOPSIS_SCORES = {
    #            safety trl complexity cost turnaround footprint
    "LiPo":     dict(safety=2, trl=9, complexity=1, cost=4, turnaround=3, footprint=3),
    "HighNi":   dict(safety=2, trl=9, complexity=2, cost=3, turnaround=3, footprint=2),
    "SiAnode":  dict(safety=3, trl=7, complexity=2, cost=2, turnaround=3, footprint=3),
    "LFP":      dict(safety=4, trl=9, complexity=1, cost=5, turnaround=3, footprint=4),
    "NaIon":    dict(safety=4, trl=6, complexity=1, cost=4, turnaround=3, footprint=4),
    "LiS":      dict(safety=2, trl=4, complexity=2, cost=2, turnaround=3, footprint=3),
    "SSLM":     dict(safety=4, trl=4, complexity=4, cost=1, turnaround=3, footprint=3),
    "Solar":    dict(power=3, cycle=3, safety=3, trl=7, complexity=3, cost=2, turnaround=3, footprint=4),
    "PEMFC":    dict(power=3, cycle=4, safety=3, trl=6, complexity=5, cost=2, turnaround=5, footprint=3),
}
# Rubric thresholds for the computed scores (upper bounds of scores 1-4).
POWER_BANDS = (200, 400, 800, 1500)          # W/kg installed
CYCLE_BANDS = (300, 500, 1000, 3000)         # cycle-life midpoint

# ---------------------------------------------------------------------------
# Life-cycle screening (Section 10). Embodied pack emissions per kWh of
# nameplate capacity. Central value: Peters2017 literature mean (110 kg/kWh);
# upper value: Kim2016 cradle-to-gate NMC pack (140 kg/kWh). The same factor
# is applied to all Li-based chemistries (assumption; chemistry-specific
# values should replace it when harmonised data exist).
# ---------------------------------------------------------------------------
LCA = dict(
    embodied_central=110.0,   # kg CO2-eq per kWh (Peters2017)
    embodied_high=140.0,      # kg CO2-eq per kWh (Kim2016)
    grid_intensity=0.40,      # kg CO2-eq per kWh of charging electricity (assumption; set to local grid)
    eta_charge=0.90,          # charger + battery round-trip (assumption)
)

# ---------------------------------------------------------------------------
# Reproducibility: random seeds and draw counts.
# ---------------------------------------------------------------------------
MC_DRAWS = 5000
MC_SEED = 7            # Monte Carlo endurance draws
TOPSIS_DRAWS = 2000
TOPSIS_SEED = 3        # TOPSIS weight-perturbation draws

# ---------------------------------------------------------------------------
# Monte Carlo input distributions (Section 5.5). "normal_rel": normal with a
# relative standard deviation around the nominal value; "uniform": bounds.
# ---------------------------------------------------------------------------
MC_INPUTS = {
    "p_ref": dict(dist="normal_rel", sd=0.10, shared=True,
                  why="Spread of measured average power between repeated flights and airframes "
                      "of one class; Rodrigues2021 report 4.3% mean energy spread for identical "
                      "flights, so 10% also covers airframe-to-airframe differences (assumption)"),
    "m_af": dict(dist="normal_rel", sd=0.05, shared=True,
                 why="Build-to-build airframe mass spread (assumption)"),
    "e_inst": dict(dist="normal_rel", sd=0.08, shared=False,
                   why="Spread of pack-level values within one chemistry in the reviewed sources (assumption)"),
    "e_inst_projected": dict(dist="normal_rel", sd=0.15, shared=False,
                             why="Wider spread for projected Li-S and solid-state packs (Tier 7)"),
    "eta_fc": dict(dist="uniform", lo=0.40, hi=0.50, shared=False,
                   why="Net PEMFC system efficiency range (Pan2019; GonzalezEspasandin2014)"),
    "tank_index": dict(dist="uniform", lo=0.03, hi=0.05, shared=False,
                       why="Small Type IV cylinders with valve and regulator (assumption; "
                           "SwiderLyons2013 report about 0.11 for a 4 kg vessel)"),
    "sp_fc": dict(dist="uniform", lo=400.0, hi=600.0, shared=False,
                  why="Stack plus BoP specific power (assumption informed by Pan2019)"),
    "irradiance": dict(dist="uniform", lo=300.0, hi=700.0, shared=False,
                       why="Daytime plane-of-array irradiance, clear to hazy sky (assumption)"),
}

# ---------------------------------------------------------------------------
# One-at-a-time sensitivity ranges (Section 5.6). relative=True multiplies the
# case value; otherwise the numbers are absolute.
# ---------------------------------------------------------------------------
OAT_RANGES = {
    "p_ref": dict(lo=0.80, hi=1.20, relative=True, label="Average power $P_{\\mathrm{ref}}$ $\\pm$20%"),
    "m_af": dict(lo=0.90, hi=1.10, relative=True, label="Airframe mass $m_{\\mathrm{af}}$ $\\pm$10%"),
    "e_inst_scale": dict(lo=0.85, hi=1.15, label="Battery $e_{\\mathrm{inst}}$ $\\pm$15%"),
    "reserve": dict(lo=0.30, hi=0.10, label="Reserve $r$ 30% to 10%"),
    "eta_fc": dict(lo=0.40, hi=0.55, label="PEMFC efficiency 0.40 to 0.55"),
    "tank_index": dict(lo=0.03, hi=0.06, label="Tank index $w_{\\mathrm{H_2}}$ 0.03 to 0.06"),
    "sp_fc": dict(lo=350.0, hi=700.0, label="Stack + BoP 350 to 700 W/kg"),
}

# ---------------------------------------------------------------------------
# Published flight data used to check the model (Section 5.4). Every number is
# quoted from the cited source; derived numbers are computed in validate.py.
# ---------------------------------------------------------------------------
VALIDATION = {
    # DJI Matrice 100, 188-209 instrumented flights (Rodrigues2021, Rodrigues2022).
    # Cruise regression of measured average power: P = b1 * m^1.5 / sqrt(rho) + b0.
    "M100": dict(b1=68.9, b1_se=2.0, b0=16.8, b0_se=15.0, r2=0.85, energy_are=0.021,
                 masses=(3.68, 3.93, 4.18), rotor_d_in=13.0, n_rotors=4, rho=1.225,
                 battery_wh=130.0, source="Rodrigues2021; Rodrigues2022"),
    # NRL Ion Tiger, compressed-hydrogen PEMFC flight (SwiderLyons2013).
    "IonTiger": dict(mto_lb=35.0, h2_lb=1.1, tank_lb=9.0, p_avg=300.0, eta_fc_reported=0.50,
                     endurance_h=26.0, p_fc_max=550.0, source="SwiderLyons2013"),
    # ETH AtlantikSolar AS-2, 81 h solar flight (Oettershagen2017).
    "AtlantikSolar": dict(mto=6.93, m_bat=2.92, e_bat=733.0, p_level=(39.7, 41.8), span=5.6,
                          aspect=18.5, source="Oettershagen2017"),
    # Assumed propeller diameters bracketing a 2 kg quadcopter (assumption).
    "caseA_prop_in": (9.0, 10.0, 11.0),
}

# ---------------------------------------------------------------------------
# Additional life-cycle inputs (Section 6).
# ---------------------------------------------------------------------------
LCA.update(
    grid_sweep=(0.02, 0.90),        # kg CO2-eq/kWh, from near-zero-carbon power to coal-heavy grids
    electrolyser_eff=(0.60, 0.70),  # LHV basis (assumption)
    functional_unit="one flight hour of the Case B mission at baseline payload",
)
