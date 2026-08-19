import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastmcp import FastMCP
from pydantic import BaseModel
from app.services.odata_service import ODataService
from app.services.geo_service import GeoService
from app.services.ollama_service import OllamaService
from app.services.mcp_orchestrator import MultiServiceSAPOrchestrator

# 1. Initialize FastAPI Application
app = FastAPI(title="SAP BTP Multi-Domain MCP Server Hub", version="2.0.0")

# 2. Add CORS Middleware (Required for SAPUI5 minimcp App Integration)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust to specific SAPUI5 host domain in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 3. Initialize FastMCP Server Instance
mcp = FastMCP(
    name="sap-mcp-server",
    instructions="Multi-domain SAP Gateway (Material & Geo) and Ollama LLM MCP Orchestrator."
)

# 4. Instantiate Services
odata_service = ODataService()
geo_service = GeoService()
ollama_service = OllamaService()
orchestrator = MultiServiceSAPOrchestrator()


# -------------------------------------------------------------------
# Direct MCP Tools (For LLM / Claude Desktop / BTP AI Core)
# -------------------------------------------------------------------
@mcp.tool(
    name="get_sap_material_info",
    description="Fetch material details from SAP ERP via ZMATINFO_SRV service using Material Number (MATNR)."
)
async def get_sap_material_info(matnr: str) -> dict:
    return await odata_service.get_material_info(matnr=matnr)


@mcp.tool(
    name="get_sap_geo_info",
    description="Fetch geographic details from SAP ERP via ZGEO_ALL_SRV service using Location Name."
)
async def get_sap_geo_info(location_name: str) -> dict:
    return await geo_service.get_location_info(location_name=location_name)


@mcp.tool(
    name="query_sap_assistant",
    description="Intelligent SAP assistant. Dynamically determines whether the query relates to Material or Location data, fetches SAP records, and processes context via Ollama."
)
async def query_sap_assistant(prompt: str, model: str = "phi4-mini:latest") -> dict:
    return await orchestrator.process_user_request(user_instruction=prompt, model=model)


# -------------------------------------------------------------------
# REST API Schemas & Endpoints (For Testing & SAPUI5 Frontends)
# -------------------------------------------------------------------
class SmartQueryRequest(BaseModel):
    prompt: str
    model: str = "phi4-mini:latest"


class GeoRequest(BaseModel):
    location_name: str


class MaterialRequest(BaseModel):
    matnr: str


@app.get("/health")
def health_check():
    return {"status": "UP", "service": "SAP BTP Multi-Service Gateway"}


@app.post("/test/odata")
async def test_odata_endpoint(req: MaterialRequest):
    return await odata_service.get_material_info(matnr=req.matnr)


@app.post("/test/geo")
async def test_geo_endpoint(req: GeoRequest):
    return await geo_service.get_location_info(location_name=req.location_name)


@app.post("/test/smart-query")
async def test_smart_query(req: SmartQueryRequest):
    return await orchestrator.process_user_request(
        user_instruction=req.prompt, 
        model=req.model
    )


# -------------------------------------------------------------------
# Mount FastMCP SSE Application
# -------------------------------------------------------------------
mcp_app = mcp.http_app()
app.mount("/mcp", mcp_app)

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8080, reload=False)