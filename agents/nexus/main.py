
import io
import os
import re
import json
import zipfile
import secrets
from collections import Counter
from datetime import datetime

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.io as pio

from fastapi import (
    FastAPI,
    File,
    Form,
    HTTPException,
    UploadFile,
    Depends,
    Header,
)
from fastapi.responses import JSONResponse, StreamingResponse

from cleaning import detect_cleaning_issues, apply_cleaning


# ==================================================
# CONFIGURATION
# ==================================================

APP_VERSION = "3.5.0"

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_ROWS = 100_000
MAX_COLUMNS = 100
MAX_CELLS = 2_000_000

MAX_CATEGORIES = 20
MAX_TREND_PERIODS = 100
MAX_CHART_POINTS = 10_000
MAX_ANOMALIES_PER_COLUMN = 20

MAX_XLSX_UNCOMPRESSED = 100 * 1024 * 1024
MAX_XLSX_FILES = 2_000
MAX_COMPRESSION_RATIO = 100


# ==================================================
# SECURITY CONFIGURATION
# ==================================================

API_KEY = os.getenv("MARKETMIND_API_KEY")


def verify_api_key(
    authorization: str = Header(default=None),
):
    if not API_KEY:
        raise HTTPException(
            status_code=503,
            detail="API authentication is not configured.",
        )

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid authentication credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    provided_key = authorization[len("Bearer "):]

    if not provided_key:
        raise HTTPException(
            status_code=401,
            detail="Missing authentication credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not secrets.compare_digest(provided_key, API_KEY):
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return True


# ==================================================
# FASTAPI APPLICATION
# ==================================================

app = FastAPI(
    title="MarketMind AI - NEXUS",
    description=(
        "Data Intelligence Agent with Analytics, Visualizations, "
        "Anomaly Detection and Data Cleaning"
    ),
    version=APP_VERSION,
)


# ==================================================
# GENERAL HELPERS
# ==================================================

def safe_number(value):
    if value is None:
        return None

    try:
        number = float(value)

        if not np.isfinite(number):
            return None

        if number.is_integer():
            return int(number)

        return number

    except (TypeError, ValueError, OverflowError):
        return None


def safe_value(value):
    if value is None:
        return None

    if isinstance(value, (pd.Timestamp, datetime)):
        return value.isoformat()

    if isinstance(value, np.integer):
        return int(value)

    if isinstance(value, np.floating):
        return safe_number(value)

    if isinstance(value, np.bool_):
        return bool(value)

    try:
        missing = pd.isna(value)

        if isinstance(missing, (bool, np.bool_)) and missing:
            return None

    except (TypeError, ValueError):
        pass

    return value


def is_numeric_column(series):
    return pd.api.types.is_numeric_dtype(series)


def get_numeric_columns(df):
    return [
        col for col in df.columns
        if is_numeric_column(df[col])
        and not pd.api.types.is_bool_dtype(df[col])
    ]


# ==================================================
# DATE DETECTION
# ==================================================

def detect_date_columns(df):
    detected = []

    keywords = [
        "date",
        "time",
        "timestamp",
        "created",
        "updated",
        "transaction",
        "order",
        "purchase",
    ]

    for col in df.columns:

        if not (
            pd.api.types.is_object_dtype(df[col])
            or pd.api.types.is_string_dtype(df[col])
        ):
            continue

        name = str(col).lower()

        if not any(word in name for word in keywords):
            continue

        try:
            parsed = pd.to_datetime(
                df[col],
                errors="coerce",
                format="mixed",
            )

            if parsed.notna().mean() >= 0.5:
                df[col] = parsed
                detected.append(str(col))

        except Exception:
            continue

    return detected


# ==================================================
# NUMERICAL ANALYSIS
# ==================================================

def analyze_numerical_columns(df):
    results = {}

    for col in get_numeric_columns(df):

        values = pd.to_numeric(
            df[col],
            errors="coerce",
        ).replace([np.inf, -np.inf], np.nan).dropna()

        if values.empty:
            continue

        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        iqr = q3 - q1

        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        outliers = values[
            (values < lower) | (values > upper)
        ]

        modes = values.mode()

        results[str(col)] = {
            "count": int(values.count()),
            "mean": safe_number(values.mean()),
            "median": safe_number(values.median()),
            "mode": (
                safe_number(modes.iloc[0])
                if not modes.empty else None
            ),
            "standard_deviation": safe_number(values.std()),
            "minimum": safe_number(values.min()),
            "q1": safe_number(q1),
            "q3": safe_number(q3),
            "maximum": safe_number(values.max()),
            "outlier_count": int(len(outliers)),
        }

    return results


# ==================================================
# CATEGORICAL ANALYSIS
# ==================================================

def analyze_categorical_columns(df):
    results = {}
    numeric_columns = get_numeric_columns(df)

    for col in df.columns:

        if col in numeric_columns:
            continue

        if pd.api.types.is_datetime64_any_dtype(df[col]):
            continue

        if not (
            pd.api.types.is_object_dtype(df[col])
            or pd.api.types.is_string_dtype(df[col])
            or isinstance(df[col].dtype, pd.CategoricalDtype)
            or pd.api.types.is_bool_dtype(df[col])
        ):
            continue

        values = df[col].fillna("(Missing)").astype(str)
        frequency = values.value_counts().head(5)

        results[str(col)] = {
            "unique_values": int(values.nunique()),
            "top_values": [
                {
                    "value": str(value),
                    "count": int(count),
                }
                for value, count in frequency.items()
            ],
        }

    return results


# ==================================================
# BUSINESS PERFORMANCE ANALYSIS
# ==================================================

def analyze_business_performance(df):
    results = {}
    numeric_columns = get_numeric_columns(df)

    metric_columns = [
        col for col in numeric_columns
        if any(
            word in str(col).lower()
            for word in ["sales", "revenue", "profit"]
        )
    ]

    categorical_columns = [
        col for col in df.columns
        if col not in numeric_columns
        and not pd.api.types.is_datetime64_any_dtype(df[col])
        and (
            pd.api.types.is_object_dtype(df[col])
            or pd.api.types.is_string_dtype(df[col])
            or isinstance(df[col].dtype, pd.CategoricalDtype)
            or pd.api.types.is_bool_dtype(df[col])
        )
    ]

    for col in categorical_columns:

        category_values = df[col].fillna("(Missing)").astype(str)

        grouped = df.groupby(
            category_values,
            sort=False,
            dropna=False,
        )

        category_results = []

        for category, group in grouped:

            metrics = {}

            for metric in numeric_columns:

                values = pd.to_numeric(
                    group[metric],
                    errors="coerce",
                ).dropna()

                metrics[str(metric)] = {
                    "count": int(values.count()),
                    "sum": (
                        safe_number(values.sum())
                        if not values.empty else None
                    ),
                    "mean": (
                        safe_number(values.mean())
                        if not values.empty else None
                    ),
                }

            category_results.append({
                "category": str(category),
                "row_count": int(len(group)),
                "metrics": metrics,
            })

        category_results.sort(
            key=lambda item: item["row_count"],
            reverse=True,
        )

        highest_performance = {}

        for metric in metric_columns:

            valid = [
                item for item in category_results
                if item["metrics"][str(metric)]["sum"] is not None
            ]

            if valid:

                best = max(
                    valid,
                    key=lambda item: item["metrics"][str(metric)]["sum"],
                )

                highest_performance[str(metric)] = {
                    "category": best["category"],
                    "total": best["metrics"][str(metric)]["sum"],
                }

        results[str(col)] = {
            "top_categories": category_results[:MAX_CATEGORIES],
            "highest_performance": highest_performance,
        }

    return results


# ==================================================
# DATE ANALYSIS
# ==================================================

def analyze_dates(df):
    results = {}

    date_columns = [
        col for col in df.columns
        if pd.api.types.is_datetime64_any_dtype(df[col])
    ]

    numeric_columns = get_numeric_columns(df)

    for col in date_columns:

        valid_dates = df[col].dropna()

        if valid_dates.empty:
            continue

        date_range = (
            valid_dates.max() - valid_dates.min()
        ).days

        frequency = "D" if date_range <= 90 else "MS"

        trend_df = df[[col] + numeric_columns].copy()
        trend_df = trend_df.dropna(subset=[col])

        if frequency == "MS":
            trend_df[col] = (
                trend_df[col].dt.to_period("M").dt.to_timestamp()
            )

        trend_df = trend_df.set_index(col)

        trends = []

        for metric in numeric_columns:

            grouped = trend_df[metric].resample(frequency)

            sums = grouped.sum(min_count=1)
            means = grouped.mean()

            metric_trends = []

            for period in sums.index:

                metric_trends.append({
                    "period": period.isoformat(),
                    "sum": safe_number(sums.loc[period]),
                    "mean": safe_number(means.loc[period]),
                })

            trends.append({
                "metric": str(metric),
                "values": metric_trends[-MAX_TREND_PERIODS:],
            })

        results[str(col)] = {
            "minimum_date": valid_dates.min().isoformat(),
            "maximum_date": valid_dates.max().isoformat(),
            "date_range_days": int(date_range),
            "trend_frequency": (
                "daily" if frequency == "D" else "monthly"
            ),
            "trends": trends,
        }

    return results


# ==================================================
# CORRELATION ANALYSIS
# ==================================================

def analyze_correlations(df):
    numeric_columns = get_numeric_columns(df)

    if len(numeric_columns) < 2:
        return {
            "available": False,
            "message": "At least two numerical columns are required.",
        }

    correlation = df[numeric_columns].corr(method="pearson")

    matrix = {}

    for row in correlation.index:

        matrix[str(row)] = {}

        for col in correlation.columns:

            matrix[str(row)][str(col)] = safe_number(
                correlation.loc[row, col]
            )

    return {
        "available": True,
        "method": "Pearson",
        "matrix": matrix,
        "note": "Correlation does not imply causation.",
    }


# ==================================================
# DATA QUALITY
# ==================================================

def analyze_data_quality(df):
    missing_by_column = {}

    for col in df.columns:

        missing_by_column[str(col)] = {
            "missing_count": int(df[col].isna().sum()),
            "missing_percentage": safe_number(
                df[col].isna().mean() * 100
            ),
        }

    return {
        "missing_by_column": missing_by_column,
        "total_missing_values": int(df.isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
    }


# ==================================================
# CLEANING RECOMMENDATIONS
# ==================================================

def analyze_cleaning_recommendations(df):
    recommendations = []

    for col in df.columns:

        missing_count = int(df[col].isna().sum())

        if missing_count == 0:
            continue

        total_rows = len(df)

        if total_rows == 0:
            continue

        percentage = missing_count / total_rows * 100

        valid_values = df[col].dropna()
        valid_count = len(valid_values)

        severity = (
            "High" if percentage >= 20
            else "Medium" if percentage >= 5
            else "Low"
        )

        confidence = "Medium"

        reason = (
            "Some records do not contain a value in this column."
        )

        impact = (
            "Missing values may affect summaries and downstream analysis."
        )

        if pd.api.types.is_datetime64_any_dtype(df[col]):

            method = (
                "Investigate missing dates before filling. "
                "Check whether dates were never recorded or are unavailable."
            )

            confidence = "High"

            reason = (
                "Missing dates may represent incomplete business events."
            )

            impact = (
                "Filling incorrect dates can distort time-series analysis, "
                "forecasting and event sequences."
            )

        elif percentage > 50:

            method = (
                "Review this column before imputation. "
                "Consider whether the column should be retained."
            )

            confidence = "High"

            reason = (
                "More than half of the column's records are missing."
            )

            impact = (
                "Imputation may introduce substantial bias when "
                "most of the original values are unavailable."
            )

        elif is_numeric_column(df[col]):

            if valid_count < 5:

                method = (
                    "Investigate the available values before "
                    "choosing an imputation strategy."
                )

                confidence = "Low"

                reason = (
                    "Too few valid numeric observations are available "
                    "for a reliable statistical recommendation."
                )

                impact = (
                    "Mean or median estimates may be unreliable "
                    "with very few observations."
                )

            else:

                skewness = valid_values.skew()

                if pd.isna(skewness):

                    method = (
                        "Review the numeric distribution before filling."
                    )

                    confidence = "Low"

                    reason = (
                        "The distribution could not be assessed reliably."
                    )

                    impact = (
                        "An unsuitable imputation method may distort "
                        "numeric statistics."
                    )

                elif abs(skewness) >= 1:

                    method = "Median imputation"
                    confidence = "High"

                    reason = (
                        "The numeric distribution is strongly skewed."
                    )

                    impact = (
                        "Median imputation is generally less sensitive "
                        "to extreme values than mean imputation."
                    )

                else:

                    method = "Mean imputation"
                    confidence = "Medium"

                    reason = (
                        "The numeric distribution is relatively balanced."
                    )

                    impact = (
                        "Mean imputation may help preserve the overall "
                        "average, but can still reduce natural variation."
                    )

        else:

            if valid_count == 0:

                method = (
                    "Review this column. No valid values are available "
                    "to determine an appropriate replacement."
                )

                confidence = "Low"

                reason = "The entire column is missing."

                impact = (
                    "There is no observed information available "
                    "to support an imputation decision."
                )

            else:

                frequencies = valid_values.value_counts(
                    normalize=True,
                    dropna=True,
                )

                dominant_percentage = (
                    float(frequencies.iloc[0]) * 100
                    if not frequencies.empty else 0
                )

                if dominant_percentage >= 50:

                    method = (
                        "Consider mode imputation after reviewing "
                        "the dominant category."
                    )

                    confidence = "Medium"

                    reason = (
                        "One category represents at least half "
                        "of the available observations."
                    )

                    impact = (
                        "Mode imputation may increase the frequency "
                        "of the dominant category."
                    )

                else:

                    method = (
                        "Consider an Unknown category or "
                        "investigate the missing records."
                    )

                    confidence = "Medium"

                    reason = (
                        "No single category dominates the available data."
                    )

                    impact = (
                        "Replacing missing values with the mode may "
                        "artificially change category frequencies."
                    )

        recommendations.append({
            "type": "Missing values",
            "column": str(col),
            "count": missing_count,
            "percentage": safe_number(percentage),
            "severity": severity,
            "recommendation": method,
            "reason": reason,
            "impact_assessment": impact,
            "recommendation_confidence": confidence,
            "valid_value_count": valid_count,
        })

    duplicate_count = int(df.duplicated().sum())

    if duplicate_count:

        percentage = duplicate_count / len(df) * 100

        recommendations.append({
            "type": "Duplicate rows",
            "column": None,
            "count": duplicate_count,
            "percentage": safe_number(percentage),
            "severity": "High" if percentage >= 5 else "Medium",
            "recommendation": (
                "Review duplicate records and remove only confirmed duplicates."
            ),
            "reason": "Identical rows may represent repeated records.",
            "impact_assessment": (
                "Duplicates can inflate totals, counts, "
                "and business performance metrics."
            ),
        })

    # ADVANCED OUTLIER INTELLIGENCE

    for col in get_numeric_columns(df):

        numeric_series = pd.to_numeric(
            df[col],
            errors="coerce",
        ).replace([np.inf, -np.inf], np.nan)

        values = numeric_series.dropna()

        if len(values) < 4:
            continue

        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        median = values.median()
        iqr = q3 - q1

        if not np.isfinite(iqr) or iqr <= 0:
            continue

        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        outlier_mask = (
            (values < lower) | (values > upper)
        )

        outliers = values[outlier_mask]

        if outliers.empty:
            continue

        percentage = len(outliers) / len(values) * 100

        anomaly_details = []

        severity_counts = {
            "Critical": 0,
            "High": 0,
            "Medium": 0,
            "Low": 0,
        }

        outlier_positions = np.flatnonzero(
            (
                (numeric_series < lower)
                | (numeric_series > upper)
            ).to_numpy()
        )

        for position in outlier_positions:

            row_position = int(position) + 1
            index = numeric_series.index[position]
            value = numeric_series.iloc[position]

            deviation = abs(value - median) / iqr

            if deviation >= 6:
                severity = "Critical"
            elif deviation >= 4:
                severity = "High"
            elif deviation >= 2.5:
                severity = "Medium"
            else:
                severity = "Low"

            severity_counts[severity] += 1

            direction = (
                "above the upper boundary"
                if value > upper
                else "below the lower boundary"
            )

            if len(anomaly_details) < MAX_ANOMALIES_PER_COLUMN:

                anomaly_details.append({
                    "row_number": row_position,
                    "index": str(index),
                    "value": safe_number(value),
                    "severity": severity,
                    "direction": direction,
                    "distance_from_median_iqr": safe_number(
                        deviation
                    ),
                    "explanation": (
                        f"Value is {direction} of the "
                        "1.5 × IQR statistical boundary."
                    ),
                })

        if severity_counts["Critical"]:
            overall_severity = "Critical"
        elif severity_counts["High"]:
            overall_severity = "High"
        elif severity_counts["Medium"]:
            overall_severity = "Medium"
        else:
            overall_severity = "Low"

        recommendations.append({
            "type": "Potential outliers",
            "column": str(col),
            "count": int(len(outliers)),
            "percentage": safe_number(percentage),
            "severity": overall_severity,
            "detection_method": "Interquartile Range (IQR)",
            "statistical_boundaries": {
                "lower": safe_number(lower),
                "upper": safe_number(upper),
                "q1": safe_number(q1),
                "q3": safe_number(q3),
                "median": safe_number(median),
                "iqr": safe_number(iqr),
            },
            "severity_breakdown": severity_counts,
            "anomalies": anomaly_details,
            "anomalies_truncated": (
                len(outliers) > MAX_ANOMALIES_PER_COLUMN
            ),
            "recommendation": (
                "Investigate unusual values and verify their "
                "business context before taking action. "
                "Do not automatically delete them."
            ),
            "reason": (
                "Values fall outside the statistical "
                "1.5 × IQR boundaries."
            ),
            "impact_assessment": (
                "Extreme values may influence averages, "
                "correlations, forecasts and model training. "
                "Some unusual values may also represent "
                "legitimate business events."
            ),
        })

    # TEXT QUALITY

    for col in df.columns:

        if not (
            pd.api.types.is_object_dtype(df[col])
            or pd.api.types.is_string_dtype(df[col])
        ):
            continue

        values = df[col].dropna().astype(str)

        if values.empty:
            continue

        whitespace_count = int(
            (values != values.str.strip()).sum()
        )

        if whitespace_count:

            recommendations.append({
                "type": "Extra whitespace",
                "column": str(col),
                "count": whitespace_count,
                "percentage": safe_number(
                    whitespace_count / len(values) * 100
                ),
                "severity": "Low",
                "recommendation": (
                    "Trim leading and trailing whitespace."
                ),
                "reason": (
                    "Extra spaces can make identical labels "
                    "appear as different categories."
                ),
                "impact_assessment": (
                    "Category counts and grouping results may become inaccurate."
                ),
            })

        normalized = values.str.strip().str.casefold()

        variants = pd.DataFrame({
            "original": values,
            "normalized": normalized,
        }).groupby("normalized")["original"].nunique()

        inconsistent_count = int((variants > 1).sum())

        if inconsistent_count:

            recommendations.append({
                "type": "Inconsistent category formatting",
                "column": str(col),
                "count": inconsistent_count,
                "percentage": None,
                "severity": "Low",
                "recommendation": (
                    "Review capitalization and spelling variations "
                    "before standardizing category labels."
                ),
                "reason": (
                    "Labels may differ only by capitalization "
                    "or surrounding spaces."
                ),
                "impact_assessment": (
                    "The same category may be counted separately "
                    "in business summaries."
                ),
            })

    severity_counts = Counter(
        item["severity"] for item in recommendations
    )

    return {
        "total_recommendations": len(recommendations),
        "severity_summary": {
            "critical": severity_counts.get("Critical", 0),
            "high": severity_counts.get("High", 0),
            "medium": severity_counts.get("Medium", 0),
            "low": severity_counts.get("Low", 0),
        },
        "original_data_modified": False,
        "recommendations": recommendations,
        "note": (
            "These are suggestions only. NEXUS does not "
            "automatically modify uploaded data."
        ),
    }


# ==================================================
# AUTOMATIC INSIGHTS
# ==================================================

def generate_insights(
    df,
    quality,
    numerical,
    business,
    dates,
    correlations,
):
    insights = []

    if quality["total_missing_values"]:
        insights.append(
            f"Dataset contains {quality['total_missing_values']} missing values."
        )

    if quality["duplicate_rows"]:
        insights.append(
            f"Dataset contains {quality['duplicate_rows']} duplicate rows."
        )

    for col, stats in numerical.items():

        if stats["outlier_count"]:
            insights.append(
                f"{stats['outlier_count']} potential outliers detected in {col}."
            )

    if dates:
        insights.append(
            "Date columns were detected and time-based trends were analyzed."
        )

    if correlations.get("available"):
        insights.append(
            "Correlation analysis is available for numerical columns."
        )

    for category_column, data in business.items():

        for metric, best in data["highest_performance"].items():

            insights.append(
                f"{best['category']} has the highest total "
                f"{metric} within {category_column}."
            )

    if not insights:
        insights.append(
            "No major data quality issues were identified."
        )

    return insights


# ==================================================
# VISUALIZATION ENGINE
# ==================================================

def generate_visualizations(df):
    charts = []

    numeric_columns = get_numeric_columns(df)

    preferred_metrics = [
        col for col in numeric_columns
        if any(
            word in str(col).lower()
            for word in ["sales", "revenue", "profit"]
        )
    ]

    selected_metrics = preferred_metrics or numeric_columns

    def save_chart(chart_id, title, chart_type, figure):

        charts.append({
            "id": chart_id,
            "title": title,
            "chart_type": chart_type,
            "figure": json.loads(
                pio.to_json(figure, validate=True)
            ),
        })

    categorical_columns = [
        col for col in df.columns
        if col not in numeric_columns
        and not pd.api.types.is_datetime64_any_dtype(df[col])
        and (
            pd.api.types.is_object_dtype(df[col])
            or pd.api.types.is_string_dtype(df[col])
            or isinstance(df[col].dtype, pd.CategoricalDtype)
            or pd.api.types.is_bool_dtype(df[col])
        )
        and df[col].nunique(dropna=False) <= 1000
    ]

    # CATEGORY BAR CHARTS

    for category_col in categorical_columns[:3]:

        for metric_col in selected_metrics[:1]:

            chart_data = pd.DataFrame({
                "Category": (
                    df[category_col].fillna("(Missing)").astype(str)
                ),
                "Value": pd.to_numeric(
                    df[metric_col],
                    errors="coerce",
                ),
            })

            chart_data = (
                chart_data.groupby("Category")["Value"]
                .sum(min_count=1)
                .dropna()
                .sort_values(ascending=False)
                .head(15)
                .reset_index()
            )

            if not chart_data.empty:

                fig = px.bar(
                    chart_data,
                    x="Category",
                    y="Value",
                    title=f"{metric_col} by {category_col}",
                    labels={"Value": metric_col},
                )

                save_chart(
                    f"category_{len(charts) + 1}",
                    f"{metric_col} by {category_col}",
                    "bar",
                    fig,
                )

    # TIME-SERIES CHARTS

    date_columns = [
        col for col in df.columns
        if pd.api.types.is_datetime64_any_dtype(df[col])
    ]

    for date_col in date_columns[:1]:

        valid_dates = df[date_col].dropna()

        if valid_dates.empty:
            continue

        date_range = (
            valid_dates.max() - valid_dates.min()
        ).days

        frequency = "D" if date_range <= 90 else "MS"

        for metric_col in selected_metrics[:3]:

            trend_data = df[
                [date_col, metric_col]
            ].copy()

            trend_data[metric_col] = pd.to_numeric(
                trend_data[metric_col],
                errors="coerce",
            )

            trend_data = trend_data.dropna(
                subset=[date_col]
            )

            trend_data = (
                trend_data.set_index(date_col)[metric_col]
                .resample(frequency)
                .sum(min_count=1)
                .dropna()
                .tail(MAX_TREND_PERIODS)
                .reset_index()
            )

            if not trend_data.empty:

                fig = px.line(
                    trend_data,
                    x=date_col,
                    y=metric_col,
                    markers=True,
                    title=f"{metric_col} over time",
                )

                save_chart(
                    f"trend_{len(charts) + 1}",
                    f"{metric_col} over time",
                    "line",
                    fig,
                )

    # HISTOGRAMS

    for metric_col in numeric_columns[:3]:

        values = pd.to_numeric(
            df[metric_col],
            errors="coerce",
        ).dropna()

        if values.empty:
            continue

        if len(values) > MAX_CHART_POINTS:

            values = values.sample(
                n=MAX_CHART_POINTS,
                random_state=42,
            )

        fig = px.histogram(
            x=values,
            nbins=30,
            title=f"Distribution of {metric_col}",
            labels={"x": metric_col},
        )

        save_chart(
            f"distribution_{len(charts) + 1}",
            f"Distribution of {metric_col}",
            "histogram",
            fig,
        )

    # CORRELATION HEATMAP

    if len(numeric_columns) >= 2:

        correlation = df[numeric_columns].corr(
            method="pearson"
        )

        if not correlation.empty:

            fig = px.imshow(
                correlation,
                text_auto=".2f",
                color_continuous_scale="RdBu_r",
                zmin=-1,
                zmax=1,
                title="Numerical Correlation Heatmap",
            )

            save_chart(
                "correlation_heatmap",
                "Numerical Correlation Heatmap",
                "heatmap",
                fig,
            )

    return {
        "total_charts": len(charts),
        "charts": charts,
    }


# ==================================================
# ANOMALY DETECTION
# ==================================================

def detect_anomalies(df):
    anomalies = []

    numeric_columns = get_numeric_columns(df)

    # INDIVIDUAL NUMERICAL OUTLIERS

    for column in numeric_columns:

        original_values = pd.to_numeric(
            df[column],
            errors="coerce",
        ).replace([np.inf, -np.inf], np.nan)

        values = original_values.dropna()

        if len(values) < 5:
            continue

        q1 = float(values.quantile(0.25))
        q3 = float(values.quantile(0.75))

        iqr = q3 - q1

        if not np.isfinite(iqr) or iqr <= 0:
            continue

        median = float(values.median())

        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        unusual_positions = np.flatnonzero(
            (
                (original_values < lower_bound)
                | (original_values > upper_bound)
            ).fillna(False).to_numpy()
        )

        unusual_positions = sorted(
            unusual_positions,
            key=lambda position: abs(
                float(original_values.iloc[position]) - median
            ),
            reverse=True,
        )[:MAX_ANOMALIES_PER_COLUMN]

        for position in unusual_positions:

            value = float(original_values.iloc[position])

            deviation_ratio = abs(value - median) / iqr

            if deviation_ratio >= 6:
                severity = "Critical"
            elif deviation_ratio >= 4:
                severity = "High"
            elif deviation_ratio >= 2.5:
                severity = "Medium"
            else:
                severity = "Low"

            direction = (
                "unusually high"
                if value > upper_bound
                else "unusually low"
            )

            anomalies.append({
                "type": "statistical_outlier",
                "column": str(column),
                "row_index": int(position),
                "original_index": safe_value(df.index[position]),
                "value": safe_value(value),
                "median": safe_value(median),
                "lower_bound": safe_value(lower_bound),
                "upper_bound": safe_value(upper_bound),
                "severity": severity,
                "explanation": (
                    f"{column} contains an {direction} value "
                    "compared with the column's overall distribution."
                ),
            })

    # BUSINESS METRIC PERIOD DROPS

    date_columns = [
        col for col in df.columns
        if pd.api.types.is_datetime64_any_dtype(df[col])
    ]

    business_metrics = [
        col for col in numeric_columns
        if any(
            word in str(col).lower()
            for word in ["sales", "revenue", "profit"]
        )
    ]

    group_columns = [
        col for col in df.columns
        if col not in date_columns
        and col not in numeric_columns
        and (
            pd.api.types.is_object_dtype(df[col])
            or pd.api.types.is_string_dtype(df[col])
            or isinstance(df[col].dtype, pd.CategoricalDtype)
        )
        and df[col].nunique(dropna=True) > 1
    ]

    if not group_columns:

        for date_column in date_columns[:1]:

            valid_dates = df[date_column].dropna()

            if valid_dates.nunique() < 3:
                continue

            date_range = (
                valid_dates.max() - valid_dates.min()
            ).days

            frequency = "D" if date_range <= 90 else "MS"

            for metric_column in business_metrics[:5]:

                trend_data = df[
                    [date_column, metric_column]
                ].copy()

                trend_data[metric_column] = pd.to_numeric(
                    trend_data[metric_column],
                    errors="coerce",
                ).replace([np.inf, -np.inf], np.nan)

                trend_data = trend_data.dropna(
                    subset=[date_column, metric_column]
                )

                if trend_data.empty:
                    continue

                period_totals = (
                    trend_data.set_index(date_column)[metric_column]
                    .resample(frequency)
                    .sum(min_count=1)
                )

                percentage_changes = (
                    period_totals.pct_change(fill_method=None) * 100
                )

                for position in range(1, len(period_totals)):

                    previous_period = period_totals.index[position - 1]
                    period = period_totals.index[position]

                    previous_value = period_totals.iloc[position - 1]
                    current_value = period_totals.iloc[position]

                    if (
                        pd.isna(previous_value)
                        or pd.isna(current_value)
                    ):
                        continue

                    if (
                        not np.isfinite(previous_value)
                        or not np.isfinite(current_value)
                    ):
                        continue

                    if previous_value <= 0:
                        continue

                    percentage_change = percentage_changes.iloc[position]

                    if (
                        pd.isna(percentage_change)
                        or percentage_change > -20
                    ):
                        continue

                    if percentage_change <= -70:
                        severity = "Critical"
                    elif percentage_change <= -50:
                        severity = "High"
                    elif percentage_change <= -30:
                        severity = "Medium"
                    else:
                        severity = "Low"

                    anomalies.append({
                        "type": "business_metric_drop",
                        "column": str(metric_column),
                        "period": period.isoformat(),
                        "previous_period": previous_period.isoformat(),
                        "value": safe_value(current_value),
                        "previous_value": safe_value(previous_value),
                        "change_percentage": safe_number(
                            percentage_change
                        ),
                        "severity": severity,
                        "explanation": (
                            f"{metric_column} decreased by "
                            f"{abs(float(percentage_change)):.1f}% "
                            "compared with the immediately preceding period."
                        ),
                    })

                    if sum(
                        1 for item in anomalies
                        if item["type"] == "business_metric_drop"
                        and item["column"] == str(metric_column)
                    ) >= MAX_ANOMALIES_PER_COLUMN:
                        break

    severity_summary = {
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0,
    }

    for anomaly in anomalies:
        severity_summary[anomaly["severity"].lower()] += 1

    return {
        "total_anomalies": len(anomalies),
        "severity_summary": severity_summary,
        "methods": [
            "Interquartile Range (IQR)",
            "Consecutive-period business metric drop detection",
        ],
        "anomalies": anomalies,
        "interpretation": (
            "Anomalies are unusual observations that may deserve investigation. "
            "They are not automatically errors or fraud. Business metric drops "
            "are skipped when multiple categorical groups make aggregate "
            "comparisons unreliable."
        ),
    }


# ==================================================
# COMPLETE DATASET ANALYSIS
# ==================================================

def analyze_dataset(df):
    df = df.copy(deep=True)

    detected_dates = detect_date_columns(df)

    quality = analyze_data_quality(df)
    numerical = analyze_numerical_columns(df)
    categorical = analyze_categorical_columns(df)
    business = analyze_business_performance(df)
    dates = analyze_dates(df)
    correlations = analyze_correlations(df)

    cleaning = analyze_cleaning_recommendations(df)

    insights = generate_insights(
        df,
        quality,
        numerical,
        business,
        dates,
        correlations,
    )

    visualizations = generate_visualizations(df)
    anomalies = detect_anomalies(df)

    return {
        "dataset_overview": {
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1]),
            "column_names": [str(col) for col in df.columns],
            "numerical_columns": [
                str(col) for col in get_numeric_columns(df)
            ],
            "date_columns_detected": detected_dates,
        },
        "data_quality": quality,
        "numerical_analysis": numerical,
        "categorical_analysis": categorical,
        "business_analysis": business,
        "date_analysis": dates,
        "correlation_analysis": correlations,
        "cleaning_recommendations": cleaning,
        "automatic_insights": insights,
        "visualizations": visualizations,
        "anomaly_detection": anomalies,
    }


