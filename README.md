# FarmAI - Real-Time Multimodal Agricultural Assistant

> **Gemini Live Agent Challenge Submission** | Built for ICAR-IIOR (Indian Institute of Oilseeds Research)

FarmAI is a multi-agent AI system that helps Indian oilseed farmers with real-time crop advice and disease diagnosis. Farmers interact via text, voice, or live video using their phone browser.

## Architecture

```
Farmer's Phone (Browser)
    │
    ├── Text / Audio / Video
    │
    ▼
┌─────────────────────────────────┐
│  Dispatch Service (Cloud Run)   │
│  FastAPI + WebSocket            │
│  ADK Bidi-Streaming             │
│  Gemini Live 2.5 Flash          │
│  (Native Audio)                 │
│                                 │
│  Tools:                         │
│  ├── AgentTool(Vision Agent)    │
│  ├── AgentTool(Knowledge Agent) │
│  └── monitor_crop_feed          │
│       (Streaming Tool)          │
└──────┬──────────┬───────────────┘
       │          │
       ▼          ▼
┌──────────┐ ┌──────────────┐
│  Vision  │ │  Knowledge   │
│  Agent   │ │  Agent       │
│  (A2A)   │ │  (A2A)       │
│          │ │              │
│  Gemini  │ │  Gemini 2.5  │
│  2.5     │ │  Flash (1M   │
│  Flash   │ │  tokens)     │
└────┬─────┘ └──────┬───────┘
     │               │
     ▼               ▼
┌────────────────────────────┐
│  Google Cloud Storage      │
│  gs://farm-kb/             │
│  ├── crop/     (txt docs)  │
│  └── disease/  (txt + jpg) │
└────────────────────────────┘
```

## GCP Services Used

| Service | Purpose |
|---------|---------|
| **Vertex AI** | Gemini Live 2.5 Flash Native Audio + Gemini 2.5 Flash |
| **Cloud Run** | 3 serverless microservices |
| **Cloud Storage** | Crop + disease knowledge base |
| **Cloud Build** | CI/CD pipeline |
| **Artifact Registry** | Docker image storage |
| **Cloud Logging** | Centralized observability |
| **IAM** | Service account auth |

## Key Features

- **3 Interaction Modes**: Text chat, voice conversation, live video
- **Gemini Live API**: Real-time bidi-streaming with native audio (natural voice, interruption support)
- **Multi-Agent System**: Dispatch + Vision + Knowledge agents communicating via A2A protocol
- **Full-Context Retrieval**: Complete crop documents passed to Gemini's 1M token window (not RAG)
- **Disease Diagnosis**: Visual comparison against ICAR reference photos + disease database
- **Proactive Monitoring**: Background streaming tool alerts about crop health issues during video
- **Agent-as-Tool Pattern**: Dispatch stays in control while delegating to specialists

## Supported Crops

Castor, Groundnut, Linseed, Niger, Rapeseed-Mustard, Safflower, Sesame, Soybean, Sunflower

## Quick Start (Local Development)

### Prerequisites

- Python 3.12+
- Node.js 20+
- Google Cloud project with Vertex AI enabled
- `gcloud` CLI authenticated

### 1. Clone and setup

```bash
git clone <repo-url>
cd ICARGOOGLE
cp .env.example .env
# Edit .env with your GCP project ID
```

### 2. Install dependencies

```bash
# Backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Frontend
cd frontend && npm install && cd ..
```

### 3. Prepare knowledge base

```bash
# Convert disease .docx files (if needed)
python scripts/convert_docx.py --batch-dir /path/to/docx/ --output ./knowledge_base/disease

# Upload to GCS
python scripts/upload_to_gcs.py --bucket farm-kb --knowledge-dir ./knowledge_base
```

### 4. Start agents locally

```bash
# Terminal 1: Vision Agent (A2A on port 8081)
cd backend/vision_agent && python server.py

# Terminal 2: Knowledge Agent (A2A on port 8082)
cd backend/knowledge_agent && python server.py

# Terminal 3: Dispatch (main app on port 8080)
cd frontend && npm run build && cd ..
python backend/main.py
```

Open `http://localhost:8080` in your browser.

## Deploy to Google Cloud

### One-command deployment

```bash
chmod +x scripts/deploy.sh
./scripts/deploy.sh
```

### Or via Cloud Build (CI/CD)

```bash
gcloud builds submit --config cloudbuild.yaml \
  --substitutions _REGION=us-central1,_GCS_BUCKET=farm-kb
```

## Tech Stack

- **Backend**: FastAPI, Google ADK (Agent Development Kit), google-genai SDK
- **Frontend**: React + Vite
- **AI Models**: Gemini Live 2.5 Flash (native audio), Gemini 2.5 Flash (vision + knowledge)
- **Protocols**: WebSocket (bidi-streaming), A2A (Agent-to-Agent)
- **Infrastructure**: Cloud Run, GCS, Cloud Build, Artifact Registry

## Project Structure

```
ICARGOOGLE/
├── backend/
│   ├── main.py                    # FastAPI + WebSocket server
│   ├── dispatch_agent/
│   │   └── agent.py               # Dispatch Agent (bidi-streaming orchestrator)
│   ├── vision_agent/
│   │   ├── agent.py               # Vision Agent (crop diagnosis)
│   │   ├── server.py              # A2A server
│   │   └── Dockerfile
│   └── knowledge_agent/
│       ├── agent.py               # Knowledge Agent (full-doc retrieval)
│       ├── server.py              # A2A server
│       └── Dockerfile
├── frontend/
│   └── src/
│       ├── App.jsx                # Mode selector + routing
│       ├── useGeminiSocket.js     # WebSocket hook
│       ├── components/            # UI components
│       └── lib/                   # Audio utilities
├── scripts/
│   ├── convert_docx.py            # Disease .docx -> .txt + .jpg
│   ├── upload_to_gcs.py           # Upload knowledge base to GCS
│   └── deploy.sh                  # Full GCP deployment
├── knowledge_base/                # Local knowledge files
├── Dockerfile                     # Multi-stage (frontend + dispatch)
├── docker-compose.yaml            # Local multi-service dev
├── cloudbuild.yaml                # CI/CD pipeline
└── requirements.txt
```

## License

This project was created for the Gemini Live Agent Challenge hackathon.
#GeminiLiveAgentChallenge
