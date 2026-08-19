import logging
import httpx
from cfenv import AppEnv

logger = logging.getLogger("btp_helper")

class BTPDestinationHelper:
    """Extracts credentials from VCAP_SERVICES, fetches BTP Destinations, 
    and handles On-Premise Connectivity Proxy routing if required."""
    
    def __init__(self):
        self.env = AppEnv()

    async def get_destination_details(self, dest_name: str) -> dict:
        dest_service = self.env.get_service(label="destination")
        if not dest_service:
            raise RuntimeError("Destination service instance ('destination') is not bound to this Cloud Foundry app.")
            
        creds = dest_service.credentials
        
        async with httpx.AsyncClient(timeout=15.0) as client:
            # 1. Fetch OAuth access token for BTP Destination Service
            token_url = f"{creds['url']}/oauth/token"
            auth = (creds["clientid"], creds["clientsecret"])
            
            token_res = await client.post(
                token_url, 
                auth=auth, 
                data={"grant_type": "client_credentials"}
            )
            token_res.raise_for_status()
            access_token = token_res.json()["access_token"]
            
            # 2. Query BTP Destination Service API for target destination
            dest_api_url = f"{creds['uri']}/destination-configuration/v1/destinations/{dest_name}"
            headers = {"Authorization": f"Bearer {access_token}"}
            
            dest_res = await client.get(dest_api_url, headers=headers)
            if dest_res.status_code == 404:
                raise ValueError(f"Destination '{dest_name}' was not found in BTP Cockpit.")
            dest_res.raise_for_status()
            dest_info = dest_res.json()
            
        dest_config = dest_info.get("destinationConfiguration", {})
        auth_tokens = dest_info.get("authTokens", [])
        
        url = dest_config.get("URL")
        if not url:
            raise ValueError(f"URL parameter is missing in BTP Destination '{dest_name}'.")

        req_headers = {}
        
        # Extract pre-built Basic Auth / OAuth headers injected by BTP
        if auth_tokens and auth_tokens[0].get("http_header"):
            token_data = auth_tokens[0]["http_header"]
            req_headers[token_data["key"]] = token_data["value"]

        # Check Proxy Type (Internet vs OnPremise)
        proxy_type = dest_config.get("ProxyType", "Internet")
        proxy_url = None
        
        if proxy_type == "OnPremise":
            conn_service = self.env.get_service(label="connectivity")
            if not conn_service:
                raise RuntimeError(
                    f"Destination '{dest_name}' is set to OnPremise, but 'connectivity' service "
                    "is not bound in manifest.yml."
                )
            
            conn_creds = conn_service.credentials
            
            # Request Connectivity Proxy token
            async with httpx.AsyncClient(timeout=10.0) as client:
                proxy_token_res = await client.post(
                    f"{conn_creds['url']}/oauth/token",
                    auth=(conn_creds["clientid"], conn_creds["clientsecret"]),
                    data={"grant_type": "client_credentials"}
                )
                proxy_token_res.raise_for_status()
                proxy_access_token = proxy_token_res.json()["access_token"]

            req_headers["Proxy-Authorization"] = f"Bearer {proxy_access_token}"
            
            if "CloudConnectorLocationId" in dest_config:
                req_headers["SAP-Connectivity-SCC-Location_ID"] = dest_config["CloudConnectorLocationId"]
                
            proxy_url = f"http://{conn_creds['onpremise_proxy_host']}:{conn_creds['onpremise_proxy_http_port']}"

        return {
            "url": url.rstrip("/"),
            "headers": req_headers,
            "proxy_url": proxy_url,
            "proxy_type": proxy_type
        }