import io
from textwrap import wrap


def _escape_pdf_text(text: str) -> str:
    cleaned = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    cleaned = "".join(ch if 32 <= ord(ch) <= 126 or ch == "\n" else " " for ch in cleaned)
    return cleaned.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap_cell(text: str, col_width_pt: float, font_size: float = 8.0) -> list[str]:
    avg_char_pt = font_size * 0.52
    usable_width = max(col_width_pt - 8.0, 24.0)
    max_chars = max(int(usable_width / avg_char_pt), 6)

    lines: list[str] = []
    for paragraph in (text or "—").replace("\r\n", "\n").split("\n"):
        wrapped = wrap(paragraph, width=max_chars) or [""]
        lines.extend(wrapped)
    return lines or ["—"]


def _format_header_extras(
    meta_lines: list[str] | None,
    admin_rows: list[tuple[str, str] | list[str] | dict] | None,
    teacher_details: dict | list[tuple[str, str] | list[str]] | str | None,
) -> list[str]:
    combined: list[str] = list(meta_lines or [])

    if admin_rows:
        for item in admin_rows:
            if isinstance(item, dict):
                label = item.get("label") or item.get("key") or item.get("field") or ""
                value = item.get("value") or ""
                combined.append(f"{label}: {value}".strip(": "))
            elif isinstance(item, (list, tuple)):
                parts = [str(p).strip() for p in item if p is not None and str(p).strip()]
                if parts:
                    combined.append(": ".join(parts[:2]))
            elif str(item).strip():
                combined.append(str(item).strip())

    if teacher_details:
        if isinstance(teacher_details, dict):
            formatted = ", ".join(
                f"{str(k).replace('_', ' ').title()}: {v}"
                for k, v in teacher_details.items()
                if v is not None and str(v).strip()
            )
            if formatted:
                combined.append(f"Teacher Details — {formatted}")
        elif isinstance(teacher_details, (list, tuple)):
            parts = []
            for entry in teacher_details:
                if isinstance(entry, (list, tuple)) and len(entry) >= 2:
                    parts.append(f"{entry[0]}: {entry[1]}")
                elif str(entry).strip():
                    parts.append(str(entry).strip())
            if parts:
                combined.append("Teacher Details — " + " | ".join(parts))
        elif str(teacher_details).strip():
            combined.append(f"Teacher Details — {str(teacher_details).strip()}")

    return combined


def build_pdf_bytes(title: str, lines: list[str], landscape: bool = False) -> bytes:
    """Generate a valid multi-page PDF document from wrapped lines."""
    page_width, page_height = (842, 595) if landscape else (595, 842)  # A4 in points
    margin_x = 36
    top_y = page_height - 44
    bottom_y = 40
    line_height = 13

    max_chars = 115 if landscape else 82
    wrapped_lines: list[str] = [title.upper(), "=" * min(len(title), max_chars), ""]
    for raw_line in lines:
        for paragraph in (raw_line or "").splitlines() or [""]:
            wrapped = wrap(paragraph, width=max_chars) or [""]
            wrapped_lines.extend(wrapped)

    pages: list[list[str]] = []
    current_page: list[str] = []
    y = top_y

    for line in wrapped_lines:
        if y < bottom_y:
            pages.append(current_page)
            current_page = []
            y = top_y
        current_page.append(line)
        y -= line_height

    if current_page or not pages:
        pages.append(current_page)

    objects: list[bytes] = []
    catalog_id = 1
    pages_id = 2
    font_id = 3

    page_obj_ids: list[int] = []
    content_obj_ids: list[int] = []
    next_id = 4

    for _ in pages:
        page_obj_ids.append(next_id)
        content_obj_ids.append(next_id + 1)
        next_id += 2

    objects.append(f"{catalog_id} 0 obj\n<< /Type /Catalog /Pages {pages_id} 0 R >>\nendobj\n".encode("latin-1"))
    kids_str = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects.append(
        f"{pages_id} 0 obj\n<< /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_ids)} >>\nendobj\n".encode("latin-1")
    )
    objects.append(
        f"{font_id} 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n".encode("latin-1")
    )

    for page_lines, pid, cid in zip(pages, page_obj_ids, content_obj_ids):
        stream_parts = ["BT", "/F1 9 Tf", f"{margin_x} {top_y} Td", f"{line_height} TL"]
        first = True
        for line in page_lines:
            escaped = _escape_pdf_text(line)
            if first:
                stream_parts.append(f"({escaped}) Tj")
                first = False
            else:
                stream_parts.append(f"T* ({escaped}) Tj")
        stream_parts.append("ET")
        stream_bytes = "\n".join(stream_parts).encode("latin-1", errors="replace")

        page_dict = (
            f"{pid} 0 obj\n"
            f"<< /Type /Page /Parent {pages_id} 0 R "
            f"/MediaBox [0 0 {page_width} {page_height}] "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> "
            f"/Contents {cid} 0 R >>\nendobj\n"
        ).encode("latin-1")

        content_obj = (
            f"{cid} 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        )
        objects.append(page_dict)
        objects.append(content_obj)

    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(buf.tell())
        buf.write(obj)

    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("latin-1"))

    buf.write(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("latin-1")
    )
    return buf.getvalue()


