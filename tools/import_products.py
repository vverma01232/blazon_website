"""Rebuild products.js from the price list spreadsheet.

    python tools/import_products.py "C:\\path\\to\\PRICE LIST.xlsx"

Reads the first sheet (header row with S.No. | PRODUCT | PACK | MRP, optionally Composition) and writes
products.js next to index.html. Only the Python standard library is needed.
"""
import io
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
      'p': 'http://schemas.openxmlformats.org/package/2006/relationships'}

# Pack abbreviation -> (dosage form, filter group). Checked in order, first match wins.
FORMS = [
    (r'DRY SYP', 'Dry Syrup', 'Dry Syrups'),
    (r'SYP', 'Syrup', 'Syrups & Suspensions'),
    (r'SUSP', 'Suspension', 'Syrups & Suspensions'),
    (r'TAB', 'Tablet', 'Tablets'),
    (r'SGC', 'Softgel Capsule', 'Capsules'),
    (r'CAP', 'Capsule', 'Capsules'),
    (r'INJ', 'Injection', 'Injections'),
    (r'E/D', 'Ear Drops', 'Drops'),
    (r'DROP', 'Drops', 'Drops'),
    (r'GEL', 'Gel', 'Other Forms'),
    (r'CREAM', 'Cream', 'Other Forms'),
    (r'M\.?\s*PAINT', 'Mouth Paint', 'Other Forms'),
    (r'M\.?\s*WASH', 'Mouthwash', 'Other Forms'),
    (r'T\.?\s*PAIST', 'Toothpaste', 'Other Forms'),
    (r'SACHIT|SACHET', 'Sachet', 'Other Forms'),
]
PLURAL = {'Tablet': 'Tablets', 'Capsule': 'Capsules', 'Softgel Capsule': 'Softgel Capsules'}

# Products highlighted on the home page, in this order, with the wording used in the site design.
# Keyed by (name, form) so the right pack is picked when a name has several.
FEATURED = [
    ('BLAZLIV-500', 'Tablet', 'Antibiotic', 'Anti-Infectives', 'Time Tested & Trusted Quinolone for Polymicrobial Infections.'),
    ('BLAZOF-200', 'Tablet', 'Antibiotic', 'Anti-Infectives', 'Successful treatment against bacterial & protozoal infections.'),
    ('RAVIQ-IT', 'Capsule', 'Gastrointestinal', 'Gastrointestinal Care', 'For gastrointestinal disorders.'),
    ('PP-SAFE CAP.', 'Capsule', 'Probiotic', 'Gastrointestinal Care', 'Supports gut health and restoration of gut flora.'),
    ('BLAZNERV', 'Softgel Capsule', 'Neurological', 'Neurological Care', 'Neurological therapeutic solution.'),
    ('BLAZCAL', 'Tablet', 'Calcium Supplement', 'Nutritional Supplements', 'Calcium-based nutritional support.'),
]
# Obvious typing slips in the sheet, corrected for display.
NAME_FIXES = {'PlUS': 'PLUS', 'TOOTH PAIST': 'TOOTHPASTE', 'BHN- 24': 'BHN-24'}
COLORS = ['#1c4fa8', '#1e88c9', '#3aa845', '#2456b4', '#6a3fb5', '#e8622c', '#0f8f8a', '#c2410c', '#b4236b', '#4f6bd8']


