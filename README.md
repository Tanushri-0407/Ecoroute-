---
title: EcoRoute Environment Server
emoji: 🚚
colorFrom: green
colorTo: blue
sdk: docker
pinned: false
app_port: 8000
base_path: /web
tags:
  - openenv
---
## Why I Built This
As a first-year student from Belagavi, I wanted to model a problem that actually matters. 
India is rapidly adopting electric vehicles for last-mile delivery, but managing EV fleets 
is complex — when do you charge? How do you handle traffic? How do you minimize costs while 
meeting delivery deadlines? EcoRoute is my attempt to model this real decision-making challenge 
as an RL environment.

## What is EcoRoute?
EcoRoute is a reinforcement learning environment where an AI agent manages an electric delivery 
van in a smart city. The agent must balance three competing priorities:
- 📦 Delivering packages to the right centers
- 🔋 Managing battery life carefully
- 💡 Minimizing electricity costs by charging smart (prices change every 5 steps)

## Environment Design

### Action Space (categorical)
| Action | Description | Battery Cost |
|--------|-------------|--------------|
| move_to_center_1 | Move to delivery center 1 | -20% (normal) / -40% (traffic jam) |
| move_to_center_2 | Move to delivery center 2 | -25% (normal) / -50% (traffic jam) |
| move_to_center_3 | Move to delivery center 3 | -30% (normal) / -60% (traffic jam) |
| move_to_warehouse | Return to warehouse | -20% (normal) / -40% (traffic jam) |
| deliver | Deliver package at current location | 0% |
| charge | Charge battery (only at warehouse) | 0% |
| wait | Wait for better conditions | 0% |

### Observation Space
| Field | Type | Description |
|-------|------|-------------|
| battery | float | Current battery % (0-100) |
| location | string | Current location |
| electricity_price | string | Current price (low/high) |
| packages_delivered | int | Packages delivered so far |
| current_target | string | Next delivery target |
| step_count | int | Current step number |

### Reward Function
| Event | Reward | Reason |
|-------|--------|--------|
| Successful delivery | +20 | Primary goal |
| Smart charging (low price) | +2 | Encourages efficiency |
| Expensive charging (high price) | -10 | Discourages waste |
| Movement | -0.5 | Encourages shortest path |
| Wrong delivery location | -5 | Penalizes poor planning |
| Charging outside warehouse | -5 | Location constraint |
| Battery dead | -100 | Critical failure |
| Waiting | -0.1 | Small cost for patience |

## Tasks & Difficulty Progression
| Task | Centers | Battery | Price | Traffic | Max Steps |
|------|---------|---------|-------|---------|-----------|
| easy | 1 | 100% | Always low | None | 20 |
| medium | 2 | 70% | Dynamic | None | 30 |
| hard | 3 | 40% | Starts high | 30% chance | 50 |

## Scoring Formula
score = delivery_score * 0.7 + battery_score * 0.1 + efficiency * 0.2

Where:
- delivery_score = packages_delivered / total_packages
- battery_score = battery_remaining / 100
- efficiency = 1 - (steps_taken / max_steps)

## Baseline Scores
| Task | Score | Steps |
|------|-------|-------|
| easy | 0.888 | 2 |
| medium | 0.862 | 4 |
| hard | ~0.383 | 5 |

## Setup & Usage
```bash
# Install dependencies
pip install -r requirements.txt

# Run inference
python inference.py

# Run API server
python app.py
```

## API Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| / | GET | Environment info |
| /reset | POST | Reset environment |
| /step | POST | Take an action |
| /state | GET | Get current state |

## Environment Variables
| Variable | Description |
|----------|-------------|
| HF_TOKEN | Hugging Face API token |
| API_BASE_URL | LLM endpoint (default: HF router) |
| MODEL_NAME | Model to use (default: Qwen2.5-72B) |z
