from typing import List


class AgentMemory:
    """Simple placeholder memory for future agent state tracking."""

    def __init__(self) -> None:
        self.history: List[str] = []

    def add(self, text: str) -> None:
        self.history.append(text)

    def get_history(self) -> List[str]:
        return list(self.history)
