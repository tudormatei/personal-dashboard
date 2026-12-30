from datetime import date

from pydantic import BaseModel


class ImportCoverage(BaseModel):
    source: str
    records: int
    first_date: date
    last_date: date
