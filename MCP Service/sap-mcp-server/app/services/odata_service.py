import logging
import httpx
from app.config import settings
from app.services.btp_helper import BTPDestinationHelper

logger = logging.getLogger("odata_service")

class ODataService:
    def __init__(self):
        self.destination_name = settings.SAP_ODATA_DESTINATION
        self.btp_helper = BTPDestinationHelper()

    async def get_material_info(self, matnr: str) -> dict:
        try:
            dest = await self.btp_helper.get_destination_details(self.destination_name)
            
            endpoint = f"{dest['url']}/sap/opu/odata/sap/ZMATINFO_SRV/MaterialInfoSet"
            formatted_matnr = matnr.zfill(18) if matnr.isdigit() else matnr
            
            params = {
                "$filter": f"MATNR eq '{formatted_matnr}'",
                "$format": "json"
            }
            
            headers = dest["headers"]
            headers.update({
                "Accept": "application/json",
                "Content-Type": "application/json"
            })

            proxy = dest["proxy_url"] if dest["proxy_type"] == "OnPremise" else None

            async with httpx.AsyncClient(proxy=proxy, verify=False, timeout=settings.HTTP_TIMEOUT_SECONDS) as client:
                response = await client.get(endpoint, headers=headers, params=params)
                
                if response.status_code != 200:
                    return {
                        "error": f"SAP Gateway Returned HTTP {response.status_code}",
                        "details": response.text
                    }
                
                data = response.json()
                results = data.get("d", {}).get("results", []) if "d" in data else data.get("value", [])
                
                if not results:
                    return {"message": f"No material found for MATNR: {matnr}"}
                    
                return results[0]

        except httpx.ConnectError as exc:
            logger.error(f"Connection failed to SAP Gateway: {str(exc)}")
            return {
                "error": "Connection Failed",
                "message": f"Could not connect to SAP system at URL specified in destination '{self.destination_name}'. "
                           "If SAP is On-Premise, verify Cloud Connector status and ensure ProxyType=OnPremise.",
                "details": str(exc)
            }
        except Exception as exc:
            logger.exception("Unexpected error in OData service")
            return {"error": "Internal Error", "details": str(exc)}