# ==================================================
# UPLOAD VALIDATION
# ==================================================

def validate_xlsx(content):
    buffer = io.BytesIO(content)

    if not zipfile.is_zipfile(buffer):
        raise HTTPException(
            status_code=400,
            detail="Invalid Excel file.",
        )

    buffer.seek(0)

    try:

        with zipfile.ZipFile(buffer) as archive:

            entries = archive.infolist()

            if len(entries) > MAX_XLSX_FILES:
                raise HTTPException(
                    status_code=400,
                    detail="Excel file contains too many internal files.",
                )

            total_size = sum(
                item.file_size for item in entries
            )

            if total_size > MAX_XLSX_UNCOMPRESSED:
                raise HTTPException(
                    status_code=400,
                    detail="Excel file expands beyond the allowed size.",
                )

            for item in entries:

                if item.file_size > 0:

                    ratio = (
                        item.file_size / max(item.compress_size, 1)
                    )

                    if ratio > MAX_COMPRESSION_RATIO:
                        raise HTTPException(
                            status_code=400,
                            detail=(
                                "Excel file has a suspicious "
                                "compression ratio."
                            ),
                        )

    except zipfile.BadZipFile:

        raise HTTPException(
            status_code=400,
            detail="Invalid Excel archive.",
        )


def validate_dataframe(df):

    if df.empty:
        raise HTTPException(
            status_code=400,
            detail="Uploaded dataset contains no data rows.",
        )

    if len(df.columns) == 0:
        raise HTTPException(
            status_code=400,
            detail="Uploaded dataset contains no columns.",
        )

    if len(df) > MAX_ROWS:
        raise HTTPException(
            status_code=400,
            detail=f"Dataset exceeds the {MAX_ROWS} row limit.",
        )

    if len(df.columns) > MAX_COLUMNS:
        raise HTTPException(
            status_code=400,
            detail=f"Dataset exceeds the {MAX_COLUMNS} column limit.",
        )

    if len(df) * len(df.columns) > MAX_CELLS:
        raise HTTPException(
            status_code=400,
            detail="Dataset exceeds the maximum cell limit.",
        )

    if df.columns.duplicated().any():
        raise HTTPException(
            status_code=400,
            detail="Dataset contains duplicate column names.",
        )

    if any(str(col).strip() == "" for col in df.columns):
        raise HTTPException(
            status_code=400,
            detail="Dataset contains an empty column name.",
        )


