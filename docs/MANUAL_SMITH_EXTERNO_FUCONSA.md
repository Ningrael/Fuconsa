# Manual Operativo Completo — Catálogo Comercial Fuconsa (Para Agente Smith Externo)

> **Destinatario:** Agente **Smith** operando **fuera de la VPS** (máquina local, contenedor externo u otro servidor).  
> **Propietario / Contacto Comercial:** Matías Sosa Marrazzo · Tel/WhatsApp `+34 613 018 609` · Email `sosamatias@gmail.com`  
> **Repositorio Oficial (GitHub):** `https://github.com/Ningrael/Fuconsa` *(público, rama de producción `main` y rama de integración `development`)*  
> **Producción en vivo (VPS):** `http://173.249.14.107/catalogo/` *(alias: `http://173.249.14.107/fuconsa`)*  
> **Estado actual verificado del catálogo:** **640 productos activos** (**411** con fotografía WebP verificada).

---

## 1. Arquitectura y Cómo Funciona el Sistema

El proyecto es un monorepo Node.js (ESM) con tres piezas y **una única fuente de verdad (SSOT)**:

- **`packages/lib` (SSOT — Fuente Única de Verdad):**
  - `packages/lib/data/catalog.json` → **Archivo maestro del catálogo.** Toda alta, baja, cambio de precio, nombre, formato, foto o categoría se hace **EXCLUSIVAMENTE aquí**.
  - `packages/lib/assets/products/` → Fotografías de productos en formato `.webp` (recomendado `640×480`).
  - `packages/lib/assets/brands/` → Logotipos oficiales de marcas (`.svg` / `.png`).
  - `packages/lib/assets/brand/` → Logotipo oficial de Fuconsa (`logo.png`), fondo institucional (`fondo-institucional.webp`) y placeholder (`placeholder-product.svg`).
  - `packages/lib/src/` → Esquemas Zod (`productSchema.js`), sectores (`sectors.js`), diccionario trilingüe `es`/`ca`/`en`, formateadores y paginación A4.
- **`apps/api` (Backend solo lectura):**
  - Puerto interno `4000` (en VPS detrás de Nginx en puerto `3000` local y puerto `80` público bajo `/catalogo/`).
  - **IMPORTANTE:** La API solo acepta peticiones `GET` y `OPTIONS` (`/api/health`, `/api/catalog`, `/api/contact`, `/assets/*`). **No existen endpoints HTTP para escribir o modificar productos.**
  - `catalogRepository.js` lee `packages/lib/data/catalog.json` **directamente del disco en cada petición** (sin caché en memoria).
- **`apps/web` (Frontend React + Vite):**
  - Interfaz interactiva trilingüe (`ES | CA | EN`, español por defecto) y generador de hojas A4 / PDF comerciales.
- **Despliegue en VPS (`/opt/fuconsa` en `173.249.14.107`):**
  - Docker Compose (`fuconsa_api` + `fuconsa_web`) gestionado por `systemd` (`fuconsa.service`).
  - **Volúmenes en caliente:** `docker-compose.yml` monta `./packages/lib/data:/app/packages/lib/data:ro` y `./packages/lib/assets:/app/packages/lib/assets:ro` dentro de `fuconsa_api`.
  - Consecuencia clave: en cuanto se actualiza `/opt/fuconsa/packages/lib/data/catalog.json` o `/opt/fuconsa/packages/lib/assets/products/` en la VPS, **el cambio se refleja al instante en producción sin recompilar Docker**.

---

## 2. Accesos y Claves Necesarias (Checklist de Alta para Smith Externo)

Como este agente Smith **no vive dentro de la VPS**, necesita las credenciales que **Matías** debe entregarle por canal seguro (nunca hardcodearlas en el repositorio ni en el código fuente):

