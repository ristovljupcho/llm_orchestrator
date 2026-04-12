# AGENTS.md

## Required Workflow

- Always read this `AGENTS.md` file before making changes in this repository.
- After every frontend change, rebuild and redeploy the frontend container so the served files and visible UI stay up to date.

## Frontend Redeploy Rule

If any file under `frontend/` is changed, run:

```powershell
docker compose -f docker-compose.agents.yml build --no-cache front-end
docker compose -f docker-compose.agents.yml up -d --force-recreate front-end
```

## Scope

This rule applies to changes in:

- `frontend/index.html`
- `frontend/css/*`
- `frontend/js/*`
- `frontend/fragments/*`

## Expected Behavior

- Do not leave frontend changes unapplied in the running container.
- Verify the `front-end` service is running after redeploy.

## Commit Hygiene

- Only commit changes when explicitly asked.
- Group commits based on shared changes, logic, and functionality.
- Avoid mixing unrelated changes in the same commit.
- Write clean, clear commit messages that describe the actual change.

## File Organization

- Always place new files in logical directories instead of leaving them in the repository root unless there is a strong reason to do so.
- Group new files based on functionality, shared logic, purpose, or other closely related concerns.
- Prefer extending an existing related directory before creating a new top-level directory.
