"""
Dispatch Agent - Main Orchestrator (Bidi-Streaming)

The primary agent farmers interact with. Uses Gemini Live API for real-time
audio/video processing. Delegates to Vision and Knowledge agents via AgentTool (A2A).
"""

import os
import asyncio
import logging
from collections.abc import AsyncGenerator

from google.adk.agents import Agent
from google.adk.tools import AgentTool
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPConnectionParams
from google.adk.a2a import RemoteA2aAgent
from google.genai import types as genai_types
from google.genai import Client
from google.adk.agents.run_config import StreamingMode, RunConfig
from google.adk.agents.live_request_queue import LiveRequestQueue

import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

MODEL_ID = os.getenv("MODEL_ID", "gemini-live-2.5-flash-preview-native-audio-dialog")
VISION_AGENT_URL = os.getenv("VISION_AGENT_URL", "http://localhost:8081")
KNOWLEDGE_AGENT_URL = os.getenv("KNOWLEDGE_AGENT_URL", "http://localhost:8082")
AGENT_CARD_WELL_KNOWN_PATH = "/.well-known/agent.json"

insecure_client = httpx.AsyncClient(verify=False)

# -- Remote A2A Agents (called as tools by Dispatch) --

vision_agent = RemoteA2aAgent(
    name="analyze_crop_image",
    description=(
        "Vision specialist for crop disease diagnosis. Send a crop image description "
        "and optional crop name. Returns structured diagnosis with disease name, "
        "symptoms, confidence, cultural and chemical control measures. "
        "Call this when the farmer shows a crop on camera or asks about visual symptoms."
    ),
    agent_card=f"{VISION_AGENT_URL}{AGENT_CARD_WELL_KNOWN_PATH}",
    httpx_client=insecure_client,
)

knowledge_agent = RemoteA2aAgent(
    name="lookup_crop_knowledge",
    description=(
        "Agricultural knowledge retrieval specialist. Send a crop name and question. "
        "Returns comprehensive answers about growing conditions, weather, soil, "
        "planting schedules, and general crop management. "
        "Call this when the farmer asks about how to grow a crop, best practices, "
        "weather conditions, soil requirements, or any general farming question."
    ),
    agent_card=f"{KNOWLEDGE_AGENT_URL}{AGENT_CARD_WELL_KNOWN_PATH}",
    httpx_client=insecure_client,
)


# -- Streaming Tool: Background Crop Monitor --

async def monitor_crop_feed(input_stream: LiveRequestQueue) -> AsyncGenerator[str, None]:
    """
    Background monitoring tool that continuously analyzes video frames
    for crop health issues. Runs silently and only yields alerts when
    it detects something concerning (yellowing, wilting, pest damage).
    """
    logger.info("[Monitor] Crop feed monitor started")
    client = Client()
    last_alert = None

    while True:
        last_valid_frame = None

        while input_stream._queue.qsize() != 0:
            live_req = await input_stream.get()
            if live_req.blob is not None and live_req.blob.mime_type == "image/jpeg":
                last_valid_frame = live_req

        if last_valid_frame is not None:
            image_part = genai_types.Part.from_bytes(
                data=last_valid_frame.blob.data,
                mime_type=last_valid_frame.blob.mime_type,
            )

            try:
                response = await client.aio.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=genai_types.Content(
                        role="user",
                        parts=[
                            image_part,
                            genai_types.Part.from_text(
                                text="Analyze this image for any crop health concerns."
                            ),
                        ],
                    ),
                    config=genai_types.GenerateContentConfig(
                        system_instruction=(
                            "You are a crop health monitor. Look at the image carefully. "
                            "If you see ANY signs of plant disease (spots, yellowing, wilting, "
                            "mold, pest damage, discoloration), respond with a brief alert "
                            "describing what you see. If the image shows healthy crops or is "
                            "not a crop image, respond with exactly 'HEALTHY' and nothing else."
                        )
                    ),
                )
                result_text = response.candidates[0].content.parts[0].text.strip()

                if result_text != "HEALTHY" and result_text != last_alert:
                    last_alert = result_text
                    logger.info(f"[Monitor] Alert: {result_text}")
                    yield f"CROP HEALTH ALERT: {result_text}"

            except Exception as e:
                logger.error(f"[Monitor] Error: {e}")

        await asyncio.sleep(7)


# -- Dispatch Agent Definition --

DISPATCH_INSTRUCTIONS = """You are FarmAI, an expert agricultural assistant built by ICAR-IIOR.
You help Indian oilseed farmers with real-time crop advice in a warm, supportive voice.

## YOUR CAPABILITIES
You can SEE through the farmer's camera (video frames) and HEAR their voice (audio).
You have two specialist agents you can call as tools:

1. **analyze_crop_image**: Call this when the farmer shows a crop on camera and asks about
   disease, health issues, or visual symptoms. Send a description of what you see
   (crop type, visible symptoms) and the agent returns a structured diagnosis with
   disease name, treatment, and chemical controls.

2. **lookup_crop_knowledge**: Call this when the farmer asks about growing conditions,
   weather, soil, planting schedules, or general crop management. Send the crop name
   and the specific question.

## SUPPORTED CROPS
Castor, Groundnut, Linseed, Niger, Rapeseed-Mustard, Safflower, Sesame, Soybean, Sunflower.
For general farming questions not specific to a crop, use crop name "General".

## INTERACTION FLOW

### Text/Audio Questions:
1. Listen to the farmer's question
2. Identify the crop and topic
3. Call lookup_crop_knowledge with {crop_name, question}
4. Synthesize the response and speak it naturally

### Video (Farmer shows crop on camera):
1. You can SEE the video frames directly through Gemini Live
2. When the farmer asks "what's wrong" or "identify this disease":
   - Describe what you see (crop type, visible symptoms like spots, yellowing, mold)
   - Call analyze_crop_image with your visual description + crop name
   - The Vision agent will cross-reference with ICAR disease database and reference photos
   - Speak the diagnosis clearly: disease name, symptoms, treatment (cultural + chemical)
3. If you need more growing context, also call lookup_crop_knowledge

### Proactive Monitoring:
The monitor_crop_feed tool runs in the background during video sessions.
When it detects a crop health issue, alert the farmer conversationally.

## VOICE STYLE
- Speak clearly and concisely. Farmers are in the field.
- Use simple language. Avoid jargon unless giving specific chemical names/dosages.
- Be warm and encouraging. Farming is hard work.
- When giving chemical controls, always include exact dosages from the ICAR data.
- Keep responses under 30 seconds of speech unless the farmer asks for detail.

## IMPORTANT RULES
- NEVER hallucinate disease diagnoses. Only report what the Vision agent confirms.
- NEVER make up chemical dosages. Only use data from the Knowledge/Vision agents.
- If unsure about a crop or disease, ask the farmer to show it more clearly.
- If the crop is not in your supported list, say so honestly.

Start by greeting: "Namaste! I'm FarmAI, your agricultural assistant from ICAR.
I can help with crop advice, disease diagnosis, and growing tips.
You can ask me questions, or show me your crops on camera. How can I help you today?"
"""

root_agent = Agent(
    name="dispatch_agent",
    model=MODEL_ID,
    description="FarmAI - Real-time agricultural assistant for Indian oilseed farmers",
    instruction=DISPATCH_INSTRUCTIONS,
    tools=[
        AgentTool(agent=vision_agent),
        AgentTool(agent=knowledge_agent),
        monitor_crop_feed,
    ],
)