1. **Acceso de escritura a GitHub (`Ningrael/Fuconsa`):**
   - **Lectura/Clonado:** El repositorio es público (`https://github.com/Ningrael/Fuconsa.git`).
   - **Escritura (`git push`):** Requiere un **Fine-Grained Personal Access Token (PAT)** de GitHub generado por Matías con permisos **únicamente** sobre el repositorio `Ningrael/Fuconsa` (`Contents: Read and write`, `Pull requests: Read and write`), o una **Deploy Key SSH con permiso de escritura**.
   - **Cómo generarlo (instrucción para Matías):** GitHub → *Settings* → *Developer settings* → *Personal access tokens* → *Fine-grained tokens* → *Generate new token* → *Only select repositories: `Ningrael/Fuconsa`* → *Repository permissions → Contents: Read and write*.
   - **Configuración recomendada en el entorno de Smith (usando variable de entorno, nunca en disco sin proteger):**
     ```bash
     export GITHUB_TOKEN="<PEGA_AQUI_EL_FINE_GRAINED_PAT>"
     git clone https://github.com/Ningrael/Fuconsa.git
     cd Fuconsa
     git remote set-url origin "https://x-access-token:${GITHUB_TOKEN}@github.com/Ningrael/Fuconsa.git"
     ```

2. **Acceso SSH a la VPS de Producción (`173.249.14.107`) — para aplicar cambios en vivo:**
   - **Host:** `173.249.14.107`
   - **Ruta del proyecto en VPS:** `/opt/fuconsa`
   - **Credenciales que debe facilitar Matías:**
     - `VPS_USER`: `<usuario SSH, p. ej. root u otro usuario con acceso a /opt/fuconsa y docker>`
     - `VPS_PORT`: `<puerto SSH, por defecto 22>`
     - `VPS_SSH_KEY` o contraseña SSH: `<clave privada dedicada para este agente Smith (recomendado) o contraseña>`
   - **Verificación de acceso SSH desde Smith:**
     ```bash
     ssh -p "${VPS_PORT:-22}" "${VPS_USER}@173.249.14.107" "cd /opt/fuconsa && ls -la packages/lib/data/catalog.json && curl -fsS http://localhost:3000/api/health"
     ```

> **Si Smith solo recibe acceso a GitHub (sin SSH a la VPS):** puede editar, validar con tests y subir los cambios a GitHub (`main` o PR a `development`/`main`), y luego Matías o el Smith residente en la VPS ejecuta `cd /opt/fuconsa && bash scripts/deploy/deploy-vps.sh` para bajar los cambios a producción.

---

## 3. Flujos de Trabajo para Modificar el Catálogo

### Flujo A (Recomendado — Vía GitHub + Sincronización en VPS)
Mantiene GitHub y la VPS 100% sincronizados y con historial limpio:

```bash
# 1. Actualizar copia local desde GitHub
git checkout main
git pull origin main

# 2. Editar packages/lib/data/catalog.json (y añadir .webp en packages/lib/assets/products/ si aplica)

# 3. Validar obligatoriamente la integridad del catálogo (y preferiblemente toda la suite)
npm run test:lib
# O suite completa:
npm test

# 4. Confirmar y subir a GitHub
git add packages/lib/data/catalog.json packages/lib/assets/
git commit -m "chore(catalog): <descripción clara del cambio>"
git push origin main
```

**Publicar el cambio en la VPS (si Smith tiene acceso SSH):**
- Si solo cambiaron `catalog.json` y/o fotos en `packages/lib/assets/` (sin tocar código React/API), **NO hace falta recompilar Docker**:
  ```bash
  ssh -p "${VPS_PORT:-22}" "${VPS_USER}@173.249.14.107" "cd /opt/fuconsa && git pull origin main && npm run test:lib && curl -fsS http://localhost:3000/api/health"
  ```
- Si también se modificó código fuente (`apps/web`, `apps/api`, `packages/lib/src`, `nginx.conf` o `docker-compose.yml`), ejecutar el despliegue completo:
  ```bash
  ssh -p "${VPS_PORT:-22}" "${VPS_USER}@173.249.14.107" "cd /opt/fuconsa && bash scripts/deploy/deploy-vps.sh"
  ```

> **Nota sobre `deploy-vps.sh`:** El script hace `git stash push` de `catalog.json` y `assets/` antes de `git pull origin main` y luego `git stash pop`. Si antes hubo ediciones locales en la VPS no commiteadas, verifica que no haya conflictos tras el `pull`.

