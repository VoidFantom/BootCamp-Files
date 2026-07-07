"""
Mesh API Client
---------------
Wraps calls to the Mesh extraction API.  The actual endpoint and
payload will be filled in once we have the API spec; for now the
public interface is defined so app.py can import it cleanly.
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

MESH_API_KEY = os.getenv("MESH_API_KEY", "")
# Base URL - update once the exact endpoint is confirmed
MESH_BASE_URL = "https://api.getmesh.ai/v1"


class MeshAPIError(Exception):
    """Raised when the Mesh API returns an error response."""
    def __init__(self, status_code: int, body: str):
        self.status_code = status_code
        self.body = body
        super().__init__(f"Mesh API error {status_code}: {body}")


def extract_insights(messages: list[dict]) -> dict:
    """
    Send a list of parsed WhatsApp messages to the Mesh extraction API
    and return the structured insights.

    Parameters
    ----------
    messages : list[dict]
        Output of parse_whatsapp_chat() � each dict has keys:
        sender, date, time, raw_timestamp, message.

    Returns
    -------
    dict
        The JSON body returned by the Mesh API.

    Raises
    ------
    MeshAPIError
        If the API responds with a non-2xx status code.
    """
    if not MESH_API_KEY:
        raise EnvironmentError(
            "MESH_API_KEY is not set. Add it to your .env file."
        )

    # Flatten messages into a single transcript string so the API
    # receives well-structured plain text rather than raw JSON blobs.
    transcript_lines = []
    for msg in messages:
        sender = msg.get("sender") or "System"
        timestamp = msg.get("raw_timestamp", "")
        text = msg.get("message", "")
        transcript_lines.append(f"[{timestamp}] {sender}: {text}")

    transcript = "\n".join(transcript_lines)

    headers = {
        "Authorization": f"Bearer {MESH_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "transcript": transcript,
        # Additional Mesh-specific parameters will go here once
        # the API spec is confirmed (e.g. model, task, output_schema).
    }

    response = requests.post(
        f"{MESH_BASE_URL}/extract",
        json=payload,
        headers=headers,
        timeout=30,
    )

    if not response.ok:
        raise MeshAPIError(response.status_code, response.text)

    return response.json()
