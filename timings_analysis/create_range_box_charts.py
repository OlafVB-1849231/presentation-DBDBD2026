"""Create vector PDF scatterplot alternatives with embedded improvement ranges.

Run after summarize_improvement_ranges.py. Originals remain unchanged.
"""

from decimal import Decimal, ROUND_DOWN
from io import BytesIO
from pathlib import Path
import re
import csv

from summarize_improvement_ranges import seconds

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.lib.colors import HexColor

ROOT = Path(__file__).resolve().parent


def format_toward_zero(value, places=2):
    rounded = Decimal(value).quantize(Decimal(1).scaleb(-places), rounding=ROUND_DOWN)
    if rounded == 0:
        rounded = abs(rounded)
    return format(rounded, f'.{places}f').replace('.', ',')


def main():
    report = (ROOT / 'improvement_ranges.txt').read_text()
    for folder in sorted((ROOT / 'charts').iterdir()):
        source = folder / 'runtime_scatter.pdf'
        if not source.is_file():
            continue
        section = report.split('\n' + folder.name + '\n')[1].split('\n\n')[0]
        absolute = re.search(r'Absolute improvement range: ([-\d.]+) s to ([-\d.]+) s', section).groups()
        relative = re.search(r'Relative improvement range: ([-\d.]+)% to ([-\d.]+)%', section).groups()
        if folder.name == 'hashtc_to_aaj_parttc':
            # Match the plotted axes: reference on x, HashTC candidate on y.
            with (ROOT / 'timingsHashTC.csv').open(newline='') as handle:
                rows = list(csv.DictReader(handle))
            improvements = []
            for row in rows:
                reference = seconds(row['datafusion-Base-Edge-AAJ-PartTC'])
                candidate = seconds(row['datafusion-Base-Edge-HashTC'])
                if reference is not None and candidate is not None:
                    saved = reference - candidate
                    improvements.append((saved, 100 * saved / reference))
            absolute = (min(v[0] for v in improvements), max(v[0] for v in improvements))
            relative = (min(v[1] for v in improvements), max(v[1] for v in improvements))
        reader = PdfReader(source)
        assert len(reader.pages) == 1
        writer = PdfWriter()
        page = writer.add_page(reader.pages[0])
        width, height = float(page.mediabox.width), float(page.mediabox.height)
        heading = ('HashTC vs. AAJ+PartTC'
                   if folder.name == 'hashtc_to_aaj_parttc' else 'Improvement range')
        lines = [heading, f'[{format_toward_zero(absolute[0], 3)} s ; {format_toward_zero(absolute[1], 3)} s]',
                 f'[{format_toward_zero(relative[0])}% ; {format_toward_zero(relative[1])}%]']
        overlay = BytesIO()
        drawing = canvas.Canvas(overlay, pagesize=(width, height))
        box_width = max(stringWidth(line, 'Helvetica-Bold' if index == 0 else 'Helvetica', 17)
                        for index, line in enumerate(lines)) + 20
        box_height = 86
        x, y = width - box_width - 12, 65
        drawing.setFillColor(HexColor('#ffffff'))
        drawing.setStrokeColor(HexColor('#cccccc'))
        drawing.setLineWidth(0.7)
        drawing.roundRect(x, y, box_width, box_height, 5, fill=1, stroke=1)
        drawing.setFillColor(HexColor('#1c1d1a'))
        for index, line in enumerate(lines):
            drawing.setFont('Helvetica-Bold' if index == 0 else 'Helvetica', 17)
            drawing.drawString(x + 10, y + box_height - 23 - 24 * index, line)
        drawing.save()
        overlay.seek(0)
        page.merge_page(PdfReader(overlay).pages[0])
        metadata = {k: str(v) for k, v in (reader.metadata or {}).items() if v is not None}
        metadata['/Title'] = metadata.get('/Title', folder.name) + ' — embedded improvement ranges'
        writer.add_metadata(metadata)
        destination = folder / 'runtime_scatter_with_ranges.pdf'
        with destination.open('wb') as handle:
            writer.write(handle)
        output = PdfReader(destination)
        assert len(output.pages) == 1
        assert all(line in output.pages[0].extract_text() for line in lines)
        print(destination.relative_to(ROOT))


if __name__ == '__main__':
    main()
