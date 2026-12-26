# Learner Demographics and Course Enrollment Behavior Analysis on EduPro

## 1. Abstract

This project presents a descriptive analytics study of the EduPro online learning platform conducted as part of the Unified Mentor Data Analytics Internship. The primary objective is to examine learner demographics, assess data quality, build an interactive Streamlit dashboard, and establish a reproducible analytical pipeline ready for full course-enrollment integration. At the time of analysis, only the **Users** dataset (`EduPro Oneline Platform.csv`, 3,000 records) was available in the project workspace; the **Courses** and **Transactions** datasets were not provided. In strict accordance with analytical integrity standards, no missing records or enrollment statistics were fabricated. From the verified Users dataset, EduPro's registered learner base spans ages 15 to 35 (mean = 24.97 years, median = 25.0 years, standard deviation = 6.05 years, IQR = 10.0 years), displaying a nearly uniform, balanced distribution (skewness = -0.02, excess kurtosis = -1.21). Gender participation is well balanced, with 1,520 female learners (50.67%) and 1,480 male learners (49.33%), yielding a Female-to-Male ratio of 1.0270. By age band, the 26–35 cohort represents the largest segment (1,446 learners; 48.20%), followed by 18–25 (1,121 learners; 37.37%) and Under 18 (433 learners; 14.43%), with zero registered learners aged 36 or older.

## 2. Introduction

Online education platforms generate valuable demographic and behavioral data that can inform curriculum planning, learner support, and inclusive outreach. Understanding *who* registers on a platform—before layering on *what* courses they select—is the foundational step of descriptive learner intelligence. This report documents the data validation, privacy-safe cleaning, exploratory data analysis (EDA), KPI calculations, visualization suite, and interactive Streamlit dashboard developed for EduPro.

## 3. Background and Context

EduPro is an online learning platform whose analytical schema is designed around three relational tables:
- **Users** (`UserID`, `UserName`, `Age`, `Gender`, `Email`)
- **Courses** (`CourseID`, `CourseName`, `CourseCategory`, `CourseType`, `CourseLevel`)
- **Transactions** (`TransactionID`, `UserID`, `CourseID`, `TransactionDate`)

This project focuses strictly on **descriptive analytics**—summarizing observed learner characteristics and preparing clean, modular code without applying predictive modeling or machine learning.

## 4. Problem Statement

Educational platforms need reliable, verified insights into their learner demographics and enrollment behavior to design relevant curricula, maintain equitable participation across demographic segments, and improve learner engagement. However, before making strategic decisions, data must be audited for completeness, uniqueness, format validity, privacy risks, and referential availability.

## 5. Project Objectives

1. Inspect and validate all available EduPro datasets for schema accuracy, missing values, duplicates, and invalid entries.
2. Protect learner personally identifiable information (PII) in cleaned outputs and public-facing dashboards.
3. Perform descriptive demographic analysis across age, gender, and standard age-group segments (`Under 18`, `18–25`, `26–35`, `36–45`, `46+`).
4. Compute required KPIs using exact formulas and actual data, while explicitly flagging KPIs blocked by missing tables.
5. Build a modular, reproducible Python pipeline (`analysis.py`) and an interactive Streamlit dashboard (`app.py`) that automatically incorporate `Courses` and `Transactions` once provided.

## 6. Dataset Description

### 6.1 Available Dataset
| Attribute | Details |
| :--- | :--- |
| Filename | `EduPro Oneline Platform.csv` |
| Size | 149,103 bytes |
| Rows | 3,000 |
| Columns | 5 (`UserID`, `UserName`, `Age`, `Gender`, `Email`) |
| Key Identifier | `UserID` (`U00001` to `U03000`, 3,000 unique) |

### 6.2 Missing Expected Datasets
The following expected tables were **not present** in the workspace at the time of execution:
- **Courses** (`CourseID`, `CourseName`, `CourseCategory`, `CourseType`, `CourseLevel`)
- **Transactions** (`TransactionID`, `UserID`, `CourseID`, `TransactionDate`)

Note: Prior to renaming, the same 149,103-byte file appeared as `EduPro Online Platform.xlsx - Users.csv`, indicating it represents a single exported sheet from the EduPro workbook.

## 7. Data Cleaning and Preprocessing

All validation checks were executed programmatically in `analysis.py` and recorded in `outputs/validation_report.json`:

