# Database Design (SQLite)

Local database file: `data/workbench.db` (ignored by Git via `.gitignore`).

## Tables
1. **`tasks`**
   - `id`: INTEGER PRIMARY KEY AUTOINCREMENT
   - `filename`: TEXT NOT NULL
   - `prompt`: TEXT NOT NULL
   - `task_type`: TEXT NOT NULL
   - `status`: TEXT NOT NULL
   - `created_at`: TEXT DEFAULT CURRENT_TIMESTAMP

2. **`audit_logs`**
   - `id`: INTEGER PRIMARY KEY AUTOINCREMENT
   - `task_id`: INTEGER (Foreign Key -> `tasks.id`, nullable for rejected uploads)
   - `event_type`: TEXT NOT NULL
   - `outcome`: TEXT NOT NULL
   - `details`: TEXT NOT NULL
   - `created_at`: TEXT DEFAULT CURRENT_TIMESTAMP