"""Genera una tarifa comercial PDF A4 ligera con la identidad visual de Fuconsa."""

import argparse
import base64
import html
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
from PIL import Image

ROOT_DIR = pathlib.Path(__file__).resolve().parents[4]
_playwright_chrome = sorted(
    pathlib.Path.home().glob(".cache/ms-playwright/*/chrome-headless-shell-linux64/chrome-headless-shell")
)
CHROME_EXE = pathlib.Path(
    os.environ.get("CHROME_EXE")
    or shutil.which("google-chrome")
    or shutil.which("chromium")
    or shutil.which("chromium-browser")
    or (str(_playwright_chrome[-1]) if _playwright_chrome else r"C:\Program Files\Google\Chrome\Application\chrome.exe")
)
DEFAULT_NOTE = (
    "Precios expresados según tarifa vigente, sujetos a disponibilidad de stock "
    "y condiciones de entrega."
)


def encode_optimized_background(bg_path: pathlib.Path) -> str:
    """Pre-composite soft ice overlay and encode background as lightweight JPEG."""
    bg_img = Image.open(bg_path).convert("RGBA").resize((794, 1123), Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", bg_img.size, (235, 246, 254, 145))
    composited = Image.alpha_composite(bg_img, overlay).convert("RGB")
    buf = io.BytesIO()
    composited.save(buf, format="JPEG", quality=72, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def encode_optimized_logo(logo_path: pathlib.Path, target_width: int = 640) -> str:
    """Resize Fuconsa logo and encode as optimized PNG."""
    logo_img = Image.open(logo_path).convert("RGBA")
    target_height = round(logo_img.height * (target_width / logo_img.width))
    resized = logo_img.resize((target_width, target_height), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    resized.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def build_rows_html(items: list[dict]) -> str:
    """Render HTML table rows for selected products."""
    rows = []
    for item in items:
        cat = html.escape(str(item.get("categoria", "")).strip())
        prod = html.escape(str(item.get("producto", "")).strip())
        fmt = html.escape(str(item.get("formato", "")).strip())
        price = html.escape(str(item.get("precio", "")).strip())
        cat_html = f'<div class="prod-cat">{cat}</div>' if cat else ""
        rows.append(
            f"<tr><td>{cat_html}<div class=\"prod-name\">{prod}</div></td>"
            f"<td class=\"prod-fmt\">{fmt}</td>"
            f"<td class=\"prod-price\">{price}</td></tr>"
        )
    return "\n".join(rows)


def build_html(items: list[dict], note: str, bg_b64: str, logo_b64: str) -> str:
    """Build complete A4 HTML document ready for headless Chrome PDF export."""
    rows_html = build_rows_html(items)
    safe_note = html.escape(note or DEFAULT_NOTE)
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<style>
  @page {{ size: A4 portrait; margin: 0; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 210mm; min-height: 297mm;
    font-family: "Segoe UI", Arial, sans-serif; color: #102755;
    -webkit-print-color-adjust: exact; print-color-adjust: exact;
  }}
  .page {{
    position: relative; width: 210mm; min-height: 297mm;
    padding: 14mm 14mm 12mm 14mm;
    display: flex; flex-direction: column; justify-content: space-between; overflow: hidden;
  }}
  .bg-img {{
    position: fixed; inset: 0; width: 210mm; height: 297mm; object-fit: cover; z-index: 0;
  }}
  .header, .table-card, .note {{ position: relative; z-index: 1; }}
  .header {{
    display: flex; align-items: center; justify-content: space-between;
    background: #FFFFFF; border: 1px solid #C5DCEB; border-bottom: 3.5px solid #253B91;
    border-radius: 12px; padding: 6mm 8mm;
  }}
  .header img {{ height: 18mm; width: auto; object-fit: contain; }}
  .contact-top {{ text-align: right; }}
  .contact-name {{ font-size: 12pt; font-weight: 800; color: #102755; }}
  .contact-role {{
    font-size: 8.5pt; color: #0284C7; font-weight: 700; text-transform: uppercase;
    letter-spacing: 0.05em; margin: 0.5mm 0 2mm 0;
  }}
  .contact-details {{ font-size: 9.5pt; color: #102755; line-height: 1.5; font-variant-numeric: tabular-nums; }}
  .contact-details strong {{ color: #253B91; }}
  .table-card {{
    background: #FFFFFF; border: 1px solid #C5DCEB; border-radius: 12px;
    overflow: hidden; margin: 7mm 0 5mm 0; flex: 1; display: flex; flex-direction: column;
  }}
  table {{ width: 100%; border-collapse: collapse; flex: 1; }}
  thead th {{
    background: #102755; color: #FFFFFF; font-size: 8.8pt; font-weight: 700;
    text-transform: uppercase; letter-spacing: 0.06em; padding: 4mm 6mm; text-align: left;
  }}
  thead th:last-child {{ text-align: right; }}
  tbody tr {{ border-bottom: 1px solid #E5EEF7; page-break-inside: avoid; }}
  tbody tr:nth-child(even) {{ background: #F7FBFF; }}
  tbody tr:last-child {{ border-bottom: none; }}
  tbody td {{ padding: 4.5mm 6mm; vertical-align: middle; }}
  .prod-cat {{
    font-size: 8pt; font-weight: 700; text-transform: uppercase;
    letter-spacing: 0.05em; color: #0284C7; margin-bottom: 0.8mm;
  }}
  .prod-name {{ font-size: 10.8pt; font-weight: 700; color: #102755; }}
  .prod-fmt {{ font-size: 9.4pt; color: #4A608A; }}
  .prod-price {{
    text-align: right; font-size: 12.2pt; font-weight: 800; color: #102755;
    font-variant-numeric: tabular-nums; white-space: nowrap;
  }}
  .note {{
    text-align: center; font-size: 8pt; color: #364B73;
    background: #FFFFFF; border: 1px solid #C5DCEB; border-radius: 8px; padding: 2.5mm 4mm;
  }}
</style>
</head>
<body>
  <div class="page">
    <img class="bg-img" src="data:image/jpeg;base64,{bg_b64}" alt="">
    <div class="header">
      <img src="data:image/png;base64,{logo_b64}" alt="Fuconsa">
      <div class="contact-top">
        <div class="contact-name">Matías Sosa Marrazzo</div>
        <div class="contact-role">Comercial Fuconsa</div>
        <div class="contact-details">
          <div><strong>Tel / WhatsApp:</strong> 613 018 609</div>
          <div><strong>Email:</strong> Sosamatias@gmail.com</div>
        </div>
      </div>
    </div>
    <div class="table-card">
      <table>
        <thead>
          <tr><th>Producto</th><th>Formato / Detalle</th><th>Precio</th></tr>
        </thead>
        <tbody>{rows_html}</tbody>
      </table>
    </div>
    <div class="note">{safe_note}</div>
  </div>
</body>
</html>"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera PDF ligero de tarifa Fuconsa.")
    parser.add_argument("--input", required=True, help="Ruta al JSON con items y nota opcional.")
    parser.add_argument("--output", required=True, help="Ruta de salida del PDF.")
    args = parser.parse_args()

    payload = json.loads(pathlib.Path(args.input).read_text(encoding="utf-8"))
    items = payload.get("items", [])
    if not items:
        raise ValueError("El JSON no contiene elementos en 'items'.")

    bg_b64 = encode_optimized_background(ROOT_DIR / "packages/lib/assets/brand/fondo-institucional.webp")
    logo_b64 = encode_optimized_logo(ROOT_DIR / "packages/lib/assets/brand/logo.png")
    html_doc = build_html(items, payload.get("nota", DEFAULT_NOTE), bg_b64, logo_b64)

    out_pdf = pathlib.Path(args.output)
    out_pdf.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tmp:
        tmp.write(html_doc)
        tmp_path = pathlib.Path(tmp.name)

    try:
        subprocess.run(
            [
                str(CHROME_EXE),
                "--headless=new",
                "--no-sandbox",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--print-to-pdf={out_pdf}",
                tmp_path.as_uri(),
            ],
            check=True,
        )
    finally:
        tmp_path.unlink(missing_ok=True)

    pages = len(re.findall(rb"/Type\s*/Page\b", out_pdf.read_bytes()))
    print(f"OK | {out_pdf} | {out_pdf.stat().st_size} bytes | {pages} page(s)")


if __name__ == "__main__":
    main()
