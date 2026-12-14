import re
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, HttpUrl, StrictInt, StringConstraints
from pydantic_core import PydanticCustomError

ProjectStatus = Literal["Запланирован", "В работе", "Завершён"]
NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
LINE_BREAK_RE = re.compile(r"[\r\n\v\f\x85\u2028\u2029]")


def _reject_line_breaks(value: object) -> object:
    if isinstance(value, str) and LINE_BREAK_RE.search(value):
        raise PydanticCustomError("string_pattern_mismatch", "Value must be a single line")
    return value


SingleLineText = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        pattern=r"^[^\r\n\v\f\x85\u2028\u2029]+$",
    ),
    BeforeValidator(_reject_line_breaks),
]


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
    technologies: list[SingleLineText] = Field(
        description="Технологии проекта (каждая в одну строку)", examples=[["Python", "MongoDB"]]
    )
    links: list[ProjectLink] = Field(description="Ссылки на репозиторий, демонстрацию и документацию")


class ProjectUpdate(ProjectInput):
    version: StrictInt = Field(ge=1, description="Текущая версия карточки", examples=[1])


class Project(ProjectUpdate):
    id: UUID = Field(description="Идентификатор проекта")


class APIError(BaseModel):
    detail: str


class ValidationIssue(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class ValidationErrorResponse(BaseModel):
    detail: list[ValidationIssue]
