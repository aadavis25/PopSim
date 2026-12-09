# world
import math
import random
from collections import deque
from typing import Iterator

from src.const import (
    FOOD_NODES,
    WOOD_NODES,
    food_dim,
    house_gap,
    human_dim,
    obelysk_dim,
    obelysk_margin,
    personalities,
    races,
)
from src.entity import Entity
from src.food_node import FoodNode
from src.human import Human
from src.obelysk import Obelysk
from src.race import Race
from src.wood_node import WoodNode
from src.world_square import WorldSquare


def get_x(pos):
    return pos[0]


def get_y(pos):
    return pos[1]


class World:
    def __init__(self, width, height, people, rng: random.Random | None = None):

        self._world_dim = [width, height]
        self._rng = rng if rng is not None else random.Random()
        # Sparse grid: (x, y) -> WorldSquare, stored only while the square holds an entity.
        self._squares = {}
        self._time = 0
        self._is_ticking = False
        self._entities_to_add = set()
        self._entities = set()
        self._next_key = 0
        self._nodes_within_offsets = {}
        self._races = [Race(name, color) for name, color in races]

        for i in range(people):
            human = Human(
                self,
                self.random_pos(human_dim),
                self._rng.choice(personalities),
                self._rng.choice(self._races),
                self._rng,
            )
            self._register(human)
            self.get_at(human.get_pos()).append(human)
            self._entities.add(human)
        for race, pos in zip(self._races, self.corner_positions(obelysk_dim)):
            obelisk = Obelysk(pos, race)
            race.set_obelysk(obelisk)
            self.put_entity(obelisk)
        for i in range(FOOD_NODES):
            food_node = FoodNode(self.random_pos())
            self.put_entity(food_node)
        for i in range(WOOD_NODES):
            self.put_entity(WoodNode(self.random_pos(food_dim)))

    def random_pos(self, dim=None):
        if dim is None:
            dim = [1, 1]
        return [
            self._rng.randint(0, self._world_dim[0] - dim[0]),
            self._rng.randint(0, self._world_dim[1] - dim[1]),
        ]

    def corner_positions(self, dim):
        # One position per corner, `obelysk_margin` from the nearest edges, clamped
        # so the footprint stays inside worlds smaller than the margin allows.
        xs, ys = (
            (min(obelysk_margin, room), max(0, room - obelysk_margin))
            for room in (self._world_dim[0] - dim[0], self._world_dim[1] - dim[1])
        )
        return [[x, y] for x in xs for y in ys]

    def is_blocked(self, pos, mover, target=None):
        # Humans never block. The mover's own obelysk is open because houses and rest
        # happen on it, and the mover may enter its target's footprint.
        if not self.valid_pos(get_x(pos), get_y(pos)):
            return True
        return any(
            not isinstance(e, Human)
            and e is not target
            and e is not mover.get_obelysk()
            for e in self._square_at(pos).get_entities()
        )

    def valid_pos(self, x, y):
        return 0 <= x < self._world_dim[0] and 0 <= y < self._world_dim[1]

    def get_adjacent_nodes(self, pos):
        x, y = get_x(pos), get_y(pos)
        for neighbor_x in range(max(0, x - 1), min(self._world_dim[0] - 1, x + 1) + 1):
            for neighbor_y in range(
                max(0, y - 1), min(self._world_dim[1] - 1, y + 1) + 1
            ):
                if neighbor_x != x or neighbor_y != y:
                    yield self._square_at([neighbor_x, neighbor_y])

    def find_first_neighbor(self, start_node, func, args):
        # Visited is keyed by position: empty squares are not stored, so object identity
        # cannot mark them as seen.
        start = tuple(start_node.get_pos())
        visited = {start}
        queue = deque([start_node])
        while queue:
            node = queue.popleft()
            for neighbor in self.get_adjacent_nodes(node.get_pos()):
                key = tuple(neighbor.get_pos())
                if key in visited:
                    continue
                if func(neighbor, args):
                    return neighbor
                visited.add(key)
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
                self._discard((x, y), thing)
        new = thing.get_pos()
        new_x, new_y = get_x(new), get_y(new)
        for x in range(new_x, new_x + width):
            for y in range(new_y, new_y + height):
                self.get_at([x, y]).append(thing)

    def _discard(self, key, thing):
        square = self._squares.get(key)
        if square is None or thing not in square.get_entities():
            return
        square.remove(thing)
        if not square.get_entities():
            del self._squares[key]

    def tick(self):
        self._time += 1
        # Queue additions so placement happens only between tick iterations.
        self._is_ticking = True
        try:
            for entity in self._entities:
                self.do_tick(entity)
        finally:
            self._is_ticking = False
            additions = tuple(self._entities_to_add)
            self._entities_to_add.clear()
            for entity in additions:
                self.put_entity(entity)

    def _register(self, entity: Entity):
        if entity._key is None:
            entity._key = self._next_key
            self._next_key += 1

    def put_entity(self, entity: Entity):
        self._register(entity)
        if self._is_ticking:
            self._entities_to_add.add(entity)
            return
        if entity not in self._entities:
            self._entities.add(entity)

        pos = entity.get_pos()
        if not self.nothing_here(entity, entity.get_dim()):
            found = self.find_first_neighbor(
                self.get_at(pos), self.nothing_here, entity.get_dim()
            )
            if found is None:
                raise ValueError(
                    f"no free location for {type(entity).__name__} in a "
                    f"{self._world_dim[0]}x{self._world_dim[1]} world"
                )
            pos = found.get_pos()
            entity.set_pos([get_x(pos), get_y(pos)])
        width, height = entity.get_dim()
        for x in range(get_x(pos), get_x(pos) + width):
            for y in range(get_y(pos), get_y(pos) + height):
                self.get_at([x, y]).append(entity)
        self._entities.add(entity)

    def place_house(self, house, obelysk):
        # Houses sit on a grid anchored at the obelysk's origin, with `house_gap` cells
        # between slots so humans can walk between houses and reach the obelysk. A slot
        # also needs that clearance from everything else, the obelysk included. Take the
        # free slot closest to the obelysk.
        ox, oy = obelysk.get_pos()
        ow, oh = obelysk.get_dim()
        hw, hh = house.get_dim()
        pitch_x, pitch_y = hw + house_gap, hh + house_gap
        slots = (
            [ox + i * pitch_x, oy + j * pitch_y]
            for i in range(
                -(ox // pitch_x) - 1, (self._world_dim[0] - ox) // pitch_x + 2
            )
            for j in range(
                -(oy // pitch_y) - 1, (self._world_dim[1] - oy) // pitch_y + 2
            )
        )

        def distance(slot):
            gap_x = max(ox - (slot[0] + hw - 1), 0, slot[0] - (ox + ow - 1))
            gap_y = max(oy - (slot[1] + hh - 1), 0, slot[1] - (oy + oh - 1))
            return (max(gap_x, gap_y), gap_x + gap_y, slot)

        free = [slot for slot in slots if self._is_free(slot, [hw, hh], house_gap)]
        if not free:
            raise ValueError(
                f"no free house slot near the obelysk in a {self._world_dim} world"
            )
        house.set_pos(min(free, key=distance))
        self.put_entity(house)

    def nothing_here(self, entity, dim):
        return self._is_free(entity.get_pos(), dim)

    def _is_free(self, pos, dim, margin=0):
        # The footprint must lie inside the world; the margin around it only has to be
        # clear of entities, and may extend past the edge.
        width, height = dim
        x, y = get_x(pos), get_y(pos)
        if not self.valid_pos(x, y) or not self.valid_pos(
            x + width - 1, y + height - 1
        ):
            return False
        left, top = x - margin, y - margin
        right, bottom = x + width + margin, y + height + margin
        for cell_x in range(max(left, 0), min(right, self._world_dim[0])):
            for cell_y in range(max(top, 0), min(bottom, self._world_dim[1])):
                for e in self._square_at([cell_x, cell_y]).get_entities():
                    if not isinstance(e, Human):
                        return False
        # Entities queued mid-tick are not on the grid yet but will claim their cells.
        return not any(
            left < other_x + other_w
            and other_x < right
            and top < other_y + other_h
            and other_y < bottom
            for (other_x, other_y), (other_w, other_h) in (
                (e.get_pos(), e.get_dim()) for e in self._entities_to_add
            )
        )

    def get_entities(self):
        return self._entities

    def get_dim(self):
        return self._world_dim

    def get_time(self):
        return self._time

    def get_at(self, pos) -> WorldSquare:
        # Returns the stored square, creating it for writes.
        x, y = get_x(pos), get_y(pos)
        if not self.valid_pos(x, y):
            raise IndexError(f"position {(x, y)} is outside the world")
        square = self._squares.get((x, y))
        if square is None:
            square = self._squares[(x, y)] = WorldSquare([x, y])
        return square

    def _square_at(self, pos) -> WorldSquare:
        # Read-only: an empty square is returned unstored, so reads do not grow the grid.
        x, y = get_x(pos), get_y(pos)
        square = self._squares.get((x, y))
        return square if square is not None else WorldSquare([x, y])

    def get_nodes_within(self, pos, dist) -> Iterator[WorldSquare]:
        # Yields only squares that hold entities.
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
        squares = self._squares
        for offset_x, offset_y in offsets:
            square = squares.get((x + offset_x, y + offset_y))
            if square is not None:
                yield square
