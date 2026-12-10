import csv
from io import BytesIO, StringIO
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException, Request, Response, UploadFile

from packages.incident_analysis import FIELDS
from routes import incidents


ROW = [
    "TRF-000001", "2024-02-29", "ES", "B2C", "ABCDEFGH", "MRW",
    "DAMAGE", "Synthetic case", "CLOSED", "test@example.invalid", "5",
]


def csv_upload(*rows):
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(FIELDS)
    writer.writerows(rows)
    return UploadFile(BytesIO(output.getvalue().encode("utf-8")))


def request_with_report(token=None):
    headers = [(b"cookie", f"{incidents.SESSION_COOKIE}={token}".encode())] if token else []
    return Request({"type": "http", "scheme": "http", "path": "/", "headers": headers})


@pytest.fixture(autouse=True)
def isolated_reports(monkeypatch):
    monkeypatch.setattr(incidents, "sessions", incidents.OrderedDict())


@pytest.fixture
def actor():
    return SimpleNamespace(id=uuid4())


def test_analyze_and_export_have_matching_totals(actor):
    summary = incidents.analyze_upload(request_with_report(), Response(), actor, csv_upload(ROW))
    token = next(iter(incidents.sessions))
    report = incidents.export_results(request_with_report(token), actor)
    rows = list(csv.reader(StringIO(report.body.decode("utf-8"))))
    assert summary["valid"] == 1
    assert ["totals", "total", str(summary["total"])] in rows


def test_invalid_row_is_counted_without_discarding_valid_rows(actor):
    incomplete = ["TRF-000002"]
    summary = incidents.analyze_upload(request_with_report(), Response(), actor, csv_upload(ROW, incomplete))
    assert (summary["total"], summary["valid"], summary["invalid"]) == (2, 1, 1)
    assert summary["satisfaction"]["average"] == 5


def test_malformed_file_leaves_no_report(actor):
    with pytest.raises(HTTPException) as error:
        incidents.analyze_upload(request_with_report(), Response(), actor, UploadFile(BytesIO(b"wrong,header")))
    assert error.value.status_code == 400
    assert not incidents.sessions


def test_export_of_expired_report_reports_not_found(actor, monkeypatch):
    monkeypatch.setattr(incidents, "monotonic", lambda: 10)
    incidents.analyze_upload(request_with_report(), Response(), actor, csv_upload(ROW))
    token = next(iter(incidents.sessions))
    monkeypatch.setattr(incidents, "monotonic", lambda: 10 + incidents.SESSION_TTL)
    with pytest.raises(HTTPException) as error:
        incidents.export_results(request_with_report(token), actor)
    assert error.value.status_code == 404
    assert token not in incidents.sessions
