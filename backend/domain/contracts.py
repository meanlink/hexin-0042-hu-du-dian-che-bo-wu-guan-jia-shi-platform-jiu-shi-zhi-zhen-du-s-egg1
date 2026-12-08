from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)


class DialInput(Body):
    accession: str = Field(pattern=r"^[A-Z][A-Z0-9-]{2,29}$")
    label: str = Field(min_length=2, max_length=160)
    top_rpm: int = Field(ge=20, le=2000)
    sweep_deg: float = Field(ge=20, le=330)
    allowed_hysteresis_deg: float = Field(ge=0.5, le=20)


Direction = Literal["up", "down"]


class Reading(Body):
    rpm: int = Field(ge=0, le=2000)
    angle_deg: float = Field(ge=0, le=330)
    source: Literal["index_pin", "photo"]


class SweepInput(Body):
    asset_note: str = Field(min_length=2, max_length=200)
    points: list[Reading] = Field(min_length=5, max_length=80)


class BlindPoint(Body):
    rpm: int = Field(ge=1, le=2000)
    observed_up: float = Field(ge=0, le=330)
    observed_down: float = Field(ge=0, le=330)


class BlindInput(Body):
    points: list[BlindPoint] = Field(min_length=2, max_length=2)
