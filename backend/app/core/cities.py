"""The cities Twiggy delivers to, and how people commonly write them."""
import re

SUPPORTED_CITIES = [
    "Hyderabad", "Bengaluru", "Mumbai", "Delhi NCR", "Chennai", "Pune",
    "Kolkata", "Ahmedabad", "Jaipur", "Lucknow", "Kochi", "Chandigarh",
]

ALIASES = {
    "bangalore": "Bengaluru",
    "bombay": "Mumbai",
    "delhi": "Delhi NCR",
    "new delhi": "Delhi NCR",
    "madras": "Chennai",
    "poona": "Pune",
    "calcutta": "Kolkata",
    "cochin": "Kochi",
}

_NAMES = {**{city.lower(): city for city in SUPPORTED_CITIES}, **ALIASES}
_CITY_PATTERN = re.compile(
    r"\b(" + "|".join(sorted(map(re.escape, _NAMES), key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)
# "Bombay Chicken Biryani" names a dish. "in Bombay" names a place.
_DISH_WORDS = re.compile(r"\s+(style|chicken|mutton|veg|paneer|chilli)\b", re.IGNORECASE)
_PLACE_WORDS = re.compile(r"\b(in|at|from|near|to)\s+$", re.IGNORECASE)


def normalize_city(value: str) -> str | None:
    """Return the supported spelling of a city, or None if Twiggy is not there."""
    return _NAMES.get(" ".join((value or "").split()).lower())


def city_mentioned(message: str) -> str | None:
    """The last supported city a message refers to as a place."""
    found = None
    for match in _CITY_PATTERN.finditer(message or ""):
        is_dish_name = _DISH_WORDS.match(message, match.end()) and not _PLACE_WORDS.search(
            message[: match.start()]
        )
        if not is_dish_name:
            found = _NAMES[match.group(1).lower()]
    return found
