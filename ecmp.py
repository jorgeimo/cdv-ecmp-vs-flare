"""Presentación de ECMP (y su comparación con FLARE) hecha con manim + manim-slides.

Cada método `sXX_...` es una sección. `self.paso("...")` termina una diapositiva
(espera a que se presione una tecla) y guarda las notas del orador de la siguiente.

Para generar todo:            ./generar.sh
Para probar unas secciones:   SOLO=s04,s05 ./generar.sh borrador

Instalación: ver README.md (pip install -r requirements.txt; manim 0.22 aún no es compatible)
"""

import os

import numpy as np
from manim import *
from manim.animation.animation import prepare_animation
from manim_slides import Slide

# --------------------------------------------------------------------------
# Estilo
# --------------------------------------------------------------------------
FONDO, TINTA, GRIS, LINEA, PANEL = "#FBFAF7", "#1F2430", "#667085", "#C9CDD4", "#FFFFFF"
ROJO, VERDE = "#D0342C", "#12805C"
C_ECMP, C_FLARE = "#2F6FDE", "#B0336B"  # color de cada técnica en la comparación
# Un color por camino: un paquete toma el color del spine que le toca.
CAMINO = ["#2F6FDE", "#12805C", "#C2660A", "#8450C4"]
FUENTE, MONO = "Avenir Next", "Menlo"

config.background_color = FONDO
VELOCIDAD = 1.25  # todas las animaciones van 25 % más rápido que los tiempos escritos en el código

MAX = 65536
HASH = {"A": 4000, "B": 36000, "C": 60000}  # mismos valores de ejemplo del documento
FASES = ["Caminos", "Key", "Hash", "Región", "Envío", "Fallas"]


def T(texto, tam=28, color=TINTA, peso=NORMAL, fuente=FUENTE, **kw):
    """Texto. Se crea grande y se reduce para evitar problemas de kerning.
    Los textos de varias líneas quedan centrados."""
    if "\n" in texto:
        lineas = VGroup(*[T(x, tam, color, peso, fuente) for x in texto.split("\n")])
        for i, l in enumerate(lineas):
            centrar(l, [0, -i * tam * 0.0175, 0], tam)
        return lineas
    f = 4 if len(texto) < 28 else 1.5  # los largos se parten en dos líneas si se crean muy grandes
    return Text(texto, font=fuente, font_size=tam * f, color=color, weight=peso, **kw).scale(1 / f)


def centrar(t, punto, tam):
    """Centra un texto de una línea usando la línea base, para que 'key' y 'hash' queden a la misma altura."""
    base = np.median([g.get_bottom()[1] for g in t.submobjects if g.has_points()])
    alto = 0.0098 * tam  # altura aproximada de una mayúscula
    t.shift([punto[0] - t.get_x(), punto[1] - (base + alto / 2), 0])
    return t


def parrafo(texto, tam=22, color=TINTA, peso=NORMAL):
    """Varias líneas alineadas a la izquierda, con el mismo interlineado."""
    g = VGroup()
    for i, x in enumerate(texto.split("\n")):
        l = T(x, tam, color, peso)
        g.add(centrar(l, [l.width / 2, -i * tam * 0.0175, 0], tam))
    return g


def caja(ancho, alto, borde=TINTA, relleno=PANEL, grosor=2.5, radio=0.12, opacidad=1):
    return RoundedRectangle(
        corner_radius=radio, width=ancho, height=alto, stroke_color=borde,
        stroke_width=grosor, fill_color=relleno, fill_opacity=opacidad,
    )


def nodo(etiqueta, color=TINTA, ancho=1.05, alto=0.62, tam=24):
    g = VGroup(caja(ancho, alto, color), centrar(T(etiqueta, tam, color, SEMIBOLD), ORIGIN, tam))
    return g.set_z_index(3)


def paquete(etiqueta="", color=GRIS, ancho=0.44, alto=0.36):
    g = VGroup(caja(ancho, alto, color, color, 0, 0.07))
    if etiqueta:
        g.add(centrar(T(etiqueta, 18, WHITE, BOLD), ORIGIN, 18))
    return g.set_z_index(2)


def cruz(punto, r=0.2):
    return VGroup(
        Line(punto + r * (UL), punto + r * (DR), color=ROJO, stroke_width=7),
        Line(punto + r * (UR), punto + r * (DL), color=ROJO, stroke_width=7),
    ).set_z_index(5)


def enlace(a, b, color=LINEA, grosor=4):
    return Line(a.get_center(), b.get_center(), color=color, stroke_width=grosor).set_z_index(0)


class Red(VGroup):
    """L1 -- S1..S4 -- L4 en horizontal."""

    def __init__(self, dx=4.2, dy=1.15, centro=ORIGIN, n=4):
        super().__init__()
        self.L1 = nodo("L1").move_to(centro + LEFT * dx)
        self.L4 = nodo("L4").move_to(centro + RIGHT * dx)
        self.S = VGroup(*[
            nodo(f"S{i+1}", CAMINO[i]).move_to(centro + UP * ((n - 1) / 2 - i) * dy) for i in range(n)
        ])
        self.sube = VGroup(*[enlace(self.L1, s) for s in self.S])
        self.baja = VGroup(*[enlace(s, self.L4) for s in self.S])
        self.add(self.sube, self.baja, self.L1, self.L4, self.S)

    def camino(self, i):
        return VMobject().set_points_as_corners(
            [self.L1.get_center(), self.S[i].get_center(), self.L4.get_center()]
        )

    def resaltar(self, i, color=None, grosor=8):
        c = color or CAMINO[i]
        return [
            self.sube[i].animate.set_stroke(c, grosor),
            self.baja[i].animate.set_stroke(c, grosor),
        ]

    def apagar(self, i):
        return [
            self.sube[i].animate.set_stroke(LINEA, 4),
            self.baja[i].animate.set_stroke(LINEA, 4),
        ]


class Barra(VGroup):
    """Rango de valores del hash (0..65535) dividido en regiones."""

    def __init__(self, ancho=11.2, alto=0.75, y=0.0, n=4):
        super().__init__()
        self.ancho, self.alto, self.y = ancho, alto, y
        self.regiones = VGroup(*[
            self.region(i * MAX / n, (i + 1) * MAX / n, CAMINO[i], f"S{i+1}") for i in range(n)
        ])
        self.ext = VGroup(
            T("0", 20, GRIS).move_to([self.x(0) - 0.25, y, 0]),
            T("65535", 20, GRIS).move_to([self.x(MAX) + 0.52, y, 0]),
        )
        self.add(self.regiones, self.ext)

    def x(self, k):
        return -self.ancho / 2 + self.ancho * k / MAX

    def rect(self, a, b, color, opacidad=0.22):
        w = max(self.x(b) - self.x(a), 0.001)
        return Rectangle(
            width=w, height=self.alto, stroke_color=color, stroke_width=2.5,
            fill_color=color, fill_opacity=opacidad,
        ).move_to([(self.x(a) + self.x(b)) / 2, self.y, 0])

    def region(self, a, b, color, nombre):
        r = self.rect(a, b, color)
        return VGroup(r, T(nombre, 26, color, BOLD).move_to(r))

    def marca(self, flujo, color=TINTA):
        x = self.x(HASH[flujo])
        linea = Line([x, self.y - self.alto / 2 - 0.08, 0], [x, self.y + self.alto / 2 + 0.22, 0],
                     color=color, stroke_width=5)
        bola = VGroup(Circle(0.24, color=color, fill_color=color, fill_opacity=1, stroke_width=0),
                      T(flujo, 22, WHITE, BOLD)).next_to(linea, UP, buff=0)
        return VGroup(linea, bola).set_z_index(4)


