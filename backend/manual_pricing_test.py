"""
Manual pricing tester.

Run from the backend directory:

    uv run python manual_pricing.py

Drop PDF, PNG, or JPEG files into backend/tests/files/ (or change FILES_DIR).
Edit the configuration block below to try different prices, paper sizes, copies,
DPI, page limits, color modes, or per-file overrides.
"""

import time
from decimal import Decimal
from pathlib import Path

from src.config import PRICING_DPI, PRICING_MAX_PAGES
from src.models.enums import ColorMode
from src.models.paper_sizes import Paper_Sizes
from src.models.print_prices import Print_Prices
from src.modules.pricing import (
    PricingError,
    analyze_file_page_stats,
    calculate_pages_cost,
)

# ============================== CONFIG ==============================
FILES_DIR = Path(__file__).resolve().parent / "tests" / "files"

DPI = PRICING_DPI
MAX_PAGES = PRICING_MAX_PAGES
COPIES = 1

# Default color mode for all files; override individual filenames below.
DEFAULT_COLOR_MODE = ColorMode.COLOR
FILE_COLOR_MODES: dict[str, ColorMode] = {
    # "sample.pdf": ColorMode.BLACK_AND_WHITE,
}

# Optional per-file copy overrides; otherwise COPIES is used.
FILE_COPIES: dict[str, int] = {
    # "sample.pdf": 2,
}

PAPER_SIZE = {
    "name": "US Letter",
    "width_in": Decimal("8.50"),
    "height_in": Decimal("11.00"),
    "price_increase_centavos": 0,
}

# Coverage bands: min_coverage <= coverage < max_coverage.
# max_coverage = None means open-ended. One row per color mode.
# You can add/remove/edit any row; prices are centavos per page.
PRICING_BANDS = [
    # Black and white
    {
        "color_mode": ColorMode.BLACK_AND_WHITE,
        "min_coverage": Decimal("0"),
        "max_coverage": Decimal("5"),
        "price_per_page_centavos": 400,
    },
    {
        "color_mode": ColorMode.BLACK_AND_WHITE,
        "min_coverage": Decimal("5"),
        "max_coverage": Decimal("10"),
        "price_per_page_centavos": 500,
    },
    {
        "color_mode": ColorMode.BLACK_AND_WHITE,
        "min_coverage": Decimal("10"),
        "max_coverage": Decimal("25"),
        "price_per_page_centavos": 800,
    },
    {
        "color_mode": ColorMode.BLACK_AND_WHITE,
        "min_coverage": Decimal("25"),
        "max_coverage": Decimal("50"),
        "price_per_page_centavos": 1200,
    },
    {
        "color_mode": ColorMode.BLACK_AND_WHITE,
        "min_coverage": Decimal("50"),
        "max_coverage": Decimal("75"),
        "price_per_page_centavos": 1600,
    },
    {
        "color_mode": ColorMode.BLACK_AND_WHITE,
        "min_coverage": Decimal("75"),
        "max_coverage": None,
        "price_per_page_centavos": 2000,
    },
    # Color
    {
        "color_mode": ColorMode.COLOR,
        "min_coverage": Decimal("0"),
        "max_coverage": Decimal("5"),
        "price_per_page_centavos": 700,
    },
    {
        "color_mode": ColorMode.COLOR,
        "min_coverage": Decimal("5"),
        "max_coverage": Decimal("10"),
        "price_per_page_centavos": 1000,
    },
    {
        "color_mode": ColorMode.COLOR,
        "min_coverage": Decimal("10"),
        "max_coverage": Decimal("25"),
        "price_per_page_centavos": 1500,
    },
    {
        "color_mode": ColorMode.COLOR,
        "min_coverage": Decimal("25"),
        "max_coverage": Decimal("50"),
        "price_per_page_centavos": 2000,
    },
    {
        "color_mode": ColorMode.COLOR,
        "min_coverage": Decimal("50"),
        "max_coverage": Decimal("75"),
        "price_per_page_centavos": 2500,
    },
    {
        "color_mode": ColorMode.COLOR,
        "min_coverage": Decimal("75"),
        "max_coverage": None,
        "price_per_page_centavos": 3000,
    },
]
# =====================================================================


def _pesos(centavos: int) -> str:
    return f"₱{Decimal(centavos) / Decimal(100):,.2f}"


def _build_paper_size() -> Paper_Sizes:
    return Paper_Sizes(
        id=1,
        name=PAPER_SIZE["name"],
        width_in=PAPER_SIZE["width_in"],
        height_in=PAPER_SIZE["height_in"],
        price_increase_centavos=PAPER_SIZE["price_increase_centavos"],
        is_active=True,
    )


