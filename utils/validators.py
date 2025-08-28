"""Input validation utilities."""
import re
import os

def validate_articul(articul: str) -> bool:
    if not isinstance(articul, str):
        raise ValueError("Articul must be a string")
    if not articul.isdigit():
        raise ValueError("Articul must contain only digits")
    if len(articul) < 6 or len(articul) > 10:
        raise ValueError("Articul must be 6-10 digits long")
    return True