# --------------------------------------------------------------------------
# Presentación
# --------------------------------------------------------------------------
class ECMP(Slide):
    skip_reversing = True

    # ---- utilidades ------------------------------------------------------
    def construct(self):
        self.fases = None
        solo = [s for s in os.environ.get("SOLO", "").split(",") if s]
        secciones = [n for n in sorted(dir(self)) if n[:1] == "s" and n[1:3].isdigit()]
        for nombre in secciones:
            if not solo or nombre[:3] in solo:
                getattr(self, nombre)()

    def play(self, *args, **kwargs):
        """Igual que Scene.play, pero dividiendo los tiempos entre VELOCIDAD."""
        anims = [prepare_animation(a) for a in args]
        if "run_time" in kwargs:
            kwargs["run_time"] /= VELOCIDAD
        else:
            for a in anims:
                a.run_time /= VELOCIDAD
        super().play(*anims, **kwargs)

    def paso(self, notas="", **kw):
        self.next_slide(notes=notas, **kw)

    def limpiar(self, conservar=()):
        quedan = set()
        for m in conservar:
            if m is not None:
                quedan.update(m.get_family())
        fuera = [m for m in self.mobjects if m not in quedan]
        if fuera:
            self.play(*[FadeOut(m) for m in fuera], run_time=0.5)

    def titulo(self, texto, anim=True):
        t = T(texto, 40, TINTA, SEMIBOLD).to_corner(UL, buff=0.5)
        if anim:
            self.play(FadeIn(t, shift=0.15 * DOWN), run_time=0.5)
        return t

    def idea(self, texto, color=TINTA, y=-2.75, tam=28):
        return T(texto, tam, color, MEDIUM).move_to([0, y, 0])

    def barra_fases(self, activa):
        g = VGroup()
        for i, f in enumerate(FASES):
            on = i == activa
            c = caja(2.0, 0.46, TINTA if on else LINEA, TINTA if on else FONDO, 1.5, 0.22)
            t = T(f"{i+1}  {f}", 19, WHITE if on else GRIS, SEMIBOLD if on else NORMAL)
            g.add(VGroup(c, centrar(t, c.get_center(), 19)))
        return g.arrange(RIGHT, buff=0.16).move_to([0, -3.6, 0]).set_z_index(6)

    def fase(self, i):
        nueva = self.barra_fases(i)
        if self.fases is None:
            self.fases = nueva
            self.play(FadeIn(nueva), run_time=0.4)
        else:
            self.play(*[Transform(a, b) for a, b in zip(self.fases, nueva)], run_time=0.5)

    def enviar(self, red, lista, sep=0.35, dur=1.6, retraso=None):
        """lista = [(etiqueta, indice_camino, color)]; los paquetes salen escalonados."""
        pk = [(paquete(e, c).move_to(red.L1), red.camino(i)) for e, i, c in lista]
        for p, _ in pk:
            self.add(p)
        self.play(LaggedStart(
            *[MoveAlongPath(p, cam, rate_func=linear, run_time=dur) for p, cam in pk],
            lag_ratio=sep / dur,
        ))
        self.remove(*[p for p, _ in pk])

    # ---- 0. Portada ------------------------------------------------------
    def s00_portada(self):
        self.paso("Saludo y presentación del grupo. La animación del fondo se repite hasta avanzar.", loop=True)
        red = Red(dx=2.6, dy=1.0, centro=RIGHT * 3.6)
        for i in range(4):
            red.sube[i].set_stroke(CAMINO[i], 4, 0.55)
            red.baja[i].set_stroke(CAMINO[i], 4, 0.55)
        t = T("ECMP", 120, TINTA, BOLD)
        s = T("Equal-Cost Multi-Path", 38, GRIS)
        d = parrafo("Cómo funciona, cómo se usa\nen un centro de datos\ny cómo se compara con FLARE", 27)
        VGroup(t, s, d).arrange(DOWN, aligned_edge=LEFT, buff=0.35).to_edge(LEFT, buff=0.8).shift(UP * 0.5)
        pie = VGroup(
            T("Ernesto Caballero Domínguez   ·   Edgar Iván Rodríguez   ·   Jorge Iván Morales", 21, TINTA),
            T("Grupo 5   ·   Centros de datos y virtualización", 21, GRIS),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.15).to_corner(DL, buff=0.8).shift(DOWN * 0.2)
        self.add(red, t, s, d, pie)
        # 4 paquetes por camino, desfasados: el final coincide con el inicio (bucle continuo)
        pk = VGroup()
        for i in range(4):
            cam = red.camino(i)
            for k in range(3):
                p = paquete("", CAMINO[i], 0.3, 0.26)
                p.fase0, p.cam = (k / 3 + i * 0.13) % 1, cam
                pk.add(p)
        tr = ValueTracker(0)

        def mover(g):
            for p in g:
                p.move_to(p.cam.point_from_proportion((p.fase0 + tr.get_value()) % 1))
        mover(pk)
        pk.add_updater(mover)
        self.add(pk)
        self.play(tr.animate.set_value(1), run_time=6, rate_func=linear)
        pk.clear_updaters()
        self.paso("Entre dos racks casi siempre hay varios caminos que cuestan lo mismo. Sin ECMP, el protocolo de "
                  "enrutamiento se queda con uno solo: ese se llena y los otros tres quedan sin usar.")
        self.limpiar()

    # ---- 1. Problema -----------------------------------------------------
    def s01_problema(self):
        self.titulo("Varios caminos, el mismo costo")
        red = Red(centro=UP * 0.1)
        costos = VGroup(*[T("costo 2", 21, GRIS).next_to(s, UP, buff=0.07) for s in red.S])
        self.play(FadeIn(red), run_time=0.7)
        self.play(LaggedStart(*[FadeIn(c) for c in costos], lag_ratio=0.15), run_time=0.8)
        self.wait(0.3)
        sub = T("Sin ECMP", 28, ROJO, SEMIBOLD).to_corner(UR, buff=0.55)
        carga = VGroup(*[
            T("100 %" if i == 0 else "0 %", 22, ROJO if i == 0 else GRIS, SEMIBOLD).move_to(costos[i]) for i in range(4)
        ])
        self.play(FadeIn(sub), *red.resaltar(0, ROJO, 10), *[FadeTransform(a, b) for a, b in zip(costos, carga)])
        self.enviar(red, [("", 0, CAMINO[0])] * 8, sep=0.28)
        self.paso("Con ECMP se usan los cuatro a la vez (25 % es el reparto ideal): se aprovecha el ancho de banda "
                  "y, si uno falla, quedan los otros.")

        sub2 = T("Con ECMP", 28, VERDE, SEMIBOLD).to_corner(UR, buff=0.55)
        carga2 = VGroup(*[T("25 %", 22, CAMINO[i], SEMIBOLD).move_to(costos[i]) for i in range(4)])
        self.play(FadeTransform(sub, sub2), *[a for i in range(4) for a in red.resaltar(i, None, 5)],
                  *[FadeTransform(a, b) for a, b in zip(carga, carga2)])
        self.enviar(red, [("", i % 4, CAMINO[i % 4]) for i in range(16)], sep=0.16)
        self.play(FadeIn(self.idea("Más ancho de banda y tolerancia a fallas", VERDE), shift=0.15 * UP), run_time=0.5)
        self.paso("La pregunta es qué paquete va por cuál camino. Opción 1: repartir paquete por paquete, alternando "
                  "caminos. Como un camino es más lento, los paquetes llegan desordenados y TCP cree que se perdieron.")
        self.limpiar()

    # ---- 2. Por paquete o por flujo -------------------------------------
    def s02_flujos(self):
        self.titulo("¿Qué paquete va por qué camino?")
        o, d = nodo("Origen", ancho=1.6).move_to([-5.4, 0.7, 0]), nodo("Destino", ancho=1.6).move_to([3.0, 0.7, 0])
        a, b = o.get_center(), d.get_center()
        corto = VMobject().set_points_smoothly([a, [-1.2, 1.75, 0], b]).set_stroke(LINEA, 5)
        largo = VMobject().set_points_smoothly([a, [-1.2, -0.75, 0], b]).set_stroke(LINEA, 5)
        e1 = T("camino rápido", 21, GRIS).next_to(corto.point_from_proportion(0.5), UP, buff=0.3)
        e2 = T("camino lento (con cola)", 21, GRIS).next_to(largo.point_from_proportion(0.5), DOWN, buff=0.3)
        llega = T("Orden de llegada", 22, GRIS).move_to([5.35, 2.15, 0])
        huecos = VGroup(*[caja(0.8, 0.56, LINEA, FONDO, 2).move_to([5.35, 1.55 - 0.68 * i, 0]) for i in range(4)])
        self.play(FadeIn(VGroup(corto, largo, o, d, e1, e2)), FadeIn(llega), FadeIn(huecos), run_time=0.7)

        def viaje(rutas, orden, color):
            """rutas: camino (0/1) de cada paquete; orden: puesto de llegada de cada paquete."""
            pk = [paquete(str(i + 1), color, 0.5, 0.42).move_to(o) for i in range(4)]
            self.add(*pk)
            anims = []
            for i, p in enumerate(pk):
                lento = rutas[i] == 1
                anims.append(Succession(
                    Wait(0.45 * i + 0.01),
                    MoveAlongPath(p, largo if lento else corto, run_time=3.0 if lento else 1.5, rate_func=linear),
                    p.animate(run_time=0.35).move_to(huecos[orden[i]]),
                ))
            self.play(AnimationGroup(*anims))
            return VGroup(*pk)

        s1 = T("Por paquete", 28, ROJO, SEMIBOLD).to_corner(UR, buff=0.55)
        self.play(FadeIn(s1), run_time=0.4)
        pk = viaje([0, 1, 0, 1], [0, 2, 1, 3], GRIS)
        self.play(*[p[0].animate.set_fill(ROJO) for p in (pk[1], pk[2])], run_time=0.4)
        m1 = self.idea("Llegan desordenados: TCP cree que se perdieron paquetes", ROJO, -2.6)
        self.play(FadeIn(m1, shift=0.15 * UP), run_time=0.5)
        self.paso("Opción 2, la de ECMP: por flujo. Todos los paquetes de una misma conexión van por el mismo "
                  "camino, así que no se pueden adelantar entre sí.")

        s2 = T("Por flujo", 28, VERDE, SEMIBOLD).to_corner(UR, buff=0.55)
        self.play(FadeOut(pk), FadeOut(m1), FadeTransform(s1, s2), run_time=0.5)
        self.play(largo.animate.set_stroke(opacity=0.35), corto.animate.set_stroke(VERDE, 6), run_time=0.4)
        viaje([0, 0, 0, 0], [0, 1, 2, 3], VERDE)
        m2 = VGroup(
            self.idea("Todos los paquetes de un flujo siguen el mismo camino", VERDE, -2.5),
            T("Flujo = paquetes de una misma conexión", 23, GRIS).move_to([0, -3.05, 0]),
        )
        self.play(FadeIn(m2, shift=0.15 * UP), run_time=0.5)
        self.paso("Este es el recorrido completo: seis fases.")
        self.limpiar()

    # ---- 3. Las fases ----------------------------------------------------
    def s03_fases(self):
        self.titulo("Las fases de ECMP")
        textos = ["Descubrir\ncaminos de\nigual costo", "Leer la key\ndel paquete", "Calcular\nel hash",
                  "Elegir\nla región", "Enviar al\nsiguiente\nsalto", "Adaptarse\na una falla"]
        tarjetas = VGroup()
        for i, tx in enumerate(textos):
            c = caja(1.98, 2.3, TINTA, PANEL, 2.5, 0.16)
            n = T(str(i + 1), 40, TINTA, BOLD).move_to(c.get_top() + DOWN * 0.45)
            t = T(tx, 22, TINTA).move_to(c.get_center() + DOWN * 0.35)
            tarjetas.add(VGroup(c, n, t))
        tarjetas.arrange(RIGHT, buff=0.22).move_to([0, 0.75, 0])
        self.play(LaggedStart(*[FadeIn(x, shift=0.2 * UP) for x in tarjetas], lag_ratio=0.15), run_time=1.6)

        def grupo(ini, fin, texto, color):
            br = BraceBetweenPoints(tarjetas[ini].get_corner(DL) + DOWN * 0.1, tarjetas[fin].get_corner(DR) + DOWN * 0.1,
                                    direction=DOWN, color=color, sharpness=1.2)
            return VGroup(br, T(texto, 22, color, SEMIBOLD).next_to(br, DOWN, buff=0.15))
        g = VGroup(grupo(0, 0, "Al armar la\ntabla de rutas", CAMINO[0]), grupo(1, 4, "Con cada paquete", CAMINO[1]),
                   grupo(5, 5, "Cuando cambia\nla red", ROJO))
        self.play(LaggedStart(*[FadeIn(x) for x in g], lag_ratio=0.5), run_time=1.6)
        self.paso("Fase 1. De esto se encarga el protocolo de enrutamiento, por ejemplo OSPF, porque ECMP no descubre "
                  "caminos por sí mismo. "
                  "También existen caminos más largos, pero como cuestan más no entran.")
        fases = self.barra_fases(0)
        titulo_y_g = [m for m in self.mobjects if m not in tarjetas.get_family() and m is not tarjetas]
        self.play(*[FadeOut(m) for m in titulo_y_g if m not in tarjetas],
                  *[FadeTransform(tarjetas[i], fases[i]) for i in range(6)], run_time=0.9)
        self.limpiar(conservar=fases)
        self.fases = fases

    # ---- 4. Fase 1: caminos ---------------------------------------------
    def s04_caminos(self):
        self.fase(0)
        self.titulo("Descubrir los caminos de igual costo")
        red = Red(dx=2.6, dy=1.05, centro=LEFT * 3.6 + UP * 0.2)
        self.play(FadeIn(red), run_time=0.6)

        tx, ty = 3.75, 2.1
        panel = caja(5.9, 4.3, LINEA, PANEL, 2, 0.16).move_to([tx, 0.4, 0])
        cab = T("Tabla de rutas de L1", 25, TINTA, SEMIBOLD).move_to([tx, ty - 0.05, 0])
        sub = VGroup(T("destino", 20, GRIS).move_to([tx - 1.95, ty - 0.55, 0]),
                     T("siguiente salto", 20, GRIS).move_to([tx + 0.1, ty - 0.55, 0]),
                     T("costo", 20, GRIS).move_to([tx + 2.0, ty - 0.55, 0]))
        self.play(FadeIn(VGroup(panel, cab, sub)), run_time=0.5)
        filas = VGroup()
        for i in range(4):
            y = ty - 1.05 - 0.52 * i
            unos = VGroup(*[
                VGroup(Circle(0.19, color=FONDO, fill_color=FONDO, fill_opacity=1), T("1", 21, TINTA, BOLD))
                .move_to(e.get_center()) for e in (red.sube[i], red.baja[i])
            ]).set_z_index(4)
            f = VGroup(T("red de L4", 22).move_to([tx - 1.95, y, 0]),
                       T(f"S{i+1}", 24, CAMINO[i], BOLD).move_to([tx + 0.1, y, 0]),
                       T("1 + 1 = 2", 22).move_to([tx + 2.0, y, 0]))
            filas.add(f)
            self.play(*red.resaltar(i, None, 6), FadeIn(unos, scale=0.6), run_time=0.45)
            self.play(FadeIn(f, shift=0.2 * RIGHT), run_time=0.35)
        y = ty - 1.05 - 0.52 * 4
        larga = VGroup(T("red de L4", 22, GRIS).move_to([tx - 1.95, y, 0]),
                       T("S1 (por L2)", 22, GRIS).move_to([tx + 0.1, y, 0]),
                       T("4", 22, GRIS).move_to([tx + 2.0, y, 0]))
        self.play(FadeIn(larga), run_time=0.4)
        tacha = Line([tx - 2.65, y, 0], [tx + 2.65, y, 0], color=ROJO, stroke_width=3)
        self.play(Create(tacha), run_time=0.4)
        marco = SurroundingRectangle(filas, color=VERDE, buff=0.14, corner_radius=0.1, stroke_width=3.5)
        self.play(Create(marco), run_time=0.6)
        self.play(FadeIn(self.idea("Un destino, cuatro siguientes saltos válidos", VERDE), shift=0.15 * UP), run_time=0.5)
        self.paso("Fase 2. Llega un paquete a L1. L1 solo lee los cinco campos de las cabeceras que identifican "
                  "la conexión, sin mirar los datos.")
        self.limpiar(conservar=[self.fases])

    # ---- 5. Fase 2: key --------------------------------------------------
    CAMPOS = [("IP origen", "10.0.1.7", 1.95), ("IP destino", "10.0.4.2", 1.95), ("puerto origen", "51200", 2.1),
              ("puerto destino", "443", 2.1), ("protocolo", "TCP", 1.6)]

    def key(self, valores, color=TINTA, ancho=None, tam=22):
        t = T("  ".join(valores), tam, color, MEDIUM, MONO)
        return VGroup(caja(ancho or t.width + 0.5, 0.62, color, PANEL, 2.5, 0.14), t)

    def s05_key(self):
        self.fase(1)
        self.titulo("Leer la key del paquete")
        cel = VGroup()
        for n, v, w in self.CAMPOS:
            c = caja(w, 0.95, TINTA, PANEL, 2.5, 0.06)
            cel.add(VGroup(c, T(v, 24, TINTA, MEDIUM, MONO).move_to(c),
                           centrar(T(n, 20, GRIS), c.get_top() + UP * 0.28, 20)))
        datos = VGroup(caja(2.0, 0.95, TINTA, "#ECEDEF", 2.5, 0.06), T("datos", 24, GRIS))
        datos[1].move_to(datos[0])
        todo = VGroup(*[c[0] for c in cel], datos[0])
        # arrange moviendo el grupo completo de cada celda
        x = -(sum(w for *_, w in self.CAMPOS) + 2.0) / 2
        for g, w in zip(list(cel) + [datos], [w for *_, w in self.CAMPOS] + [2.0]):
            g.shift([x + w / 2 - g[0].get_x(), 1.2 - g[0].get_y(), 0])
            x += w
        etiqueta = T("Paquete del flujo B", 24, GRIS, SEMIBOLD).next_to(todo, DOWN, buff=0.25).align_to(todo, LEFT)
        self.play(FadeIn(VGroup(cel, datos), shift=0.6 * RIGHT), FadeIn(etiqueta), run_time=0.8)
        br = Brace(VGroup(*[c[0] for c in cel]), DOWN, color=CAMINO[0], sharpness=1.2)
        self.play(datos.animate.set_opacity(0.3), FadeOut(etiqueta), *[c[0].animate.set_stroke(CAMINO[0], 4) for c in cel],
                  GrowFromCenter(br), run_time=0.7)
        nombre = T("key", 34, CAMINO[0], BOLD).next_to(br, DOWN, buff=0.15)
        self.play(FadeIn(nombre), run_time=0.3)
        vals = VGroup(*[T(v, 24, CAMINO[0], MEDIUM, MONO) for _, v, _ in self.CAMPOS]).arrange(RIGHT, buff=0.4)
        vals.move_to([br.get_x(), -1.15, 0]).set_z_index(3)
        self.play(FadeIn(caja(vals.width + 0.7, 0.75, CAMINO[0], PANEL, 2.5, 0.16).move_to(vals)),
                  *[TransformFromCopy(c[1], v) for c, v in zip(cel, vals)], run_time=0.9)
        self.play(FadeIn(self.idea("Misma conexión → misma key", TINTA, -2.45), shift=0.15 * UP), run_time=0.5)
        self.paso("Fase 3. La key entra a una función hash, por ejemplo CRC16, que da un número entre 0 y 65535. "
                  "Otro paquete del mismo flujo da exactamente el mismo número, así que no hace falta recordar nada. "
                  "En cambio, flujos distintos normalmente dan números distintos. Los valores son los del ejemplo del documento.")
        self.limpiar(conservar=[self.fases])

    # ---- 6. Fase 3: hash -------------------------------------------------
    def s06_hash(self):
        self.fase(2)
        self.titulo("Calcular el hash")
        caja_crc = VGroup(caja(2.3, 4.0, TINTA, TINTA, 0, 0.2), T("CRC16", 34, WHITE, BOLD)).move_to([1.5, 0.15, 0])
        caja_crc.set_z_index(4)
        self.play(FadeIn(caja_crc, scale=0.9), run_time=0.5)
        flujos = {
            "A": ["10.0.1.5", "10.0.4.9", "40001", "80", "TCP"],
            "B": ["10.0.1.7", "10.0.4.2", "51200", "443", "TCP"],
            "C": ["10.0.1.8", "10.0.4.3", "33000", "22", "TCP"],
        }

        def pasar(flujo, y, t=0.9):
            k = VGroup(T(flujo, 26, TINTA, BOLD), self.key(flujos[flujo], TINTA, 5.6, 18)).arrange(RIGHT, buff=0.25)
            k.move_to([-3.65, y, 0])
            res = T(f"{HASH[flujo]:,}".replace(",", " "), 40, TINTA, BOLD).move_to([5.05, y, 0])
            f1 = Arrow([-0.45, y, 0], [0.32, y, 0], buff=0, color=GRIS, stroke_width=4, max_tip_length_to_length_ratio=0.3)
            f2 = Arrow([2.72, y, 0], [3.55, y, 0], buff=0, color=GRIS, stroke_width=4, max_tip_length_to_length_ratio=0.3)
            self.play(FadeIn(k, shift=0.2 * RIGHT), GrowArrow(f1), run_time=0.5 * t)
            self.play(Indicate(caja_crc, 1.03, color=None), run_time=0.5 * t)
            self.play(GrowArrow(f2), FadeIn(res, shift=0.2 * RIGHT), run_time=0.5 * t)
            return VGroup(k, f1, f2, res)

        b1 = pasar("B", 1.75)
        b2 = pasar("B", 0.7, 0.6)
        marco = SurroundingRectangle(VGroup(b1[3], b2[3]), color=VERDE, buff=0.18, corner_radius=0.12)
        self.play(Create(marco), run_time=0.4)
        pasar("A", -0.35, 0.6)
        pasar("C", -1.4, 0.6)
        self.play(FadeIn(T("valores de ejemplo", 19, GRIS).move_to([5.05, -2.0, 0])), run_time=0.3)
        self.play(FadeIn(self.idea("Misma key → mismo hash: no hay que guardar una tabla de flujos", VERDE, -2.6),
                         shift=0.15 * UP), run_time=0.5)
        self.paso("Fase 4. Falta convertir ese número en un camino. Esto es hash-threshold, la regla del RFC 2992: "
                  "el rango se divide en tantas regiones iguales como caminos haya. Con 4 caminos, 16384 valores cada una.")
        self.limpiar(conservar=[self.fases])

    # ---- 7. Fase 4: región -----------------------------------------------
    def s07_region(self):
        self.fase(3)
        self.titulo("Elegir la región (hash-threshold)")
        barra = Barra(y=1.15)
        entero = barra.rect(0, MAX, GRIS, 0.12)
        rot = T("todos los valores posibles del hash", 23, GRIS).move_to(entero)
        self.play(GrowFromEdge(entero, LEFT), FadeIn(barra.ext), run_time=0.8)
        self.play(FadeIn(rot), run_time=0.3)
        self.wait(0.5)

        self.play(FadeOut(rot), FadeOut(entero), LaggedStart(*[FadeIn(r) for r in barra.regiones], lag_ratio=0.2), run_time=1.2)
        tam = VGroup(*[T("16384 valores", 21, CAMINO[i]).next_to(r, DOWN, buff=0.14) for i, r in enumerate(barra.regiones)])
        self.play(FadeIn(tam), run_time=0.4)
        self.paso("El hash del flujo cae en una sola región, y esa región dice el camino: B va por S3. Es solo una división, "
                  "así que cuesta lo mismo con 4 caminos que con 64. Lo mismo con A y C: A va por S1 y C por S4. "
                  "En S2 no cayó ningún flujo.")

        marcas = {f: barra.marca(f) for f in "BAC"}
        self.play(FadeIn(marcas["B"], shift=0.8 * DOWN), run_time=0.6)
        form = MathTex(r"\left\lfloor \frac{36000}{16384} \right\rfloor + 1 = 3", color=TINTA, font_size=52).move_to([-1.9, -0.75, 0])
        flecha = T("→  región 3  →", 30, TINTA).next_to(form, RIGHT, buff=0.4)
        s3 = nodo("S3", CAMINO[2], 1.1, 0.66, 28).next_to(flecha, RIGHT, buff=0.3)
        self.play(Write(form), run_time=0.9)
        self.play(FadeIn(flecha), FadeIn(s3), Indicate(barra.regiones[2], 1.06, color=CAMINO[2]),
                  marcas["B"].animate.set_color(CAMINO[2]), run_time=0.8)
        marcas["B"][1][1].set_color(WHITE)
        self.play(FadeIn(self.idea("Es solo una división, O(1): cuesta lo mismo con 4 caminos que con 64", TINTA, -2.4),
                         shift=0.15 * UP), run_time=0.5)
        for f, i in (("A", 0), ("C", 3)):
            marcas[f].set_color(CAMINO[i])
            marcas[f][1][1].set_color(WHITE)
            self.play(FadeIn(marcas[f], shift=0.8 * DOWN), Indicate(barra.regiones[i], 1.06, color=CAMINO[i]), run_time=0.7)
        self.paso("Fase 5. El paquete sale por el camino elegido. Cada paquete repite las fases 2 a 5 desde cero y "
                  "siempre da el mismo resultado. El reparto no es perfecto: S2 quedó sin flujos.")
        self.limpiar(conservar=[self.fases])

    # ---- 8. Fase 5: envío ------------------------------------------------
    def s08_envio(self):
        self.fase(4)
        self.titulo("Enviar al siguiente salto")
        red = Red(dy=1.25, centro=UP * 0.05)
        self.play(FadeIn(red), run_time=0.6)
        et = VGroup(*[VGroup(Circle(0.21, color=CAMINO[i], fill_color=CAMINO[i], fill_opacity=1, stroke_width=0),
                             T(f, 20, WHITE, BOLD)).next_to(red.S[i], UP, buff=0.06) for f, i in zip("ABC", (0, 2, 3))])
        self.play(*[a for i in (0, 2, 3) for a in red.resaltar(i, None, 6)], FadeIn(et), run_time=0.6)
        orden = "ABCBACCABBAC"
        idx = {"A": 0, "B": 2, "C": 3}
        self.enviar(red, [(f, idx[f], CAMINO[idx[f]]) for f in orden], sep=0.3, dur=2.0)
        self.play(FadeIn(T("libre", 22, GRIS).next_to(red.S[1], UP, buff=0.07)), run_time=0.4)
        self.play(FadeIn(self.idea("Cada flujo mantiene su camino y el reparto depende solo del hash", TINTA, -2.75),
                         shift=0.15 * UP), run_time=0.5)
        self.paso("Fase 6. ¿Qué pasa si se cae un enlace? L1 quita a S3 de su lista: quedan 3 caminos y el rango se "
                  "divide de nuevo en 3 regiones, de unos 21845 valores.")
        self.limpiar(conservar=[self.fases])

    # ---- 9. Fase 6: fallas -----------------------------------------------
    def s09_fallas(self):
        self.fase(5)
        self.titulo("Adaptarse a una falla")
        red = Red(dx=3.9, dy=0.8, centro=UP * 1.2)
        barra = Barra(y=-1.75, alto=0.6)
        marcas = {}
        for f, i in (("A", 0), ("B", 2), ("C", 3)):
            marcas[f] = barra.marca(f)
            marcas[f].set_color(CAMINO[i])
            marcas[f][1][1].set_color(WHITE)
        for i in (0, 2, 3):
            red.sube[i].set_stroke(CAMINO[i], 6)
            red.baja[i].set_stroke(CAMINO[i], 6)
        self.play(FadeIn(red), FadeIn(barra), FadeIn(VGroup(*marcas.values())), run_time=0.7)
        self.enviar(red, [("A", 0, CAMINO[0]), ("B", 2, CAMINO[2]), ("C", 3, CAMINO[3])], sep=0.3)
        x = cruz(red.sube[2].get_center())
        self.play(red.sube[2].animate.set_stroke(ROJO, 4, 0.45), red.baja[2].animate.set_stroke(LINEA, 4),
                  FadeIn(x, scale=1.8), run_time=0.6)
        self.wait(0.3)

        t = MAX / 3
        nuevas = [(0, 0, t), (1, t, 2 * t), (2, 2 * t, 2 * t), (3, 2 * t, MAX)]
        anims = [red.S[2][0].animate.set_stroke(LINEA), red.S[2][1].animate.set_color(LINEA), FadeOut(barra.regiones[2][1])]
        for i, a, b in nuevas:
            rect = barra.rect(a, b, CAMINO[i])
            if i == 2:
                rect.set_opacity(0)
            anims.append(Transform(barra.regiones[i][0], rect))
            if i != 2:
                anims.append(barra.regiones[i][1].animate.move_to(rect))
        self.play(*anims, run_time=1.6)
        self.paso("El hash de B no cambió, pero ahora cae en la región de S2, mientras que A y C siguen por el mismo camino. "
                  "Las zonas marcadas son los valores que ahora van por otro spine: un tercio del total. "
                  "A eso el RFC le llama disrupción.")

        b = marcas["B"]
        self.play(b[0].animate.set_color(CAMINO[1]), b[1][0].animate.set_color(CAMINO[1]),
                  Indicate(barra.regiones[1][0], 1.04, color=CAMINO[1]), *red.resaltar(1, None, 6), run_time=0.8)
        self.enviar(red, [("A", 0, CAMINO[0]), ("B", 1, CAMINO[1]), ("C", 3, CAMINO[3]),
                          ("B", 1, CAMINO[1]), ("A", 0, CAMINO[0]), ("C", 3, CAMINO[3])], sep=0.3)
        zonas = VGroup()
        for a, c in ((MAX / 4, t), (MAX / 2, 2 * t), (2 * t, 3 * MAX / 4)):
            zonas.add(Line([barra.x(a) + 0.04, -2.13, 0], [barra.x(c) - 0.04, -2.13, 0], color=ROJO, stroke_width=9))
        textos = ["S2 → S1", "S3 → S2", "S3 → S4"]
        rot = VGroup(*[T(s, 20, ROJO, SEMIBOLD).next_to(z, DOWN, buff=0.1) for s, z in zip(textos, zonas)])
        res = T("Cambia de camino 1/3 de los flujos", 27, ROJO, SEMIBOLD).move_to([0, -2.98, 0])
        self.play(LaggedStart(*[Create(z) for z in zonas], lag_ratio=0.3),
                  LaggedStart(*[FadeIn(r) for r in rot], lag_ratio=0.3), run_time=1.0)
        self.play(FadeIn(res, shift=0.15 * UP), run_time=0.4)
        self.paso("Comparemos con las otras dos reglas del RFC. Módulo-N es igual de rápida, pero mueve 3 de cada 4 flujos. "
                  "HRW mueve lo mínimo, pero cuesta O(N) por paquete.")
        self.limpiar(conservar=[self.fases])

        self.titulo("¿Cuántos flujos se mueven si cae S3?")
        datos = [("Módulo-N", 3 / 4, "3/4", "rápida, O(1)", GRIS), ("Hash-threshold", 1 / 3, "1/3", "rápida, O(1)", CAMINO[0]),
                 ("HRW", 1 / 4, "1/4", "costosa, O(N)", GRIS)]
        largo, x0 = 5.9, -2.9
        for j, (n, v, s, c, col) in enumerate(datos):
            y = 1.55 - 1.35 * j
            fondo = Rectangle(width=largo, height=0.6, stroke_width=0, fill_color=LINEA, fill_opacity=0.35)
            fondo.move_to([x0 + largo / 2, y, 0])
            r = Rectangle(width=largo * v, height=0.6, stroke_width=0, fill_color=col, fill_opacity=1).move_to([x0 + largo * v / 2, y, 0])
            nom = T(n, 28, col if col != GRIS else TINTA, SEMIBOLD)
            nom.move_to([x0 - 0.3 - nom.width / 2, y, 0])
            val = T(s, 30, TINTA, BOLD).move_to([x0 + largo + 0.55, y, 0])
            vel = T(c, 23, GRIS)
            vel.move_to([x0 + largo + 1.15 + vel.width / 2, y, 0])
            self.play(FadeIn(nom), FadeIn(fondo), GrowFromEdge(r, LEFT), FadeIn(val), FadeIn(vel), run_time=0.7)
        self.play(FadeIn(self.idea("Hash-threshold: buen equilibrio entre velocidad y estabilidad", CAMINO[0], -2.5),
                         shift=0.15 * UP), run_time=0.5)
        self.paso("Ahora, la misma idea dentro de un centro de datos. Giramos la red del ejemplo: los spines arriba, "
                  "los leaf abajo, y cada leaf conecta un rack con todos los spines.")
        self.limpiar()
        self.fases = None

    # ---- 10. Centro de datos ---------------------------------------------
    def s10_centro_de_datos(self):
        tit = self.titulo("Del ejemplo al centro de datos")
        red = Red(centro=UP * 0.1)
        self.play(FadeIn(red), run_time=0.6)
        self.wait(0.3)

        xs = np.linspace(-5.3, 5.3, 6)
        ys, yl = 1.75, -0.55
        xsp = np.array([-4.2, -1.4, 1.4, 4.2])
        pos_S = [np.array([x, ys, 0]) for x in xsp]
        pos_L = [np.array([x, yl, 0]) for x in xs]
        a, b = pos_L[0], pos_L[3]
        self.play(
            red.L1.animate.move_to(a), red.L4.animate.move_to(b),
            *[red.S[i].animate.move_to(pos_S[i]) for i in range(4)],
            *[red.sube[i].animate.put_start_and_end_on(a, pos_S[i]) for i in range(4)],
            *[red.baja[i].animate.put_start_and_end_on(pos_S[i], b) for i in range(4)],
            run_time=1.6,
        )
        leaves = {0: red.L1, 3: red.L4}
        otros, links = VGroup(), VGroup()
        enl = {(0, s): red.sube[s] for s in range(4)} | {(3, s): red.baja[s] for s in range(4)}
        for l in (1, 2, 4, 5):
            n = nodo(f"L{l+1}").move_to(pos_L[l])
            leaves[l] = n
            otros.add(n)
            for s in range(4):
                e = Line(pos_L[l], pos_S[s], color=LINEA, stroke_width=3).set_z_index(0)
                enl[(l, s)] = e
                links.add(e)
        racks = VGroup()
        for l in range(6):
            marco = caja(1.3, 1.62, LINEA, "#F1F2F4", 2, 0.1).move_to(pos_L[l] + DOWN * 1.38)
            serv = VGroup(*[caja(1.02, 0.34, GRIS, PANEL, 1.8, 0.05) for _ in range(3)]).arrange(DOWN, buff=0.12).move_to(marco)
            luz = VGroup(*[Dot(s.get_left() + RIGHT * 0.17, 0.05, color=VERDE) for s in serv])
            rot = T(f"rack {l+1}", 19, GRIS).next_to(marco, DOWN, buff=0.1)
            racks.add(VGroup(marco, serv, luz, rot))
        cables = VGroup(*[Line(pos_L[l], racks[l][0].get_top(), color=LINEA, stroke_width=3).set_z_index(0) for l in range(6)])
        self.play(LaggedStart(*[FadeIn(r, shift=0.2 * UP) for r in racks], lag_ratio=0.1), FadeIn(cables),
                  FadeIn(otros), FadeIn(links), run_time=1.4)
        e_s = T("spine", 22, GRIS).move_to([-6.2, ys, 0])
        e_l = T("leaf", 22, GRIS).move_to([-6.45, yl, 0])
        self.play(FadeIn(e_s), FadeIn(e_l), run_time=0.4)
        self.paso("Entre dos racks distintos hay tantos caminos como spines, todos de 2 saltos. Todos los leaf hacen lo mismo "
                  "a la vez y cada uno decide solo, con su propia tabla y su propio hash: no hay un controlador central.")

        self.play(*[enl[(0, s)].animate.set_stroke(CAMINO[s], 7) for s in range(4)],
                  *[enl[(3, s)].animate.set_stroke(CAMINO[s], 7) for s in range(4)],
                  racks[0][0].animate.set_stroke(TINTA, 3), racks[3][0].animate.set_stroke(TINTA, 3), run_time=0.8)
        idea = self.idea("Rack 1 → rack 4: 4 spines = 4 caminos de igual costo", TINTA, -3.6, 27)
        self.play(FadeIn(idea), run_time=0.4)
        self.wait(1.2)

        self.play(*[e.animate.set_stroke(LINEA, 3) for e in enl.values()],
                  racks[0][0].animate.set_stroke(LINEA, 2), racks[3][0].animate.set_stroke(LINEA, 2), FadeOut(idea), run_time=0.5)
        marcas = VGroup(*[VGroup(caja(0.78, 0.32, TINTA, TINTA, 0, 0.1), T("hash", 17, WHITE, SEMIBOLD))
                          .move_to(pos_L[l] + UP * 0.5) for l in range(6)]).set_z_index(5)
        self.play(LaggedStart(*[FadeIn(m, scale=0.6) for m in marcas], lag_ratio=0.1), run_time=0.8)
        rutas = [(0, 0, 3), (1, 2, 5), (4, 1, 2), (5, 3, 0), (2, 0, 4), (3, 2, 1), (0, 3, 5), (4, 0, 1), (1, 1, 3), (5, 2, 2),
                 (2, 3, 1), (3, 1, 4)]
        pk = []
        for o, s, d in rutas:
            p = paquete("", CAMINO[s], 0.34, 0.28).move_to(racks[o][1])
            cam = VMobject().set_points_as_corners([racks[o].get_center() + UP * 0.1, pos_L[o], pos_S[s], pos_L[d],
                                                    racks[d].get_center() + UP * 0.1])
            pk.append((p, cam))
        for p, _ in pk:
            p.set_z_index(2)
        self.play(LaggedStart(*[Succession(FadeIn(p, run_time=0.15), MoveAlongPath(p, c, rate_func=linear, run_time=2.6),
                                           FadeOut(p, run_time=0.15)) for p, c in pk], lag_ratio=0.12))
        idea2 = self.idea("Cada switch decide por su cuenta, sin controlador central", TINTA, -3.6, 27)
        self.play(FadeIn(idea2), run_time=0.4)
        self.paso("Para tener más ancho de banda basta agregar un spine: aparece un camino nuevo entre cada par de racks. "
                  "A cambio, al mover las regiones cambia de camino hasta la mitad de los flujos. El peor caso es agregarlo "
                  "en un extremo, y por eso el RFC recomienda agregarlo en el centro.")

        xs5 = np.array([-4.8, -2.4, 0, 2.4, 4.8])
        col5 = "#B0336B"
        s5 = nodo("S5", col5).move_to([xs5[4], ys, 0])
        n5 = VGroup(*[Line(pos_L[l], s5.get_center(), color=col5, stroke_width=5).set_z_index(0) for l in range(6)])
        self.play(FadeOut(idea2), FadeOut(marcas),
                  *[red.S[i].animate.move_to([xs5[i], ys, 0]) for i in range(4)],
                  *[enl[(l, s)].animate.put_start_and_end_on(*(
                      ([xs5[s], ys, 0], pos_L[l]) if (l == 3) else (pos_L[l], [xs5[s], ys, 0]))) for l in range(6) for s in range(4)],
                  run_time=0.9)
        self.play(FadeIn(s5, shift=0.3 * DOWN), LaggedStart(*[Create(e) for e in n5], lag_ratio=0.08), run_time=1.0)
        idea3 = self.idea("Un spine más = un camino más entre todos los racks", VERDE, -3.6, 27)
        self.play(FadeIn(idea3), run_time=0.4)
        self.paso("Pero el tráfico de un centro de datos también deja ver las limitaciones de ECMP. Primera: dos flujos "
                  "muy grandes (en inglés, elephant flows) cuyos hash, por mala suerte, caen en la misma región.")
        self.limpiar()

    # ---- 11. Colisión ----------------------------------------------------
    def red_racks(self, centro=UP * 0.3):
        red = Red(dx=3.3, dy=1.12, centro=centro)
        izq = VGroup(*[nodo(n, GRIS, 1.5, 0.52, 20) for n in ("servidor 1", "servidor 2")])
        der = VGroup(*[nodo(n, GRIS, 1.5, 0.52, 20) for n in ("servidor 3", "servidor 4")])
        for k, dy in enumerate((0.65, -0.65)):
            izq[k].move_to(red.L1.get_center() + LEFT * 2.5 + UP * dy)
            der[k].move_to(red.L4.get_center() + RIGHT * 2.5 + UP * dy)
        c = VGroup(*[enlace(n, red.L1) for n in izq], *[enlace(n, red.L4) for n in der])
        return red, izq, der, c

    def s11_colision(self):
        self.titulo("Limitación 1: colisión de flujos grandes")
        red, izq, der, cab = self.red_racks()
        self.play(FadeIn(VGroup(cab, red, izq, der)), run_time=0.6)

        hs = VGroup(*[T(f"hash {h}", 20, CAMINO[0], SEMIBOLD, MONO).next_to(n, UP if k == 0 else DOWN, buff=0.1)
                      for k, (h, n) in enumerate(zip(("4000", "9500"), izq))])
        self.play(FadeIn(hs), *[cab[k].animate.set_stroke(CAMINO[0], 9) for k in (0, 1)], run_time=0.5)
        reg = T("los dos en la región 1 → S1", 23, CAMINO[0], SEMIBOLD).move_to([-4.2, -1.75, 0])
        self.play(FadeIn(reg), run_time=0.4)
        self.play(red.sube[0].animate.set_stroke(ROJO, 14), red.baja[0].animate.set_stroke(ROJO, 14), run_time=0.6)
        c0 = red.L1.get_center()
        pk = []
        for j in range(10):
            p = paquete("", TINTA if j % 2 else GRIS, 0.42, 0.34).move_to(izq[j % 2])
            cam = VMobject().set_points_as_corners([izq[j % 2].get_center(), c0, red.S[0].get_center(), red.L4.get_center(),
                                                    der[j % 2].get_center()])
            pk.append((p, cam))
        self.add(*[p for p, _ in pk])
        self.play(LaggedStart(*[MoveAlongPath(p, c, rate_func=linear, run_time=2.6) for p, c in pk], lag_ratio=0.13))
        self.remove(*[p for p, _ in pk])
        sat = T("saturado", 22, ROJO, SEMIBOLD).next_to(red.S[0], UP, buff=0.07)
        lib = VGroup(*[T("libre", 21, GRIS).next_to(red.S[i], UP, buff=0.05) for i in (1, 2, 3)])
        self.play(FadeIn(sat), FadeIn(lib), run_time=0.5)
        self.play(FadeIn(self.idea("Cada flujo recibe la mitad del ancho de banda y sobran tres caminos", ROJO, -2.9),
                         shift=0.15 * UP), run_time=0.5)
        self.paso("Segunda limitación: la red deja de ser simétrica. Entre S2 y L4 se pierde la mitad de la capacidad, por "
                  "ejemplo porque falla uno de dos cables, pero el camino sigue teniendo 2 saltos, o sea, el mismo costo. "
                  "L1 no se entera: sigue mandando el 25 % por cada camino y en S2 se forma una cola.")
        self.limpiar()

    # ---- 12. Asimetría ---------------------------------------------------
    def s12_asimetria(self):
        self.titulo("Limitación 2: redes asimétricas")
        red = Red(dx=4.3, dy=1.12, centro=UP * 0.3)
        for e in (*red.sube, *red.baja):
            e.set_stroke(LINEA, 12)
        self.play(FadeIn(red), run_time=0.6)
        g = VGroup(*[T("25 %", 22, CAMINO[i], SEMIBOLD).next_to(red.S[i], UP, buff=0.05) for i in range(4)])
        self.play(FadeIn(g), run_time=0.4)
        self.wait(0.3)

        mitad = T("mitad de capacidad", 22, ROJO, SEMIBOLD).move_to([2.75, 2.35, 0])
        flecha = Arrow(mitad.get_bottom() + DOWN * 0.02, red.baja[1].point_from_proportion(0.45) + UP * 0.1, buff=0.08,
                       color=ROJO, stroke_width=3.5, max_tip_length_to_length_ratio=0.2)
        flecha.set_z_index(5)
        self.play(red.baja[1].animate.set_stroke(ROJO, 5), FadeIn(mitad), GrowArrow(flecha), run_time=0.7)
        self.wait(0.6)

        # cola que se acumula en S2
        cola = VGroup(*[paquete("", CAMINO[1], 0.3, 0.3) for _ in range(5)])
        p1 = red.S[1].get_center()
        u = (red.S[1].get_center() - red.L1.get_center())
        u = u / np.linalg.norm(u)
        for k, p in enumerate(cola):
            p.move_to(p1 - u * (0.85 + 0.38 * k))
            p.set_z_index(2)
        normales = [(paquete("", CAMINO[i], 0.34, 0.28).move_to(red.L1), red.camino(i)) for i in (0, 1, 2, 3, 0, 2, 3, 1, 0, 2, 3)]
        self.add(*[p for p, _ in normales])
        llegan = []
        for k, p in enumerate(cola):
            destino = p.get_center()
            p.move_to(red.L1)
            self.add(p)
            llegan.append(Succession(Wait(0.4 * k + 0.01), p.animate(run_time=1.2, rate_func=linear).move_to(destino)))
        self.play(LaggedStart(*[MoveAlongPath(p, c, rate_func=linear, run_time=2.0) for p, c in normales], lag_ratio=0.12),
                  AnimationGroup(*llegan))
        self.remove(*[p for p, _ in normales])
        self.play(cola.animate.set_color(ROJO), run_time=0.4)
        tc = T("se forma una cola", 22, ROJO, SEMIBOLD).move_to([-3.0, 2.35, 0])
        fc = Arrow(tc.get_bottom() + DOWN * 0.02, cola[2].get_top(), buff=0.08, color=ROJO, stroke_width=3.5,
                   max_tip_length_to_length_ratio=0.2).set_z_index(5)
        self.play(FadeIn(tc), GrowArrow(fc), run_time=0.5)
        self.play(FadeIn(self.idea("ECMP no ve la congestión: sigue repartiendo por igual", ROJO, -2.9),
                         shift=0.15 * UP), run_time=0.5)
        self.paso("Para cerrar, lo esencial de ECMP: key, hash, región y siguiente salto. Y tiene cuatro características: las "
                  "tres primeras explican por qué se usa tanto, y la última explica sus limitaciones.")
        self.limpiar()

    # ---- 13. Resumen -----------------------------------------------------
    def s13_resumen(self):
        self.titulo("ECMP en resumen")
        cad = VGroup()
        for i, (s, c) in enumerate((("key", TINTA), ("hash", TINTA), ("región", TINTA), ("siguiente salto", TINTA))):
            t = T(s, 28, c, SEMIBOLD)
            cad.add(VGroup(caja(t.width + 0.6, 0.8, c, PANEL, 2.5), centrar(t, ORIGIN, 28)))
        cad.arrange(RIGHT, buff=0.95).move_to([0, 1.75, 0])
        fl = VGroup(*[Arrow(cad[i].get_right(), cad[i + 1].get_left(), buff=0.12, color=GRIS, stroke_width=4,
                            max_tip_length_to_length_ratio=0.25) for i in range(3)])
        self.play(LaggedStart(*[FadeIn(m, shift=0.15 * RIGHT) for m in (cad[0], fl[0], cad[1], fl[1], cad[2], fl[2], cad[3])],
                              lag_ratio=0.35), run_time=1.8)
        car = [("Capa 3", "elige el siguiente\nsalto IP", CAMINO[0]), ("Distribuido", "cada switch\ndecide solo", CAMINO[1]),
               ("Sin estado", "no guarda una\ntabla de flujos", CAMINO[3]), ("Estático", "no ve congestión\nni tamaño", ROJO)]
        tar = VGroup()
        for n, d, c in car:
            f = caja(2.95, 1.9, c, PANEL, 3, 0.16)
            tar.add(VGroup(f, centrar(T(n, 28, c, BOLD), f.get_top() + DOWN * 0.5, 28),
                           T(d, 23, TINTA).move_to(f.get_center() + DOWN * 0.32)))
        tar.arrange(RIGHT, buff=0.3).move_to([0, -0.55, 0])
        self.play(LaggedStart(*[FadeIn(t, shift=0.2 * UP) for t in tar], lag_ratio=0.3), run_time=1.6)
        self.paso("FLARE ataca justo esa última característica. Otro grupo lo presenta a fondo, así que aquí solo "
                  "vemos lo necesario para compararlo. TCP manda los paquetes en ráfagas: si entre dos paquetes pasa más de δ, empieza una flowlet nueva. "
                  "Si δ es mayor o igual al MTBS, la diferencia de retardo entre el camino más rápido y el más lento, cada flowlet "
                  "puede ir por otro camino sin que los paquetes lleguen desordenados. FLARE la manda al camino con más tokens, "
                  "es decir, al que le falta más para recibir su parte del tráfico.")
        self.limpiar()

    # ---- utilidades para FLARE y la comparación --------------------------
    def vinetas(self, items, tam=22, sep=0.26):
        """Lista con viñetas. Cada item es un texto (con \\n) o una tupla (texto, color)."""
        g = VGroup()
        for it in items:
            texto, color = it if isinstance(it, tuple) else (it, TINTA)
            g.add(VGroup(Dot([-0.28, 0, 0], 0.055, color=color), parrafo(texto, tam, color)))
        return g.arrange(DOWN, aligned_edge=LEFT, buff=sep)

    def tarjeta(self, titulo, items, color, centro, ancho=6.4, alto=4.4, tam=22):
        f = caja(ancho, alto, color, PANEL, 3, 0.16).move_to(centro)
        t = T(titulo, 28, color, BOLD)
        centrar(t, f.get_corner(UL) + [0.4 + t.width / 2, -0.5, 0], 28)
        v = self.vinetas(items, tam)
        v.next_to(t, DOWN, buff=0.4).align_to(f, LEFT).shift(RIGHT * 0.45)
        return VGroup(f, t, v)

    # ---- 14. FLARE (una sola diapositiva: lo presenta otro grupo) --------
    def s14_flare(self):
        tit = self.titulo("FLARE: repartir flowlets, no flujos")
        sub = T("Flowlet Aware Routing Engine", 24, C_FLARE, SEMIBOLD).next_to(tit, DOWN, buff=0.18, aligned_edge=LEFT)
        self.play(FadeIn(sub), run_time=0.4)

        # Línea de tiempo: un flujo TCP en tres ráfagas
        y = 1.3
        eje = Arrow([-6.4, y - 0.38, 0], [6.5, y - 0.38, 0], buff=0, color=GRIS, stroke_width=3,
                    max_tip_length_to_length_ratio=0.02)
        rot = T("tiempo", 20, GRIS).next_to(eje.get_end(), DOWN, buff=0.1, aligned_edge=RIGHT)
        xs, ns, x = [], (4, 3, 4), 0.0
        for n in ns:
            for _ in range(n):
                xs.append(x)
                x += 0.62
            x += 1.5
        x -= 2.12
        pk = VGroup(*[paquete("", TINTA, 0.42, 0.46).move_to([v - x / 2, y, 0]) for v in xs])
        rafagas, k = [], 0
        for n in ns:
            rafagas.append(VGroup(*pk[k:k + n]))
            k += n
        medidas = VGroup()
        for r in range(2):
            a, b = rafagas[r][-1].get_right()[0], rafagas[r + 1][0].get_left()[0]
            fl = DoubleArrow([a + 0.06, y + 0.55, 0], [b - 0.06, y + 0.55, 0], buff=0, color=VERDE, stroke_width=4,
                             tip_length=0.16, max_tip_length_to_length_ratio=0.2)
            medidas.add(VGroup(fl, T("más de δ", 20, VERDE, SEMIBOLD).next_to(fl, UP, buff=0.07)))
        llaves = VGroup()
        for r, raf in enumerate(rafagas):
            br = Brace(raf, DOWN, buff=0.3, color=CAMINO[r], sharpness=1.2)
            llaves.add(VGroup(br, T(f"flowlet {r + 1}  →  S{r + 1}", 21, CAMINO[r], SEMIBOLD).next_to(br, DOWN, buff=0.1)))

        self.play(Create(eje), FadeIn(rot), run_time=0.5)
        self.play(LaggedStart(*[FadeIn(p, shift=0.25 * DOWN) for p in pk], lag_ratio=0.12), run_time=1.4)
        self.play(LaggedStart(*[GrowFromCenter(m) for m in medidas], lag_ratio=0.3), run_time=0.7)
        self.play(*[p[0].animate.set_fill(CAMINO[r]) for r, raf in enumerate(rafagas) for p in raf],
                  LaggedStart(*[FadeIn(l, shift=0.15 * DOWN) for l in llaves], lag_ratio=0.25), run_time=1.0)

        # Las tres ideas que se usan en la comparación
        ideas = [
            ("Flowlets", "Si un flujo pasa más de δ\nsin enviar, lo que sigue es\nuna flowlet nueva"),
            ("Sin desorden", "Si δ ≥ MTBS (diferencia de\nretardo entre caminos), cada\nflowlet puede ir por otro camino"),
            ("Poco estado", "Tabla de flowlets (pocos KB)\ny tokens por camino: la flowlet\nnueva va al que tiene más"),
        ]
        tar = VGroup()
        for nombre, texto in ideas:
            f = caja(4.35, 2.2, C_FLARE, PANEL, 2.5, 0.16)
            n = centrar(T(nombre, 26, C_FLARE, BOLD), f.get_top() + DOWN * 0.42, 26)
            tar.add(VGroup(f, n, T(texto, 20, TINTA).move_to(f.get_center() + DOWN * 0.3)))
        tar.arrange(RIGHT, buff=0.25).move_to([0, -1.5, 0])
        self.play(LaggedStart(*[FadeIn(t, shift=0.2 * UP) for t in tar], lag_ratio=0.3), run_time=1.3)
        self.play(FadeIn(self.idea("ECMP: todo el flujo por un camino  ·  FLARE: cada flowlet puede ir por otro",
                                   TINTA, -3.2, 24), shift=0.15 * UP), run_time=0.5)
        self.paso("Pongamos lado a lado ECMP y FLARE. FLARE reparte casi como si fuera paquete por paquete, sin desordenar, "
                  "y puede cambiar de camino un flujo largo mientras está activo. ECMP es más simple: no guarda estado, no tiene "
                  "parámetros, no mide retardos y ya viene en todos los switches. Además, FLARE depende de que TCP mande en "
                  "ráfagas y de que otro sistema le indique el reparto, se diseñó para redes de proveedores de Internet, y en "
                  "redes asimétricas puede rendir peor que ECMP, porque cada switch no ve la congestión del resto del camino.")
        self.limpiar()

    # ---- 15. Comparación -------------------------------------------------
    def s15_comparacion(self):
        self.titulo("ECMP frente a FLARE")
        filas = [
            ("Unidad de reparto", "Flujo completo", "Flowlet (una ráfaga de un flujo)"),
            ("Estado que guarda", "Ninguno: todo sale del hash", "Tabla de flowlets (pocos KB) y tokens"),
            ("Se adapta a la carga", "No, el reparto es fijo", "Sí, sigue el reparto que se le indique"),
            ("Un flujo largo", "Siempre por el mismo camino", "Puede cambiar de camino entre flowlets"),
            ("Paquetes desordenados", "Ninguno", "Ninguno si δ ≥ MTBS"),
            ("Tipo de caminos", "Solo de igual costo", "Cualquiera, con pesos"),
            ("Parámetros", "Ninguno", "δ y medir el MTBS (con pings)"),
            ("Redes asimétricas", "Sigue repartiendo por igual", "Puede rendir aún peor que ECMP"),
            ("Uso real", "En todos los switches actuales", "Propuesta académica que inspiró a otras"),
        ]
        izq, anchos = -6.8, (3.5, 4.4, 5.7)
        bordes = [izq, izq + anchos[0], izq + anchos[0] + anchos[1]]
        total, alto, y0 = sum(anchos), 0.56, 2.45

        def celda(texto, col, y, color=TINTA, peso=NORMAL, tam=21):
            t = T(texto, tam, color, peso)
            if t.width > anchos[col] - 0.35:
                t.scale_to_fit_width(anchos[col] - 0.35)
            return centrar(t, [bordes[col] + 0.2 + t.width / 2, y, 0], tam)

        fondo = Rectangle(width=total, height=alto, stroke_width=0, fill_color=CAMINO[0], fill_opacity=0.13)
        fondo.move_to([izq + total / 2, y0, 0])
        cab = VGroup(fondo, celda("Aspecto", 0, y0, GRIS, SEMIBOLD), celda("ECMP (hash-threshold)", 1, y0, C_ECMP, BOLD),
                     celda("FLARE", 2, y0, C_FLARE, BOLD))
        lineas = VGroup(Line([izq, y0 + alto / 2, 0], [izq + total, y0 + alto / 2, 0], color=TINTA, stroke_width=2),
                        Line([izq, y0 - alto / 2, 0], [izq + total, y0 - alto / 2, 0], color=TINTA, stroke_width=1.5))
        cuerpo = VGroup()
        for k, (asp, e, f) in enumerate(filas):
            y = y0 - alto * (k + 1)
            g = VGroup()
            if k % 2:
                g.add(Rectangle(width=total, height=alto, stroke_width=0, fill_color=CAMINO[0], fill_opacity=0.05)
                      .move_to([izq + total / 2, y, 0]))
            g.add(celda(asp, 0, y, TINTA, SEMIBOLD), celda(e, 1, y), celda(f, 2, y))
            cuerpo.add(g)
        yc = y0 - alto * (len(filas) + 0.5)
        cierre = Line([izq, yc, 0], [izq + total, yc, 0], color=TINTA, stroke_width=2)
        self.play(FadeIn(cab), Create(lineas), run_time=0.6)
        self.play(LaggedStart(*[FadeIn(f, shift=0.15 * UP) for f in cuerpo], lag_ratio=0.25), Create(cierre), run_time=2.2)
        self.play(FadeIn(self.idea("FLARE reparte mejor, pero ECMP es más simple y ya está en todos los switches", TINTA, -3.4, 25),
                         shift=0.15 * UP), run_time=0.5)
        self.paso("ECMP y FLARE no son los únicos: muchas propuestas posteriores parten de uno de los dos. Las ordenamos según "
                  "qué tan fino reparten. Primero, las que parten de ECMP. WCMP le da más tráfico a los caminos con más capacidad. "
                  "Hedera deja los flujos pequeños a ECMP y usa un controlador central para mover los grandes. MPTCP lo ataca desde los "
                  "servidores: abre varias subconexiones y ECMP las manda por caminos distintos.")
        self.limpiar()

    # ---- 16. Otros protocolos --------------------------------------------
    def s16_otros(self):
        self.titulo("Relación con otros protocolos")
        cx, ancho = (-4.6, 0.0, 4.6), 4.0
        cabs = VGroup(*[centrar(T(n, 26, TINTA, SEMIBOLD), [x, 2.33, 0], 26) for n, x in zip(("Por flujo", "Por flowlet", "Por paquete"), cx)])
        fl = VGroup(*[Arrow(cabs[i].get_right(), cabs[i + 1].get_left(), buff=0.4, color=GRIS, stroke_width=3,
                            max_tip_length_to_length_ratio=0.1) for i in range(2)])
        ys = [1.45 - 1.3 * k for k in range(4)]

        def ficha(nombre, desc, col, fila, color=TINTA, base=False):
            f = caja(ancho, 1.12, color if base else LINEA, PANEL, 3 if base else 2, 0.14).move_to([cx[col], ys[fila], 0])
            n = T(nombre, 25, color, BOLD).move_to(f.get_center() + UP * 0.27)
            d = T(desc, 18, TINTA if base else GRIS).move_to(f.get_center() + DOWN * 0.2)
            if d.width > ancho - 0.3:
                d.scale_to_fit_width(ancho - 0.3)
            return VGroup(f, n, d)

        def rama(col, filas, color):
            """Línea que une la tarjeta base con las que parten de ella."""
            x = cx[col] - ancho / 2 - 0.2
            g = VGroup(Line([x + 0.2, ys[0], 0], [x, ys[0], 0], color=color, stroke_width=3),
                       Line([x, ys[0], 0], [x, ys[filas[-1]], 0], color=color, stroke_width=3))
            for k in filas:
                g.add(Arrow([x, ys[k], 0], [x + 0.25, ys[k], 0], buff=0, color=color, stroke_width=3,
                            max_tip_length_to_length_ratio=0.6, max_stroke_width_to_length_ratio=20))
            return g

        ecmp = ficha("ECMP", "un hash por flujo,\nregiones iguales", 0, 0, C_ECMP, True)
        flare = ficha("FLARE", "flowlets sin desordenar,\nreparto con tokens", 1, 0, C_FLARE, True)
        self.play(FadeIn(cabs), GrowArrow(fl[0]), GrowArrow(fl[1]), run_time=0.7)
        self.play(FadeIn(ecmp, shift=0.2 * UP), FadeIn(flare, shift=0.2 * UP), run_time=0.6)

        hijos_e = VGroup(
            ficha("WCMP", "como ECMP, pero con regiones\nsegún la capacidad del camino", 0, 1),
            ficha("Hedera", "ECMP con los flujos pequeños y\nun controlador con los grandes", 0, 2),
            ficha("MPTCP", "desde el servidor: varias\nsubconexiones que ECMP reparte", 0, 3),
        )
        r_e = rama(0, [1, 2, 3], C_ECMP)
        self.play(Create(r_e), LaggedStart(*[FadeIn(h, shift=0.2 * RIGHT) for h in hijos_e], lag_ratio=0.25), run_time=1.2)
        self.paso("Ahora, las que retoman la idea de FLARE. CONGA la lleva al centro de datos con un δ de cientos de "
                  "microsegundos y elige según la congestión que miden los switches. LetFlow muestra que incluso eligiendo al azar el camino "
                  "de cada flowlet se resuelve gran parte del problema de las redes asimétricas. Y DRILL va al extremo: decide "
                  "paquete por paquete, con la información local de cada switch.")

        hijos_f = VGroup(
            ficha("CONGA", "flowlets en el centro de datos,\nsegún la congestión", 1, 1),
            ficha("LetFlow", "flowlets a caminos al azar: resuelve\ngran parte de la asimetría", 1, 2),
        )
        r_f = rama(1, [1, 2], C_FLARE)
        self.play(Create(r_f), LaggedStart(*[FadeIn(h, shift=0.2 * RIGHT) for h in hijos_f], lag_ratio=0.25), run_time=1.0)

        drill = ficha("DRILL", "decide paquete por paquete\ncon la información local", 2, 0, CAMINO[1], True)
        resumen = parrafo("Casi todas parten\nde ECMP o de la\nidea de FLARE", 27, TINTA, MEDIUM)
        resumen.move_to([cx[2], -1.2, 0])
        self.play(FadeIn(drill, shift=0.2 * UP), run_time=0.6)
        self.play(FadeIn(resumen, shift=0.15 * UP), run_time=0.5)
        self.paso("Para terminar, las conclusiones. ECMP es simple, rápido y la base de los centros de datos, pero no ve "
                  "la carga. FLARE reparte mejor sin desordenar, a cambio de ajustar δ y medir retardos. Más que reemplazarse, "
                  "se complementan: la idea de las flowlets se reutilizó en propuestas posteriores como CONGA y LetFlow.")
        self.limpiar()

    # ---- 17. Conclusiones ------------------------------------------------
    def s17_conclusiones(self):
        self.titulo("Conclusiones")
        te = self.tarjeta("ECMP", [
            "Sencillo y rápido: O(1), sin estado\ny cada switch decide solo",
            "No desordena y, si cambia la red, solo\nmueve entre 1/4 y 1/2 de los flujos",
            "Es la base de las redes leaf-spine",
            ("No ve el tamaño de los flujos\nni la carga de los enlaces", ROJO),
        ], C_ECMP, [-3.4, 0.45, 0], alto=4.4)
        tf = self.tarjeta("FLARE", [
            "Divide los flujos en flowlets\nsin desordenar los paquetes",
            "Reparto más preciso, que se\nadapta a la carga",
            "Usa muy poca memoria",
            ("Hay que ajustar δ y medir\nlos retardos", ROJO),
        ], C_FLARE, [3.4, 0.45, 0], alto=4.4)
        self.play(LaggedStart(FadeIn(te, shift=0.2 * UP), FadeIn(tf, shift=0.2 * UP), lag_ratio=0.4), run_time=1.2)
        self.wait(0.5)

        banda = caja(13.2, 1.1, TINTA, TINTA, 0, 0.16).move_to([0, -2.5, 0])
        t1 = T("Más que reemplazarse, se complementan", 30, WHITE, SEMIBOLD).move_to(banda.get_center() + UP * 0.2)
        t2 = T("ECMP sigue siendo la base de los centros de datos, y las flowlets volvieron en CONGA y LetFlow", 20, "#D5D9E0")
        t2.move_to(banda.get_center() + DOWN * 0.27)
        fuentes = T("Fuentes:  RFC 2992  ·  FLARE (2007)  ·  CONGA (2014)  ·  DRILL (2017)  ·  LetFlow (2017)", 19, GRIS)
        fuentes.move_to([0, -3.5, 0])
        self.play(FadeIn(VGroup(banda, t1, t2), shift=0.15 * UP), run_time=0.6)
        self.play(FadeIn(fuentes), run_time=0.4)