### Flujo B (Cambio Urgente en Caliente Directo en la VPS vía SSH/SFTP)
Si necesitas reflejar un cambio de precio o producto en segundos directamente en producción:

1. Sube la foto (si aplica) por `scp` a `/opt/fuconsa/packages/lib/assets/products/<archivo>.webp`.
2. Edita `/opt/fuconsa/packages/lib/data/catalog.json` (haz copia de seguridad previa: `cp catalog.json catalog.json.bak`).
3. Valida en la VPS:
   ```bash
   cd /opt/fuconsa
   npm run test:lib
   curl -fsS http://localhost:3000/api/health
   ```
4. **Regla de oro anti-divergencia:** Tras verificar en producción (`http://173.249.14.107/catalogo/`), **replica y commitea el mismo cambio en GitHub** para que el repositorio nunca quede desfasado respecto a la VPS.

---

## 4. Contrato Estricto de `packages/lib/data/catalog.json`

`packages/lib/data/catalog.json` es un array JSON `[ { ... }, ... ]`. Cada producto debe cumplir **todas** las reglas verificadas por `packages/lib/src/schemas/productSchema.js` y `packages/lib/test/catalogData.test.js`:

### 4.1 Ejemplo de Objeto Válido

```json
{
  "id": "fripozo-tequenos-12x1kg",
  "channel": "horeca",
  "sector": "horeca",
  "section": "Platos precocinados",
  "brand": "Fripozo",
  "name": {
    "es": "TEQUEÑOS",
    "ca": "TEQUEÑOS",
    "en": "TEQUEÑOS"
  },
  "format": "12x1kg",
  "unitPrice": 9.95,
  "boxPrice": null,
  "priceText": "9.95 €",
  "hasPhoto": true,
  "imagePath": "/assets/products/tequenos-30g.webp"
}
```

### 4.2 Reglas Obligatorias Campo por Campo

1. **`id`** (`string`, obligatorio, único, sin espacios):
   - Minúsculas separadas por guiones: `marca-nombre-formato` (ej. `"fuconsa-calamar-indio-10-20-1kg"`).
2. **`channel`** (`string`, obligatorio):
   - Solo acepta `"horeca"` o `"supermercados"`.
   - Usa `"horeca"` cuando `sector` sea `"horeca"`, `"latinos"` o `"acai"`.
   - Usa `"supermercados"` cuando `sector` sea `"supermercados"`.
3. **`sector`** (`string`, obligatorio — 4 pestañas principales):
   - `"horeca"` *(260 productos actuales)*
   - `"supermercados"` *(279 productos actuales)*
   - `"latinos"` *(70 productos actuales)*
   - `"acai"` *(31 productos actuales — exclusivo para Polpa Norte; no mezclar en Horeca)*
4. **`section`** (`string`, obligatorio — subcategoría exacta dentro del sector):
   - Si `sector === "horeca"`:
     - `"Pescado y marisco"` *(122)*
     - `"Verduras"` *(71)*
     - `"Frutas y purés"` *(14)*
     - `"Platos precocinados"` *(53)*
   - Si `sector === "supermercados"`:
     - `"Ben & Jerry's"` *(15)*
     - `"Buitoni"` *(16)*
     - `"Delfín"` *(14)*
     - `"Dr. Oetker"` *(33)*
     - `"Frigo"` *(26)*
     - `"Fripozo"` *(61)*
     - `"Häagen-Dazs"` *(13)*
     - `"JV"` *(9)*
     - `"Maheso"` *(32)*
     - `"Nestlé"` *(60)*
     - *(Nota: `sectors.js` también contempla `"Productos latinos"` si procediera, pero los productos latinos van normalmente en `sector: "latinos"`).*
   - Si `sector === "latinos"`:
     - `"Productos latinos"` *(70)*
   - Si `sector === "acai"`:
     - `"Açaí"` *(31)*
