from ctypes import create_string_buffer
from pathlib import Path
from urllib.parse import urlsplit

import pypdfium2 as pdfium
import pypdfium2.raw as pdf


def annotations(doc, page):
    for index in range(pdf.FPDFPage_GetAnnotCount(page)):
        note = pdf.FPDFPage_GetAnnot(page, index)
        try:
            if pdf.FPDFAnnot_GetSubtype(note) != pdf.FPDF_ANNOT_LINK:
                continue

            handle = pdf.FPDFAnnot_GetLink(note)
            action = pdf.FPDFLink_GetAction(handle)

            if not action or pdf.FPDFAction_GetType(action) != pdf.PDFACTION_URI:
                continue

            count = pdf.FPDFAction_GetURIPath(doc, action, None, 0)
            buf = create_string_buffer(count)
            pdf.FPDFAction_GetURIPath(doc, action, buf, count)
            url = buf.value.decode("utf-8")

            if urlsplit(url).scheme.lower() not in ("http", "https", "mailto"):
                continue

            rect = pdf.FS_RECTF()

            if not pdf.FPDFAnnot_GetRect(note, rect): raise ValueError

            yield (url, (rect.left, page.get_height() - rect.top, rect.right, page.get_height() - rect.bottom))
        finally:
            pdf.FPDFPage_CloseAnnot(note)


def apply_links(presentation, pdf_path):
    count = 0
    with pdfium.PdfDocument(Path(pdf_path)) as doc:
        for idx, slide in enumerate(presentation.slides):
            page = doc[idx]
            try:
                sx = presentation.slide_width / page.get_width()
                sy = presentation.slide_height / page.get_height()
                for url, (x0, y0, x1, y1) in annotations(doc, page):
                    matches = []
                    for shape in slide.shapes:
                        if not shape.has_text_frame or not shape.text.strip():
                            continue

                        x, y = shape.left / sx, shape.top / sy
                        w, h = shape.width / sx, shape.height / sy
                        span = max(0, min(x1, x + w) - max(x0, x))
                        rise = max(0, min(y1, y + h) - max(y0, y))
                        area = min(w, x1 - x0) * min(h, y1 - y0)

                        if area > 0 and span * rise / area > 0.48:
                            matches.append(shape)

                    if not matches: raise ValueError

                    for shape in matches:
                        shape.click_action.hyperlink.address = url
                    count += 1
            finally:
                page.close()

    return count
