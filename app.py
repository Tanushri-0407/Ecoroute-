from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from environment import DeliveryEnv
import json

app = FastAPI(title="EcoRoute API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

env = DeliveryEnv(mode="easy")

# ---------- API Endpoints (for OpenEnv grader) ----------
@app.get("/")
def root():
    return {"name": "EcoRoute", "version": "1.0.0", "tasks": ["easy", "medium", "hard"]}

@app.post("/reset")
def reset(mode: str = "easy"):
    global env
    env = DeliveryEnv(mode=mode)
    obs = env.reset()
    return obs.model_dump()

@app.post("/step")
def step(action: str):
    obs, reward_obj, done, info = env.step(action)
    return {
        "observation": obs.model_dump(),
        "reward": reward_obj.value,
        "done": done,
        "info": info
    }

@app.get("/state")
def state():
    return env.state()

# ---------- HTML UI (for humans) ----------
html_content = """
<!DOCTYPE html>
<html>
<head>
    <title>EcoRoute - EV Delivery Simulator</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            background: #f0f7f0;
        }
        .container {
            background: white;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }
        h1 {
            color: #2c5e2e;
            text-align: center;
        }
        .status {
            background: #e8f5e9;
            padding: 15px;
            border-radius: 10px;
            margin: 20px 0;
            font-family: monospace;
            white-space: pre-wrap;
        }
        .controls {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 10px;
            margin: 20px 0;
        }
        button {
            background: #4caf50;
            color: white;
            border: none;
            padding: 12px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 14px;
            transition: 0.2s;
        }
        button:hover {
            background: #45a049;
            transform: scale(1.02);
        }
        button.danger {
            background: #f44336;
        }
        button.danger:hover {
            background: #da190b;
        }
        .reset-area {
            display: flex;
            gap: 10px;
            align-items: center;
            margin-bottom: 20px;
        }
        select {
            padding: 8px;
            border-radius: 5px;
            flex: 1;
        }
        .score {
            font-size: 18px;
            font-weight: bold;
            text-align: center;
            background: #fff3e0;
            padding: 10px;
            border-radius: 8px;
        }
        hr {
            margin: 20px 0;
        }
    </style>
</head>
<body>
<div class="container">
    <h1>🚚 EcoRoute - Green Grid Logistics</h1>
    <div class="reset-area">
        <select id="mode">
            <option value="easy">Easy (1 center, full battery)</option>
            <option value="medium">Medium (2 centers, dynamic price)</option>
            <option value="hard">Hard (3 centers, traffic jams)</option>
        </select>
        <button id="resetBtn">🔄 Reset Environment</button>
    </div>
    <div class="status" id="status">Click Reset to start</div>
    <div class="score" id="score">Total Score: 0</div>
    <hr>
    <div class="controls">
        <button id="c1">🏢 Center 1</button>
        <button id="c2">🏢 Center 2</button>
        <button id="c3">🏢 Center 3</button>
        <button id="warehouse">🏠 Warehouse</button>
        <button id="deliver">📦 Deliver</button>
        <button id="charge">⚡ Charge</button>
        <button id="wait">⏳ Wait</button>
        <button id="ai" style="background:#ff9800">🤖 AI Agent</button>
    </div>
</div>
<script>
    let totalReward = 0;

    async function apiCall(endpoint, body = null) {
        const options = { method: 'POST', headers: { 'Content-Type': 'application/json' } };
        if (body) options.body = JSON.stringify(body);
        const response = await fetch(endpoint, options);
        return response.json();
    }

    async function reset() {
        const mode = document.getElementById('mode').value;
        const url = `/reset?mode=${mode}`;
        const response = await fetch(url, { method: 'POST' });
        const obs = await response.json();
        totalReward = 0;
        updateUI(obs, null);
        document.getElementById('score').innerText = `Total Score: 0`;
    }

    async function takeAction(action) {
        const response = await fetch(`/step?action=${action}`, { method: 'POST' });
        const data = await response.json();
        totalReward += data.reward;
        updateUI(data.observation, data);
        document.getElementById('score').innerHTML = `Total Score: ${totalReward.toFixed(1)}<br>Last reward: ${data.reward.toFixed(1)} (${data.info.reason || ''})`;
        if (data.done) {
            setTimeout(() => alert('Episode complete! Click Reset to start new episode.'), 100);
        }
    }

    async function aiAgent() {
        // Simple rule-based AI
        const stateRes = await fetch('/state');
        const state = await stateRes.json();
        let action = 'wait';
        if (state.location === 'warehouse' && state.battery < 80 && state.electricity_price === 'low') action = 'charge';
        else if (state.location === state.current_target) action = 'deliver';
        else if (state.battery < 20) action = 'move_to_warehouse';
        else if (state.current_target === 'center_1') action = 'move_to_center_1';
        else if (state.current_target === 'center_2') action = 'move_to_center_2';
        else if (state.current_target === 'center_3') action = 'move_to_center_3';
        await takeAction(action);
    }

    function updateUI(obs, stepData) {
        const statusDiv = document.getElementById('status');
        let html = `🔋 Battery: ${obs.battery}%<br>`;
        html += `📍 Location: ${obs.location}<br>`;
        html += `💰 Electricity Price: ${obs.electricity_price}<br>`;
        html += `📦 Packages Delivered: ${obs.packages_delivered}<br>`;
        html += `🎯 Current Target: ${obs.current_target}<br>`;
        html += `🔢 Steps Taken: ${obs.step_count}<br>`;
        if (stepData && stepData.done) html += `<br><b>✅ Episode Complete!</b>`;
        statusDiv.innerHTML = html;
    }

    document.getElementById('resetBtn').onclick = reset;
    document.getElementById('c1').onclick = () => takeAction('move_to_center_1');
    document.getElementById('c2').onclick = () => takeAction('move_to_center_2');
    document.getElementById('c3').onclick = () => takeAction('move_to_center_3');
    document.getElementById('warehouse').onclick = () => takeAction('move_to_warehouse');
    document.getElementById('deliver').onclick = () => takeAction('deliver');
    document.getElementById('charge').onclick = () => takeAction('charge');
    document.getElementById('wait').onclick = () => takeAction('wait');
    document.getElementById('ai').onclick = aiAgent;

    // Auto-reset on page load
    reset();
</script>
</body>
</html>
"""

@app.get("/ui", response_class=HTMLResponse)
async def get_ui():
    return HTMLResponse(content=html_content)

# Also serve UI at root (optional)
@app.get("/home", response_class=HTMLResponse)
async def home():
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7860)