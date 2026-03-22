#!/usr/bin/env python3
"""
SOVEREIGN - AI Voice Command Center
Backend Server
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json
import urllib.request
import urllib.error
import base64
import subprocess
import tempfile
import os
import asyncio
from pathlib import Path
from typing import List

from dotenv import load_dotenv

# Load .env from project root (repo), not only CWD when started from backend/
_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_ROOT / ".env")

app = FastAPI(title="Sovereign Voice Assistant")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Key
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

# Conversation history
conversation_history: List[dict] = []

# Web apps
WEB_APPS = {
    "teams": "https://teams.microsoft.com",
    "outlook": "https://outlook.office.com",
    "azure": "https://portal.azure.com",
    "gmail": "https://mail.google.com",
    "chatgpt": "https://chatgpt.com",
    "claude": "https://claude.ai",
}

BROWSERS = ["Chrome", "Safari", "DuckDuckGo", "Firefox", "Brave", "Arc", "Edge"]

class CommandRequest(BaseModel):
    text: str
    include_vision: bool = False

class ChatRequest(BaseModel):
    message: str
    include_vision: bool = False

def ask_claude(messages: List[dict], max_tokens: int = 1000):
    """Call Claude API with conversation history"""
    try:
        data = json.dumps({
            "model": "claude-sonnet-4-20250514",
            "max_tokens": max_tokens,
            "messages": messages
        }).encode('utf-8')
        
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=data,
            headers={
                "Content-Type": "application/json",
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01"
            }
        )
        
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode('utf-8'))
            return result['content'][0]['text']
            
    except Exception as e:
        print(f"Claude API error: {e}")
        return None

def take_screenshot():
    """Take screenshot and return base64"""
    try:
        temp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
        temp_path = temp_file.name
        temp_file.close()
        
        subprocess.run(['screencapture', '-x', temp_path], check=True)
        
        with open(temp_path, 'rb') as f:
            image_data = base64.b64encode(f.read()).decode('utf-8')
        
        os.unlink(temp_path)
        return image_data
    except Exception as e:
        print(f"Screenshot error: {e}")
        return None

def ask_claude_vision(prompt: str, image_base64: str):
    """Use Claude Vision API"""
    try:
        data = json.dumps({
            "model": "claude-sonnet-4-20250514",
            "max_tokens": 2000,
            "messages": [{
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/png",
                            "data": image_base64
                        }
                    },
                    {
                        "type": "text",
                        "text": prompt
                    }
                ]
            }]
        }).encode('utf-8')
        
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=data,
            headers={
                "Content-Type": "application/json",
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01"
            }
        )
        
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode('utf-8'))
            return result['content'][0]['text']
            
    except Exception as e:
        print(f"Vision API error: {e}")
        return None

def run_applescript(script: str):
    """Execute AppleScript"""
    try:
        result = subprocess.run(['osascript', '-e', script], 
                              capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except:
        return None

def execute_mac_command(action: str, app_name: str = None):
    """Execute Mac system commands"""
    
    if action == "dictation":
        run_applescript('''
            tell application "System Events"
                key down control
                delay 0.05
                key up control
                delay 0.3
                key down control
                delay 0.05
                key up control
            end tell
        ''')
        return "Dictation activated"
    
    elif action == "open_app" and app_name:
        app_lower = app_name.lower()
        
        if app_lower in WEB_APPS:
            url = WEB_APPS[app_lower]
            
            # Check if browser is active
            frontmost = run_applescript('tell application "System Events" to get name of first application process whose frontmost is true')
            is_browser = any(browser.lower() in frontmost.lower() for browser in BROWSERS) if frontmost else False
            
            if is_browser:
                script = f'tell application "{frontmost}" to open location "{url}"'
                run_applescript(script)
                return f"Opened {app_name} in {frontmost}"
            else:
                script = f'open location "{url}"'
                run_applescript(script)
                return f"Opened {app_name}"
        else:
            script = f'tell application "{app_name}" to activate'
            run_applescript(script)
            return f"Opened {app_name}"
    
    elif action == "enter":
        run_applescript('tell application "System Events" to key code 36')
        return "Pressed Enter"
    
    elif action == "tab":
        run_applescript('tell application "System Events" to key code 48')
        return "Pressed Tab"
    
    elif action == "shift_tab":
        run_applescript('tell application "System Events" to keystroke tab using shift down')
        return "Pressed Shift+Tab"
    
    elif action == "escape":
        run_applescript('tell application "System Events" to key code 53')
        return "Pressed Escape"
    
    elif action == "copy":
        run_applescript('tell application "System Events" to keystroke "c" using command down')
        return "Copied"
    
    elif action == "paste":
        run_applescript('tell application "System Events" to keystroke "v" using command down')
        return "Pasted"
    
    elif action == "cut":
        run_applescript('tell application "System Events" to keystroke "x" using command down')
        return "Cut"
    
    elif action == "select_all":
        run_applescript('tell application "System Events" to keystroke "a" using command down')
        return "Selected all"
    
    elif action == "undo":
        run_applescript('tell application "System Events" to keystroke "z" using command down')
        return "Undo"
    
    elif action == "delete":
        run_applescript('tell application "System Events" to key code 51')
        return "Deleted"
    
    elif action == "screenshot":
        run_applescript('tell application "System Events" to keystroke "4" using {command down, shift down}')
        return "Screenshot tool activated"
    
    elif action == "save":
        run_applescript('tell application "System Events" to keystroke "s" using command down')
        return "Saved"
    
    elif action == "find":
        run_applescript('tell application "System Events" to keystroke "f" using command down')
        return "Find activated"
    
    elif action == "close_window" or action == "close_tab":
        run_applescript('tell application "System Events" to keystroke "w" using command down')
        return "Closed"
    
    elif action == "minimize":
        run_applescript('tell application "System Events" to keystroke "m" using command down')
        return "Minimized"
    
    elif action == "switch_app":
        run_applescript('tell application "System Events" to keystroke tab using command down')
        return "App switcher activated"
    
    elif action == "switch_window":
        run_applescript('tell application "System Events" to keystroke "`" using command down')
        return "Window switcher activated"
    
    elif action == "next_tab":
        run_applescript('tell application "System Events" to keystroke "}" using {command down, shift down}')
        return "Next tab"
    
    elif action == "previous_tab":
        run_applescript('tell application "System Events" to keystroke "{" using {command down, shift down}')
        return "Previous tab"
    
    elif action == "new_tab":
        run_applescript('tell application "System Events" to keystroke "t" using command down')
        return "New tab"
    
    return f"Command executed: {action}"

@app.get("/")
async def root():
    return {"status": "Sovereign is online", "version": "1.0"}

@app.post("/parse")
async def parse_command(request: CommandRequest):
    """Parse voice input to determine if it's a command or conversation"""
    
    prompt = f"""Analyze this user input and determine if it's a Mac command or conversational.

User said: "{request.text}"

Mac commands include:
- Opening apps: "open chrome", "open chatgpt", etc.
- Keyboard actions: "mic on", "copy", "paste", "tab", "enter", "screenshot"
- Window actions: "close window", "minimize", "switch windows"

If it's a Mac command, return: {{"type": "mac_command", "action": "action_name", "app_name": "AppName"}}
If it's conversational, return: {{"type": "conversation"}}

Actions: open_app, dictation, enter, tab, copy, paste, screenshot, close_window, minimize, switch_window, switch_app, next_tab, previous_tab, new_tab, select_all, cut, undo, delete, save, find

ONLY return JSON, no explanation."""

    response = ask_claude([{"role": "user", "content": prompt}], max_tokens=200)
    
    if not response:
        raise HTTPException(status_code=500, detail="AI error")
    
    try:
        # Clean response
        if response.startswith('```'):
            lines = response.split('\n')
            response = '\n'.join(lines[1:-1])
        
        result = json.loads(response)
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/execute")
async def execute_command_endpoint(request: dict):
    """Execute a Mac command"""
    action = request.get("action")
    app_name = request.get("app_name")
    
    message = execute_mac_command(action, app_name)
    return {"success": True, "message": message}

