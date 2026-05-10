"""POST /api/process — load demo data or process uploaded files."""

from typing import Annotated

from fastapi import APIRouter, File, Query, UploadFile, status

from shoebox.deps import SettingsDep, StateDep
from shoebox.domain.models import Report
from shoebox.services.ingest import ingest_demo, ingest_uploads

router = APIRouter()


@router.post(
    "/process",
    status_code=status.HTTP_201_CREATED,
    response_model=Report,
    summary="Process a shoebox of files (or load the bundled demo data)",
    responses={
        422: {"description": "No usable files were found in the upload."},
    },
)
async def process(
    store: StateDep,
    settings: SettingsDep,
    demo: Annotated[bool, Query(description="If true, ignore `files` and load bundled demo data.")] = False,
    files: Annotated[list[UploadFile] | None, File(description="PDF / xlsx / txt / images")] = None,
) -> Report:
    if demo or not files:
        report = ingest_demo(settings)
    else:
        report = await ingest_uploads(files)
    store.replace(report)
    return report
