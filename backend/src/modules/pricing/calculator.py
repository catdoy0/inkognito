from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from src.config import DEFAULT_PRICE_BANDS, PRICING_DPI, PRICING_MAX_PAGES
from src.models.enums import ColorMode
from src.models.paper_sizes import Paper_Sizes
from src.models.print_prices import Print_Prices

from .analysis import analyze_file_bytes
from .errors import (
    MissingPriceBandError,
    PricingConfigurationError,
    PricingValidationError,
)


@dataclass(frozen=True)
class PagePricing:
    page_number: int
    coverage_percent: Decimal
    price_band_id: int | None
    base_price_per_page_centavos: int
    paper_increase_centavos: int
    page_price_centavos: int


@dataclass(frozen=True)
class FilePricing:
    page_count: int
    copies: int
    pages: tuple[PagePricing, ...]
    subtotal_cost_centavos: int


def _default_price_band(coverage: Decimal, color_mode: ColorMode) -> Print_Prices:
    for min_cov, max_cov, bw_price, color_price in DEFAULT_PRICE_BANDS:
        if min_cov <= coverage and (max_cov is None or coverage < max_cov):
            return Print_Prices(
                color_mode=color_mode,
                min_coverage=min_cov,
                max_coverage=max_cov,
                price_per_page_centavos=(
                    bw_price
                    if color_mode == ColorMode.BLACK_AND_WHITE
                    else color_price
                ),
                is_active=True,
            )
    raise MissingPriceBandError(
        f"No active price band for {color_mode.value} at {coverage}% coverage"
    )


def find_price_band(
    coverage: Decimal,
    color_mode: ColorMode,
    price_bands: Iterable[Print_Prices],
) -> Print_Prices:
    """
    Find the active price band containing coverage for the given color mode.

    Bands are half-open: min_coverage <= coverage < max_coverage.
    A null max_coverage is open-ended.
    """
    matches = [
        band
        for band in price_bands
            if band.is_active
            and band.color_mode == color_mode
            and band.min_coverage <= coverage
            and (band.max_coverage is None or coverage < band.max_coverage)
    ]

    if not matches:
        return _default_price_band(coverage, color_mode)
    if len(matches) > 1:
        ids = sorted(
            band.id for band in matches if band.id is not None
        )
        raise PricingConfigurationError(
            f"Multiple active price bands match {color_mode.value} at "
            f"{coverage}% coverage (ids={ids})"
        )

    return matches[0]


def calculate_pages_cost(
    page_coverages: Iterable[Decimal],
    color_mode: ColorMode,
    copies: int,
    paper_size: Paper_Sizes,
    price_bands: Iterable[Print_Prices],
) -> FilePricing:
    """
    Price each page by its coverage band, add the paper size surcharge per page,
    then multiply by copies.
    """
    if copies < 1:
        raise PricingValidationError("copies must be at least 1")
    if not paper_size.is_active:
        raise PricingValidationError("Paper size is not active")

    coverages = list(page_coverages)
    if not coverages:
        raise PricingValidationError("At least one page is required")

    bands = list(price_bands)
    paper_increase = paper_size.price_increase_centavos
    pages: list[PagePricing] = []

    for page_number, coverage in enumerate(coverages, start=1):
        band = find_price_band(coverage, color_mode, bands)
        base_price = band.price_per_page_centavos
        page_price = base_price + paper_increase
        pages.append(
            PagePricing(
                page_number=page_number,
                coverage_percent=coverage,
                price_band_id=band.id,
                base_price_per_page_centavos=base_price,
                paper_increase_centavos=paper_increase,
                page_price_centavos=page_price,
            )
        )

    subtotal = sum(page.page_price_centavos for page in pages) * copies
    return FilePricing(
        page_count=len(pages),
        copies=copies,
        pages=tuple(pages),
        subtotal_cost_centavos=subtotal,
    )


def price_file_bytes(
    data: bytes,
    color_mode: ColorMode,
    copies: int,
    paper_size: Paper_Sizes,
    price_bands: Iterable[Print_Prices],
    *,
    dpi: int = PRICING_DPI,
    max_pages: int = PRICING_MAX_PAGES,
) -> FilePricing:
    """Analyze a file and calculate its full per-page subtotal."""
    coverages = analyze_file_bytes(
        data,
        color_mode,
        dpi=dpi,
        max_pages=max_pages,
    )
    return calculate_pages_cost(
        coverages,
        color_mode,
        copies,
        paper_size,
        price_bands,
    )
