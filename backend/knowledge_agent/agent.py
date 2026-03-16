"""
Knowledge Retrieval Agent - Full-Context Agricultural Library

Fetches the FULL document set for a crop from GCS and passes it entirely
to Gemini 2.5 Flash's 1M token context window. No RAG -- full context.
"""

import os
import logging
from google.adk.agents import Agent
from google import genai
from google.genai import types as genai_types
from google.cloud import storage
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "")
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
GCS_BUCKET = os.getenv("GCS_BUCKET", "farm-kb")

genai_client = genai.Client(
    vertexai=True,
    project=PROJECT_ID,
    location=LOCATION,
)

gcs_client = storage.Client(project=PROJECT_ID)

SUPPORTED_CROPS = [
    "Castor", "General", "Groundnut", "Linseed", "Niger",
    "Rapeseed-mustard", "Safflower", "Sesame", "Soybean", "Sunflower"
]


def _normalize_crop_name(name: str) -> str:
    """Match user input to a supported crop name (case-insensitive)."""
    name_lower = name.strip().lower()
    for crop in SUPPORTED_CROPS:
        if crop.lower() == name_lower:
            return crop
    for crop in SUPPORTED_CROPS:
        if name_lower in crop.lower() or crop.lower() in name_lower:
            return crop
    return name.strip().title()


def _load_all_crop_docs(crop_name: str) -> str:
    """Download and concatenate ALL text files for a crop from GCS."""
    bucket = gcs_client.bucket(GCS_BUCKET)
    prefix = f"crop/{crop_name}/"
    blobs = list(bucket.list_blobs(prefix=prefix))

    all_content = []
    for blob in blobs:
        if blob.name.endswith(('.txt', '.md')):
            content = blob.download_as_text()
            filename = os.path.basename(blob.name)
            all_content.append(f"--- FILE: {filename} ---\n{content}\n")
            logger.info(f"Loaded: {blob.name} ({len(content)} chars)")

    combined = "\n".join(all_content)
    logger.info(f"Total knowledge for {crop_name}: {len(combined)} chars from {len(all_content)} files")
    return combined


def retrieve_crop_docs_tool(crop_name: str, query: str) -> str:
    """
    Retrieve comprehensive crop information from the ICAR knowledge base.

    Downloads ALL documents for the specified crop and uses Gemini's full
    context window to answer the question. This approach preserves complete
    agricultural context rather than using similarity-based RAG.

    Args:
        crop_name: Name of the crop (e.g., "Sunflower", "Castor", "Groundnut")
        query: The farmer's specific question about the crop

    Returns:
        Comprehensive answer based on the full ICAR knowledge base for that crop.
    """
    normalized = _normalize_crop_name(crop_name)
    logger.info(f"[Knowledge] Query: crop={normalized}, question={query[:100]}")

    full_docs = _load_all_crop_docs(normalized)

    if not full_docs:
        general_docs = _load_all_crop_docs("General")
        if general_docs:
            full_docs = general_docs
            logger.info(f"[Knowledge] No docs for {normalized}, falling back to General")
        else:
            return f"No knowledge base documents found for crop '{normalized}'. Please check the crop name."

    try:
        response = genai_client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                genai_types.Part.from_text(text=f"""You are an expert agricultural scientist at ICAR-IIOR (Indian Council of Agricultural Research - Indian Institute of Oilseeds Research).

COMPLETE KNOWLEDGE BASE FOR {normalized.upper()}:
{full_docs}

FARMER'S QUESTION:
{query}

INSTRUCTIONS:
- Answer the farmer's question using ONLY the information from the knowledge base above.
- Be specific: include exact numbers, dosages, timings, and varieties when available.
- If the knowledge base doesn't contain the answer, say so honestly.
- Keep the answer clear and practical for a farmer in the field.
- Respond in a structured, easy-to-follow format.
"""),
            ],
        )

        answer = response.text
        logger.info(f"[Knowledge] Answer generated: {len(answer)} chars")
        return answer

    except Exception as e:
        logger.error(f"[Knowledge] Query failed: {e}")
        return f"Error retrieving information: {str(e)}"


root_agent = Agent(
    name="knowledge_agent",
    model="gemini-2.5-flash",
    description=(
        "Agricultural knowledge retrieval. Fetches full crop documentation from "
        "ICAR-IIOR database and answers farming questions with complete context. "
        "Input: crop_name and query. Output: comprehensive answer."
    ),
    instruction="""You are an agricultural knowledge retrieval agent for ICAR-IIOR.
When you receive a crop name and question:
1. Call retrieve_crop_docs_tool with the crop name and question
2. Return the answer exactly as received
Do NOT add conversational text. Return only the tool output.""",
    tools=[retrieve_crop_docs_tool],
)
