
import pandas as pd
import numpy as np


# ==================================================
# GENERAL HELPERS
# ==================================================

DATE_KEYWORDS = (
    "date", "time", "timestamp", "created",
    "updated", "dob", "birth", "transaction",
    "purchase", "event", "order", "delivery",
    "shipping", "expiry", "expiration"
)


def is_text_column(series):
    return (
        pd.api.types.is_object_dtype(series)
        or pd.api.types.is_string_dtype(series)
    )


def is_date_column_name(column):
    name = str(column).lower()

    return any(
        keyword in name
        for keyword in DATE_KEYWORDS
    )


def detect_date_column(values, column):
    """
    Conservatively identify date columns.

    Named date columns are checked directly.
    Unnamed date columns require at least 80%
    successfully parsed date values and at least
    3 valid dates.

    Numeric-only text columns are excluded.
    """

    cleaned = values.astype("string").str.strip()

    non_empty = cleaned[
        cleaned.notna() & cleaned.ne("")
    ]

    if non_empty.empty:
        return False, 0

    # Avoid interpreting ordinary numeric values as dates.
    numeric_values = pd.to_numeric(
        non_empty.str.replace(",", "", regex=False),
        errors="coerce"
    )

    numeric_ratio = (
        int(numeric_values.notna().sum()) / len(non_empty)
    )

    if numeric_ratio >= 0.80:
        return False, 0

    parsed_dates = pd.to_datetime(
        non_empty,
        errors="coerce",
        format="mixed"
    )

    valid_dates = int(parsed_dates.notna().sum())
    invalid_dates = int(parsed_dates.isna().sum())

    # Columns with date-related names are checked directly.
    if is_date_column_name(column):
        return True, invalid_dates

    # Unnamed columns need stronger evidence.
    minimum_valid = max(
        3,
        (len(non_empty) * 8 + 9) // 10
    )

    if valid_dates >= minimum_valid:
        return True, invalid_dates

    return False, 0


# ==================================================
# ADVANCED DATA QUALITY DETECTION
# ==================================================

def detect_cleaning_issues(df):
    """
    Detect data-quality issues without modifying
    the original DataFrame.
    """

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Input must be a pandas DataFrame.")

    issues = []

    for column in df.columns:

        series = df[column]
        missing = int(series.isna().sum())

        # 1. Missing values
        if missing:
            issues.append({
                "type": "missing_values",
                "column": str(column),
                "count": missing,
                "message": f"{missing} missing values found."
            })

        non_missing = series.dropna()

        if non_missing.empty:
            continue

        # 2. Text-related checks
        if is_text_column(series):

            values = non_missing.astype(str)

            # Extra whitespace
            whitespace = int(
                (values != values.str.strip()).sum()
            )

            if whitespace:
                issues.append({
                    "type": "extra_whitespace",
                    "column": str(column),
                    "count": whitespace,
                    "message": "Leading or trailing spaces found."
                })

            # Inconsistent category labels
            normalized = values.str.strip().str.casefold()

            variants = pd.DataFrame({
                "original": values,
                "normalized": normalized
            }).groupby("normalized")["original"].nunique()

            inconsistent = int((variants > 1).sum())

            if inconsistent:
                issues.append({
                    "type": "inconsistent_categories",
                    "column": str(column),
                    "count": inconsistent,
                    "message": (
                        "Labels differ by capitalization or spaces."
                    )
                })

            # 3. Numeric values stored as text
            numeric_values = pd.to_numeric(
                values.str.strip().str.replace(
                    ",", "", regex=False
                ),
                errors="coerce"
            )

            numeric_valid = int(numeric_values.notna().sum())

            numeric_ratio = numeric_valid / len(values)

            if numeric_ratio >= 0.50 and numeric_valid >= 2:
                issues.append({
                    "type": "numeric_stored_as_text",
                    "column": str(column),
                    "count": numeric_valid,
                    "message": (
                        "This column contains numeric values "
                        "stored as text."
                    )
                })

            # 4. Advanced date detection
            is_date_column, invalid_dates = detect_date_column(
                values,
                column
            )

            if is_date_column and invalid_dates:
                issues.append({
                    "type": "invalid_dates",
                    "column": str(column),
                    "count": invalid_dates,
                    "message": (
                        f"{invalid_dates} invalid date values found."
                    )
                })
            # 5. Advanced mixed data type detection

            python_types = {
                type(value).__name__
                for value in non_missing
            }

            semantic_counts = {}
            boolean_values = {
    "true", "false", "yes", "no",
    "y", "n"
}
            for value in non_missing:
                text_value = str(value).strip()
                normalized_value = text_value.casefold()

                detected_type = "text"

                # Boolean values
                if normalized_value in boolean_values:
                    detected_type = "boolean"

                # Date values (only for detected date columns)
                elif is_date_column:
                    parsed_date = pd.to_datetime(
                        text_value,
                        errors="coerce",
                        format="mixed"
                    )

                    if pd.notna(parsed_date):
                        detected_type = "date"

                # Numeric values
                else:
                    numeric_value = pd.to_numeric(
                        text_value.replace(",", ""),
                        errors="coerce"
                    )

                    if pd.notna(numeric_value):
                        detected_type = "numeric"

                semantic_counts[detected_type] = (
                    semantic_counts.get(detected_type, 0) + 1
                )

            semantic_types = set(semantic_counts.keys())

            if len(semantic_types) > 1 or len(python_types) > 1:
                detected_types = (
                    sorted(semantic_types)
                    if len(semantic_types) > 1
                    else sorted(python_types)
                )

                issues.append({
                    "type": "mixed_data_types",
                    "column": str(column),
                    "count": len(detected_types),
                    "detected_types": detected_types,
                    "type_counts": semantic_counts,
                    "python_types": sorted(python_types),
                    "message": (
                        "Multiple data types detected "
                        "within the same column."
                    )
                })

    # 6. Duplicate rows
    duplicates = int(df.duplicated().sum())

    if duplicates:
        issues.append({
            "type": "duplicate_rows",
            "column": None,
            "count": duplicates,
            "message": "Identical duplicate rows found."
        })

    return {
        "total_issues": len(issues),
        "issues": issues,
        "original_data_modified": False
    }


