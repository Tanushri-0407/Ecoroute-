import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from openenv.core.env_server.http_server import create_app
from models import DeliveryAction, DeliveryObservation
from environment import DeliveryEnvironment

app = create_app(
    DeliveryEnvironment,
    DeliveryAction,
    DeliveryObservation,
    env_name="ecoroute",
    max_concurrent_envs=10,
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
