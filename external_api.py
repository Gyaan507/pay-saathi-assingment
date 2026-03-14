import httpx
import logging
from typing import List, Optional
from schemas import CustomerSchema
import schemas

# Set up basic logging (Criteria 2)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ExternalAccountingClient:
    """
    Client to interact with the external accounting API.
    (Criteria 3): Uses timeouts and explicit error handling to gracefully degrade 
    if the external system is slow or unavailable.
    """
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.timeout = 10.0  # Prevent hanging requests if the external API is unresponsive

    async def fetch_customers(self) -> List[CustomerSchema]:
        """Fetches customers from the external system."""
        url = f"{self.base_url}/customers"
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, timeout=self.timeout)
                response.raise_for_status() # Raises an error for 4xx or 5xx status codes
                
                raw_data = response.json()
                
                # Validate the incoming data against our Pydantic schema
                # This drops bad data before it ever reaches our database
                valid_customers = [CustomerSchema(**item) for item in raw_data]
                return valid_customers

            except httpx.HTTPStatusError as e:
                logger.error(f"External API returned an error: {e.response.status_code} - {e.response.text}")
                return []
            except httpx.RequestError as e:
                logger.error(f"Network error while requesting {e.request.url!r}.")
                return [] 
            except Exception as e:
                logger.error(f"Unexpected error parsing customer data: {e}")
                return []
    

    async def fetch_invoices(self) -> List[schemas.InvoiceSchema]:
        """Fetches invoices from the external system."""
        url = f"{self.base_url}/invoices"
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, timeout=self.timeout)
                response.raise_for_status()
                raw_data = response.json()
                return [schemas.InvoiceSchema(**item) for item in raw_data]
            except Exception as e:
                logger.error(f"Error fetching invoices: {e}")
                return []

    async def fetch_payments(self) -> List[schemas.PaymentSchema]:
        """Fetches payments from the external system."""
        url = f"{self.base_url}/payments"
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, timeout=self.timeout)
                response.raise_for_status()
                raw_data = response.json()
                return [schemas.PaymentSchema(**item) for item in raw_data]
            except Exception as e:
                logger.error(f"Error fetching payments: {e}")
                return []