@app.post("/command")
async def execute_command(request: CommandRequest):
    """Execute a voice command"""
    
    # Parse command with Claude
    prompt = f"""Parse this command and determine the action.

User said: "{request.text}"

If it's a Mac command (open app, press key, etc), return JSON: {{"type": "mac_command", "action": "action_name", "app_name": "AppName"}}
If it's a conversational message, return JSON: {{"type": "conversation"}}

Actions: open_app, dictation, enter, tab, copy, paste, screenshot, etc.
ONLY return JSON."""

    response = ask_claude([{"role": "user", "content": prompt}], max_tokens=200)
    
    if not response:
        raise HTTPException(status_code=500, detail="AI error")
    
    try:
        # Clean response
        if response.startswith('```'):
            lines = response.split('\n')
            response = '\n'.join(lines[1:-1])
        
        result = json.loads(response)
        
        if result.get("type") == "mac_command":
            action = result.get("action")
            app_name = result.get("app_name")
            message = execute_mac_command(action, app_name)
            return {"success": True, "message": message}
        
        else:
            # It's a conversation - handle via chat endpoint
            return {"success": True, "message": "Use /chat for conversations"}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat")
async def chat(request: ChatRequest):
    """Conversational chat with Claude"""
    
    # Add user message to history
    user_message = {"role": "user", "content": request.message}
    
    # If vision requested, include screenshot
    if request.include_vision:
        image = take_screenshot()
        if image:
            user_message["content"] = [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": image
                    }
                },
                {
                    "type": "text",
                    "text": request.message
                }
            ]
    
    # Build messages with history
    messages = conversation_history[-10:] + [user_message]  # Last 10 messages for context
    
    # Get Claude's response
    response = ask_claude(messages, max_tokens=1500)
    
    if not response:
        raise HTTPException(status_code=500, detail="AI error")
    
    # Add to history
    conversation_history.append(user_message)
    conversation_history.append({"role": "assistant", "content": response})
    
    return {"response": response, "history_length": len(conversation_history)}

@app.post("/screen")
async def read_screen():
    """Analyze and read screen content"""
    
    image = take_screenshot()
    if not image:
        raise HTTPException(status_code=500, detail="Screenshot failed")
    
    text = ask_claude_vision(
        "Extract the main text content from this screen. Focus on what's important. Provide clean, readable text.",
        image
    )
    
    if not text:
        raise HTTPException(status_code=500, detail="Vision analysis failed")
    
    return {"text": text}

@app.post("/clear")
async def clear_history():
    """Clear conversation history"""
    global conversation_history
    conversation_history = []
    return {"message": "History cleared"}

@app.get("/health")
async def health():
    return {"status": "healthy", "conversations": len(conversation_history)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3847)
