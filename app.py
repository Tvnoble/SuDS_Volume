"""
SuDS Storage Estimation Tool

Streamlit web application for preliminary Sustainable Drainage Systems (SuDS)
storage estimation based on Environment Agency Report SC030219
"Rainfall Runoff Management for Developments" (2013).

Uses FSR/FEH rainfall methodology with FSSR growth curves.
Branded for Create Streets.
"""

import streamlit as st
import pandas as pd
import base64
from pathlib import Path

from calculations import (
    REGIONAL_DEFAULTS,
    DURATIONS_MINUTES,
    RETURN_PERIODS,
    generate_rainfall_grid,
    calculate_storage_volume,
    calculate_storage_dimensions,
    generate_summary_text,
)

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="SuDS Storage Estimation Tool",
    page_icon="\U0001F4A7",
    layout="wide",
)

# ---------------------------------------------------------------------------
# CS Branding — #C00000 red, Corbel font, white sidebar text
# ---------------------------------------------------------------------------
CS_RED = "#C00000"

# Load logo as base64 for embedding in CSS/HTML
LOGO_PATH = Path(__file__).parent / "CS logo white.png"
logo_b64 = ""
if LOGO_PATH.exists():
    logo_b64 = base64.b64encode(LOGO_PATH.read_bytes()).decode()

