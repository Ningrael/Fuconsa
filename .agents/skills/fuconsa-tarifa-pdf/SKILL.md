---
name: fuconsa-tarifa-pdf
description: >-
  Busca productos y precios en la tarifa de Fuconsa (docs/tarifa-jordi.csv y
  packages/lib/data/catalog.json) y genera presupuestos/tarifas personalizadas
  en PDF A4 ligero (~140 KB) con el logotipo oficial de Fuconsa, fondo azul de
  hielo optimizado y los datos comerciales de Matías Sosa Marrazzo arriba.
  Usar siempre que el usuario pida consultar precios de la tarifa o generar un
  PDF comercial rápido con una lista de productos.
---

# Generador de Tarifas y Presupuestos PDF — Fuconsa

Esta skill automatiza la búsqueda de productos en la tarifa de Fuconsa y la generación de un PDF A4 ligero, limpio y listo para enviar por WhatsApp o correo.

> **Instalación en el repositorio Fuconsa:**
> - Guardar este archivo en `.agents/skills/fuconsa-tarifa-pdf/SKILL.md`
> - Guardar el script adjunto `generar_tarifa_pdf.py.txt` renombrado como `.agents/skills/fuconsa-tarifa-pdf/scripts/generar_tarifa_pdf.py`
> - Guardar `tarifa-jordi.csv` en `docs/tarifa-jordi.csv`
> - En Linux/macOS, cambiar `CHROME_EXE` en la línea 15 de `generar_tarifa_pdf.py` por la ruta de `google-chrome` o `chromium`.

## Fuentes de Precios
1. **Tarifa maestra de consulta:** `docs/tarifa-jordi.csv`
2. **Catálogo web normalizado (IDs y referencias adicionales):** `packages/lib/data/catalog.json`

## Flujo de Trabajo

### 1. Búsqueda y Confirmación (si el usuario pide buscar productos)
- Busca en `docs/tarifa-jordi.csv` todas las opciones que encajen con la petición del cliente.
- Si hay varias alternativas (por calibre, formato o marca), muéstralas de forma clara con su **nombre exacto en tarifa** y **precio** para que el usuario elija.
- Si un producto no existe en la tarifa, indícalo claramente.

### 2. Generación del PDF Ligero
Cuando el usuario confirme la lista y el nombre del archivo (por defecto `Tarifa Personalizada.pdf` si no indica otro):

1. Prepara un archivo JSON temporal (en el directorio `scratch/` de la sesión) con esta estructura:
   ```json
   {
     "items": [
       {
         "categoria": "Calamar limpio",
         "producto": "CALAMAR INDIO LIMPIO 10/20",
         "formato": "Entero limpio, sin tentáculo · Calibre 10/20",
         "precio": "7,90 €/kg"
       }
     ],
     "nota": "Precios expresados según tarifa vigente, sujetos a disponibilidad de stock y condiciones de entrega."
   }
   ```
2. Ejecuta el script de la skill:
   ```powershell
   python ".agents/skills/fuconsa-tarifa-pdf/scripts/generar_tarifa_pdf.py" --input "<ruta_json>" --output "docs/<Nombre>.pdf"
   ```
3. Verifica que el comando termine con código `0`, que el PDF tenga `1` página (o las mínimas necesarias si la lista es muy larga) y que pese alrededor de `140–250 KB`.
4. Entrega al usuario el enlace clicable `file://` al PDF generado.

## Estándar Visual Obligatorio
- **Cabecera superior:** Logotipo oficial de Fuconsa (`packages/lib/assets/brand/logo.png`) a la izquierda y datos del comercial arriba a la derecha (`Matías Sosa Marrazzo`, `Comercial Fuconsa`, `613 018 609`, `Sosamatias@gmail.com`), justo antes de la tabla de precios.
- **Sin títulos ni etiquetas de relleno** salvo que el usuario lo pida expresamente.
- **Fondo institucional optimizado:** `packages/lib/assets/brand/fondo-institucional.webp` pre-compuesto con velo blanco/hielo y exportado en JPEG ligero para que el PDF abra al instante.
