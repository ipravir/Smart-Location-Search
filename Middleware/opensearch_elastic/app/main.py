from contextlib import asynccontextmanager
from typing import Optional, List
from fastapi import FastAPI, Depends, Query, status
from opensearchpy import OpenSearch

from app.database import OpenSearchClientPool, get_db
from app.models import (
    IndexEnum, CountryDocument, RegionDocument, 
    SearchRequest, SearchResponse, SuggestionResponse,
    RegionDocument
)
from app.services import SearchService
from app.database import get_opensearch

@asynccontextmanager
async def lifespan(app: FastAPI):
    OpenSearchClientPool.connect()
    yield
    OpenSearchClientPool.close()


app = FastAPI(
    title="Production Geospatial Search API",
    version="2.0.0",
    lifespan=lifespan
)


@app.post("/api/v1/country", status_code=status.HTTP_201_CREATED)
def insert_country(
    doc: CountryDocument, 
    id: Optional[str] = Query(None),
    db: OpenSearch = Depends(get_db)
):
    doc_dict = doc.model_dump(exclude_none=True)
    return SearchService.index_document(db, IndexEnum.COUNTRY.value, doc_dict, id)


@app.post("/api/v1/region", status_code=status.HTTP_201_CREATED)
def insert_region(
    doc: RegionDocument, 
    id: Optional[str] = Query(None),
    db: OpenSearch = Depends(get_db)
):
    doc_dict = doc.model_dump(exclude_none=True)
    return SearchService.index_document(db, IndexEnum.REGIONS.value, doc_dict, id)


@app.get("/api/v1/suggest", response_model=List[SuggestionResponse])
def get_suggestions(
    index_name: IndexEnum = Query(...), 
    q: str = Query(...), 
    size: int = Query(5), 
    db: OpenSearch = Depends(get_db)
):
    return SearchService.get_suggestions(db, index_name, q, size)


@app.post("/api/v1/search", response_model=SearchResponse)
def search_documents(
    index_name: IndexEnum = Query(...), 
    request: SearchRequest = ..., 
    db: OpenSearch = Depends(get_db)
):
    return SearchService.search_index(db, index_name, request)


@app.post("/api/v1/region/bulk", status_code=200)
def bulk_create_regions(
    regions: List[RegionDocument],
    db: OpenSearch = Depends(get_opensearch)
):
    # Convert Pydantic models back to dicts for bulk handler
    return SearchService.bulk_index_regions(
        client=db, 
        documents=regions, 
        index=IndexEnum.REGIONS.value
    )