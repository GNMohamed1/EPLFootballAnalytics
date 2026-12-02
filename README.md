<div align="center">

# ⚽ Premier League Intelligence

### Five-Season Performance Analysis · English Premier League 2021/22 – 2025/26

An end-to-end Data Analytics project: data collection, validation, Python analysis, MySQL database design, SQL analysis and an interactive dashboard.

![Status](https://img.shields.io/badge/status-work%20in%20progress-orange)
![Python](https://img.shields.io/badge/Python-pandas-3776AB?logo=python&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-pl__a-4479A1?logo=mysql&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-dashboard-F2C811?logo=powerbi&logoColor=black)
![Code License](https://img.shields.io/badge/code-MIT-green)
![Docs License](https://img.shields.io/badge/docs-CC%20BY%204.0-blue)

**Helwan National University** · Business Informatics and Digital Transformation

</div>

---

## Table of Contents

1. [Project Idea](#1-project-idea)
2. [Analytical Questions](#2-analytical-questions)
3. [Team Members](#3-team-members)
4. [Instructor](#4-instructor)
5. [Roles & Responsibilities](#5-roles--responsibilities)
6. [Work Plan](#6-work-plan)
7. [KPIs](#7-kpis)
8. [Methodology, Tech Stack & Database Design](#8-methodology-tech-stack--database-design)
9. [Data Sources](#9-data-sources)
10. [Project Files](#10-project-files)
11. [Getting Started](#11-getting-started)
12. [License](#12-license)

---

## 1. Project Idea

Single-season totals can hide whether a performance is a lasting pattern or a one-off. **Premier League Intelligence** analyzes the English Premier League across **five consecutive seasons (2021/22 to 2025/26)** to show how the league, its teams and its players have changed over time.

This is a complete Data Analytics project, not only a dashboard. It covers data collection, validation, analysis, database design and reporting, with the aim of discovering meaningful patterns, comparing performance, investigating relationships between football metrics and answering clearly defined analytical questions.

### Objectives

- Analyze how the Premier League has evolved over five seasons.
- Identify changes in team performance and competitive balance.
- Compare attacking and defensive performance.
- Investigate the impact of home advantage.
- Analyze player performance and consistency.
- Examine relationships between football statistics and match outcomes.
- Identify meaningful insights that can support better football analysis.

### Scope

| Area | Focus |
|------|-------|
| League-wide trends | How scoring, results and competition change across seasons |
| Team performance | Progress, decline and consistency |
| Player performance | Contribution, consistency and development |
| Match results | Outcomes and match-related statistics |
| Attack and defence | Chance creation, conversion and goals conceded |
| Goalkeeping | Saves, save percentage and goals conceded |
| Home vs Away | Differences in performance by venue |
| Season comparisons | Like-for-like comparison across all five seasons |

### Analytical and Business Value

- **Performance review:** identify where a team has improved or declined.
- **Player evaluation:** compare players using rates as well as totals.
- **Communication:** give analysts, media and fans conclusions that can be traced back to data.

The project also demonstrates an end-to-end analytics process that transfers to other business domains: combining sources, controlling data quality, modelling data and communicating evidence.

---

## 2. Analytical Questions

These are questions to investigate, **not findings**. No conclusion is assumed in advance, and relationships between metrics will be reported as **associations, not proof of cause**.

<details>
<summary><b>League Evolution</b></summary>

- How has the average number of goals per match changed across the five seasons?
- Has the competitive balance of the league improved or decreased?
- How has the gap between top-performing and lower-performing teams changed?
- Have match results and scoring patterns changed over time?

</details>

<details>
<summary><b>Team Performance</b></summary>

- Which teams improved the most, declined the most, or stayed consistent?
- How significant is home advantage compared with away performance?
- How do possession, shots and shots on target relate to match outcomes?
- How do promoted teams perform compared with established Premier League teams?

</details>

<details>
<summary><b>Attacking & Defensive Performance</b></summary>

- Which teams have the strongest attack, and which convert chances most efficiently?
- Does higher possession necessarily lead to more goals?
- Which teams have the strongest defensive records and concede the fewest goals?
- Is there a relationship between defensive performance and league position?
- How have scoring rates and defensive performance evolved across seasons?

</details>

<details>
<summary><b>Goalkeeping Analysis</b></summary>

- Which goalkeepers perform best according to available statistics?
- How do save percentages and goals conceded compare?
- Which goalkeepers show consistent performance across seasons?

</details>

<details>
<summary><b>Player Performance</b></summary>

- Who are the most influential attacking players?
- Which players maintain consistent performance across seasons?
- How do per-90-minute statistics change player comparisons?
- Is there a relationship between player age and performance?
- How does individual player performance change over time?

</details>

### Analytical Rules

A player is **not** excluded simply because they leave the Premier League in a later season. The analysis distinguishes between:

- Players who continued in the league.
- Players who left the league.
- Players with missing or incomplete records.

> **Missing data is never automatically interpreted as zero performance.**

---

## 3. Team Members

| # | Name | Role | Contact |
|---|------|------|---------|
| 1 | Mohamed Ahmed | _see [Roles](#5-roles--responsibilities)_ | sefepool4@gmail.com / @GNMohamed1 |
| 2 | Nabil Sadek | _see [Roles](#5-roles--responsibilities)_ | _add email / GitHub_ |
| 4 | Ali Ahmed | _see [Roles](#5-roles--responsibilities)_ | _add email / GitHub_ |
| 5 | Abdelmasih Magdy | _see [Roles](#5-roles--responsibilities)_ | _add email / GitHub_ |

---

## 4. Instructor

**Supervisor** Amal Mahmoud 

---

## 5. Roles & Responsibilities

> 📝 **Team: confirm and fill in the Owner column.** Responsibilities below map to the project stages; assign each owner by name.

| Role | Responsibilities | Stages | Owner |
|------|------------------|--------|-------|
| **Project Coordinator** | Plans and tracks the work, keeps the repository organized, integrates everyone's outputs, prepares the final submission | All | Mohamed Ahmed / @GNMohamed1 |
| **Data Collection & Validation** | Collects FBref and Football-Data.co.uk files, preserves raw data unmodified, inspects structure, missing values, duplicates, types and name standardization | 1, 2, 3 | Mohamed Ahmed / @GNMohamed1 & Nabil Sadek |
| **Python Analyst** | Data cleaning, EDA, statistical and trend analysis, visualizations in notebooks | 4 | Mohamed Ahmed / @GNMohamed1 |
| **Database Developer** | Designs and builds the MySQL `pl_a` database (staging, dimension and fact tables, keys, relationships), documents the schema and ERD | 5 | Nabil Sadek |
| **SQL Analyst** | Writes and documents SQL queries that answer the analytical questions | 6 | Nabil Sadek |
| **Tableu Developer** | Builds the Power Tableu data model and interactive dashboard, validates measures and relationships | 7 | AbdulMasih Magdey |
| **BI Developer** | Builds the Power BI data model and interactive dashboard, validates measures and relationships | 8 | Ali Ahmed |
| **Report & Insights Lead** | Writes the final analytical report, turns findings into evidence-based conclusions | 9 | ALL |

With five members and seven roles, some members will hold more than one role. Every deliverable is peer-reviewed by at least one other member before it is merged.

---

## 6. Work Plan

Python analysis (Path A) and database/BI development (Path B) are **two independent paths** that start from the same raw data. Python is not a required step before loading data into MySQL.

```mermaid
flowchart LR
    S1["1. Data Collection"] --> S2["2. Raw Data Management"]
    S2 --> S3["3. Inspection & Validation"]
    S3 --> S4["4. Python Analysis<br/>(cleaning, EDA, stats, visuals)"]
    S2 --> S5["5. MySQL Database"]
    S5 --> S6["6. SQL Analysis"]
    S6 --> S7["7. Tableau Dashboard"]
    S6 --> S8["8. Power BI Dashboard"]
    S4 --> S9["8. Final Insights & Report"]
    S7 --> S9
    S8 --> S9
```

| Stage | Activities | Status |
|-------|-----------|--------|
| **1. Data Collection** | Collect historical data from FBref and Football-Data.co.uk | ✅ Completed |
| **2. Raw Data Management** | Organize and preserve the original files, raw versions never modified | ✅ Completed |
| **3. Inspection & Validation** | pandas inspection: structures, missing values, duplicates, data types, name standardization, season coverage | ✅ Completed |
| **4. Python Analysis** | Cleaning, EDA, statistical analysis, trend analysis, visualizations | ✅ Completed |
| **5. Database Development** | MySQL `pl_a`: staging, dimension and fact tables, PKs/FKs, relationships | ✅ Created, model under review |
| **6. SQL Analysis** | SQL queries for each analytical question | ✅ Completed |
| **7. Tableu Dashboard** | Interactive dashboard on a properly designed data model | ✅ Completed |
| **8. Power BI Dashboard** | Interactive dashboard on a properly designed data model | ✅ Completed |
| **9. Final Insights** | Final report, patterns and data-supported conclusions | ✅ Completed |

---

## 7. KPIs

KPIs track both **delivery progress** and **data/analysis quality**. Targets are proposed; the team should review them with the instructor.

### Delivery KPIs

| KPI | Target | Current |
|-----|--------|---------|
| Seasons covered | 5 | 5 |
| Raw files collected | 80 (75 FBref + 5 Football-Data) | _update_ |
| Matches loaded (`fact_matches`) | 1,900 (380 per season × 5) | 1,900 in recorded export |
| Dimension and fact tables built | 4 dimension + 7 fact | _update_ |
| Analytical questions answered with evidence | 100% of questions in [Section 2](#2-analytical-questions) | _update_ |
| Expected deliverables completed | 8 of 8 | see [checklist](#expected-deliverables) |

### Quality KPIs

| KPI | Target |
|-----|--------|
| Raw files left unmodified | 100% |
| Duplicate records in analytical tables | 0 |
| Orphan foreign keys in the model | 0 |
| Team and player names standardized across sources | 100% |
| Dashboard measures validated against SQL/Python results | 100% |
| Conclusions traceable to a query, notebook or visual | 100% |

> Row counts describe an export only. They do not by themselves confirm data accuracy or valid relationships.

### Expected Deliverables

- [x] 1. Organized raw datasets
- [ ] 2. Python notebooks for inspection, cleaning, EDA and statistical analysis
- [x] 3. A structured MySQL database (model under review)
- [x] 4. SQL analytical queries
- [x] 5. Documented database schema and entity relationship diagram (ERD)
- [x] 6. Interactive Power BI dashboard
- [x] 7. Final analytical report
- [x] 8. Evidence-based insights and conclusions

---

## 8. Methodology, Tech Stack & Database Design

### Tech Stack

| Layer | Tools |
|-------|-------|
| Data inspection, cleaning, EDA | Python, pandas, Jupyter notebooks |
| Database | MySQL (`pl_a`) |
| Analysis | SQL |
| Dashboard | Power BI (Tableau export folder: `PremierLeague_Tableau`) |
| Collaboration | Git / GitHub, Google Drive |

### Database Design

The MySQL database **`pl_a`** uses five planned staging tables that hold incoming data before it is organized into analytical tables.

| Dimension table | Describes |
|-----------------|-----------|
| `Dim_Season` | Seasons |
| `Dim_Team` | Teams |
| `Dim_Player` | Players |
| `Dim_Referee` | Referees |

| Fact table | Subject area |
|------------|--------------|
| `Fact_Matches` | Match results and match statistics |
| `Fact_Standings` | League standings |
| `Fact_Team_Home_Away` | Team performance by venue |
| `Fact_Team_Season_Stats` | Team season statistics |
| `Fact_Team_Goalkeeping` | Team goalkeeping statistics |
| `Fact_Player_Season` | Player season statistics |
| `Fact_Player_Goalkeeping` | Player goalkeeping statistics |

**Why separate facts and dimensions?** Fact tables store measurable events or summaries (goals in a match, a player's season totals). Dimension tables store the descriptive context used to filter and group them (season, team). This reduces repeated data, keeps names consistent, makes SQL easier to check, lets one filter such as season apply across several subject areas in Power BI, and encourages a clearly defined grain per fact table, which helps prevent double counting.

### Recorded Database Export

A previous export contained 13 database entities (tables and views). Recorded row counts include:

| Table | Records |
|-------|---------|
| `fact_matches` | 1,900 |
| `dim_player` | 1,247 |
| `dim_season` | 5 |

---

## 9. Data Sources

| Source | Content | Planned files |
|--------|---------|---------------|
| [FBref](https://fbref.com) | Team and player statistics: attacking, defensive, goalkeeping, possession and shooting metrics | 75 (15 tables × 5 seasons) |
| [Football-Data.co.uk](https://www.football-data.co.uk) | Match results, match statistics, home and away team information, historical match data | 5 (one per season) |
| **Total** | Planned raw files | **80** |

Raw data is preserved separately and left unmodified. Cleaning and transformation happen only in later stages. Each dataset's source URL, collection date and terms are recorded in `data/README.md`.

---

## 10. Project Files

### 📁 Google Drive

**[➡️ Open the project folder on Google Drive](https://drive.google.com/drive/folders/17Jwqy5LvQTAvQvNlaLbJgAeU4LIJZU9P?usp=drive_link)**

> Replace the link above with your shared folder URL, and set sharing to *Anyone with the link can view* (or share with the instructor's email). The Drive folder holds the raw and processed data, which is excluded from this repository.

### Repository Structure

```text
EPLFootballAnalytics/
├── data/                  # raw, processed and database files (git-ignored, rebuild with scripts)
│   └── README.md          # source URL, collection date and terms for each dataset
├── notebooks/             # Python notebooks: inspection, cleaning, EDA, statistics
├── sql/                   # MySQL schema and analytical queries
├── dashboards/
│   ├── power_bi/          # Power BI workbook (.pbix) and exports
│   └── tableau/           # Tableau workbook (.twbx) and exports
├── visualizations/        # charts exported from the analysis
├── reports/               # final report, data dictionary, schema and ERD
├── LICENSE                # MIT (code)
├── LICENSE-docs           # CC BY 4.0 (documentation and visuals)
└── README.md
```

---

## 11. Getting Started

1. **Clone the repository**
   ```bash
   git clone https://github.com/GNMohamed1/EPLFootballAnalytics.git
   cd EPLFootballAnalytics
   ```
2. **Get the data.** Download the raw files from the [Google Drive folder](#-google-drive) into `data/raw/`, or re-collect them from the sources in [Section 9](#9-data-sources). Do not edit raw files.
3. **Set up Python.**
   ```bash
   uv sync
   uv run jupyter notebook
   ```
4. **Build the database.** Run the scripts in `sql/` against a MySQL server to create the `pl_a` database, then load the data.
5. **Open the dashboard.** Open the workbook in `dashboards/power_bi/` and point its data source at your local `pl_a` database.

> Adjust these steps to match your final scripts and file names.

---

## 12. License

Copyright (c) 2026 Mohamed Ahmed, Nabil Sadek, Mahmoud Sayed, Ali Ahmed, Abdelmasih Magdy

This repository uses a different license for each kind of content:

| Content | Location | License |
|---------|----------|---------|
| **Code**: notebooks, scripts, SQL schema and queries | `notebooks/`, `sql/` | [MIT](LICENSE) |
| **Documentation**: reports, README, data dictionary | `reports/`, `README.md` | [CC BY 4.0](LICENSE-docs) |
| **Visuals**: charts and dashboard screenshots / PDF exports | `visualizations/`, `dashboards/` (exports) | [CC BY 4.0](LICENSE-docs) |
| **Dashboard workbooks** (`.pbix`, `.twbx`) | `dashboards/power_bi/`, `dashboards/tableau/` | Our design is CC BY 4.0, but workbooks may embed source data. Publish them only with data extracts removed. |
| **Data**: raw, processed, database files | `data/` | **No license of ours.** Data stays under the terms of its original source (see [Data Sources](#9-data-sources)). It is excluded from the repo through `.gitignore`; use the scripts to rebuild it. |

**Disclaimer:** this project is an academic analysis. It is not affiliated with or endorsed by the Premier League, and nothing here guarantees future EPL points and wins.
