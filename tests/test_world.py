import random
from types import SimpleNamespace

from src.const import food_dim, house_gap, interact_dist, see_dist
from src.wood_node import WoodNode
from src import world as world_module
from src.entity import Entity
from src.house import House
from src.race import Race
from src.world import World


class MovingEntity(Entity):
    def __init__(self, pos, next_pos=None, dim=None):
        super().__init__(pos, dim)
        self.next_pos = next_pos
        self.tick_count = 0

    def tick(self):
        self.tick_count += 1
        if self.next_pos is not None:
            self.set_pos(self.next_pos)


def make_world(width=6, height=7):
    world = World.__new__(World)
    world._world_dim = [width, height]
    world._rng = random.Random(0)
    world._squares = {}
    world._entities = set()
    world._nodes_within_offsets = {}
    world._time = 0
    world._is_ticking = False
    world._entities_to_add = set()
    world._next_key = 0
    return world


def positions(nodes):
    return {tuple(node.get_pos()) for node in nodes}


def occupy_every_square(world):
    for x in range(world._world_dim[0]):
        for y in range(world._world_dim[1]):
            world.get_at([x, y]).append(MovingEntity([x, y]))


def test_coordinate_accessors_name_width_and_height_axes():
    assert world_module.get_x([3, 7]) == 3
    assert world_module.get_y([3, 7]) == 7


def test_constructor_builds_height_rows_and_width_columns_and_registers_population(
    monkeypatch,
):
    monkeypatch.setattr(world_module, "FOOD_NODES", 0)
    monkeypatch.setattr(world_module, "WOOD_NODES", 0)
    monkeypatch.setattr(World, "random_pos", lambda self, dim=None: [2, 3])
    added_entities = []
    monkeypatch.setattr(
        World, "put_entity", lambda self, entity: added_entities.append(entity)
    )
    monkeypatch.setattr(
        world_module,
        "races",
        [("Blue", (0, 0, 255)), ("Red", (255, 0, 0))],
    )

    world = World(12, 14, 2)

    assert all(0 <= x < 12 and 0 <= y < 14 for x, y in world._squares)
    assert world.get_dim() == [12, 14]
    assert world.get_time() == 0
    humans = {
        entity
        for entity in world.get_entities()
        if isinstance(entity, world_module.Human)
    }
    assert len(humans) == 2
    assert {tuple(human.get_pos()) for human in humans} == {(2, 3)}
    assert world.get_at([2, 3]).get_entities() == humans

    races = {
        entity.get_race()
        for entity in added_entities
        if isinstance(entity, world_module.Obelysk)
    }
    assert {race.get_name() for race in races} == {"Blue", "Red"}
    assert all(race.get_obelysk().get_race() is race for race in races)
    assert all(human.get_race() in races for human in humans)


def test_world_creates_race_objects_per_world(monkeypatch):
    monkeypatch.setattr(world_module, "FOOD_NODES", 0)
    monkeypatch.setattr(world_module, "WOOD_NODES", 0)
    monkeypatch.setattr(World, "random_pos", lambda self, dim=None: [2, 3])
    added_entities = []
    monkeypatch.setattr(
        World, "put_entity", lambda self, entity: added_entities.append(entity)
    )
    monkeypatch.setattr(world_module, "races", [("Blue", (0, 0, 255))])

    World(12, 14, 0)
    first_race = added_entities.pop().get_race()
    World(12, 14, 0)
    second_race = added_entities.pop().get_race()

    assert first_race is not second_race
    assert first_race.get_obelysk() is not second_race.get_obelysk()


