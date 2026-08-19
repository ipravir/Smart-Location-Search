import logging
import httpx
from app.config import settings
from app.services.btp_helper import BTPDestinationHelper

logger = logging.getLogger("ollama_service")

class OllamaService:
    def __init__(self):
        self.destination_name = settings.OLLAMA_DESTINATION
        self.btp_helper = BTPDestinationHelper()

    async def generate(self, model: str, prompt: str) -> dict:
        try:
            dest = await self.btp_helper.get_destination_details(self.destination_name)
            
            base_url = dest["url"]
            endpoint = f"{base_url}/generate" if base_url.endswith("/api") else f"{base_url}/api/generate"
            
            payload = {
                "model": model,
                "prompt": prompt,
                "stream": False
            }

            headers = dest["headers"]
            headers.update({"Content-Type": "application/json"})
            proxy = dest["proxy_url"] if dest["proxy_type"] == "OnPremise" else None

            async with httpx.AsyncClient(proxy=proxy, timeout=60.0) as client:
                res = await client.post(endpoint, json=payload, headers=headers)
                
                if res.status_code != 200:
                    return {
                        "error": f"Ollama API Returned HTTP {res.status_code}",
                        "details": res.text
                    }
                    
                return {"response": res.json().get("response", "")}

        except httpx.ConnectError as exc:
            logger.error(f"DNS or Connection failed for Ollama destination: {str(exc)}")
            return {
                "error": "DNS / Connection Failed",
                "message": f"Could not resolve or reach host for destination '{self.destination_name}'. "
                           "Ensure destination URL in BTP Cockpit is a valid, publicly resolvable HTTPS address.",
                "details": str(exc)
            }
        except Exception as exc:
            logger.exception("Unexpected error in Ollama service")
            return {"error": "Internal Error", "details": str(exc)}