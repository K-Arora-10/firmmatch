"""What a valid company record looks like."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from firmmatch.names import split_legal_form, standardise


class Company(BaseModel):
    lei: str = Field(pattern=r"^[A-Z0-9]{18}[0-9]{2}$")
    name: str = Field(min_length=2)
    standard_name: str = Field(min_length=2)
    core_name: str = Field(min_length=2)  # standard name without "PRIVATE LIMITED" etc.
    legal_form: str
    address: str = Field(min_length=5)
    country: Literal["IN"]
    status: Literal["ACTIVE", "INACTIVE"]
    updated_at: str

    @field_validator("lei")
    @classmethod
    def check_digits_add_up(cls, lei: str) -> str:
        # ISO 17442: read letters as A=10..Z=35, and the number mod 97 must be 1.
        if int("".join(str(int(c, 36)) for c in lei)) % 97 != 1:
            raise ValueError("LEI check digits are wrong")
        return lei

    @classmethod
    def from_gleif(cls, record: dict) -> "Company":
        entity = record["attributes"]["entity"]
        place = entity["legalAddress"]
        name = " ".join(entity["legalName"]["name"].split())
        standard = standardise(name)
        core, form = split_legal_form(standard)
        parts = [*place["addressLines"], place["city"], place["postalCode"], place["country"]]
        return cls(
            lei=record["id"],
            name=name,
            standard_name=standard,
            core_name=core,
            legal_form=form,
            address=", ".join(p.strip() for p in parts if p and p.strip()),
            country=place["country"],
            status=entity["status"],
            updated_at=record["attributes"]["registration"]["lastUpdateDate"],
        )
