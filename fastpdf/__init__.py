"""
fastpdf - Ultra-fast 1-line PDF formatting, watermarking, watermark removal,
merging, splitting, compression, encryption, and conversion toolkit.
"""
from .core import (
    FastPDF,
    watermark,
    image_watermark,
    remove_watermark,
    page_numbers,
    header_footer,
    merge,
    split,
    rotate,
    compress,
    lock,
    unlock,
    extract_text,
    info,
    text_to_pdf,
    images_to_pdf,
)

__all__ = [
    "FastPDF",
    "watermark",
    "image_watermark",
    "remove_watermark",
    "page_numbers",
    "header_footer",
    "merge",
    "split",
    "rotate",
    "compress",
    "lock",
    "unlock",
    "extract_text",
    "info",
    "text_to_pdf",
    "images_to_pdf",
]
