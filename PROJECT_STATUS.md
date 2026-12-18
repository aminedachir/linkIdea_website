# Link Idea — Project Status

Last updated: Phase 3, Block 2 complete.

## Audit notes
- The original archive contained only `frontend/` (Phase 1); the backend was built from `ARCHITECTURE.md`.
- `PROJECT_STATUS.md` was missing from the Step 4 archive and was recreated from the last known status plus Step 4.
- Step 4 found **no existing JWT blocklist** (bare `JWTManager()`, no model, no migration), so a minimal one was added (see below).
- Phase 3 Block 1 created the Project, SavedProject, ContactRequest and Category models. Block 2 added the read-only public APIs on top of them.

## Phase 2 — Flask backend + authentication

| Step | Scope | Status |
|------|-------|--------|
| 1 | App factory, env config, extensions, JSON errors, `/api/v1/health`, test harness | DONE |
| 2 | Models (User, InvestorProfile, OwnerProfile, Category, investor_sectors) + Alembic migration | DONE |
| 3 | Registration endpoints (investor, owner), validation, email/phone uniqueness, profile creation | DONE |
| 4 | Login, refresh, logout (token blocklist), DB-backed role/is_active check on every request | DONE |
| 5 | GET/PATCH /users/me, @role_required, admin list/view/activate/deactivate users | DONE |
| 6 | Full auth/RBAC test suite + minimal refresh interceptor in frontend/src/api/client.js | TODO |

## Step 2 — what exists
- `app/models/user.py` — User, Role. Role CHECK constraint, lowercase-email CHECK, unique email, indexes on phone and (role, is_active), `set_password` / `check_password` (Werkzeug scrypt, salted).
- `app/models/profiles.py` — InvestorProfile (budget CHECKs: non-negative, max >= min), OwnerProfile. Both keyed by user_id with ON DELETE CASCADE.
- `app/models/category.py` — Category (slug unique, name_ar/fr/en), `investor_sectors` association table.
- `migrations/` — Flask-Migrate; revision `34d6689c8200`.
- `tests/test_models.py` — 14 model tests.

## Step 3 — registration (what exists)
Endpoints (no tokens are issued by registration):

| Method + path | Body (JSON) | Success |
|---|---|---|
| POST /api/v1/auth/register/investor | email, password, full_name; optional phone, title, location, budget_min, budget_max | 201 `{"user": {...}}` |
| POST /api/v1/auth/register/owner | email, password, full_name; optional phone, location | 201 `{"user": {...}}` |

Errors (all `{"error": {"code", "message", "details"}}`): 400 invalid_json, 422 validation_error (unknown fields such as role or is_active rejected), 409 conflict, 405, 404, 500 server_error.

Files: `app/utils/phone.py`, `app/schemas/auth.py`, `app/schemas/user.py`, `app/services/registration.py`, `app/api/auth.py`, `migrations/versions/e417ed8f4ded_make_users_phone_unique.py` (revision 2), `tests/test_registration.py` (61 tests).

Decisions: phone optional but unique after normalization; duplicate responses reveal that an email/phone is registered (usual signup trade-off); admins can only be created outside the public API (later admin step / CLI).

## Step 4 — authentication (what exists)

### Endpoints
| Method + path | Auth | Body | Success |
|---|---|---|---|
| POST /api/v1/auth/login | none | email, password (unknown fields rejected) | 200 `{"access_token", "refresh_token", "token_type": "Bearer", "user": {...}}` |
| POST /api/v1/auth/refresh | refresh token | none | 200 `{"access_token", "token_type"}` |
| DELETE /api/v1/auth/logout | access token | none | 200 `{"message": "Logged out."}` |

Auth header: `Authorization: Bearer <token>`.

### Error codes (same `{"error": {"code", "message"}}` shape)
| Status | code | When |
|---|---|---|
| 400 | invalid_json | login body missing / not an object |
| 422 | validation_error | missing/blank/non-string fields, unknown fields, password > 128 chars |
| 401 | invalid_credentials | unknown email OR wrong password (identical response) |
| 403 | account_inactive | correct password but account inactive (login), or inactive user presenting a token (refresh/logout/protected) |
| 401 | authorization_required | no / non-Bearer Authorization header |
| 401 | invalid_token | malformed, bad signature, or wrong token type (access vs refresh) |
| 401 | token_expired | expired token |
| 401 | token_revoked | jti is in the blocklist |
| 401 | user_not_found | token is valid but the user no longer exists |

