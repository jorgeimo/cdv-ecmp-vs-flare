# ECMP vs FLARE: presentación

Presentación del Grupo 5 para Centros de Datos y Virtualización. Explica cómo funciona ECMP (hash-threshold,
RFC 2992), cómo se usa en un centro de datos y cómo se compara con FLARE y otros protocolos.

Está hecha con [manim](https://www.manim.community/) y [manim-slides](https://manim-slides.eertmans.be/): cada
diapositiva es una animación que se detiene al terminar y avanza con una tecla.

**Ver en línea:** https://jorgeimo.github.io/cdv-ecmp-vs-flare/

## Presentar

No hace falta instalar nada: la presentación está publicada en GitHub Pages (enlace de arriba) y los archivos ya
generados están en el repositorio. Cada vez que se sube un `ECMP.html` nuevo a `main`, la página se actualiza sola.

- **`ECMP.html`** (recomendado): ábrelo en Chrome, Edge o Firefox. Funciona sin internet.
  - `→` o `espacio`: siguiente diapositiva · `←`: anterior
  - `S`: abre la vista del orador, con las notas de cada diapositiva
  - `F`: pantalla completa · `Esc`: vista general de todas las diapositivas
- **`ECMP.pptx`**: para PowerPoint o Keynote. Cada diapositiva es un video y también trae las notas del orador.

## Generar la presentación

### Requisitos (macOS)

- **Python 3** (probado con 3.14).
- **cairo, pango y pkgconf**, que manim necesita para dibujar el texto:
  ```bash
  brew install cairo pango pkgconf
  ```
- **LaTeX**, para las fórmulas (`MathTex`). Con [MacTeX](https://www.tug.org/mactex/) basta.
- Las fuentes **Avenir Next** y **Menlo**, que vienen con macOS. En otro sistema manim usa otra fuente sin avisar
  y algunos textos pueden quedar desalineados.

### Instalación

El script busca el entorno de Python en `~/.venvs/ecmp-manim`, fuera de Dropbox, para no sincronizar cientos de MB:

```bash
python3 -m venv ~/.venvs/ecmp-manim
~/.venvs/ecmp-manim/bin/pip install -r requirements.txt
```

Si prefieres otro entorno, indícalo con la variable `ECMP_VENV`:

```bash
ECMP_VENV=/ruta/a/mi/venv ./generar.sh
```

### Uso

```bash
./generar.sh                         # versión final: 1080p, genera ECMP.html y ECMP.pptx (unos 4 minutos)
./generar.sh borrador                # versión rápida en baja resolución, solo HTML (1 a 2 minutos)
SOLO=s14,s15 ./generar.sh borrador   # solo algunas secciones, para probar cambios
```

- La versión final reemplaza `ECMP.html` y `ECMP.pptx` en esta carpeta.
- El borrador **no** toca esos archivos: queda en `~/.cache/ecmp-manim/borrador/ECMP.html`.
- Los archivos intermedios van a `~/.cache/ecmp-manim`.

### Si el render falla

Si se interrumpe un render a la mitad, pueden quedar archivos dañados en la caché y el siguiente render falla con
`InvalidDataError ... partial_movie_file_list.txt`. Se arregla borrando la caché:

```bash
rm -rf ~/.cache/ecmp-manim
```

## Cómo está organizado `ecmp.py`

- Todo está en la clase `ECMP`. Cada método `sNN_nombre` es una sección y se ejecutan en orden de número:

  | Secciones | Contenido |
  |---|---|
  | `s00`–`s02` | Portada, el problema y por qué se reparte por flujo |
  | `s03`–`s09` | Las seis fases de ECMP y qué pasa cuando falla un enlace |
  | `s10`–`s13` | ECMP en el centro de datos, sus limitaciones y un resumen |
  | `s14` | FLARE (una sola diapositiva, porque otro grupo lo presenta) |
  | `s15`–`s17` | Comparación, relación con otros protocolos y conclusiones |

- `self.paso("...")` termina una diapositiva. El texto que recibe son las **notas del orador de la diapositiva
  siguiente**.
- `VELOCIDAD`, al inicio del archivo, acelera o frena todas las animaciones a la vez (1.25 = 25 % más rápido).
- Los colores y las fuentes también están al inicio: `FONDO`, `TINTA`, `CAMINO` (un color por spine), `C_ECMP` y
  `C_FLARE`.

## Fuentes

- C. Hopps, *Analysis of an Equal-Cost Multi-Path Algorithm*, RFC 2992, 2000.
- S. Kandula *et al.*, *Dynamic Load Balancing Without Packet Reordering* (FLARE), ACM SIGCOMM CCR, 2007.
- M. Alizadeh *et al.*, *CONGA: Distributed Congestion-Aware Load Balancing for Datacenters*, ACM SIGCOMM, 2014.
- S. Ghorbani *et al.*, *DRILL: Micro Load Balancing for Low-latency Data Center Networks*, ACM SIGCOMM, 2017.
- E. Vanini *et al.*, *Let It Flow: Resilient Asymmetric Load Balancing with Flowlet Switching*, USENIX NSDI, 2017.
