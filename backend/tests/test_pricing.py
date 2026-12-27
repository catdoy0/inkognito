from decimal import Decimal
from io import BytesIO

import pymupdf
import pytest
from PIL import Image

from src.models.enums import ColorMode
from src.models.paper_sizes import Paper_Sizes
from src.models.print_prices import Print_Prices
from src.modules.pricing import (
    InvalidFileError,
    PageLimitExceededError,
    PricingConfigurationError,
    PricingValidationError,
    UnsupportedFileError,
    analyze_file_bytes,
    calculate_image_coverage,
    calculate_pages_cost,
    find_price_band,
    price_file_bytes,
)


def _price_band(
    band_id: int,
    color_mode: ColorMode,
    min_coverage: str,
    max_coverage: str | None,
    price: int,
    *,
    is_active: bool = True,
) -> Print_Prices:
    return Print_Prices(
        id=band_id,
        color_mode=color_mode,
        min_coverage=Decimal(min_coverage),
        max_coverage=Decimal(max_coverage) if max_coverage is not None else None,
        price_per_page_centavos=price,
        is_active=is_active,
    )


def _paper_size(*, is_active: bool = True, increase: int = 100) -> Paper_Sizes:
    return Paper_Sizes(
        id=1,
        name="US Letter",
        price_increase_centavos=increase,
        width_in=Decimal("8.50"),
        height_in=Decimal("11.00"),
        is_active=is_active,
    )


def _price_bands() -> list[Print_Prices]:
    return [
        _price_band(1, ColorMode.BLACK_AND_WHITE, "0", "10", 500),
        _price_band(2, ColorMode.BLACK_AND_WHITE, "10", "50", 1200),
        _price_band(3, ColorMode.BLACK_AND_WHITE, "50", None, 2000),
        _price_band(4, ColorMode.COLOR, "0", "50", 1000),
        _price_band(5, ColorMode.COLOR, "50", "75", 2500),
        _price_band(6, ColorMode.COLOR, "75", None, 3000),
    ]


def _make_pdf_bytes(*, black_pages: set[int] = frozenset(), page_count: int = 2) -> bytes: # type: ignore
    document = pymupdf.open()
    try:
        for index in range(page_count):
            page = document.new_page(width=612, height=792)
            if index in black_pages:
                page.draw_rect(page.rect, color=None, fill=(0, 0, 0))
        return document.tobytes()
    finally:
        document.close()


def test_readme_bw_example():
    width, height = 1275, 1650  # 8.5x11in @ 150 DPI
    pixels = width * height
    ink_pixels = 102_795  # 102,795 * 255 = 26,212,725 total ink
    raw = bytearray([255]) * pixels
    raw[:ink_pixels] = b"\x00" * ink_pixels
    image = Image.frombytes("L", (width, height), bytes(raw))

    coverage = calculate_image_coverage(image, ColorMode.BLACK_AND_WHITE)

    assert coverage.quantize(Decimal("0.01")) == Decimal("4.89")


def test_readme_color_example():
    # Uniform CMYK (100+150+170+170 = 590 per pixel) gives total ink 1,241,212,500.
    image = Image.new("CMYK", (1275, 1650), (100, 150, 170, 170))

    coverage = calculate_image_coverage(image, ColorMode.COLOR)

    assert coverage.quantize(Decimal("0.01")) == Decimal("57.84")


def test_bw_white_black_and_midgray():
    assert calculate_image_coverage(
        Image.new("L", (10, 10), 255), ColorMode.BLACK_AND_WHITE
    ) == Decimal("0.0000")
    assert calculate_image_coverage(
        Image.new("L", (10, 10), 0), ColorMode.BLACK_AND_WHITE
    ) == Decimal("100.0000")
    assert calculate_image_coverage(
        Image.new("L", (10, 10), 128), ColorMode.BLACK_AND_WHITE
    ) == Decimal("49.8039")


def test_color_rgb_conversion_and_transparency():
    white = Image.new("RGB", (10, 10), (255, 255, 255))
    assert calculate_image_coverage(white, ColorMode.COLOR) == Decimal("0.0000")

    black = Image.new("RGB", (10, 10), (0, 0, 0))
    # Pillow RGB black -> CMYK (255, 255, 255, 0): 765 / (4 * 255) = 75%.
    assert calculate_image_coverage(black, ColorMode.COLOR) == Decimal("75.0000")

    black_cmyk = Image.new("CMYK", (10, 10), (0, 0, 0, 255))
    # Already-CMYK black ink: 255 / (4 * 255) = 25%.
    assert calculate_image_coverage(black_cmyk, ColorMode.COLOR) == Decimal("25.0000")

    transparent = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    assert calculate_image_coverage(
        transparent, ColorMode.BLACK_AND_WHITE
    ) == Decimal("0.0000")
    assert calculate_image_coverage(transparent, ColorMode.COLOR) == Decimal("0.0000")


def test_png_and_jpeg_bytes_are_analyzed():
    white_png = Image.new("RGB", (20, 20), (255, 255, 255))
    png_buffer = BytesIO()
    white_png.save(png_buffer, format="PNG")

    jpeg_buffer = BytesIO()
    white_png.save(jpeg_buffer, format="JPEG")

    assert analyze_file_bytes(
        png_buffer.getvalue(), ColorMode.BLACK_AND_WHITE
    ) == [Decimal("0.0000")]
    assert analyze_file_bytes(
        jpeg_buffer.getvalue(), ColorMode.COLOR
    ) == [Decimal("0.0000")]


