from pydantic import BaseModel, Field


class LocationIn(BaseModel):
    """A place in India picked on the login page."""

    label: str = Field(min_length=1, max_length=300)
    locality: str = Field(default="", max_length=150)
    city: str = Field(default="", max_length=100)
    state: str = Field(default="", max_length=100)
    postal_code: str = Field(default="", max_length=10)
    latitude: float = Field(ge=6, le=38)
    longitude: float = Field(ge=68, le=98)
