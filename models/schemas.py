"""Pydantic schemas for data validation and serialization."""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field

class ProductBase(BaseModel):
    articul: str = Field(..., description="Wildberries product articul")
    name: str = Field(default="Не найдено", description="Product name")
    price: float = Field(default=0.0, description="Current price in RUB", ge=0)
    original_price: float = Field(default=0.0, description="Original price", ge=0)

class ProductResponse(ProductBase):
    discount: int = Field(default=0, description="Discount percentage", ge=0, le=100)
    rating: float = Field(default=0.0, description="Product rating", ge=0, le=5)
    reviews: int = Field(default=0, description="Number of reviews", ge=0)
    stock: int = Field(default=0, description="Available stock quantity", ge=0)
    status: str = Field(default="OK", description="Processing status")
    error: str = Field(default="", description="Error message")
    timestamp: datetime = Field(default_factory=datetime.now, description="Timestamp")
    
    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}