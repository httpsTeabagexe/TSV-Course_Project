import os
from contextlib import contextmanager

from pymongo import MongoClient


@contextmanager
def open_projects():
    uri = os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017")
    with MongoClient(uri, serverSelectionTimeoutMS=5000) as client:
        client.admin.command("ping")
        projects = client["tsv_course_project"]["projects"]
        projects.create_index("id", unique=True)
        yield projects
