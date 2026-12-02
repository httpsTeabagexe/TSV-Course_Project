from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.concurrency import contextmanager_in_threadpool

from models import Project
from storage import open_projects


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with contextmanager_in_threadpool(open_projects()) as projects:
        app.state.projects = projects
        yield


app = FastAPI(title="Каталог учебных проектов", lifespan=lifespan)


@app.get("/projects", summary="Список проектов")
def list_projects(request: Request) -> list[Project]:
    documents = request.app.state.projects.find({}, {"_id": 0}).sort("_id")
    return [Project.model_validate(document) for document in documents]
