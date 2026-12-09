from types import SimpleNamespace

import pytest

from src.const import (
    devotion_drain,
    devotion_refill,
    friend_points,
    marry_points,
    max_devotion,
    max_energy,
    marry_gender,
)
from src.entity import Entity
from src.food_node import FoodNode
from src.human import Human, HumanTarget
from src.memory import Memory
from src.obelysk import Obelysk
from src.race import Race


class FakeWorld:
    def get_time(self):
        return 100_000

    def get_dim(self):
        return [100, 100]

    def is_blocked(self, pos, mover, target=None):
        return False


class LowBoundRng:
    def randint(self, lower, upper):
        return lower


def test_human_wanders_instead_of_targeting_an_unseen_friend():
    human = Human(FakeWorld(), [20, 20], "A", race_with_obelysk(pos=(0, 0)))
    friend = Entity([30, 30])
    human._friends = {friend}
    human._memories = {friend: Memory(friend, 0)}
    human._rng = LowBoundRng()
    human._movement_ticks = human._ticks_per_move - 1

    human.do_something()

    assert human.get_pos() == [19, 19]
    assert human.get_target().entity is None


def test_human_targets_visible_known_person_before_wandering():
    human = Human(FakeWorld(), [20, 20], "A", race_with_obelysk(pos=(0, 0)))
    other = Human(FakeWorld(), [30, 20], "b", race_with_obelysk())
    human._know.add(other)
    human._can_see = {other}

    human.do_something()

    assert human.get_target().entity is other


def race_with_obelysk(pos=(50, 50)):
    race = Race("Blue", (0, 0, 255))
    race.set_obelysk(Obelysk(list(pos), race))
    return race


def make_moving_human(monkeypatch):
    human = Human(None, [0, 0], "A", race_with_obelysk())
    human._world = FakeWorld()
    human._target = HumanTarget(Entity([10, 0]), 0)
    monkeypatch.setattr(human, "look_around", lambda: None)
    monkeypatch.setattr(human, "interact", lambda: None)
    return human


def test_human_moves_once_per_configured_cadence(monkeypatch):
    human = make_moving_human(monkeypatch)
    cadence = human._ticks_per_move

    for _ in range(cadence - 1):
        human.tick()
    assert human.get_pos() == [0, 0]

    human.tick()
    assert human.get_pos() == [1, 0]

    for _ in range(cadence - 1):
        human.tick()
    assert human.get_pos() == [1, 0]

    human.tick()
    assert human.get_pos() == [2, 0]


def test_faster_human_moves_once_each_tick(monkeypatch):
    human = make_moving_human(monkeypatch)
    human._ticks_per_move = 1

    human.tick()
    assert human.get_pos() == [1, 0]

    human.tick()
    assert human.get_pos() == [2, 0]


def test_movement_does_not_drain_energy(monkeypatch):
    human = make_moving_human(monkeypatch)
    human._energy = 7

    human.tick()

    assert human.get_energy() == 7


def test_talking_spends_energy_per_active_tick():
    human = Human(FakeWorld(), [0, 0], "A", race_with_obelysk())
    partner = SimpleNamespace(talking_to=[human, 2])
    human._nearby = {Entity([0, 0])}
    human.talking_to = [partner, 2]
    human._energy = 5

    human.interact()

    assert human.get_energy() == 4
    assert human.talking_to[1] == 1


def test_exhausted_human_returns_to_home(monkeypatch):
    human = make_moving_human(monkeypatch)
    home = Entity([10, 0])
    human._house = home
    human._energy = 0
    human._target = HumanTarget(None, 0)
    monkeypatch.setattr(human, "am_at_house", lambda: False)

    human.do_something()

    assert human.get_target().entity is home


def test_exhausted_human_without_home_returns_to_own_obelisk(monkeypatch):
    human = make_moving_human(monkeypatch)
    obelisk = Obelysk([10, 0], human.get_race())
    human.get_race().set_obelysk(obelisk)
    human._house = None
    human._energy = 0
    human._target = HumanTarget(None, 0)

    human.do_something()

    assert human.get_target().entity is obelisk


