from pathlib import Path

import pygame

from christmas_surprise import sprites

ART = Path(__file__).parents[1] / "art"


def test_every_sprite_has_a_png_of_its_size():
    pygame.init()
    for name, (w, h) in sprites.SPRITES.items():
        surf = sprites.load()[name]
        assert surf.get_size() == (w, h), name


def test_every_sprite_has_an_svg_source():
    variants = {n.rsplit("_p", 1)[0] if n.endswith(("_p1", "_p2")) else n for n in sprites.SPRITES}
    for base in variants:
        assert (ART / f"{base}.svg").is_file(), base


def test_svg_sources_use_only_what_nanosvg_draws():
    for svg in ART.glob("*.svg"):
        text = svg.read_text()
        for banned in ("<use", "<text", "filter=", "<filter"):
            assert banned not in text, (svg.name, banned)


def test_player_variants_differ_only_where_the_bobble_is():
    s = sprites.load()
    a, b = s["santa_idle_p1"], s["santa_idle_p2"]
    differing = sum(a.get_at((x, y)) != b.get_at((x, y)) for x in range(a.get_width()) for y in range(a.get_height()))
    assert 0 < differing < a.get_width() * a.get_height() * 0.1


def test_the_room_leaves_the_window_opening_transparent():
    room = sprites.load()["room"]
    assert all(room.get_at((x, y)).a == 0 for x in range(380, 500, 3) for y in range(90, 260, 3))
    assert room.get_at((370, 150)).a == 255


def test_anchors():
    assert sprites.anchor("santa_idle_p1") == (45, 110)
    assert sprites.anchor("bed_back") == (130, 200)
    assert sprites.anchor("room") == sprites.anchor("window_frame") == sprites.anchor("burst") == (0, 0)
    assert sprites.anchor("beam_look") == (0, 150)
