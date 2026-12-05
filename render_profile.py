"""Render the portfolio cover and a compact chart of public GitHub activity."""
import json
import subprocess
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

from PIL import Image, ImageDraw, ImageFont, ImageOps

ASSETS = Path('assets')
ASSETS.mkdir(exist_ok=True)
FONT_DIR = Path('/usr/share/fonts/truetype/dejavu')
ISLAND = 'https://raw.githubusercontent.com/xt67/portfolio-world/c34b4ecc94e458719931601829cc623b0ba84bcd/island-preview.png'


def cover():
    with urlopen(ISLAND, timeout=30) as response:
        island = Image.open(BytesIO(response.read())).convert('RGB')
    poster = Image.new('RGB', (1280, 436), '#173a37')
    art = ImageOps.fit(island.crop((305, 87, 1258, 643)), (744, 436))
    poster.paste(art, (536, 0))
    pen = ImageDraw.Draw(poster)

    def label(x, y, text, face, size, color):
        font = ImageFont.truetype(str(FONT_DIR / (face + '.ttf')), size)
        pen.text((x, y), text, fill=color, font=font, anchor='lt')

    cream, lime = '#fff5db', '#dbef9f'
    label(40, 40, 'RAYAN RAHMAN   /   XT67', 'DejaVuSansMono', 18, lime)
    label(35, 108, 'Portfolio', 'DejaVuSerif', 87, cream)
    label(37, 203, 'World', 'DejaVuSerif-Italic', 91, cream)
    pen.line((40, 331, 490, 331), fill='#57736c', width=2)
    label(40, 366, 'EXPLORE THE ISLAND', 'DejaVuSansMono', 20, lime)
    pen.line([(463, 385), (484, 364), (469, 364)], fill=lime, width=3)
    pen.line((484, 364, 484, 380), fill=lime, width=3)
    poster.save(ASSETS / 'portfolio-world.png', optimize=True)


def activity():
    query = '''query { user(login:"xt67") { contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays {
        contributionCount date } } } } } }'''
    result = subprocess.check_output(['gh', 'api', 'graphql', '-f', 'query=' + query])
    calendar = json.loads(result)['data']['user']['contributionsCollection']['contributionCalendar']
    weeks = calendar['weeks']
    totals = [sum(day['contributionCount'] for day in week['contributionDays']) for week in weeks]
    peak = max(max(totals), 1)
    total = calendar['totalContributions']
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="112" viewBox="0 0 960 112" role="img"><title>{total} contributions in the past year, grouped by week</title>',
           '<rect width="960" height="112" rx="8" fill="#172d2b"/>',
           f'<text x="23" y="53" font-family="Georgia,serif" font-size="42" fill="#fff5db">{total:,}</text>',
           '<text x="24" y="79" font-family="sans-serif" font-size="15" fill="#ccdbd0">contributions · past year</text>']
    spacing = 707 / len(weeks)
    for index, (week, value) in enumerate(zip(weeks, totals)):
        height = max(2, 56 * value / peak)
        start = week['contributionDays'][0]['date']
        fill = '#d9eba2' if value else '#52736b'
        svg.append(f'<rect x="{230 + spacing * index:.1f}" y="{81-height:.1f}" width="{spacing-3:.1f}" height="{height:.1f}" rx="2" fill="{fill}"><title>Week of {start}: {value}</title></rect>')
    svg.append('</svg>')
    (ASSETS / 'activity.svg').write_text('\n'.join(svg), encoding='utf-8')
    print(f'Rendered {len(weeks)} weeks and {total} contributions.')


if __name__ == '__main__':
    cover()
    activity()
