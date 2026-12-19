from io import BytesIO

import pypdfium2 as pdfium
from PIL import Image


def _figure(base, spec):
    if set(spec) != {"pdf", "page", "box"} or not isinstance(spec["pdf"], str): raise ValueError

    number, box = spec["page"], spec["box"]

    if not isinstance(box, list) or len(box) != 4 or any(type(x) not in (int, float) or not 0 <= x <= 1 for x in box): raise ValueError

    left, top, right, bottom = box

    if left >= right or top >= bottom: raise ValueError

    with pdfium.PdfDocument(base / spec["pdf"]) as doc:
        if type(number) is not int or not 1 <= number <= len(doc): raise ValueError

        page = doc[number - 1]
        try:
            w, h = page.get_size()
            crop = (left * w, (1 - bottom) * h, (1 - right) * w, top * h)
            bitmap = page.render(crop=crop)
            try:
                return bitmap.to_pil().convert("RGB")
            finally:
                bitmap.close()
        finally:
            page.close()


def stage_asset(base, value, dest, image_provider=None):
    if isinstance(value, dict) and "pdf" in value:
        picture = _figure(base, value)
    else:
        if isinstance(value, str):
            file = base / value
        elif (
            isinstance(value, dict)
            and set(value) == {"illustration"}
            and isinstance(value["illustration"], str)
            and value["illustration"].strip()
        ):
            if image_provider is None: raise ValueError

            file = BytesIO(image_provider(value["illustration"]))
        else:
            raise ValueError

        with Image.open(file, formats=("PNG", "JPEG")) as im:
            picture = im.convert("RGBA")

    if dest.suffix.lower() != ".png" and picture.mode == "RGBA":
        rgb = Image.new("RGB", picture.size, "white")
        rgb.paste(picture, mask=picture.getchannel("A"))
        picture = rgb

    picture.info.clear()
    picture.save(dest)

    return dest
