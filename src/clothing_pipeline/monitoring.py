"""Monitor freshness, completeness, quality and drift of clothing data."""

import argparse
import json
from datetime import UTC, datetime
from html import escape
from pathlib import Path

import pandas as pd
from pandera.errors import SchemaError, SchemaErrors

from src.clothing_pipeline.config import PROJECT_ROOT, load_config
from src.clothing_pipeline.drift import (
    drift_report,
    get_batch_keys,
    split_reference_current,
)
from src.clothing_pipeline.validate import (
    ENSEIGNES,
    PRODUCT_KEY,
    validate_final,
)

FRESHNESS_THRESHOLD = 48


# ============================================================
# 1. FRESHNESS
# ============================================================


def freshness(
    state_path: Path,
    total_batches: int,
    now: datetime | None = None,
) -> dict:
    """Check the freshness of the simulated refresh process."""
    now = now or datetime.now(UTC)

    result = {
        "ok": False,
        "last_batch": None,
        "total_batches": total_batches,
        "last_refresh": None,
        "age_hours": None,
        "completed": False,
        "threshold_hours": FRESHNESS_THRESHOLD,
        "problems": [],
    }

    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))

        last_batch = state["last_batch"]
        last_refresh = datetime.fromisoformat(state["last_refresh"])

        if type(last_batch) is not int or not 1 <= last_batch <= total_batches:
            raise ValueError("Invalid batch number")

        if last_refresh.tzinfo is None:
            raise ValueError("Refresh timestamp must include a timezone")

        age_hours = (now - last_refresh).total_seconds() / 3600

        completed = last_batch == total_batches

        result.update(
            {
                "last_batch": last_batch,
                "last_refresh": last_refresh.isoformat(),
                "age_hours": round(age_hours, 2),
                "completed": completed,
            }
        )

        if age_hours < 0:
            result["problems"].append("Refresh timestamp is in the future")

        elif not completed and age_hours > FRESHNESS_THRESHOLD:
            result["problems"].append("Refresh is overdue")

        result["ok"] = not result["problems"]

    except (OSError, ValueError, KeyError, TypeError) as error:
        result["problems"].append(str(error))

    return result


# ============================================================
# 2. COMPLETENESS
# ============================================================


def completeness(
    df: pd.DataFrame,
    data_dir: Path,
    last_batch: int,
) -> dict:
    """Compare expected and observed unique observations."""
    result = {
        "ok": False,
        "expected_rows": 0,
        "observed_rows": len(df),
        "by_retailer": {},
        "problems": [],
    }

    try:
        if last_batch < 1:
            raise ValueError("No valid integrated batch")

        expected = pd.concat(
            [get_batch_keys(data_dir, batch) for batch in range(1, last_batch + 1)],
            ignore_index=True,
        ).drop_duplicates(subset=PRODUCT_KEY)

        observed = df[PRODUCT_KEY].drop_duplicates()

        result["expected_rows"] = len(expected)

        for retailer in ENSEIGNES:
            expected_retailer = expected.loc[expected["enseigne"] == retailer]

            observed_retailer = observed.loc[observed["enseigne"] == retailer]

            expected_index = pd.MultiIndex.from_frame(expected_retailer[PRODUCT_KEY])

            observed_index = pd.MultiIndex.from_frame(observed_retailer[PRODUCT_KEY])

            expected_count = len(expected_retailer)
            observed_count = len(observed_retailer)

            missing = len(expected_index.difference(observed_index))

            unexpected = len(observed_index.difference(expected_index))

            ok = missing == 0 and unexpected == 0

            result["by_retailer"][retailer] = {
                "expected": expected_count,
                "observed": observed_count,
                "missing": missing,
                "unexpected": unexpected,
                "ok": ok,
            }

            if not ok:
                result["problems"].append(
                    f"{retailer}: {missing} missing, {unexpected} unexpected observations"
                )

        unknown = df.loc[~df["enseigne"].isin(ENSEIGNES)]

        if not unknown.empty:
            result["problems"].append(f"{len(unknown)} observations with unknown retailers")

        if len(expected) != len(df):
            result["problems"].append("Expected and observed row counts differ")

        result["ok"] = not result["problems"]

    except (OSError, ValueError, KeyError, TypeError) as error:
        result["problems"].append(str(error))

    return result


