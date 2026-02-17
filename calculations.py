"""
SuDS Storage Estimation Calculations

Implements the FSR/FEH rainfall methodology from Environment Agency Report SC030219
"Rainfall Runoff Management for Developments" (2013).

Key references:
- Flood Studies Report (FSR) rainfall-duration-frequency model
- Flood Studies Supplementary Reports (FSSR) growth curves
- FEH rainfall DDF model ratios

The approach uses M5-60 (5-year return period, 60-minute duration rainfall depth)
as the base parameter, then applies:
1. Duration ratios to scale to other storm durations
2. Growth factors to scale to other return periods
3. A climate change uplift (default +30%)
"""

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Regional defaults (approximate M5-60 values and ratio r)
# These are representative values for preliminary feasibility assessment.
# Detailed design should use FEH Web Service site-specific data.
# ---------------------------------------------------------------------------
REGIONAL_DEFAULTS = {
    "London / Thames Valley": {"m5_60": 20.0, "ratio_r": 0.30},
    "Manchester / North West": {"m5_60": 17.0, "ratio_r": 0.35},
    "Birmingham / Midlands": {"m5_60": 18.0, "ratio_r": 0.30},
    "Scotland": {"m5_60": 15.0, "ratio_r": 0.40},
    "Wales": {"m5_60": 19.0, "ratio_r": 0.35},
    "South West": {"m5_60": 18.0, "ratio_r": 0.30},
    "East Anglia": {"m5_60": 16.0, "ratio_r": 0.25},
    "Yorkshire": {"m5_60": 17.0, "ratio_r": 0.35},
}

# ---------------------------------------------------------------------------
# Storm durations to analyse (minutes)
# ---------------------------------------------------------------------------
DURATIONS_MINUTES = [15, 30, 60, 120, 180, 240, 360, 540, 720, 900, 1080, 1440, 1800, 2160, 2880]

# ---------------------------------------------------------------------------
# Return periods (years)
# ---------------------------------------------------------------------------
RETURN_PERIODS = [1, 2, 5, 10, 30, 100, 200]


def _duration_ratio(duration_min: float, ratio_r: float) -> float:
    """
    Calculate the FSR duration ratio that converts M5-60 to M5-D.

    The FSR rainfall-duration-frequency model expresses rainfall depths at
    different durations relative to the 60-minute depth using a power-law
    relationship that depends on the ratio r parameter.

    The ratio r characterises the regional rainfall profile:
      r = M5-60 / M5-1440  (approximately)

    For a duration D (in minutes), the ratio M5-D / M5-60 is derived from
    the FSR/FEH depth-duration-frequency curves. The formulation used here
    is a simplified analytical fit to the FSR tables:

      For D <= 60 min:  factor = (D / 60)^b   where b depends on r
      For D >  60 min:  factor uses a logarithmic interpolation to the
                        24-hour value (1/r) consistent with FSR tables.

    Parameters
    ----------
    duration_min : float
        Storm duration in minutes.
    ratio_r : float
        FSR ratio r (typically 0.2 - 0.4). Represents M5-60 / M5-1440.

    Returns
    -------
    float
        Ratio M5-D / M5-60
    """
    if duration_min <= 0:
        raise ValueError("Duration must be positive")

    # The 24-hour (1440-min) depth ratio relative to 60 min is 1/r by definition
    ratio_1440 = 1.0 / ratio_r

    if duration_min == 60:
        return 1.0

    if duration_min < 60:
        # Sub-hourly: power law fit.
        # Exponent b calibrated so that short durations scale appropriately.
        # For a typical r=0.3, b ≈ 0.64 gives good agreement with FSR tables.
        # b varies with r: higher r (wetter/upland) -> steeper short-duration curve.
        b = 0.4 + 0.8 * ratio_r
        return (duration_min / 60.0) ** b

    # Supra-hourly: log-linear interpolation between 60 min (factor=1) and
    # 1440 min (factor=1/r), consistent with FSR depth-duration curves.
    log_factor = np.log(duration_min / 60.0) / np.log(1440.0 / 60.0)
    return 1.0 + (ratio_1440 - 1.0) * log_factor


