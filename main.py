import os
from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.concurrency import contextmanager_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pymongo.errors import ConnectionFailure

from api_client import read_json
import storage
from models import APIError, Project, ProjectInput, ProjectStatus, ProjectUpdate, ValidationErrorResponse

PROJECT_NOT_FOUND = "Проект не найден"
PROJECT_CONFLICT = "Карточка уже изменена. Откройте актуальную версию и повторите сохранение"
DATABASE_UNAVAILABLE = "База данных недоступна"
VALIDATION_RESPONSE = {
    422: {"model": ValidationErrorResponse, "description": "Ошибка в данных запроса"}
}
PROJECT_RESPONSES = {
    404: {"model": APIError, "description": PROJECT_NOT_FOUND},
    **VALIDATION_RESPONSE,
}
VALIDATION_MESSAGES = {
    "missing": "Обязательное поле",
    "extra_forbidden": "Неизвестное поле",
    "json_invalid": "Некорректный JSON",
    "model_attributes_type": "Ожидается объект JSON",
    "model_type": "Ожидается объект JSON",
    "list_type": "Ожидается список",
    "string_type": "Ожидается строка",
    "string_too_short": "Введите непустое значение",
    "string_pattern_mismatch": "Укажите значение в одну строку без переносов",
    "int_type": "Ожидается целое число",
    "int_parsing": "Ожидается целое число",
    "greater_than_equal": "Значение должно быть не меньше 1",
    "literal_error": "Выберите статус: «Запланирован», «В работе» или «Завершён»",
    "url_type": "Введите адрес ссылки",
    "url_parsing": "Введите корректный URL",
    "url_syntax_violation": "Введите корректный URL",
    "url_scheme": "Используйте http:// или https://",
    "url_too_long": "Адрес ссылки слишком длинный",
    "uuid_parsing": "Введите UUID проекта",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with contextmanager_in_threadpool(storage.open_projects()) as projects:
        app.state.projects = projects
        yield


app = FastAPI(
    title="Каталог учебных проектов",
    lifespan=lifespan,
    responses={503: {"model": APIError, "description": DATABASE_UNAVAILABLE}},
)


@app.exception_handler(RequestValidationError)
async def invalid_request(_request: Request, error: RequestValidationError) -> JSONResponse:
    issues = [
        {
            "loc": issue["loc"],
            "msg": VALIDATION_MESSAGES.get(issue["type"], "Проверьте значение"),
            "type": issue["type"],
        }
        for issue in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": issues})


@app.exception_handler(ConnectionFailure)
async def database_unavailable(_request: Request, _error: ConnectionFailure) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": DATABASE_UNAVAILABLE})


@app.get("/projects", summary="Список проектов")
def list_projects(
    request: Request, q: str = "", technology: str = "", status: ProjectStatus | None = None
) -> list[Project]:
    return storage.list_projects(request.app.state.projects, q, technology, status)


@app.get("/projects/{project_id}", summary="Открыть проект", responses=PROJECT_RESPONSES)
def get_project(project_id: UUID, request: Request) -> Project:
    project = storage.get_project(request.app.state.projects, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail=PROJECT_NOT_FOUND)
    return project


@app.post(
    "/projects", summary="Создать проект", status_code=201, responses=VALIDATION_RESPONSE
)
def create_project(data: ProjectInput, request: Request) -> Project:
    return storage.create_project(request.app.state.projects, data)


@app.put(
    "/projects/{project_id}",
    summary="Сохранить проект",
    description="Передайте все поля карточки, включая списки технологий, ссылок и текущую версию.",
    responses={
        **PROJECT_RESPONSES,
        409: {"model": APIError, "description": PROJECT_CONFLICT},
    },
)
def replace_project(project_id: UUID, data: ProjectUpdate, request: Request) -> Project:
    try:
        project = storage.replace_project(request.app.state.projects, project_id, data)
    except storage.ProjectVersionConflict as exc:
        raise HTTPException(status_code=409, detail=PROJECT_CONFLICT) from exc
    if project is None:
        raise HTTPException(status_code=404, detail=PROJECT_NOT_FOUND)
    return project


@app.delete(
    "/projects/{project_id}",
    summary="Удалить проект",
    status_code=204,
    responses=PROJECT_RESPONSES,
)
def delete_project(project_id: UUID, request: Request) -> Response:
    if not storage.delete_project(request.app.state.projects, project_id):
        raise HTTPException(status_code=404, detail=PROJECT_NOT_FOUND)
    return Response(status_code=204)


@app.get("/report", summary="Получить сводку сервиса отчётов", responses={502: {"model": APIError}})
def report() -> dict[ProjectStatus, int]:
    return read_json(os.environ["REPORT_URL"] + "/report")


@app.get("/", summary="Каталог в браузере", response_class=FileResponse)
def catalog():
    return FileResponse("index.html", media_type="text/html")


@app.get("/catalog.js", summary="Сценарий веб-клиента", response_class=FileResponse)
def catalog_script():
    return FileResponse("catalog.js", media_type="text/javascript")
