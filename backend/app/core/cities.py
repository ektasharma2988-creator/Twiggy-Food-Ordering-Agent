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

# Places people ask about where Twiggy has no restaurants. Genie says so
# instead of quietly answering for a different city.
UNSERVED = {
    **{name.lower(): name for name in (
        "Surat", "Nagpur", "Indore", "Bhopal", "Thiruvananthapuram",
        "Visakhapatnam", "Vijayawada", "Nizamabad", "Warangal", "Gurugram",
        "Noida", "Patna", "Ranchi", "Raipur", "Dehradun", "Mysuru",
        "Coimbatore", "Mangalore", "Amritsar", "Jodhpur", "Udaipur",
        "Vadodara", "Nashik", "Aurangabad", "Guwahati", "Srinagar",
        "Jammu", "Agra", "Varanasi",
    )},
    "trivandrum": "Thiruvananthapuram",
    "vizag": "Visakhapatnam",
    "gurgaon": "Gurugram",
    "mysore": "Mysuru",
    "mangaluru": "Mangalore",
    "baroda": "Vadodara",
    "chhatrapati sambhajinagar": "Aurangabad",
    "banaras": "Varanasi",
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


_UNSERVED_PATTERN = re.compile(
    r"\b(?:in|at|from|near|to)\s+(" + "|".join(map(re.escape, UNSERVED)) + r")\b",
    re.IGNORECASE,
)


def city_mentioned(message: str) -> str | None:
    """The last city a message refers to as a place.

    A supported city counts unless it is part of a dish name. An unserved one
    counts only after a word like "in", so "Mysore Pak" stays a sweet.
    """
    unserved = _UNSERVED_PATTERN.findall(message or "")
    found = None
    for match in _CITY_PATTERN.finditer(message or ""):
        is_dish_name = _DISH_WORDS.match(message, match.end()) and not _PLACE_WORDS.search(
            message[: match.start()]
        )
        if not is_dish_name:
            found = _NAMES[match.group(1).lower()]
    if found is None and unserved:
        return UNSERVED[unserved[-1].lower()]
    return found
