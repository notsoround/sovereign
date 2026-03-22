# Sovereign

Mac voice command center — Claude + FastAPI + React. Real-time voice commands, screen reading, and conversational AI.

## Requirements

- Python 3 with `pip`
- Node.js and npm (for the frontend)

## Setup

1. Clone the repository and enter the project directory.

2. Copy the environment template and add your Anthropic API key:

   ```bash
   cp .env.example .env
   ```

   Edit `.env` and set `ANTHROPIC_API_KEY`.

3. Install dependencies:

   ```bash
   ./setup.sh
   ```

   Or manually: `pip install -r backend/requirements.txt` and `npm install` in `frontend/`.

## Run

From the project root:

```bash
./start.sh
```

- Backend API: `http://localhost:3847`
- Frontend: `http://localhost:3000`

The backend loads `.env` from the project root.

## Docker

A `Dockerfile` is included; adapt build and run commands for your environment.
