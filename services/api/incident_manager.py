"""Persistent incident management using the established TinyDB service pattern."""

import os
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import Literal
from uuid import UUID, uuid4, uuid5, NAMESPACE_URL

from pydantic import BaseModel, ConfigDict, Field, field_validator
from tinydb import Query, TinyDB

from packages.shared.incident_validation import (
    MANAGER_BRANCHES, MANAGER_CATEGORIES, MANAGER_ORIGINS, MANAGER_STATUSES,
    TRANSITIONS, has_text,
)

Status = Literal['open', 'in_progress', 'resolved', 'discarded']
Origin = Literal['customer', 'branch', 'internal']
Category = Literal['lost_parcel', 'delivery_failure', 'inventory_discrepancy', 'carrier_issue', 'returns_issue', 'warehouse_incident', 'system_failure', 'client_complaint', 'other']
Branch = Literal['central', 'la_warehouse', 'la_office', 'zaragoza_warehouse', 'zaragoza_office']


def incident_path() -> Path:
    return Path(os.environ.get('INCIDENT_DB_PATH') or Path(__file__).parent / '.data' / 'incidents.json').expanduser().resolve()


class IncidentCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title: str = Field(max_length=120)
    description: str
    category: Category
    status: Status = 'open'
    origin: Origin
    branch: Branch

    @field_validator('title', 'description')
    @classmethod
    def nonblank(cls, value: str) -> str:
        if not has_text(value):
            raise ValueError('This field is required.')
        return value


class Incident(IncidentCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime


class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    status: Status


class InvalidTransition(ValueError):
    pass


class IncidentStore:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = TinyDB(path, encoding='utf-8', ensure_ascii=False, indent=2)
        self.records = self.db.table('incidents')
        self.lock = Lock()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.db.close()

    def create(self, data: IncidentCreate) -> Incident:
        now = datetime.now(UTC)
        incident = Incident(**data.model_dump(), id=uuid4(), created_at=now, updated_at=now)
        with self.lock:
            self.records.insert(incident.model_dump(mode='json'))
        return incident

    def seed(self, data: IncidentCreate, csv_id: str, created_at: datetime) -> bool:
        # A deterministic UUID encodes the historical identity without storing the source ID.
        identifier = uuid5(NAMESPACE_URL, f'trackflow/incident/{csv_id}')
        incident = Incident(**data.model_dump(), id=identifier, created_at=created_at, updated_at=created_at)
        with self.lock:
            if self.records.contains(Query().id == str(identifier)):
                return False
            self.records.insert(incident.model_dump(mode='json'))
            return True

    def list(self, **filters) -> list[Incident]:
        with self.lock:
            return [Incident.model_validate(row) for row in self.records.all()
                    if all(value is None or row[field] == value for field, value in filters.items())]

    def get(self, identifier: UUID) -> Incident | None:
        with self.lock:
            row = self.records.get(Query().id == str(identifier))
            return Incident.model_validate(row) if row else None

    def update_status(self, identifier: UUID, status: Status) -> Incident | None:
        with self.lock:
            row = self.records.get(Query().id == str(identifier))
            if row is None:
                return None
            if status not in TRANSITIONS[row['status']]:
                raise InvalidTransition('Choose a valid next status for this incident.')
            incident = Incident.model_validate({**row, 'status': status, 'updated_at': datetime.now(UTC)})
            self.records.update(incident.model_dump(mode='json'), doc_ids=[row.doc_id])
            return incident

    def summary(self) -> dict:
        rows = self.list()
        dimensions = {'status': MANAGER_STATUSES, 'category': MANAGER_CATEGORIES,
                      'origin': MANAGER_ORIGINS, 'branch': MANAGER_BRANCHES}
        totals = {f'by_{field}': dict.fromkeys(values, 0) for field, values in dimensions.items()}
        for row in rows:
            for field in dimensions:
                totals[f'by_{field}'][getattr(row, field)] += 1
        return {'total': len(rows), **totals}
