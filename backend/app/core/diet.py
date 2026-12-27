"""Which dishes each saved food preference allows."""

DIETS = ("veg", "nonveg", "jain", "none")


def dish_allowed(diet: str | None, is_veg, is_jain_friendly) -> bool:
    """Vegetarian and Jain restrict the menu. The other two allow everything."""
    if diet == "veg":
        return is_veg is True
    if diet == "jain":
        return is_veg is True and is_jain_friendly is True
    return True
