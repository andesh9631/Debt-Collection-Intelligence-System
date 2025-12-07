"""
Webhook Manager
Sends events to configured webhook URLs
"""
import httpx
from typing import Optional, Dict, Any
from datetime import datetime


class WebhookManager:
    """Manages webhook notifications"""

    def __init__(self):
        self.webhook_url: Optional[str] = None

    def set_webhook(self, url: str):
        """Configure webhook URL"""
        self.webhook_url = url

    def has_webhook(self) -> bool:
        """Check if webhook is configured"""
        return self.webhook_url is not None

    async def send_event(self, event_type: str, data: Dict[Any, Any]):
        """
        Send event to webhook URL

        Args:
            event_type: Type of event (e.g., "documents.ingested")
            data: Event payload
        """
        if not self.webhook_url:
            return

        payload = {
            "event_type": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "data": data
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.webhook_url,
                    json=payload,
                    timeout=10.0
                )

                if response.status_code not in [200, 201, 204]:
                    print(f"Webhook delivery failed: {response.status_code}")
                else:
                    print(f"Webhook delivered: {event_type}")

        except Exception as e:
            print(f"Webhook error: {e}")