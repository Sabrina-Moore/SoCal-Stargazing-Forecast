# SoCal Stargazing Forecast

An automated, zero-cost cloud data engineering pipeline that tracks and scores weekly stargazing conditions across Southern California, comparing urban viewing spots against dark-sky destinations using a Medallion Architecture structure in Databricks.

![SoCal Stargazing Forecast Dashboard](dashboard.png)
---

## Overview

As an amateur astronomer and a member of LAAS (The Los Angeles Astronomical Society), determining good stargazing conditions in Southern California means 
checking several different weather and cloud-cover websites, while cross-referencing current moon phase (new moons being the best viewing situation). 

**SoCal Stargazing Forecast** automates a workflow from data ingestion to visualization at **$0 infrastructure cost**:

1. **Automated Ingestion:** Weekly GitHub Actions pull 7-day weather forecasts and lunar illumination data into the repository as raw JSON.
2. **Medallion ETL (Databricks):** A Serverless PySpark notebook transforms the raw files into clean, analytics-ready Delta Lake tables (`Bronze → Silver → Gold`).
3. **Interactive Dashboard:** A Databricks AI/BI dashboard (`SoCal Stargazing Forecast`) features a daily score heatmap, a Bortle Class histogram, and a ranked point map of viewing locations across Southern California.

---

## Background

**Bortle Class**: The **Bortle Dark-Sky Scale** is a 9-level numeric scale measuring night-sky brightness and light pollution at a given location:

* **Classes 1–2 (Truly Dark / Typical Dark):** Remote desert and backcountry sites (e.g., Death Valley, Joshua Tree) where the Milky Way is visible and faint deep-sky objects are viewable by telescope.
* **Classes 3–5 (Rural to Suburban):** Mountain and foothill locations (e.g., Mount Pinos, Topanga) with moderate skyglow along the horizon.
* **Classes 6–7 (Bright Suburban / Suburban-Urban Transition):** Heavily populated suburban areas where the entire sky has a grayish-white glow, the Milky Way is invisible and viewing is largely limited to brighter deep-sky objects, star clusters, planets, and the Moon.
* **Classes 8–9 (City / Inner-City):** Urban viewing spots (e.g., Griffith Park, Garvey Ranch) where heavy light washes out faint stars, limiting observing primarily to bright planets, the Moon, and major constellations.

---

## Architecture & Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Ingestion** | Python (`requests`), GitHub Actions | Scheduled weekly fetch of Open-Meteo weather & moon phase JSONs |
| **Bronze** | GitHub (`data/raw/weather/`, `data/raw/moon/`) | Raw, immutable JSON payloads plus static reference files (`locations.json`, `meteorShowers.json`) |
| **Silver** | Databricks Serverless, PySpark, Delta Lake | Flattened weather arrays (`silver_weather`), location metadata (`silver_locations`), moon phases (`silver_moon`), and meteor calendars (`silver_meteors`) |
| **Gold** | Databricks Serverless, PySpark, Delta Lake | Aggregated nightly scoring table (`gold_stargazing_scores`) with `name`, `bortle_class`, `is_dark_moon`, and rolled-up meteor shower peaks |
| **Orchestration** | Databricks Lakeflow Jobs / Workflows | Automated weekly job chaining the Medallion refresh notebook with the dashboard refresh |
| **Visualization** | Databricks AI/BI Dashboards (SQL) | Interactive heatmap, site rankings, point map, and rating filters |

### Data Sources

* **Open-Meteo Weather API:** Free, no-key REST API providing 7-day hourly forecasts for cloud cover, wind speed, and visibility across exact latitude/longitude coordinates.
* **PyEphem Library:** Pulls lunar illumination percentages to determine dark-moon viewing windows.

---

## Data

The pipeline combines two types of data stored in the repository:

* **Dynamic Weekly Snapshots (`data/raw/`):**
  * **Weather (`weather/`):** Hourly cloud cover (`cloud_cover_pct`), wind speed (`wind_speed_kmh`), and visibility (`visibility_m`) per site.
  * **Moon (`moon/`):** Daily lunar illumination percentages across the 7-day forecast window.
