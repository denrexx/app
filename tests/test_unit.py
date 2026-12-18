import pytest

import db


@pytest.mark.parametrize("val, exp", [("а", "а"), ("", ""), (12, "")])
def test_field(mod, val, exp):
    assert mod["field"]({"text": val}, "text") == exp


@pytest.mark.parametrize("lim", [0, 101])
def test_bad_limit(mod, lim):
    with pytest.raises(ValueError, match="неверный limit или offset"):
        db.list_notes(1, limit=lim)
