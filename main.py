from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Any
from datetime import datetime, timezone

app = FastAPI(title="Team Task Manager API")

# 1. DATABASE
tasks_db = [
    {
        "id": 1,
        "title": "Thiet ke database Shop AI",
        "description": "Xay dung bang va toi uu index",
        "assignee": "QuyDev",
        "priority": 1,
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z"
    },
    {
        "id": 2,
        "title": "Code bo API Authen",
        "description": "Trien khai filter verify JWT token",
        "assignee": "FixerQ",
        "priority": 2,
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z"
    }
]

# 2. PYDANTIC SCHEMAS
class TaskCreateSchema(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    description: str = Field(..., min_length=1)
    assignee: str = Field(..., min_length=1)
    priority: int = Field(..., ge=1, le=5)
    
    @field_validator("assignee")
    @classmethod
    def validate_assignee(cls, v: str) -> str:
        return " ".join(v.split())


class TaskStatusUpdateSchema(BaseModel):
    status: str = Field(..., min_length=1)


# 3. GLOBAL EXCEPTION HANDLER
def send_unified_response(
    status_code: int,
    message: str,
    data: Any = None,
    error: Optional[str] = None,
    path: str = ""
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "statusCode": status_code,
            "message": message,
            "data": data,
            "error": error,
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "path": path
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return send_unified_response(
        status_code=422,
        message="Lỗi: Dữ liệu đầu vào không hợp lệ hoặc sai định dạng quy định!",
        error="ERR-VAL-422: Validation error at Request Body fields constraint layout.",
        path=request.url.path
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    error_detail = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
    message = error_detail.split(": ", 1)[-1] if ": " in error_detail else error_detail
    return send_unified_response(
        status_code=exc.status_code,
        message=f"Lỗi: {message}",
        error=error_detail,
        path=request.url.path
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return send_unified_response(
        status_code=500,
        message="Lỗi hệ thống nghiêm trọng!",
        error=f"ERR-INTERNAL-500: {str(exc)}",
        path=request.url.path
    )


# 4. HÀM XỬ LÝ NGHIỆP VỤ NỘI BỘ
def calculate_team_metrics() -> tuple:
    total_tasks = len(tasks_db)
    if total_tasks == 0:
        return (0, 0, 0.0)

    completed_tasks = sum(1 for task in tasks_db if task["status"] == "done")
    completion_rate_percentage = round((completed_tasks / total_tasks) * 100, 1)

    return (total_tasks, completed_tasks, completion_rate_percentage)


def find_task(task_id: int) -> Optional[dict]:
    return next((t for t in tasks_db if t["id"] == task_id), None)


# 5. ENDPOINTS
@app.get("/tasks")
def get_all_tasks(request: Request, status: Optional[str] = None):
    filtered_tasks = tasks_db
    if status:
        filtered_tasks = [task for task in tasks_db if task["status"] == status]

    return send_unified_response(
        status_code=200,
        message="Lấy danh sách công việc thành công!",
        data=filtered_tasks,
        path=request.url.path
    )


@app.get("/tasks/{task_id}")
def get_task_by_id(request: Request, task_id: int):
    task = find_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="ERR-TASK-03: Task not found with the provided identifier.")

    return send_unified_response(
        status_code=200,
        message="Lấy chi tiết công việc thành công!",
        data=task,
        path=request.url.path
    )


@app.post("/tasks", status_code=201)
def create_task(request: Request, task_in: TaskCreateSchema):
    for task in tasks_db:
        if task["title"].strip().lower() == task_in.title.strip().lower():
            raise HTTPException(
                status_code=400,
                detail="ERR-TASK-01: Task conflict: Title field duplicates an existing record."
            )

    max_id = max([task["id"] for task in tasks_db]) if tasks_db else 0
    new_task = {
        "id": max_id + 1,
        "title": task_in.title,
        "description": task_in.description,
        "assignee": task_in.assignee.strip(),
        "priority": task_in.priority,
        "status": "todo",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    }
    tasks_db.append(new_task)

    return send_unified_response(
        status_code=201,
        message="Khởi tạo công việc mới thành công!",
        data=new_task,
        path=request.url.path
    )


@app.put("/tasks/{task_id}")
def update_task_status(request: Request, task_id: int, status_in: TaskStatusUpdateSchema):
    target_task = find_task(task_id)

    if not target_task:
        raise HTTPException(
            status_code=404,
            detail="ERR-TASK-03: Task not found with the provided identifier."
        )

    if target_task["status"] == "done":
        raise HTTPException(
            status_code=400,
            detail="ERR-TASK-04: Cannot update status. The task has already been completed."
        )

    target_task["status"] = status_in.status

    return send_unified_response(
        status_code=200,
        message="Cập nhật tiến độ công việc thành công!",
        data=target_task,
        path=request.url.path
    )


@app.delete("/tasks/{task_id}")
def delete_task(request: Request, task_id: int):
    task = find_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="ERR-TASK-03: Task not found with the provided identifier.")

    tasks_db.remove(task)

    return send_unified_response(
        status_code=200,
        message="Xóa công việc thành công!",
        data={"id": task_id},
        path=request.url.path
    )


@app.get("/tasks/analytics/dashboard")
def get_dashboard_analytics(request: Request):
    total_tasks, completed_tasks, completion_rate = calculate_team_metrics()

    dashboard_data = {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "completion_rate_percentage": completion_rate
    }

    return send_unified_response(
        status_code=200,
        message="Lấy số liệu thống kê hiệu suất nhóm thành công!",
        data=dashboard_data,
        path=request.url.path
    )