def test_world_construction_does_not_create_path_map_cache(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(world_module, "FOOD_NODES", 0)
    monkeypatch.setattr(world_module, "WOOD_NODES", 0)
    monkeypatch.setattr(World, "random_pos", lambda self, dim=None: [2, 3])
    monkeypatch.setattr(World, "put_entity", lambda self, entity: None)

    World(12, 14, 0)

    assert not (tmp_path / "cfg").exists()


def test_random_pos_stays_inside_requested_entity_bounds():
    world = make_world(width=8, height=7)
    world._rng = random.Random(4)

    positions = [world.random_pos([2, 3]) for _ in range(100)]

    assert all(
        world.valid_pos(x, y) and world.valid_pos(x + 1, y + 2) for x, y in positions
    )


def test_random_pos_can_use_last_valid_origin():
    world = make_world(width=8, height=7)
    world._rng = SimpleNamespace(randint=lambda low, high: high)

    assert world.random_pos([4, 3]) == [4, 4]


def test_valid_pos_includes_grid_edges_but_rejects_outside_coordinates():
    world = make_world(width=6, height=7)

    assert world.valid_pos(0, 0)
    assert world.valid_pos(5, 6)
    assert not world.valid_pos(-1, 0)
    assert not world.valid_pos(0, -1)
    assert not world.valid_pos(6, 6)
    assert not world.valid_pos(5, 7)


def test_get_adjacent_nodes_returns_eight_neighbors_and_clips_at_edges():
    world = make_world()

    assert positions(world.get_adjacent_nodes([3, 3])) == {
        (2, 2),
        (2, 3),
        (2, 4),
        (3, 2),
        (3, 4),
        (4, 2),
        (4, 3),
        (4, 4),
    }
    assert positions(world.get_adjacent_nodes([0, 0])) == {(0, 1), (1, 0), (1, 1)}


def test_find_first_neighbor_searches_adjacent_grid_nodes():
    world = make_world(width=5, height=5)
    start = world.get_at([2, 2])

    found = world.find_first_neighbor(
        start,
        lambda node, target: node.get_pos() == target,
        [3, 2],
    )

    assert found.get_pos() == [3, 2]
    assert world.find_first_neighbor(start, lambda node, _: False, None) is None


def test_get_at_returns_one_square_per_position():
    world = make_world(width=6, height=7)

    assert world.get_at([4, 1]) is world.get_at([4, 1])
    assert world.get_at([4, 1]).get_pos() == [4, 1]


def test_get_nodes_within_uses_euclidean_distance_and_clips_to_grid():
    world = make_world(width=6, height=7)
    occupy_every_square(world)

    assert positions(world.get_nodes_within([3, 3], 1)) == {
        (3, 3),
        (2, 3),
        (4, 3),
        (3, 2),
        (3, 4),
    }
    assert positions(world.get_nodes_within([0, 0], 1)) == {(0, 0), (1, 0), (0, 1)}
    assert positions(world.get_nodes_within([5, 6], 0)) == {(5, 6)}


def test_get_nodes_within_radius_two_preserves_circle_gaps():
    world = make_world(width=7, height=7)
    occupy_every_square(world)

    assert positions(world.get_nodes_within([3, 3], 2)) == {
        (3, 3),
        (2, 3),
        (4, 3),
        (3, 2),
        (3, 4),
        (2, 2),
        (2, 4),
        (4, 2),
        (4, 4),
        (1, 3),
        (5, 3),
        (3, 1),
        (3, 5),
    }


def test_nothing_here_detects_occupied_cells_and_ignores_humans():
    world = make_world()
    blocker = MovingEntity([2, 2])
    world.get_at([2, 2]).append(blocker)

    assert not world.nothing_here(MovingEntity([2, 2]), [1, 1])

    world.get_at([2, 2]).remove(blocker)
    human = world_module.Human(world, [2, 2], "A", Race("Blue", (0, 0, 255)))
    world.get_at([2, 2]).append(human)
    assert world.nothing_here(MovingEntity([2, 2]), [1, 1])


def test_nothing_here_checks_cells_on_world_edges_and_rejects_out_of_bounds():
    world = make_world(width=6, height=7)
    blocker = MovingEntity([5, 6])
    world.get_at([5, 6]).append(blocker)

    empty_world = make_world(width=6, height=7)
    assert empty_world.nothing_here(MovingEntity([5, 6]), [1, 1])
    assert empty_world.nothing_here(MovingEntity([4, 5]), [2, 2])
    assert not empty_world.nothing_here(MovingEntity([6, 6]), [1, 1])

    world = make_world(width=6, height=7)
    blocker = MovingEntity([5, 6])
    world.get_at([5, 6]).append(blocker)
    assert not world.nothing_here(MovingEntity([5, 6]), [1, 1])
    assert not world.nothing_here(MovingEntity([4, 5]), [2, 2])


def test_put_entity_registers_all_occupied_cells_for_its_dimensions():
    world = make_world()
    entity = MovingEntity([1, 2], dim=[2, 3])

    world.put_entity(entity)

    expected = {(x, y) for x in (1, 2) for y in (2, 3, 4)}
    assert entity in world.get_entities()
    assert all(entity in world.get_at([x, y]).get_entities() for x, y in expected)
    assert (
        sum(entity in square.get_entities() for square in world._squares.values()) == 6
    )


def test_put_entity_moves_overlap_to_nearest_available_neighbor():
    world = make_world()
    blocker = MovingEntity([2, 2])
    world.get_at([2, 2]).append(blocker)
    world.get_entities().add(blocker)
    entity = MovingEntity([2, 2])

    world.put_entity(entity)

    x, y = entity.get_pos()
    assert max(abs(x - 2), abs(y - 2)) == 1
    assert entity in world.get_at([x, y]).get_entities()
    assert entity not in world.get_at([2, 2]).get_entities()
    assert entity in world.get_entities()


def test_do_tick_updates_entity_occupancy_after_movement():
    world = make_world()
    entity = MovingEntity([1, 1], next_pos=[2, 3])
    world.get_at([1, 1]).append(entity)

    world.do_tick(entity)

    assert entity.tick_count == 1
    assert (1, 1) not in world._squares
    assert entity not in world.get_at([1, 1]).get_entities()
    assert entity in world.get_at([2, 3]).get_entities()


def test_tick_advances_time_and_updates_every_entity():
    world = make_world()
    first = MovingEntity([0, 0], next_pos=[1, 0])
    second = MovingEntity([5, 6], next_pos=[4, 6])
    for entity in (first, second):
        world.get_entities().add(entity)
        world.get_at(entity.get_pos()).append(entity)

    world.tick()

    assert world.get_time() == 1
    assert first.tick_count == second.tick_count == 1
    assert first in world.get_at([1, 0]).get_entities()
    assert second in world.get_at([4, 6]).get_entities()


def test_world_dimension_accessor():
    world = make_world(width=6, height=7)

    assert world.get_dim() == [6, 7]


def test_human_look_around_classifies_visible_and_nearby_footprints():
    world = make_world(width=12, height=12)
    human_pos = [0, 0]
    human = world_module.Human(
        world,
        human_pos,
        "A",
        Race("Blue", (0, 0, 255)),
    )
    entities = [
        MovingEntity([2, 0]),
        MovingEntity([2, 2]),
        MovingEntity([7, 7]),
        MovingEntity([10, 0]),
        MovingEntity([11, 0]),
        MovingEntity([0, 0], dim=[2, 2]),
    ]

    for entity in entities:
        x, y = entity.get_pos()
        width, height = entity.get_dim()
        for cell_x in range(x, x + width):
            for cell_y in range(y, y + height):
                world.get_at([cell_x, cell_y]).append(entity)

    human.look_around()

    def within_radius(entity, radius):
        x, y = entity.get_pos()
        width, height = entity.get_dim()
        return any(
            (cell_x - human_pos[0]) ** 2 + (cell_y - human_pos[1]) ** 2 <= radius**2
            for cell_x in range(x, x + width)
            for cell_y in range(y, y + height)
        )

    assert human._can_see == {
        entity for entity in entities if within_radius(entity, see_dist)
    }
    assert human._nearby == {
        entity for entity in entities if within_radius(entity, interact_dist)
    }


def test_entity_added_during_tick_is_placed_between_ticks_and_ticks_next():
    world = make_world()
    added_entity = MovingEntity([3, 3])

    class AddingEntity(MovingEntity):
        def __init__(self):
            super().__init__([1, 1])
            self._entity_to_add = added_entity

        def tick(self):
            self.tick_count += 1
            if self._entity_to_add is not None:
                entity_to_add = self._entity_to_add
                self._entity_to_add = None
                world.put_entity(entity_to_add)
                assert entity_to_add not in world.get_entities()
                assert (
                    entity_to_add
                    not in world.get_at(entity_to_add.get_pos()).get_entities()
                )

    world.put_entity(AddingEntity())

    world.tick()

    assert added_entity.tick_count == 0
    assert added_entity in world.get_entities()
    assert added_entity in world.get_at([3, 3]).get_entities()

    world.tick()

    assert added_entity.tick_count == 1


def test_humans_stay_inside_world_bounds_while_moving():
    world = World(60, 60, 40, rng=random.Random(0))
    for _ in range(300):
        world.tick()
    for human in world.get_entities():
        if isinstance(human, world_module.Human):
            x, y = human.get_pos()
            width, height = human.get_dim()
            assert 0 <= x and x + width <= 60
            assert 0 <= y and y + height <= 60


def test_human_in_last_row_and_column_ticks_inside_the_grid():
    world = make_world(width=6, height=7)
    race = Race("Blue", (0, 0, 255))
    race.set_obelysk(world_module.Obelysk([50, 50], race))
    human = world_module.Human(world, [5, 6], "A", race)
    world.get_entities().add(human)
    world.get_at([5, 6]).append(human)

    world.tick()

    x, y = human.get_pos()
    width, height = human.get_dim()
    assert x + width <= 6
    assert y + height <= 7


def test_same_seed_gives_the_same_humans_after_ticks():
    def run():
        world = World(60, 60, 50, rng=random.Random(7))
        for _ in range(300):
            world.tick()
        return sorted(
            tuple(e.get_pos())
            for e in world.get_entities()
            if isinstance(e, world_module.Human)
        )

    assert run() == run()


def test_obelisks_sit_in_corners_at_the_margin():
    world = World(900, 900, 0, rng=random.Random(1))
    positions = {tuple(r.get_obelysk().get_pos()) for r in world._races}
    assert positions == {(10, 10), (10, 880), (880, 10), (880, 880)}


def test_world_spawns_wood_nodes_with_food_node_dimensions(monkeypatch):
    monkeypatch.setattr(world_module, "WOOD_NODES", 3)
    world = World(900, 900, 0, rng=random.Random(1))
    wood = [e for e in world.get_entities() if isinstance(e, WoodNode)]
    assert len(wood) == 3
    assert all(w.get_dim() == food_dim for w in wood)


def empty_world(monkeypatch):
    monkeypatch.setattr(world_module, "FOOD_NODES", 0)
    monkeypatch.setattr(world_module, "WOOD_NODES", 0)
    return World(100, 100, 0, rng=random.Random(1))


def test_human_sidesteps_an_obstacle_in_its_path(monkeypatch):
    world = empty_world(monkeypatch)
    world.put_entity(WoodNode([49, 39]))
    human = world_module.Human(world, [48, 40], "A", world._races[0], random.Random(1))
    world.put_entity(human)
    goal = Entity([80, 40])

    human.move_toward(goal)

    assert human.get_pos() == [49, 41]


def test_humans_stack_but_other_entities_block(monkeypatch):
    world = empty_world(monkeypatch)
    wood = WoodNode([50, 50])
    world.put_entity(wood)
    first = world_module.Human(world, [30, 30], "A", world._races[0], random.Random(1))
    second = world_module.Human(world, [30, 30], "A", world._races[0], random.Random(2))
    world.put_entity(first)
    world.put_entity(second)

    assert not world.is_blocked([30, 30], first)
    assert world.is_blocked([51, 51], first)
    assert not world.is_blocked([51, 51], first, target=wood)
    assert world.is_blocked([-1, 0], first)


def test_houses_fill_free_grid_slots_beside_the_obelysk_not_on_it(monkeypatch):
    world = empty_world(monkeypatch)
    race = world._races[0]
    obelysk = race.get_obelysk()
    ox, oy = obelysk.get_pos()
    ow, oh = obelysk.get_dim()
    houses = [House(obelysk.get_pos(), None) for _ in range(6)]

    for house in houses:
        world.place_house(house, obelysk)

    hw, hh = houses[0].get_dim()
    positions = {tuple(h.get_pos()) for h in houses}
    assert len(positions) == len(houses)
    for x, y in positions:
        assert (x - ox) % (hw + house_gap) == 0 and (y - oy) % (hh + house_gap) == 0
        gap = max(ox - (x + hw), x - (ox + ow), oy - (y + hh), y - (oy + oh))
        assert house_gap <= gap < hw + 2 * house_gap
    for first in houses:
        for second in houses:
            if first is not second:
                (ax, ay), (bx, by) = first.get_pos(), second.get_pos()
                assert max(abs(ax - bx) - hw, abs(ay - by) - hh) >= house_gap


def test_houses_queued_in_one_tick_do_not_share_a_slot(monkeypatch):
    world = empty_world(monkeypatch)
    obelysk = world._races[0].get_obelysk()
    world._is_ticking = True
    houses = [House(obelysk.get_pos(), None) for _ in range(3)]
    for house in houses:
        world.place_house(house, obelysk)
    assert len({tuple(h.get_pos()) for h in houses}) == 3
