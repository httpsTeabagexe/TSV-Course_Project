import os
import re
from contextlib import contextmanager
from uuid import UUID, uuid4

from pymongo import MongoClient, ReturnDocument
from pymongo.collection import Collection

from models import Project, ProjectInput, ProjectUpdate


class ProjectVersionConflict(Exception):
    pass


@contextmanager
def open_projects():
    uri = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")
    with MongoClient(uri, serverSelectionTimeoutMS=5000) as client:
        client.admin.command("ping")
        projects = client["tsv_course_project"]["projects"]
        projects.create_index("id", unique=True)
        projects.update_many({"version": {"$exists": False}}, {"$set": {"version": 1}})
        yield projects


def list_projects(collection: Collection, q: str, technology: str, status: str | None) -> list[Project]:
    filters = {}
    if q.strip():
        filters["title"] = {"$regex": re.escape(q.strip()), "$options": "i"}
    if technology.strip():
        filters["technologies"] = {"$regex": "^" + re.escape(technology.strip()) + "$", "$options": "i"}
    if status:
        filters["status"] = status
    documents = collection.find(filters, {"_id": 0}).sort("_id")
    return [Project.model_validate(document) for document in documents]


def get_project(collection: Collection, project_id: UUID) -> Project | None:
    document = collection.find_one({"id": str(project_id)}, {"_id": 0})
    return Project.model_validate(document) if document is not None else None


def create_project(collection: Collection, data: ProjectInput) -> Project:
    project = Project(id=uuid4(), version=1, **data.model_dump())
    collection.insert_one(project.model_dump(mode="json"))
    return project


def replace_project(
    collection: Collection, project_id: UUID, data: ProjectUpdate
) -> Project | None:
    payload = data.model_dump(mode="json", exclude={"version"})
    document = collection.find_one_and_update(
        {"id": str(project_id), "version": data.version},
        {"$set": payload, "$inc": {"version": 1}},
        projection={"_id": 0},
        return_document=ReturnDocument.AFTER,
    )
    if document is None:
        if collection.find_one({"id": str(project_id)}, {"_id": 1}) is not None:
            raise ProjectVersionConflict
        return None
    return Project.model_validate(document)


def delete_project(collection: Collection, project_id: UUID) -> bool:
    return collection.delete_one({"id": str(project_id)}).deleted_count == 1