def test_talking_exhaustion_ends_conversation_and_returns_to_obelisk(monkeypatch):
    race = Race("Blue", (0, 0, 255))
    obelisk = Obelysk([10, 0], race)
    race.set_obelysk(obelisk)
    human = Human(FakeWorld(), [0, 0], "A", race)
    partner = SimpleNamespace(talking_to=[human, 1])
    human._nearby = {Entity([0, 0])}
    human.talking_to = [partner, 1]
    human._energy = 1
    monkeypatch.setattr(human, "look_around", lambda: None)

    human.tick()

    assert human.get_energy() == 0
    assert human.talking_to == [None, 0]
    assert partner.talking_to == [None, 0]
    assert human.get_target().entity is obelisk


def test_exhausted_human_at_home_restores_energy(monkeypatch):
    human = make_moving_human(monkeypatch)
    human._house = Entity([0, 0])
    human._energy = 0
    monkeypatch.setattr(human, "am_at_house", lambda: True)

    human.do_something()

    assert human.get_energy() == 5
    assert human.get_napping()


def test_home_rest_recovers_and_wakes_at_max_energy(monkeypatch):
    human = make_moving_human(monkeypatch)
    human._house = Entity([0, 0])
    human._energy = 0
    human._target = HumanTarget(None, 0)
    monkeypatch.setattr(human, "am_at_house", lambda: True)

    for _ in range(max_energy // 5):
        human.tick()

    assert human.get_energy() == max_energy
    assert not human.get_napping()


@pytest.mark.parametrize("busy_state", ["napping", "talking"])
def test_interact_does_not_start_conversation_with_busy_human(busy_state):
    race = Race("Blue", (0, 0, 255))
    human = Human(FakeWorld(), [0, 0], "A", race)
    target = Human(FakeWorld(), [1, 0], "A", race)
    old_target = HumanTarget(Entity([8, 8]), 12)
    target.set_target(old_target)
    if busy_state == "napping":
        target._napping = True
    else:
        target.talking_to = [SimpleNamespace(), 5]

    human._nearby = {target}
    human.set_target(HumanTarget(target, 0))

    human.interact()

    assert human.talking_to == [None, 0]
    assert target.get_target() is old_target
    assert target.get_napping() is (busy_state == "napping")
    if busy_state == "talking":
        assert target.talking_to[0] is not None
    else:
        assert target.talking_to == [None, 0]


class HouseWorld(FakeWorld):
    def __init__(self):
        self.placed = []

    def place_house(self, house, obelysk):
        self.placed.append(house)


def test_conversation_adds_points_and_friends_at_friend_threshold():
    human = Human(FakeWorld(), [0, 0], "A", race_with_obelysk())
    other = Human(FakeWorld(), [1, 0], "b", Race("Red", (255, 0, 0)))
    human._relationship[other] = friend_points - 1
    other._relationship[human] = friend_points - 1

    human.stop_and_talk(other)

    assert other in human._friends
    assert human in other._friends
    assert human._relationship[other] == friend_points
    assert other._relationship[human] == friend_points
    assert human.remember(other) is not None
    assert other.remember(human) is not None


def test_conversation_resumes_each_humans_previous_target():
    world = FakeWorld()
    human = Human(world, [0, 0], "A", race_with_obelysk())
    other = Human(world, [1, 0], "b", race_with_obelysk())
    human_target = HumanTarget(Entity([10, 0]), 12)
    other_target = HumanTarget(Entity([20, 0]), 7)
    human.set_target(human_target)
    other.set_target(other_target)
    human._nearby = {other}

    human.stop_and_talk(other)
    human.talking_to[1] = 0
    human.interact()

    assert human.talking_to == [None, 0]
    assert human.get_target() is human_target
    assert other.get_target() is other_target


def test_eligible_pair_marries_at_marry_threshold():
    world = HouseWorld()
    race = race_with_obelysk()
    human = Human(world, [0, 0], "A", race)
    other = Human(world, [1, 0], "A", race)
    human._gender = marry_gender
    other._gender = "F" if marry_gender == "M" else "M"
    human._relationship[other] = marry_points - 1
    other._relationship[human] = marry_points - 1

    human.stop_and_talk(other)

    assert human._spouse is other
    assert other._spouse is human
    assert len(world.placed) == 1


def test_points_below_marry_threshold_do_not_marry():
    world = HouseWorld()
    race = race_with_obelysk()
    human = Human(world, [0, 0], "A", race)
    other = Human(world, [1, 0], "A", race)
    human._gender = marry_gender
    other._gender = "F" if marry_gender == "M" else "M"
    human._relationship[other] = marry_points - 2
    other._relationship[human] = marry_points - 2

    human.stop_and_talk(other)

    assert human._spouse is None
    assert world.placed == []


def test_ineligible_pair_does_not_marry_even_past_threshold():
    world = HouseWorld()
    race = race_with_obelysk()
    human = Human(world, [0, 0], "A", race)
    other = Human(world, [1, 0], "B", race)
    human._gender = marry_gender
    other._gender = "F" if marry_gender == "M" else "M"
    human._relationship[other] = marry_points - 1
    other._relationship[human] = marry_points - 1

    human.stop_and_talk(other)

    assert human._spouse is None
    assert other in human._friends


def test_married_human_is_not_married_again():
    world = HouseWorld()
    race = race_with_obelysk()
    human = Human(world, [0, 0], "A", race)
    other = Human(world, [1, 0], "A", race)
    other_spouse = Human(world, [2, 0], "B", race)
    human._gender = marry_gender
    other._gender = "F" if marry_gender == "M" else "M"
    other._spouse = other_spouse
    human._relationship[other] = marry_points - 1
    other._relationship[human] = marry_points - 1

    human.stop_and_talk(other)

    assert human._spouse is None
    assert other._spouse is other_spouse


def test_get_married_does_not_replace_an_existing_spouse():
    race = Race("Blue", (0, 0, 255))
    human = Human(FakeWorld(), [0, 0], "A", race)
    other = Human(FakeWorld(), [1, 0], "A", race)
    other_spouse = Human(FakeWorld(), [2, 0], "B", race)
    other._spouse = other_spouse

    human.get_married(other)

    assert human._spouse is None
    assert other._spouse is other_spouse


def test_nap_clamps_energy_and_wakes_when_recovery_overshoots():
    human = Human(FakeWorld(), [0, 0], "A", race_with_obelysk())
    human._energy = max_energy - 3
    human._napping = True

    human.nap()

    assert human.get_energy() == max_energy
    assert not human.get_napping()


def test_look_around_excludes_self_from_visible_and_nearby():
    human = Human(None, [0, 0], "A", race_with_obelysk())
    other = Entity([1, 0])
    square = SimpleNamespace(get_entities=lambda: {human, other})
    human._world = SimpleNamespace(get_nodes_within=lambda *_: [square])

    human.look_around()

    assert human not in human._can_see
    assert human not in human._nearby
    assert other in human._can_see
    assert other in human._nearby


def test_add_memory_updates_existing_memory_without_duplicates():
    time = [10]
    human = Human(
        SimpleNamespace(get_time=lambda: time[0]),
        [0, 0],
        "A",
        Race("Blue", (0, 0, 255)),
    )
    entity = Entity([1, 1])

    human.add_memory(entity)
    memory = human.remember(entity)
    time[0] = 20
    human.add_memory(entity)

    assert human.remember(entity) is memory
    assert memory.get_time() == 20
    assert human.remember(Entity([1, 1])) is None


def test_human_target_exposes_named_fields():
    human = Human(FakeWorld(), [0, 0], "A", race_with_obelysk())
    entity = Entity([1, 1])

    human.set_target(HumanTarget(entity, 7))

    assert isinstance(human.get_target(), tuple)
    assert human.get_target().entity is entity
    assert human.get_target().age == 7


def test_stop_talking_is_safe_after_partner_has_been_cleared():
    human = Human(FakeWorld(), [0, 0], "A", race_with_obelysk())
    partner = SimpleNamespace(talking_to=[human, 2])
    human.talking_to = [partner, 2]

    human.stop_talking()
    human.stop_talking()

    assert human.talking_to == [None, 0]
    assert partner.talking_to == [None, 0]


def test_tick_rescans_vision_only_after_the_human_moves(monkeypatch):
    human = Human(None, [0, 0], "A", race_with_obelysk())
    scans = []
    human._world = SimpleNamespace(
        get_nodes_within=lambda pos, dist: scans.append(tuple(pos)) or []
    )
    monkeypatch.setattr(human, "interact", lambda: None)
    monkeypatch.setattr(human, "do_something", lambda: None)

    human.tick()
    human.tick()
    assert len(scans) == 2

    human.set_pos([1, 0])
    human.tick()
    assert len(scans) == 4


def test_arriving_at_target_releases_it(monkeypatch):
    human = make_moving_human(monkeypatch)
    human._target = HumanTarget(Entity([1, 0]), 0)
    human._movement_ticks = human._ticks_per_move - 1

    human.do_something()

    assert human.get_pos() == [1, 0]
    assert human.get_target().entity is None


def test_touching_obelysk_recovers_energy_like_napping():
    human = Human(FakeWorld(), [3, 3], "A", race_with_obelysk(pos=(0, 0)))
    human._energy = 1000

    human.do_something()

    assert human.get_energy() == 1005
    assert human.get_pos() == [3, 3]


@pytest.mark.parametrize(("x", "energy_after"), [(12, 1000), (20, 999)])
def test_talking_costs_energy_only_outside_obelysk_range(x, energy_after):
    human = Human(FakeWorld(), [x, 0], "A", race_with_obelysk(pos=(0, 0)))
    human._energy = 1000
    human._nearby = {Entity([0, 0])}
    human.talking_to = [Entity([0, 0]), 3]

    human.interact()

    assert human.get_energy() == energy_after


def test_devotion_refills_near_obelysk_and_drains_away():
    race = race_with_obelysk(pos=(0, 0))
    near = Human(FakeWorld(), [12, 0], "A", race)
    far = Human(FakeWorld(), [30, 0], "A", race)
    near._devotion = 0
    far._devotion = max_devotion

    near._update_devotion()
    far._update_devotion()

    assert near.get_devotion() == devotion_refill
    assert far.get_devotion() == max_devotion - devotion_drain


def test_human_without_target_wanders_within_world_bounds():
    human = Human(FakeWorld(), [0, 99], "A", race_with_obelysk(pos=(50, 50)))
    human._rng = LowBoundRng()
    human._movement_ticks = human._ticks_per_move - 1

    human.do_something()

    assert human.get_pos() == [0, 98]
    assert human.get_target().entity is None


def test_hungry_human_targets_and_moves_toward_visible_food():
    human = Human(FakeWorld(), [0, 0], "A", race_with_obelysk(pos=(50, 50)))
    food = FoodNode([10, 0])
    human._food = 50
    human._can_see = {food}
    human._movement_ticks = human._ticks_per_move - 1

    human.do_something()

    assert human.get_pos() == [1, 0]
    assert human.get_target().entity is food


def test_human_with_food_above_hunger_threshold_does_not_target_food():
    human = Human(FakeWorld(), [0, 0], "A", race_with_obelysk(pos=(50, 50)))
    human._food = 51
    human._can_see = {FoodNode([10, 0])}

    human.do_something()

    assert human.get_target().entity is None


def test_interacting_with_food_node_refills_food_and_clears_target():
    human = Human(FakeWorld(), [0, 0], "A", race_with_obelysk(pos=(50, 50)))
    food = FoodNode([1, 0])
    human._food = 50
    human._nearby = {food}
    human.set_target(HumanTarget(food, 0))

    human.interact()

    assert human._food == 1000
    assert human.get_target().entity is None
