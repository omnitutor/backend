# OmniTutor Backend

OmniTutor is an AI learning companion that helps students understand concepts through real-time audio, vision, and contextual tutoring.

## Quick Start (for judges)

1.  **Environment Setup**:
    ```bash
    cp .env.example .env
    # Add your GEMINI_API_KEY, SUPABASE_URL, and SUPABASE_ANON_KEY to .env
    ```
2.  **Spin Up**:
    ```bash
    docker-compose up --build
    ```
3.  **Explore**:
    - API Documentation: [http://localhost:8080/docs](http://localhost:8080/docs)
    - WebSocket Endpoint: `ws://localhost:8080/api/v1/ws/session/{session_id}`

## Deploy to Cloud Run

1.  **Authenticate**:
    ```bash
    gcloud auth login
    ```
2.  **Deploy**:
    ```bash
    chmod +x deploy.sh && ./deploy.sh
    ```

## Features

- **Gemini Live Integration**: Real-time bidirectional audio streaming.
- **Multimodal Persistence**: Sessions, transcripts, and summaries saved to Supabase.
- **Vision & Emotion Analysis**: Context-aware tutoring with screen analysis and tone detection.
- **Creative Storyteller**: Multimodal post-session learning summaries.

## Tech Stack

- **FastAPI**: Core backend framework.
- **Google Gemini 2.0/2.5**: AI backbone (Live API, Vision, Pro).
- **Supabase**: PostgreSQL database & Real-time storage.
- **Docker**: Containerization and deployment.