# ============================================================
# 3. DATA QUALITY
# ============================================================


def data_quality(df: pd.DataFrame) -> dict:
    """Check duplicates, missing values and schema validation."""
    result = {
        "ok": False,
        "duplicate_count": None,
        "missing_values": {},
        "problems": [],
    }

    for column in df.columns:
        count = int(df[column].isna().sum())

        percentage = round(count / len(df) * 100, 2) if len(df) > 0 else 0.0

        result["missing_values"][column] = {
            "count": count,
            "percentage": percentage,
        }

    if df.empty:
        result["problems"].append("Dataset is empty")

    missing_keys = [column for column in PRODUCT_KEY if column not in df.columns]

    if missing_keys:
        result["problems"].append(f"Missing key columns: {missing_keys}")

    else:
        duplicate_count = int(df.duplicated(subset=PRODUCT_KEY).sum())

        result["duplicate_count"] = duplicate_count

        if duplicate_count > 0:
            result["problems"].append(f"{duplicate_count} duplicate observations")

    validation_df = df.copy()

    if "tailles_disponibles" in validation_df.columns:
        validation_df["tailles_disponibles"] = validation_df["tailles_disponibles"].apply(
            lambda value: value.tolist() if hasattr(value, "tolist") else value
        )

    try:
        validate_final(validation_df)

    except (SchemaError, SchemaErrors) as error:
        result["problems"].append("Final schema validation failed")

        failure_cases = error.failure_cases

        if isinstance(failure_cases, pd.DataFrame):
            result["validation_errors"] = json.loads(
                failure_cases.to_json(
                    orient="records",
                    date_format="iso",
                )
            )

        else:
            result["validation_errors"] = str(failure_cases)

    result["ok"] = not result["problems"]

    return result


# ============================================================
# 4. BLOCKING CHECKS
# ============================================================


def failed_checks(report: dict) -> list[str]:
    """Return failed blocking monitoring checks."""
    return [
        name
        for name in (
            "freshness",
            "completeness",
            "data_quality",
        )
        if not report[name]["ok"]
    ]


# ============================================================
# 5. HTML MONITORING DASHBOARD
# ============================================================