# ==================================================
# SHARED UPLOAD READER
# ==================================================

async def read_dataset_upload(file):

    filename = file.filename or ""
    extension = os.path.splitext(filename)[1].lower()

    if extension not in [".csv", ".xlsx"]:
        raise HTTPException(
            status_code=400,
            detail="Only CSV and XLSX files are supported.",
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 10 MB upload limit.",
        )

    if extension == ".csv":

        if b"\x00" in content:
            raise HTTPException(
                status_code=400,
                detail="CSV contains invalid binary data.",
            )

        try:

            df = pd.read_csv(
                io.BytesIO(content),
                nrows=MAX_ROWS + 1,
            )

        except UnicodeDecodeError:

            df = pd.read_csv(
                io.BytesIO(content),
                encoding="latin-1",
                nrows=MAX_ROWS + 1,
            )

    else:

        validate_xlsx(content)

        df = pd.read_excel(
            io.BytesIO(content),
            engine="openpyxl",
            nrows=MAX_ROWS + 1,
        )

    validate_dataframe(df)

    return df, filename


# ==================================================
# HOME AND HEALTH
# PUBLIC ENDPOINTS - NO API KEY REQUIRED
# ==================================================

@app.get("/")
def home():

    return {
        "agent": "NEXUS",
        "platform": "MarketMind AI",
        "status": "online",
        "version": APP_VERSION,
        "description": (
            "Data Intelligence Agent with Analytics, Visualizations, "
            "Anomaly Detection and Data Cleaning"
        ),
    }


