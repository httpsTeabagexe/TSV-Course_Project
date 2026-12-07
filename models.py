from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints

ProjectStatus = Literal["Запланирован", "В работе", "Завершён"]
NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ProjectLink(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: NonEmptyText = Field(description="Название ссылки", examples=["Репозиторий"])
    url: HttpUrl = Field(description="Адрес ссылки", examples=["https://example.org/catalog"])


class ProjectInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: NonEmptyText = Field(
        description="Название проекта", examples=["Каталог учебных работ"]
    )
    description: str = Field(description="Краткое описание проекта")
    status: ProjectStatus = Field(description="Текущий статус проекта")
    technologies: list[NonEmptyText] = Field(
        description="Технологии проекта", examples=[["Python", "MongoDB"]]
    )
    links: list[ProjectLink] = Field(description="Ссылки на репозиторий, демонстрацию и документацию")


class Project(ProjectInput):
    id: UUID = Field(description="Идентификатор проекта")


class APIError(BaseModel):
    detail: str


class ValidationIssue(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class ValidationErrorResponse(BaseModel):
    detail: list[ValidationIssue]
