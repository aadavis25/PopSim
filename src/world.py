# world
import math
import random
from collections import deque
from typing import Iterator

from src.const import FOOD_NODES, HUMAN_DIM, OBELYSK_DIM, PERSONALITIES, RACES
from src.entity import Entity
from src.food_node import FoodNode
from src.human import Human
from src.obelysk import Obelysk
from src.race import Race
from src.world_square import WorldSquare


def get_x(pos):
    return pos[0]


def get_y(pos):
    return pos[1]


class World:
    def __init__(self, width, height, people, rng: random.Random | None = None):
        self.rng = rng if rng is not None else random.Random()
        self._world_dim = [width, height]
        self._world = [
            [WorldSquare([x, y]) for x in range(self._world_dim[0])]
            for y in range(self._world_dim[1])
        ]
        self._time = 0
        self._random_entity_choices = None
        self._is_ticking = False
        self._entities_to_add = set()
        self._entities = set()
        self._entity_order = {}
        self._ordered_entity_cache = None
        self._nodes_within_offsets = {}
        self._races = [Race(name, color) for name, color in RACES]

        for i in range(people):
            human = Human(
                self,
                self.random_pos(HUMAN_DIM),
                self.rng.choice(PERSONALITIES),
                self.rng.choice(self._races),
            )
            self.get_at(human.get_pos()).append(human)
            self._entity_order[human] = len(self._entity_order)
            self._entities.add(human)
        for i in range(FOOD_NODES):
            food_node = FoodNode(self.random_pos())
            self.put_entity(food_node)
        for race in self._races:
            obelisk = Obelysk(self.random_pos(OBELYSK_DIM), race)
            race.set_obelysk(obelisk)
            self.put_entity(obelisk)

    def random_pos(self, dim=None):
        if dim is None:
            dim = [1, 1]
        return [
            self.rng.randint(0, self._world_dim[0] - dim[0]),
            self.rng.randint(0, self._world_dim[1] - dim[1]),
        ]

    def valid_pos(self, x, y):
        return 0 <= x < self._world_dim[0] and 0 <= y < self._world_dim[1]

    def get_adjacent_nodes(self, pos):
        x, y = get_x(pos), get_y(pos)
        for neighbor_x in range(max(0, x - 1), min(self._world_dim[0] - 1, x + 1) + 1):
            for neighbor_y in range(
                max(0, y - 1), min(self._world_dim[1] - 1, y + 1) + 1
            ):
                if neighbor_x != x or neighbor_y != y:
                    yield self._world[neighbor_y][neighbor_x]

    def find_first_neighbor(self, start_node, func, args):
        visited = {start_node}
        queue = deque([start_node])
        while queue:
            node = queue.popleft()
            for neighbor in self.get_adjacent_nodes(node.get_pos()):
                if neighbor in visited:
                    continue
                if func(neighbor, args):
                    return neighbor
                visited.add(neighbor)
                queue.append(neighbor)
        return None

    def do_tick(self, e):
        pos = e.get_pos()
        old = (get_x(pos), get_y(pos))
        e.tick()
        self.update(old, e)

    def update(self, old, thing):
        old_x, old_y = get_x(old), get_y(old)
        width, height = thing.get_dim()
        for x in range(old_x, old_x + width):
            for y in range(old_y, old_y + height):
                square = self.get_at([x, y])
                if thing in square.get_entities():
                    square.remove(thing)
        new = thing.get_pos()
        new_x, new_y = get_x(new), get_y(new)
        for x in range(new_x, new_x + width):
            for y in range(new_y, new_y + height):
                self.get_at([x, y]).append(thing)

    def tick(self):
        self._time += 1
        self._is_ticking = True
        try:
            for entity in self.ordered_entities(self._entities):
                self.do_tick(entity)
        finally:
            self._is_ticking = False
            additions = self.ordered_entities(self._entities_to_add)
            self._entities_to_add.clear()
            for entity in additions:
                self.put_entity(entity)

    def put_entity(self, entity: Entity):
        self._entity_order.setdefault(entity, len(self._entity_order))
        if self._is_ticking:
            self._entities_to_add.add(entity)
            return
        if entity not in self._entities:
            self._entities.add(entity)
            self._random_entity_choices = None
            self._ordered_entity_cache = None
        pos = entity.get_pos()
        if not self.nothing_here(entity, entity.get_dim()):
            pos = self.find_first_neighbor(
                self.get_at(pos), self.nothing_here, entity.get_dim()
            ).get_pos()
            entity.set_pos([get_x(pos), get_y(pos)])
        width, height = entity.get_dim()
        for x in range(get_x(pos), get_x(pos) + width):
            for y in range(get_y(pos), get_y(pos) + height):
                self.get_at([x, y]).append(entity)
        self._entities.add(entity)

    def nothing_here(self, entity, dim):
        pos = entity.get_pos()
        width, height = dim
        x, y = get_x(pos), get_y(pos)
        if not self.valid_pos(x, y) or not self.valid_pos(
            x + width - 1, y + height - 1
        ):
            return False
        for cell_x in range(x, x + width):
            for cell_y in range(y, y + height):
                for e in self.get_at([cell_x, cell_y]).get_entities():
                    if not isinstance(e, Human):
                        return False
        return True

    def get_entities(self):
        return self._entities

    def get_dim(self):
        return self._world_dim

    def get_time(self):
        return self._time

    def get_at(self, pos) -> WorldSquare:
        return self._world[get_y(pos)][get_x(pos)]

    def ordered_entities(self, entities):
        if entities is self._entities:
            if self._ordered_entity_cache is None or len(
                self._ordered_entity_cache
            ) != len(entities):
                for entity in entities:
                    self._entity_order.setdefault(entity, len(self._entity_order))
                self._ordered_entity_cache = tuple(
                    sorted(entities, key=self._entity_order.__getitem__)
                )
            return self._ordered_entity_cache
        for entity in entities:
            self._entity_order.setdefault(entity, len(self._entity_order))
        return sorted(entities, key=self._entity_order.__getitem__)

    def get_random_entity(self, exclude=None):
        choices = getattr(self, "_random_entity_choices", None)
        if choices is None or len(choices) != len(self._entities):
            choices = tuple(self.ordered_entities(self._entities))
        if exclude is None:
            return self.rng.choice(choices)
        if len(choices) == 1 and choices[0] is exclude:
            return None
        entity = self.rng.choice(choices)
        while entity is exclude:
            entity = self.rng.choice(choices)
        return entity

    def get_nodes_within(self, pos, dist) -> Iterator[WorldSquare]:
        offsets = self._nodes_within_offsets.get(dist)
        if offsets is None:
            max_distance_squared = dist * dist
            min_offset = math.ceil(-dist)
            max_offset = math.floor(dist)
            offsets = []
            for offset_x in range(min_offset, max_offset + 1):
                for offset_y in range(min_offset, max_offset + 1):
                    distance_squared = offset_x * offset_x + offset_y * offset_y
                    if distance_squared <= max_distance_squared:
                        offsets.append((offset_x, offset_y))
            offsets = tuple(offsets)
            self._nodes_within_offsets[dist] = offsets

        x, y = get_x(pos), get_y(pos)
        width, height = self._world_dim
        for offset_x, offset_y in offsets:
            node_x = x + offset_x
            node_y = y + offset_y
            if 0 <= node_x < width and 0 <= node_y < height:
                yield self._world[node_y][node_x]
