# Task 10: Skill Service & API — Report

## Objective
Implement the Skill model, service layer, and REST API for managing AI Skills (package-based prompt/tool plugins).

## Files Written

### 1. Model — `F:/my-project/backend/app/models/skill.py`
- SQLAlchemy `Skill` model with fields: `id`, `name` (unique), `version`, `description`, `author`, `prompt_content`, `tools_config` (JSON), `config_schema` (JSON), `user_config` (JSON), `enabled`, `installed_at`.
- Primary key is a UUID string.

### 2. Service — `F:/my-project/backend/app/services/skill.py`
- `SkillService` with methods:
  - `list_installed()` — list all skills from DB.
  - `install(package_path)` — reads `skill.yaml` + `prompt.md` from a directory, persists to DB, copies package to `SKILLS_DIR`.
  - `uninstall(skill_id)` — deletes from DB and removes files.
  - `configure(skill_id, config)` — updates `user_config`.
  - `toggle(skill_id)` — flips `enabled` flag.
  - `get_active()` — returns only enabled skills.

### 3. API — `F:/my-project/backend/app/api/skill.py`
- Router at `/api/skills` with endpoints:
  - `GET /api/skills` — list all skills (no auth required).
  - `POST /api/skills/install` — install from path (auth required).
  - `DELETE /api/skills/{skill_id}` — uninstall (auth required).
  - `PUT /api/skills/{skill_id}/config` — configure (auth required).
  - `POST /api/skills/{skill_id}/toggle` — toggle enabled (auth required).

## Updated Files

- `F:/my-project/backend/app/models/__init__.py` — added `Skill` import and export.
- `F:/my-project/backend/app/api/__init__.py` — added `skill_router` include.

## Verification
- `from app.models.skill import Skill` — OK
- `from app.services.skill import SkillService` — OK
- `from app.api.skill import router` — OK, routes: `/api/skills`, `/api/skills/install`, `/api/skills/{skill_id}`, `/api/skills/{skill_id}/config`, `/api/skills/{skill_id}/toggle`
