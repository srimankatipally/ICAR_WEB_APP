"""
Vision Specialist Agent - Crop Disease Diagnosis

Receives crop image descriptions from Dispatch, loads disease docs + reference
photos from GCS, and uses Gemini 2.5 Flash to produce structured diagnoses.
"""

import os
import io
import json
import logging
from google.adk.agents import Agent
from google.adk.tools import FunctionTool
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


def _load_disease_text(crop_name: str) -> str:
    """Download the diseases.txt file for a crop from GCS."""
    bucket = gcs_client.bucket(GCS_BUCKET)
    blob_path = f"disease/{crop_name}/diseases.txt"
    blob = bucket.blob(blob_path)

    if not blob.exists():
        logger.warning(f"Disease text not found: gs://{GCS_BUCKET}/{blob_path}")
        return ""

    content = blob.download_as_text()
    logger.info(f"Loaded disease text for {crop_name}: {len(content)} chars")
    return content


def _load_reference_images(crop_name: str) -> list[tuple[str, bytes]]:
    """Download all reference disease photos for a crop from GCS."""
    bucket = gcs_client.bucket(GCS_BUCKET)
    prefix = f"disease/{crop_name}/images/"
    blobs = list(bucket.list_blobs(prefix=prefix))

    images = []
    for blob in blobs:
        if blob.name.endswith(('.jpg', '.jpeg', '.png')):
            data = blob.download_as_bytes()
            filename = os.path.basename(blob.name)
            images.append((filename, data))
            logger.info(f"Loaded reference image: {filename} ({len(data)} bytes)")

    return images


def _parse_json_response(text: str) -> dict:
    """Parse JSON from Gemini response, handling markdown code blocks."""
    cleaned = text.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    cleaned = cleaned.strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return {"raw_response": text, "parse_error": True}


def crop_diagnosis_tool(visual_description: str, crop_name: str = "") -> dict:
    """
    Diagnose crop disease using ICAR disease database and reference photos.

    Args:
        visual_description: What the farmer's crop looks like (symptoms seen on camera).
        crop_name: Name of the crop (e.g., "Sunflower"). If empty, will attempt to identify.

    Returns:
        Structured diagnosis with disease name, symptoms, treatments, and confidence.
    """
    logger.info(f"[Vision] Diagnosing: crop={crop_name}, description={visual_description[:100]}")

    normalized_crop = _normalize_crop_name(crop_name) if crop_name else ""

    disease_text = _load_disease_text(normalized_crop) if normalized_crop else ""
    reference_images = _load_reference_images(normalized_crop) if normalized_crop else []

    prompt_parts = []

    prompt_parts.append(genai_types.Part.from_text(text=f"""You are an expert agricultural pathologist at ICAR-IIOR.

TASK: Diagnose the crop disease based on the visual description provided by the field observer.

VISUAL OBSERVATION FROM FIELD:
{visual_description}

CROP IDENTIFIED: {normalized_crop if normalized_crop else "Unknown - please identify"}

{"DISEASE REFERENCE DATABASE:" if disease_text else ""}
{disease_text}

{"REFERENCE DISEASE PHOTOS ARE PROVIDED BELOW for visual comparison." if reference_images else ""}

INSTRUCTIONS:
1. Compare the field observation against the disease database symptoms
2. If reference photos are available, note which reference image most closely matches
3. Return a structured JSON diagnosis

RESPOND ONLY WITH VALID JSON:
{{
    "crop_name": "...",
    "health_status": "HEALTHY|DISEASED|UNCERTAIN",
    "disease_name": "...",
    "scientific_name": "...",
    "confidence": 0.0-1.0,
    "symptoms_observed": ["symptom1", "symptom2"],
    "severity": "mild|moderate|severe",
    "matched_reference_photo": "filename.jpeg or null",
    "cultural_control": "...",
    "chemical_control": "...",
    "season": "...",
    "additional_notes": "..."
}}
"""))

    for filename, img_data in reference_images:
        mime = "image/jpeg" if filename.endswith(('.jpg', '.jpeg')) else "image/png"
        prompt_parts.append(genai_types.Part.from_bytes(data=img_data, mime_type=mime))
        prompt_parts.append(genai_types.Part.from_text(
            text=f"[Reference photo: {filename}]"
        ))

    try:
        response = genai_client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt_parts,
            config=genai_types.GenerateContentConfig(
                response_mime_type="application/json",
            ),
        )

        result = _parse_json_response(response.text)
        logger.info(f"[Vision] Diagnosis: {result.get('disease_name', 'Unknown')}")
        return result

    except Exception as e:
        logger.error(f"[Vision] Diagnosis failed: {e}")
        return {
            "error": str(e),
            "crop_name": normalized_crop,
            "health_status": "UNCERTAIN",
            "disease_name": "Unknown",
            "confidence": 0.0,
        }


root_agent = Agent(
    name="vision_agent",
    model="gemini-2.5-flash",
    description=(
        "Crop disease diagnosis specialist. Analyzes visual descriptions of crops "
        "against the ICAR-IIOR disease database and reference photos. "
        "Input: visual_description (what the crop looks like) and crop_name. "
        "Output: structured diagnosis with disease name, treatments, and confidence."
    ),
    instruction="""You are a crop disease diagnosis agent for ICAR-IIOR.
When you receive a crop image description or disease query:
1. Call crop_diagnosis_tool with the visual description and crop name
2. Return the structured diagnosis result exactly as received
Do NOT add conversational text. Return only the tool output.""",
    tools=[crop_diagnosis_tool],
)
