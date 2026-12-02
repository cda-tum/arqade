from christmas_surprise import room


def test_the_walkable_floor_stops_at_the_bed_and_the_fireplace():
    assert room.WALK_MIN == 280 and room.WALK_MAX == 910


def test_every_hiding_spot_is_on_the_floor_and_apart():
    xs = sorted((s.x0, s.x1) for s in room.HIDING)
    for (a0, a1), (b0, b1) in zip(xs, xs[1:]):
        assert a1 < b0, "hiding spots don't overlap"
    assert all(room.WALK_MIN <= s.x0 < s.x1 <= room.WALK_MAX for s in room.HIDING)


def test_no_point_of_the_floor_is_further_than_75_px_from_a_hiding_spot():
    # 75 px is half a second of walking: night 1's warning leaves time to reach one
    for x in range(room.WALK_MIN, room.WALK_MAX + 1):
        s = room.nearest_hiding(x)
        gap = 0 if s.contains(x) else min(abs(x - s.x0), abs(x - s.x1))
        assert gap <= 75, x


def test_lookups():
    assert room.hiding_at(room.HIDING[0].center) is room.HIDING[0]
    assert room.delivery_at(room.DELIVERY["nightstand"].center) == "nightstand"
    assert room.delivery_at(room.SACK.center) is None
    assert room.SACK.contains(room.CHIMNEY_X)


def test_the_squeaky_board_is_not_a_hiding_or_delivery_spot():
    x = room.SQUEAKY.center
    assert room.hiding_at(x) is None and room.delivery_at(x) is None
