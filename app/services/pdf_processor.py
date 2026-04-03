def convert_pdf_to_images(pdf_bytes: bytes) -> list[dict]:
    """
    Convert each PDF page to a JPEG image at 150 DPI.
    Returns list of dicts:
    {"page_number": int, "image_bytes": bytes, "width": int, "height": int, "size_kb": float}
    """
    import fitz  # pymupdf

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    results = []
    for page_num, page in enumerate(doc, start=1):
        mat = fitz.Matrix(150 / 72, 150 / 72)  # 150 DPI
        pix = page.get_pixmap(matrix=mat)
        image_bytes = pix.tobytes("jpeg")
        results.append(
            {
                "page_number": page_num,
                "image_bytes": image_bytes,
                "width": pix.width,
                "height": pix.height,
                "size_kb": round(len(image_bytes) / 1024.0, 2),
            }
        )
    doc.close()
    return results


def calculate_avg_confidence(extracted_data: list) -> float:
    """Calculate average confidence from extracted data. Returns 0.0 if empty."""
    if not extracted_data:
        return 0.0
    scores = [item.get("confidence", 0.0) for item in extracted_data if isinstance(item, dict)]
    return sum(scores) / len(scores) if scores else 0.0
