from src.const import OBELYSK_DIM
from src.entity import Entity


class Obelysk(Entity):
    def __init__(self, pos, race):
        super().__init__(pos, OBELYSK_DIM)
        self._race = race

    def get_race(self):
        return self._race
