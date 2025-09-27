# 2D Robot Simulator

A real-time 2D robot simulation system with WebSocket communication, collision detection, and goal-reaching functionality.

## System Overview

The simulator consists of three main components:
- **Robot Simulator** - Visual interface showing robot, obstacles, and goal
- **Remote Controller** - Web-based control panel for robot commands
- **Python Server** - Backend handling WebSocket communication and API endpoints

## Features

- Real-time robot movement with visual feedback
- Collision detection with obstacles (Minimal)
- Goal-reaching detection with visual notifications
- Robot will create its own self pathing
- Destination will also change randomly 
- Obstacles will also move simultaneously
- WebSocket-based communication
- RESTful API for robot control
- Clean, responsive UI design

## Code

-GOAL_STATE = {"x": 550, "y": 80} 
-OBSTACLE_SIZE = 30
-WIDTH = 600
-HEIGHT = 600
-SIM_DELAY = 0.05  # 50ms delay (20 FPS)
-DETECTION_RADIUS = 75 

## Specialized Buttons

-Specific Buttons for  different purposes (Robot,Green Flags,Obstacles)
-We also have the options to Pause,Play and Reset the Movements of the obstacles
-Works on the real time environment

## Architecture

```
┌─────────────────┐    WebSocket     ┌──────────────────┐
│  Robot Simulator│ ←──────────────→ │   Python Server  │
└─────────────────┘                  └──────────────────┘
                                             ↑
                                        HTTP REST API
                                             │
┌─────────────────┐                         │
│ Remote Controller│ ←───────────────────────┘
└─────────────────┘
```

## Getting Started
pip install -r requirements.txt

### Prerequisites

- Python 3.7+
- Modern web browser
- Required Python packages:
  ```bash
  pip install flask websockets asyncio
  ```

### Installation & Setup

1. **Start the Python Server**
   ```bash
   python server.py
   ```
   - WebSocket Server: [http://localhost:8000]
   - Flask API Server: `http://localhost:5001`
   
   - After starting the server click on link http://localhost:8000

## Canvas Specifications

- **Dimensions**: 650x600 pixels
- **Robot Size**: 18 pixels radius
- **Goal Size**: 15 pixels radius
- **Obstacle Size**: 25 pixels (default)
- **Detection Range**: ~33 pixels (robot + goal radius)

## API Endpoints

### Movement Commands

| Endpoint | Method | Description | Parameters |
|----------|--------|-------------|------------|
| `/move` | POST | Move robot to absolute position | `{"x": 325, "y": 300}` |
| `/move_rel` | POST | Move robot relative to current position | `{"angle": 45, "distance": 80}` |
| `/stop` | POST | Stop robot movement | None |

### Goal Management

| Endpoint | Method | Description | Parameters |
|----------|--------|-------------|------------|
| `/goal` | POST | Set goal position | `{"x": 550, "y": 80}` or `{"corner": "NE"}` |
| `/goal/status` | GET | Check if goal is reached | None |

### Obstacle Management

| Endpoint | Method | Description | Parameters |
|----------|--------|-------------|------------|
| `/obstacles` | GET | Get all obstacle coordinates | None |
| `/obstacles/random` | POST | Generate random obstacles | `{"count": 8}` |
| `/obstacles/positions` | POST | Set custom obstacles | `{"obstacles": [...]}` |

### System Status

| Endpoint | Method | Description | Returns |
|----------|--------|-------------|---------|
| `/status` | GET | Get system status | Connection count, collisions, goal status |
| `/collisions` | GET | Get collision count | Current collision count |
| `/reset` | POST | Reset entire system | Clears collisions, goal status, obstacles |

## WebSocket Messages

### Outgoing Commands (Controller → Simulator)
```json
let robotState = {x: 320, y: 380, angle: 0, status: 'Idle', collisions: 0, dist_to_goal: 318};
let goalState = {x: 550, y: 80};
let obstacles = [];
let isMoving = false;
let obstaclesMoving = true;
```

### Incoming Events (Simulator → Server)
```json
{"type": "collision", "collision": true, "robot_position": {...}, "obstacle_position": {...}}
{"type": "goal_reached", "robot_position": {...}, "goal_position": {...}}
{"type": "connection", "message": "2D Robot simulator connected"}
```

## Usage Examples

### Basic Movement
```javascript
// Move to specific coordinates
fetch('http://localhost:5001/move', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({x: 325, y: 300})
});

// Move relative to current position
fetch('http://localhost:5001/move_rel', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({angle: 90, distance: 100})
});
```

### Goal Management
```javascript
// Set goal to corner
fetch('http://localhost:5001/goal', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({corner: 'NE'})
});

// Check if goal is reached
fetch('http://localhost:5001/goal/status')
  .then(response => response.json())
  .then(data => console.log('Goal reached:', data.goal_reached));
```

### Obstacle Management
```javascript
// Get obstacle coordinates
fetch('http://localhost:5001/obstacles')
  .then(response => response.json())
  .then(data => console.log('Obstacles:', data.obstacles));

// Generate random obstacles
fetch('http://localhost:5001/obstacles/random', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({count: 10})
});
```

## Testing Goal Detection

Current setup for testing:
- **Robot starts at**: (320, 300)
- **Default goal**: (550, 80)

To test goal reaching:
1. Use absolute movement: X=550, Y=80
2. Watch for "GOAL REACHED!" message on canvas
3. Check goal status via `/goal/status` endpoint

## Corner Positions

| Corner | Coordinates |
|--------|-------------|
| NW (Top-Left) | (20, 20) |
| NE (Top-Right) | (630, 20) |
| SW (Bottom-Left) | (20, 580) |
| SE (Bottom-Right) | (630, 580) |

## File Structure

```
robot-simulator/
├── server.py                 # Python backend server with controller
├── simulator.html            # Main simulator interface
└── README.md                 # This file
```