### Security design
- Tokens carry only `sub` (user id as string), `type`, `jti`, `exp`, `iat`, `nbf`. **No role, is_active, or email claims.** Claims injected by a signer are ignored (tested).
- `app/utils/jwt_callbacks.py`: the user loader re-reads the user from the DB on every protected request (`populate_existing`, so a cached instance can never be stale); a missing user gives 401. The blocklist loader checks `token_blocklist` for access and refresh tokens. JWT errors are mapped to the uniform JSON format and never echo library internals.
- `app/utils/auth.py`: `auth_required` (access token) and `refresh_required` (refresh token). Both validate the token, load the user from the DB, and reject inactive users with 403. Step 5's `@role_required` should build on these and read `current_user.role`.
- Login: email normalized (`User.normalize_email`), password checked with `User.check_password`. An unknown email still runs a dummy hash check (timing). Inactive status is only revealed after a correct password.
- Revocation: `revoke_token` inserts the jti in one transaction; the unique constraint makes it idempotent under concurrent requests. Rows cascade-delete with the user.
- Refresh does not rotate the refresh token (spec: issue a new access token).

### Files
New:
- `app/models/token.py` — `TokenBlocklist` (jti unique, token_type, user_id FK ON DELETE CASCADE, expires_at indexed, revoked_at)
- `app/services/auth.py` — `authenticate`, `issue_tokens`, `issue_access_token`, `revoke_token`, `purge_expired_tokens`
- `app/utils/jwt_callbacks.py`, `app/utils/auth.py`
- `migrations/versions/89806170b1fb_add_token_blocklist.py` (revision 3, down_revision `e417ed8f4ded`)
- `tests/test_auth.py` — 64 tests

Modified (additive only; registration logic untouched):
- `app/__init__.py` — registers the JWT callbacks
- `app/models/__init__.py` — exports `TokenBlocklist`
- `app/schemas/auth.py` — added `LoginSchema`
- `app/api/auth.py` — added login / refresh / logout

### Test results (Step 4)
- `pytest -q` on SQLite: 141 passed (77 existing + 64 new). On PostgreSQL 16 (`TEST_DATABASE_URL`): 141 passed.
- Migration round trip on PostgreSQL: upgrade, downgrade to `e417ed8f4ded` (table removed), upgrade again; `flask db migrate` then reports no schema drift.
- Live check (real server + PostgreSQL): register 201, login 200 with normalized email, bad password 401, refresh 200, access token on refresh 401, logout 200, reuse of revoked token 401, user deactivated directly in the DB gives refresh 403 and login 403; blocklist row written.

### Known limitations / decisions for later
- Logout revokes only the access token (per spec). The refresh token stays valid until it expires (30 days by default) or the account is deactivated. Recommended follow-up: accept the refresh token on logout, or revoke both.
- `token_blocklist` grows by one row per logout. `purge_expired_tokens()` exists but is not scheduled (use a CLI command or cron when convenient).
- No rate limiting / lockout on login yet (not in Phase 2 scope).

## Step 5 — profile, RBAC, admin account management (what exists)

### Endpoints
| Method + path | Access | Notes | Success |
|---|---|---|---|
| GET /api/v1/users/me | any authenticated active user | own user + investor/owner profile (admins: no `profile`) | 200 `{"user": {...}}` |
| PATCH /api/v1/users/me | any authenticated active user | partial update, allow-list per role (below) | 200 `{"user": {...}}` |
| GET /api/v1/admin/users | admin | query: `page` (>=1), `per_page` (1-100, default 20), `q`, `role`, `is_active`, `sort` | 200 `{"users": [...], "pagination": {"page","per_page","total","pages"}}` |
| GET /api/v1/admin/users/<id> | admin | | 200 `{"user": {...}}` |
| POST /api/v1/admin/users/<id>/activate | admin | | 200 `{"user": {...}}` |
| POST /api/v1/admin/users/<id>/deactivate | admin | cannot target yourself | 200 `{"user": {...}}` |

