# Armador de Seiko Mods: piezas de Leo

El armador usa solo piezas propias de Leo, en seis clases: GMT, Datejust / Oyster, Nautilus, Santos, Daytona y Day-Date.

1. Las fotos originales están en `fotos-leo/` (fuera de la web). Se separan en capas PNG transparentes con `leo_gmt_batch.py` / `leo_gmt_split.py` (GMT) y `leo_nautilus_split.py` (Nautilus). Todas las capas comparten un lienzo de 1000 x 2000 px (1000 px = 48 mm, centro de la esfera en 500,1000), así que se apilan sin desplazamientos.
2. `export_leo_parts.py` exporta las piezas elegidas a `public/builder/leo/<clase>/<tipo>-<id>.webp` (WebP q85 con alfa). Incluye la sombra de contacto del bisel GMT recortada al metal de cada caja.
3. `app/data/builder.ts` define las opciones (nombres en español) y el orden de capas:
   - GMT: brazalete, caja, sombra de bisel, esfera, sombra de esfera, bisel.
   - Nautilus, Santos, Daytona y Day-Date: correa, esfera, sombra de esfera, caja.

Para agregar una pieza: sumarla a las listas de `export_leo_parts.py`, correrlo (`python scripts/builder/export_leo_parts.py`) y añadir la opción en `builder.ts`. Dentro de una clase todo es combinable.

## Santos

Las fotos originales están en `fotos-leo/santos/`. `leo_santos_split.py` las separa en capas (caja, esfera, correa y `shadowdial`) y las escribe en `public/builder/leo/santos/` como `case-santos-<id>.webp`, `dial-santos-<id>.webp`, `strap-santos-<id>.webp`, mismo lienzo de 1000 x 2000 px. Enlace para compartir: `?arma=santos.<caja>.<esfera>.<correa>`.

## Daytona

Las fotos originales están en `fotos-leo/daytona/`. `leo_daytona_split.py` las separa en capas (caja con bisel, esfera, extensible y `shadowdial`) y las escribe en `public/builder/leo/daytona/` como `case-dt-<id>.webp`, `dial-dt-<id>.webp`, `strap-dt-<id>.webp`. El bisel es parte de la caja: no hay paso de bisel. Enlace para compartir: `?arma=daytona.<caja>.<esfera>.<extensible>`.

`daytona_variants.py` agrega piezas derivadas de las de Leo: cajas 16-31, esferas 15-56 y extensibles o correas 12-26. Uso: `PYTHONPATH=scripts/builder python3 scripts/builder/daytona_variants.py [case] [strap] [dial [números]]`.

## Day-Date

Las fotos originales (864 x 1152, frontales, fondo blanco) están en `fotos-leo/daydate/originales/`. `leo_daydate_split.py` las separa en capas y las escribe en `public/builder/leo/daydate/` como `case-dd-<id>.webp`, `dial-dd-<id>.webp`, `strap-dd-<id>.webp` y `shadowdial.webp`; las hojas de revisión (`catalogo.jpg`, `mezclas.jpg`, sobre fondo negro) quedan en `fotos-leo/daydate/partes/`. El bisel acanalado es parte de la caja (no hay paso de bisel) y los eslabones entre las asas son de la capa de extensible, porque la pieza central cambia entre President y Jubilee. Para igualar las fotos (escalas distintas) cada una se endereza con el borde interior del bisel, ajustado como elipse y llevado a un círculo en 500,1000; el borde exterior del bisel se iguala en radio y la esfera se centra con su propio anillo de minutero (queda en el eje de las manecillas) y se corta fuera de él. Fuentes: cajas acero = 05, oro amarillo = 07, oro rosa = 08; extensibles President acero 01, President oro rosa 03, Jubilee acero 02, Jubilee oro amarillo 07, Jubilee oro rosa 08; esferas 01 a 08. La clase del armador es `daydate` y la página es `/day-date`. Enlace para compartir: `?arma=daydate.<caja>.<esfera>.<extensible>`. Uso: `python scripts/builder/leo_daydate_split.py [export|sheets|all]`.

## Datejust / Oyster

`datejust_variants.py` deriva todas las capas de `public/builder/leo/datejust/` de piezas de Leo ya separadas (Day-Date, GMT, Santos y Nautilus): 15 cajas con su bisel (una sola pieza, sin paso de bisel), 52 esferas y 17 extensibles. Orden de capas: correa, esfera, sombra de esfera, caja. Todo es combinable. La clase es `datejust` y la página `/datejust`. Enlace: `?arma=datejust.<caja>.<esfera>.<extensible>`. Uso: `PYTHONPATH=scripts/builder python3 scripts/builder/datejust_variants.py` (unos 4 minutos).

## Nautilus con bisel de gemas

`leo_nautilus_gems.py` crea solo la capa de caja de las fotos con piedras (`fotos-leo/nautilus/nuevas-dic/enderezadas/`) y la escribe en `public/builder/leo/nautilus/case-<id>.webp`. Reusa el módulo `leo_nautilus_split.py` (lienzo, cortes 541/1471, warps) y la apertura canónica, pero busca el borde en el aro metálico interior (no en las piedras) y solo iguala el color del metal (las piedras no se tocan). Las 19 esferas existentes encajan sin hueco. Uso: `python scripts/builder/leo_nautilus_gems.py naut-20 naut-21 naut-24 --sheet` (cada argumento es `<id>` o `<id>=<archivo>`; `--sheet` genera `fotos-leo/nautilus/nuevas-dic/partes/mezclas.jpg` para revisar). Para sumar naut-22 (verde) y naut-23 (blanco) basta pasar sus ids y añadirlos a las opciones de caja en `builder.ts`.

`nautilus_gemas_variants.py` cambia el color de las piedras de naut-21 (oro rosa) y naut-24 (acero) para crear naut-22, 23, 25, 26 y 27.

`nautilus_dial_variants.py` dibuja las 30 esferas con líneas rectas (las 01 a 19 conservan los colores de las fotos originales). En Nautilus la esfera define la maquinaria: NH35, NH38 (corazón abierto) o NH72 (skeleton). `nautilus_limpieza.py` empareja las orillas de cajas y correas; se corrió una vez sobre las capas originales.
