# SuDS Storage Estimation Tool

A Streamlit web application for preliminary Sustainable Drainage Systems (SuDS) attenuation storage sizing, based on Environment Agency Report SC030219 *"Rainfall Runoff Management for Developments"* (2013).

## Overview

This tool implements the FSR/FEH rainfall methodology to estimate design rainfall depths and calculate the attenuation storage volume required for development sites. It is intended for **preliminary feasibility assessment only** — detailed design requires site-specific FEH Web Service data.

## Setup

### Requirements

- Python 3.9 or later
- Dependencies listed in `requirements.txt`

### Installation

```bash
pip install -r requirements.txt
```

### Running the Application

```bash
streamlit run app.py
```

The application will open in your default browser at `http://localhost:8501`.

## File Structure

| File | Description |
|---|---|
| `app.py` | Streamlit user interface |
| `calculations.py` | Core calculation functions and methodology |
| `requirements.txt` | Python dependencies |
| `README.md` | This file |

## Methodology

### Rainfall Depth Calculation

Design rainfall depths are derived using the FSR/FEH depth-duration-frequency (DDF) model:

1. **Base parameter**: M5-60 — the 5-year return period, 60-minute duration rainfall depth (mm).
2. **Duration scaling**: FSR duration ratios convert M5-60 to M5-D for other durations, using the ratio parameter `r` (defined as M5-60 / M5-1440).
3. **Return period scaling**: FSSR 16 growth curves convert M5-D to MT-D for the chosen return periods.
4. **Climate change**: A percentage uplift is applied (default +30% per current EA guidance).

### Storage Calculation

The attenuation storage volume is estimated using a simplified reservoir routing approach:

- **Inflow volume** = impermeable area (m²) × rainfall depth (m)
- **Outflow volume** = greenfield discharge rate (m³/s) × storm duration (s)
- **Required storage** = inflow − outflow (where positive)
- The **critical duration** is the storm length producing maximum required storage.

The method assumes a rectangular hyetograph (uniform rainfall intensity over the storm duration) and a constant outflow rate, which is conservative for preliminary sizing.

## Example Calculation

**Inputs:**
- Site area: 2 hectares
- Impermeable area: 60%
- Region: London / Thames Valley (M5-60 = 20 mm, r = 0.30)
- Greenfield runoff rate: 2 l/s/ha
- Climate change allowance: +30%

**Selected results:**

| Return Period | Storage (m³) | Critical Duration (min) | Storage/ha (m³/ha) |
|---|---|---|---|
| 1yr | 319 | 540 | 159 |
| 5yr | 716 | 900 | 358 |
| 30yr | 1,277 | 1440 | 639 |
| 100yr | 1,674 | 1800 | 837 |

The 100-year storage requirement of approximately 1,674 m³ is typical for a 2 ha site at 60% impermeability in the London region. Storage volumes scale significantly with return period, site impermeability, and greenfield discharge rate.

> **Note:** The magnitude of storage depends strongly on the design return period. A 1-year event requires roughly 320 m³ while the 100-year event requires roughly 1,670 m³ for the same site. The appropriate design standard should be agreed with the Lead Local Flood Authority (LLFA).

## Regional Defaults

The tool provides approximate regional M5-60 values for preliminary use:

| Region | M5-60 (mm) | Ratio r |
|---|---|---|
| London / Thames Valley | 20.0 | 0.30 |
| Manchester / North West | 17.0 | 0.35 |
| Birmingham / Midlands | 18.0 | 0.30 |
| Scotland | 15.0 | 0.40 |
| Wales | 19.0 | 0.35 |
| South West | 18.0 | 0.30 |
| East Anglia | 16.0 | 0.25 |
| Yorkshire | 17.0 | 0.35 |

These are representative values. Site-specific M5-60 and r values should be obtained from the FEH Web Service for detailed design work.

## Limitations

- Regional M5-60 values are approximate national averages, not site-specific.
- The method does not account for time-varying rainfall profiles (uses rectangular hyetograph).
- Non-linear routing effects, antecedent soil moisture conditions, and local topography are not modelled.
- Storage volumes are for attenuation only; water quality treatment volumes may be additional.
- FSSR 16 growth factors are national averages; regional variation exists.

## Reference

Environment Agency (2013). *Rainfall runoff management for developments.* Report SC030219.
