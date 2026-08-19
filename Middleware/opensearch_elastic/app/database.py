from typing import Optional
from opensearchpy import OpenSearch
from app.config import settings
import urllib3

# Suppress unverified HTTPS warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class OpenSearchClientPool:
    client: Optional[OpenSearch] = None

    @classmethod
    def connect(cls) -> None:
        if cls.client is None:
            auth = (
                (settings.OPENSEARCH_USERNAME, settings.OPENSEARCH_PASSWORD)
                if settings.OPENSEARCH_USERNAME
                else None
            )

            cls.client = OpenSearch(
                hosts=[settings.OPENSEARCH_HOST],
                http_auth=auth,
                use_ssl=settings.OPENSEARCH_HOST.startswith("https"),
                verify_certs=settings.OPENSEARCH_VERIFY_CERTS,
                maxsize=settings.OPENSEARCH_MAX_CONNECTIONS,
                retry_on_timeout=True,
                max_retries=3,
            )

    @classmethod
    def close(cls) -> None:
        if cls.client is not None:
            cls.client.close()
            cls.client = None

    @classmethod
    def get_client(cls) -> OpenSearch:
        if cls.client is None:
            raise RuntimeError("OpenSearch client is not initialized. Call connect() first.")
        return cls.client


def get_db() -> OpenSearch:
    return OpenSearchClientPool.get_client()


def get_opensearch():
    client = OpenSearch(
    hosts=[settings.OPENSEARCH_HOST],
    http_auth=(settings.OPENSEARCH_USERNAME, settings.OPENSEARCH_PASSWORD),
    use_ssl=settings.OPENSEARCH_HOST.startswith("https"),
    verify_certs=settings.OPENSEARCH_VERIFY_CERTS,
    ssl_show_warn=False,
    )
    try:
        yield client
    finally:
        client.close()