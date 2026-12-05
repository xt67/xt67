"""Render the portfolio cover and contribution-grid artwork."""
from datetime import date
import json
import subprocess
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

from PIL import Image, ImageEnhance, ImageDraw, ImageFont, ImageOps

ASSETS = Path('assets')
ASSETS.mkdir(exist_ok=True)
FONT_DIR = Path('/usr/share/fonts/truetype/dejavu')
ISLAND = 'https://raw.githubusercontent.com/xt67/portfolio-world/c34b4ecc94e458719931601829cc623b0ba84bcd/island-preview.png'


def cover():
    with urlopen(ISLAND, timeout=30) as response:
        island = Image.open(BytesIO(response.read())).convert('RGB')
    ticket = Image.new('RGB', (1280, 236), '#ffaf78')
    art = ImageOps.fit(island.crop((325, 90, 1230, 600)), (610, 236), centering=(0.5, 0.46))
    ticket.paste(ImageEnhance.Color(art).enhance(1.3), (670, 0))
    pen = ImageDraw.Draw(ticket)
    mono = ImageFont.truetype(str(FONT_DIR / 'DejaVuSansMono-Bold.ttf'), 22)
    title = ImageFont.truetype(str(FONT_DIR / 'DejaVuSans-Bold.ttf'), 57)
    ink = '#241a30'
    pen.text((38, 36), 'EXPLORE IN 3D', font=mono, fill=ink, anchor='lt')
    pen.text((34, 109), 'Portfolio World', font=title, fill=ink, anchor='lt')
    pen.ellipse((545, 89, 629, 173), fill=ink)
    pen.line([(569, 149), (603, 115), (582, 115)], fill='#ffaf78', width=5)
    pen.line((603, 115, 603, 136), fill='#ffaf78', width=5)
    ticket.save(ASSETS / 'portfolio-world.png', optimize=True)


# Each row is a five-pixel slice of a letter, like text on a handheld display.
GLYPHS = {
    'R': ('11110','10001','10001','11110','10100','10010','10001'),
    'A': ('01110','10001','10001','11111','10001','10001','10001'),
    'Y': ('10001','10001','01010','00100','00100','00100','00100'),
    'N': ('10001','11001','11001','10101','10011','10011','10001'),
}


def snake():
    # All segments follow the same loop with a short delay. A static pose is
    # provided for image viewers that disable animation or prefer less motion.
    parts = ['<g fill="#c5ff81">']
    for i in range(8):
        x = 652 + 13 * i
        size = 13 if i < 7 else 17
        parts.append(f'<g class="segment" style="--delay:{-i * 0.2:.1f}s" transform="translate({x} 100)"><rect width="{size}" height="{size}" rx="3"/>')
        if i == 7:
            parts.append('<rect x="10" y="3" width="4" height="4" fill="#231a34"/>')
        parts.append('</g>')
    parts.append('</g>')
    return ''.join(parts)


def activity():
    query = '''query { user(login:"xt67") { contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays {
        contributionCount date } } } } } }'''
    result = subprocess.check_output(['gh', 'api', 'graphql', '-f', 'query=' + query])
    calendar = json.loads(result)['data']['user']['contributionsCollection']['contributionCalendar']
    weeks = calendar['weeks']
    total = calendar['totalContributions']
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="247" viewBox="0 0 960 247" role="img">',
           f'<title>Rayan Rahman in pixels. {total} GitHub contributions in the past year.</title>',
           '<style>@keyframes cruise{0%,100%{transform:translate(650px,82px)}40%{transform:translate(874px,82px)}50%{transform:translate(874px,138px)}90%{transform:translate(650px,138px)}} @media (prefers-reduced-motion:no-preference){.segment{animation:cruise 8s linear infinite;animation-delay:var(--delay)}}</style>',
           '<rect width="960" height="247" rx="9" fill="#20172e"/>',
           '<g font-family="monospace" font-size="18" fill="#dfc9ff"><text x="27" y="33">XT67 / RAYAN RAHMAN</text></g>']
    cells = {}
    for column, week in enumerate(weeks):
        for day in week['contributionDays']:
            row = (date.fromisoformat(day['date']).weekday() + 1) % 7
            cells[column, row] = day['contributionCount']
    pitch = min(17, 906 / len(weeks))
    letters = {}
    colors = ['#ffb780', '#ff9fa5', '#f2a1e4', '#d6a7ff', '#bda9ff']
    for index, letter in enumerate('RAYAN'):
        for row, bits in enumerate(GLYPHS[letter]):
            for col, bit in enumerate(bits):
                if bit == '1':
                    letters[2 + index * 6 + col, row] = colors[index]
    for col in range(len(weeks)):
        for row in range(7):
            count = cells.get((col, row), 0)
            background = ['#342641','#493353','#63456b','#805982'][min(count, 3)]
            fill = letters.get((col, row), background)
            svg.append(f'<rect x="{27+col*pitch:.1f}" y="{54+row*17}" width="14" height="14" rx="2" fill="{fill}"/>')
    svg.extend([snake(), '<path d="M790 112h8v-5h5v7h7v11h-5v4h-11v-4h-4z" fill="#ff978e"/>',
                '<path d="M799 109v-4h8v4z" fill="#c5ff81"/>',
                '<path d="M27 192h906" stroke="#594166"/>',
                f'<text x="27" y="225" font-family="sans-serif" font-size="21" fill="#f9edff">{total:,} contributions · past year</text>',
                '<text x="933" y="225" text-anchor="end" font-family="monospace" font-size="19" fill="#c5ff81">NEUROSNAKE ↗</text></svg>'])
    (ASSETS / 'activity.svg').write_text('\n'.join(svg), encoding='utf-8')
    print(f'Rendered {len(weeks)} weeks and {total} contributions.')


if __name__ == '__main__':
    cover()
    activity()
