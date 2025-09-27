import asyncio
import json
import math
import random
from typing import List, Dict

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import os

# --- Global State & Constants ---
app = FastAPI()

# Serve static files (HTML, JS, CSS) from current directory
static_dir = os.path.dirname(os.path.abspath(__file__))
app.mount("/static", StaticFiles(directory=static_dir), name="static")

ROBOT_STATE = {
    "x": 320.0,
    "y": 380.0,
    "angle": 0.0,
    "status": "Idle",
    "collisions": 0,
    "radius": 10,
    "speed": 4.0  # MEDIUM ROBOT SPEED (Adjusted from 7.0 for better zero-collision chance)
}

GOAL_STATE = {"x": 550, "y": 80} 
OBSTACLE_SIZE = 30
WIDTH = 600
HEIGHT = 600
SIM_DELAY = 0.05  # 50ms delay (20 FPS)
DETECTION_RADIUS = 75 

obstacles: List[Dict] = []
is_moving = False
obstacles_moving = True 

# --- Utility Functions ---

def reset_robot_position():
    """Sets the robot to a random, safe starting position."""
    global ROBOT_STATE
    ROBOT_STATE.update({
        "x": random.randint(ROBOT_STATE["radius"] + 50, WIDTH // 2 - 50),
        "y": random.randint(HEIGHT // 2 + 50, HEIGHT - ROBOT_STATE["radius"] - 50),
        "angle": 0.0, 
        "status": "Idle", 
        "collisions": 0
    })

def set_random_goal():
    """Sets the goal to a random position across the entire board."""
    global GOAL_STATE
    GOAL_STATE["x"] = random.randint(50, WIDTH - 50) 
    GOAL_STATE["y"] = random.randint(50, HEIGHT - 50)

def generate_obstacles(num=8, width=WIDTH, height=HEIGHT, size=OBSTACLE_SIZE):
    """Generates a new set of random obstacles, avoiding robot and goal areas."""
    global obstacles
    obstacles = []
    min_padding = 50
    safe_zone = 50

    set_random_goal() 

    for _ in range(num):
        x = random.randint(min_padding, width - size - min_padding)
        y = random.randint(min_padding, height - size - min_padding)
        
        dist_to_robot = math.hypot(x - ROBOT_STATE["x"], y - ROBOT_STATE["y"])
        dist_to_goal = math.hypot(x - GOAL_STATE["x"], y - GOAL_STATE["y"])
        
        if dist_to_robot > safe_zone and dist_to_goal > safe_zone:
            # MEDIUM OBSTACLE SPEED (Adjusted from 3.0)
            velocity_x = random.uniform(-1, 1) * 2.0  
            velocity_y = random.uniform(-1, 1) * 2.0
            obstacles.append({"x": x, "y": y, "size": size, "vx": velocity_x, "vy": velocity_y})
    
    return obstacles

def move_obstacles():
    """Updates the position of each obstacle and handles boundary reflection."""
    global obstacles
    for obs in obstacles:
        obs["x"] += obs["vx"]
        obs["y"] += obs["vy"]

        if obs["x"] <= 0 or obs["x"] + obs["size"] >= WIDTH:
            obs["vx"] *= -1
        if obs["y"] <= 0 or obs["y"] + obs["size"] >= HEIGHT:
            obs["vy"] *= -1

def check_collision(x1, y1, r1, obs):
    """Checks for collision between a point (x1, y1) with radius r1 and an obstacle."""
    closest_x = max(obs["x"], min(x1, obs["x"] + obs["size"]))
    closest_y = max(obs["y"], min(y1, obs["y"] + obs["size"]))

    dist_x = x1 - closest_x
    dist_y = y1 - closest_y

    distance = math.hypot(dist_x, dist_y)
    return distance < r1

def move_robot():
    """Calculates the robot's next position and applies smooth, zero-collision avoidance."""
    
    # 1. Goal Seeking (Displacement Vector)
    dx = GOAL_STATE["x"] - ROBOT_STATE["x"]
    dy = GOAL_STATE["y"] - ROBOT_STATE["y"]
    distance_to_goal = math.hypot(dx, dy)
    target_angle = math.atan2(dy, dx)

    if distance_to_goal < ROBOT_STATE["radius"] + ROBOT_STATE["speed"]:
        ROBOT_STATE["status"] = "Goal Reached!"
        return True, distance_to_goal

    # 2. Obstacle Sensing
    avoidance_needed = False
    for obs in obstacles:
        dist_to_obs = math.hypot(ROBOT_STATE["x"] - (obs["x"] + obs["size"]/2), ROBOT_STATE["y"] - (obs["y"] + obs["size"]/2))
        
        if dist_to_obs < DETECTION_RADIUS + ROBOT_STATE["radius"]:
            avoidance_needed = True
            break
            
    if avoidance_needed:
        ROBOT_STATE["status"] = "Avoiding Obstacle"
        
        closest_obs = min(obstacles, key=lambda obs: math.hypot(ROBOT_STATE["x"] - (obs["x"] + obs["size"]/2), ROBOT_STATE["y"] - (obs["y"] + obs["size"]/2)))
        
        # 3. Calculate Evasive Path
        angle_to_obs = math.atan2((closest_obs["y"] + closest_obs["size"]/2) - ROBOT_STATE["y"], (closest_obs["x"] + closest_obs["size"]/2) - ROBOT_STATE["x"])
        
        angle_diff = angle_to_obs - ROBOT_STATE["angle"]
        angle_diff = (angle_diff + math.pi) % (2 * math.pi) - math.pi 
        
        # Steer perpendicular (90 degrees) away from the obstacle
        if angle_diff > 0:
            steer_angle = angle_to_obs - math.pi / 2 # Steer right
        else:
            steer_angle = angle_to_obs + math.pi / 2 # Steer left
        
        # 4. Smooth the Turn and Choose Final Direction
        # Robust blending logic for smooth, goal-oriented dodging
        AVOIDANCE_SMOOTHING_FACTOR = 0.2 # Increased responsiveness
        GOAL_MIX_FACTOR = 0.8 
        current_angle = ROBOT_STATE["angle"]
        
        angle_difference_to_steer = steer_angle - current_angle
        angle_difference_to_steer = (angle_difference_to_steer + math.pi) % (2 * math.pi) - math.pi 
        
        # Apply avoidance factor (20% correction towards steer angle)
        new_angle = current_angle + angle_difference_to_steer * AVOIDANCE_SMOOTHING_FACTOR
        
        # Mix with Goal: prioritize avoidance (80%) but incorporate goal direction (20%)
        angle_to_goal_shortest = target_angle - new_angle
        angle_to_goal_shortest = (angle_to_goal_shortest + math.pi) % (2 * math.pi) - math.pi 

        # Only mix if the path is roughly pointing towards the goal side
        if abs(angle_to_goal_shortest) < math.pi / 2:
            new_angle = new_angle * GOAL_MIX_FACTOR + target_angle * (1 - GOAL_MIX_FACTOR)
        
        next_x = ROBOT_STATE["x"] + math.cos(new_angle) * ROBOT_STATE["speed"]
        next_y = ROBOT_STATE["y"] + math.sin(new_angle) * ROBOT_STATE["speed"]
        
    else:
        # No obstacle in sight, follow direct Displacement path
        ROBOT_STATE["status"] = "Moving"
        new_angle = target_angle
        next_x = ROBOT_STATE["x"] + math.cos(new_angle) * ROBOT_STATE["speed"]
        next_y = ROBOT_STATE["y"] + math.sin(new_angle) * ROBOT_STATE["speed"]

    # --- FINAL COLLISION CHECK (For counting, should be zero) ---
    for obs in obstacles:
        if check_collision(next_x, next_y, ROBOT_STATE["radius"], obs):
            ROBOT_STATE["collisions"] += 1
            ROBOT_STATE["status"] = "COLLISION! Avoidance Failed."
            break

    # 5. Execute Movement
    ROBOT_STATE["x"] = max(ROBOT_STATE["radius"], min(WIDTH - ROBOT_STATE["radius"], next_x))
    ROBOT_STATE["y"] = max(ROBOT_STATE["radius"], min(HEIGHT - ROBOT_STATE["radius"], next_y))
    ROBOT_STATE["angle"] = new_angle
    
    return False, distance_to_goal

def get_state_payload(distance):
    """Creates a unified JSON payload for the frontend."""
    return {
        "robot": {
            "x": round(ROBOT_STATE["x"], 2),
            "y": round(ROBOT_STATE["y"], 2),
            "angle": ROBOT_STATE["angle"],
            "status": ROBOT_STATE["status"],
            "collisions": ROBOT_STATE["collisions"],
            "dist_to_goal": round(distance)
        },
        "goal": GOAL_STATE,
        "obstacles": obstacles,
        "control": {"is_moving": is_moving, "obstacles_moving": obstacles_moving}
    }

# --- FastAPI Endpoints ---

@app.get("/")
async def get_html():
    """Serves the simulator.html file, loading all assets from /static."""
    html_path = os.path.join(static_dir, "simulator.html")
    try:
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        # Update asset paths to use /static/
        html_content = html_content.replace('src="', 'src="/static/')
        html_content = html_content.replace('href="', 'href="/static/')
        return HTMLResponse(content=html_content)
    except FileNotFoundError:
        return HTMLResponse("<h1>Error: simulator.html not found!</h1>", status_code=404)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    
    global is_moving, obstacles_moving
    
    reset_robot_position()
    generate_obstacles() 
    is_moving = False
    
    try:
        dist = math.hypot(GOAL_STATE["x"] - ROBOT_STATE["x"], GOAL_STATE["y"] - ROBOT_STATE["y"])
        await websocket.send_json(get_state_payload(dist))
        
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_json(), timeout=SIM_DELAY)
                
                command = data.get("command")
                if command == "START":
                    is_moving = True
                    ROBOT_STATE["status"] = "Moving"
                elif command == "RESET":
                    is_moving = False
                    reset_robot_position() 
                    generate_obstacles() 
                elif command == "RANDOM_GOAL":
                    set_random_goal() 
                    if ROBOT_STATE["status"] == "Goal Reached!" or ROBOT_STATE["status"] == "Idle":
                         ROBOT_STATE["status"] = "Moving"
                         is_moving = True
                elif command == "TOGGLE_OBSTACLES": 
                    obstacles_moving = not obstacles_moving
                    
            except asyncio.TimeoutError:
                pass 
            except Exception:
                pass 

            if obstacles_moving:
                move_obstacles()
            
            distance = math.hypot(GOAL_STATE["x"] - ROBOT_STATE["x"], ROBOT_STATE["y"] - ROBOT_STATE["y"])
            
            if is_moving and ROBOT_STATE["status"] != "Goal Reached!": 
                goal_reached, distance = move_robot()
                if goal_reached:
                    is_moving = False
            
            await websocket.send_json(get_state_payload(distance))
            
            await asyncio.sleep(SIM_DELAY)

    except WebSocketDisconnect:
        print("Client disconnectned.")
    except Exception as e:
        print(f"Server error: {e}")
    finally:
        is_moving = False
# Added run block for direct execution (as requested in previous step)
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="localhost", port=8000, reload=True)
