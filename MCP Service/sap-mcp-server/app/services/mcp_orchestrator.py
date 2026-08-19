import logging
import json
from app.services.odata_service import ODataService
from app.services.geo_service import GeoService
from app.services.ollama_service import OllamaService

logger = logging.getLogger("mcp_orchestrator")

class MultiServiceSAPOrchestrator:
    def __init__(self):
        self.odata_service = ODataService()
        self.geo_service = GeoService()
        self.ollama_service = OllamaService()

    async def _extract_intent_and_entities(self, user_prompt: str, model: str) -> dict:
        """
        Uses Ollama to classify query intent (MATERIAL vs GEO_LOCATION) 
        and extract entity parameters.
        """
        extraction_prompt = f"""
        Analyze the following user query to determine domain intent and extract relevant identifiers.

        USER REQUEST: "{user_prompt}"

        DOMAIN INTENT TYPES:
        - "MATERIAL": User wants material, product, item, or stock details.
        - "GEO_LOCATION": User wants geographical, city, location, or spatial details.
        - "UNKNOWN": Query does not relate to Material or Geographical Location.

        Respond strictly with a JSON object in this exact format (no markdown, no conversation):
        {{
            "intent": "MATERIAL" | "GEO_LOCATION" | "UNKNOWN",
            "matnr": "extracted_material_number_or_null",
            "location_name": "extracted_location_name_or_null"
        }}
        """
        
        raw_res = await self.ollama_service.generate(model=model, prompt=extraction_prompt)
        response_text = raw_res.get("response", "") if isinstance(raw_res, dict) else str(raw_res)

        try:
            clean_json = response_text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            return json.loads(clean_json)
        except Exception as e:
            logger.warning(f"Failed to parse classification JSON from LLM: {response_text}.")
            return {"intent": "UNKNOWN", "matnr": None, "location_name": None}

    async def process_user_request(self, user_instruction: str, model: str = "phi4-mini:latest") -> dict:
        # Step 1: Classify Intent & Extract Entities
        extraction = await self._extract_intent_and_entities(user_instruction, model)
        intent = extraction.get("intent", "UNKNOWN")
        matnr = extraction.get("matnr")
        location_name = extraction.get("location_name")

        logger.info(f"Classified Intent: '{intent}' | MATNR: '{matnr}' | Location: '{location_name}'")

        # Step 2: Route - GEO LOCATION INTENT
        if intent == "GEO_LOCATION":
            if not location_name or location_name == "null":
                clarify_res = await self.ollama_service.generate(
                    model=model, 
                    prompt=f"The user wants location info ('{user_instruction}'), but no location name was provided. Ask them to specify the location name."
                )
                return {
                    "status": "requires_information",
                    "missing_entity": "LocationName",
                    "ai_response": clarify_res.get("response", "") if isinstance(clarify_res, dict) else str(clarify_res)
                }

            sap_geo_data = await self.geo_service.get_location_info(location_name=str(location_name))
            
            system_context = f"""
            You are an expert SAP ERP Assistant. Real-time Geographic data for Location '{location_name}' retrieved from SAP ZGEO_ALL_SRV:

            SAP GEO DATA:
            {json.dumps(sap_geo_data, indent=2)}

            USER REQUEST:
            {user_instruction}

            INSTRUCTIONS:
            - Summarize the location information clearly using Markdown headers or tables.
            """
            
            ai_res = await self.ollama_service.generate(model=model, prompt=system_context)
            return {
                "status": "success",
                "domain": "GEO_LOCATION",
                "location_name": location_name,
                "sap_raw_data": sap_geo_data,
                "ai_response": ai_res.get("response", "") if isinstance(ai_res, dict) else str(ai_res)
            }

        # Step 3: Route - MATERIAL INTENT
        elif intent == "MATERIAL":
            if not matnr or matnr == "null":
                clarify_res = await self.ollama_service.generate(
                    model=model, 
                    prompt=f"The user wants material info ('{user_instruction}'), but no Material Number (MATNR) was provided. Ask them to specify the MATNR."
                )
                return {
                    "status": "requires_information",
                    "missing_entity": "MATNR",
                    "ai_response": clarify_res.get("response", "") if isinstance(clarify_res, dict) else str(clarify_res)
                }

            sap_mat_data = await self.odata_service.get_material_info(matnr=str(matnr))
            
            system_context = f"""
            You are an expert SAP ERP Assistant. Real-time Material details for MATNR '{matnr}' retrieved from SAP ZMATINFO_SRV:

            SAP MATERIAL DATA:
            {json.dumps(sap_mat_data, indent=2)}

            USER REQUEST:
            {user_instruction}

            INSTRUCTIONS:
            - Summarize the material details clearly using Markdown.
            """
            
            ai_res = await self.ollama_service.generate(model=model, prompt=system_context)
            return {
                "status": "success",
                "domain": "MATERIAL",
                "matnr": matnr,
                "sap_raw_data": sap_mat_data,
                "ai_response": ai_res.get("response", "") if isinstance(ai_res, dict) else str(ai_res)
            }

        # Step 4: Unknown Intent Fallback
        else:
            fallback_res = await self.ollama_service.generate(
                model=model,
                prompt=f"The user asked: '{user_instruction}'. Explain that you are an SAP Assistant capable of looking up SAP Material Info (by MATNR) or Geo Locations (by Location Name), and ask how you can help."
            )
            return {
                "status": "unknown_intent",
                "ai_response": fallback_res.get("response", "") if isinstance(fallback_res, dict) else str(fallback_res)
            }