# ==================================================
# SAFE DATA TYPE CONVERSION
# ==================================================

def convert_column_type(series, target_type):
    """
    Convert a column using explicitly requested types.

    Invalid values are preserved as missing values
    and counted in the audit log.
    """

    target_type = str(target_type).lower()

    original_non_missing = int(series.notna().sum())

    if target_type in ("numeric", "float"):

        if is_text_column(series):
            source = (
                series.astype("string")
                .str.strip()
                .str.replace(",", "", regex=False)
            )
        else:
            source = series

        converted = pd.to_numeric(
            source,
            errors="coerce"
        )

    elif target_type == "integer":

        if is_text_column(series):
            source = (
                series.astype("string")
                .str.strip()
                .str.replace(",", "", regex=False)
            )
        else:
            source = series

        numeric = pd.to_numeric(
            source,
            errors="coerce"
        )

        fractional = numeric.notna() & (
            numeric % 1 != 0
        )

        if fractional.any():
            raise ValueError(
                "Integer conversion rejected because "
                "fractional values were found."
            )

        converted = numeric.astype("Int64")

    elif target_type in ("datetime", "date"):

        converted = pd.to_datetime(
            series,
            errors="coerce",
            format="mixed"
        )

    elif target_type == "string":

        converted = series.astype("string")

    elif target_type == "boolean":

        true_values = {
            "true", "1", "yes", "y"
        }

        false_values = {
            "false", "0", "no", "n"
        }

        def parse_boolean(value):
            if pd.isna(value):
                return pd.NA

            normalized = str(value).strip().lower()

            if normalized in true_values:
                return True

            if normalized in false_values:
                return False

            return pd.NA

        converted = series.map(
            parse_boolean
        ).astype("boolean")

    else:
        raise ValueError(
            f"Unsupported target type: {target_type}"
        )

    converted_non_missing = int(converted.notna().sum())

    invalid_values = max(
        0,
        original_non_missing - converted_non_missing
    )

    return converted, invalid_values


# ==================================================
# APPLY CLEANING OPERATIONS
# ==================================================

