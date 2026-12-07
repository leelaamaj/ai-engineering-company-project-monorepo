# TrackFlow Authentication API walkthrough

- [Overview](#overview)
- [Running example](#running-example)
- [Logic flow](#logic-flow)
- [Key changes](#key-changes)
- [Lessons](#lessons)
- [Verification](#verification)
- [Glossary](#glossary)

## Overview

TrackFlow's Backoffice API checks who is making a request before it returns a
supplier record or processes an incident report. Users sign in with email and
password to receive a short-lived, signed pass called a JSON Web Token (JWT).

**Start here** with [the API guide](../../services/api/README.md#authentication) and
its Swagger steps, an interactive way to send requests to the API in a browser.

## Running example

Maya registers as `maya@example.com` with a disposable password and the display
name `Maya QA`. She runs a synthetic incident report. Lee signs in as
`lee@example.com` to check that he cannot download Maya's report.

## Logic flow

1. Registration creates Maya's credential record and her profile, both linked by
   the same user ID. She can update her name without changing her sign-in email.
2. Login checks the submitted password against a hash, a one-way representation of
   the stored password. A match produces a signed JWT containing Maya's user ID.
3. On later requests, the API verifies the JWT and reloads Maya by ID. Her supplier
   request succeeds. A guest making the same request receives `401`.
4. The incident export checks the report owner after sign-in. Maya receives the
   CSV. Lee receives `403` if his request names her report.

**How registration data moves**

`Registration JSON -> Accounts.create -> User with user ID + Profile with matching user ID -> UserView JSON`

**How the API checks access after sign-in**

`Authorization header -> signed token string -> user UUID -> active User -> protected response`

## Key changes

| Code | Read this part | Example |
| --- | --- | --- |
| [accounts.py](../../services/api/accounts.py) | `Accounts.create` | Maya's registration becomes one user and one profile |
| [routes/accounts.py](../../services/api/routes/accounts.py) | `login` and `current_identity` | Maya's email and password produce a bearer token |
| [security.py](../../services/api/security.py) | `get_current_user` | A token for an active account resolves to Maya |
| [routes/incidents.py](../../services/api/routes/incidents.py) | `export_results` | Maya's report can only be exported by Maya |

## Lessons

### Store identity and contact data separately

**Concept**. The [account service](../../services/api/accounts.py) stores the
password hash on the credential record and the display name on the profile.
The profile uses the user ID to identify its owner.

**Code reference**. [Profile model](../../services/api/accounts.py)

```python
class Profile(ProfileFields):
    id: UUID
    user_id: UUID
```

`ProfileFields` supplies name, phone, and address. The extra fields identify the
profile itself and the user it belongs to.

**Example**. Changing `Maya QA` to `Maya` updates the profile. Maya still signs in
with `maya@example.com`.

**Without this**. Contact edits would share a data model with credential edits.
Each route now accepts only fields relevant to its purpose.

**Takeaway**. Use the user ID to connect credentials and contact data.

### Check the token and load the account

**Concept**. The [authentication dependency](../../services/api/security.py) is a
function FastAPI runs before a protected handler. The token identifies the
account. The database tells the handler whether the account is active.

**Code reference**. [`get_current_user`](../../services/api/security.py)

```python
user = accounts.get(user_id)
if user is None or not user.is_active:
    raise unauthorized()
return user
```

The condition rejects the request when the ID has no matching record or its active
flag is false.

**Example**. Maya's token works while her account is active. If the account is
deleted, the same token receives `401`.

**Without this**. A deleted account could keep using a previously signed token
until its expiration. The lookup ends that access on the next request.

**Takeaway**. A verified signature and a currently active account are both required.

### Check the resource owner

**Concept**. The [incident export](../../services/api/routes/incidents.py) checks
the signed-in user against the user ID recorded when the report was generated.

**Code reference**. [`export_results`](../../services/api/routes/incidents.py)

```python
if entry[1] != actor.id:
    raise HTTPException(403, "Access to this report is forbidden.")
```

`entry[1]` is the report owner's ID. `actor.id` is the ID from the verified account.

**Example**. Maya receives a CSV for her report. Lee receives `403` if his request
selects the same report.

**Without this**. A signed-in user who supplied the report selector could export
another user's report. The owner check prevents that access.

**Takeaway**. Check the caller's permission on the record after confirming identity.

## Verification

The 20 backend tests exercise user creation, token validation, account permissions,
and supplier and incident behavior with authorized callers. Swagger confirmed
registration, sign-in, protected reads, and the expected `401` and `403` responses.

## Glossary

- **Bearer token** — a signed value sent with the request to identify a signed-in account. [Token dependency](../../services/api/security.py)
- **Credential** — a sign-in field such as the email or password. [Registration model](../../services/api/accounts.py)
- **Dependency** — a function FastAPI runs before a route handler for checks or shared inputs. [Current user](../../services/api/security.py)
- **Hash** — a one-way representation used here to check a password. [Account service](../../services/api/accounts.py)
- **JWT** — a signed data object that carries Maya's user ID and expiration time. [Token signing](../../services/api/security.py)
- **Profile** — the account owner's name and contact record. [Profile model](../../services/api/accounts.py)
- **Swagger UI** — the interactive page for sending calls to the documented API. [API guide](../../services/api/README.md#authentication)
- **TinyDB** — the local database that stores the two account tables in a JSON file. [Account storage](../../services/api/accounts.py)
- **UUID** — a generated identifier this API assigns to each user and profile. [Account service](../../services/api/accounts.py)
