"""Custom exceptions for WB Parser."""
class ParserError(Exception):
    pass

class NetworkError(ParserError):
    pass

class ProductNotFound(ParserError):
    pass