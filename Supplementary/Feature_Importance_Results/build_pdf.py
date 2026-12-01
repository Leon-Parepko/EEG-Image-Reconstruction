"""Собирает Feature_Importance.pdf из Feature_Importance.md.

Зависимости: markdown, weasyprint (`pip install markdown weasyprint`).
Запуск: python build_pdf.py
"""
import re
from pathlib import Path

import markdown
from weasyprint import HTML

HERE = Path(__file__).parent
SRC = HERE / "Feature_Importance.md"
OUT = HERE / "Feature_Importance.pdf"

CSS = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm;
        @bottom-center { content: counter(page) " / " counter(pages); font-size: 8pt; color: #888; } }
body { font-family: "DejaVu Sans", sans-serif; font-size: 9.5pt; line-height: 1.45; color: #222; }
h1 { font-size: 20pt; margin: 0 0 4pt; }
h2 { font-size: 15pt; margin: 20pt 0 6pt; padding-bottom: 3pt; border-bottom: 1.5pt solid #444; }
h3 { font-size: 12pt; margin: 14pt 0 5pt; color: #333; }
h4 { font-size: 10.5pt; margin: 12pt 0 4pt; padding: 3pt 6pt; background: #eef2f7;
     border-left: 3pt solid #4a6fa5; page-break-after: avoid; }
hr { display: none; }
img { max-width: 100%; display: block; margin: 4pt 0 8pt; }
@page wide { size: A4 landscape; margin: 12mm; }
.wide { page: wide; }
.wide img { width: 100%; }
pre { background: #f6f6f6; border: 0.5pt solid #ddd; padding: 5pt 7pt; font-size: 8pt;
      font-family: "DejaVu Sans Mono", monospace; page-break-inside: avoid; white-space: pre-wrap; }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 8.5pt; background: #f3f3f3; padding: 0 2pt; }
pre code { background: none; padding: 0; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0; font-size: 8.5pt; }
th, td { border: 0.5pt solid #bbb; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #eef2f7; }
blockquote { margin: 8pt 0; padding: 4pt 10pt; border-left: 3pt solid #d9a400; background: #fffbea; }
ul, ol { margin: 3pt 0; padding-left: 18pt; }
li { margin: 1pt 0; }
.key { display: inline-block; font-weight: bold; color: #fff; background: #b03a2e;
       border-radius: 2pt; padding: 0 3pt; font-size: 7.5pt; margin-right: 3pt; }
.mark { display: inline-block; color: #555; background: #e4e4e4; border-radius: 2pt;
        padding: 0 3pt; font-size: 7.5pt; margin-right: 3pt; }
.meta { font-size: 8.5pt; color: #555; margin-bottom: 10pt; }
.legend { font-size: 8.5pt; background: #f7f7f7; border: 0.5pt solid #ddd; padding: 5pt 8pt; margin-bottom: 8pt; }
"""

text = SRC.read_text(encoding="utf-8")
front, body = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S).groups()
meta = dict(re.findall(r'^(\w+): "?(.*?)"?$', front, re.M))
body = re.sub(r"<!--.*?-->", "", body, flags=re.S)  # служебная заметка для агентов

html = markdown.markdown(body, extensions=["tables", "fenced_code", "sane_lists"])
# широкую сетку топомап (рис. 5) дублируем крупно на альбомной странице
html = re.sub(
    r"(<h3>Рис\. 5 — <code>(figs/[^<]+)</code></h3>)",
    r'<div class="wide"><h3>Рис. 5 — F1 по каналам: кластеризация × класс</h3><img src="\2"></div>\1',
    html,
)

header = f"""
<div class="meta">Источник: Notion — {meta['source'].split(': ', 1)[-1]}<br>
Перенесено: {meta['exported']}</div>
<div class="legend">Первая часть — страница Notion дословно. Разделы «Содержимое рисунков»,
«Параметры прогона» и «Примечание при переносе» добавлены при переносе.</div>
"""
html = html.replace("</h1>", "</h1>" + header, 1)

doc = f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{html}</body></html>'
HTML(string=doc, base_url=str(HERE)).write_pdf(OUT)
print("written", OUT)