def _build_price_bands() -> list[Print_Prices]:
    return [
        Print_Prices(
            id=index,
            color_mode=band["color_mode"],
            min_coverage=band["min_coverage"],
            max_coverage=band.get("max_coverage"),
            price_per_page_centavos=band["price_per_page_centavos"],
            is_active=band.get("is_active", True),
        )
        for index, band in enumerate(PRICING_BANDS, start=1)
    ]


def main() -> None:
    paper_size = _build_paper_size()
    price_bands = _build_price_bands()

    print("Manual pricing test")
    print(f"Files dir: {FILES_DIR}")
    print(
        f"Paper: {paper_size.name} "
        f"({paper_size.width_in} x {paper_size.height_in} in), "
        f"paper increase: {paper_size.price_increase_centavos} centavos"
    )
    print(f"DPI for PDF pages: {DPI} | max PDF pages: {MAX_PAGES}")
    print(f"Configured price bands: {len(price_bands)}")
    print("=" * 72)

    if not FILES_DIR.exists():
        print(f"Directory does not exist: {FILES_DIR}")
        return

    files = sorted(
        path
        for path in FILES_DIR.iterdir()
        if path.is_file() and not path.name.startswith(".")
    )

    if not files:
        print(f"No files found in {FILES_DIR}")
        return

    grand_files = 0
    grand_pages = 0
    grand_pixels = 0
    grand_total_ink = 0
    grand_max_ink = 0
    grand_centavos = 0
    errors = 0

    start = time.perf_counter()

    for path in files:
        color_mode = FILE_COLOR_MODES.get(path.name, DEFAULT_COLOR_MODE)
        copies = FILE_COPIES.get(path.name, COPIES)

        print(f"File: {path.name}")
        print(f"  Color mode: {color_mode.value} | Copies: {copies}")

        try:
            analyses = analyze_file_page_stats(
                path.read_bytes(),
                color_mode,
                dpi=DPI,
                max_pages=MAX_PAGES,
            )
            pricing = calculate_pages_cost(
                [analysis.coverage_percent for analysis in analyses],
                color_mode,
                copies,
                paper_size,
                price_bands,
            )
        except PricingError as exc:
            errors += 1
            print(f"  ERROR: {exc}")
            print("-" * 72)
            continue
        except OSError as exc:
            errors += 1
            print(f"  ERROR reading file: {exc}")
            print("-" * 72)
            continue

        file_pixels = sum(analysis.pixels for analysis in analyses)
        file_total_ink = sum(analysis.total_ink for analysis in analyses)
        file_max_ink = sum(analysis.max_ink for analysis in analyses)
        file_coverage = (
            Decimal(file_total_ink) * Decimal(100) / Decimal(file_max_ink)
            if file_max_ink
            else Decimal("0")
        )

        print(f"  Pages: {pricing.page_count}")
        print(
            f"  File totals: pixels={file_pixels:,} | "
            f"total_ink={file_total_ink:,} | max_ink={file_max_ink:,} | "
            f"aggregate coverage={file_coverage:.4f}%"
        )

        for analysis, page in zip(analyses, pricing.pages, strict=True):
            print(
                f"  Page {page.page_number}: "
                f"{analysis.width}x{analysis.height} px "
                f"({analysis.pixels:,} pixels)"
            )
            print(
                f"    total_ink={analysis.total_ink:,} / max_ink={analysis.max_ink:,} "
                f"| coverage={analysis.coverage_percent:.4f}%"
            )
            print(
                f"    band={page.price_band_id} "
                f"({page.base_price_per_page_centavos} centavos) + "
                f"paper {page.paper_increase_centavos} = "
                f"{page.page_price_centavos} centavos/page"
            )

        print(
            f"  Subtotal: {pricing.subtotal_cost_centavos:,} centavos "
            f"({_pesos(pricing.subtotal_cost_centavos)})"
        )

        grand_files += 1
        grand_pages += pricing.page_count
        grand_pixels += file_pixels
        grand_total_ink += file_total_ink
        grand_max_ink += file_max_ink
        grand_centavos += pricing.subtotal_cost_centavos
        print("-" * 72)

    end = time.perf_counter()
    elapsed = end - start

    grand_coverage = (
        Decimal(grand_total_ink) * Decimal(100) / Decimal(grand_max_ink)
        if grand_max_ink
        else Decimal("0")
    )
    print("GRAND TOTAL")
    print(f"  Files priced: {grand_files} | errors: {errors}")
    print(
        f"  Pages: {grand_pages} | pixels: {grand_pixels:,} | "
        f"total_ink: {grand_total_ink:,} | max_ink: {grand_max_ink:,} | "
        f"coverage: {grand_coverage:.4f}%"
    )
    print(
        f"  Total cost: {grand_centavos:,} centavos ({_pesos(grand_centavos)})"
    )
    print(
        f"  Elapsed time: {elapsed:.4f} seconds)"
    )


if __name__ == "__main__":
    main()
