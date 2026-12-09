# entity
from typing import List, Optional


class Entity:
    def __init__(self, pos, dim: Optional[List[int]] = None):
        if dim is None:
            dim = [1, 1]
        self._pos = pos
        self._nearby = set()
        self._dim = dim
        self._key = None

    def __hash__(self):
        # World assigns a per-world key on registration, so set iteration order repeats
        # for the same seed. Unregistered entities fall back to identity.
        return id(self) if self._key is None else self._key

    def interact(self):
        pass

    def tick(self):
        pass

    def get_pos(self):
        return self._pos

    def set_pos(self, pos: List[int]):
        self._pos = pos

    def get_dim(self):
        return self._dim
