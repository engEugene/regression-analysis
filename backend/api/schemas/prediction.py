"""Pydantic schemas — request/response validation for the API.

Every input has an enforced data type and realistic range constraints derived
from the observed bounds in the training data (see model/data/). Values outside
these ranges are rejected with HTTP 422 before they ever reach the model.
"""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

CANONICAL_COUNTIES = (
    "Baringo", "Bomet", "Bungoma", "Busia", "Elgeyo-Marakwet", "Embu",
    "Garissa", "Homa Bay", "Isiolo", "Kajiado", "Kakamega", "Kericho",
    "Kiambu", "Kilifi", "Kirinyaga", "Kisii", "Kisumu", "Kitui", "Kwale",
    "Laikipia", "Lamu", "Machakos", "Makueni", "Mandera", "Marsabit",
    "Meru", "Migori", "Mombasa", "Murang'a", "Nairobi", "Nakuru", "Nandi",
    "Narok", "Nyamira", "Nyandarua", "Nyeri", "Samburu", "Siaya",
    "Taita-Taveta", "Tana River", "Tharaka-Nithi", "Trans Nzoia", "Turkana",
    "Uasin Gishu", "Vihiga", "Wajir", "West Pokot",
)

FiscalYear = Literal["2021/22", "2022/23", "2023/24"]


class PredictionRequest(BaseModel):
    """Input variables for a development-budget-absorption prediction.

    Bounds = observed min/max in the training data (47 counties, CBTS 2023 /
    2019 Census), so requests stay within the region the model learned from.
    """

    transparency_score: float = Field(
        ge=0, le=100,
        description="IBP CBTS budget transparency score, 0-100 (observed 20-81)",
        examples=[60.0],
    )
    public_participation_score: float = Field(
        ge=0, le=100,
        description="IBP CBTS public participation score, 0-100 (observed 0-65)",
        examples=[10.0],
    )
    internet_use_pct: float = Field(
        ge=0, le=100,
        description="% of population age 3+ using the internet (observed 6.9-52.4)",
        examples=[20.0],
    )
    rural_pop_pct: float = Field(
        ge=0, le=100,
        description="% of population living in rural areas (observed 0-96.8)",
        examples=[80.0],
    )
    fiscal_year: FiscalYear = Field(
        description="Fiscal year the prediction refers to",
        examples=["2023/24"],
    )


class PredictionResponse(BaseModel):
    predicted_dev_absorption_pct: float = Field(
        description="Predicted % of the development budget the county absorbs"
    )
    model: str = Field(description="Name of the model that made the prediction")
    model_test_r2: float = Field(description="Held-out test R2 of the saved model")
    inputs: PredictionRequest


class CountyRecord(BaseModel):
    """One new county-year observation used for retraining."""

    county: str = Field(description="One of Kenya's 47 counties")
    fiscal_year: FiscalYear
    transparency_score: float = Field(ge=0, le=100)
    public_participation_score: float = Field(ge=0, le=100)
    internet_use_pct: float = Field(ge=0, le=100)
    rural_pop_pct: float = Field(ge=0, le=100)
    dev_absorption_pct: float = Field(
        ge=0, le=110,
        description="Observed development budget absorption (the training target)",
    )

    @field_validator("county")
    @classmethod
    def county_must_exist(cls, v: str) -> str:
        if v not in CANONICAL_COUNTIES:
            raise ValueError(f"'{v}' is not one of the 47 counties")
        return v


class RetrainRequest(BaseModel):
    """New data streamed to the API to trigger retraining."""

    records: list[CountyRecord] = Field(min_length=1)


class RetrainResponse(BaseModel):
    status: str
    rows_received: int
    rows_in_training_data: int
    previous_test_r2: float | None
    new_test_r2: float
    new_test_rmse: float
    model_saved: str
