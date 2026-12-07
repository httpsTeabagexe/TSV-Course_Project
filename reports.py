import os
from typing import get_args

from fastapi import FastAPI

from api_client import read_json
from models import APIError, ProjectStatus

app = FastAPI(title="Отчёты по учебным проектам")


@app.get("/report", summary="Число проектов по каждому статусу", responses={502: {"model": APIError}})
def report() -> dict[ProjectStatus, int]:
    counts = dict.fromkeys(get_args(ProjectStatus), 0)
    projects = read_json(os.environ["API_URL"] + "/projects")
    for project in projects:
        counts[project["status"]] += 1
    return counts