def write_html(report: dict, output_path: Path) -> None:
    """Generate a structured HTML monitoring dashboard."""

    def make_table(rows: list[dict]) -> str:
        if not rows:
            return "<p>No data available.</p>"

        return pd.DataFrame(rows).to_html(
            index=False,
            escape=True,
            classes="monitoring-table",
            border=0,
        )

    def status(value: bool) -> str:
        return "PASSED" if value else "FAILED"

    def format_value(value) -> str:
        return escape(str(value)) if value is not None else "N/A"

    fresh = report["freshness"]
    complete = report["completeness"]
    quality = report["data_quality"]
    drift = report["drift"]

    overall_ok = not report["failed_checks"]
    overall_status = status(overall_ok)
    overall_class = "success" if overall_ok else "danger"

    freshness_rows = [
        {
            "Indicator": "Status",
            "Value": status(fresh["ok"]),
        },
        {
            "Indicator": "Last refresh",
            "Value": fresh["last_refresh"],
        },
        {
            "Indicator": "Age (hours)",
            "Value": fresh["age_hours"],
        },
        {
            "Indicator": "Threshold (hours)",
            "Value": fresh["threshold_hours"],
        },
        {
            "Indicator": "Integrated batches",
            "Value": (f"{fresh['last_batch']}/{fresh['total_batches']}"),
        },
        {
            "Indicator": "Simulation completed",
            "Value": "Yes" if fresh["completed"] else "No",
        },
    ]

    freshness_note = (
        "All simulated batches have been integrated. No additional refresh is expected."
        if fresh["completed"]
        else "The refresh must remain within the freshness threshold."
    )

    retailer_rows = [
        {
            "Retailer": retailer,
            "Expected": values["expected"],
            "Observed": values["observed"],
            "Missing": values["missing"],
            "Unexpected": values["unexpected"],
            "Status": status(values["ok"]),
        }
        for retailer, values in complete["by_retailer"].items()
    ]

    missing_rows = [
        {
            "Column": column,
            "Missing values": values["count"],
            "Percentage (%)": values["percentage"],
        }
        for column, values in quality["missing_values"].items()
    ]

    drift_rows = [
        {
            "Variable": variable,
            "Method": values["method"],
            "Score": values["score"],
            "Threshold": values["threshold"],
            "Drift": (
                "Not available"
                if values["drifted"] is None
                else "Detected"
                if values["drifted"]
                else "Not detected"
            ),
        }
        for variable, values in drift.items()
        if isinstance(values, dict)
    ]

    drift_count = sum(
        1 for values in drift.values() if isinstance(values, dict) and values.get("drifted") is True
    )

    problem_rows = [
        {
            "Check": name,
            "Problem": problem,
        }
        for name in (
            "freshness",
            "completeness",
            "data_quality",
        )
        for problem in report[name].get("problems", [])
    ]

    validation_errors = quality.get("validation_errors")

    validation_html = (
        make_table(validation_errors)
        if isinstance(validation_errors, list)
        else f"<p>{format_value(validation_errors)}</p>"
        if validation_errors
        else "<p>No schema validation errors.</p>"
    )

    missing_bars = []

    for column, values in quality["missing_values"].items():
        percentage = values["percentage"]

        missing_bars.append(
            f"""
            <div class="bar-item">
                <div class="bar-label">
                    <span>{escape(column)}</span>
                    <strong>{percentage:.2f}%</strong>
                </div>
                <div class="track">
                    <div class="bar"
                         style="width:{percentage}%">
                    </div>
                </div>
            </div>
            """
        )

    drift_bars = []

    for variable, values in drift.items():
        if not isinstance(values, dict):
            continue

        score = values.get("score")

        if score is None:
            continue

        bar_class = "warning" if values["drifted"] else "success"

        drift_bars.append(
            f"""
            <div class="bar-item">
                <div class="bar-label">
                    <span>{escape(variable)}</span>
                    <strong>{score:.4f}</strong>
                </div>
                <div class="track">
                    <div class="bar {bar_class}"
                         style="width:{min(score * 100, 100)}%">
                    </div>
                </div>
            </div>
            """
        )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport"
      content="width=device-width, initial-scale=1.0">

<title>Clothing Pipeline - Monitoring</title>

<style>

* {{
    box-sizing: border-box;
}}

body {{
    margin: 0;
    background: #f1f5f9;
    color: #1e293b;
    font-family: Arial, sans-serif;
    line-height: 1.6;
}}

header {{
    background: #0f172a;
    color: white;
    padding: 40px;
}}

header h1 {{
    margin: 0;
    font-size: 30px;
}}

header p {{
    color: #cbd5e1;
    margin-bottom: 0;
}}

main {{
    max-width: 1200px;
    margin: 30px auto;
    padding: 0 20px;
}}

.cards {{
    display: grid;
    grid-template-columns: repeat(
        auto-fit, minmax(200px, 1fr)
    );
    gap: 20px;
    margin-bottom: 25px;
}}

.card {{
    background: white;
    border-radius: 12px;
    padding: 24px;
    border: 1px solid #e2e8f0;
}}

.card-label {{
    color: #64748b;
    font-size: 14px;
}}

.card-value {{
    font-size: 30px;
    font-weight: bold;
    margin-top: 8px;
}}

section {{
    background: white;
    padding: 25px;
    border-radius: 12px;
    border: 1px solid #e2e8f0;
    margin-bottom: 25px;
}}

h2 {{
    margin-top: 0;
    color: #0f172a;
    font-size: 22px;
}}

h3 {{
    color: #334155;
}}

