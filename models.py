from uuid import UUID

from pydantic import BaseModel


class SearchItem(BaseModel):
    id: UUID
    name: str
    description: str | None = None
    category: str | None = None


class TaskIn(SearchItem):
    pass


class PluginIn(SearchItem):
    graph_type: str | None = None
    plugin_type: str | None = None


class SearchPage(BaseModel):
    items: list[SearchItem]
    page: int
    has_previous: bool
    has_next: bool
