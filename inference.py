import os
import textwrap
from typing import List
from openai import OpenAI

API_KEY = os.getenv("HF_TOKEN") or os.getenv("API_KEY")
API_BASE_URL = os.getenv("API_BASE_URL", "https://router.huggingface.co/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "Qwen/Qwen2.5-72B-Instruct")
BENCHMARK = "ecoroute"
SUCCESS_SCORE_THRESHOLD = 0.5

SYSTEM_PROMPT = textwrap.dedent("""
    You are controlling an electric delivery van in a smart city.
    Your goal is to deliver packages to delivery centers efficiently.

    Rules:
    - You can ONLY charge at the warehouse
    - Electricity is cheaper at night (low) than day (high)
    - Traffic jams can double battery drain in hard mode
    - Battery hitting 0 ends the episode with heavy penalty

    Available actions (reply with ONLY the action name, nothing else):
    - move_to_center_1
    - move_to_center_2
    - move_to_center_3
    - move_to_warehouse
    - deliver
    - charge
    - wait

    Strategy:
    - Always deliver when at the correct target location
    - Charge when price is low and battery is below 50%
    - Avoid charging when price is high unless battery is critical
    - Return to warehouse before charging
""").strip()


def log_start(task: str, env: str, model: str) -> None:
    print(f"[START] task={task} env={env} model={model}", flush=True)


def log_step(step: int, action: str, reward: float, done: bool, error) -> None:
    error_str = str(error) if error else "null"
    done_str = str(done).lower()
    print(f"[STEP] step={step} action={action} reward={reward:.2f} done={done_str} error={error_str}", flush=True)


def log_end(success: bool, steps: int, score: float, rewards: List[float]) -> None:
    rewards_str = ",".join(f"{r:.2f}" for r in rewards)
    print(f"[END] success={str(success).lower()} steps={steps} score={score:.3f} rewards={rewards_str}", flush=True)


def get_action(client: OpenAI, observation: dict, message_history: List[dict]) -> str:
    user_prompt = textwrap.dedent(f"""
        Current state:
        - Battery: {observation['battery']}%
        - Location: {observation['location']}
        - Electricity price: {observation['electricity_price']}
        - Packages delivered: {observation['packages_delivered']}
        - Current target: {observation['current_target']}
        - Step: {observation['step_count']}

        What is your next action?
    """).strip()

    message_history.append({"role": "user", "content": user_prompt})

    valid_actions = [
        "move_to_center_1", "move_to_center_2", "move_to_center_3",
        "move_to_warehouse", "deliver", "charge", "wait"
    ]

    try:
        completion = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT}
            ] + message_history[-10:],
            temperature=0.1,
            max_tokens=20,
            stream=False,
        )
        action = (completion.choices[0].message.content or "").strip().lower()
        message_history.append({"role": "assistant", "content": action})

        if action not in valid_actions:
            return "wait"
        return action

    except Exception as exc:
        print(f"[DEBUG] Model request failed: {exc}", flush=True)
        message_history.append({"role": "assistant", "content": "wait"})
        return "wait"


def calculate_score(packages_done: int, packages_needed: int,
                    battery_left: float, steps_taken: int, max_steps: int) -> float:
    delivery_score = packages_done / packages_needed
    battery_score = (max(0, battery_left) / 100) * 0.1
    efficiency = 1 - (steps_taken / max_steps)
    score = delivery_score * 0.7 + battery_score * 0.1 + efficiency * 0.2
    return min(1.0, max(0.0, score))


def run_task(task_name: str) -> None:
    from environment import DeliveryEnvironment
    from models import DeliveryAction

    client = OpenAI(base_url=API_BASE_URL, api_key=API_KEY)
    env = DeliveryEnvironment()
    env.set_mode(task_name)

    rewards: List[float] = []
    steps_taken = 0
    score = 0.0
    success = False
    message_history: List[dict] = []

    log_start(task=task_name, env=BENCHMARK, model=MODEL_NAME)

    try:
        obs = env.reset()
        observation = obs.model_dump()
        done = False

        for step in range(1, env.max_steps + 1):
            if done:
                break

            action = get_action(client, observation, message_history)
            obs = env.step(DeliveryAction(action=action))
            observation = obs.model_dump()

            # Calculate reward
            packages_needed = len(env.destinations)
            packages_done = env.packages_delivered
            battery_left = env.battery

            delivery_score = packages_done / packages_needed
            battery_score = (max(0, battery_left) / 100) * 0.1
            efficiency = 1 - (step / env.max_steps)
            reward = delivery_score * 0.7 + battery_score * 0.1 + efficiency * 0.2

            # Check done
            if env.battery <= 0:
                done = True
            if env.step_count >= env.max_steps:
                done = True
            if env.packages_delivered == len(env.destinations):
                done = True

            rewards.append(reward)
            steps_taken = step
            error = None if reward >= 0 else "negative reward"

            log_step(
                step=step,
                action=action,
                reward=reward,
                done=done,
                error=error
            )

            if done:
                break

        score = calculate_score(
            packages_done=env.packages_delivered,
            packages_needed=len(env.destinations),
            battery_left=env.battery,
            steps_taken=steps_taken,
            max_steps=env.max_steps
        )
        success = score >= SUCCESS_SCORE_THRESHOLD

    except Exception as e:
        print(f"[DEBUG] Task error: {e}", flush=True)

    finally:
        log_end(success=success, steps=steps_taken, score=score, rewards=rewards)


if __name__ == "__main__":
    for task in ["easy", "medium", "hard"]:
        print(f"\n{'='*50}")
        print(f"Running task: {task}")
        print(f"{'='*50}")
        run_task(task)