.success {{
    color: #15803d;
}}

.danger {{
    color: #b91c1c;
}}

.warning {{
    color: #c2410c;
}}

.note {{
    background: #f1f5f9;
    padding: 14px;
    border-left: 4px solid #64748b;
    border-radius: 5px;
}}

.table-wrapper {{
    overflow-x: auto;
}}

.monitoring-table {{
    width: 100%;
    border-collapse: collapse;
    margin: 15px 0;
    font-size: 14px;
}}

.monitoring-table th {{
    background: #1e293b;
    color: white;
    padding: 12px;
    text-align: left;
}}

.monitoring-table td {{
    padding: 12px;
    border-bottom: 1px solid #e2e8f0;
    text-align: left;
    overflow-wrap: anywhere;
}}

.monitoring-table tr:nth-child(even) {{
    background: #f8fafc;
}}

.bar-item {{
    margin: 14px 0;
}}

.bar-label {{
    display: flex;
    justify-content: space-between;
    font-size: 14px;
    margin-bottom: 5px;
}}

.track {{
    height: 12px;
    background: #e2e8f0;
    border-radius: 6px;
    overflow: hidden;
}}

.bar {{
    height: 100%;
    background: #64748b;
    border-radius: 6px;
}}

.bar.success {{
    background: #16a34a;
}}

.bar.warning {{
    background: #ea580c;
}}

footer {{
    text-align: center;
    color: #64748b;
    padding: 25px;
    font-size: 13px;
}}

</style>
</head>

<body>

<header>
    <h1>Clothing Pipeline</h1>
    <p>TP6 - Data Monitoring Dashboard</p>
    <p>Generated at: {format_value(report["generated_at"])}</p>
</header>

<main>

<div class="cards">

    <div class="card">
        <div class="card-label">
            Dataset observations
        </div>
        <div class="card-value">
            {report["rows"]:,}
        </div>
    </div>

    <div class="card">
        <div class="card-label">
            Integrated batches
        </div>
        <div class="card-value">
            {format_value(fresh["last_batch"])}/{fresh["total_batches"]}
        </div>
    </div>

    <div class="card">
        <div class="card-label">
            Duplicate observations
        </div>
        <div class="card-value">
            {format_value(quality["duplicate_count"])}
        </div>
    </div>

    <div class="card">
        <div class="card-label">
            Overall status
        </div>
        <div class="card-value {overall_class}">
            {overall_status}
        </div>
    </div>

</div>

<section>

    <h2>1. Freshness</h2>

    <p>
        Status:
        <strong class="{"success" if fresh["ok"] else "danger"}">
            {status(fresh["ok"])}
        </strong>
    </p>

    <div class="table-wrapper">
        {make_table(freshness_rows)}
    </div>

    <p class="note">
        {freshness_note}
    </p>

</section>

<section>

    <h2>2. Completeness</h2>

    <p>
        Status:
        <strong class="{"success" if complete["ok"] else "danger"}">
            {status(complete["ok"])}
        </strong>
    </p>

    <p>
        Expected observations: {complete["expected_rows"]:,}
        |
        Observed observations: {complete["observed_rows"]:,}
    </p>

    <div class="table-wrapper">
        {make_table(retailer_rows)}
    </div>

</section>

<section>

    <h2>3. Data Quality</h2>

    <p>
        Status:
        <strong class="{"success" if quality["ok"] else "danger"}">
            {status(quality["ok"])}
        </strong>
    </p>

    <p>
        Duplicate observations:
        {format_value(quality["duplicate_count"])}
    </p>

    <h3>Missing values</h3>

    <div class="table-wrapper">
        {make_table(missing_rows)}
    </div>

    <h3>Missing values distribution</h3>

    {"".join(missing_bars)}

    <h3>Schema validation</h3>

    <div class="table-wrapper">
        {validation_html}
    </div>

    <p class="note">
        Missing values in nullable columns are not
        automatically considered blocking errors.
    </p>

</section>

