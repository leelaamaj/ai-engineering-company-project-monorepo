"""TinyDB-backed credentials and one-to-one profiles."""

import json
import os
from contextlib import contextmanager
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from typing import Annotated
from uuid import UUID, uuid4

from passlib.hash import bcrypt
from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, SecretStr
from tinydb import Query, TinyDB
from tinydb.storages import Storage


def normalize_email(email: str) -> str:
    return email.strip().casefold()


def check_password(password: SecretStr) -> SecretStr:
    value = password.get_secret_value()
    if not 8 <= len(value.encode("utf-8")) <= 72 or "\x00" in value:
        raise ValueError("Use a password between 8 and 72 UTF-8 bytes without NUL characters.")
    return password


Password = Annotated[SecretStr, AfterValidator(check_password)]


class Role(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    USER = "user"


class ProfileFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    phone: str | None = None
    address: str | None = None


class Registration(ProfileFields):
    email: EmailStr
    password: Password


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr | None = None
    password: Password | None = None
    role: Role | None = None


class UserView(BaseModel):
    id: UUID
    email: str
    is_active: bool
    role: Role
    created_at: datetime


class User(UserView):
    hashed_password: SecretStr


class Profile(ProfileFields):
    id: UUID
    user_id: UUID


class Identity(UserView):
    profile: Profile


class DuplicateEmail(Exception):
    pass


class AccountStorage(Storage):
    """Buffer paired TinyDB writes and replace the account file in one operation."""

    def __init__(self, path: Path):
        self.path = path
        self.pending = None

    def read(self):
        if self.pending is not None:
            return self.pending
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None

    def write(self, data):
        if self.pending is not None:
            self.pending = data
        else:
            self._replace(data)

    def _replace(self, data):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=self.path.parent, delete=False
        )
        temp_path = Path(temporary.name)
        try:
            with temporary:
                json.dump(data, temporary, ensure_ascii=False)
                temporary.flush()
                os.fsync(temporary.fileno())
            temp_path.replace(self.path)
        finally:
            temp_path.unlink(missing_ok=True)

    @contextmanager
    def transaction(self):
        self.pending = self.read() or {}
        try:
            yield
            self._replace(self.pending)
        finally:
            self.pending = None


class Accounts:
    """Serialize account operations within the API's single worker."""

    def __init__(self, path: Path):
        self.db = TinyDB(path, storage=AccountStorage)
        self.users = self.db.table("users", cache_size=0)
        self.profiles = self.db.table("profiles", cache_size=0)
        self.lock = Lock()

    def create(self, registration: Registration) -> User:
        email = normalize_email(registration.email)
        password_hash = bcrypt.hash(registration.password.get_secret_value())
        user = User(
            id=uuid4(),
            email=email,
            hashed_password=password_hash,
            role=Role.USER,
            is_active=True,
            created_at=datetime.now(UTC),
        )
        profile = Profile(
            id=uuid4(),
            user_id=user.id,
            **registration.model_dump(include=set(ProfileFields.model_fields)),
        )
        with self.lock:
            if self.users.contains(Query().email == email):
                raise DuplicateEmail
            with self.db.storage.transaction():
                self.users.insert({
                    **user.model_dump(mode="json", exclude={"hashed_password"}),
                    "hashed_password": password_hash,
                })
                self.profiles.insert(profile.model_dump(mode="json"))
        return user

    def get(self, user_id: UUID) -> User | None:
        with self.lock:
            user = self.users.get(Query().id == str(user_id))
            return User.model_validate(user) if user is not None else None

    def get_by_email(self, email: str) -> User | None:
        with self.lock:
            user = self.users.get(Query().email == normalize_email(email))
            return User.model_validate(user) if user is not None else None

    def list(self) -> list[User]:
        with self.lock:
            return [User.model_validate(user) for user in self.users.all()]

    def update(self, user_id: UUID, update: UserUpdate) -> User | None:
        fields = update.model_dump(mode="json", exclude_none=True, exclude={"password"})
        if update.email is not None:
            fields["email"] = normalize_email(update.email)
        if update.password is not None:
            fields["hashed_password"] = bcrypt.hash(update.password.get_secret_value())
        with self.lock:
            target = Query().id == str(user_id)
            if not self.users.contains(target):
                return None
            if "email" in fields and self.users.contains((Query().email == fields["email"]) & ~target):
                raise DuplicateEmail
            if fields:
                self.users.update(fields, target)
            return User.model_validate(self.users.get(target))

    def delete(self, user_id: UUID) -> bool:
        with self.lock:
            target = Query().id == str(user_id)
            if not self.users.contains(target):
                return False
            with self.db.storage.transaction():
                self.profiles.remove(Query().user_id == str(user_id))
                self.users.remove(target)
            return True

    def profile(self, user_id: UUID) -> Profile | None:
        with self.lock:
            profile = self.profiles.get(Query().user_id == str(user_id))
            return Profile.model_validate(profile) if profile is not None else None

    def update_profile(self, user_id: UUID, update: ProfileFields) -> Profile | None:
        with self.lock:
            target = Query().user_id == str(user_id)
            fields = update.model_dump(exclude_unset=True)
            if fields:
                self.profiles.update(fields, target)
            profile = self.profiles.get(target)
            return Profile.model_validate(profile) if profile is not None else None
