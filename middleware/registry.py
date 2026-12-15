from typing import Dict, Type
from .collectors.base import BaseCollector


class CollectorRegistry:
    _collectors: Dict[str, Type[BaseCollector]] = {}

    @classmethod
    def register(cls, collector_cls: Type[BaseCollector]) -> Type[BaseCollector]:
        cls._collectors[collector_cls.name] = collector_cls
        return collector_cls

    @classmethod
    def get(cls, name: str) -> BaseCollector:
        if name not in cls._collectors:
            available = ", ".join(cls._collectors.keys())
            raise KeyError(f"Colector '{name}' no registrado. Disponibles: {available}")
        return cls._collectors[name]()