5. **`brand`** (`string`, obligatorio):
   - Nombre de la marca comercial (ej. `"Fuconsa"`, `"Fripozo"`, `"Maheso"`, `"Dr. Oetker"`, `"Buitoni"`, `"Nestlé"`, `"Frigo"`, `"Häagen-Dazs"`, `"Ben & Jerry's"`, `"Delfín"`, `"JV"`, `"Polpa Norte"`, `"El Dorado"`).
6. **`name`** (`object`, obligatorio — **trilingüe**):
   - Debe incluir **las tres claves no vacías**: `"es"`, `"ca"` y `"en"`. Texto limpio legible (sin guiones de slug).
7. **`format`** (`string`, obligatorio, no vacío):
   - Formato o calibre comercial (ej. `"1kg"`, `"12x1kg"`, `"Caja 5kg"`, `"140g"`).
8. **Precios (`unitPrice`, `boxPrice`, `priceText`)**:
   - `unitPrice`: número decimal positivo (`number`, ej. `7.5` o `10.5`). **No dejar precios a `0` ni `null`** al crear productos comerciales.
   - `boxPrice`: número decimal positivo si aplica precio de caja (ej. `40.59`), o `null` si no aplica.
   - `priceText`: texto no vacío que se muestra en la tarjeta web y en el PDF. Ejemplos válidos:
     - `"7.50 €/ud"`, `"10.50 €/kg"`, `"3.95 €"`
     - `"7.15 €/kg · 40,59 €/caja"`
