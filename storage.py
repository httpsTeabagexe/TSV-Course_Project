import logging
import os
import re
import threading
from contextlib import contextmanager
from uuid import UUID, uuid4

from pymongo import MongoClient, ReturnDocument
from pymongo.collection import Collection
from pymongo.errors import ConnectionFailure

from models import Project, ProjectInput, ProjectUpdate

logger = logging.getLogger(__name__)
_init_lock = threading.Lock()
_initialized_collections: set[int] = set()


class ProjectVersionConflict(Exception):
    pass


def _ensure_initialized(collection: Collection) -> None:
    key = id(collection)
    if key in _initialized_collections:
        return
    with _init_lock:
        if key in _initialized_collections:
            return
        collection.create_index("id", unique=True)
        collection.update_many({"version": {"$exists": False}}, {"$set": {"version": 1}})
        _initialized_collections.add(key)


@contextmanager
def open_projects():
    uri = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")
    with MongoClient(uri, serverSelectionTimeoutMS=5000) as client:
        projects = client["tsv_course_project"]["projects"]
        try:
            client.admin.command("ping")
            _ensure_initialized(projects)
        except ConnectionFailure as exc:
            logger.warning("MongoDB is unavailable on startup (%s): %s", uri, exc)
        try:
            yield projects
        finally:
            _initialized_collections.discard(id(projects))


def list_projects(collection: Collection, q: str, technology: str, status: str | None) -> list[Project]:
    _ensure_initialized(collection)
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
    _ensure_initialized(collection)
    document = collection.find_one({"id": str(project_id)}, {"_id": 0})
    return Project.model_validate(document) if document is not None else None


def create_project(collection: Collection, data: ProjectInput) -> Project:
    _ensure_initialized(collection)
    project = Project(id=uuid4(), version=1, **data.model_dump())
    collection.insert_one(project.model_dump(mode="json"))
    return project


def replace_project(
    collection: Collection, project_id: UUID, data: ProjectUpdate
) -> Project | None:
    _ensure_initialized(collection)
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
    _ensure_initialized(collection)
    return collection.delete_one({"id": str(project_id)}).deleted_count == 1
