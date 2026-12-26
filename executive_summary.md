# Executive Summary — EduPro Learner Demographics & Enrollment Analysis

**Prepared for:** EduPro Stakeholders & Unified Mentor Evaluation  
**Dataset Analyzed:** `EduPro Oneline Platform.csv` (Users table, n = 3,000 learners)  
**Data Status:** Users complete & validated | **Courses & Transactions pending upload**

---

## Snapshot of Verified Findings

- **Total Registered Learners:** **3,000** unique accounts (`U00001`–`U03000`), with **0 missing values**, **0 duplicates**, and **100% valid IDs and ages**.
- **Age Profile:** Learners range from **15 to 35 years old** (average **24.97**, median **25.0**, IQR **10.0**), spread evenly across every age year (skewness = -0.02).
- **Gender Participation Ratio:** **1.0270 : 1** (Female to Male) — **1,520 Female (50.67%)** and **1,480 Male (49.33%)**. Gender balance holds consistently across every populated age group.
- **Core Age Segments:**
  - **26–35:** 1,446 learners (**48.20%**) — largest cohort
  - **18–25:** 1,121 learners (**37.37%**) — second-largest cohort
  - **Under 18 (15–17):** 433 learners (**14.43%**)
  - **36–45 & 46+:** 0 learners (**0.00%**)
- **Privacy Safeguard:** Raw `Email` addresses were removed from cleaned outputs and the interactive dashboard after extracting non-identifying email provider aggregates.

---

## Enrollment & Course-Level Findings (Data Needed)

Because the **Courses** (`CourseID`, `CourseName`, `CourseCategory`, `CourseType`, `CourseLevel`) and **Transactions** (`TransactionID`, `UserID`, `CourseID`, `TransactionDate`) datasets were **not uploaded**, no enrollment statistics were fabricated. The following remain ready for automatic calculation once those files are added:
- Total enrollments & enrollments by age group
- Popular vs. least popular course categories & Category Popularity Index
- Course type and course level (Beginner/Intermediate/Advanced) preferences
- Average courses per learner, active learner concentration, and enrollment trends over time

---

## Practical Recommendations

1. **Supply Missing Data to Unlock Full Insights:** Add the `Courses` and `Transactions` CSVs (or the complete `EduPro Online Platform.xlsx` workbook) to the project folder and re-run `python analysis.py` to populate all enrollment KPIs and heatmaps automatically.
2. **Focus Early Curriculum Planning on Ages 18–35:** Because **85.57%** (2,567 learners) fall in the 18–35 range, prioritize modular learning paths aligned with college students and early-career professionals, while supporting the 14.43% high-school cohort (15–17).
3. **Evaluate Mid-Career Growth (36+):** Zero learners are aged 36 or older; leadership should confirm whether this reflects target positioning or an untapped upskilling segment.
4. **Sustain Gender-Inclusive Engagement:** Maintain balanced outreach and course marketing to preserve the platform's near-50/50 gender participation.
5. **Protect Learner Privacy:** Keep raw email addresses out of public GitHub repositories and deployed dashboards.