9. **Fotografías (`hasPhoto` e `imagePath`)** *(verificado estrictamente por test #5)*:
   - **Con foto (`"hasPhoto": true`):**
     - `"imagePath"` DEBE empezar exactamente por `"/assets/products/"` (ej. `"/assets/products/mi-producto.webp"`).
     - El archivo físico DEBE existir en `packages/lib/assets/products/<archivo>.webp` y pesar **más de 500 bytes**.
     - Tamaño recomendado: `640×480`, formato `.webp`.
   - **Sin foto (`"hasPhoto": false`):**
     - `"imagePath"` DEBE ser **exactamente** `"/assets/brand/placeholder-product.svg"`.
10. **Invariantes adicionales de los tests (`catalogData.test.js`):**
    - El catálogo debe contener al menos **300 productos** y más de **100 fotos verificadas**.
    - Cero erratas históricas prohibidas: no pueden aparecer las cadenas `"dr-oerker"`, `"ghumitas"`, `"culpa acerola"` ni `"acasi con guarana"`.

---

## 5. Recetas Rápidas (Operaciones Frecuentes)

### 5.1 Cambiar el precio de un producto
1. Localiza el objeto por `id` o por `name.es` en `packages/lib/data/catalog.json`.
2. Actualiza `unitPrice`, `boxPrice` (si procede) y `priceText` de forma coherente.
3. Ejecuta `npm run test:lib`.

### 5.2 Agregar un producto nuevo
1. Comprueba primero que no exista ya un producto equivalente (evita duplicados).
2. Si tiene foto, guarda el `.webp` optimizado (`640×480`) en `packages/lib/assets/products/<slug>.webp`.
3. Añade el objeto JSON al array en `packages/lib/data/catalog.json` con `id` único, `channel`, `sector`, `section`, `brand`, `name` (`es`/`ca`/`en`), `format`, `unitPrice`, `boxPrice`, `priceText`, `hasPhoto` e `imagePath`.
4. Ejecuta `npm run test:lib`.

### 5.3 Quitar (dar de baja) un producto
1. Elimina el objeto correspondiente del array en `packages/lib/data/catalog.json`.
2. Si su imagen `.webp` ya no es usada por ningún otro producto ni por `packages/lib/src/constants/sectors.js` (`SECTORS[].img` / `SECTION_THUMBNAILS`), puedes conservarla o limpiarla con cuidado de no romper referencias.
3. Ejecuta `npm run test:lib`.

### 5.4 Mover un producto de categoría o sector
1. Actualiza simultáneamente `sector`, `channel` y `section` respetando la correspondencia de la Sección 4.2.
2. Ejecuta `npm run test:lib`.

### 5.5 Quitar o reemplazar una fotografía
- **Quitar foto:** pon `"hasPhoto": false` y `"imagePath": "/assets/brand/placeholder-product.svg"`.
- **Poner/cambiar foto:** guarda el `.webp` en `packages/lib/assets/products/<archivo>.webp`, pon `"hasPhoto": true` y `"imagePath": "/assets/products/<archivo>.webp"`.
- Valida con `npm run test:lib`.

---

## 6. Reglas de Ingeniería del Repositorio (Resumen de `AGENTS.md`)

Si además de editar datos modificas código fuente:
- **SSOT (`packages/lib`):** No dupliques lógica, constantes, contacto ni traducciones en `apps/web` o `apps/api`.
- **Cliente ligero:** `apps/web` solo presentación e impresión A4; `apps/api` validación y datos.
- **Modularidad estricta:** Máximo **200 líneas** por archivo y **40 líneas** por función/componente.
- **Testing obligatorio:** `npm test` debe pasar al **100%** (actualmente 88 pruebas: `test:lib` + `test:api` + `test:web`) antes de cualquier entrega o despliegue. Prohibido alterar o borrar tests para ocultar fallos.
- **Contacto comercial inmutable:** Matías Sosa Marrazzo · `+34 613 018 609` · `sosamatias@gmail.com`.
- **Cero secretos en código:** Nunca escribas tokens, contraseñas ni claves privadas en el repositorio.

---

## 7. Skill Incluida: `fuconsa-tarifa-pdf` (Tarifas y Presupuestos PDF A4 Ligeros)

Este paquete adjunta la única skill específica del proyecto: **`fuconsa-tarifa-pdf`** (que actualmente vive en local en `.agents/skills/fuconsa-tarifa-pdf/` y **aún no estaba commiteada en GitHub**).

### Archivos adjuntos de la skill
1. `SKILL_fuconsa-tarifa-pdf.md` → Instalar como `.agents/skills/fuconsa-tarifa-pdf/SKILL.md`
2. `generar_tarifa_pdf.py.txt` → Renombrar e instalar como `.agents/skills/fuconsa-tarifa-pdf/scripts/generar_tarifa_pdf.py`
3. `tarifa-jordi.csv` → Instalar como `docs/tarifa-jordi.csv` (tarifa maestra de consulta de precios)

### Qué hace la skill
- Consulta precios exactos en `docs/tarifa-jordi.csv` y `packages/lib/data/catalog.json`.
- Genera presupuestos/tarifas personalizadas en **PDF A4 ligero (~140–250 KB)** listo para WhatsApp o email, con el logotipo oficial de Fuconsa, fondo institucional azul hielo optimizado y la cabecera de **Matías Sosa Marrazzo** (`613 018 609` / `Sosamatias@gmail.com`).

### Dependencias y adaptación si Smith corre en Linux o macOS
- Requiere **Python 3** con **Pillow** (`pip install pillow`) y **Google Chrome / Chromium** en modo headless.
- **Atención (línea 15 de `generar_tarifa_pdf.py`):** Actualmente `CHROME_EXE` está fijado a la ruta de Windows (`C:\Program Files\Google\Chrome\Application\chrome.exe`). Si Smith ejecuta en **Linux/macOS**, ajusta esa constante (o resuélvela con `shutil.which`) a `google-chrome`, `chromium` o `chromium-browser`.

### Ejemplo de uso de la skill
```bash
python .agents/skills/fuconsa-tarifa-pdf/scripts/generar_tarifa_pdf.py \
  --input ./tarifa_cliente.json \
  --output docs/Tarifa_Cliente.pdf
```

---

## 8. Comandos Útiles de Verificación

```bash
# Instalar dependencias del monorepo
npm install

# Arrancar API (puerto 4000) + Web (puerto 5173) en local
npm run start:local

# Validar integridad del catálogo (rápido, < 1s)
npm run test:lib

# Validar suite completa (lib + api + web)
npm test

# Compilar frontend de producción
npm run build

# Comprobar producción en vivo
curl -fsS http://173.249.14.107/catalogo/api/health
```
