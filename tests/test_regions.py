import pytest

from jobscan.regions import classify_region


@pytest.mark.parametrize("loc,expected", [
    ("London, England, United Kingdom", "London"),
    ("Remote - UK", "London"),
    ("Manchester, UK", None),
    ("Bengaluru, Karnataka", "India"),
    ("Bangalore", "India"),
    ("Gurugram, Haryana, India", "India"),
    ("Dubai, United Arab Emirates", "UAE"),
    ("Abu Dhabi", "UAE"),
    ("New York, NY", None),
    ("New York; London", "London"),
    ("Indianapolis, Indiana", None),
])
def test_classify_known(loc, expected):
    assert classify_region(loc) == expected


@pytest.mark.parametrize("loc", ["", "  ", "Remote", "Multiple locations", "3 Locations", "2 locations", "multiple", "UK", "Zilch UK", "United Kingdom"])
def test_classify_unknown_and_empty(loc):
    assert classify_region(loc) == "Unknown"
