"""A2A Server for Vision Agent."""

from google.adk.a2a.utils.agent_to_a2a import to_a2a
from agent import root_agent
import os
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("vision_server")

HOST = os.environ.get("HOST_URL", "localhost")
PROTOCOL = os.environ.get("PROTOCOL", "http")
PORT = int(os.environ.get("A2A_PORT", 8081))

app = to_a2a(root_agent, host=HOST, port=PORT, protocol=PROTOCOL)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
