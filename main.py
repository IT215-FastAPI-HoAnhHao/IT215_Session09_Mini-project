from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field
from typing import Optional, Any, Tuple
from datetime import datetime, timezone

app = FastAPI()

tasks_db = [
    {
        "id": 1,
        "title": "Thiet ke database Shop AI",
        "description": "Xay dung bang va toi uu index",
        "assignee": "QuyDev",
        "priority": 1,
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z",
    },
    {
        "id": 2,
        "title": "Code bo API Authen",
        "description": "Trien khai filter verify JWT token",
        "assignee": "FixerQ",
        "priority": 2,
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z",
    },
]


class TaskCreateSchema(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    description: str = Field(..., min_length=1)
    assignee: str = Field(..., pattern=r"^\S+$")
    priority: int = Field(..., ge=1, le=5)


class TaskStatusUpdateSchema(BaseModel):
    status: str


def create_response(
    status_code: int, message: str, data: Any = None, error: str = None, path: str = ""
):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "path": path,
    }


# --- Exception Handlers ---
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return create_response(
        500,
        "Lỗi hệ thống không xác định!",
        None,
        f"ERR-SYS-500: {str(exc)}",
        request.url.path,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return create_response(
        422,
        "Lỗi: Dữ liệu đầu vào không hợp lệ hoặc sai định dạng quy định!",
        None,
        "ERR-VAL-422: Validation error at Request Body fields constraint layout.",
        request.url.path,
    )


@app.get("/tasks")
async def get_all_tasks(request: Request, status: Optional[str] = None):
    data = tasks_db if not status else [t for t in tasks_db if t["status"] == status]
    return create_response(
        200, "Lấy danh sách công việc thành công!", data, None, request.url.path
    )


@app.post("/tasks", status_code=201)
async def create_task(request: Request, task_in: TaskCreateSchema):
    # Kiểm tra trùng tiêu đề
    if any(t["title"] == task_in.title for t in tasks_db):
        raise HTTPException(
            status_code=400,
            detail="ERR-TASK-01: Task conflict: Title field duplicates an existing record.",
        )

    # Tính ID thủ công
    new_id = 1 if not tasks_db else max(t["id"] for t in tasks_db) + 1

    new_task = task_in.model_dump()
    new_task.update(
        {
            "id": new_id,
            "status": "todo",
            "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
    )
    tasks_db.append(new_task)
    return create_response(
        201, "Khởi tạo công việc mới thành công!", new_task, None, request.url.path
    )


@app.put("/tasks/{task_id}")
async def update_task_status(
    request: Request, task_id: int, status_in: TaskStatusUpdateSchema
):
    task = next((t for t in tasks_db if t["id"] == task_id), None)
    if not task:
        raise HTTPException(status_code=404, detail="ERR-TASK-03: Task not found.")
    if task["status"] == "done":
        raise HTTPException(
            status_code=400,
            detail="ERR-TASK-04: Cannot update status of a completed task.",
        )

    task["status"] = status_in.status
    return create_response(
        200, "Cập nhật tiến độ công việc thành công!", task, None, request.url.path
    )


# --- Business Logic Helper ---
def calculate_team_metrics() -> Tuple[int, int, float]:
    total = len(tasks_db)
    completed = len([t for t in tasks_db if t["status"] == "done"])
    rate = (completed / total * 100) if total > 0 else 0.0
    return (total, completed, rate)


@app.get("/tasks/analytics/dashboard")
async def get_dashboard_analytics(request: Request):
    total, completed, rate = calculate_team_metrics()
    data = {
        "total_tasks": total,
        "completed_tasks": completed,
        "completion_rate_percentage": rate,
    }
    return create_response(
        200,
        "Lấy số liệu thống kê hiệu suất nhóm thành công!",
        data,
        None,
        request.url.path,
    )