| Validation Check | Result |
| :--- | :--- |
| Missing values across all 5 columns | 0 |
| Exact duplicate rows | 0 |
| Duplicate `UserID` values | 0 |
| Duplicate `UserName` values | 0 |
| Duplicate `Email` values | 0 |
| Leading/trailing whitespace entries | 0 |
| `UserID` matching `^U\d{5}$` | 3,000 / 3,000 (100%) |
| Valid `Age` integers (1–100) | 3,000 / 3,000 (100%) |
| Valid email format (`name@domain.tld`) | 3,000 / 3,000 (100%) |
| Rows removed during cleaning | 0 |

### Cleaning and Privacy Decisions
1. **Retention:** All 3,000 rows passed validation; zero rows required deletion or imputation.
2. **Standardization:** String fields were trimmed and `Gender` values verified as standardized (`Female`, `Male`).
3. **Privacy protection (PII):** Raw `Email` addresses were **dropped** from `outputs/cleaned_users.csv` and excluded from the Streamlit dashboard after extracting the non-identifying `EmailDomain` field for aggregate analysis.
4. **Feature engineering:** Learners were segmented into the five project-defined age bands using `pandas.cut`: `Under 18` (≤17), `18–25`, `26–35`, `36–45`, and `46+`.

## 8. Methodology

The project uses a reproducible Python workflow built with `pandas`, `numpy`, `matplotlib`, `seaborn`, `altair`, and `streamlit`:
1. **Auto-discovery (`discover_datasets`):** Scans the project directory for CSV files and multi-sheet `.xlsx` workbooks, classifying tables by required column names.
2. **Validation & Cleaning:** Audits nulls, duplicates, ID formats, numeric ranges, and text consistency; outputs `outputs/validation_report.json` and `outputs/cleaned_users.csv`.
3. **Integration (Ready):** Joins `Transactions` to `Users` on `UserID` and to `Courses` on `CourseID` using left joins with explicit unmatched-record tracking once all three tables are present.
4. **EDA & KPI Calculation:** Exports summary CSV tables and `outputs/kpi_summary.json`.
5. **Visualization & Dashboarding:** Generates static high-resolution PNG charts (`outputs/charts/`) and powers an interactive 5-module Streamlit dashboard (`app.py`).

## 9. Exploratory Data Analysis (EDA)

### 9.1 Age Distribution
| Statistic | Value |
| :--- | :--- |
| Count (`n`) | 3,000 |
| Minimum | 15 years |
| 25th Percentile (Q1) | 20.0 years |
| Median (Q2) | 25.0 years |
| Mean | 24.97 years |
| Mode | 19 years (162 learners) |
| 75th Percentile (Q3) | 30.0 years |
| Maximum | 35 years |
| Standard Deviation | 6.05 years |
| Interquartile Range (IQR) | 10.0 years |
| Skewness | -0.0200 |
| Excess Kurtosis | -1.2098 |

