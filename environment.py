import random
from pydantic import BaseModel
from typing import Literal, Tuple, Dict, Any

# Set seed for reproducibility
random.seed(42)

class Observation(BaseModel):
    battery: float
    location: str
    electricity_price: Literal["low", "high"]
    packages_delivered: int
    current_target: str
    step_count: int

class Action(BaseModel):
    action: Literal[
        "move_to_center_1",
        "move_to_center_2",
        "move_to_center_3",
        "move_to_warehouse",
        "deliver",
        "charge",
        "wait"
    ]

class Reward(BaseModel):
    value: float
    reason: str

class DeliveryEnv:
    CHARGING_LOCATIONS = ["warehouse"]

    def __init__(self, mode="easy"):
        self.mode = mode
        self.reset()

    def reset(self):
        self.battery = 100
        self.location = "warehouse"
        self.packages_delivered = 0
        self.step_count = 0

        if self.mode == "easy":
            self.destinations = ["center_1"]
            self.battery = 100
            self.electricity_price = "low"
            self.max_steps = 20

        elif self.mode == "medium":
            self.destinations = ["center_1", "center_2"]
            self.battery = 70
            self.electricity_price = "low"
            self.max_steps = 30

        elif self.mode == "hard":
            self.destinations = ["center_1", "center_2", "center_3"]
            self.battery = 40
            self.electricity_price = "high"
            self.max_steps = 50

        self.current_target = self.destinations[0]
        return self.get_observation()

    def update_electricity_price(self):
        if self.mode == "easy":
            self.electricity_price = "low"
            return
        cycle = (self.step_count // 5) % 2
        self.electricity_price = "low" if cycle == 0 else "high"

    def get_observation(self) -> Observation:
        return Observation(
            battery=float(self.battery),
            location=self.location,
            electricity_price=self.electricity_price,
            packages_delivered=self.packages_delivered,
            current_target=self.current_target,
            step_count=self.step_count
        )

    def state(self) -> Dict[str, Any]:
        return self.get_observation().model_dump()

    def step(self, action) -> Tuple[Observation, Reward, bool, Dict]:
        # Handle both Action object and string
        if isinstance(action, Action):
            action_str = action.action
        elif isinstance(action, str):
            action_str = action
        else:
            action_str = str(action)
            
        done = False
        reason = ""
        self.step_count += 1
        self.update_electricity_price()

        MOVE_ACTIONS = [
            "move_to_center_1",
            "move_to_center_2",
            "move_to_center_3",
            "move_to_warehouse"
        ]

        # Only roll traffic jam for movement actions in hard mode
        traffic_jam = False
        if self.mode == "hard" and action_str in MOVE_ACTIONS:
            traffic_jam = random.random() < 0.3

        if action_str == "move_to_center_1":
            cost = 40 if traffic_jam else 20
            self.battery -= cost
            self.battery = max(0, self.battery)
            self.location = "center_1"
            reason = f"Moved to center_1 (battery -{cost}%)"
            if traffic_jam:
                reason += " [TRAFFIC JAM!]"
            reward_obj = Reward(value=-0.5, reason=reason)

        elif action_str == "move_to_center_2":
            cost = 50 if traffic_jam else 25
            self.battery -= cost
            self.battery = max(0, self.battery)
            self.location = "center_2"
            reason = f"Moved to center_2 (battery -{cost}%)"
            if traffic_jam:
                reason += " [TRAFFIC JAM!]"
            reward_obj = Reward(value=-0.5, reason=reason)

        elif action_str == "move_to_center_3":
            cost = 60 if traffic_jam else 30
            self.battery -= cost
            self.battery = max(0, self.battery)
            self.location = "center_3"
            reason = f"Moved to center_3 (battery -{cost}%)"
            if traffic_jam:
                reason += " [TRAFFIC JAM!]"
            reward_obj = Reward(value=-0.5, reason=reason)

        elif action_str == "move_to_warehouse":
            cost = 40 if traffic_jam else 20
            self.battery -= cost
            self.battery = max(0, self.battery)
            self.location = "warehouse"
            reason = f"Returned to warehouse (battery -{cost}%)"
            if traffic_jam:
                reason += " [TRAFFIC JAM!]"
            reward_obj = Reward(value=-0.5, reason=reason)

        elif action_str == "deliver":
            if self.location == self.current_target:
                self.packages_delivered += 1
                reason = f"Package delivered to {self.current_target}!"
                current_index = self.destinations.index(self.current_target)
                if current_index < len(self.destinations) - 1:
                    self.current_target = self.destinations[current_index + 1]
                else:
                    done = True
                reward_obj = Reward(value=20.0, reason=reason)
            else:
                reason = f"Wrong location! Can't deliver at {self.location}"
                reward_obj = Reward(value=-5.0, reason=reason)

        elif action_str == "charge":
            if self.location in self.CHARGING_LOCATIONS:
                if self.electricity_price == "low":
                    self.battery = min(100, self.battery + 30)
                    reason = "Smart charging during low price!"
                    reward_obj = Reward(value=2.0, reason=reason)
                else:
                    self.battery = min(100, self.battery + 30)
                    reason = "Expensive charging during high price!"
                    reward_obj = Reward(value=-10.0, reason=reason)
            else:
                reason = f"Can't charge at {self.location}! Go to warehouse first."
                reward_obj = Reward(value=-5.0, reason=reason)

        elif action_str == "wait":
            reason = "Waiting for better conditions..."
            reward_obj = Reward(value=0.0, reason=reason)   # FIXED: was -0.1

        else:
            reason = "Invalid action!"
            reward_obj = Reward(value=-1.0, reason=reason)

        # Battery dead check
        if self.battery <= 0:
            reason = "Battery dead! Van stranded!"
            reward_obj = Reward(value=-100.0, reason=reason)
            done = True

        # Max steps timeout
        if self.step_count >= self.max_steps and not done:
            done = True
            reason = "Time limit reached!"
            reward_obj = Reward(value=0.0, reason=reason)

        return self.get_observation(), reward_obj, done, {"reason": reward_obj.reason}