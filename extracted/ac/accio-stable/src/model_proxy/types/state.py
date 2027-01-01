from dataclasses import dataclass


@dataclass
class ProxyState:
    ready: bool = False
    shutting_down: bool = False

    def health(self) -> bool:
        return self.ready and not self.shutting_down
