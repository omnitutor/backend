# OmniTutor Backend

OmniTutor is an AI learning companion that helps students understand concepts through real-time audio, vision, and contextual tutoring.

## Architecture

```mermaid
flowchart TB
    subgraph Client["Client / Frontend"]
        Web["Web App"]
    end

    subgraph API["OmniTutor Backend (FastAPI)"]
        Health["/api/v1/health"]
        Sessions["/api/v1/sessions"]
        WS["/api/v1/ws/session/:id\n/sessions/:id/ws"]
        Users["/api/v1/users"]
        Nav["/api/v1/navigator/calculate-action"]
    end

    subgraph Services["Services"]
        SM["SessionManager"]
        MeetBot["Meet Bot\n(Playwright)"]
        Gemini["Gemini Live\n(Vision, ASR, TTS)"]
        Trans["Translation\nService"]
        Emotion["Emotion\nDetector"]
    end

    subgraph External["External"]
        Meet["Google Meet"]
        Supabase["Supabase\n(PostgreSQL)"]
    end

    Web -->|"POST create session\nGET/DELETE session"| Sessions
    Web -->|"WebSocket\n(audio, transcript, state)"| WS
    Web -->|"User CRUD"| Users
    Web -->|"Screenshot → next click"| Nav

    Sessions --> SM
    Sessions -->|"launch"| MeetBot
    WS --> SM
    WS --> Gemini
    WS --> Trans
    WS --> Emotion
    WS --> Supabase

    MeetBot -->|"screenshot"| Nav
    Nav -->|"image + context"| Gemini
    Nav -->|"point [x,y], status"| MeetBot
    MeetBot -->|"navigate, click join"| Meet

    SM --> Supabase
    MeetBot --> SM
```

**Flow summary:**

- **Sessions**: `POST /api/v1/sessions` creates a session, starts a **Meet Bot** (Playwright/Chromium), and returns `id`, `state`, and `ws_url`. The bot uses the **Navigator** API (Gemini Vision) to drive the join flow (screenshots → next click) until it joins Google Meet.
- **WebSocket**: Clients connect to `ws_url` for real-time audio, transcripts, emotion, and state; the backend streams with **Gemini Live** and persists to **Supabase**.
- **Navigator**: `POST /api/v1/navigator/calculate-action` accepts a base64 screenshot and returns `status` (joined / pending / continue) and optional click `point` for the Meet bot.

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