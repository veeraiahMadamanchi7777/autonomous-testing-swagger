from __future__ import annotations
from abc import ABC, abstractmethod
from ..models.endpoint import Endpoint
from ..models.scenario import Scenario


class BaseGenerator(ABC):
    @abstractmethod
    def generate(self, endpoint: Endpoint) -> list[Scenario]:
        ...