def _growth_factor(return_period: float) -> float:
    """
    FSSR 16 growth curve factor relative to 5-year return period.

    The Flood Studies Supplementary Report No. 16 (FSSR 16) provides
    generalised growth curves that relate rainfall depths at different
    return periods to the 5-year depth (M5).

    Growth factor = MT-D / M5-D

    The factors below are representative national average values from
    FSSR 16 Table 1. Regional variations exist but are small for
    preliminary estimation.

    Parameters
    ----------
    return_period : float
        Return period in years.

    Returns
    -------
    float
        Growth factor (MT / M5).
    """
    # FSSR 16 growth factors (national averages)
    # These relate MT-D to M5-D for any duration D
    growth_factors = {
        1: 0.55,    # M1 / M5
        2: 0.73,    # M2 / M5
        5: 1.00,    # M5 / M5 (by definition)
        10: 1.22,   # M10 / M5
        30: 1.56,   # M30 / M5
        100: 1.93,  # M100 / M5
        200: 2.15,  # M200 / M5
    }

    if return_period in growth_factors:
        return growth_factors[return_period]

    # Log-linear interpolation for non-standard return periods
    rps = sorted(growth_factors.keys())
    gfs = [growth_factors[rp] for rp in rps]
    log_rps = [np.log(rp) for rp in rps]
    return float(np.interp(np.log(return_period), log_rps, gfs))


def generate_rainfall_grid(
    m5_60: float,
    ratio_r: float,
    climate_change_factor: float = 1.3,
    durations: list = None,
    return_periods: list = None,
) -> pd.DataFrame:
    """
    Generate design rainfall depths using FSR/FEH methodology.

    For each combination of storm duration D and return period T:
      rainfall_depth = M5-60 × duration_ratio(D) × growth_factor(T) × climate_change_factor

    Parameters
    ----------
    m5_60 : float
        5-year return period, 60-minute duration rainfall depth (mm).
        This is the base parameter from FSR/FEH DDF analysis.
    ratio_r : float
        FSR rainfall profile ratio (typically 0.2-0.4).
        Defined as M5-60 / M5-1440.
    climate_change_factor : float, optional
        Multiplier for climate change allowance (default 1.3 = +30%).
    durations : list of int, optional
        Storm durations in minutes. Defaults to standard set.
    return_periods : list of int, optional
        Return periods in years. Defaults to standard set.

    Returns
    -------
    pd.DataFrame
        Rainfall depths (mm) with durations as rows and return periods as columns.
        Index: duration in minutes.
        Columns: return period labels (e.g. "1yr", "5yr", "100yr").
    """
    if durations is None:
        durations = DURATIONS_MINUTES
    if return_periods is None:
        return_periods = RETURN_PERIODS

    data = {}
    for rp in return_periods:
        col_label = f"{rp}yr"
        depths = []
        for d in durations:
            depth = m5_60 * _duration_ratio(d, ratio_r) * _growth_factor(rp) * climate_change_factor
            depths.append(round(depth, 2))
        data[col_label] = depths

    df = pd.DataFrame(data, index=durations)
    df.index.name = "Duration (min)"
    return df