def build_grid_pdf_bytes(
    title: str,
    meta_lines: list[str] | None = None,
    headers: list[str] | None = None,
    rows: list[list[str]] | None = None,
    col_weights: list[float] | None = None,
    landscape: bool = True,
    admin_rows: list[tuple[str, str] | list[str] | dict] | None = None,
    teacher_details: dict | list[tuple[str, str] | list[str]] | str | None = None,
    **kwargs,
) -> bytes:
    """Render a multi-page PDF with explicit cell grid lines and variable column widths."""
    headers = list(headers or [])
    rows = list(rows or [])
    col_weights = list(col_weights or ([1.0] * len(headers)))
    effective_meta_lines = _format_header_extras(meta_lines, admin_rows, teacher_details)

    page_width, page_height = (842.0, 595.0) if landscape else (595.0, 842.0)
    margin_x = 28.0
    top_margin = 34.0
    bottom_margin = 32.0
    usable_width = page_width - (2 * margin_x)

    total_weight = sum(col_weights) or float(len(headers) or 1)
    col_widths = [usable_width * (w / total_weight) for w in col_weights]

    title_size = 12.0
    meta_size = 8.5
    header_size = 8.0
    body_size = 7.8
    line_step = 10.2
    pad_v = 4.0

    pages_ops: list[list[tuple]] = []
    current_ops: list[tuple] = []
    y = page_height - top_margin

    def start_new_page(include_header_banner: bool):
        nonlocal current_ops, y
        if current_ops:
            pages_ops.append(current_ops)
        current_ops = []
        y = page_height - top_margin

        if include_header_banner:
            current_ops.append(("text", margin_x, y, title_size, title.upper()))
            y -= 15.0
            for m in effective_meta_lines:
                for m_line in _wrap_cell(m, usable_width, meta_size):
                    current_ops.append(("text", margin_x, y, meta_size, m_line))
                    y -= 11.0
            y -= 6.0

        if headers:
            draw_table_header()

    def draw_table_header():
        nonlocal current_ops, y
        wrapped_headers = [_wrap_cell(h, w, header_size) for h, w in zip(headers, col_widths)]
        max_h_lines = max(len(c) for c in wrapped_headers)
        row_h = (max_h_lines * line_step) + (2 * pad_v)

        x = margin_x
        for w, h_lines in zip(col_widths, wrapped_headers):
            current_ops.append(("rect", x, y - row_h, w, row_h))
            ty = y - pad_v - (line_step * 0.8)
            for hl in h_lines:
                current_ops.append(("text", x + 4.0, ty, header_size, hl))
                ty -= line_step
            x += w
        y -= row_h

    start_new_page(include_header_banner=True)

    for row in rows:
        wrapped_cells = [_wrap_cell(cell, w, body_size) for cell, w in zip(row, col_widths)]
        max_lines = max(len(c) for c in wrapped_cells)
        row_h = (max_lines * line_step) + (2 * pad_v)

        if y - row_h < bottom_margin:
            start_new_page(include_header_banner=False)

        x = margin_x
        for w, cell_lines in zip(col_widths, wrapped_cells):
            current_ops.append(("rect", x, y - row_h, w, row_h))
            ty = y - pad_v - (line_step * 0.8)
            for cl in cell_lines:
                current_ops.append(("text", x + 4.0, ty, body_size, cl))
                ty -= line_step
            x += w
        y -= row_h

    if current_ops:
        pages_ops.append(current_ops)

    objects: list[bytes] = []
    catalog_id = 1
    pages_id = 2
    font_id = 3

    page_obj_ids: list[int] = []
    content_obj_ids: list[int] = []
    next_id = 4

    for _ in pages_ops:
        page_obj_ids.append(next_id)
        content_obj_ids.append(next_id + 1)
        next_id += 2

    objects.append(
        f"{catalog_id} 0 obj\n<< /Type /Catalog /Pages {pages_id} 0 R >>\nendobj\n".encode("latin-1")
    )
    kids_str = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects.append(
        f"{pages_id} 0 obj\n<< /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_ids)} >>\nendobj\n".encode("latin-1")
    )
    objects.append(
        f"{font_id} 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n".encode("latin-1")
    )

    for ops, pid, cid in zip(pages_ops, page_obj_ids, content_obj_ids):
        cmds = ["0.6 w", "0.2 0.2 0.2 RG", "0 0 0 rg"]
        for op in ops:
            if op[0] == "rect":
                _, rx, ry, rw, rh = op
                cmds.append(f"{rx:.2f} {ry:.2f} {rw:.2f} {rh:.2f} re S")
            elif op[0] == "text":
                _, tx, ty, tsize, tval = op
                escaped = _escape_pdf_text(tval)
                cmds.append(f"BT /F1 {tsize:.1f} Tf {tx:.2f} {ty:.2f} Td ({escaped}) Tj ET")

        stream_bytes = "\n".join(cmds).encode("latin-1", errors="replace")
        page_dict = (
            f"{pid} 0 obj\n"
            f"<< /Type /Page /Parent {pages_id} 0 R "
            f"/MediaBox [0 0 {page_width:.0f} {page_height:.0f}] "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> "
            f"/Contents {cid} 0 R >>\nendobj\n"
        ).encode("latin-1")
        content_obj = (
            f"{cid} 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        )
        objects.append(page_dict)
        objects.append(content_obj)

    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(buf.tell())
        buf.write(obj)

    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("latin-1"))

    buf.write(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("latin-1")
    )
    return buf.getvalue()