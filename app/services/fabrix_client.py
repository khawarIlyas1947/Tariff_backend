"""FabriX AI Agent client for rate card transformation."""
import httpx
from app.core.config import settings


class FabriXClient:
    """Client for FabriX AI Agent and Knowledge Base APIs."""

    def __init__(self):
        self.base_url = settings.FABRIX_BASE_URL
        self.token = settings.FABRIX_TOKEN
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

    async def call_agent(
        self,
        profile_text: str,
        agent_id: str = None
    ) -> dict:
        """
        Call FabriX Agent Chat API to process tariff profile.
        
        POST /openapi/agent-chat/v1/agent-messages
        
        Args:
            profile_text: Tariff profile or rate card data as text
            agent_id: Optional override for agent ID
            
        Returns:
            {
                "content": schema_json (str),
                "confidence": float between 0-1,
                "mock": bool (True if mocked response)
            }
        """
        agent_id = agent_id or settings.FABRIX_AGENT_ID
        payload = {
            "chat_history": [
                {"role": "user", "content": profile_text}
            ],
            "config": {
                "plugin_model_id": agent_id,
                "plugin_model_name": "gpt-oss-120b-mid",
                "plugin_model_parameters": [
                    {"key": "temperature", "value": 0.01},
                    {"key": "max_tokens", "value": 4096}
                ]
            }
        }

        # Return mock response when credentials not configured
        if not self.base_url or not self.token:
            return {
                "content": "{}",
                "confidence": 0.85,
                "mock": True
            }

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/openapi/agent-chat/v1/agent-messages",
                json=payload,
                headers=self.headers
            )
            response.raise_for_status()
            data = response.json()
            return {
                "content": data.get("content", "{}"),
                "confidence": data.get("confidence", 0.0),
                "mock": False
            }

    async def search_knowledge_base(
        self,
        query: str,
        kb_id: str = None
    ) -> list:
        """
        Search FabriX Knowledge Base for tariff documents.
        
        POST /openapi/knowledge/v1/knowledge/assets/{id}/search
        
        Args:
            query: Search query for tariff documents
            kb_id: Optional override for knowledge base ID
            
        Returns:
            List of search results with metadata
        """
        kb_id = kb_id or settings.FABRIX_KB_ID

        # Return empty list when credentials not configured
        if not self.base_url or not self.token:
            return []

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/openapi/knowledge/v1/knowledge/assets/{kb_id}/search",
                json={"query": query, "top_k": 10},
                headers=self.headers
            )
            response.raise_for_status()
            return response.json().get("results", [])


# Singleton instance for use across application
fabrix_client = FabriXClient()
