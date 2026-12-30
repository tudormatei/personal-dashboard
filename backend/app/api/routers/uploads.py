from io import BytesIO

from fastapi import APIRouter, File, UploadFile, status

from ...schemas.bank import UploadResponse
from ...schemas.investments import XtbUploadResponse
from ...services.xtb_import import is_xtb_workbook
from .bank import upload_bank
from .investments import upload_xtb

router = APIRouter(prefix="/uploads")


@router.post("/excel", status_code=status.HTTP_201_CREATED)
def upload_excel(file: UploadFile = File(...)) -> UploadResponse | XtbUploadResponse:
    is_xtb = is_xtb_workbook(BytesIO(file.file.read()))
    file.file.seek(0)

    return upload_xtb(file) if is_xtb else upload_bank([file])
