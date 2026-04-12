from typing import List, Optional
from pydantic import Field
from openenv.core.env_server.types import Action, Observation, State

class DeliveryAction(Action):
    action: str = Field(..., description="Action to take: move_to_center_1, move_to_center_2, move_to_center_3, move_to_warehouse, deliver, charge, wait")

class DeliveryObservation(Observation):
    battery: float = Field(..., description="Current battery percentage 0-100")
    location: str = Field(..., description="Current location of the van")
    electricity_price: str = Field(..., description="Current electricity price: low or high")
    packages_delivered: int = Field(..., description="Number of packages delivered so far")
    current_target: str = Field(..., description="Next delivery target")
    step_count: int = Field(..., description="Current step number")

class DeliveryState(State):
    episode_id: str = Field(..., description="Unique episode ID")
    mode: str = Field(..., description="Difficulty mode: easy, medium, hard")
    max_steps: int = Field(..., description="Maximum steps allowed")
