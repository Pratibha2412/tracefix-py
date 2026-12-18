import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sample import divide_numbers, get_item


def test_get_item_valid():
    assert get_item([10, 20, 30], 1) == 20


def test_get_item_out_of_range_returns_default():
    assert get_item([10, 20, 30], 5, default="missing") == "missing"


def test_divide_numbers_valid():
    assert divide_numbers(10, 2) == 5


def test_divide_numbers_zero_raises():
    with pytest.raises((ValueError, ZeroDivisionError)):
        divide_numbers(10, 0)