def read_first_sheet(path):
    z = zipfile.ZipFile(path)
    shared = []
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', NS):
            shared.append(''.join(t.text or '' for t in si.iter('{%s}t' % NS['m'])))
    rels = {r.get('Id'): r.get('Target')
            for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels')).findall('p:Relationship', NS)}
    sheet = ET.fromstring(z.read('xl/workbook.xml')).find('m:sheets', NS)[0]
    target = rels[sheet.get('{%s}id' % NS['r'])]
    target = target.lstrip('/') if target.startswith('/') else 'xl/' + target
    rows = []
    for row in ET.fromstring(z.read(target)).iter('{%s}row' % NS['m']):
        cells = {}
        for c in row.findall('m:c', NS):
            col = re.match(r'[A-Z]+', c.get('r')).group()
            v = c.find('m:v', NS)
            if c.get('t') == 's' and v is not None:
                cells[col] = shared[int(v.text)]
            elif c.get('t') == 'inlineStr':
                cells[col] = ''.join(x.text or '' for x in c.iter('{%s}t' % NS['m']))
            elif v is not None:
                cells[col] = v.text
        rows.append(cells)
    return rows


def clean(text):
    return re.sub(r'\s+', ' ', text or '').strip()


def parse_pack(pack):
    """'1X10 TAB' -> ('Tablet', 'Tablets', '1 × 10 Tablets')"""
    pack = clean(pack).upper()
    for pattern, form, group in FORMS:
        m = re.search(pattern, pack)
        if m:
            size = pack[:m.start()].strip()
            size = re.sub(r'(\d)\s*X\s*(\d)', '\\1 \u00d7 \\2', size)
            size = re.sub(r'\bML\b', 'ml', size)
            size = re.sub(r'\bGM\b', 'g', size)
            label = (size + ' ' + (PLURAL.get(form, form) if '\u00d7' in size else form)).strip()
            return form, group, label
    return 'Other', 'Other', pack.title()


def slugify(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    products, slugs = [], {}
    # Columns are found by their header text, so added/reordered columns (P.T.S., P.T.R., Bonus...) are ignored.
    cols = {'serial': 'A', 'name': 'B', 'pack': 'C', 'mrp': 'G', 'composition': None}
    for row in read_first_sheet(sys.argv[1]):
        headers = {clean(v).upper(): k for k, v in row.items()}
        if 'PRODUCT' in headers:
            for key, label in (('serial', 'S.NO.'), ('name', 'PRODUCT'), ('pack', 'PACK'), ('mrp', 'MRP')):
                cols[key] = headers.get(label, cols[key])
            cols['composition'] = next((k for h, k in headers.items() if 'COMPOSITION' in h), None)
            continue
        serial, name, mrp = clean(row.get(cols['serial'])), clean(row.get(cols['name'])), row.get(cols['mrp'])
        if not serial.isdigit() or not name or mrp is None:
            continue  # header rows, blank rows and the terms & conditions block
        try:
            mrp = round(float(mrp), 2)
        except ValueError:
            continue
        for wrong, right in NAME_FIXES.items():
            name = name.replace(wrong, right)
        form, group, pack = parse_pack(row.get(cols['pack']))
        product = {'slug': slugify(name), 'name': name, 'pack': pack, 'form': form, 'group': group, 'mrp': mrp,
                   'color': COLORS[sum(map(ord, name)) % len(COLORS)]}
        composition = clean(row.get(cols['composition'])) if cols['composition'] else ''
        if composition:
            product['composition'] = composition
        products.append(product)
        slugs.setdefault(product['slug'], []).append(product)

    # Same name sold in several packs: make each slug unique
    for same in slugs.values():
        if len(same) > 1:
            for product in same:
                product['slug'] = slugify(product['name'] + ' ' + product['pack'])
    assert len({p['slug'] for p in products}) == len(products), 'duplicate slugs'

    for order, (name, form, tag, area, desc) in enumerate(FEATURED):
        match = [p for p in products if p['name'] == name and p['form'] == form]
        if match:
            match[0].update(featured=order + 1, tag=tag, area=area, desc=desc)
        else:
            print('warning: featured product not in the sheet:', name, form)

    # Photos: tools/product_images.json maps a product slug to a file in images/products/ (without .jpg)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with io.open(os.path.join(root, 'tools', 'product_images.json'), encoding='utf-8') as f:
        photos = json.load(f)
    for product in products:
        photo = photos.get(product['slug'])
        if photo and os.path.exists(os.path.join(root, 'images', 'products', photo + '.jpg')):
            product['image'] = 'images/products/' + photo + '.jpg'
    print(sum('image' in p for p in products), 'of', len(products), 'products have a photo; without:',
          [p['name'] for p in products if 'image' not in p])

    out = os.path.join(root, 'products.js')
    lines = ',\n'.join('  ' + json.dumps(p, ensure_ascii=False) for p in products)
    with io.open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('// Generated by tools/import_products.py from %s - edit the spreadsheet and re-run rather than editing here.\n'
                % os.path.basename(sys.argv[1]))
        f.write('window.BLAZON_PRODUCTS = [\n' + lines + '\n];\n')
    groups = {}
    for p in products:
        groups[p['group']] = groups.get(p['group'], 0) + 1
    print(len(products), 'products ->', out)
    print(groups)


if __name__ == '__main__':
    main()
