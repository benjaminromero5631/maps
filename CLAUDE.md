# CLAUDE.md — Proyecto: Google Maps Lead Extractor

## 🎯 Propósito del Proyecto

Este proyecto extrae información de negocios locales desde **Google Maps / Google Places API** para generar **leads calificados** a los que ofrecer **servicios de webs**

El flujo es:
1. Claude Code recibe un rubro y una ciudad
2. Consulta Google Places API (Text Search + Place Details)
3. Aplica filtros estrictos para quedarse solo con los mejores prospectos
4. Exporta todo a un único archivo Excel organizado y filtrable

---

## 🧠 Contexto del Negocio

- **Servicio que se vende:** Diseño web
- **Cliente objetivo:** Pequeños y medianos negocios en ciudades de habla hispana que aún **no tienen presencia digital profesional**
- **Países objetivo:** Todo el mundo hispanohablante (Chile, Argentina, México, España, Colombia, Perú, Uruguay, Venezuela, etc.)
- **Estrategia de prospección:** Identificar negocios por rubro y ciudad → filtrar los que no tienen web real pero sí tienen redes y teléfono → contactarlos para ofrecerles servicios de diseño

---

## 🗂️ Rubros a Prospectar

Lista fija y definitiva de rubros objetivo:

```python
RUBROS = [
    "Estudios jurídicos",
    "Consultoras (marketing, RRHH, finanzas)",
    "Clínicas dentales",
    "Centros médicos especializados",
    "Psicólogos / terapeutas",
    "Arquitectos",
    "Diseñadores (gráfico, UX, industrial)",
    "Empresas de software a medida",
    "Agencias de marketing digital",
    "Productoras audiovisuales",
    "Constructoras",
    "Inmobiliarias",
    "Talleres automotrices especializados",
    "Empresas de mantenimiento (industrial/hogar)",
    "Empresas de seguridad privada",
    "Empresas de logística / transporte",
    "Centros de capacitación / formación",
    "Coaches / consultores independientes",
    "Fotógrafos profesionales",
    "Servicios de reclutamiento / headhunting",
    "Restaurantes / cafeterías pequeñas",
]
```

> Estos rubros se traducen al inglés internamente al hacer la búsqueda en Google Places API (que responde mejor en inglés), pero los datos se guardan con el rubro en español.

---

## 🔍 Lógica de Filtros — MUY IMPORTANTE

### Un negocio se incluye en el Excel SOLO SI cumple las 3 condiciones:

---

### ✅ Condición 1: Reseñas en rango viable (30 a 100)
```python
30 <= negocio["user_ratings_total"] <= 100
```
- Menos de 30 reseñas → **EXCLUIR** (negocio nuevo, inactivo o sin flujo de caja real)
- Más de 100 reseñas → **EXCLUIR** (no es viable contactarlos — ver razones abajo)
- El rango es configurable via variables de entorno `MIN_RESENAS` (default: 30) y `MAX_RESENAS` (default: 100)

**Por qué máximo 100 reseñas:**
En mercados hispanohablantes, un negocio con más de 100 reseñas casi siempre tiene:
- Alguien ya les habrá ofrecido web antes y la rechazaron o ya la tienen
- Un encargado de redes o marketing — el dueño ya no contesta directo
- Estructura más corporativa donde la decisión no la toma una persona sola
No son el prospecto ideal para contacto directo y venta rápida de diseño web.

**Excepción — Restaurantes:** Los restaurantes acumulan reseñas muy rápido por volumen de visitas. Para este rubro el límite sube a 200, ya que es común encontrar restaurantes familiares con 150+ reseñas que siguen sin web propia. El código debe aplicar este criterio automáticamente según el rubro.

**El sweet spot real: 30 a 80 reseñas.** Negocio establecido, con flujo de caja, y el dueño aún toma decisiones y contesta el teléfono.

---

### ✅ Condición 2: Tiene número de teléfono registrado
```python
negocio["phone_number"] is not None and negocio["phone_number"] != ""
```
- Sin teléfono → **EXCLUIR**

---

### ✅ Condición 3: NO tiene sitio web real + SÍ tiene al menos una red social

Esta es la condición más compleja. Se evalúa en dos pasos:

#### Paso A — Determinar si tiene web real