def test_rejects_empty_corrupt_and_unsupported_files(monkeypatch):
    from src.modules.pricing import analysis as pricing_analysis

    with pytest.raises(InvalidFileError):
        analyze_file_bytes(b"", ColorMode.COLOR)

    with pytest.raises(InvalidFileError):
        analyze_file_bytes(b"not a real image", ColorMode.COLOR)

    monkeypatch.setattr(pricing_analysis, "MAX_IMAGE_PIXELS", 100)
    buffer = BytesIO()
    Image.new("RGB", (20, 20), (255, 255, 255)).save(buffer, format="PNG")
    with pytest.raises(InvalidFileError, match="pixel limit"):
        analyze_file_bytes(buffer.getvalue(), ColorMode.COLOR)

    gif_buffer = BytesIO()
    Image.new("RGB", (10, 10), (255, 255, 255)).save(gif_buffer, format="GIF")
    with pytest.raises(UnsupportedFileError):
        analyze_file_bytes(gif_buffer.getvalue(), ColorMode.COLOR)


def test_pdf_pages_are_analyzed_individually():
    pdf_bytes = _make_pdf_bytes(black_pages={1}, page_count=2)

    coverages = analyze_file_bytes(
        pdf_bytes,
        ColorMode.BLACK_AND_WHITE,
        dpi=72,
    )

    assert len(coverages) == 2
    assert coverages[0].quantize(Decimal("0.01")) == Decimal("0.00")
    assert coverages[1].quantize(Decimal("0.01")) == Decimal("100.00")


def test_pdf_page_limit_is_enforced_before_rendering():
    pdf_bytes = _make_pdf_bytes(page_count=3)

    with pytest.raises(PageLimitExceededError):
        analyze_file_bytes(
            pdf_bytes,
            ColorMode.BLACK_AND_WHITE,
            max_pages=2,
        )


def test_price_band_lookup_boundaries_and_active_filter():
    bands = _price_bands()

    assert find_price_band(Decimal("0"), ColorMode.BLACK_AND_WHITE, bands).id == 1
    assert find_price_band(Decimal("9.9999"), ColorMode.BLACK_AND_WHITE, bands).id == 1
    assert find_price_band(Decimal("10"), ColorMode.BLACK_AND_WHITE, bands).id == 2
    assert find_price_band(Decimal("100"), ColorMode.BLACK_AND_WHITE, bands).id == 3
    assert find_price_band(Decimal("57.84"), ColorMode.COLOR, bands).id == 5

    inactive_only = [_price_band(99, ColorMode.COLOR, "0", None, 100, is_active=False)]
    fallback = find_price_band(Decimal("10"), ColorMode.COLOR, inactive_only)
    assert fallback.id is None
    assert fallback.price_per_page_centavos == 1500

    no_bands = find_price_band(Decimal("80"), ColorMode.BLACK_AND_WHITE, [])
    assert no_bands.id is None
    assert no_bands.price_per_page_centavos == 2000

    gap_band = [_price_band(1, ColorMode.COLOR, "0", "5", 1000)]
    gap_fallback = find_price_band(Decimal("10"), ColorMode.COLOR, gap_band)
    assert gap_fallback.id is None
    assert gap_fallback.price_per_page_centavos == 1500


def test_overlapping_price_bands_are_rejected():
    overlapping = [
        _price_band(1, ColorMode.COLOR, "0", "20", 1000),
        _price_band(2, ColorMode.COLOR, "10", "30", 1500),
    ]
    with pytest.raises(PricingConfigurationError):
        find_price_band(Decimal("15"), ColorMode.COLOR, overlapping)


def test_calculate_pages_cost_prices_each_page_and_multiplies_copies():
    pricing = calculate_pages_cost(
        [Decimal("4.89"), Decimal("57.84")],
        ColorMode.COLOR,
        copies=2,
        paper_size=_paper_size(increase=100),
        price_bands=_price_bands(),
    )

    assert pricing.page_count == 2
    assert pricing.copies == 2
    assert [page.page_price_centavos for page in pricing.pages] == [1100, 2600]
    assert pricing.subtotal_cost_centavos == (1100 + 2600) * 2


def test_price_file_bytes_end_to_end_pdf():
    pdf_bytes = _make_pdf_bytes(black_pages={1}, page_count=2)

    pricing = price_file_bytes(
        pdf_bytes,
        ColorMode.BLACK_AND_WHITE,
        copies=3,
        paper_size=_paper_size(increase=100),
        price_bands=_price_bands(),
        dpi=72,
    )

    assert [page.coverage_percent.quantize(Decimal("0.01")) for page in pricing.pages] == [
        Decimal("0.00"),
        Decimal("100.00"),
    ]
    assert [page.page_price_centavos for page in pricing.pages] == [600, 2100]
    assert pricing.subtotal_cost_centavos == (600 + 2100) * 3


def test_invalid_copies_paper_or_pages_are_rejected():
    bands = _price_bands()

    with pytest.raises(PricingValidationError):
        calculate_pages_cost(
            [Decimal("5")],
            ColorMode.COLOR,
            copies=0,
            paper_size=_paper_size(),
            price_bands=bands,
        )

    with pytest.raises(PricingValidationError):
        calculate_pages_cost(
            [Decimal("5")],
            ColorMode.COLOR,
            copies=1,
            paper_size=_paper_size(is_active=False),
            price_bands=bands,
        )

    with pytest.raises(PricingValidationError):
        calculate_pages_cost(
            [],
            ColorMode.COLOR,
            copies=1,
            paper_size=_paper_size(),
            price_bands=bands,
        )
