"""
fastpdf.core - Fast, 1-line PDF formatting, watermarking, watermark removal,
merging, splitting, compression, encryption, and conversion toolkit.
Built on pypdf, reportlab, and Pillow.
"""
import io
import os
from typing import List, Optional, Union, Dict, Any
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ContentStream, NameObject, TextStringObject, ByteStringObject
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.colors import HexColor
from PIL import Image


def _make_overlay(width: float, height: float, draw_fn) -> PdfReader:
    """Creates a single-page PDF overlay in memory using ReportLab."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(width, height))
    draw_fn(c, width, height)
    c.save()
    buf.seek(0)
    return PdfReader(buf)


def watermark(
    input_pdf: str,
    output_pdf: str,
    text: str = "CONFIDENTIAL",
    opacity: float = 0.25,
    angle: float = 45,
    font_size: int = 42,
    color: str = "#888888",
) -> str:
    """Adds a diagonal text watermark across every page of a PDF."""
    reader = PdfReader(input_pdf)
    writer = PdfWriter()

    for page in reader.pages:
        w = float(page.mediabox.width)
        h = float(page.mediabox.height)

        def _draw(c, pw, ph):
            c.saveState()
            c.setFillColor(HexColor(color))
            c.setFillAlpha(opacity)
            c.setFont("Helvetica-Bold", font_size)
            c.translate(pw / 2, ph / 2)
            c.rotate(angle)
            c.drawCentredString(0, 0, text)
            c.restoreState()

        overlay = _make_overlay(w, h, _draw)
        page.merge_page(overlay.pages[0])
        writer.add_page(page)

    with open(output_pdf, "wb") as f:
        writer.write(f)
    return output_pdf


def image_watermark(
    input_pdf: str,
    output_pdf: str,
    image_path: str,
    opacity: float = 0.25,
    scale: float = 0.35,
) -> str:
    """Stamps a centered image/logo watermark onto every page of a PDF."""
    reader = PdfReader(input_pdf)
    writer = PdfWriter()

    with Image.open(image_path) as img:
        img_w, img_h = img.size

    for page in reader.pages:
        w = float(page.mediabox.width)
        h = float(page.mediabox.height)
        target_w = w * scale
        target_h = target_w * (img_h / max(img_w, 1))

        def _draw(c, pw, ph):
            c.saveState()
            c.setFillAlpha(opacity)
            c.drawImage(
                image_path,
                (pw - target_w) / 2,
                (ph - target_h) / 2,
                width=target_w,
                height=target_h,
                mask="auto",
            )
            c.restoreState()

        overlay = _make_overlay(w, h, _draw)
        page.merge_page(overlay.pages[0])
        writer.add_page(page)

    with open(output_pdf, "wb") as f:
        writer.write(f)
    return output_pdf


def remove_watermark(
    input_pdf: str,
    output_pdf: str,
    target_text: Optional[str] = None,
) -> str:
    """
    Removes common watermarks from a PDF:
      1. Removes /Watermark annotations & stamp annotations.
      2. Strips /Artifact /Watermark blocks and Form XObjects named like watermark/stamp.
      3. If `target_text` is provided, strips matching text operators from content streams.
    """
    reader = PdfReader(input_pdf)
    writer = PdfWriter()

    for page in reader.pages:
        # 1. Remove Watermark / Stamp annotations
        if "/Annots" in page:
            annots = page["/Annots"]
            cleaned_annots = []
            for a in annots:
                obj = a.get_object()
                subtype = str(obj.get("/Subtype", ""))
                if subtype in ("/Watermark", "/Stamp"):
                    continue
                cleaned_annots.append(a)
            if cleaned_annots:
                page[NameObject("/Annots")] = cleaned_annots
            else:
                del page[NameObject("/Annots")]

        # 2. Remove Form XObjects with watermark-like names
        if "/Resources" in page and "/XObject" in page["/Resources"]:
            xobjs = page["/Resources"]["/XObject"]
            for key in list(xobjs.keys()):
                if any(k in key.lower() for k in ("watermark", "wm", "stamp", "bg")):
                    del xobjs[key]

        # 3. Strip target text or watermark artifact operators from content stream
        if target_text:
            content = ContentStream(page.get_contents(), reader)
            new_ops = []
            for operands, operator in content.operations:
                if operator in (b"Tj", b"TJ", b"'", b'"'):
                    joined = "".join(
                        str(op) for op in operands if isinstance(op, (TextStringObject, ByteStringObject))
                    )
                    if target_text.lower() in joined.lower():
                        continue
                new_ops.append((operands, operator))
            content.operations = new_ops
            page[NameObject("/Contents")] = content

        writer.add_page(page)

    with open(output_pdf, "wb") as f:
        writer.write(f)
    return output_pdf


def page_numbers(
    input_pdf: str,
    output_pdf: str,
    position: str = "bottom-right",
    font_size: int = 10,
    prefix: str = "Page ",
) -> str:
    """Adds page numbers (e.g. 'Page 1 / 5') to every page."""
    reader = PdfReader(input_pdf)
    writer = PdfWriter()
    total = len(reader.pages)

    for idx, page in enumerate(reader.pages, start=1):
        w = float(page.mediabox.width)
        h = float(page.mediabox.height)
        label = f"{prefix}{idx} / {total}"

        def _draw(c, pw, ph, text=label):
            c.setFont("Helvetica", font_size)
            c.setFillColor(HexColor("#444444"))
            if position == "bottom-center":
                c.drawCentredString(pw / 2, 20, text)
            elif position == "bottom-left":
                c.drawString(28, 20, text)
            elif position == "top-right":
                c.drawRightString(pw - 28, ph - 24, text)
            else:
                c.drawRightString(pw - 28, 20, text)

        overlay = _make_overlay(w, h, _draw)
        page.merge_page(overlay.pages[0])
        writer.add_page(page)

    with open(output_pdf, "wb") as f:
        writer.write(f)
    return output_pdf


def header_footer(
    input_pdf: str,
    output_pdf: str,
    header: str = "",
    footer: str = "",
    font_size: int = 10,
) -> str:
    """Adds formatted header and/or footer text to every page."""
    reader = PdfReader(input_pdf)
    writer = PdfWriter()

    for page in reader.pages:
        w = float(page.mediabox.width)
        h = float(page.mediabox.height)

        def _draw(c, pw, ph):
            c.setFont("Helvetica", font_size)
            c.setFillColor(HexColor("#555555"))
            if header:
                c.drawCentredString(pw / 2, ph - 24, header)
            if footer:
                c.drawCentredString(pw / 2, 18, footer)

        overlay = _make_overlay(w, h, _draw)
        page.merge_page(overlay.pages[0])
        writer.add_page(page)

    with open(output_pdf, "wb") as f:
        writer.write(f)
    return output_pdf


def merge(pdf_list: List[str], output_pdf: str) -> str:
    """Merges multiple PDF files into one."""
    writer = PdfWriter()
    for path in pdf_list:
        writer.append(path)
    with open(output_pdf, "wb") as f:
        writer.write(f)
    return output_pdf


def split(input_pdf: str, start_page: int, end_page: int, output_pdf: str) -> str:
    """Extracts pages [start_page..end_page] (1-indexed inclusive) into a new PDF."""
    reader = PdfReader(input_pdf)
    writer = PdfWriter()
    total = len(reader.pages)
    s = max(1, start_page) - 1
    e = min(total, end_page)
    for i in range(s, e):
        writer.add_page(reader.pages[i])
    with open(output_pdf, "wb") as f:
        writer.write(f)
    return output_pdf


def rotate(input_pdf: str, output_pdf: str, angle: int = 90) -> str:
    """Rotates all pages by `angle` degrees (90, 180, 270)."""
    reader = PdfReader(input_pdf)
    writer = PdfWriter()
    for page in reader.pages:
        page.rotate(angle)
        writer.add_page(page)
    with open(output_pdf, "wb") as f:
        writer.write(f)
    return output_pdf


def compress(input_pdf: str, output_pdf: str) -> str:
    """Compresses PDF content streams and removes duplicate objects."""
    reader = PdfReader(input_pdf)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    for page in writer.pages:
        page.compress_content_streams()
    writer.compress_identical_objects(remove_identicals=True, remove_orphans=True)
    with open(output_pdf, "wb") as f:
        writer.write(f)
    return output_pdf


def lock(input_pdf: str, output_pdf: str, password: str) -> str:
    """Encrypts a PDF with a password."""
    reader = PdfReader(input_pdf)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    writer.encrypt(password)
    with open(output_pdf, "wb") as f:
        writer.write(f)
    return output_pdf


def unlock(input_pdf: str, output_pdf: str, password: str) -> str:
    """Decrypts a password-protected PDF."""
    reader = PdfReader(input_pdf)
    if reader.is_encrypted:
        reader.decrypt(password)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    with open(output_pdf, "wb") as f:
        writer.write(f)
    return output_pdf


def extract_text(input_pdf: str) -> str:
    """Extracts all text from a PDF."""
    reader = PdfReader(input_pdf)
    return "\n\n".join(page.extract_text() or "" for page in reader.pages).strip()


def info(input_pdf: str) -> Dict[str, Any]:
    """Returns metadata and stats about a PDF file."""
    reader = PdfReader(input_pdf)
    meta = reader.metadata or {}
    size_kb = round(os.path.getsize(input_pdf) / 1024, 2) if os.path.exists(input_pdf) else 0
    return {
        "pages": len(reader.pages),
        "encrypted": reader.is_encrypted,
        "title": str(meta.get("/Title", "N/A")),
        "author": str(meta.get("/Author", "N/A")),
        "size_kb": size_kb,
    }


def text_to_pdf(text: str, output_pdf: str, title: str = "", page_size: str = "A4") -> str:
    """Formats plain text into a clean PDF document."""
    psize = LETTER if page_size.upper() == "LETTER" else A4
    c = canvas.Canvas(output_pdf, pagesize=psize)
    w, h = psize
    y = h - 50

    if title:
        c.setFont("Helvetica-Bold", 16)
        c.drawString(45, y, title)
        y -= 30

    c.setFont("Helvetica", 11)
    for line in text.splitlines():
        if y < 45:
            c.showPage()
            c.setFont("Helvetica", 11)
            y = h - 50
        c.drawString(45, y, line[:95])
        y -= 16
    c.save()
    return output_pdf


def images_to_pdf(image_paths: List[str], output_pdf: str) -> str:
    """Converts one or more images into a single PDF."""
    imgs = [Image.open(p).convert("RGB") for p in image_paths]
    if not imgs:
        raise ValueError("No images provided")
    first, rest = imgs[0], imgs[1:]
    first.save(output_pdf, save_all=True, append_images=rest)
    for im in imgs:
        im.close()
    return output_pdf


class FastPDF:
    """Convenience namespace class for all fastpdf operations."""
    watermark = staticmethod(watermark)
    image_watermark = staticmethod(image_watermark)
    remove_watermark = staticmethod(remove_watermark)
    page_numbers = staticmethod(page_numbers)
    header_footer = staticmethod(header_footer)
    merge = staticmethod(merge)
    split = staticmethod(split)
    rotate = staticmethod(rotate)
    compress = staticmethod(compress)
    lock = staticmethod(lock)
    unlock = staticmethod(unlock)
    extract_text = staticmethod(extract_text)
    info = staticmethod(info)
    text_to_pdf = staticmethod(text_to_pdf)
    images_to_pdf = staticmethod(images_to_pdf)