<section>

    <h2>4. Data Drift</h2>

    <p>
        Variables with detected drift:
        <strong>{drift_count}/{len(drift_rows)}</strong>
    </p>

    <div class="table-wrapper">
        {make_table(drift_rows)}
    </div>

    <h3>Drift scores</h3>

    {"".join(drift_bars)}

    <p>{format_value(drift.get("error", ""))}</p>

    <p class="note">
        Drift is informational and does not block the pipeline.
        Simulated batches originate from the same real collection.
        Drift scores are not percentages. Bar lengths are
        capped at a score of 1 for visualization.
    </p>

</section>

<section>

    <h2>5. Monitoring Summary</h2>

    <p>
        Failed blocking checks:
        <strong>{len(report["failed_checks"])}</strong>
    </p>

    <p>
        Failed checks:
        {format_value(", ".join(report["failed_checks"]) or "None")}
    </p>

    <div class="table-wrapper">
        {make_table(problem_rows) if problem_rows else "<p>No blocking problems detected.</p>"}
    </div>

</section>

</main>

<footer>
    Clothing Pipeline | TP6 - Processus Data
</footer>

</body>
</html>
"""

    output_path.write_text(html, encoding="utf-8")


# ============================================================
# 6. MONITORING EXECUTION
# ============================================================


def run(
    data_dir: Path | None = None,
    reports_dir: Path | None = None,
    now: datetime | None = None,
) -> dict:
    """Execute monitoring and generate JSON and HTML reports."""
    config = load_config()["pipeline"]

    data_dir = Path(data_dir) if data_dir is not None else PROJECT_ROOT / config["data_dir"]

    reports_dir = Path(reports_dir) if reports_dir is not None else PROJECT_ROOT / "reports"

    now = now or datetime.now(UTC)

    table_path = data_dir / "processed" / config["output_name"]

    state_path = data_dir / "processed" / "refresh_state.json"

    freshness_result = freshness(
        state_path,
        config["simulation_batches"],
        now,
    )

    load_error = None

    try:
        df = pd.read_parquet(table_path)

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        ImportError,
    ) as error:
        df = pd.DataFrame()
        load_error = str(error)

    last_batch = freshness_result["last_batch"]

    completeness_result = completeness(
        df,
        data_dir,
        last_batch or 0,
    )

    quality_result = data_quality(df)

    if load_error:
        quality_result["ok"] = False
        quality_result["problems"].append(load_error)

    drift_result = {}

    if last_batch and not df.empty:
        try:
            reference, current = split_reference_current(
                df,
                data_dir,
                last_batch,
            )

            drift_result = drift_report(
                reference,
                current,
            )

        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            ImportError,
        ) as error:
            drift_result = {"error": str(error)}

    else:
        drift_result = {"error": "Insufficient data for drift analysis"}

    report = {
        "generated_at": now.isoformat(),
        "rows": len(df),
        "freshness": freshness_result,
        "completeness": completeness_result,
        "data_quality": quality_result,
        "drift": drift_result,
    }

    report["failed_checks"] = failed_checks(report)

    reports_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    (reports_dir / "monitoring.json").write_text(
        json.dumps(
            report,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    write_html(
        report,
        reports_dir / "monitoring.html",
    )

    return report


# ============================================================
# 7. COMMAND LINE INTERFACE
# ============================================================


def main() -> int:
    """Run monitoring from the command line."""
    parser = argparse.ArgumentParser(description="Monitor clothing pipeline data.")

    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit with code 1 when blocking checks fail.",
    )

    args = parser.parse_args()
    report = run()

    print(f"Dataset rows: {report['rows']}")

    for name in (
        "freshness",
        "completeness",
        "data_quality",
    ):
        status = "OK" if report[name]["ok"] else "FAILED"

        print(f"{name}: {status}")

    print("\nDrift results:")

    for name, result in report["drift"].items():
        print(f"  {name}: {result}")

    print(f"\nFailed checks: {report['failed_checks']}")

    print("Reports: reports/monitoring.json and reports/monitoring.html")

    return 1 if args.check and report["failed_checks"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