def calculate_storage_volume(
    site_area_ha: float,
    impermeability_pct: float,
    greenfield_rate_lsha: float,
    rainfall_depths_df: pd.DataFrame,
    interception_storage_mm: float = 0.0,
    runoff_coefficient: float = 0.95,
) -> dict:
    """
    Calculate attenuation storage volume using the simple reservoir routing method.

    For each storm duration D and each return period, the method computes:
      - Inflow volume  = Cv × impermeable_area (m²) × (rainfall_depth - interception) (m)
      - Outflow volume = greenfield_rate (m³/s) × duration (s)
      - Required storage = inflow − outflow  (where positive)

    The critical duration is the one producing the maximum storage requirement.

    This is a simplified version of the methodology in EA Report SC030219
    Section 4, suitable for preliminary feasibility assessment.

    Parameters
    ----------
    site_area_ha : float
        Total site area in hectares.
    impermeability_pct : float
        Percentage of site that is impermeable (0-100).
    greenfield_rate_lsha : float
        Allowable discharge rate in litres per second per hectare.
    rainfall_depths_df : pd.DataFrame
        Design rainfall depths (mm) from generate_rainfall_grid().
        Index = duration (minutes), columns = return period labels.
    interception_storage_mm : float, optional
        Interception storage depth (mm) deducted from each rainfall depth
        before computing inflow. Default 0.0 (no interception).
    runoff_coefficient : float, optional
        Volumetric runoff coefficient Cv (0-1). Proportion of rainfall that
        becomes runoff. Default 0.95.

    Returns
    -------
    dict with keys:
        - "storage_results": dict mapping return period label to {
              "storage_m3": maximum required storage (m³),
              "critical_duration_min": critical storm duration (minutes),
              "storage_per_ha": storage per hectare (m³/ha)
          }
        - "worst_case": the return period label giving the largest storage
        - "max_storage_m3": the largest storage volume across all return periods
        - "max_critical_duration": critical duration for worst case
        - "max_storage_per_ha": storage per hectare for worst case
        - "detailed": DataFrame with storage for every duration/RP combination
    """
    site_area_m2 = site_area_ha * 10_000  # 1 ha = 10,000 m²
    impermeable_area_m2 = site_area_m2 * (impermeability_pct / 100.0)
    greenfield_rate_m3s = greenfield_rate_lsha * site_area_ha / 1000.0  # l/s -> m³/s

    durations = rainfall_depths_df.index.tolist()
    rp_labels = rainfall_depths_df.columns.tolist()

    storage_results = {}
    detailed_data = {}

    for rp_label in rp_labels:
        max_storage = 0.0
        critical_dur = durations[0]

        dur_storages = []
        for dur_min in durations:
            depth_mm = rainfall_depths_df.loc[dur_min, rp_label]
            # Deduct interception storage (e.g. green roofs, permeable surfaces)
            net_depth_mm = max(0.0, depth_mm - interception_storage_mm)
            depth_m = net_depth_mm / 1000.0
            dur_s = dur_min * 60.0

            # Inflow volume: net rainfall falling on impermeable area × Cv
            inflow_m3 = runoff_coefficient * impermeable_area_m2 * depth_m

            # Outflow volume: greenfield discharge over storm duration
            outflow_m3 = greenfield_rate_m3s * dur_s

            # Net storage required (only positive values are meaningful)
            storage_m3 = max(0.0, inflow_m3 - outflow_m3)
            dur_storages.append(round(storage_m3, 1))

            if storage_m3 > max_storage:
                max_storage = storage_m3
                critical_dur = dur_min

        detailed_data[rp_label] = dur_storages

        storage_results[rp_label] = {
            "storage_m3": round(max_storage, 1),
            "critical_duration_min": critical_dur,
            "storage_per_ha": round(max_storage / site_area_ha, 1) if site_area_ha > 0 else 0,
        }

    # Find worst case across all analysed return periods
    worst_rp = max(storage_results, key=lambda k: storage_results[k]["storage_m3"])

    detailed_df = pd.DataFrame(detailed_data, index=durations)
    detailed_df.index.name = "Duration (min)"

    return {
        "storage_results": storage_results,
        "worst_case": worst_rp,
        "max_storage_m3": storage_results[worst_rp]["storage_m3"],
        "max_critical_duration": storage_results[worst_rp]["critical_duration_min"],
        "max_storage_per_ha": storage_results[worst_rp]["storage_per_ha"],
        "detailed": detailed_df,
    }


def calculate_storage_dimensions(storage_volume_m3: float) -> pd.DataFrame:
    """
    Calculate pond/tank dimensions for a range of storage depths.

    For a given total storage volume, computes the required plan area,
    equivalent square dimensions, and circular pond diameter for depths
    from 0.5 m to 2.5 m.

    Parameters
    ----------
    storage_volume_m3 : float
        Total required storage volume in cubic metres.

    Returns
    -------
    pd.DataFrame
        Columns: Depth (m), Area (m²), Square Side (m), Diameter (m)
    """
    depths = [0.5, 1.0, 1.5, 2.0, 2.5]
    rows = []
    for d in depths:
        area = storage_volume_m3 / d if d > 0 else 0
        side = np.sqrt(area) if area > 0 else 0
        # Circular pond: Area = π(D/2)² → D = 2√(Area/π)
        diameter = 2.0 * np.sqrt(area / np.pi) if area > 0 else 0
        rows.append({
            "Depth (m)": d,
            "Area (m²)": round(area, 1),
            "Square Side (m)": round(side, 1),
            "Diameter (m)": round(diameter, 1),
        })
    return pd.DataFrame(rows)