Un negocio **SÍ tiene web real** (y se excluye) cuando:
- El campo `website` en Google Places está **vacío o ausente** → NO tiene web (incluir ✅)
- La URL del `website` **contiene** alguno de estos dominios o plataformas:
  - `linktr.ee` → NO tiene web real (incluir ✅)
  - `facebook.com` → NO tiene web real (incluir ✅)
  - `instagram.com` → NO tiene web real (incluir ✅)
  - `wix.com` → NO tiene web real (incluir ✅)
  - `blogspot.com` → NO tiene web real (incluir ✅)
  - `weebly.com` → NO tiene web real (incluir ✅)
  - `squarespace.com` → NO tiene web real (incluir ✅)
  - `sites.google.com` → NO tiene web real (incluir ✅)
- La URL del `website` **apunta a un dominio propio** (ej: `miestudio.cl`, `drlopez.com.ar`) → SÍ tiene web real → **EXCLUIR** ❌

```python
PLATAFORMAS_NO_WEB = [
    "linktr.ee",
    "facebook.com",
    "instagram.com",
    "wix.com",
    "blogspot.com",
    "weebly.com",
    "squarespace.com",
    "sites.google.com",
]

def tiene_web_real(website_url: str) -> bool:
    """Retorna True si el negocio tiene un sitio web propio real."""
    if not website_url:
        return False
    url_lower = website_url.lower()
    for plataforma in PLATAFORMAS_NO_WEB:
        if plataforma in url_lower:
            return False  # Es una plataforma genérica, no web real
    return True  # Tiene dominio propio → es web real → excluir
```

#### Paso B — Verificar que tiene al menos una red social

Se consideran redes sociales detectables:
- Instagram (URL con `instagram.com`)
- Facebook (URL con `facebook.com`)
- LinkedIn (URL con `linkedin.com`)
- TikTok (URL con `tiktok.com`)
- YouTube (URL con `youtube.com`)
- Twitter/X (URL con `twitter.com` o `x.com`)
- Linktree (URL con `linktr.ee`) — también cuenta como red social a efectos de prospección

Las redes sociales se detectan de dos formas:
1. Revisando el campo `website` si apunta a una de estas plataformas
2. Revisando los campos adicionales del Place Details si Google los provee

```python
REDES_SOCIALES_DOMINIOS = [
    "instagram.com",
    "facebook.com",
    "linkedin.com",
    "tiktok.com",
    "youtube.com",
    "twitter.com",
    "x.com",
    "linktr.ee",
]

def detectar_red_social(website_url: str) -> str | None:
    """Retorna el nombre de la red si la URL es de una red social conocida."""
    if not website_url:
        return None
    url_lower = website_url.lower()
    for dominio in REDES_SOCIALES_DOMINIOS:
        if dominio in url_lower:
            return dominio.split(".")[0].capitalize()  # Ej: "Instagram"
    return None
```

#### Resumen de la lógica combinada:

| Tiene website? | Es web real? | Tiene red social? | ¿Se incluye? |
|---|---|---|---|
| No | — | Sí (detectada de otro lado) | ✅ SÍ |
| No | — | No | ❌ NO |
| Sí (linktr.ee) | No | Sí (Linktree cuenta) | ✅ SÍ |
| Sí (facebook.com/...) | No | Sí (Facebook cuenta) | ✅ SÍ |
| Sí (miempresa.com) | Sí | Cualquier cosa | ❌ NO |
| Sí (wix.com/...) | No | Sí | ✅ SÍ |
| Sí (wix.com/...) | No | No | ❌ NO |

---

## 📦 Datos a Extraer por Negocio

De cada negocio que pase los filtros se guarda:

| Campo | Descripción |
|---|---|
| `nombre` | Nombre del negocio |
| `rubro` | Rubro buscado (en español, de la lista) |
| `ciudad` | Ciudad de búsqueda |
| `pais` | País |
| `direccion` | Dirección completa formateada |
| `telefono` | Número de teléfono (formato internacional) |
| `website_raw` | URL que aparece en Google Maps (puede ser Linktree, Facebook, etc.) |
| `tipo_web` | Clasificación: "Sin web", "Linktree", "Red social", "Web propia" |
| `rating` | Puntuación de Google (1.0 – 5.0) |
| `cantidad_resenas` | Total de reseñas en Google |
| `horarios` | Horarios de apertura (todos los días) |
| `estado_actual` | Abierto / Cerrado ahora |
| `red_social_detectada` | Nombre de la red detectada (Instagram, Facebook, etc.) |
| `red_social_url` | URL de la red social |
| `fotos_urls` | URLs de las fotos del negocio (hasta 5, separadas por coma) |
| `google_maps_url` | Link directo a la ficha en Google Maps |
| `place_id` | ID único de Google (para deduplicación) |
| `fecha_extraccion` | Timestamp de cuándo se extrajo |

