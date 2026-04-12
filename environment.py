import random
from uuid import uuid4
from typing import Dict, Any
from openenv.core.env_server.interfaces import Environment
from models import DeliveryAction, DeliveryObservation, DeliveryState

random.seed(42)

class DeliveryEnvironment(Environment):
    
    SUPPORTS_CONCURRENT_SESSIONS: bool = True
    
    CHARGING_LOCATIONS = ["warehouse"]
    
    def __init__(self):
        self.mode = "easy"
        self._state = None
        self.battery = 100
        self.location = "warehouse"
        self.packages_delivered = 0
        self.step_count = 0
        self.destinations = ["center_1"]
        self.current_target = "center_1"
        self.electricity_price = "low"
        self.max_steps = 20

    def set_mode(self, mode: str):
        self.mode = mode
        if mode == "easy":
            self.destinations = ["center_1"]
            self.battery = 100
            self.electricity_price = "low"
            self.max_steps = 20
        elif mode == "medium":
            self.destinations = ["center_1", "center_2"]
            self.battery = 70
            self.electricity_price = "low"
            self.max_steps = 30
        elif mode == "hard":
            self.destinations = ["center_1", "center_2", "center_3"]
            self.battery = 40
            self.electricity_price = "high"
            self.max_steps = 50

    def reset(self) -> DeliveryObservation:
        self.battery = 100
        self.location = "warehouse"
        self.packages_delivered = 0
        self.step_count = 0
        self.set_mode(self.mode)
        self.current_target = self.destinations[0]
        
        self._state = DeliveryState(
            episode_id=str(uuid4()),
            mode=self.mode,
            max_steps=self.max_steps
        )
        
        return self._get_observation()

    def update_electricity_price(self):
        if self.mode == "easy":
            self.electricity_price = "low"
            return
        cycle = (self.step_count // 5) % 2
        self.electricity_price = "low" if cycle == 0 else "high"

    def _get_observation(self) -> DeliveryObservation:
        return DeliveryObservation(
            battery=float(self.battery),
            location=self.location,
            electricity_price=self.electricity_price,
            packages_delivered=self.packages_delivered,
            current_target=self.current_target,
            step_count=self.step_count
        )

    def step(self, action: DeliveryAction) -> DeliveryObservation:
        self.step_count += 1
        self.update_electricity_price()
        act = action.action.strip().lower()

        MOVE_ACTIONS = [
            "move_to_center_1",
            "move_to_center_2", 
            "move_to_center_3",
            "move_to_warehouse"
        ]

        traffic_jam = False
        if self.mode == "hard" and act in MOVE_ACTIONS:
            traffic_jam = random.random() < 0.3

        if act == "move_to_center_1":
            cost = 40 if traffic_jam else 20
            self.battery -= cost
            self.battery = max(0, self.battery)
            self.location = "center_1"

        elif act == "move_to_center_2":
            cost = 50 if traffic_jam else 25
            self.battery -= cost
            self.battery = max(0, self.battery)
            self.location = "center_2"

        elif act == "move_to_center_3":
            cost = 60 if traffic_jam else 30
            self.battery -= cost
            self.battery = max(0, self.battery)
            self.location = "center_3"

        elif act == "move_to_warehouse":
            cost = 40 if traffic_jam else 20
            self.battery -= cost
            self.battery = max(0, self.battery)
            self.location = "warehouse"

        elif act == "deliver":
            if self.location == self.current_target:
                self.packages_delivered += 1
                current_index = self.destinations.index(self.current_target)
                if current_index < len(self.destinations) - 1:
                    self.current_target = self.destinations[current_index + 1]

        elif act == "charge":
            if self.location in self.CHARGING_LOCATIONS:
                if self.electricity_price == "low":
                    self.battery = min(100, self.battery + 30)
                else:
                    self.battery = min(100, self.battery + 30)

        return self._get_observation()

    @property
    def state(self) -> DeliveryState:
        return self._state
