
from fastapi import APIRouter, HTTPException

from app.services.evaluation_service import (
    list_reports,
    load_report,
    get_evaluation_overview,
    ReportNotFoundError,
    ReportReadError
)


router = APIRouter(
    prefix="/api/evaluation",
    tags=["System Evaluation"]
)


# List evaluation reports

@router.get("/reports")
def get_reports():

    reports = list_reports()

    return {
        "message": "Evaluation reports retrieved",
        "total_reports": len(reports),
        "available_reports": sum(
            report["available"]
            for report in reports
        ),
        "reports": reports
    }


# Dashboard overview

@router.get("/overview")
def get_overview():

    return {
        "message": "Evaluation overview retrieved",
        **get_evaluation_overview()
    }


# Retrieve a complete evaluation report

@router.get("/reports/{report_name}")
def get_report(report_name: str):

    try:

        report = load_report(report_name)

        return {
            "message": "Evaluation report retrieved",
            "report_name": report_name,
            "report": report
        }

    except ReportNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error

    except ReportReadError as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        ) from error
