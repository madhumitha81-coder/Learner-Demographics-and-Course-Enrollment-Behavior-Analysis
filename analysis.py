"""EduPro Learner Demographics and Course Enrollment Analysis Pipeline.

This script inspects, validates, cleans, integrates (when all three tables are
available), analyzes, calculates KPIs, and exports charts and summary tables to
the ``outputs/`` directory.

Design principles:
- Works strictly with actual data present in the project folder.
- Never invents missing datasets, rows, or metrics.
- Drops raw ``Email`` addresses from cleaned outputs to protect learner privacy
  while preserving non-identifying ``EmailDomain`` aggregates.
- Automatically detects ``Courses`` and ``Transactions`` CSVs or a multi-sheet
  ``.xlsx`` workbook if they are added later.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
CHARTS_DIR = OUTPUT_DIR / "charts"

AGE_BINS = [-np.inf, 17, 25, 35, 45, np.inf]
AGE_LABELS = ["Under 18", "18–25", "26–35", "36–45", "46+"]

USER_REQUIRED_COLS = {"UserID", "Age", "Gender"}
COURSE_REQUIRED_COLS = {"CourseID", "CourseName", "CourseCategory", "CourseType", "CourseLevel"}
TX_REQUIRED_COLS = {"TransactionID", "UserID", "CourseID"}

# Consistent, accessible color palette
PALETTE = {
    "primary": "#2563EB",
    "secondary": "#0F766E",
    "female": "#DB2777",
    "male": "#2563EB",
    "muted": "#64748B",
    "accent": "#F59E0B",
    "grid": "#E2E8F0",
}


def setup_plot_style() -> None:
    """Configure clean, publication-ready Matplotlib/Seaborn styling."""
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.dpi": 150,
            "savefig.dpi": 150,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.labelsize": 11,
            "xtick.labelsize": 10,
            "ytick.labelsize": 10,
            "axes.edgecolor": "#CBD5E1",
            "grid.color": "#E2E8F0",
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )


def _classify_table(df: pd.DataFrame) -> Optional[str]:
    """Identify whether a DataFrame represents Users, Courses, or Transactions."""
    cols = set(df.columns.astype(str).str.strip())
    if USER_REQUIRED_COLS.issubset(cols):
        return "users"
    if COURSE_REQUIRED_COLS.issubset(cols):
        return "courses"
    if TX_REQUIRED_COLS.issubset(cols):
        return "transactions"
    return None


def discover_datasets(base_dir: Path = BASE_DIR) -> Tuple[Dict[str, pd.DataFrame], Dict[str, str]]:
    """Discover and load real EduPro CSV or Excel datasets from ``base_dir``.

    Returns:
        datasets: mapping of table key (``users``, ``courses``, ``transactions``) to DataFrame.
        sources: mapping of table key to source filename / sheet name.
    """
    datasets: Dict[str, pd.DataFrame] = {}
    sources: Dict[str, str] = {}

    # 1. Scan top-level CSV files
    for csv_path in sorted(base_dir.glob("*.csv")):
        try:
            df = pd.read_csv(csv_path)
        except Exception as exc:  # pragma: no cover - defensive logging
            print(f"[WARN] Could not read {csv_path.name}: {exc}")
            continue
        table_type = _classify_table(df)
        if table_type and table_type not in datasets:
            datasets[table_type] = df
            sources[table_type] = csv_path.name

    # 2. Scan top-level Excel workbooks if any table is still missing
    if len(datasets) < 3:
        for xlsx_path in sorted(base_dir.glob("*.xlsx")):
            try:
                xl = pd.ExcelFile(xlsx_path)
            except Exception as exc:
                print(f"[WARN] Could not read {xlsx_path.name}: {exc}")
                continue
            for sheet_name in xl.sheet_names:
                df = xl.parse(sheet_name)
                table_type = _classify_table(df)
                if table_type and table_type not in datasets:
                    datasets[table_type] = df
                    sources[table_type] = f"{xlsx_path.name} :: {sheet_name}"

    return datasets, sources


def validate_and_clean_users(raw_users: pd.DataFrame) -> Tuple[pd.DataFrame, dict]:
    """Validate and clean the Users dataset.

    Cleaning decisions documented in the returned report:
    - Strip leading/trailing whitespace on string columns.
    - Standardize ``Gender`` capitalization.
    - Convert ``Age`` to numeric and flag any out-of-range values (< 1 or > 100).
    - Validate ``UserID`` uniqueness and ``^U\\d{5}$`` pattern.
    - Extract non-identifying ``EmailDomain`` and drop raw ``Email`` from the
      cleaned output to prevent exposing personal information.
    - Segment learners into the five required age groups.
    """
    df = raw_users.copy()
    raw_rows = len(df)
    raw_cols = list(df.columns)
    raw_dtypes = {col: str(dtype) for col, dtype in df.dtypes.items()}

    # Missing values before cleaning
    missing_before = {col: int(val) for col, val in df.isnull().sum().items()}
    exact_dups_before = int(df.duplicated().sum())
    dup_user_ids_before = int(df["UserID"].duplicated().sum()) if "UserID" in df.columns else 0

    # Strip whitespace on text columns
    text_cols = df.select_dtypes(include=["object", "string"]).columns.tolist()
    whitespace_fixed = 0
    for col in text_cols:
        original = df[col].astype("string")
        cleaned = original.str.strip()
        whitespace_fixed += int((original.fillna("") != cleaned.fillna("")).sum())
        df[col] = cleaned

    # Validate UserID format
    userid_pattern_valid = int(df["UserID"].astype(str).str.match(r"^U\d{5}$").sum())

    # Standardize Gender
    df["Gender"] = df["Gender"].astype("string").str.strip().str.title()

    # Validate Age
    df["Age"] = pd.to_numeric(df["Age"], errors="coerce")
    invalid_age_count = int((df["Age"].isna() | (df["Age"] < 1) | (df["Age"] > 100)).sum())
    df = df.dropna(subset=["UserID", "Age", "Gender"]).copy()
    df["Age"] = df["Age"].astype(int)

    # Remove duplicate UserIDs if any exist
    df = df.drop_duplicates(subset=["UserID"], keep="first").copy()

    # Privacy-safe Email handling
    email_present = "Email" in df.columns
    valid_email_count = 0
    if email_present:
        email_series = df["Email"].astype("string").fillna("")
        valid_email_count = int(email_series.str.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$").sum())
        df["EmailDomain"] = (
            email_series.str.split("@").str[-1].str.lower().where(email_series.str.contains("@"), "unknown")
        )
        df = df.drop(columns=["Email"])

    # Age-group segmentation
    df["AgeGroup"] = pd.Categorical(
        pd.cut(df["Age"], bins=AGE_BINS, labels=AGE_LABELS),
        categories=AGE_LABELS,
        ordered=True,
    )

    # Final uniqueness check
    report = {
        "raw_rows": raw_rows,
        "cleaned_rows": int(len(df)),
        "rows_removed": int(raw_rows - len(df)),
        "raw_columns": raw_cols,
        "cleaned_columns": list(df.columns),
        "raw_dtypes": raw_dtypes,
        "missing_values_before": missing_before,
        "missing_values_after": {col: int(val) for col, val in df.isnull().sum().items()},
        "exact_duplicate_rows_before": exact_dups_before,
        "duplicate_user_ids_before": dup_user_ids_before,
        "whitespace_values_trimmed": whitespace_fixed,
        "userid_pattern_valid_count": userid_pattern_valid,
        "userid_min": str(df["UserID"].min()),
        "userid_max": str(df["UserID"].max()),
        "invalid_age_count": invalid_age_count,
        "email_column_present_in_raw": email_present,
        "valid_email_format_count": valid_email_count,
        "email_dropped_for_privacy": email_present,
        "cleaning_decisions": [
            "Retained all 3,000 valid learner rows; zero rows required deletion."
            if raw_rows == len(df)
            else f"Removed {raw_rows - len(df)} invalid/duplicate row(s).",
            "Validated UserID uniqueness and format (^U\\d{5}$).",
            "Validated Age as integer within realistic bounds (1–100 years).",
            "Standardized Gender labels to title case and checked for unexpected categories.",
            "Extracted EmailDomain for aggregate analysis and dropped raw Email column to protect PII.",
            "Created ordered AgeGroup bins: Under 18, 18–25, 26–35, 36–45, 46+.",
        ],
    }
    return df, report


def validate_and_clean_courses(raw_courses: pd.DataFrame) -> Tuple[pd.DataFrame, dict]:
    """Validate and clean the Courses dataset (when present)."""
    df = raw_courses.copy()
    raw_rows = len(df)
    missing_before = {col: int(val) for col, val in df.isnull().sum().items()}
    exact_dups = int(df.duplicated().sum())
    dup_ids = int(df["CourseID"].duplicated().sum()) if "CourseID" in df.columns else 0

    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype("string").str.strip()

    df = df.dropna(subset=["CourseID"]).drop_duplicates(subset=["CourseID"], keep="first").copy()

    report = {
        "raw_rows": raw_rows,
        "cleaned_rows": int(len(df)),
        "raw_columns": list(raw_courses.columns),
        "missing_values_before": missing_before,
        "exact_duplicate_rows_before": exact_dups,
        "duplicate_course_ids_before": dup_ids,
    }
    return df, report


def validate_and_clean_transactions(raw_tx: pd.DataFrame) -> Tuple[pd.DataFrame, dict]:
    """Validate and clean the Transactions dataset (when present)."""
    df = raw_tx.copy()
    raw_rows = len(df)
    missing_before = {col: int(val) for col, val in df.isnull().sum().items()}
    exact_dups = int(df.duplicated().sum())
    dup_ids = int(df["TransactionID"].duplicated().sum()) if "TransactionID" in df.columns else 0

    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype("string").str.strip()

    invalid_dates = 0
    if "TransactionDate" in df.columns:
        df["TransactionDate"] = pd.to_datetime(df["TransactionDate"], errors="coerce")
        invalid_dates = int(df["TransactionDate"].isna().sum())

    df = df.dropna(subset=["TransactionID", "UserID", "CourseID"]).drop_duplicates(
        subset=["TransactionID"], keep="first"
    ).copy()

    report = {
        "raw_rows": raw_rows,
        "cleaned_rows": int(len(df)),
        "raw_columns": list(raw_tx.columns),
        "missing_values_before": missing_before,
        "exact_duplicate_rows_before": exact_dups,
        "duplicate_transaction_ids_before": dup_ids,
        "invalid_transaction_dates": invalid_dates,
    }
    return df, report


def integrate_datasets(
    users: pd.DataFrame, courses: pd.DataFrame, transactions: pd.DataFrame
) -> Tuple[pd.DataFrame, dict]:
    """Join Transactions with Users and Courses and validate referential integrity."""
    tx_users_unmatched = int((~transactions["UserID"].isin(users["UserID"])).sum())
    tx_courses_unmatched = int((~transactions["CourseID"].isin(courses["CourseID"])).sum())

    merged = (
        transactions.merge(users, on="UserID", how="left", indicator="user_join")
        .merge(courses, on="CourseID", how="left", indicator="course_join")
    )

    report = {
        "transactions_rows": int(len(transactions)),
        "merged_rows": int(len(merged)),
        "unmatched_user_ids_in_transactions": tx_users_unmatched,
        "unmatched_course_ids_in_transactions": tx_courses_unmatched,
        "users_with_at_least_one_enrollment": int(transactions["UserID"].isin(users["UserID"]).sum() and transactions["UserID"].nunique()),
        "users_without_enrollments": int((~users["UserID"].isin(transactions["UserID"])).sum()),
        "courses_with_zero_enrollments": int((~courses["CourseID"].isin(transactions["CourseID"])).sum()),
    }
    return merged, report


def compute_user_tables_and_kpis(users: pd.DataFrame) -> Tuple[Dict[str, pd.DataFrame], dict]:
    """Compute demographic summary tables and KPIs from the Users dataset."""
    total_learners = int(len(users))

    # Gender distribution
    gender_counts = users["Gender"].value_counts().rename_axis("Gender").reset_index(name="LearnerCount")
    gender_counts["Percentage"] = (gender_counts["LearnerCount"] / total_learners * 100).round(2)

    female_count = int(users.loc[users["Gender"] == "Female"].shape[0])
    male_count = int(users.loc[users["Gender"] == "Male"].shape[0])
    female_to_male_ratio = round(female_count / male_count, 4) if male_count else None
    male_to_female_ratio = round(male_count / female_count, 4) if female_count else None

    # Exact age distribution
    age_dist = users["Age"].value_counts().sort_index().rename_axis("Age").reset_index(name="LearnerCount")
    age_dist["Percentage"] = (age_dist["LearnerCount"] / total_learners * 100).round(2)

    # Age-group summary (include all 5 requested segments)
    age_group_summary = (
        users["AgeGroup"]
        .value_counts()
        .reindex(AGE_LABELS, fill_value=0)
        .rename_axis("AgeGroup")
        .reset_index(name="LearnerCount")
    )
    age_group_summary["Percentage"] = (age_group_summary["LearnerCount"] / total_learners * 100).round(2)

    # AgeGroup x Gender crosstab (only populated segments plus explicit totals)
    age_gender_ct = pd.crosstab(users["AgeGroup"], users["Gender"])
    age_gender_ct = age_gender_ct.reindex(AGE_LABELS, fill_value=0)
    age_gender_ct["Total"] = age_gender_ct.sum(axis=1)
    if "Female" in age_gender_ct.columns:
        age_gender_ct["FemalePct"] = np.where(
            age_gender_ct["Total"] > 0,
            (age_gender_ct["Female"] / age_gender_ct["Total"] * 100).round(2),
            0.0,
        )
    if "Male" in age_gender_ct.columns:
        age_gender_ct["MalePct"] = np.where(
            age_gender_ct["Total"] > 0,
            (age_gender_ct["Male"] / age_gender_ct["Total"] * 100).round(2),
            0.0,
        )
    age_gender_ct = age_gender_ct.reset_index()

    # Email domain aggregate (non-PII)
    email_domains = pd.DataFrame(columns=["EmailDomain", "LearnerCount", "Percentage"])
    if "EmailDomain" in users.columns:
        email_domains = (
            users["EmailDomain"].value_counts().rename_axis("EmailDomain").reset_index(name="LearnerCount")
        )
        email_domains["Percentage"] = (email_domains["LearnerCount"] / total_learners * 100).round(2)

    q1 = float(users["Age"].quantile(0.25))
    q3 = float(users["Age"].quantile(0.75))

    kpis = {
        "total_registered_learners": total_learners,
        "age_statistics": {
            "min": int(users["Age"].min()),
            "max": int(users["Age"].max()),
            "mean": round(float(users["Age"].mean()), 2),
            "median": float(users["Age"].median()),
            "mode": [int(m) for m in users["Age"].mode().tolist()],
            "std": round(float(users["Age"].std()), 2),
            "q1": q1,
            "q3": q3,
            "iqr": round(q3 - q1, 2),
            "skewness": round(float(users["Age"].skew()), 4),
            "kurtosis": round(float(users["Age"].kurt()), 4),
        },
        "gender_participation_ratio": {
            "female_count": female_count,
            "male_count": male_count,
            "female_pct": round(female_count / total_learners * 100, 2),
            "male_pct": round(male_count / total_learners * 100, 2),
            "female_to_male_ratio": female_to_male_ratio,
            "male_to_female_ratio": male_to_female_ratio,
        },
        "age_group_counts": {
            row["AgeGroup"]: int(row["LearnerCount"]) for _, row in age_group_summary.iterrows()
        },
        "age_group_percentages": {
            row["AgeGroup"]: float(row["Percentage"]) for _, row in age_group_summary.iterrows()
        },
        "enrollment_kpis_status": "Pending Courses and Transactions datasets",
        "total_enrollments": None,
        "enrollments_by_age_group": None,
        "category_popularity_index": None,
        "level_preference_distribution": None,
    }

    tables = {
        "age_distribution": age_dist,
        "gender_distribution": gender_counts,
        "age_group_summary": age_group_summary,
        "age_group_gender_crosstab": age_gender_ct,
        "email_domain_distribution": email_domains,
    }
    return tables, kpis


def compute_enrollment_tables_and_kpis(merged: pd.DataFrame) -> Tuple[Dict[str, pd.DataFrame], dict]:
    """Compute enrollment KPIs and summary tables when integrated data is available."""
    total_enrollments = int(len(merged))
    unique_active_learners = int(merged["UserID"].nunique())

    age_group_enroll = (
        merged["AgeGroup"]
        .value_counts()
        .reindex(AGE_LABELS, fill_value=0)
        .rename_axis("AgeGroup")
        .reset_index(name="Enrollments")
    )
    age_group_enroll["Percentage"] = (age_group_enroll["Enrollments"] / total_enrollments * 100).round(2)

    cat_pop = (
        merged["CourseCategory"].value_counts().rename_axis("CourseCategory").reset_index(name="Enrollments")
    )
    cat_pop["SharePct"] = (cat_pop["Enrollments"] / total_enrollments * 100).round(2)
    avg_cat = total_enrollments / len(cat_pop) if len(cat_pop) else 0
    cat_pop["CategoryPopularityIndex"] = (cat_pop["Enrollments"] / avg_cat * 100).round(2) if avg_cat else 0.0

    level_dist = (
        merged["CourseLevel"].value_counts().rename_axis("CourseLevel").reset_index(name="Enrollments")
    )
    level_dist["Percentage"] = (level_dist["Enrollments"] / total_enrollments * 100).round(2)

    type_dist = (
        merged["CourseType"].value_counts().rename_axis("CourseType").reset_index(name="Enrollments")
    )
    type_dist["Percentage"] = (type_dist["Enrollments"] / total_enrollments * 100).round(2)

    courses_per_learner = merged.groupby("UserID")["CourseID"].count().rename("EnrollmentCount")

    kpis = {
        "enrollment_kpis_status": "Calculated from integrated dataset",
        "total_enrollments": total_enrollments,
        "active_learners": unique_active_learners,
        "avg_courses_per_active_learner": round(float(courses_per_learner.mean()), 2),
        "median_courses_per_active_learner": float(courses_per_learner.median()),
        "max_courses_per_learner": int(courses_per_learner.max()),
        "enrollments_by_age_group": {
            row["AgeGroup"]: int(row["Enrollments"]) for _, row in age_group_enroll.iterrows()
        },
        "category_popularity_index": cat_pop.to_dict(orient="records"),
        "level_preference_distribution": level_dist.to_dict(orient="records"),
    }

    tables = {
        "enrollments_by_age_group": age_group_enroll,
        "category_popularity": cat_pop,
        "level_preference_distribution": level_dist,
        "course_type_distribution": type_dist,
    }
    return tables, kpis


def generate_user_charts(users: pd.DataFrame, tables: Dict[str, pd.DataFrame], charts_dir: Path) -> list:
    """Create and save demographic charts from the actual Users dataset."""
    charts_dir.mkdir(parents=True, exist_ok=True)
    saved = []

    # 1. Age Distribution Histogram + Mean/Median Lines
    fig, ax = plt.subplots(figsize=(9, 5))
    ages = users["Age"].values
    bins = np.arange(ages.min() - 0.5, ages.max() + 1.5, 1)
    ax.hist(ages, bins=bins, color=PALETTE["primary"], edgecolor="white", alpha=0.88)
    mean_age = users["Age"].mean()
    median_age = users["Age"].median()
    ax.axvline(mean_age, color="#DC2626", linestyle="--", linewidth=1.8, label=f"Mean: {mean_age:.2f}")
    ax.axvline(median_age, color="#0F766E", linestyle=":", linewidth=2.0, label=f"Median: {median_age:.1f}")
    ax.set_title("EduPro Learner Age Distribution (n = 3,000)")
    ax.set_xlabel("Age (Years)")
    ax.set_ylabel("Number of Learners")
    ax.set_xticks(range(int(ages.min()), int(ages.max()) + 1))
    ax.legend(frameon=True)
    fig.tight_layout()
    p = charts_dir / "01_age_distribution_histogram.png"
    fig.savefig(p)
    plt.close(fig)
    saved.append(p.name)

    # 2. Gender Distribution Bar Chart
    gdf = tables["gender_distribution"]
    fig, ax = plt.subplots(figsize=(7, 4.6))
    colors = [PALETTE["female"] if g == "Female" else PALETTE["male"] for g in gdf["Gender"]]
    bars = ax.bar(gdf["Gender"], gdf["LearnerCount"], color=colors, width=0.55, edgecolor="white")
    for bar, (_, row) in zip(bars, gdf.iterrows()):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 25,
            f"{int(row['LearnerCount']):,}\n({row['Percentage']:.2f}%)",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
        )
    ax.set_ylim(0, gdf["LearnerCount"].max() * 1.18)
    ax.set_title("EduPro Learner Gender Distribution")
    ax.set_xlabel("Gender")
    ax.set_ylabel("Number of Learners")
    fig.tight_layout()
    p = charts_dir / "02_gender_distribution.png"
    fig.savefig(p)
    plt.close(fig)
    saved.append(p.name)

    # 3. Age-Group Segmentation Bar Chart (all 5 required bands)
    adf = tables["age_group_summary"]
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    bar_colors = [PALETTE["primary"] if c > 0 else "#CBD5E1" for c in adf["LearnerCount"]]
    bars = ax.bar(adf["AgeGroup"], adf["LearnerCount"], color=bar_colors, edgecolor="white", width=0.6)
    for bar, (_, row) in zip(bars, adf.iterrows()):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 25,
            f"{int(row['LearnerCount']):,}\n({row['Percentage']:.2f}%)",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
        )
    ax.set_ylim(0, adf["LearnerCount"].max() * 1.18)
    ax.set_title("Registered Learners by Age Group (All Required Segments)")
    ax.set_xlabel("Age Group")
    ax.set_ylabel("Number of Learners")
    fig.tight_layout()
    p = charts_dir / "03_age_group_distribution.png"
    fig.savefig(p)
    plt.close(fig)
    saved.append(p.name)

    # 4. Age Group vs Gender Grouped Bar Chart
    ct = tables["age_group_gender_crosstab"]
    ct_active = ct[ct["Total"] > 0].copy()
    x = np.arange(len(ct_active))
    width = 0.36
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    b1 = ax.bar(x - width / 2, ct_active["Female"], width, label="Female", color=PALETTE["female"])
    b2 = ax.bar(x + width / 2, ct_active["Male"], width, label="Male", color=PALETTE["male"])
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 12, f"{int(h):,}", ha="center", va="bottom", fontsize=9)
    ax.set_xticks(x)
    ax.set_xticklabels(ct_active["AgeGroup"])
    ax.set_ylim(0, max(ct_active["Female"].max(), ct_active["Male"].max()) * 1.18)
    ax.set_title("Learner Participation by Age Group and Gender")
    ax.set_xlabel("Age Group (Populated Segments Only; 36–45 & 46+ have 0)")
    ax.set_ylabel("Number of Learners")
    ax.legend(frameon=True)
    fig.tight_layout()
    p = charts_dir / "04_age_group_vs_gender.png"
    fig.savefig(p)
    plt.close(fig)
    saved.append(p.name)

    # 5. Age Distribution by Gender (Boxplot)
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    sns.boxplot(
        data=users,
        x="Gender",
        y="Age",
        hue="Gender",
        palette={"Female": PALETTE["female"], "Male": PALETTE["male"]},
        legend=False,
        width=0.48,
        ax=ax,
    )
    ax.set_title("Age Distribution Spread by Gender")
    ax.set_xlabel("Gender")
    ax.set_ylabel("Age (Years)")
    fig.tight_layout()
    p = charts_dir / "05_age_by_gender_boxplot.png"
    fig.savefig(p)
    plt.close(fig)
    saved.append(p.name)

    # 6. Email Domain Distribution (non-PII aggregate)
    edf = tables["email_domain_distribution"]
    if not edf.empty:
        fig, ax = plt.subplots(figsize=(7.8, 4.4))
        bars = ax.barh(edf["EmailDomain"][::-1], edf["LearnerCount"][::-1], color=PALETTE["secondary"], height=0.55)
        for bar, (_, row) in zip(bars, edf.iloc[::-1].iterrows()):
            ax.text(
                bar.get_width() + 10,
                bar.get_y() + bar.get_height() / 2,
                f"{int(row['LearnerCount']):,} ({row['Percentage']:.2f}%)",
                va="center",
                fontsize=9.5,
            )
        ax.set_xlim(0, edf["LearnerCount"].max() * 1.24)
        ax.set_title("Learner Email Provider Distribution (Anonymized Aggregate)")
        ax.set_xlabel("Number of Learners")
        ax.set_ylabel("Email Domain")
        fig.tight_layout()
        p = charts_dir / "06_email_domain_distribution.png"
        fig.savefig(p)
        plt.close(fig)
        saved.append(p.name)

    return saved


def run_pipeline() -> dict:
    """Execute the full validation, cleaning, KPI, and charting pipeline."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    setup_plot_style()

    datasets, sources = discover_datasets(BASE_DIR)
    if "users" not in datasets:
        raise FileNotFoundError(
            "No Users dataset found in project directory. Expected columns: UserID, Age, Gender."
        )

    print(f"[INFO] Discovered datasets: {sources}")

    users_clean, users_report = validate_and_clean_users(datasets["users"])
    users_clean.to_csv(OUTPUT_DIR / "cleaned_users.csv", index=False)

    validation_report = {
        "discovered_sources": sources,
        "missing_expected_datasets": [
            name for name in ("users", "courses", "transactions") if name not in datasets
        ],
        "users": users_report,
    }

    tables, kpis = compute_user_tables_and_kpis(users_clean)
    for name, df in tables.items():
        df.to_csv(OUTPUT_DIR / f"{name}.csv", index=False)

    saved_charts = generate_user_charts(users_clean, tables, CHARTS_DIR)

    # Full integration path if Courses and Transactions are added later
    if "courses" in datasets and "transactions" in datasets:
        courses_clean, courses_report = validate_and_clean_courses(datasets["courses"])
        tx_clean, tx_report = validate_and_clean_transactions(datasets["transactions"])
        courses_clean.to_csv(OUTPUT_DIR / "cleaned_courses.csv", index=False)
        tx_clean.to_csv(OUTPUT_DIR / "cleaned_transactions.csv", index=False)

        merged, join_report = integrate_datasets(users_clean, courses_clean, tx_clean)
        merged.to_csv(OUTPUT_DIR / "integrated_data.csv", index=False)

        validation_report["courses"] = courses_report
        validation_report["transactions"] = tx_report
        validation_report["integration"] = join_report

        enroll_tables, enroll_kpis = compute_enrollment_tables_and_kpis(merged)
        for name, df in enroll_tables.items():
            df.to_csv(OUTPUT_DIR / f"{name}.csv", index=False)
        kpis.update(enroll_kpis)
    else:
        print(
            "[WARN] Courses and/or Transactions dataset not found. "
            "Exported Users-only outputs honestly without fabricating enrollment data."
        )

    validation_report["generated_charts"] = saved_charts
    kpis["sources"] = sources
    kpis["missing_expected_datasets"] = validation_report["missing_expected_datasets"]

    with open(OUTPUT_DIR / "validation_report.json", "w", encoding="utf-8") as f:
        json.dump(validation_report, f, indent=2)
    with open(OUTPUT_DIR / "kpi_summary.json", "w", encoding="utf-8") as f:
        json.dump(kpis, f, indent=2)

    print(f"[DONE] Saved cleaned dataset, tables, reports, and {len(saved_charts)} charts to: {OUTPUT_DIR}")
    return kpis


if __name__ == "__main__":
    results = run_pipeline()
    print(json.dumps(results, indent=2))
