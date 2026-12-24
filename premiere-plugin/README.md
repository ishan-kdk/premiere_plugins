
# EDITOR AI for Adobe Premiere Pro

Version: 1.0.0

Platform:
- Windows 11
- Adobe Premiere Pro 27.x
- UXP 9.4

Architecture:
- Native Premiere UXP plugin
- Python FastAPI backend
- Local media inspection
- Optional cloud AI ordering
- Premiere timeline transaction

## Requirements

1. Adobe Premiere Pro 27.x.
2. Adobe UXP Developer Tool 2.2 or later.
3. Python 3.11 or later.
4. FFmpeg and FFprobe.
5. Visual Studio Code.
6. Internet access for cloud AI features.

## Backend setup

Open PowerShell.

Navigate to ai-backend:

    cd ai-backend

Create virtual environment:

    py -3.11 -m venv .venv

Activate:

    .\.venv\Scripts\Activate.ps1

Install:

    pip install -r requirements.txt

Copy:

    Copy-Item .env.example .env

Edit .env and configure:
- EDITOR_AI_TOKEN
- EDITOR_AI_MEDIA_ROOTS
- CLOUD_ENABLED
- CLOUD_API_KEY
- CLOUD_MODEL

Start:

    uvicorn app:app --host 127.0.0.1 --port 8000

Check:

    http://127.0.0.1:8000/api/health

## Premiere plugin setup

1. Open Premiere Pro.
2. Enable Developer Mode in Plugins preferences.
3. Restart Premiere.
4. Open UXP Developer Tool.
5. Add the premiere-plugin folder.
6. Load the plugin.
7. Open Window > UXP Plugins > EDITOR AI.

## First editing test

1. Open a Premiere project.
2. Create or open a sequence.
3. Import at least three video clips.
4. Select those clips in the Project panel.
5. Open EDITOR AI.
6. Enter the backend token.
7. Test the backend connection.
8. Enter a creative editing prompt.
9. Click Generate and apply AI edit.
10. Inspect the active sequence.
11. Undo if the result is not correct.
12. Review the result and approve export.
13. Export using Premiere's native export controls.

## Security

- Keep the backend bound to 127.0.0.1.
- Never expose the local service to the public internet.
- Keep cloud credentials in the backend environment.
- Only allow trusted media directories.
- Do not send media to cloud services without permission.