* **Static Reference Files:**
  * **`locations.json`:** Viewing site IDs, display names, coordinates (`lat`, `lon`), and Bortle Class rankings of different parks and observatories across Southern California within driving distance of Los Angeles. 
  * **`meteorShowers.json`:** Annual meteor shower calendar and peak date ranges for 2026-2027.



## Repository Structure

```text
Stargazing-Tracker/
├── .github/
│   └── workflows/
│       └── weekly_ingest.yml       # Scheduled GitHub Actions ingestion workflow
├── data/
│   └── raw/
│       ├── weather/                # Bronze Open-Meteo JSON
│       └── moon/                   # Bronze moon phase/illumination JSON
├── locations.json                  # SoCal site coordinates & Bortle classes
├── meteorShowers.json              # Annual meteor shower calendar & peak dates
├── README.md
└── .gitignore
```

---

## Data Ingestion

The pipeline runs end-to-end on a weekly schedule with zero manual intervention:

**GitHub Actions** (`weekly_ingest.yml`) runs a Python script that fetches 7-day weather and moon JSON payloads and commits them to `data/raw/` on `main`.
**Databricks Lakeflow Job** (`weekly_stargazing_pipeline`) triggers after ingestion completes on Serverless compute:
- Task 1 (`refresh_stargazing_medallion`): Parses raw JSON into Silver Delta tables and overwrites `workspace.default.gold_stargazing_scores` with schema evolution enabled.
- Task 2 (`refresh_stargazing_dashboard`): Executes immediately after Task 1 succeeds to refresh the published SoCal Stargazing Forecast dashboard.

---

## Calculations

### Flattening and Joining Data

When the raw data is fetched from GitHub to Databricks, I then need to transform the data (which are nested JSON payloads) into a single clean table:

* **Flattening:** Nested hourly arrays from Open-Meteo are unpacked into flat rows in `silver_weather` and rolled up into nightly averages per `site_id`.
* **Safe Meteor Joins:** Because multiple meteor showers can peak on the same date, shower names are grouped into a single combined field *before* joining—preventing duplicate rows from inflating nightly counts or scores.
* **Location Enrichment:** Site metadata (`name`, `bortle_class`, `lat`, `lon`) from `silver_locations` is joined on `site_id` so the Gold layer and dashboard visuals are immediately human-readable.


### Scoring Methodology

Rather than simply adding factors together, I built a cloud-cover formula that multiplies each site's Bortle-based `sky_quality` score (1–9, inverted so darker skies score higher) by its clear-sky percentage (`1 - cloud_cover_pct / 100`). This prevents cloudy dark-sky parks from outranking clear urban observatories. This base score then has weighted factors for moon illumination and meteor shower peaks.

* **Bortle Class (`sky_quality`):** Ensures clear dark-sky sites (Bortle 1–3) always outrank urban locations (Bortle 7–9).
* **Cloud Cover Formula:** Drops the score sharply when overcast, allowing clear urban backups to outrank clouded-out state and national parks.
* **Moon Illumination:** Applied on a continuous sliding scale (with an `is_dark_moon` flag for quick filtering).
* **Meteor Shower Peaks:** Joined via a daily pre-join aggregate so overlapping showers never duplicate rows.
* **Wind Speed:** Tracked in `gold_stargazing_scores` for physical comfort and tripod-stability context.

---

## Dashboard

The **SoCal Stargazing Forecast** dashboard is powered by custom SQL datasets in Databricks AI/BI Dashboards and updates automatically after each weekly job run:
- **Daily Score Heatmap**: Grid that compares the site by its night conditions across the 7-day forecast.
- **Bortle Class Histogram**: Compares light-pollution rankings across urban and dark-sky locations.
- **Ranked Point Map**: Plots viewing sites geographically across Southern California using lat/lon, visually distinguishing each location's rank and rating.

---

## Optional Improvements

- [ ] Cloud Object Storage (AWS S3): Migrate raw Bronze JSON snapshots from GitHub to an Amazon S3 bucket for scalable cloud storage and cleaner repository history.

- [ ] More and clearer dashboard visualizations. 