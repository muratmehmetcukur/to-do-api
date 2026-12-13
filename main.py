import sqlite3
from contextlib import closing, asynccontextmanager
from datetime import timezone
from pathlib import Path
from typing import Annotated, Optional

from fastapi import FastAPI, HTTPException
from pydantic import AwareDatetime, BaseModel, ConfigDict, StringConstraints, StrictBool

DB = Path("data/tasks.sqlite3")
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class TaskInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: Text
    completed: StrictBool = False
    dueDate: Optional[AwareDatetime] = None


class Task(TaskInput):
    id: int


def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    return db


@asynccontextmanager
async def lifespan(app):
    DB.parent.mkdir(exist_ok=True)
    with closing(connect()) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL CHECK(length(trim(text)) > 0),
                completed INTEGER NOT NULL DEFAULT 0 CHECK(completed IN (0,1)),
                due_at TEXT
            )
        """)
    yield


app = FastAPI(title="Daily API", lifespan=lifespan)


def task(row):
    if row is None:
        raise HTTPException(404, "Görev bulunamadı")
    return Task(id=row["id"], text=row["text"], completed=bool(row["completed"]),
                dueDate=row["due_at"])


def values(body):
    due = body.dueDate.astimezone(timezone.utc).isoformat() if body.dueDate else None
    return body.text, int(body.completed), due


@app.get("/api/tasks", response_model=list[Task])
def tasks():
    with closing(connect()) as db:
        return [task(row) for row in db.execute("SELECT * FROM tasks ORDER BY id")]


@app.post("/api/tasks", status_code=201, response_model=Task)
def create(body: TaskInput):
    with closing(connect()) as db, db:
        cursor = db.execute("INSERT INTO tasks(text, completed, due_at) VALUES (?, ?, ?)",
                            values(body))
        return task(db.execute("SELECT * FROM tasks WHERE id=?", (cursor.lastrowid,)).fetchone())


@app.put("/api/tasks/{task_id}", response_model=Task)
def replace(task_id: int, body: TaskInput):
    with closing(connect()) as db, db:
        db.execute("UPDATE tasks SET text=?, completed=?, due_at=? WHERE id=?",
                   (*values(body), task_id))
        return task(db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone())


@app.delete("/api/tasks/{task_id}", status_code=204)
def delete(task_id: int):
    with closing(connect()) as db, db:
        if not db.execute("DELETE FROM tasks WHERE id=?", (task_id,)).rowcount:
            raise HTTPException(404, "Görev bulunamadı")