st.markdown(
    f"""
    <style>
    /* ---------- Import Corbel-like web font (Nunito Sans is metrically close) ---------- */
    @import url('https://fonts.googleapis.com/css2?family=Nunito+Sans:wght@400;600;700&display=swap');

    /* ---------- Global font ---------- */
    html, body, [class*="css"] {{
        font-family: 'Corbel', 'Nunito Sans', Calibri, sans-serif;
    }}

    /* ==========================================================================
       SIDEBAR — CS red background, white text
       ==========================================================================
       Strategy: set white on the sidebar container itself, then use targeted
       selectors for widgets. NEVER use a blanket * selector — it bleeds
       into dropdown popovers that are DOM-children of the sidebar.
       ========================================================================== */
    section[data-testid="stSidebar"] {{
        background-color: {CS_RED};
        color: #FFFFFF !important;
    }}
    section[data-testid="stSidebar"] > div {{
        color: #FFFFFF !important;
    }}
    /* Headings & body text */
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] h4,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] small {{
        color: #FFFFFF !important;
    }}
    /* Widget labels */
    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] label,
    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] span {{
        color: #FFFFFF !important;
    }}
    /* Markdown & caption blocks */
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] span,
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] strong,
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] em,
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] span,
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{
        color: #FFFFFF !important;
    }}
    /* Radio & checkbox labels */
    section[data-testid="stSidebar"] .stRadio label,
    section[data-testid="stSidebar"] .stRadio label p,
    section[data-testid="stSidebar"] .stRadio label span,
    section[data-testid="stSidebar"] .stCheckbox label,
    section[data-testid="stSidebar"] .stCheckbox label span {{
        color: #FFFFFF !important;
    }}

    /* --- Text inputs / number inputs --- */
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] textarea {{
        background-color: rgba(0,0,0,0.20) !important;
        color: #FFFFFF !important;
        border-color: rgba(255,255,255,0.3) !important;
    }}

    /* --- Selectbox closed state --- */
    section[data-testid="stSidebar"] [data-baseweb="select"] > div {{
        background-color: rgba(0,0,0,0.20) !important;
        border-color: rgba(255,255,255,0.3) !important;
    }}
    /* Selected value text — white */
    section[data-testid="stSidebar"] [data-baseweb="select"] [data-testid="stMarkdownContainer"] p,
    section[data-testid="stSidebar"] [data-baseweb="select"] span[class] {{
        color: #FFFFFF !important;
    }}
    /* Arrow icon — white */
    section[data-testid="stSidebar"] [data-baseweb="select"] svg {{
        fill: #FFFFFF !important;
    }}

    /* --- Dropdown popover (OPEN state) — black text, white background ---
       These popovers are appended to the DOM inside the sidebar section
       but must render with normal colours. Use high-specificity selectors. */
    section[data-testid="stSidebar"] [data-baseweb="popover"],
    section[data-testid="stSidebar"] [data-baseweb="popover"] li,
    section[data-testid="stSidebar"] [data-baseweb="popover"] ul,
    section[data-testid="stSidebar"] [data-baseweb="popover"] div,
    section[data-testid="stSidebar"] [data-baseweb="popover"] span,
    section[data-testid="stSidebar"] [data-baseweb="popover"] p,
    section[data-testid="stSidebar"] [role="listbox"],
    section[data-testid="stSidebar"] [role="listbox"] li,
    section[data-testid="stSidebar"] [role="listbox"] div,
    section[data-testid="stSidebar"] [role="listbox"] span,
    section[data-testid="stSidebar"] [role="listbox"] p,
    section[data-testid="stSidebar"] [role="option"],
    section[data-testid="stSidebar"] [role="option"] span,
    section[data-testid="stSidebar"] [role="option"] p,
    section[data-testid="stSidebar"] [role="option"] div {{
        color: #000000 !important;
        background-color: #FFFFFF !important;
    }}
    section[data-testid="stSidebar"] [data-baseweb="popover"] svg,
    section[data-testid="stSidebar"] [role="listbox"] svg,
    section[data-testid="stSidebar"] [role="option"] svg {{
        fill: #000000 !important;
    }}
    /* Hover state on dropdown options */
    section[data-testid="stSidebar"] [role="option"]:hover,
    section[data-testid="stSidebar"] [role="option"]:hover span,
    section[data-testid="stSidebar"] [role="option"]:hover p,
    section[data-testid="stSidebar"] [role="option"]:hover div,
    section[data-testid="stSidebar"] [role="option"][aria-selected="true"],
    section[data-testid="stSidebar"] [role="option"][aria-selected="true"] span {{
        background-color: #F0F0F0 !important;
        color: #000000 !important;
    }}
    /* Also catch popovers rendered at body level (outside sidebar DOM) */
    body > [data-baseweb="popover"],
    body > [data-baseweb="popover"] *,
    [data-baseweb="layer"] [data-baseweb="popover"],
    [data-baseweb="layer"] [data-baseweb="popover"] * {{
        color: #000000 !important;
    }}
    body > [data-baseweb="popover"] svg,
    [data-baseweb="layer"] [data-baseweb="popover"] svg {{
        fill: #000000 !important;
    }}

    /* --- Slider labels --- */
    section[data-testid="stSidebar"] .stSlider [data-testid="stThumbValue"],
    section[data-testid="stSidebar"] .stSlider [data-testid="stTickBarMin"],
    section[data-testid="stSidebar"] .stSlider [data-testid="stTickBarMax"] {{
        color: #FFFFFF !important;
    }}
    /* --- Info / warning boxes --- */
    section[data-testid="stSidebar"] [data-testid="stAlert"] {{
        background-color: rgba(255,255,255,0.15) !important;
        border-color: rgba(255,255,255,0.3) !important;
    }}
    section[data-testid="stSidebar"] .stAlert {{
        background-color: rgba(255,255,255,0.15) !important;
    }}
    /* --- Number input +/- buttons --- */
    section[data-testid="stSidebar"] [data-testid="stNumberInput"] button {{
        color: #FFFFFF !important;
        border-color: rgba(255,255,255,0.3) !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stNumberInput"] button svg {{
        fill: #FFFFFF !important;
        stroke: #FFFFFF !important;
    }}
    /* --- Checkbox tick --- */
    section[data-testid="stSidebar"] .stCheckbox svg {{
        fill: #FFFFFF !important;
        stroke: #FFFFFF !important;
    }}
    /* --- Help tooltip icon --- */
    section[data-testid="stSidebar"] [data-testid="stTooltipIcon"] svg {{
        fill: rgba(255,255,255,0.6) !important;
    }}

    /* ==========================================================================
       MAIN PANEL
       ========================================================================== */
    .main h1, .main h2, .main h3 {{
        color: {CS_RED} !important;
    }}
    [data-testid="stMetricLabel"] {{
        color: {CS_RED} !important;
    }}

    /* ---------- Logo in sidebar ---------- */
    section[data-testid="stSidebar"]::before {{
        content: "";
        display: block;
        background-image: url("data:image/png;base64,{logo_b64}");
        background-size: contain;
        background-repeat: no-repeat;
        background-position: center;
        height: 100px;
        margin: 1rem 1.5rem 0.5rem 1.5rem;
    }}

    /* ---------- Download buttons ---------- */
    .stDownloadButton > button {{
        background-color: {CS_RED} !important;
        color: #FFFFFF !important;
        border: none !important;
    }}
    .stDownloadButton > button:hover {{
        background-color: #000000 !important;
        color: #FFFFFF !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("SuDS Storage Estimation Tool")
st.markdown(
    "Preliminary attenuation storage sizing based on **EA Report SC030219** "
    "*(Rainfall Runoff Management for Developments, 2013)*."
)

# ---------------------------------------------------------------------------
# Sidebar — Inputs
# ---------------------------------------------------------------------------
st.sidebar.header("Input Parameters")

# --- 1. Rainfall parameters ---
st.sidebar.subheader("1. Rainfall Parameters")
input_method = st.sidebar.radio(
    "Input method",
    ["Select region", "Manual entry"],
    help="Choose a region for approximate defaults, or enter site-specific values.",
)

if input_method == "Select region":
    region = st.sidebar.selectbox("Region", list(REGIONAL_DEFAULTS.keys()))
    m5_60 = REGIONAL_DEFAULTS[region]["m5_60"]
    ratio_r = REGIONAL_DEFAULTS[region]["ratio_r"]
    st.sidebar.info(f"M5-60 = **{m5_60} mm** | r = **{ratio_r}**")
else:
    m5_60 = st.sidebar.number_input(
        "M5-60 rainfall depth (mm)",
        min_value=5.0,
        max_value=40.0,
        value=20.0,
        step=0.5,
        help="5-year return period, 60-minute duration rainfall depth. Obtain from FEH Web Service.",
    )
    ratio_r = st.sidebar.number_input(
        "Ratio r",
        min_value=0.20,
        max_value=0.40,
        value=0.30,
        step=0.01,
        format="%.2f",
        help="FSR ratio r = M5-60 / M5-1440. Typically 0.2 (east) to 0.4 (upland west).",
    )

# --- 2. Site parameters ---
st.sidebar.subheader("2. Site Parameters")
site_area_ha = st.sidebar.number_input(
    "Site area (hectares)",
    min_value=0.01,
    max_value=500.0,
    value=2.0,
    step=0.1,
)
impermeability_pct_input = st.sidebar.slider(
    "Impermeable area (%)",
    min_value=0,
    max_value=100,
    value=60,
    step=5,
    help="Percentage of the site that is impermeable (before urban creep adjustment).",
)
greenfield_rate = st.sidebar.number_input(
    "Allowable discharge rate (l/s/ha)",
    min_value=1.0,
    max_value=10.0,
    value=3.0,
    step=0.5,
    help="Greenfield or agreed allowable discharge rate. Typically 1-5 l/s/ha.",
)

# --- 3. Design options ---
st.sidebar.subheader("3. Design Options")
climate_change_pct = st.sidebar.number_input(
    "Climate change allowance (%)",
    min_value=0,
    max_value=100,
    value=30,
    step=5,
    help="Default +30% per EA guidance. Upper-end allowance is +40%.",
)
climate_change_factor = 1.0 + climate_change_pct / 100.0

urban_creep_pct = st.sidebar.number_input(
    "Urban creep factor (%)",
    min_value=0,
    max_value=30,
    value=10,
    step=1,
    help=(
        "Additional impermeable area allowance for future urban creep "
        "(e.g. patios, extensions, driveways). Default 10% per EA/Defra guidance."
    ),
)

# Apply urban creep: add the creep percentage points to the base impermeability,
# capped at 100%.
impermeability_pct = min(100.0, impermeability_pct_input + urban_creep_pct)
if urban_creep_pct > 0:
    st.sidebar.caption(
        f"Effective impermeable area: **{impermeability_pct:.0f}%** "
        f"({impermeability_pct_input}% + {urban_creep_pct}% urban creep)"
    )

apply_interception = st.sidebar.checkbox(
    "Account for interception storage",
    value=False,
    help=(
        "Deduct an interception storage depth from rainfall before calculating "
        "inflow. Represents initial losses to green roofs, permeable paving, "
        "rain gardens, etc. Typically 5 mm per CIRIA SuDS Manual."
    ),
)
interception_depth_mm = 0.0
if apply_interception:
    interception_depth_mm = st.sidebar.number_input(
        "Interception depth (mm)",
        min_value=1.0,
        max_value=15.0,
        value=5.0,
        step=0.5,
        help="Depth of rainfall captured before runoff begins. Typically 5 mm.",
    )

st.sidebar.markdown("**Return periods to analyse:**")
rp_selections = {}
default_on = {1, 2, 5, 10, 30, 100}
for rp in RETURN_PERIODS:
    rp_selections[rp] = st.sidebar.checkbox(
        f"{rp}-year",
        value=(rp in default_on),
        key=f"rp_{rp}",
    )
selected_rps = [rp for rp, selected in rp_selections.items() if selected]

if not selected_rps:
    st.warning("Select at least one return period.")
    st.stop()

# --- 4. Storage distribution ---
st.sidebar.subheader("4. Storage Distribution")
st.sidebar.markdown(
    "Specify how total attenuation storage is split between on-plot, "
    "street-level, and regional (site-wide) storage."
)

dist_on_plot = st.sidebar.number_input(
    "On-plot storage (%)",
    min_value=0,
    max_value=100,
    value=5,
    step=5,
    key="dist_plot",
    help="Storage within individual plots (e.g. rain gardens, soakaways, water butts).",
)
dist_streets = st.sidebar.number_input(
    "Street-level storage (%)",
    min_value=0,
    max_value=100,
    value=25,
    step=5,
    key="dist_streets",
    help="Storage within streetscape (e.g. swales, tree pits, permeable paving, bioretention).",
)

# Regional / site storage is the remainder
dist_regional = 100 - dist_on_plot - dist_streets

if dist_regional < 0:
    st.sidebar.warning(
        f"On-plot + streets = **{dist_on_plot + dist_streets}%** — exceeds 100%. "
        "Reduce one or both values."
    )
    dist_regional = 0
else:
    st.sidebar.caption(
        f"Regional / site storage: **{dist_regional}%** (remainder)"
    )

# ---------------------------------------------------------------------------
# Calculations
# ---------------------------------------------------------------------------
rainfall_df = generate_rainfall_grid(
    m5_60=m5_60,
    ratio_r=ratio_r,
    climate_change_factor=climate_change_factor,
    return_periods=selected_rps,
)

storage = calculate_storage_volume(
    site_area_ha=site_area_ha,
    impermeability_pct=impermeability_pct,
    greenfield_rate_lsha=greenfield_rate,
    rainfall_depths_df=rainfall_df,
    interception_storage_mm=interception_depth_mm,
)

# Compute distribution volumes
total_vol = storage["max_storage_m3"]
vol_on_plot = round(total_vol * dist_on_plot / 100.0, 1)
vol_streets = round(total_vol * dist_streets / 100.0, 1)
vol_regional = round(total_vol * max(0, dist_regional) / 100.0, 1)

# ---------------------------------------------------------------------------
# Main panel — Outputs
# ---------------------------------------------------------------------------

# --- 1. Attenuation storage volume (primary output) ---
st.header("1. Attenuation Storage Volume")

col1, col2, col3 = st.columns(3)
col1.metric("Total Storage Required", f"{storage['max_storage_m3']} m\u00b3")
col2.metric("Storage per Hectare", f"{storage['max_storage_per_ha']} m\u00b3/ha")
col3.metric("Critical Storm Duration", f"{storage['max_critical_duration']} min")

st.caption(f"Worst-case return period: **{storage['worst_case']}**")

# Per-return-period breakdown
st.subheader("Storage by Return Period")
rp_summary_rows = []
for rp_label, vals in storage["storage_results"].items():
    rp_summary_rows.append({
        "Return Period": rp_label,
        "Storage (m\u00b3)": vals["storage_m3"],
        "Critical Duration (min)": vals["critical_duration_min"],
        "Storage/ha (m\u00b3/ha)": vals["storage_per_ha"],
    })
rp_summary_df = pd.DataFrame(rp_summary_rows)
st.dataframe(rp_summary_df, use_container_width=True, hide_index=True)

# Detailed storage table (expandable)
with st.expander("Detailed storage volumes by duration and return period"):
    detail_display = storage["detailed"].copy()
    detail_display.index = [f"{d} min" for d in detail_display.index]
    st.dataframe(detail_display, use_container_width=True)

# --- 2. Storage distribution breakdown ---
st.header("2. Storage Distribution")

if dist_on_plot + dist_streets > 100:
    st.warning(
        f"On-plot + street-level allocation = {dist_on_plot + dist_streets}% "
        "(exceeds 100%). Adjust percentages in the sidebar."
    )
else:
    dist_rows = []
    if dist_on_plot > 0:
        dist_rows.append({
            "Component": "On-plot storage",
            "Allocation (%)": dist_on_plot,
            "Volume (m\u00b3)": vol_on_plot,
        })
    if dist_streets > 0:
        dist_rows.append({
            "Component": "Street-level storage",
            "Allocation (%)": dist_streets,
            "Volume (m\u00b3)": vol_streets,
        })
    if dist_regional > 0:
        dist_rows.append({
            "Component": "Regional / site storage",
            "Allocation (%)": dist_regional,
            "Volume (m\u00b3)": vol_regional,
        })
    dist_df = pd.DataFrame(dist_rows)
    st.dataframe(dist_df, use_container_width=True, hide_index=True)
    st.caption(
        f"Total attenuation volume: **{total_vol} m\u00b3** "
        f"({storage['worst_case']} return period)."
    )

# --- 3. Regional storage dimensions ---
st.header("3. Regional Storage Dimensions")
st.markdown(
    f"Indicative pond/tank footprint for the **regional / site storage** component: "
    f"**{vol_regional} m\u00b3** ({dist_regional}% of {total_vol} m\u00b3)."
)

if vol_regional > 0:
    dims_df = calculate_storage_dimensions(vol_regional)
    st.dataframe(
        dims_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Depth (m)": st.column_config.NumberColumn(format="%.1f"),
            "Area (m\u00b2)": st.column_config.NumberColumn(format="%.1f"),
            "Square Side (m)": st.column_config.NumberColumn(format="%.1f"),
            "Diameter (m)": st.column_config.NumberColumn(format="%.1f"),
        },
    )
else:
    st.info("No regional storage allocated. Adjust distribution in the sidebar.")

# --- 4. Design rainfall depths (collapsed by default) ---
with st.expander("4. Design Rainfall Depths"):
    st.markdown(
        f"Rainfall depths (mm) including **+{climate_change_pct}%** climate change "
        f"allowance. Based on M5-60 = {m5_60} mm, r = {ratio_r}."
    )
    if apply_interception:
        st.info(
            f"Interception storage of **{interception_depth_mm} mm** is deducted from "
            "these depths before calculating inflow volumes."
        )

    # Format the dataframe for display
    display_rainfall = rainfall_df.copy()
    display_rainfall.index = [f"{d} min" for d in display_rainfall.index]
    st.dataframe(display_rainfall, use_container_width=True)

    # CSV download
    csv_rainfall = rainfall_df.to_csv()
    st.download_button(
        label="Download rainfall grid (CSV)",
        data=csv_rainfall,
        file_name="rainfall_depths.csv",
        mime="text/csv",
    )

# --- 5. Report summary ---
st.header("5. Report Summary")
summary_text = generate_summary_text(
    site_area_ha=site_area_ha,
    impermeability_pct=impermeability_pct,
    greenfield_rate_lsha=greenfield_rate,
    m5_60=m5_60,
    ratio_r=ratio_r,
    climate_change_pct=climate_change_pct,
    storage_results=storage,
    urban_creep_pct=urban_creep_pct,
    interception_applied=apply_interception,
    interception_depth_mm=interception_depth_mm,
    dist_on_plot=dist_on_plot,
    dist_streets=dist_streets,
    dist_regional=dist_regional,
    vol_on_plot=vol_on_plot,
    vol_streets=vol_streets,
    vol_regional=vol_regional,
)
st.code(summary_text, language=None)

st.download_button(
    label="Download summary (TXT)",
    data=summary_text,
    file_name="suds_storage_summary.txt",
    mime="text/plain",
)

# --- Methodology notes ---
with st.expander("Methodology Notes"):
    st.markdown("""
**Rainfall Depth Calculation**

Design rainfall depths are derived using the FSR/FEH depth-duration-frequency
(DDF) model:

1. **Base parameter**: M5-60 (5-year, 60-minute rainfall depth in mm)
2. **Duration scaling**: FSR duration ratios convert M5-60 to other durations
   using the ratio parameter *r* (= M5-60 / M5-1440)
3. **Return period scaling**: FSSR 16 growth curves convert M5-D to MT-D
4. **Climate change**: A percentage uplift is applied (default +30% per EA guidance)

**Urban Creep**

Urban creep accounts for the gradual increase in impermeable area over the
lifetime of a development (e.g. patios, extensions, paving over front gardens).
The default +10% is per EA/Defra guidance. The creep factor is added to the
base impermeable percentage before calculating inflow volumes.

**Interception Storage**

When enabled, an interception depth (typically 5 mm) is deducted from each
design rainfall depth before computing inflow. This represents initial losses
to SuDS source-control features such as green roofs, rain gardens, and
permeable paving that capture and retain a small depth of rainfall.

**Storage Distribution**

Total attenuation volume is distributed across three tiers:

- **On-plot** (default 5%): storage within individual plots — rain gardens,
  soakaways, water butts, green roofs.
- **Street-level** (default 25%): storage within the streetscape — swales,
  tree pits, permeable paving, bioretention areas.
- **Regional / site** (remainder): centralised storage — attenuation ponds,
  tanks, basins, wetlands. Dimensions are provided for this component.

**Storage Calculation**

The attenuation storage volume is estimated using a simplified reservoir
routing approach:

- **Inflow volume** = impermeable area (m\u00b2) \u00d7 (rainfall depth \u2212 interception) (m)
- **Outflow volume** = allowable discharge rate (m\u00b3/s) \u00d7 storm duration (s)
- **Required storage** = inflow \u2212 outflow (where positive)
- The **critical duration** is the storm length producing maximum storage

This method assumes a rectangular hyetograph (uniform rainfall intensity)
and constant outflow rate, which is conservative for preliminary sizing.

**Limitations**

- Regional M5-60 values are approximate. Use FEH Web Service for detailed design.
- The method does not account for time-varying rainfall profiles or
  non-linear routing effects.
- Antecedent conditions, soil type, and local topography are not modelled.
- Storage volumes are for attenuation only; water quality treatment volumes
  may be additional.
""")

# --- Disclaimer and citation ---
st.divider()
st.caption(
    "**Disclaimer:** For preliminary feasibility only. "
    "Detailed design requires FEH Web Service site-specific data. "
    "Based on EA Report SC030219 (2013)."
)
st.caption(
    "**Citation:** Environment Agency (2013). *Rainfall runoff management for "
    "developments.* Report SC030219."
)
