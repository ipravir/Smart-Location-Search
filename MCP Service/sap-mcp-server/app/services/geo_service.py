import logging
import httpx
from app.config import settings
from app.services.btp_helper import BTPDestinationHelper

logger = logging.getLogger("geo_service")

class GeoService:
    def __init__(self):
        self.destination_name = settings.SAP_ODATA_DESTINATION
        self.btp_helper = BTPDestinationHelper()

    async def get_location_info(self, location_name: str) -> dict:
        try:
            dest = await self.btp_helper.get_destination_details(self.destination_name)
            
            endpoint = f"{dest['url']}/sap/opu/odata/sap/ZGEO_ALL_SRV/geoSet"
            
            params = {
                "$filter": f"LocationName eq '{location_name}'",
                "$format": "json"
            }
            
            headers = dest["headers"]
            headers.update({
                "Accept": "application/json",
                "Content-Type": "application/json"
            })

            proxy = dest["proxy_url"] if dest["proxy_type"] == "OnPremise" else None

            async with httpx.AsyncClient(proxy=proxy, verify=False, timeout=settings.HTTP_TIMEOUT_SECONDS) as client:
                logger.info(f"Executing Geo OData GET call for Location: '{location_name}'")
                response = await client.get(endpoint, headers=headers, params=params)
                
                if response.status_code != 200:
                    return {
                        "error": f"SAP Geo Service Returned HTTP {response.status_code}",
                        "details": response.text
                    }
                
                data = response.json()
                results = data.get("d", {}).get("results", []) if "d" in data else data.get("value", [])
                
                if not results:
                    return {"message": f"No geo location details found for: '{location_name}'"}
                    
                return results[0]

        except httpx.ConnectError as exc:
            logger.error(f"Connection failed to SAP Gateway: {str(exc)}")
            return {
                "error": "Connection Failed",
                "message": f"Could not connect to SAP system for location '{location_name}'.",
                "details": str(exc)
            }
        except Exception as exc:
            logger.exception("Unexpected error in Geo service")
            return {"error": "Internal Error", "details": str(exc)}