from typing import List, Optional
from pydantic import BaseModel, Field


class PathwayRequest(BaseModel):
    start: str = Field(...)
    end: str = Field(...)

    class Config:
        allowed_population_by_field_name = True
        arbitrary_types_allowed = True
        schema_extra = {
            "example" : {
                "start": "beta-Carotene",
                "end": "Astaxanthin"
            }
        }

        