---

## 📊 Formato del Excel de Salida

- **Archivo:** `leads_[YYYY-MM-DD].xlsx` en `/outputs/`
- **Hoja 1 — `Leads`:** todos los registros que pasaron los filtros
- **Hoja 2 — `Resumen`:** estadísticas automáticas (total por rubro, por ciudad, por tipo_web)
- **Filtros automáticos** en todas las columnas
- **Primera fila congelada** (headers siempre visibles)
- **Formato condicional:**
  - `tipo_web = "Sin web"` → fila en verde claro (mejor prospecto)
  - `tipo_web = "Linktree"` → fila en amarillo claro
  - `tipo_web = "Red social"` → fila en azul claro
  - `rating >= 4.5` → celda rating en verde
  - `cantidad_resenas >= 100` → celda reseñas en amarillo
- **NO se incluyen** negocios con web real — ya fueron descartados en la extracción

---

## 🗺️ Fuente de Datos

- **API principal:** Google Places API (New — v1)
  - `Text Search` → buscar negocios por rubro + ciudad
  - `Place Details` → enriquecer con todos los campos disponibles
- **Autenticación:** `GOOGLE_MAPS_API_KEY` en `.env`
- **Field masks** siempre especificados para reducir costos de API
- **Paginación:** hasta 3 páginas por búsqueda (máximo ~60 resultados por rubro/ciudad)

---

## 📁 Estructura del Proyecto

```
google-maps-leads/
├── CLAUDE.md                  # Este archivo
├── .env                       # Variables de entorno (NO commitear)
├── .env.example               # Plantilla de variables
├── .gitignore                 # Ignorar .env, outputs/, __pycache__/
├── requirements.txt           # Dependencias Python
├── config/
│   ├── rubros.py              # Lista de rubros (en español + traducción al inglés)
│   ├── ciudades.py            # Lista de ciudades por país
│   └── filtros.py             # Constantes de filtros (PLATAFORMAS_NO_WEB, etc.)
├── src/
│   ├── places_client.py       # Cliente HTTP para Google Places API
│   ├── extractor.py           # Lógica de extracción y aplicación de filtros
│   ├── excel_writer.py        # Escritura, formato y estilos del Excel
│   └── utils.py               # Logging, retry, helpers
├── mcp/
│   └── maps_server.py         # Servidor MCP para Claude Code
├── outputs/                   # Excel generados (ignorado por git)
└── main.py                    # Entry point CLI
```

---

## 🔌 Integración MCP (Model Context Protocol)

El servidor MCP expone estas herramientas para usar desde Claude Code:

```
buscar_negocios(rubro, ciudad, pais, max_resultados=60)
  → Busca, filtra y acumula leads de un rubro en una ciudad

buscar_en_lote(rubros: list, ciudades: list, pais)
  → Múltiples búsquedas en secuencia

exportar_excel(nombre_archivo="leads")
  → Exporta los leads acumulados a /outputs/

ver_rubros()
  → Lista todos los rubros configurados

ver_ciudades(pais=None)
  → Lista ciudades, filtradas por país si se indica

ver_estadisticas()
  → Muestra cuántos leads hay acumulados, cuántos fueron descartados y por qué

limpiar_cache()
  → Resetea los leads acumulados en memoria
```

### Configuración MCP en Claude Code
Agregar en `.claude/mcp.json`:
```json
{
  "mcpServers": {
    "google-maps-leads": {
      "command": "python",
      "args": ["mcp/maps_server.py"],
      "cwd": "/ruta/absoluta/al/proyecto"
    }
  }
}
```

---

## ⚙️ Variables de Entorno (.env)

