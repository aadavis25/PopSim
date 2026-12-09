from src.const import FOOD_DIM
from src.entity import Entity


class FoodNode(Entity):
    def __init__(self, pos):
        super().__init__(pos, FOOD_DIM)
