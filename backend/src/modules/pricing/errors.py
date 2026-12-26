class PricingError(Exception):
    """Base class for pricing and file analysis failures."""


class UnsupportedFileError(PricingError):
    """Raised when an uploaded file is not a supported type."""


class InvalidFileError(PricingError):
    """Raised when an uploaded file is empty, corrupt, or unreadable."""


class PageLimitExceededError(PricingError):
    """Raised when a PDF exceeds the configured maximum page count."""


class PricingValidationError(PricingError):
    """Raised when pricing inputs (copies, pages, paper size) are invalid."""


class MissingPriceBandError(PricingError):
    """Raised when no active price band matches a page's coverage."""


class PricingConfigurationError(PricingError):
    """Raised when price configuration is ambiguous or invalid."""
