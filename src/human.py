import math
import random
from typing import List, NamedTuple, Optional, Self

from src.const import (
    devotion_drain,
    devotion_refill,
    genders,
    human_dim,
    interaction_delay,
    interact_dist,
    friend_points,
    marry_points,
    points_per_conversation,
    marry_gender,
    max_devotion,
    max_energy,
    near_obelysk_dist,
    see_dist,
    talking_to_max,
    MAX_TARGET_TICKS,
)
from src.entity import Entity
from src.food_node import FoodNode
from src.house import House
from src.memory import Memory
from src.obelysk import Obelysk
from src.race import Race


class HumanTarget(NamedTuple):
    entity: Optional[Entity]
    age: int


class Human(Entity):
    def __init__(self, world, pos: List[int], personality: str, race: Race, rng=random):
        super().__init__(pos, human_dim)
        self._world = world
        self._rng = rng
        self._gender = self._rng.choice(genders)
        self._personality = personality
        self._friends = set()
        self._know = set()
        self._can_see = set()
        self._spouse = None
        self._race = race
        self._energy = 3600
        self._devotion = max_devotion
        self._relationship = {}
        self._napping = False
        self._house = None
        self.clear_target()
        self._memories = {}
        self.talking_to = [None, 0]
        self.max_interactions_per_tick = 1
        self._ticks_per_move = 5
        self._movement_ticks = 0
        self._looked_from = None
        self._food = 1000

    def tick(self):
        if self.get_pos() != self._looked_from:
            self.look_around()
        self.interact()
        self.do_something()
        self._update_devotion()

    def interact(self):
        if self._energy <= 0:
            if self.talking_to[0]:
                self.stop_talking()
            return
        nearby = list(self._nearby)
        for i in range(0, min(self.max_interactions_per_tick, len(nearby))):
            if self._napping:
                return
            if self.talking_to[0]:
                if self.talking_to[1]:
                    self.talking_to[1] -= 1
                    if not self.near_obelysk():
                        self._energy -= 1
                    return
                else:
                    other = self.talking_to[0]
                    self.stop_talking()
                    self.add_memory(other)
                    self.add_known(other)

            if self._target.entity in self._nearby:
                other = self._target.entity
                self.clear_target()
            else:
                other = self._rng.choice(list(self._nearby))
            if (
                isinstance(other, Human)
                and other is not self
                and not other.get_napping()
                and not other.talking_to[0]
                and self.want_to_talk(other)
            ):
                self.stop_and_talk(other)

            if isinstance(other, House):
                if self._energy <= 0 and self._house and self.am_at_house():
                    self.nap()
            if isinstance(other, FoodNode):
                self._food = 1000
                self.clear_target()

    def clear_target(self):
        self._target = HumanTarget(None, 0)

    def get_married(self, other: Self):
        if self._spouse or other._spouse:
            return
        other.set_spouse(self)
        self.set_spouse(other)
        self.build_house()

    def build_house(self):
        house = House(self.get_obelysk().get_pos(), self)
        self._world.place_house(house, self.get_obelysk())
        self._house = house
        if self._spouse:
            self._spouse._house = house

    def look_around(self):
        self._can_see.clear()
        self._nearby.clear()
        pos = self.get_pos()
        self._looked_from = list(pos)

        for see_node in self._world.get_nodes_within(pos, see_dist):
            self._can_see.update(see_node.get_entities())
        self._can_see.discard(self)
        for nearby_node in self._world.get_nodes_within(pos, interact_dist):
            self._nearby.update(nearby_node.get_entities())
        self._nearby.discard(self)

    def do_something(self):
        if self._energy < max_energy and self.obelysk_gap() == 0:
            self.nap()
            return
        if self._energy <= 0:
            if self.talking_to[0]:
                self.stop_talking()
            if self._house and self.am_at_house():
                self.nap()
                return
            self._target = HumanTarget(self._house or self.get_obelysk(), 0)
        elif self._napping and self._house and self.am_at_house():
            self.nap()
            return
        elif self.am_hungry():
            if not isinstance(self._target.entity, FoodNode):
                for node in self._can_see:
                    if isinstance(node, FoodNode):
                        self._target = HumanTarget(node, 0)
                        break
        if self.talking_to[0]:
            return
        if (
            self._target.entity
            and self._target.age >= MAX_TARGET_TICKS
            and not isinstance(self._target.entity, (Obelysk, House))
        ):
            self.clear_target()
        if not self._target.entity:
            for e in self._can_see:
                if (
                    isinstance(e, Human)
                    and not e.get_napping()
                    and e is not self
                    and self.want_to_talk(e)
                    and not e.talking_to[0]
                ):
                    self._target = HumanTarget(e, 0)
                    self.summon(e)
                    break
        self._movement_ticks += 1
        if self._movement_ticks >= self._ticks_per_move:
            if self._target.entity:
                self.move_toward(self._target.entity)
            else:
                self.move_randomly()
            self._movement_ticks = 0
        if self._target.entity:
            if self.get_pos() == self._target.entity.get_pos():
                self.clear_target()
            else:
                self._target = HumanTarget(self._target.entity, self._target.age + 1)

    def summon(self, other: Self):
        other.set_target(HumanTarget(self, 0))

    def move_toward(self, other_entity: Entity):
        pos = other_entity.get_pos()
        delta_x = self._pos[0] - pos[0]
        delta_y = self._pos[1] - pos[1]
        ratio = abs(delta_x / delta_y) if delta_y != 0 else math.inf
        step_x = step_y = 0
        if abs(delta_x) > 0 and ratio > 0.5:
            step_x = -1 if delta_x > 0 else 1
        if abs(delta_y) > 0 and ratio < 2:
            step_y = -1 if delta_y > 0 else 1
        if step_x and step_y:
            options = [(step_x, step_y), (step_x, 0), (0, step_y)]
        elif step_x:
            options = [(step_x, 0), (step_x, 1), (step_x, -1), (0, 1), (0, -1)]
        else:
            options = [(0, step_y), (1, step_y), (-1, step_y), (1, 0), (-1, 0)]
        for dx, dy in options:
            if self._try_step(dx, dy):
                break
        self._food -= 1

    def move_randomly(self):
        width, height = self._world.get_dim()
        x, y = self._pos
        new_x = self._rng.randint(max(0, x - 1), min(width - 1, x + 1))
        new_y = self._rng.randint(max(0, y - 1), min(height - 1, y + 1))
        self._try_step(new_x - x, new_y - y)
        self._food -= 1

    def _try_step(self, dx, dy) -> bool:
        # Humans stack on each other but not on other entities. A human already inside
        # an obstacle (for example, spawned under one) may still step, or it would be
        # trapped.
        x, y = self._pos
        blocked = self._world.is_blocked
        target = self._target.entity
        if blocked([x + dx, y + dy], self, target) and not blocked(
            [x, y], self, target
        ):
            return False
        self._pos[0] += dx
        self._pos[1] += dy
        return True

    def nap(self):
        self.stop_talking()
        self.clear_target()
        self._napping = True
        self._energy = min(max_energy, self._energy + 5)
        if self._energy >= max_energy:
            self._napping = False

    def obelysk_gap(self) -> int:
        # Tiles between the human and its obelysk footprint; 0 means standing on it.
        obelysk = self.get_obelysk()
        ox, oy = obelysk.get_pos()
        width, height = obelysk.get_dim()
        x, y = self._pos
        dx = max(ox - x, 0, x - (ox + width - 1))
        dy = max(oy - y, 0, y - (oy + height - 1))
        return max(dx, dy)

    def near_obelysk(self) -> bool:
        return self.obelysk_gap() <= near_obelysk_dist

    def _update_devotion(self):
        if self.near_obelysk():
            self._devotion = min(max_devotion, self._devotion + devotion_refill)
        else:
            self._devotion = max(0, self._devotion - devotion_drain)

    def add_memory(self, o: Entity):
        memory = self._memories.get(o)
        if memory:
            memory.set_time(self._world.get_time())
            return
        self._memories[o] = Memory(o, self._world.get_time())

    def remember(self, o: Entity) -> Optional[Memory]:
        return self._memories.get(o)

    def can_be_spouse(self, other: Self) -> bool:
        return (
            (self._personality == other.get_personality())
            and (self._gender != other.get_gender())
            and (self.get_race() is other.get_race())
        )

    def _gain_relationship(self, other: Self):
        self.add_memory(other)
        other.add_memory(self)
        points = self._relationship.get(other, 0) + points_per_conversation
        self._relationship[other] = points
        other._relationship[self] = points
        if points >= friend_points:
            self.add_friend(other)
            other.add_friend(self)
        if (
            points >= marry_points
            and self.get_gender() == marry_gender
            and self.can_be_spouse(other)
        ):
            self.get_married(other)

    def add_friend(self, other: Self):
        if other not in self._friends:
            self._friends.add(other)

    def add_known(self, other: Self):
        if other not in self._know:
            self._know.add(other)
            other._know.add(self)

    def stop_and_talk(self, other: Self):
        self.talking_to = [other, talking_to_max]
        other.talking_to = [self, talking_to_max]
        self._gain_relationship(other)

    def stop_talking(self):
        if self.talking_to[0]:
            self.talking_to[0].talking_to = [None, 0]
            self.talking_to = [None, 0]

    def want_to_talk(self, other: Self) -> bool:
        memory = self.remember(other)
        return (
            not memory or self._world.get_time() - memory.get_time() > interaction_delay
        )

    def am_at_house(self) -> bool:
        if not self._house:
            return True
        elif self._house in self._world.get_at(self.get_pos()).get_entities():
            return True
        return False

    def am_hungry(self) -> bool:
        return self._food <= 50

    def set_spouse(self, other: Self):
        self._spouse = other

    def get_gender(self):
        return self._gender

    def get_personality(self):
        return self._personality

    def get_race(self):
        return self._race

    def get_target(self) -> HumanTarget:
        return self._target

    def set_target(self, target: HumanTarget):
        self._target = target

    def get_energy(self):
        return self._energy

    def get_devotion(self):
        return self._devotion

    def get_napping(self):
        return self._napping

    def get_obelysk(self):
        return self.get_race().get_obelysk()
