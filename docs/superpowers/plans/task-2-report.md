# Task 2 Report: Database Infrastructure & User Model

## Status: Completed

## Files Created

| File | Description |
|------|-------------|
| `backend/app/core/database.py` | Async SQLAlchemy engine, session factory, Base, get_db dependency, init_db |
| `backend/app/models/__init__.py` | Model exports |
| `backend/app/models/user.py` | User model (id, username, password_hash, display_name, role, created_at) |
| `backend/app/schemas/__init__.py` | Empty init for schemas package |
| `backend/app/schemas/user.py` | UserCreate and UserRead Pydantic schemas |

## Files Modified

| File | Change |
|------|--------|
| `backend/app/main.py` | Added `await init_db()` call inside lifespan function, before directory creation |

## Verification Test Output

```
$ python -c "from app.core.database import engine, Base; print('Database OK')"
Database OK

$ python -c "from app.models.user import User; print('User model OK:', User.__tablename__)"
User model OK: users

$ python -c "from app.schemas.user import UserCreate; print('Schema OK:', UserCreate(username='test', password='123456'))"
Schema OK: username='test' password='123456' display_name=''
```

## Concerns

- **Database URL**: Currently uses `sqlite+aiosqlite:///./data/app.db` (relative path). The `init_db` call runs during app startup, so the `data/` directory must be writable. The lifespan function creates it before DB init runs.
- **Default `role`**: Set to `"user"` in the model but no auth/roles system is implemented yet (covered in Task 3).
- **No migrations**: Using `Base.metadata.create_all` for schema creation. For production, consider Alembic.
