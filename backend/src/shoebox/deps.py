"""Dependency-injection aliases."""

from typing import Annotated

from fastapi import Depends, Request

from shoebox.services.state_store import StateStore
from shoebox.settings import Settings, get_settings


def _store(request: Request) -> StateStore:
    return request.app.state.store  # type: ignore[no-any-return]


StateDep = Annotated[StateStore, Depends(_store)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
