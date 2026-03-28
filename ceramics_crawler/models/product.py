from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class Product(BaseModel):
    id: str = Field(description="Unique identifier (competitor_id:slug)")
    competitor_id: str
    competitor_name: str
    name: str
    collection: str | None = None
    series: str | None = None
    format: str | None = Field(None, description="e.g. '60x60', '30x90 cm'")
    thickness: str | None = None
    finish: str | None = Field(None, description="e.g. 'matt', 'gloss', 'structured', 'lappato'")
    material: str | None = Field(None, description="e.g. 'porcelain stoneware', 'ceramic'")
    color: str | None = None
    price_eur: float | None = Field(None, description="Price per sqm in EUR, if available")
    certifications: list[str] = Field(default_factory=list)
    technical_specs: dict[str, Any] = Field(
        default_factory=dict,
        description="Raw technical specs: water absorption, slip resistance, breaking strength, etc.",
    )
    image_urls: list[str] = Field(default_factory=list)
    source_url: str
    extracted_at: datetime = Field(default_factory=datetime.utcnow)


class ProductCollection(BaseModel):
    id: str
    competitor_id: str
    competitor_name: str
    name: str
    description: str | None = None
    style: str | None = Field(None, description="e.g. 'contemporary', 'classic', 'industrial'")
    application: list[str] = Field(
        default_factory=list,
        description="e.g. ['floor', 'wall', 'outdoor', 'façade']",
    )
    products: list[Product] = Field(default_factory=list)
    source_url: str
    extracted_at: datetime = Field(default_factory=datetime.utcnow)
