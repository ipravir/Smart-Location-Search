
# Smart location search in SAP: combining hybrid vector retrieval with dynamic UI5 map plotting

What happens when you combine natural language location queries, local open-source LLMs, and enterprise SAP ERP data? You get a powerful hybrid spatial AI assistant.

This post walks through an end-to-end proof of concept built using the **Model Context Protocol (MCP)** on **SAP BTP** — connecting a Dockerized **Ollama** model and an **OpenSearch** vector index with on-premise **SAP OData** services. The setup takes a natural language spatial request and plots the matching location as an interactive pin on an SAPUI5 map.

## Architecture at a glance

Before diving into the setup, here's how a request flows through the system:

1. The user types a location query into the SAPUI5 map app.
2. The MCP orchestrator (FastAPI + FastMCP) receives the request.
3. Ollama (running locally) classifies the intent and extracts the location name.
4. Based on the routing decision, the request goes to **either**:
   - the SAP OData service, reached through the SAP Cloud Connector, or
   - the OpenSearch semantic vector index.
5. The result comes back and is plotted as a pin on the SAPUI5 map.

> **📊 Add here:** a rendered architecture / data flow diagram showing this end-to-end path (SAPUI5 → MCP orchestrator → Ollama → routing → SAP OData / OpenSearch → map). A simple boxes-and-arrows diagram works well here — it gives readers a mental map before they read the implementation details below.

```mermaid
flowchart TD
    A[SAPUI5 map app<br/>user types location query] --> B[MCP orchestrator<br/>FastAPI + FastMCP]
    B --> C[Ollama LLM<br/>extracts intent & location]
    C --> D{Routing decision<br/>SAP OData or OpenSearch}
    D -->|SAP| E[SAP OData service<br/>via SAP Cloud Connector]
    D -->|Semantic| F[OpenSearch index<br/>vector search]
    E --> G[SAPUI5 map<br/>pins plotted]
    F --> G
```

---

## 1. SAP ABAP on-premise and cloud connectivity setup

To manage location data, the SAP backend uses three simple custom database tables:

- `ZGEO_COUNTTRY`
- `ZGEO_CNTRY_DTAIL`
- `ZGEO_CNTRY_FLAG`

Using transaction **SEGW**, we created an OData V2 service with an entity set called `locationSet`, with custom ABAP code to fetch and return location details whenever a user searches by a location name.

> **📸 Add here:** a screenshot of the `locationSet` entity in SEGW, and a screenshot showing the total row count in `ZGEO_CNTRY_DTAIL` (this is a good moment to show the reader how much data the table holds — it sets up the performance discussion later in the post).

## 2. Dockerizing Ollama

To run AI models locally, we installed Ollama using the official Docker image (`ollama/ollama`).

**Start the container.** Deploy and run the Ollama container locally with Docker.

