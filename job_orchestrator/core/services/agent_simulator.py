import random
import time
from typing import Dict, Any, Optional
from functools import lru_cache

DEFAULT_CONFIG = {
    'delay_seconds': (0.5, 3),
    'timeout_rate': 0.05,
    'error_rate': 0.1,
    'permanent_error_rate': 0.02,
}


class AgentSimulator:
    def __init__(self):
        self.config = DEFAULT_CONFIG

    def execute_command(
            self,
            host_id: int,
            command: str,
            params: Optional[Dict] = None,
            timeout: int = 30
    ) -> Dict[str, Any]:

        delay = random.uniform(*self.config['delay_seconds'])
        time.sleep(delay)

        if random.random() < self.config['timeout_rate']:
            raise TimeoutError(f"Connection timeout to host {host_id} (>{timeout}s)")

        if random.random() < self.config['error_rate']:
            raise ConnectionError(f"Network error: cannot reach host {host_id}")

        if random.random() < self.config.get('permanent_error_rate', 0):
            raise RuntimeError(f"Agent permanently failed on {host_id}")

        return {
            'host_id': host_id,
            'command': command,
            'params': params or {},
            'status': 'success',
            'output': f"Command '{command}' executed successfully on host {host_id} (delay={delay:.2f}s)",
            'exit_code': 0,
            'duration': delay,
            'timestamp': time.time()
        }


@lru_cache(maxsize=1)
def get_agent_simulator() -> AgentSimulator:
    return AgentSimulator()


def fake_agent_call(
        host_id: int,
        command: str,
        params: Optional[Dict] = None,
        timeout: int = 30
) -> dict:
    simulator = get_agent_simulator()
    return simulator.execute_command(host_id, command, params, timeout)
