from typing import Dict, Any, List, Optional, Union
from enum import Enum
from pydantic import BaseModel, Field


class IndexEnum(str, Enum):
    COUNTRY = "country"
    REGIONS = "regions"


class BaseDocument(BaseModel):
    Iso2c: Optional[str] = Field(None, max_length=2)
    Locty: Optional[str] = None
    Locnm: Optional[str] = None
    Ascin: Optional[str] = None
    Altnm: Optional[str] = None
    Lattd: Optional[float] = Field(None, ge=-90.0, le=90.0)
    Lngtd: Optional[float] = Field(None, ge=-180.0, le=180.0)
    content_embedding: Optional[List[float]] = None

    model_config = {
        "extra": "ignore"  # Automatically ignores unknown attributes like __metadata or Cnflg
    }

class RegionDocument(BaseDocument):
    Locid: Optional[Union[str, int]] = None

class CountryDocument(BaseDocument):
    Iso3c: Optional[str] = Field(None, max_length=3)
    Phncd: Optional[str] = None
    Txtdr: Optional[str] = None
    Locle: Optional[str] = None
    Cntnt: Optional[str] = None
    Dscrp: Optional[str] = None
    Cntnm: Optional[str] = None
    Cpitl: Optional[str] = None
    Arask: Optional[float] = Field(None, ge=0.0)
    Waers: Optional[str] = None
    Curnm: Optional[str] = None


class RegionDocument(BaseDocument):
    Locid: Optional[str] = None


class SearchRequest(BaseModel):
    query: Optional[str] = Field(None, description="Lexical search text (e.g. 'AMERICA')")
    search_field: Optional[str] = Field("Altnm", description="Field to run lexical match against")
    semantic_query: Optional[str] = Field(None, description="Semantic text query for neural embedding search")
    model_id: str = Field("aWyk8Z8BGmaALHbLnwsW", description="ML Commons model ID in OpenSearch")
    k: int = Field(5, ge=1, le=100, description="Number of nearest neighbors for neural vector search")
    filters: Optional[Dict[str, Any]] = Field(None, description="Dynamic filters")
    from_val: int = Field(0, alias="from", ge=0)
    size: int = Field(10, ge=1, le=100)

    model_config = {
        "populate_by_name": True
    }


class SuggestionResponse(BaseModel):
    id: str
    text: str
    field_matched: str
    iso2c: Optional[str] = None


class SearchResponse(BaseModel):
    total: int
    page: int
    size: int
    hits: List[Dict[str, Any]]