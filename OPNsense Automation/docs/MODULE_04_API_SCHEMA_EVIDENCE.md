# Module 04 API Schema Evidence - User Manager

## Scope

Module 04 covers OPNsense users, groups, and privilege enumeration. No production user or group was modified.

## Evidence Sources

- Official Auth API documentation: `https://docs.opnsense.org/development/api/core/auth.html`
- Official OPNsense API reference: `https://docs.opnsense.org/development/api.html`
- Live read-only API samples saved under `docs/api_samples/`.

## GROUP ENDPOINTS

- Search: `/api/auth/group/search` (`GET`/`POST` documented; `GET` verified live)
- Get/template: `/api/auth/group/get` (`GET` verified live)
- Create: `/api/auth/group/add` (`POST` documented)
- Update: `/api/auth/group/set/{uuid}` (`POST` documented)
- Delete: `/api/auth/group/del/{uuid}` (`POST` documented)

Live group template monad: `group`.

## USER ENDPOINTS

- Search: `/api/auth/user/search` (`GET`/`POST` documented; `GET` verified live)
- Get/template: `/api/auth/user/get` (`GET` verified live)
- Create: `/api/auth/user/add` (`POST` documented)
- Update: `/api/auth/user/set/{uuid}` (`POST` documented)
- Delete: `/api/auth/user/del/{uuid}` (`POST` documented)

Live user template monad: `user`.

## PRIVILEGE ENUMERATION

- Search: `/api/auth/priv/search` (`GET` verified live)
- Get/template: `/api/auth/priv/get` (`GET` verified live)

Live privilege count from `auth_priv_search.json`: `143`.

## PRIVILEGE MAPPING STRATEGY

The migration must not blindly map pfSense privilege display text to OPNsense privilege IDs. The helper now supports privilege catalog enumeration and classifies matches as:

- `EXACT_MATCH`
- `POSSIBLE_MATCH`
- `NO_MATCH`
- `AMBIGUOUS`

`POSSIBLE_MATCH` and `AMBIGUOUS` must be reviewed before assignment.

## APPLY/RECONFIGURE

No separate apply endpoint was identified for Auth user/group CRUD. The documented Auth endpoints are direct model operations.

## Confidence

Endpoint confidence is `HIGH` because Auth API docs list create/update/delete/search/get operations. Payload confidence is `MEDIUM-HIGH` because templates are live-read, but temporary write verification has not been executed.