```env
# Google Places API
GOOGLE_MAPS_API_KEY=tu_api_key_aqui

# Filtros (configurables sin tocar código)
MIN_RESENAS=20
DELAY_ENTRE_REQUESTS=1.0
REINTENTOS_MAX=3
MAX_RESULTADOS_POR_BUSQUEDA=60

# Salida
OUTPUT_DIR=./outputs
LOG_LEVEL=INFO
```

---

## 🔧 Stack Técnico

- **Python 3.11+**
- `requests` — llamadas HTTP a Google Places API
- `openpyxl` — generación y formato del Excel
- `python-dotenv` — manejo de variables de entorno
- `tenacity` — reintentos automáticos ante errores de red
- `mcp` — servidor MCP para Claude Code

---

## 🚀 Setup Inicial

```bash
# 1. Entrar a la carpeta del proyecto
cd google-maps-leads

# 2. Crear entorno virtual
python -m venv venv
source venv/bin/activate       # Mac/Linux
# venv\Scripts\activate        # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables
cp .env.example .env
# Editar .env con tu API key de Google

# 5. Verificar que todo funciona
python main.py --test

# 6. Iniciar servidor MCP para Claude Code
python mcp/maps_server.py
```

---

## 📋 Comandos CLI Frecuentes

```bash
# Buscar un rubro en una ciudad
python main.py --rubro "Clínicas dentales" --ciudad "Santiago" --pais "Chile"

# Buscar varios rubros en una ciudad
python main.py --rubros "Psicólogos,Arquitectos,Inmobiliarias" --ciudad "Buenos Aires" --pais "Argentina"

# Procesar una ciudad completa con todos los rubros
python main.py --ciudad "Lima" --pais "Perú" --todos-los-rubros

# Solo exportar el Excel con los leads acumulados
python main.py --solo-exportar

# Ver estadísticas de la sesión actual
python main.py --stats
```

---

## ✅ Reglas de Desarrollo para Claude

1. **Nunca hardcodear la API key** — siempre `os.getenv("GOOGLE_MAPS_API_KEY")`
2. **`place_id` es la clave para deduplicar** — si un negocio ya fue guardado, ignorarlo
3. **Respetar rate limits** — `time.sleep(DELAY_ENTRE_REQUESTS)` entre cada llamada a Place Details
4. **Field masks obligatorios** — solo pedir los campos necesarios para reducir costo de API
5. **Logging de descartados** — registrar cuántos se descartaron y por qué razón (sin teléfono / tiene web / menos reseñas)
6. **Nunca abortar el batch** — si falla una búsqueda, loggear el error y continuar con la siguiente
7. **Los filtros se aplican DESPUÉS del Place Details** — primero traer los datos, después filtrar
8. **El Excel acumula entre sesiones** — no sobreescribir el archivo del día, agregar filas
9. **La lista `PLATAFORMAS_NO_WEB` está en `config/filtros.py`** — es la única fuente de verdad para clasificar URLs

---

## 🔑 Cómo Obtener la API Key de Google

1. Ir a [Google Cloud Console](https://console.cloud.google.com/)
2. Crear proyecto nuevo → `google-maps-leads`
3. Habilitar: **Places API (New)**
4. Crear credenciales → API Key
5. Restringir por IP para mayor seguridad
6. Pegar en `.env` como `GOOGLE_MAPS_API_KEY`

> Google otorga **$200 USD de crédito mensual gratuito** — alcanza para decenas de miles de búsquedas.

---

## 📌 Checklist de Tareas

- [ ] Obtener API Key de Google Maps
- [ ] Crear estructura de carpetas del proyecto
- [ ] Escribir `requirements.txt`
- [ ] Crear `.env.example`
- [ ] Implementar `config/filtros.py` (PLATAFORMAS_NO_WEB, REDES_SOCIALES_DOMINIOS)
- [ ] Implementar `config/rubros.py` con traducciones al inglés
- [ ] Implementar `config/ciudades.py`
- [ ] Implementar `src/places_client.py`
- [ ] Implementar `src/extractor.py` con lógica de filtros
- [ ] Implementar `src/excel_writer.py` con formato condicional
- [ ] Implementar `mcp/maps_server.py`
- [ ] Implementar `main.py` con CLI
- [ ] Conectar MCP a Claude Code
- [ ] Primera prueba end-to-end: un rubro, una ciudad
- [ ] Validar que los filtros funcionan correctamente

---

*Última actualización: Abril 2026*