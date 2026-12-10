"""Routes for the TrackFlow incident CSV analyzer."""

from collections import OrderedDict
from io import StringIO, TextIOWrapper
from secrets import token_urlsafe
from threading import Lock
from time import monotonic

from fastapi import APIRouter, File, HTTPException, Request, Response, UploadFile

from packages.incident_analysis import CsvInputError, analyze, write_csv

from security import CurrentUser

SESSION_COOKIE = "trackflow_incidents"
SESSION_TTL = 60 * 60
MAX_SESSIONS = 256
MAX_UPLOAD_BYTES = 512 * 1024 * 1024

router = APIRouter(tags=["Incident Analysis"])
sessions = OrderedDict()
sessions_lock = Lock()


def prune_sessions(now):
    while sessions and next(iter(sessions.values()))[0] <= now:
        sessions.popitem(last=False)


@router.post("/api/incidents/analyze")
def analyze_upload(
    request: Request, response: Response, actor: CurrentUser, file: UploadFile = File(...)
):
    if file.size is not None and file.size > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "The CSV exceeds the 512 MiB upload limit.")
    try:
        with TextIOWrapper(file.file, encoding="utf-8-sig", newline="") as stream:
            summary = analyze(stream)
    except CsvInputError as error:
        raise HTTPException(400, str(error)) from None
    except OSError:
        raise HTTPException(400, "The uploaded CSV could not be read. Choose the file again.") from None

    now = monotonic()
    with sessions_lock:
        prune_sessions(now)
        token = request.cookies.get(SESSION_COOKIE)
        if token not in sessions or sessions[token][1] != actor.id:
            token = token_urlsafe(32)
        sessions[token] = (now + SESSION_TTL, actor.id, summary)
        sessions.move_to_end(token)
        if len(sessions) > MAX_SESSIONS:
            sessions.popitem(last=False)

    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(
        SESSION_COOKIE, token, max_age=SESSION_TTL, httponly=True,
        samesite="strict", secure=request.url.scheme == "https",
        path="/api/incidents",
    )
    return summary


@router.get("/api/incidents/results/export")
def export_results(request: Request, actor: CurrentUser):
    with sessions_lock:
        prune_sessions(monotonic())
        entry = sessions.get(request.cookies.get(SESSION_COOKIE))
    if entry is None:
        raise HTTPException(404, "Analyze a CSV before downloading results.")

    if entry[1] != actor.id:
        raise HTTPException(403, "Access to this report is forbidden.")
    output = StringIO()
    write_csv(output, entry[2])
    return Response(
        output.getvalue(),
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="results.csv"',
            "Cache-Control": "no-store",
        },
    )
