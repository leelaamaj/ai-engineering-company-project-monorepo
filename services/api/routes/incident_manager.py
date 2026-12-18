"""Authenticated incident management endpoints."""
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from incident_manager import Branch, Category, Incident, IncidentCreate, InvalidTransition, Origin, Status, StatusUpdate
from security import CurrentUser

router = APIRouter(prefix='/api/incidents', tags=['Incident Manager'])


@router.post('', response_model=Incident, status_code=201)
def create(data: IncidentCreate, request: Request, actor: CurrentUser):
    return request.app.state.incident_store.create(data)


@router.get('', response_model=list[Incident])
def list_incidents(request: Request, actor: CurrentUser, status: Status | None = None,
                   origin: Origin | None = None, branch: Branch | None = None, category: Category | None = None):
    return request.app.state.incident_store.list(status=status, origin=origin, branch=branch, category=category)


@router.get('/summary')
def summary(request: Request, actor: CurrentUser):
    return request.app.state.incident_store.summary()


@router.get('/{identifier}', response_model=Incident)
def detail(identifier: UUID, request: Request, actor: CurrentUser):
    incident = request.app.state.incident_store.get(identifier)
    if incident is None:
        raise HTTPException(404, 'Incident not found.')
    return incident


@router.patch('/{identifier}/status', response_model=Incident)
def update_status(identifier: UUID, data: StatusUpdate, request: Request, actor: CurrentUser):
    try:
        incident = request.app.state.incident_store.update_status(identifier, data.status)
    except InvalidTransition as error:
        return JSONResponse(status_code=400, content={'field': 'status', 'message': str(error)})
    if incident is None:
        raise HTTPException(404, 'Incident not found.')
    return incident