`sort` accepts `id`, `created_at`, `full_name`, `email`, optionally prefixed with `-` for descending (default `-created_at`; `id` is the tie-breaker so pages are stable). `q` is a case-insensitive substring match on email, full_name and phone; `%`, `_` and `\` are matched literally. Unknown or invalid query parameters give 422.

### PATCH /users/me — permitted fields (everything else is rejected with 422 `Unknown field.`)
- All roles: `full_name` (2-150 chars, not null), `phone` (normalized E.164, unique; null/blank clears it)
- Owner: `bio`, `location`, `background`
- Investor: `bio`, `location`, `background`, `title`, `budget_min`, `budget_max` (money rounded to 2 places like registration; the min/max range is checked against the stored values too)
- Protected, never changeable here: `email`, `role`, `is_active`, `id`, `password`, `avatar_path`, timestamps, `profile`
- The schema is chosen from the DB-loaded role (not token claims). The user row and profile are updated in one transaction; a validation or conflict failure applies nothing. A missing profile row is created on first update.
- Empty body -> 422; non-object JSON -> 400 `invalid_json`; phone owned by someone else -> 409 `conflict`.

### Authorization errors
| Status | code | When |
|---|---|---|
| 401 | authorization_required / invalid_token / token_expired / token_revoked / user_not_found | as in Step 4 (a refresh token is never accepted on these routes) |
| 403 | account_inactive | the token's user is deactivated (checked before the role) |
| 403 | forbidden | authenticated, active, but the wrong role |
| 403 | self_deactivation_forbidden | an admin tried to deactivate their own account |
| 404 | not_found | user id does not exist, is out of range (<1 or > 2^31-1) or not an integer |
| 409 | invalid_state | activating an already-active user / deactivating an already-inactive one |
| 422 | validation_error | bad body or query string |

### RBAC
- `@role_required("admin")`, `@role_required("investor", "owner")` etc. in `app/utils/auth.py`, built on the Step 4 `_authenticate` (token validation, DB-loaded `current_user`, inactive check). The role is compared with the DB value on every request. Invalid role names raise `ValueError` at import time.
- Account state changes use `SELECT ... FOR UPDATE` on the target row inside one transaction (rollback on any error). Deactivation needs no token revocation: Step 4's per-request DB check blocks the user's existing access and refresh tokens immediately, and reactivation restores them.

### Files
New:
- `app/api/users.py`, `app/api/admin.py`
- `app/services/users.py` — `update_own_profile`, `list_users`, `get_user_or_404`, `set_user_active`
- `app/schemas/profile.py` (PATCH allow-lists), `app/schemas/admin.py` (list query validation)
- `app/utils/pagination.py`
- `tests/helpers.py`, `tests/test_users.py` — 187 tests

Modified (additive only; auth and registration logic untouched):
- `app/utils/auth.py` — added `role_required`
- `app/api/__init__.py` — registers the users and admin blueprints

No schema change and no new migration (head is still `89806170b1fb`; `flask db migrate` reports no drift).

### Test results (Step 5)
- `pytest -q` on SQLite: 328 passed (141 existing + 187 new). On PostgreSQL 16 (`TEST_DATABASE_URL`): 328 passed.
- Live check (real server + PostgreSQL): owner GET/PATCH me; `role` in PATCH -> 422; owner on /admin/users -> 403; admin list with pagination, filter and search; deactivate -> the owner's existing token gets 403 immediately; second deactivate 409; self-deactivate 403; out-of-range id 404; reactivate -> the same token works again.

### Known limitations / decisions for later
- Admins can deactivate other admins (only self-deactivation is blocked). Two admins acting on each other at the same moment could leave no active admin; a "last active admin" guard can be added if wanted.
- Not included (not in Step 5 scope): password change, avatar upload (`avatar_path` stays protected until uploads exist), investor preferred sectors (needs category management first), admin editing of other users' profiles, audit log of admin actions.
- `GET /users/me` returns the same user shape as registration/login; there is no separate "public profile" endpoint yet (Phase 3).
- Carried over from Step 4: logout revokes only the access token; no rate limiting yet.

## Design notes
- Role is a string + CHECK constraint (not a native enum) so adding roles is a simple migration.
- Emails are stored lowercase; the DB rejects mixed case.
- The DB does not enforce "investor users have an investor profile"; registration creates both in one transaction.
- Public signup roles are `Role.PUBLIC_SIGNUP` (investor, owner). Admins are never self-registered.
- Frontend API base URL must become `/api/v1` (set `VITE_API_URL=/api/v1`) when integrating.

## Environment variables (backend/.env, see .env.example)
FLASK_ENV, SECRET_KEY, JWT_SECRET_KEY, DATABASE_URL, CORS_ORIGINS, JWT_ACCESS_MINUTES, JWT_REFRESH_DAYS, UPLOAD_FOLDER. Optional for tests: TEST_DATABASE_URL.

## Next action
Step 6: full auth/RBAC test suite review + minimal refresh interceptor in `frontend/src/api/client.js`. Do not start Phase 3 Block 3 (save/unsave, contact requests, admin project management, file uploads, frontend integration) until Block 2 is signed off.

## Commands
