"""Copy product photos into images/products/ at web size.

    python tools/import_images.py "C:\\path\\to\\folder of photos"

Each photo is trimmed, centred on a 900px white square and saved as
images/products/<file-name-in-lowercase-with-dashes>.jpg. Which photo belongs to which product is
listed in tools/product_images.json; run tools/import_products.py afterwards to apply it.
Needs Pillow (pip install pillow).
"""
import os
import re
import sys

from PIL import Image, ImageChops, ImageFilter, ImageOps


def square(image, size=900, margin=0.08):
    """Trim the plain studio background and centre the pack on a white square with an even margin,
    so every product card shows the whole pack at a consistent size."""
    w, h = image.size
    corners = [image.getpixel(p) for p in [(2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3), (w // 2, 2), (w // 2, h - 3)]]
    background = Image.new('RGB', image.size, max(corners, key=sum))
    diff = ImageChops.difference(image, background).convert('L').filter(ImageFilter.GaussianBlur(2))
    image = image.crop(diff.point(lambda p: 255 if p > 32 else 0).getbbox() or (0, 0, w, h))
    inner = int(size * (1 - 2 * margin))
    scale = inner / max(image.size)
    image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
    canvas = Image.new('RGB', (size, size), (255, 255, 255))
    canvas.paste(image, ((size - image.width) // 2, (size - image.height) // 2))
    return canvas


def slugify(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    source = sys.argv[1]
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'images', 'products')
    os.makedirs(out, exist_ok=True)
    count = 0
    for name in sorted(os.listdir(source)):
        stem, ext = os.path.splitext(name)
        if ext.lower() not in ('.jpg', '.jpeg', '.png', '.webp'):
            continue
        image = square(ImageOps.exif_transpose(Image.open(os.path.join(source, name))).convert('RGB'))
        target = slugify(stem) + '.jpg'
        image.save(os.path.join(out, target), quality=84, optimize=True, progressive=True)
        print('%-34s -> %-30s %dx%d' % (name, target, image.width, image.height))
        count += 1
    print(count, 'photos ->', out)


if __name__ == '__main__':
    main()
