import logging
from typing import Dict, Any, List, Optional, Union
from opensearchpy import OpenSearch, OpenSearchException
from fastapi import HTTPException
from app.models import IndexEnum, SearchRequest, RegionDocument
from opensearchpy.helpers import bulk


logger = logging.getLogger("api.services")


class SearchService:

    # ------------------------------------------------------------------
    # Service 1 & 2: Insert Document (Country & Regions)
    # ------------------------------------------------------------------
    @staticmethod
    def index_document(
        client: OpenSearch, index: str, doc_data: Dict[str, Any], doc_id: str = None
    ) -> Dict[str, Any]:
        """Inserts or updates a document in OpenSearch."""
        try:
            # Filter out null values from payload
            payload = {k: v for k, v in doc_data.items() if v is not None}
            
            res = client.index(
                index=index,
                id=doc_id,
                body=payload,
                refresh="wait_for"
            )
            return {"id": res["_id"], "result": res["result"]}
        except OpenSearchException as e:
            logger.error(f"Error indexing to {index}: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Indexing failed: {str(e)}")

    # ------------------------------------------------------------------
    # Service 3: Search Suggestions (Autocomplete)
    # ------------------------------------------------------------------
    @staticmethod
    def get_suggestions(
        client: OpenSearch, index: IndexEnum, text: str, size: int
    ) -> List[Dict[str, Any]]:
        """Provides fast prefix search-as-you-type suggestions on Locnm and Altnm."""
        query_body = {
            "size": size,
            "_source": ["Locnm", "Altnm", "Iso2c"],
            "query": {
                "multi_match": {
                    "query": text,
                    "type": "bool_prefix",
                    "fields": [
                        "Locnm.suggest",
                        "Locnm.suggest._2gram",
                        "Locnm.suggest._3gram",
                        "Altnm.suggest",
                        "Altnm.suggest._2gram",
                        "Altnm.suggest._3gram"
                    ]
                }
            }
        }
        try:
            res = client.search(index=index.value, body=query_body)
            suggestions = []
            for hit in res["hits"]["hits"]:
                src = hit["_source"]
                matched_text = src.get("Locnm") or src.get("Altnm") or ""
                matched_field = "Locnm" if src.get("Locnm") else "Altnm"
                suggestions.append({
                    "id": hit["_id"],
                    "text": matched_text,
                    "field_matched": matched_field,
                    "iso2c": src.get("Iso2c")
                })
            return suggestions
        except OpenSearchException as e:
            logger.error(f"Suggestion error: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Suggestion error: {str(e)}")

    # ------------------------------------------------------------------
    # Service 4: Hybrid (Lexical + Semantic KNN) Filtered Search
    # ------------------------------------------------------------------
    @staticmethod
    @staticmethod
    def index_document(
        client: OpenSearch, index: str, doc_data: Dict[str, Any], doc_id: str = None
    ) -> Dict[str, Any]:
        try:
            payload = {k: v for k, v in doc_data.items() if v is not None}
            res = client.index(
                index=index,
                id=doc_id,
                body=payload,
                refresh="wait_for"
            )
            return {"id": res["_id"], "result": res["result"]}
        except OpenSearchException as e:
            logger.error(f"Error indexing to {index}: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Indexing failed: {str(e)}")

    @staticmethod
    def get_suggestions(
        client: OpenSearch, index: IndexEnum, text: str, size: int
    ) -> List[Dict[str, Any]]:
        query_body = {
            "size": size,
            "_source": ["Locnm", "Altnm", "Iso2c"],
            "query": {
                "multi_match": {
                    "query": text,
                    "type": "bool_prefix",
                    "fields": [
                        "Locnm.suggest",
                        "Locnm.suggest._2gram",
                        "Locnm.suggest._3gram",
                        "Altnm.suggest",
                        "Altnm.suggest._2gram",
                        "Altnm.suggest._3gram"
                    ]
                }
            }
        }
        try:
            res = client.search(index=index.value, body=query_body)
            suggestions = []
            for hit in res["hits"]["hits"]:
                src = hit["_source"]
                matched_text = src.get("Locnm") or src.get("Altnm") or ""
                matched_field = "Locnm" if src.get("Locnm") else "Altnm"
                suggestions.append({
                    "id": hit["_id"],
                    "text": matched_text,
                    "field_matched": matched_field,
                    "iso2c": src.get("Iso2c")
                })
            return suggestions
        except OpenSearchException as e:
            logger.error(f"Suggestion error: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Suggestion error: {str(e)}")

    @staticmethod
    def search_index(
        client: OpenSearch, index: IndexEnum, req: SearchRequest
    ) -> Dict[str, Any]:
        
        hybrid_queries = []
        target_field = req.search_field if req.search_field else "Altnm"

        search_fields = list({target_field, "Locnm"})

        # 1. Lexical Branch
        hybrid_queries.append(
            {
                "multi_match": {
                    "query": req.query,
                    "fields": search_fields,
                }
            }
        )        
        # if req.query:
        #     target_field = req.search_field if req.search_field else "Altnm"
        #     hybrid_queries.append({
        #         "match": {    
        #             target_field: {
        #                 "query": req.query
        #             }
        #         }
        #     })
            

        # 2. Neural Vector Branch
        if req.semantic_query:
            hybrid_queries.append({
                "neural": {
                    "content_embedding": {
                        "query_text": req.semantic_query,
                        "model_id": req.model_id,
                        "k": req.k
                    }
                }
            })

        # Fallback if neither query is present
        if not hybrid_queries:
            query_clause = {"match_all": {}}
        elif len(hybrid_queries) == 1:
            query_clause = hybrid_queries[0]
        else:
            query_clause = {
                "hybrid": {
                    "queries": hybrid_queries
                }
            }

        # Handle post-filter if present
        if req.filters:
            filter_clauses = []
            for field_name, value in req.filters.items():
                if isinstance(value, list):
                    filter_clauses.append({"terms": {field_name: value}})
                elif isinstance(value, dict):
                    filter_clauses.append({"range": {field_name: value}})
                else:
                    filter_clauses.append({"term": {field_name: value}})

            final_query = {
                "bool": {
                    "must": [query_clause],
                    "filter": filter_clauses
                }
            }
        else:
            final_query = query_clause

        body = {
            "_source": {
                "exclude": ["content_embedding"]
            },
            "from": req.from_val,
            "size": req.size,
            "query": final_query
        }

        try:
            res = client.search(index=index.value, body=body)
            hits = [hit["_source"] for hit in res["hits"]["hits"]]
            
            total_val = res["hits"]["total"]
            total = total_val["value"] if isinstance(total_val, dict) else total_val

            return {
                "total": total,
                "page": (req.from_val // req.size) + 1,
                "size": req.size,
                "hits": hits
            }
        except OpenSearchException as e:
            logger.error(f"Search failed on index '{index.value}': {str(e)}")
            raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

    @staticmethod
    def bulk_index_regions(
        client: OpenSearch,
        documents: Optional[List[Union[RegionDocument, Dict[str, Any]]]] = None,
        regions: Optional[List[Union[RegionDocument, Dict[str, Any]]]] = None,
        index: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Accepts regions or documents list and bulk-indexes them into OpenSearch.
        """
        # Allow either 'documents' or 'regions' parameter
        input_list = documents if documents is not None else regions

        if not input_list:
            return {"success_count": 0, "error_count": 0, "message": "No records provided"}

        target_index = index or IndexEnum.REGIONS.value
        actions = []
        excluded_fields = {"Cnflg", "__metadata"}

        for item in input_list:
            # 1. Convert Pydantic model to dict if needed
            if isinstance(item, RegionDocument):
                doc_dict = item.model_dump(exclude_unset=True)
            elif isinstance(item, dict):
                doc_dict = item.copy()
            else:
                continue

            # 2. Sanitize and clean dictionary
            clean_doc = {}
            for k, v in doc_dict.items():
                if v is None or k in excluded_fields:
                    continue
                
                if isinstance(v, str):
                    v = v.strip()
                    if not v:
                        continue
                
                clean_doc[k] = v

            # 3. Handle coordinate float conversions
            if "Lattd" in clean_doc:
                try:
                    clean_doc["Lattd"] = float(clean_doc["Lattd"])
                except (ValueError, TypeError):
                    clean_doc.pop("Lattd", None)

            if "Lngtd" in clean_doc:
                try:
                    clean_doc["Lngtd"] = float(clean_doc["Lngtd"])
                except (ValueError, TypeError):
                    clean_doc.pop("Lngtd", None)

            # 4. Extract Document ID (Locid)
            doc_id = f"{clean_doc.get('Iso2c')}_{clean_doc.get('Locid')}"
            
            action = {
                "_index": target_index,
                "_source": clean_doc
            }
            if doc_id:
                action["_id"] = str(doc_id)

            actions.append(action)

        try:
            # 5. Execute bulk operation
            success_count, errors = bulk(
                client=client,
                actions=actions,
                refresh="wait_for",
                raise_on_error=False
            )

            error_count = len(errors) if isinstance(errors, list) else 0

            return {
                "total_processed": len(actions),
                "success_count": success_count,
                "error_count": error_count,
                "errors": errors if error_count > 0 else []
            }

        except OpenSearchException as e:
            logger.error(f"OpenSearch bulk exception: {str(e)}")
            raise HTTPException(status_code=500, detail=f"OpenSearch bulk error: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error during bulk region processing: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Bulk processing failed: {str(e)}")