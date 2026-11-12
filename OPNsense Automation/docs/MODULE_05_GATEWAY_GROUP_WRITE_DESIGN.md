# Module 05 Gateway Group Write Design

## Desired flow

DISCOVER -> NORMALIZE -> RESOLVE BUSINESS GATEWAYS -> VALIDATE -> FIND GROUP -> DIFF -> CREATE/UPDATE/NO-OP -> APPLY -> READ-BACK VERIFY

## Verified read paths

- `/api/routing/settings/search_gateway`
- `/api/routing/settings/get`

## Unverified write paths

- Gateway group search/get/create/update endpoint
- Gateway group apply/reconfigure endpoint

## Conflict rules

- Required gateway missing: BLOCK
- Required gateway ambiguous: BLOCK
- Existing unmanaged group differs: WARNING or CONFLICT after model verification
- Existing group already correct: NO-OP
- Managed fields differ: UPDATE after approval

## Current status

No live gateway group write is implemented or attempted.