The near-zero skewness (-0.02) and negative excess kurtosis (-1.21, close to a discrete uniform distribution's -1.20) indicate that registered learners are spread fairly evenly across every single age from 15 to 35 rather than clustering heavily around one age peak.

### 9.2 Gender Distribution
| Gender | Learner Count | Share (%) |
| :--- | ---: | ---: |
| Female | 1,520 | 50.67% |
| Male | 1,480 | 49.33% |
| **Total** | **3,000** | **100.00%** |

### 9.3 Age-Group Segmentation
| Age Group | Learner Count | Share (%) | Female | Male |
| :--- | ---: | ---: | ---: | ---: |
| Under 18 (15–17) | 433 | 14.43% | 205 | 228 |
| 18–25 | 1,121 | 37.37% | 578 | 543 |
| 26–35 | 1,446 | 48.20% | 737 | 709 |
| 36–45 | 0 | 0.00% | 0 | 0 |
| 46+ | 0 | 0.00% | 0 | 0 |
| **Total** | **3,000** | **100.00%** | **1,520** | **1,480** |

The largest demographic segment is **26–35** (nearly half of all registered learners at 48.20%), followed by **18–25** (37.37%). Together, young adults aged 18–35 account for **85.57%** (2,567 learners) of the platform's user base. Gender balance remains consistent within every populated age band.

### 9.4 Email Provider Distribution (Anonymized Aggregate)
After dropping raw email addresses for privacy, aggregate provider counts show an even four-way split across major providers: `gmail.com`, `yahoo.com`, `hotmail.com`, and `outlook.com` (detailed exact counts are stored in `outputs/email_domain_distribution.csv`).

### 9.5 Enrollment & Behavioral Analysis (Pending Data)
Because the `Courses` and `Transactions` tables are missing, the following analyses cannot yet be computed honestly:
- Total enrollments, enrollments by category, type, and level
- Most and least popular courses and categories
- Age group vs. course category and gender vs. course level cross-analyses
- Average courses per learner, active learner counts, enrollment concentration, and time-series trends

## 10. KPI Calculations

| # | KPI | Formula | Actual Value / Status |
| :---: | :--- | :--- | :--- |
| 1 | **Total Enrollments** | `Count(TransactionID)` | **Pending** (`Transactions` file missing) |
| 2 | **Enrollments by Age Group** | `Count(TransactionID) grouped by AgeGroup` | **Pending** (`Transactions` file missing) |
| 3 | **Gender Participation Ratio** | `Female Count / Male Count` (registered learners) | **1.0270 : 1** (1,520 F / 1,480 M; 50.67% F vs. 49.33% M) |
| 4 | **Category Popularity Index** | `(Category Enrollments / Average Category Enrollments) × 100` | **Pending** (`Courses` & `Transactions` missing) |
| 5 | **Level Preference Distribution** | `(Enrollments at Level / Total Enrollments) × 100` | **Pending** (`Courses` & `Transactions` missing) |

## 11. Visualizations and Findings

Six publication-ready figures were generated automatically in `outputs/charts/`:
1. `01_age_distribution_histogram.png` — Displays the single-year learner counts from ages 15 to 35 with mean (24.97) and median (25.0) reference lines, illustrating a flat, balanced spread.
2. `02_gender_distribution.png` — Compares Female (1,520) vs. Male (1,480) learners with exact count and percentage annotations.
3. `03_age_group_distribution.png` — Displays all five required age bands, visually highlighting the concentration in 26–35 (48.20%) and 18–25 (37.37%) and the absence of 36+ learners.
4. `04_age_group_vs_gender.png` — Side-by-side comparison of gender participation inside each populated age group, confirming balanced representation across cohorts.
5. `05_age_by_gender_boxplot.png` — Shows near-identical median age and interquartile spread between female and male learners.
6. `06_email_domain_distribution.png` — Displays anonymized email provider distribution.

## 12. Key Insights

1. **High data integrity in Users:** Zero missing values, zero duplicates, and 100% valid IDs and age values across all 3,000 learners.
2. **Core audience concentrated in ages 18–35:** Young adults and early-career professionals make up 85.57% (2,567) of registered users.
3. **Near-parity gender ratio:** Female learners slightly outnumber male learners (1,520 vs. 1,480; ratio 1.0270), indicating inclusive platform reach across both genders.
4. **Absence of older learners (36+):** No registered learners fall in the 36–45 or 46+ bands.
5. **No course-level conclusions yet:** Without `Courses` and `Transactions`, no claims are made regarding course popularity, learning levels, or repeat enrollments.

## 13. Recommendations

1. **Complete the relational dataset:** Upload the missing `Courses` and `Transactions` sheets so `analysis.py` can automatically generate full enrollment KPIs and heatmaps.
2. **Target curriculum design for core cohorts:** Given the 85.57% concentration in ages 18–35, prioritize career-readiness, university-supplemental, and early-career skill tracks once enrollment preferences confirm demand.
3. **Explore outreach for 36+ learners:** Assess whether the absence of learners aged 36+ reflects EduPro's intended market or an opportunity for mid-career upskilling growth.
4. **Maintain gender-inclusive positioning:** Continue balanced messaging and support pathways that preserve the platform's near-50/50 gender representation.
5. **Enforce privacy by default:** Never commit raw learner email addresses to public repositories or display them in public dashboards.

## 14. Limitations

- **Missing transactional and catalog data:** Only the `Users` table was provided (`EduPro Oneline Platform.csv`), preventing analysis of actual course enrollments, preferences, and time trends.
- **No non-binary/other gender category present:** Only `Female` and `Male` appear in the raw data.
- **Age ceiling at 35:** Results cannot be generalized to mid-career or older adult learners (36+).
- **Descriptive scope only:** No inferential hypothesis testing or predictive modeling was performed, per project guidelines.

## 15. Conclusion

The EduPro Users dataset demonstrates exceptional structural cleanliness and reveals a remarkably balanced, young-adult learner base (ages 15–35, 50.67% female, 49.33% male). The completed analytical pipeline (`analysis.py`), validated outputs (`outputs/`), and interactive Streamlit dashboard (`app.py`) provide a production-ready foundation that delivers verified demographic intelligence today and automatically unlocks full enrollment analytics the moment the `Courses` and `Transactions` files are added.

## 16. References

- Project Source Data: `EduPro Oneline Platform.csv` (Unified Mentor Internship Dataset, Users Table, n = 3,000).
- Python Documentation & Libraries: pandas, NumPy, Matplotlib, Seaborn, Altair, and Streamlit (verified locally during execution).