def apply_cleaning(df, options):
    """
    Apply only explicitly requested cleaning operations.

    The original DataFrame is never modified.

    Returns:
        cleaned DataFrame
        list of changes
    """

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Input must be a pandas DataFrame.")

    if not isinstance(options, dict):
        raise ValueError(
            "Cleaning options must be a dictionary."
        )

    cleaned = df.copy(deep=True)
    changes = []

    # 1. Remove duplicate rows
    if options.get("remove_duplicates", False):

        before = len(cleaned)

        cleaned = cleaned.drop_duplicates().copy()

        removed = before - len(cleaned)

        if removed:
            changes.append({
                "operation": "remove_duplicates",
                "rows_affected": int(removed)
            })

    # 2. Trim leading and trailing whitespace
    if options.get("trim_whitespace", False):

        for column in cleaned.columns:

            if is_text_column(cleaned[column]):

                mask = cleaned[column].notna()

                before = cleaned.loc[
                    mask, column
                ].astype(str)

                after = before.str.strip()

                changed = int((before != after).sum())

                cleaned.loc[mask, column] = after

                if changed:
                    changes.append({
                        "operation": "trim_whitespace",
                        "column": str(column),
                        "values_changed": changed
                    })

    # 3. Standardize category whitespace
    if options.get("standardize_categories", False):

        for column in cleaned.columns:

            if is_text_column(cleaned[column]):

                mask = cleaned[column].notna()

                before = cleaned.loc[
                    mask, column
                ].astype(str)

                after = before.str.strip().str.replace(
                    r"\s+",
                    " ",
                    regex=True
                )

                changed = int((before != after).sum())

                cleaned.loc[mask, column] = after

                if changed:
                    changes.append({
                        "operation": "standardize_categories",
                        "column": str(column),
                        "values_changed": changed
                    })

    # 4. Explicit data type conversions
    type_options = options.get("type_conversions", {})

    if not isinstance(type_options, dict):
        raise ValueError(
            "type_conversions must be a dictionary."
        )

    for column, target_type in type_options.items():

        if column not in cleaned.columns:
            raise ValueError(
                f"Unknown column: {column}"
            )

        converted, invalid_values = convert_column_type(
            cleaned[column],
            target_type
        )

        cleaned[column] = converted

        changes.append({
            "operation": "convert_data_type",
            "column": str(column),
            "target_type": str(target_type).lower(),
            "invalid_values_converted_to_missing": int(
                invalid_values
            )
        })

    # 5. Handle missing values
    missing_options = options.get("missing_values", {})

    if not isinstance(missing_options, dict):
        raise ValueError(
            "missing_values must be a dictionary."
        )

    for column, strategy in missing_options.items():

        if column not in cleaned.columns:
            raise ValueError(
                f"Unknown column: {column}"
            )

        missing_before = int(cleaned[column].isna().sum())

        if strategy == "median":

            if not pd.api.types.is_numeric_dtype(
                cleaned[column]
            ):
                raise ValueError(
                    f"{column} is not numeric. "
                    "Median requires numeric data."
                )

            fill_value = cleaned[column].median()

            if pd.isna(fill_value):
                continue

            cleaned[column] = cleaned[column].fillna(
                fill_value
            )

        elif strategy == "mean":

            if not pd.api.types.is_numeric_dtype(
                cleaned[column]
            ):
                raise ValueError(
                    f"{column} is not numeric. "
                    "Mean requires numeric data."
                )

            fill_value = cleaned[column].mean()

            if pd.isna(fill_value):
                continue

            cleaned[column] = cleaned[column].fillna(
                fill_value
            )

        elif strategy == "mode":

            modes = cleaned[column].mode(dropna=True)

            if modes.empty:
                continue

            fill_value = modes.iloc[0]

            cleaned[column] = cleaned[column].fillna(
                fill_value
            )

        elif strategy == "drop_rows":

            before = len(cleaned)

            cleaned = cleaned.dropna(
                subset=[column]
            ).copy()

            removed = before - len(cleaned)

            changes.append({
                "operation": "drop_missing_rows",
                "column": str(column),
                "rows_removed": int(removed)
            })

            continue

        elif strategy == "constant":

            fill_value = options.get(
                "constant_value",
                "Unknown"
            )

            if pd.api.types.is_numeric_dtype(
                cleaned[column]
            ):

                try:
                    fill_value = float(fill_value)

                except (ValueError, TypeError):
                    raise ValueError(
                        f"Constant value for numeric column "
                        f"{column} must be numeric."
                    )

            cleaned[column] = cleaned[column].fillna(
                fill_value
            )

        elif strategy == "leave":
            continue

        else:
            raise ValueError(
                f"Unsupported missing-value strategy for {column}."
            )

        filled = missing_before - int(
            cleaned[column].isna().sum()
        )

        if filled > 0:
            changes.append({
                "operation": "fill_missing_values",
                "column": str(column),
                "strategy": strategy,
                "values_filled": int(filled)
            })

    return cleaned, changes
