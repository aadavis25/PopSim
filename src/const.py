# humans


genders = ["M", "F"]
personalities = ["A", "a", "B", "b", "C", "c", "D", "d", "E", "e", "F", "f"]
interact_dist = 2
see_dist = 10
friend_points = 3
marry_points = 6
points_per_conversation = 1
marry_gender = genders[0]
max_energy = 9000
interaction_delay = 150
max_devotion = 45000
devotion_drain = 1
devotion_refill = 5
near_obelysk_dist = 5
talking_to_max = 9

# system
NANOSECONDS_PER_SECOND = 1_000_000_000
TICKS_PER_SECOND = 30
TICK_INTERVAL_NS = NANOSECONDS_PER_SECOND / TICKS_PER_SECOND

# dim
house_dim = [4, 4]
house_gap = 3
obelysk_dim = [10, 10]
obelysk_margin = 10
food_dim = [2, 2]
human_dim = [1, 1]

# world
TITLE = "Grid"
WINDOW_WIDTH = 900
WINDOW_HEIGHT = 900
TILE_SIZE = 100
PEOPLE = 200
FOOD_NODES = int(WINDOW_WIDTH / 100 * WINDOW_HEIGHT / 100)
WOOD_NODES = FOOD_NODES


races = (
    ("Blue", (0, 0, 255)),
    ("Red", (255, 0, 0)),
    ("Yellow", (255, 255, 0)),
    ("Pearl", (192, 192, 192)),
)

MAX_TARGET_TICKS = 300
MAX_FOOD = 1000