@app.get("/health")
def health():

    return {
        "agent": "NEXUS",
        "status": "healthy",
        "version": APP_VERSION,
    }


# ==================================================
# DATASET UPLOAD AND ANALYSIS
# PROTECTED ENDPOINT
# ==================================================

@app.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    _: bool = Depends(verify_api_key),
):

    try:

        df, filename = await read_dataset_upload(file)

        analysis = analyze_dataset(df)

        return JSONResponse(
            content={
                "agent": "NEXUS",
                "status": "success",
                "version": APP_VERSION,
                "filename": os.path.basename(filename),
                "analysis": analysis,
            }
        )

    except HTTPException:
        raise

    except Exception:

        raise HTTPException(
            status_code=400,
            detail=(
                "Unable to process this file. "
                "Check that it is a valid CSV or XLSX dataset."
            ),
        )

    finally:
        await file.close()


# ==================================================
# CLEANING PREVIEW
# PROTECTED ENDPOINT
# ==================================================

@app.post("/clean/preview")
async def preview_cleaning(
    file: UploadFile = File(...),
    _: bool = Depends(verify_api_key),
):

    try:

        df, filename = await read_dataset_upload(file)

        original_df = df.copy(deep=True)

        issues = detect_cleaning_issues(
            original_df.copy(deep=True)
        )

        cleaning_recommendations = (
            analyze_cleaning_recommendations(
                original_df.copy(deep=True)
            )
        )

        anomaly_results = detect_anomalies(
            original_df.copy(deep=True)
        )

        return {
            "agent": "NEXUS",
            "status": "success",
            "version": APP_VERSION,
            "filename": os.path.basename(filename),
            "preview": issues,
            "cleaning_recommendations": cleaning_recommendations,
            "anomaly_analysis": anomaly_results,
            "original_data_modified": False,
        }

    except HTTPException:
        raise

    except Exception:

        raise HTTPException(
            status_code=400,
            detail="Unable to generate cleaning preview.",
        )

    finally:
        await file.close()


