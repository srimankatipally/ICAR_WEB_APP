"""
FarmAI Backend - FastAPI + WebSocket Server

Serves the React frontend (static files) and provides a WebSocket endpoint
for bidi-streaming with the Dispatch Agent via ADK + Gemini Live API.
"""

import asyncio
import base64
import json
import logging
import os
import sys

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "dispatch_agent"))

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.agents.run_config import StreamingMode, RunConfig
from google.adk.agents.live_request_queue import LiveRequestQueue
from google.genai import types

from dispatch_agent.agent import root_agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("farmai")

APP_NAME = "farmai"
app = FastAPI(title="FarmAI - Agricultural Assistant")

session_service = InMemorySessionService()
runner = Runner(app_name=APP_NAME, agent=root_agent, session_service=session_service)


@app.get("/health")
async def health():
    return {"status": "ok", "agent": root_agent.name, "model": root_agent.model}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    logger.info("WebSocket connection accepted")

    user_id = f"farmer_{id(websocket)}"
    session_id = f"session_{id(websocket)}"

    model_name = root_agent.model
    is_native_audio = "native-audio" in model_name.lower() or "live" in model_name.lower()

    if is_native_audio:
        response_modalities = ["AUDIO"]
        run_config = RunConfig(
            streaming_mode=StreamingMode.BIDI,
            response_modalities=response_modalities,
            input_audio_transcription=types.AudioTranscriptionConfig(),
            output_audio_transcription=types.AudioTranscriptionConfig(),
            session_resumption=types.SessionResumptionConfig(),
            proactivity=types.ProactivityConfig(proactive_audio=True),
        )
        logger.info(f"Model: {model_name} | Native Audio | Modalities: {response_modalities}")
    else:
        response_modalities = ["TEXT"]
        run_config = RunConfig(
            streaming_mode=StreamingMode.BIDI,
            response_modalities=response_modalities,
        )
        logger.info(f"Model: {model_name} | Text mode | Modalities: {response_modalities}")

    session = await session_service.get_session(
        app_name=APP_NAME, user_id=user_id, session_id=session_id
    )
    if not session:
        await session_service.create_session(
            app_name=APP_NAME, user_id=user_id, session_id=session_id
        )

    live_request_queue = LiveRequestQueue()

    logger.info("Sending initial stimulus to model...")
    live_request_queue.send_content(types.Content(parts=[types.Part(text="Hello")]))

    async def upstream_task() -> None:
        """Receives messages from WebSocket and pushes to LiveRequestQueue."""
        try:
            while True:
                message = await websocket.receive()

                if "bytes" in message:
                    audio_data = message["bytes"]
                    audio_blob = types.Blob(
                        mime_type="audio/pcm;rate=16000", data=audio_data
                    )
                    live_request_queue.send_realtime(audio_blob)

                elif "text" in message:
                    text_data = message["text"]
                    json_message = json.loads(text_data)

                    if json_message.get("type") == "text":
                        logger.info(f"Farmer says: {json_message['text']}")
                        content = types.Content(
                            parts=[types.Part(text=json_message["text"])]
                        )
                        live_request_queue.send_content(content)

                    elif json_message.get("type") == "audio":
                        audio_data = base64.b64decode(json_message.get("data", ""))
                        audio_blob = types.Blob(
                            mime_type="audio/pcm;rate=16000", data=audio_data
                        )
                        live_request_queue.send_realtime(audio_blob)

                    elif json_message.get("type") == "image":
                        image_data = base64.b64decode(json_message["data"])
                        mime_type = json_message.get("mimeType", "image/jpeg")
                        image_blob = types.Blob(mime_type=mime_type, data=image_data)
                        live_request_queue.send_realtime(image_blob)

        finally:
            pass

    async def downstream_task() -> None:
        """Receives events from run_live() and sends to WebSocket."""
        logger.info("Connecting to Gemini Live API...")
        async for event in runner.run_live(
            user_id=user_id,
            session_id=session_id,
            live_request_queue=live_request_queue,
            run_config=run_config,
        ):
            input_transcription = getattr(event, "input_audio_transcription", None)
            if input_transcription and input_transcription.final_transcript:
                logger.info(f"FARMER: {input_transcription.final_transcript}")

            output_transcription = getattr(event, "output_audio_transcription", None)
            if output_transcription and output_transcription.final_transcript:
                logger.info(f"FARMAI: {output_transcription.final_transcript}")

            if hasattr(event, "tool_call") and event.tool_call:
                logger.info(f"TOOL CALL: {event.tool_call}")

            event_json = event.model_dump_json(exclude_none=True, by_alias=True)
            await websocket.send_text(event_json)

        logger.info("Gemini Live API session ended.")

    try:
        await asyncio.gather(upstream_task(), downstream_task())
    except WebSocketDisconnect:
        logger.info("Farmer disconnected")
    except Exception as e:
        logger.error(f"Session error: {e}", exc_info=False)
    finally:
        logger.debug("Closing live_request_queue")
        live_request_queue.close()


# Serve React frontend (static files)
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.exists(FRONTEND_DIR):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIR, "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        file_path = os.path.join(FRONTEND_DIR, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
else:
    logger.warning(f"Frontend not built. Run 'npm run build' in frontend/. Looking at: {FRONTEND_DIR}")

    @app.get("/")
    async def no_frontend():
        return {"message": "FarmAI backend running. Frontend not built yet."}


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
