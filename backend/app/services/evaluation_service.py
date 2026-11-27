
import json
from pathlib import Path


REPORTS_DIR = (
    Path(__file__).resolve().parents[2]
    / "evaluation"
    / "reports"
)


REPORT_FILES = {
    "retrieval": "retrieval_report.json",
    "production_retrieval": "production_retrieval_report.json",
    "candidate_pool": "candidate_pool_report.json",
    "optimized_retrieval": "optimized_retrieval_report.json",
    "answer": "answer_report.json"
}


class ReportNotFoundError(Exception):
    pass


class ReportReadError(Exception):
    pass


# Load an individual evaluation report

def load_report(report_name: str):

    if report_name not in REPORT_FILES:
        raise ReportNotFoundError(
            f"Unknown evaluation report: {report_name}"
        )

    filename = REPORT_FILES[report_name]

    report_path = REPORTS_DIR / filename

    if not report_path.is_file():
        raise ReportNotFoundError(
            f"Evaluation report not found: {filename}"
        )

    try:

        with report_path.open(
            "r",
            encoding="utf-8"
        ) as file:

            report = json.load(file)

    except (OSError, UnicodeError, ValueError) as error:

        raise ReportReadError(
            f"Unable to read evaluation report: {filename}"
        ) from error

    if not isinstance(report, dict):

        raise ReportReadError(
            f"Invalid report structure: {filename}"
        )

    if "summary" not in report:

        raise ReportReadError(
            f"Report summary is missing: {filename}"
        )

    expected_summary_type = (
        list if report_name == "candidate_pool"
        else dict
    )

    if not isinstance(
        report["summary"],
        expected_summary_type
    ):

        raise ReportReadError(
            f"Invalid report summary: {filename}"
        )

    if not isinstance(
        report.get("case_results"),
        list
    ):

        raise ReportReadError(
            f"Invalid case results: {filename}"
        )

    return report


# List available evaluation reports

def list_reports():

    reports = []

    for name, filename in REPORT_FILES.items():

        try:

            report = load_report(name)

            reports.append({
                "name": name,
                "filename": filename,
                "available": True,
                "status": "available",
                "dataset_name": report.get(
                    "dataset_name"
                ),
                "dataset_version": report.get(
                    "dataset_version"
                ),
                "generated_at": report.get(
                    "generated_at"
                )
            })

        except ReportNotFoundError as error:

            reports.append({
                "name": name,
                "filename": filename,
                "available": False,
                "status": "missing",
                "error": str(error)
            })

        except ReportReadError as error:

            reports.append({
                "name": name,
                "filename": filename,
                "available": False,
                "status": "invalid",
                "error": str(error)
            })

    return reports


# Build a lightweight dashboard overview

def get_evaluation_overview():

    summaries = {}

    errors = {}

    for name in REPORT_FILES:

        try:

            report = load_report(name)

            summaries[name] = {
                key: value
                for key, value in report.items()
                if key != "case_results"
            }

        except (
            ReportNotFoundError,
            ReportReadError
        ) as error:

            errors[name] = str(error)

    return {
        "total_reports": len(REPORT_FILES),
        "available_reports": len(summaries),
        "unavailable_reports": len(errors),
        "reports": summaries,
        "errors": errors
    }