# ==================================================
# APPLY CLEANING AND EXPORT ZIP
# PROTECTED ENDPOINT
# ==================================================

@app.post("/clean/apply")
async def apply_dataset_cleaning(
    file: UploadFile = File(...),
    options: str = Form("{}"),
    _: bool = Depends(verify_api_key),
):

    try:

        try:

            cleaning_options = json.loads(options)

            if not isinstance(cleaning_options, dict):
                raise ValueError("Options must be a JSON object.")

        except (json.JSONDecodeError, ValueError):

            raise HTTPException(
                status_code=400,
                detail="Invalid cleaning options JSON.",
            )

        original_df, filename = await read_dataset_upload(file)

        original_df = original_df.copy(deep=True)

        cleaned_df, changes = apply_cleaning(
            original_df.copy(deep=True),
            cleaning_options,
        )

        if not isinstance(cleaned_df, pd.DataFrame):
            raise ValueError(
                "Cleaning function did not return a DataFrame."
            )

        if len(cleaned_df) > MAX_ROWS:
            raise ValueError(
                "Cleaned dataset exceeds the row limit."
            )

        if len(cleaned_df.columns) > MAX_COLUMNS:
            raise ValueError(
                "Cleaned dataset exceeds the column limit."
            )

        if len(cleaned_df) * len(cleaned_df.columns) > MAX_CELLS:
            raise ValueError(
                "Cleaned dataset exceeds the maximum cell limit."
            )

        # BUILD CLEANED CSV IN MEMORY

        csv_buffer = io.BytesIO()

        cleaned_df.to_csv(
            csv_buffer,
            index=False,
            encoding="utf-8-sig",
        )

        report = {
            "agent": "NEXUS",
            "version": APP_VERSION,
            "original_filename": os.path.basename(filename),

            "original_rows": int(len(original_df)),
            "cleaned_rows": int(len(cleaned_df)),
            "original_columns": int(len(original_df.columns)),
            "cleaned_columns": int(len(cleaned_df.columns)),

            "before_cleaning": {
                "missing_values": int(
                    original_df.isna().sum().sum()
                ),
                "duplicate_rows": int(
                    original_df.duplicated().sum()
                ),
                "data_types": {
                    str(column): str(dtype)
                    for column, dtype in original_df.dtypes.items()
                },
                "memory_usage_bytes": int(
                    original_df.memory_usage(deep=True).sum()
                ),
            },

            "after_cleaning": {
                "missing_values": int(
                    cleaned_df.isna().sum().sum()
                ),
                "duplicate_rows": int(
                    cleaned_df.duplicated().sum()
                ),
                "data_types": {
                    str(column): str(dtype)
                    for column, dtype in cleaned_df.dtypes.items()
                },
                "memory_usage_bytes": int(
                    cleaned_df.memory_usage(deep=True).sum()
                ),
            },

            "changes": changes,
            "original_data_modified": False,
        }

        # CREATE ZIP IN MEMORY

        zip_buffer = io.BytesIO()

        with zipfile.ZipFile(
            zip_buffer,
            mode="w",
            compression=zipfile.ZIP_DEFLATED,
        ) as archive:

            archive.writestr(
                "cleaned_data.csv",
                csv_buffer.getvalue(),
            )

            archive.writestr(
                "cleaning_report.json",
                json.dumps(
                    report,
                    indent=4,
                    default=str,
                ),
            )

        zip_buffer.seek(0)

        output_stem = re.sub(
            r"[^A-Za-z0-9_-]+",
            "_",
            os.path.splitext(os.path.basename(filename))[0],
        ).strip("_")[:80] or "dataset"

        return StreamingResponse(
            zip_buffer,
            media_type="application/zip",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="{output_stem}_cleaned.zip"'
                )
            },
        )

    except HTTPException:
        raise

    except Exception:

        raise HTTPException(
            status_code=400,
            detail=(
                "Unable to clean this dataset. "
                "Check the cleaning options and uploaded data."
            ),
        )

    finally:
        await file.close()