def generate_summary_text(
    site_area_ha: float,
    impermeability_pct: float,
    greenfield_rate_lsha: float,
    m5_60: float,
    ratio_r: float,
    climate_change_pct: float,
    storage_results: dict,
    urban_creep_pct: float = 10.0,
    runoff_coefficient: float = 0.95,
    interception_applied: bool = False,
    interception_depth_mm: float = 5.0,
    dist_on_plot: float = 5.0,
    dist_streets: float = 25.0,
    dist_regional: float = 70.0,
    vol_on_plot: float = 0.0,
    vol_streets: float = 0.0,
    vol_regional: float = 0.0,
) -> str:
    """
    Generate a brief text summary suitable for inclusion in reports.

    Parameters
    ----------
    site_area_ha : float
        Site area in hectares.
    impermeability_pct : float
        Percentage impermeable (after urban creep adjustment).
    greenfield_rate_lsha : float
        Allowable discharge rate (l/s/ha).
    m5_60 : float
        M5-60 rainfall depth (mm).
    ratio_r : float
        FSR ratio r.
    climate_change_pct : float
        Climate change allowance as a percentage (e.g. 30).
    storage_results : dict
        Output from calculate_storage_volume().
    urban_creep_pct : float
        Urban creep factor applied (%).
    runoff_coefficient : float
        Volumetric runoff coefficient Cv.
    interception_applied : bool
        Whether interception storage was deducted.
    interception_depth_mm : float
        Interception storage depth (mm).
    dist_on_plot : float
        On-plot storage allocation (%).
    dist_streets : float
        Street based storage allocation (%).
    dist_regional : float
        Regional / site storage allocation (%).
    vol_on_plot : float
        On-plot storage volume (m³).
    vol_streets : float
        Street based storage volume (m³).
    vol_regional : float
        Regional / site storage volume (m³).

    Returns
    -------
    str
        Multi-line summary text.
    """
    worst_rp = storage_results["worst_case"]
    max_vol = storage_results["max_storage_m3"]
    crit_dur = storage_results["max_critical_duration"]
    vol_per_ha = storage_results["max_storage_per_ha"]

    lines = [
        "PRELIMINARY SuDS STORAGE ESTIMATE",
        "=" * 40,
        "",
        "Site Parameters:",
        f"  Site area:              {site_area_ha} ha",
        f"  Impermeable area:       {impermeability_pct}% (incl. urban creep)",
        f"  Urban creep allowance:  +{urban_creep_pct}%",
        f"  Runoff coefficient:     {runoff_coefficient}",
        f"  Allowable discharge:    {greenfield_rate_lsha} l/s/ha",
        f"  Interception storage:   {'Yes (' + str(interception_depth_mm) + ' mm)' if interception_applied else 'Not applied'}",
        "",
        "Rainfall Parameters:",
        f"  M5-60:                  {m5_60} mm",
        f"  Ratio r:                {ratio_r}",
        f"  Climate change:         +{climate_change_pct}%",
        "",
        "Results (worst-case return period: {})".format(worst_rp),
        f"  Total attenuation:      {max_vol} m\u00b3",
        f"  Storage per hectare:    {vol_per_ha} m\u00b3/ha",
        f"  Critical duration:      {crit_dur} minutes",
        "",
        "Storage Distribution:",
        f"  On-plot:                {vol_on_plot} m\u00b3 ({dist_on_plot}%)",
        f"  Street based:           {vol_streets} m\u00b3 ({dist_streets}%)",
        f"  Main:                   {vol_regional} m\u00b3 ({dist_regional}%)",
        "",
        "Note: This is a preliminary estimate for feasibility purposes.",
        "Detailed design requires FEH Web Service site-specific data.",
        "",
        "Reference: Environment Agency (2013). Rainfall runoff management",
        "for developments. Report SC030219.",
    ]
    return "\n".join(lines)
