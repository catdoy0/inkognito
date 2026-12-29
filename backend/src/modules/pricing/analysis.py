from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from io import BytesIO

import pymupdf
from PIL import Image, ImageOps, ImageStat, UnidentifiedImageError

from src.config import MAX_IMAGE_PIXELS, PRICING_DPI, PRICING_MAX_PAGES
from src.models.enums import ColorMode

from .errors import (
    InvalidFileError,
    PageLimitExceededError,
    PricingValidationError,
    UnsupportedFileError,
)

_COVERAGE_QUANTUM = Decimal("0.0001")
_SUPPORTED_IMAGE_FORMATS = {"PNG", "JPEG"}


@dataclass(frozen=True)
class PageAnalysis:
    width: int
    height: int
    pixels: int
    total_ink: int
    max_ink: int
    coverage_percent: Decimal


def _prepare_image(image: Image.Image) -> Image.Image:
    """Apply EXIF orientation and flatten transparency onto a white page."""
    image = ImageOps.exif_transpose(image)

    if image.mode == "CMYK":
        return image

    has_alpha = image.mode in {"RGBA", "LA", "PA"} or (
        image.mode == "P" and "transparency" in image.info
    )
    if has_alpha:
        rgba = image.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.getchannel("A"))
        return background

    if image.mode in {"RGB", "L"}:
        return image
    return image.convert("RGB")


def calculate_image_stats(image: Image.Image, color_mode: ColorMode) -> PageAnalysis:
    """
    Return ink statistics for one rendered page/image.

    B&W: total_ink = sum(255 - L), max_ink = pixels * 255
    Color: total_ink = sum(C + M + Y + K), max_ink = pixels * 4 * 255
    """
    prepared = _prepare_image(image)
    width, height = prepared.size
    pixels = width * height
    if pixels <= 0:
        return PageAnalysis(
            width=width,
            height=height,
            pixels=0,
            total_ink=0,
            max_ink=0,
            coverage_percent=Decimal("0.0000"),
        )

    if color_mode is ColorMode.BLACK_AND_WHITE:
        grayscale = prepared.convert("L")
        luminance_sum = ImageStat.Stat(grayscale).sum[0]
        total_ink = pixels * 255 - luminance_sum
        max_ink = pixels * 255
    else:
        cmyk = prepared if prepared.mode == "CMYK" else prepared.convert("CMYK")
        channel_sums = ImageStat.Stat(cmyk).sum
        total_ink = sum(channel_sums)
        max_ink = pixels * 4 * 255

    coverage = Decimal(total_ink) * Decimal(100) / Decimal(max_ink)
    coverage = coverage.quantize(_COVERAGE_QUANTUM, rounding=ROUND_HALF_UP)
    return PageAnalysis(
        width=width,
        height=height,
        pixels=pixels,
        total_ink=total_ink,
        max_ink=max_ink,
        coverage_percent=coverage,
    )


def calculate_image_coverage(image: Image.Image, color_mode: ColorMode) -> Decimal:
    """Return the ink coverage percentage of one rendered page/image."""
    return calculate_image_stats(image, color_mode).coverage_percent


def _analyze_image_bytes(data: bytes, color_mode: ColorMode) -> list[PageAnalysis]:
    try:
        with Image.open(BytesIO(data)) as image:
            if image.format not in _SUPPORTED_IMAGE_FORMATS:
                raise UnsupportedFileError(
                    "Only PDF, PNG, and JPEG files are supported"
                )
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise InvalidFileError(
                    f"Image exceeds the {MAX_IMAGE_PIXELS} pixel limit"
                )
            image.load()
            analysis = calculate_image_stats(image, color_mode)
    except UnsupportedFileError:
        raise
    except Image.DecompressionBombError as exc:
        raise InvalidFileError("Image dimensions are too large") from exc
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise InvalidFileError("Could not read image file") from exc

    return [analysis]


def analyze_pdf_page_stats(
    data: bytes,
    color_mode: ColorMode,
    *,
    dpi: int = PRICING_DPI,
    max_pages: int = PRICING_MAX_PAGES,
) -> list[PageAnalysis]:
    if dpi <= 0:
        raise PricingValidationError("dpi must be a positive integer")
    if max_pages <= 0:
        raise PricingValidationError("max_pages must be a positive integer")

    try:
        document = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise InvalidFileError("Could not read PDF file") from exc

    try:
        if document.needs_pass:
            raise InvalidFileError("Encrypted PDFs are not supported")
        if document.page_count == 0:
            raise InvalidFileError("PDF contains no pages")
        if document.page_count > max_pages:
            raise PageLimitExceededError(
                f"PDF has {document.page_count} pages; maximum allowed is {max_pages}"
            )

        analyses: list[PageAnalysis] = []
        for page in document:
            try:
                pixmap = page.get_pixmap(
                    dpi=dpi,
                    colorspace=pymupdf.csRGB,
                    alpha=False,
                )
                image = Image.frombytes(
                    "RGB",
                    (pixmap.width, pixmap.height),
                    pixmap.samples,
                )
            except Exception as exc:
                raise InvalidFileError("Could not render PDF page") from exc
            analyses.append(calculate_image_stats(image, color_mode))
        return analyses
    finally:
        document.close()


def analyze_pdf_bytes(
    data: bytes,
    color_mode: ColorMode,
    *,
    dpi: int = PRICING_DPI,
    max_pages: int = PRICING_MAX_PAGES,
) -> list[Decimal]:
    return [
        analysis.coverage_percent
        for analysis in analyze_pdf_page_stats(
            data,
            color_mode,
            dpi=dpi,
            max_pages=max_pages,
        )
    ]


def analyze_file_page_stats(
    data: bytes,
    color_mode: ColorMode,
    *,
    dpi: int = PRICING_DPI,
    max_pages: int = PRICING_MAX_PAGES,
) -> list[PageAnalysis]:
    """
    Analyze a PDF, PNG, or JPEG file and return detailed stats per page.
    """
    if not data:
        raise InvalidFileError("File is empty")

    if b"%PDF-" in data[:1024]:
        return analyze_pdf_page_stats(
            data,
            color_mode,
            dpi=dpi,
            max_pages=max_pages,
        )

    return _analyze_image_bytes(data, color_mode)


def analyze_file_bytes(
    data: bytes,
    color_mode: ColorMode,
    *,
    dpi: int = PRICING_DPI,
    max_pages: int = PRICING_MAX_PAGES,
) -> list[Decimal]:
    """
    Analyze a PDF, PNG, or JPEG file and return one coverage percentage per page.
    """
    return [
        analysis.coverage_percent
        for analysis in analyze_file_page_stats(
            data,
            color_mode,
            dpi=dpi,
            max_pages=max_pages,
        )
    ]