**Download the AI models.** Once the container is running, pull the required models from the [Ollama Library](https://ollama.com/library):

```bash
docker exec -it ollama ollama pull <model_name>
```

**Bridge to SAP BTP.** Finally, create a Cloud-to-On-Premises mapping in the **SAP Cloud Connector**. This lets the SAP BTP Destination service securely reach the local Ollama instance running inside Docker.

> **📸 Cloud Connector — system mapping**
> ![Cloud Connector system mapping showing the Ollama virtual host configuration](images/cloud-connector-system-mapping.png)
> *Edit System Mapping screen: virtual host `ollama-local`, port `11434`, mapped to the internal Docker host.*

> **📸 Cloud Connector — resource access**
> ![Cloud Connector resource access paths for the Ollama virtual host](images/cloud-connector-resource-access.png)
> *Resources exposed under `ollama-local:11434` — `/api` and `/ollama-mcp`, both with "Path and All Sub-Paths" access.*

To make sure the connection between Ollama, Docker, and the SAP Cloud Connector works smoothly, update the environment variables (ENV) in the Docker configuration. Check these under the **Inspect** section of your Docker container:

- **`OLLAMA_HOST=0.0.0.0`** — forces Ollama to listen on all network interfaces instead of just localhost inside the container. This allows external connections from the SAP Cloud Connector.
- **`OLLAMA_ORIGINS=*`** — allows requests from any origin, preventing CORS errors when SAP BTP sends API requests.
- **`OLLAMA_NUM_THREADS`** — controls the number of CPU threads assigned to Ollama, so it doesn't consume all host system memory and CPU during AI processing.

These variables can be set when starting the container, or added to your `docker-compose.yml` file.

## 3. MCP development

The initial environment setup follows the steps from an earlier blog: [Consume Machine Learning API in SAPUI5, SAP Build, SAP ABAP Cloud and SAP](https://community.sap.com/t5/technology-blog-posts-by-members/consume-machine-learning-api-in-sapui5-sap-build-sap-abap-cloud-and-sap/ba-p/13620596).

### BTP Destination Helper (`BTPDestinationHelper`)

- **Service binding extraction** — uses `cfenv.AppEnv` to read `VCAP_SERVICES` credentials directly from Cloud Foundry bindings, for both the destination and connectivity services.
- **Two-step authentication flow:**
  1. Request a bearer token from the BTP Destination service OAuth server (`/oauth/token`).
  2. Query the BTP Destination Configuration API (`/destination-configuration/v1/destinations/{dest_name}`) to get the target system URL, proxy settings, and pre-negotiated authentication headers.
- **On-premise Cloud Connector proxy routing** — when `ProxyType` is `OnPremise`, the helper queries the BTP Connectivity Service OAuth endpoint for a proxy access token, adds `Proxy-Authorization` and `SAP-Connectivity-SCC-Location_ID` headers, and routes traffic through the SAP Cloud Connector tunnel.

### Dual-source data layer (`GeoService`)

- **Unified destination abstraction** — handles connectivity for both the on-premise OData and the local OpenSearch middleware endpoints.
- **Approach A — direct OData gateway (`get_location_info`)** — targets `/sap/opu/odata/sap/ZGEO_SRV/locationSet`, builds a `$filter=Locnm eq '{location_name}'` query, and handles both OData V2 (`d.results`) and V4 (`value`) response shapes.

### Local LLM service (`OllamaService`)

- **Flexible endpoint resolution** — automatically formats the target URL to handle base URLs with or without an existing `/api` prefix (resolving to `/api/generate`).
- **Non-streaming inference** — sets `"stream": false` in the payload for a complete, atomic JSON response, suitable for a programmatic orchestrator.
- **Fault-tolerant connection handling** — catches `httpx.ConnectError` specifically, to give helpful debugging messages for BTP-to-on-premise connectivity failures.

### Intelligent routing orchestrator (`MultiServiceSAPOrchestrator`)

- **Intent classification and parameter extraction** — sends the raw user prompt to Ollama with instructions to return strict JSON, classifies the query as `GEO_LOCATION` or `UNKNOWN`, and extracts the target `location_name`. Includes cleanup for markdown artifacts in the LLM's JSON output.
- **Dynamic execution path** (the `sap_os` routing switch):
  - Asks the user for clarification if `location_name` is missing or null.
  - `sap_os == "SAP"` → routes to the OData service (`ZGEO_SRV`) for exact ERP relational data.
  - `sap_os != "SAP"` → routes to the OpenSearch API for semantic, vector-based location retrieval.
- **Unknown intent fallback** — generates a helpful default response explaining the assistant's capabilities when a query falls outside the location domain.

### MCP server and REST interface (FastAPI + FastMCP)

- **Protocol and transport dual-hosting** — exposes standard REST endpoints (`/test/geo`, `/test/smart-query`) for testing and for the SAPUI5 frontend, and mounts a **FastMCP** server on `/mcp` to serve standard MCP clients (for example, Claude Desktop or BTP AI Core).
- **CORS and header exposure** — applies `CORSMiddleware` to both the main FastAPI instance and the nested FastMCP Starlette app, and explicitly exposes the MCP session headers (`mcp-session-id`, `mcp-protocol-version`) needed for cross-origin SSE session tracking in browser apps like SAPUI5.

> **📸 Add here:** a screenshot of the MCP deployment — for example the running FastAPI/FastMCP service logs, the `/mcp` endpoint responding, or an MCP client (like Claude Desktop) successfully listing the tools exposed by this server. This is a good visual proof point that the MCP layer is live and reachable.

## 4. The application

A simple SAPUI5 application was built to verify the MCP service works end to end.

> **📸 SAPUI5 map app — SAP search**
> ![SAPUI5 map application with a SAP search returning a location pin](images/ui5-map-test.png)
> *A search for "Route me to Kolkata" plots a pin at the correct location — confirming the OData path works.*

It works as expected.

## 5. Challenges: performance bottlenecks in text-based location queries

- **Non-primary-key searches** — the location name field is not a primary key in the SAP database tables, which causes full table scans and slower response times as the dataset grows.
- **Complex partial matching** — using the ABAP `CS` (Contains String) operator takes more database processing time than a direct key lookup.
- **Case-sensitivity overhead** — users enter location names in different formats (`prague`, `PRAGUE`, `Prague`). Handling these variations without exact database keys adds extra search delay.

> **📸 Add here:** a screenshot of the total record count in the SAP location table (for example, a query result or table view showing row count) — this backs up the "grows slower as the dataset grows" point with real numbers.

## 6. The fix: OpenSearch with semantic vector indexing

To solve slow OData queries and case-sensitivity issues, we introduced **OpenSearch with semantic vector indexing**. By converting location text into vector embeddings, the system understands user intent well enough to match names regardless of casing, typos, or partial text. Indexing location attributes in OpenSearch delivers millisecond query speeds while removing the heavy scanning load from the SAP backend.

To spin up OpenSearch locally with Docker, follow David Tippett's setup walkthrough, *Getting Started with Semantic Search in OpenSearch* ([video](https://www.youtube.com/watch?v=lpQiJGpeeWU)). Following that walkthrough, we configured a local OpenSearch environment and created a dedicated **regions** index.

A `SearchService` class then integrates FastAPI with OpenSearch, managing spatial data (countries and regions) with direct indexing, autocomplete, hybrid vector search, and bulk operations.

### Core components

- **`index_document`** — handles single-document ingestion. Cleans out `None` values and uses `refresh="wait_for"` so inserted records are instantly searchable.
- **`search_index`** — executes hybrid location queries by combining:
  - **Lexical search** — multi-match text search across target fields.
  - **Neural vector search** — KNN semantic matching via ML embeddings (`content_embedding`).
  - **Filtering and pagination** — post-filters results by term or range, and strips the dense vector embeddings from the output payload to keep latency low.
- **`bulk_index_regions`** — a high-performance batch processor using OpenSearch's bulk helper. Handles Pydantic model serialization, strips metadata, converts lat/long to floats, and builds compound primary keys (`{Iso2c}_{Locid}`).

> **📸 Add here:** a screenshot of the OpenSearch **regions** index showing the total document count (for example, from OpenSearch Dashboards or a `_count` API response). Placing this next to the SAP table record count from section 5 makes a nice before/after comparison for the reader.

To make the service ready and fully accessible across the SAP ecosystem, it was containerized and securely linked to SAP BTP:

- **Local containerization** — deployed into a lightweight Docker container for consistent runtime performance, easy scaling, and isolated dependency management.
- **Secure enterprise connectivity** — a tunnel to the SAP landscape via SAP Cloud Connector, for safe cross-network communication without exposing backend systems to the public internet.
- **BTP destination orchestration** — the containerized endpoint is integrated with SAP BTP Destinations, for centralized, authenticated endpoint management.

Then a second retrieval path was added — **Approach B: vector/semantic search (`get_location_info_os`)**:

- Targets the local Dockerized OpenSearch REST API (`/api/v1/search`).
- Sends a semantic vector payload (`query`, `search_field`, `model_id`, `k`, `size`) to retrieve contextually matched records.

## The result

> **📸 OpenSearch semantic result**
> ![SAPUI5 map showing the OpenSearch semantic search result for a Prague query](images/opensearch-semantic-result.png)
> *The search string was "Route me toPrague" — no space, and via the OpenSearch path — but thanks to the semantic matching, the result correctly resolves to Prague and plots "Pražský hrad" (Prague Castle) with full country details.*

Notice the search string contains `toPrague` with no space between the words, and the results related to Prague still come back correctly as map pins. That's the semantic matching doing its job.

---

## Key takeaways

- **MCP on SAP BTP** is a practical way to bridge natural language interfaces with both structured (OData) and unstructured/semantic (OpenSearch) enterprise data sources.
- **The SAP Cloud Connector** is the piece that makes local Docker services (Ollama, OpenSearch) securely reachable from BTP, without exposing them to the public internet.
- **Hybrid retrieval** — exact key lookups for structured queries, vector search for fuzzy or natural language queries — solves the case-sensitivity and performance problems that plain OData search runs into as data grows.
- **The routing orchestrator** is the brain of the setup: it decides, per request, whether to go to SAP or to OpenSearch, based on intent classification from a local LLM.
