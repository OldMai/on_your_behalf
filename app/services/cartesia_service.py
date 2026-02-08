"""Service for interacting with Cartesia API for voice calls."""

import requests
from typing import Dict, Optional, Any
import time


class CartesiaService:
    """Service for Cartesia API interactions."""

    def __init__(self, api_key: str, agent_id: str):
        """
        Initialize the Cartesia service.

        Args:
            api_key: Cartesia API key
            agent_id: Deployed Cartesia agent ID
        """
        self.api_key = api_key
        self.agent_id = agent_id
        self.base_url = "https://api.cartesia.ai"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Cartesia-Version": "2025-04-16",
            "Content-Type": "application/json"
        }

    def create_outbound_call(
        self,
        phone_number: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create an outbound call to a phone number.

        Args:
            phone_number: Phone number to call (E.164 format)
            metadata: Optional metadata to pass to the agent (contains user_context)

        Returns:
            Dict with call_id and status

        Raises:
            requests.RequestException: If API call fails
        """
        url = f"{self.base_url}/twilio/call/outbound"

        payload = {
            "agent_id": self.agent_id,
            "target_numbers": [phone_number],
            "metadata": metadata or {}
        }

        response = requests.post(url, json=payload, headers=self.headers, timeout=30)
        response.raise_for_status()

        data = response.json()
        # Debug: print response to see actual format
        print(f"Outbound call API response: {data}")

        # Extract agent_call_id from the calls array
        # Response format: {"calls": [{"number": "...", "call_sid": "...", "agent_call_id": "..."}], ...}
        call_id = None
        if "calls" in data and len(data["calls"]) > 0:
            call_info = data["calls"][0]
            call_id = call_info.get("agent_call_id") or call_info.get("call_sid")

        # Fallback if no call_id found
        if not call_id:
            call_id = data.get("call_id") or data.get("id") or phone_number

        return {
            "call_id": call_id,
            "status": data.get("status", "initiated"),
            "phone_number": phone_number
        }

    def get_call_status(self, call_id: str) -> str:
        """
        Get the current status of a call.

        Args:
            call_id: The Cartesia agent_call_id

        Returns:
            Status string (e.g., "active", "completed", "failed")

        Raises:
            requests.RequestException: If API call fails
        """
        # Correct endpoint: /agents/calls/{call_id} (no /v1 prefix)
        url = f"{self.base_url}/agents/calls/{call_id}"

        try:
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            data = response.json()
            return data.get("status", "unknown")
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                # If 404, assume call is completed (no active call found)
                return "completed"
            raise

    def get_call_transcript(self, call_id: str) -> Dict[str, Any]:
        """
        Retrieve the full transcript of a completed call.

        Args:
            call_id: The Cartesia agent_call_id

        Returns:
            Dict containing:
                - call_id: str
                - status: str
                - duration: str (optional)
                - transcript: List[Dict] with role and text
                - metadata: Dict (optional)

        Raises:
            requests.RequestException: If API call fails
        """
        # Correct endpoint: /agents/calls/{call_id} (no /v1 prefix)
        url = f"{self.base_url}/agents/calls/{call_id}"

        try:
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            data = response.json()

            print(f"Call transcript API response for {call_id}: {data}")

            # Extract relevant fields
            transcript_data = {
                "call_id": call_id,
                "status": data.get("status", "completed"),
                "duration": data.get("duration"),
                "transcript": data.get("transcript", []),
                "metadata": data.get("metadata", {}),
                "started_at": data.get("started_at"),
                "ended_at": data.get("ended_at")
            }

            return transcript_data
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                # If 404, return minimal data indicating call completed but no transcript available
                return {
                    "call_id": call_id,
                    "status": "completed",
                    "duration": None,
                    "transcript": [],
                    "metadata": {},
                    "started_at": None,
                    "ended_at": None
                }
            raise

    def wait_for_call_completion(
        self,
        call_id: str,
        poll_interval: int = 5,
        max_wait: int = 300
    ) -> str:
        """
        Poll call status until completion or timeout.

        Args:
            call_id: The Cartesia call ID
            poll_interval: Seconds between status checks (default: 5)
            max_wait: Maximum seconds to wait (default: 300 = 5 minutes)

        Returns:
            Final status string

        Raises:
            TimeoutError: If max_wait is exceeded
            requests.RequestException: If API call fails
        """
        start_time = time.time()

        while True:
            status = self.get_call_status(call_id)

            # Terminal statuses
            if status in ["completed", "failed", "cancelled", "no-answer", "busy"]:
                return status

            # Check timeout
            elapsed = time.time() - start_time
            if elapsed >= max_wait:
                raise TimeoutError(f"Call {call_id} did not complete within {max_wait} seconds")

            # Wait before next poll
            time.sleep(poll_interval)


# Global instance (will be initialized in config)
cartesia_service: CartesiaService = None


def get_cartesia_service() -> CartesiaService:
    """Get the global Cartesia service instance."""
    if cartesia_service is None:
        raise RuntimeError("Cartesia service not initialized. Call init_cartesia_service first.")
    return cartesia_service


def init_cartesia_service(api_key: str, agent_id: str):
    """Initialize the global Cartesia service instance."""
    global cartesia_service
    cartesia_service = CartesiaService(api_key, agent_id)
