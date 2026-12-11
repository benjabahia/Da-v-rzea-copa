"""Arte das seis telas de fim de rodada dos pênaltis: as duas classificações e as quatro derrotas.

    semifinal   passou das quartas: "CLASSIFICADO! / RUMO À SEMIFINAL"
    final       passou da semifinal: "CLASSIFICADO! / RUMO À GRANDE FINAL"
    quartas     caiu nas quartas: o jogador sozinho no gramado, na chuva, olhando a bola
    terceiro    caiu na semifinal com 2 gols ou mais: de pé, com a medalha de bronze
    quarto      caiu na semifinal com menos de 2 gols: curvado, sem medalha
    vice        caiu na final: de costas, diante da vitrine com a taça

Como nas etapas (visual_etapas.py) e na tela do ENEM (visual_derrota.py), tudo é desenhado direto na resolução da
janela, em 16:9, nas coordenadas lógicas do jogo (y de 0 a 600; x de -133 a 933, com o meio de 0 a 800). O que não
se move é desenhado uma vez, com supersampling, e guardado; a cada quadro só se cola o que mexe. A animação depende
só do relógio (nada é acumulado de um quadro para o outro).

Preparar uma tela leva algumas dezenas de quadros de trabalho; para o jogo não engasgar, adiantar() faz isso aos
poucos, enquanto o jogador vê o resultado de cada cobrança.

Só depende do pygame e do visual_etapas.py, e não sorteia nada com o random global do jogo.
Para ver uma tela sozinha (na pasta do jogo):  python -m classes.visual_fim vice   (1 a 6 trocam de tela, ESPAÇO recomeça, ESC sai)
"""
import math
import random
import time

import pygame

from classes import visual_etapas as ve
from classes.visual_etapas import (AMARELO, AZUL, CABELO, CONTORNO, LUZ, PELE, SUPER, VERDE, VERMELHO, Mapa, capsula, lerp,
                           lerp_cor, limitar, suave)

TELAS = ("semifinal", "final", "quartas", "terceiro", "quarto", "vice")
# o nome que o penaltis.py dá a cada tela (o da imagem antiga) e a tela daqui
TELA_DO_ARQUIVO = {"tela_vitoria_semifinal.png": "semifinal", "tela_vitoria_final.png": "final",
                   "tela_derrota_oitavas_quartas.png": "quartas", "tela_derrota_semifinal_3lugar.png": "terceiro",
                   "tela_derrota_semifinal_4lugar.png": "quarto", "tela_derrota_final.png": "vice"}
TELAS_DA_FASE = {1: ("semifinal", "quartas"), 2: ("final", "terceiro", "quarto"), 3: ("vice",)}

VERDE_ESCURO = (0, 96, 38)
BRANCO = (245, 245, 245)
TINTA_PRETA = (15, 15, 15)
CREME = (246, 238, 220)
DOURADO = (235, 185, 40)
BRONZE = ((196, 118, 60), (120, 64, 30), (246, 186, 128))  # base, sombra e luz
PRATA = ((190, 198, 212), (112, 120, 140), (246, 250, 255))
OURO = [(0.0, (104, 60, 8)), (0.16, (196, 134, 28)), (0.33, (255, 240, 170)), (0.46, (248, 200, 70)),
        (0.72, (206, 140, 28)), (0.9, (140, 84, 14)), (1.0, (96, 56, 8))]
CORES_FESTA = [AMARELO, VERDE, AZUL, BRANCO, DOURADO, (70, 205, 110)]

T_AVISO = 1.3  # segundos até aparecer o PRESSIONE ESPAÇO


# ---------------------------------------------------------------- formas do jogador
def _cor_em(paradas, k):
    k = limitar(k, 0, 1)
    for (p1, c1), (p2, c2) in zip(paradas, paradas[1:]):
        if k <= p2:
            return lerp_cor(c1, c2, (k - p1) / (p2 - p1) if p2 > p1 else 0)
    return paradas[-1][1]


def _curva(pts, n=6):
    """Curva fechada e macia que passa por todos os pontos (Catmull-Rom)."""
    fim, q = [], len(pts)
    for i in range(q):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % q], pts[(i + 2) % q]
        for j in range(n):
            t = j / n
            fim.append(tuple(0.5 * (2 * p1[c] + (p2[c] - p0[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t
                                    + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * t ** 3) for c in (0, 1)))
    return fim


def _quad(a, b, ra, rb, t0=0.0, t1=1.0):
    """Quatro cantos da faixa que vai de a até b, com meia largura ra em a e rb em b, entre t0 e t1."""
    (ax, ay), (bx, by) = a, b
    d = math.hypot(bx - ax, by - ay) or 1
    nx, ny = -(by - ay) / d, (bx - ax) / d
    pts = []
    for t, lado in ((t0, 1), (t1, 1), (t1, -1), (t0, -1)):
        r = lerp(ra, rb, t) * lado
        pts.append((lerp(ax, bx, t) + nx * r, lerp(ay, by, t) + ny * r))
    return pts


def _meio(a, b, k):
    return (lerp(a[0], b[0], k), lerp(a[1], b[1], k))


class Folha:
    """Folha transparente onde o jogador é desenhado, nas unidades dele (uns 262 de altura, pés em y = 0).

    peca() desenha uma parte do corpo: contorno por fora, cor, o que vai por dentro dela (listras, dobras), a faixa
    de sombra do lado de baixo, à direita, e o filete de luz do lado de cima, à esquerda, como na capa.

    Nada é desenhado na hora: cada pedido fica guardado em ops, e passos() desenha um de cada vez, para que um
    jogador inteiro possa ser preparado aos poucos, sem travar o jogo."""

    def __init__(self, x0, y0, x1, y1, e):
        self.x0, self.y0, self.e = x0, y0, e
        self.s = pygame.Surface((math.ceil((x1 - x0) * e), math.ceil((y1 - y0) * e)), pygame.SRCALPHA)
        self.s.fill((*CONTORNO, 0))
        self.ops = []

    def passos(self):
        for funcao, args, opcoes in self.ops:
            funcao(*args, **opcoes)
            yield
        self.ops = []

    def peca(self, *args, **opcoes):
        self.ops.append((self._peca, args, opcoes))

    def linha(self, *args):
        self.ops.append((self._linha, args, {}))

    def elipse(self, *args):
        self.ops.append((self._elipse, args, {}))

    def poli(self, *args):
        self.ops.append((self._poli, args, {}))

    def veu(self, *args):
        self.ops.append((self._veu, args, {}))

    def q(self, x, y):
        return ((x - self.x0) * self.e, (y - self.y0) * self.e)

    def ret(self, x, y, w, h):
        a = self.q(x, y)
        return pygame.Rect(round(a[0]), round(a[1]), max(1, round(w * self.e)), max(1, round(h * self.e)))

    @staticmethod
    def _limites(formas):
        xs, ys = [], []
        for f in formas:
            if f[0] == "e":
                _, x, y, rx, ry = f
                xs += [x - rx, x + rx]
                ys += [y - ry, y + ry]
            elif f[0] == "m":
                _, a, b, ra, rb = f
                xs += [a[0] - ra, a[0] + ra, b[0] - rb, b[0] + rb]
                ys += [a[1] - ra, a[1] + ra, b[1] - rb, b[1] + rb]
            else:
                pts = _curva(f[1]) if f[0] == "c" else f[1]
                xs += [p[0] for p in pts]
                ys += [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    @staticmethod
    def _tracar(s, q, e, formas, cor):
        for f in formas:
            if f[0] == "e":
                _, x, y, rx, ry = f
                a = q(x - rx, y - ry)
                pygame.draw.ellipse(s, cor, (round(a[0]), round(a[1]), max(1, round(rx * 2 * e)), max(1, round(ry * 2 * e))))
            elif f[0] == "m":
                _, a, b, ra, rb = f
                capsula(s, cor, q(*a), q(*b), ra * e, rb * e)
            else:
                pts = _curva(f[1]) if f[0] == "c" else f[1]
                pygame.draw.polygon(s, cor, [q(*p) for p in pts])

    def _peca(self, formas, cor, o=2.1, sombra=3.0, luz=1.2, dentro=None, escuro=(206, 182, 186), claro=(36, 31, 20),
             contorno=CONTORNO):
        e = self.e
        x0, y0, x1, y1 = self._limites(formas)
        mg = o + 1
        ox, oy = (math.floor(v) for v in self.q(x0 - mg, y0 - mg))
        tam = (math.ceil((x1 - x0 + 2 * mg) * e) + 2, math.ceil((y1 - y0 + 2 * mg) * e) + 2)

        def q(x, y):
            return ((x - self.x0) * e - ox, (y - self.y0) * e - oy)
        cam = pygame.Surface(tam, pygame.SRCALPHA)
        self._tracar(cam, q, e, formas, (255, 255, 255, 255))
        mk = pygame.mask.from_surface(cam, 127)
        if o:
            borda = mk.to_surface(setcolor=(*contorno, 255), unsetcolor=(*contorno, 0))
            r = o * e
            n = max(12, int(r * 3))
            for i in range(n):
                a = i * 2 * math.pi / n
                self.s.blit(borda, (round(ox + math.cos(a) * r), round(oy + math.sin(a) * r)))
        fig = mk.to_surface(setcolor=(*cor, 255), unsetcolor=(*cor, 0))
        if dentro:
            det = pygame.Surface(tam, pygame.SRCALPHA)
            dentro(Detalhe(det, q, e))
            det.blit(mk.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(255, 255, 255, 0)), (0, 0),
                     special_flags=pygame.BLEND_RGBA_MULT)
            fig.blit(det, (0, 0))
        for d, tinta, conta, vazio in ((sombra, escuro, pygame.BLEND_RGB_MULT, (255, 255, 255)),
                                       (-luz, claro, pygame.BLEND_RGB_ADD, (0, 0, 0))):
            if d:
                faixa = mk.copy()
                faixa.erase(mk, (round(LUZ[0] * d * e), round(LUZ[1] * d * e)))
                tom = pygame.Surface(tam)
                tom.fill(vazio)
                faixa.to_surface(tom, setcolor=tinta, unsetcolor=None)
                fig.blit(tom, (0, 0), special_flags=conta)
        self.s.blit(fig, (ox, oy))

    def _linha(self, pts, larg, cor=CONTORNO):
        ve.linha_grossa(self.s, cor, [self.q(*p) for p in pts], max(1.0, larg * self.e))

    def _poli(self, cor, pts):
        pygame.draw.polygon(self.s, cor, [self.q(*p) for p in pts])

    def _elipse(self, cor, x, y, rx, ry):
        pygame.draw.ellipse(self.s, cor, self.ret(x - rx, y - ry, rx * 2, ry * 2))

    def _veu(self, cor, alfa, x, y, rx, ry):
        """Mancha transparente (bochecha, olheira)."""
        img = ve.mancha_suave(rx * self.e, ry * self.e, cor, alfa, 1.0)
        self.s.blit(img, img.get_rect(center=self.q(x, y)))

    def pronta(self):
        for _ in self.passos():
            pass
        w, h = self.s.get_size()
        return pygame.transform.smoothscale(self.s, (max(1, round(w / SUPER)), max(1, round(h / SUPER))))


class Detalhe:
    """O lado de dentro de uma peça: o que se desenha aqui é recortado no formato dela."""

    def __init__(self, s, q, e):
        self.s, self.q, self.e = s, q, e

    def poli(self, cor, pts):
        pygame.draw.polygon(self.s, cor, [self.q(*p) for p in pts])

    def linha(self, pts, larg, cor):
        ve.linha_grossa(self.s, cor, [self.q(*p) for p in pts], max(1.0, larg * self.e))

    def elipse(self, cor, x, y, rx, ry):
        a = self.q(x - rx, y - ry)
        pygame.draw.ellipse(self.s, cor, (round(a[0]), round(a[1]), max(1, round(rx * 2 * self.e)), max(1, round(ry * 2 * self.e))))

    def texto(self, msg, tam, cor, centro, borda=None, giro=0.0, estica=1.0):
        f = ve.fonte("grafite", max(6, round(tam * self.e)))
        img = f.render(msg, True, cor)
        if borda:
            r = max(1, round(tam * 0.055 * self.e))
            atras = f.render(msg, True, borda)
            s = pygame.Surface((img.get_width() + r * 2, img.get_height() + r * 2), pygame.SRCALPHA)
            s.fill((*borda, 0))
            for i in range(20):
                a = i * math.pi / 10
                s.blit(atras, (r + math.cos(a) * r, r + math.sin(a) * r))
            s.blit(img, (r, r))
            img = s
        if giro or estica != 1.0:
            img = pygame.transform.smoothscale(img, (img.get_width(), max(1, round(img.get_height() * estica))))
            img = pygame.transform.rotozoom(img, giro, 1)
        self.s.blit(img, img.get_rect(center=self.q(*centro)))


# ---------------------------------------------------------------- partes do corpo
PELE_ESCURA = (186, 128, 72)
AZUL_ESCURO = (20, 44, 140)
AMARELO_ESCURO = (222, 158, 0)


def _perna(b, quadril, joelho, torn, lado, costas=False, chuteira=True):
    """Perna de frente (ou de costas), com a meia branca de friso verde e a chuteira vermelha."""
    b.peca([("m", quadril, joelho, 14.5, 11), ("m", joelho, torn, 11, 7.6)], PELE)
    if not costas:  # joelho
        b.linha([(joelho[0] - 4, joelho[1] + 4), (joelho[0], joelho[1] + 5.5), (joelho[0] + 4, joelho[1] + 4)], 1.4, PELE_ESCURA)
    ini = _meio(joelho, torn, 0.4)

    def meia(d):
        d.poli(VERDE, _quad(ini, torn, 14, 12, 0.02, 0.17))
        d.poli(BRANCO, _quad(ini, torn, 14, 12, 0.07, 0.115))
        d.linha([_meio(ini, torn, 0.85), (torn[0] + lado * 3, torn[1])], 1, (190, 196, 210))
    b.peca([("p", _quad(ini, torn, 10.4, 8.6)), ("e", torn[0], torn[1], 8.6, 8)], BRANCO, dentro=meia, escuro=(186, 190, 208))
    if chuteira:
        _chuteira(b, torn, lado, math.atan2(torn[0] - joelho[0], torn[1] - joelho[1]), costas)


def _chuteira(b, torn, lado, giro=0.0, costas=False):
    tx, ty = torn
    c, sn = math.cos(-giro * 0.8), math.sin(-giro * 0.8)

    def g(pts):
        return [(tx + x * c - y * sn, ty + x * sn + y * c) for x, y in pts]
    if costas:
        pts = [(-9, -6), (9, -6), (11, 3), (12, 12), (8, 14), (-8, 14), (-12, 12), (-11, 3)]

        def dentro(d):
            d.poli((120, 12, 18), g([(-14, 9.5), (14, 9.5), (14, 15), (-14, 15)]))
            d.poli((160, 18, 24), g([(-3, -7), (3, -7), (3.5, 9), (-3.5, 9)]))
        b.peca([("c", g(pts))], VERMELHO, dentro=dentro)
        return
    pts = [(x * lado, y) for x, y in [(-12, -7), (4, -5), (14, 1), (18, 7), (17, 13), (-13, 14), (-14, 3)]]

    def dentro(d):
        d.poli((120, 12, 18), g([(x * lado, y) for x, y in [(-18, 10), (20, 8.5), (20, 16), (-18, 16)]]))
        for i in range(3):
            d.linha(g([(lado * (-4 + i * 4.2), -5 + i * 2.0), (lado * (-1 + i * 4.2), 1 + i * 2.0)]), 1.5, BRANCO)
        d.linha(g([(lado * -9, 5), (lado * 4, 7.5), (lado * 12, 5)]), 1.4, (255, 120, 110))
    b.peca([("c", g(pts))], VERMELHO, dentro=dentro)


def _calcao(b, quadril, joelhos, costas=False):
    """Calção azul: o quadril e as duas pernas numa peça só."""
    hx, hy = quadril
    formas = [("p", [(hx - 27, hy - 22), (hx + 27, hy - 22), (hx + 31, hy), (hx + 22, hy + 12), (hx - 22, hy + 12), (hx - 31, hy)])]
    barras = []
    for lado, joelho in zip((-1, 1), joelhos):
        a = (hx + lado * 15, hy - 2)
        f = _quad(a, joelho, 17, 20.5, 0.0, 0.62)
        formas.append(("p", f))
        barras.append((lado, a, joelho))

    def dentro(d):
        d.poli(AZUL_ESCURO, [(hx - 3, hy + 2), (hx + 2, hy - 4), (hx + 5, hy + 30), (hx - 5, hy + 30)])
        for lado, a, joelho in barras:
            fora = _quad(a, joelho, 17, 20.5, -0.2, 0.66)
            i, j = (1, 0) if lado < 0 else (2, 3)
            # listra branca na lateral, do lado de fora da perna
            q0, q1 = fora[j], fora[i]
            d.linha([q0, q1], 5.2, BRANCO)
            c0, c1 = _meio(a, joelho, 0.1), _meio(a, joelho, 0.56)
            d.linha([(c0[0] + lado * 2, c0[1]), (c1[0] - lado * 1, c1[1])], 1.6, AZUL_ESCURO)
        d.linha([(hx, hy - 22), (hx, hy + 8)], 1.2, AZUL_ESCURO)
        if not costas:
            d.texto("10", 10.5, BRANCO, _meio(*barras[0][1:], 0.36))
    b.peca(formas, AZUL, dentro=dentro, escuro=(170, 170, 190))


def _braco(b, ombro, cot, mao, partes=("braco", "ante")):
    if partes == ("braco", "ante"):
        b.peca([("m", ombro, cot, 10, 8.4), ("m", cot, mao, 8.6, 6.6)], PELE)
    elif "ante" in partes:
        b.peca([("m", cot, mao, 8.6, 6.6)], PELE)
    else:
        b.peca([("m", ombro, cot, 10, 8.4)], PELE)


def _punho(b, p, lado):
    """Mão fechada."""
    x, y = p

    def dentro(d):
        for i in range(3):
            d.linha([(x + lado * 2.2, y - 4 + i * 4), (x + lado * 8.5, y - 3.4 + i * 4)], 1.3, PELE_ESCURA)
        d.elipse((242, 200, 142), x - 3 - lado * 1, y - 5, 2.6, 2.0)
    b.peca([("e", x, y, 9, 9.6)], PELE, dentro=dentro)
    b.peca([("m", (x - lado * 2, y - 1), (x - lado * 8, y + 0.5), 3.1, 2.7)], PELE, o=1.5, sombra=1.4, luz=0)


def _mao_solta(b, p, lado, abre=1.0):
    """Mão aberta, caída ao lado do corpo."""
    x, y = p
    dedos = [("m", (x - 4.6 + i * 3.1, y + 5), (x - 5.0 + i * 3.1 * abre + lado * 0.6, y + 15 - abs(i - 1.4) * 1.5), 2.5, 2.0)
             for i in range(4)]
    polegar = ("m", (x - lado * 5, y - 2), (x - lado * 9.4, y + 7), 2.8, 2.2)

    def dentro(d):
        for i in range(3):
            d.linha([(x - 3.1 + i * 3.1, y + 6), (x - 3.4 + i * 3.1 * abre + lado * 0.6, y + 14)], 1.0, PELE_ESCURA)
    b.peca([("e", x, y, 8, 8.6), polegar] + dedos, PELE, o=1.9, sombra=2.2, dentro=dentro)


def _camisa(b, peito, quadril, ombros, cots, costas=False, numero=True, dobras=(), giro=0.0, cava=(1, 1)):
    """Camisa amarela 10: tronco e mangas numa peça só, com os punhos verdes."""
    (sx, sy), (hx, hy) = peito, quadril
    (ex, ey), (dx, dy) = ombros
    tronco = [(sx - 15, sy - 9), (sx, sy - 7), (sx + 15, sy - 9), (dx - 6, dy - 12.5), (dx + 5, dy - 8), (dx + 7, dy + 2),
              (lerp(dx + 2, hx + 28, 0.35), lerp(dy + 4, hy - 8, 0.35)), (hx + 27.5, lerp(dy, hy, 0.72)), (hx + 27, hy - 7),
              (hx, hy - 4), (hx - 27, hy - 7), (hx - 27.5, lerp(ey, hy, 0.72)),
              (lerp(ex - 2, hx - 28, 0.35), lerp(ey + 4, hy - 8, 0.35)), (ex - 7, ey + 2), (ex - 5, ey - 8), (ex + 6, ey - 12.5)]
    formas = [("c", tronco)]
    mangas = []
    for o, c in zip(ombros, cots):
        fim = _meio(o, c, 0.62)
        mangas.append((o, fim))
        formas += [("p", _quad(o, fim, 13.5, 13.5)), ("e", o[0], o[1], 13, 13)]

    def dentro(d):
        # luz no peito e sombra embaixo dos braços
        d.poli((255, 228, 70), [(sx - 22, sy + 4), (sx - 8, sy + 2), (lerp(sx, hx, 0.8) - 12, lerp(sy, hy, 0.8)),
                                (lerp(sx, hx, 0.8) - 23, lerp(sy, hy, 0.8))])
        for (o, fim), lado, marca in zip(mangas, (-1, 1), cava):
            if marca:  # a dobra entre a manga e o corpo
                q4 = _quad(o, fim, 13.2, 13.2)
                dentro_m = (q4[0], q4[1]) if abs(q4[1][0] - sx) < abs(q4[2][0] - sx) else (q4[3], q4[2])
                a, c = _meio(*dentro_m, 0.45), _meio(*dentro_m, 1.0)
                d.linha([a, c], 2.1, CONTORNO)
                d.linha([a, _meio(*dentro_m, 0.1), (a[0] - lado * 1, o[1] - 2)], 1.5, AMARELO_ESCURO)
            d.poli(VERDE, _quad(o, fim, 14, 14, 0.80, 1.05))
            d.poli(VERDE_ESCURO, _quad(o, fim, 14, 14, 0.78, 0.81))
            if marca:
                q4 = _quad(o, fim, 13.2, 13.2)
                i, j = (0, 1) if abs(q4[1][0] - sx) < abs(q4[2][0] - sx) else (3, 2)
                d.linha([_meio(q4[i], q4[j], 0.45), q4[j]], 2.1, CONTORNO)
        for a, c in dobras:
            d.linha([a, c], 1.8, AMARELO_ESCURO)
        d.linha([(hx - 24, hy - 14), (hx - 12, hy - 17)], 1.6, AMARELO_ESCURO)
        d.linha([(hx + 24, hy - 16), (hx + 14, hy - 20)], 1.6, AMARELO_ESCURO)
        if costas:
            d.poli(VERDE, [(sx - 15, sy - 10), (sx + 15, sy - 10), (sx + 13, sy - 3), (sx, sy), (sx - 13, sy - 3)])
        if numero:
            tam, y = (35, 0.5) if costas else (23, 0.62)
            d.texto("10", tam, VERDE, _meio((sx, sy), (hx, hy - 4), y), VERDE_ESCURO, giro)
    b.peca(formas, AMARELO, dentro=dentro, sombra=4.5, escuro=(232, 196, 120))


def _gola(b, peito, pescoco=(0, -214)):
    sx, sy = peito
    b.peca([("m", (sx, sy - 9), pescoco, 9.2, 8.6)], PELE, sombra=5, luz=0)
    b.linha([(sx - 7, sy - 12), (sx + 6, sy - 11)], 3.0, PELE_ESCURA)  # sombra do queixo
    b.poli(PELE, [(sx - 12, sy - 12), (sx + 12, sy - 12), (sx, sy + 2)])
    b.poli(PELE_ESCURA, [(sx - 11, sy - 8), (sx + 11, sy - 8), (sx, sy + 6)])
    b.peca([("p", [(sx - 17, sy - 9), (sx, sy + 13), (sx + 17, sy - 9), (sx + 11, sy - 11), (sx, sy + 4.5), (sx - 11, sy - 11)])],
           VERDE, o=1.0, sombra=1.2, luz=0.6, contorno=VERDE_ESCURO)


# ---------------------------------------------------------------- cabeças (o centro fica em 0, 0)
CABECA = (-40, -42, 40, 34)  # limites da folha da cabeça


def _cabeca_frente(b, rosto, baixa=0.0):
    """Cabeça de frente. rosto: "sorriso", "grito", "triste", "pisca" (o sorriso, piscando). baixa: 0 a 1, caída no peito."""
    d = 9.5 * baixa
    for lado in (-1, 1):
        b.peca([("e", lado * 21.5, 2 - d * 0.75, 5, 7.2)], PELE, sombra=1.6, luz=0,
               dentro=lambda dt, lado=lado: dt.elipse(PELE_ESCURA, lado * 22.2, 2.5 - d * 0.75, 2.4, 4.2))
    queixo = 24.5 + (2.0 if rosto == "grito" else 0) - 1.5 * baixa
    topo = [(math.cos(a) * 23.8, math.sin(a) * 26.4 + 1.5 * baixa)
            for a in (math.pi * lerp(1.06 - 0.06 * baixa, 1.94 + 0.06 * baixa, i / 16) for i in range(17))]
    f = (8.5 if baixa <= 1 else 11.5) * baixa
    franja = [(21.5, -2 + f * 0.4), (17, -13 + f), (11.5, -9.5 + f), (7, -15 + f), (1, -10 + f), (-5, -16 + f), (-10, -10.5 + f),
              (-16, -14 + f), (-21.5, -2 + f * 0.4)]

    def pele(dt):
        dt.poli(PELE_ESCURA, [(x, y + 3.2) for x, y in franja] + [(-30, -30), (30, -30)])
        if not baixa:
            dt.elipse((242, 200, 142), -9, -9, 5, 2.6)
    b.peca([("c", [(0, -24), (13, -20.5), (20.8, -9), (21.4, 3), (17.6, 14.5), (9, queixo - 3), (0, queixo), (-9, queixo - 3),
                   (-17.6, 14.5), (-21.4, 3), (-20.8, -9), (-13, -20.5)])], PELE, sombra=4.2, dentro=pele)

    def fios(dt):
        dt.linha([(-14, -19 + f * 0.5), (-5, -23 + f * 0.4), (6, -22.5 + f * 0.4)], 2.2, (92, 62, 42))
        for x, y in ((-10, -13), (1, -13), (11, -12)):
            dt.linha([(x * 0.6, -22 + f * 0.6), (x, y + f)], 1.0, (24, 14, 8))
    b.peca([("p", topo + franja)], CABELO, dentro=fios, sombra=3, escuro=(150, 140, 140), claro=(30, 22, 14))
    y = d
    for lado in (-1, 1):  # sobrancelhas
        if rosto == "triste":
            if baixa <= 1:  # mais caída que isso, a franja cobre
                b.linha([(lado * 15.5, -2.6 + y), (lado * 10, -5.6 + y), (lado * 4.6, -8.6 + y)], 2.4, CABELO)
        elif rosto == "grito":
            b.linha([(lado * 16, -5), (lado * 10.5, -9.5), (lado * 5, -7.5)], 2.6, CABELO)
        else:
            b.linha([(lado * 16, -6), (lado * 10.5, -9.8), (lado * 4.8, -8.6)], 2.6, CABELO)
    for lado in (-1, 1):  # olhos
        cx = lado * 9.2
        if rosto == "grito" or rosto == "pisca":
            b.linha([(cx - 5, 2.6), (cx - 3.2, -0.4), (cx, -1.6), (cx + 3.2, -0.4), (cx + 5, 2.6)], 2.4)
        elif rosto == "triste":  # pálpebras baixas
            b.elipse(PELE_ESCURA, cx, 0.2 + y, 5.2, 4.0)
            b.elipse(PELE, cx, -0.6 + y, 4.8, 3.6)
            b.linha([(cx - 4.8, 2.2 + y), (cx - 2.4, 4.2 + y), (cx + 2.4, 4.2 + y), (cx + 4.8, 2.2 + y)], 2.2)
            if lado < 0 and baixa <= 1:  # uma lágrima
                b.peca([("c", [(cx - 2, 6.6 + y), (cx + 0.2, 10.6 + y), (cx - 2, 12.6 + y), (cx - 4.2, 10.6 + y)])], (150, 214, 255), o=0.9,
                       sombra=0, luz=0.8)
        else:
            b.elipse(CONTORNO, cx, 0.2, 5.0, 5.6)
            b.elipse((252, 250, 245), cx, 0.7, 4.1, 4.6)
            b.elipse((44, 28, 18), cx + 0.5, 0.9, 2.8, 3.4)
            b.elipse((255, 255, 255), cx - 0.6, -0.8, 1.1, 1.2)
            b.linha([(cx - 4.8, -2.4), (cx, -5.2), (cx + 4.8, -2.4)], 1.8)
        b.veu((235, 100, 84), 110 if rosto != "triste" else 60, lado * 13, 9.5 + y, 5.6, 3.2)
    b.linha([(0.6, 3 + y), (2.6, 8.6 + y * 0.9), (-1.4, 9.4 + y * 0.9)], 1.6, PELE_ESCURA)  # nariz
    if rosto == "grito":
        boca = [(-11, 11.5), (0, 12.6), (11, 11.5), (9.6, 18), (4.6, 23), (-4.6, 23), (-9.6, 18)]
    elif rosto in ("sorriso", "pisca"):
        boca = [(-10, 11.5), (0, 13), (10, 11.5), (7.5, 17.5), (3, 20), (-3, 20), (-7.5, 17.5)]
    else:
        boca = None
    if boca:
        fundo = 23 if rosto == "grito" else 20

        def dentes(dt):
            dt.elipse((222, 92, 100), 0, fundo + 0.5, 6, 3.6)
            dt.poli((250, 250, 246), [(-14, 8), (14, 8), (14, 14.4), (0, 15.4), (-14, 14.4)])
        b.peca([("c", boca)], (116, 20, 30), o=1.5, sombra=0, luz=0, dentro=dentes)
    else:
        if baixa <= 1:
            yb = 14 + y * 0.55
            b.linha([(-5.6, yb + 2.4), (-2.6, yb - 0.4), (2.6, yb - 0.4), (5.6, yb + 2.4)], 2.1)


def _cabeca_costas(b):
    """Cabeça de costas, um pouco virada para a direita e para cima: o cabelo, a orelha e a beirada do rosto."""
    b.peca([("e", -21, 4, 4.6, 7)], PELE, sombra=1.6, luz=0)

    def pele(d):
        d.poli(PELE_ESCURA, [(8, -20), (17, -14), (15, 2), (12, 22), (0, 26), (-20, 26), (-20, -20)])
    b.peca([("c", [(2, -23), (16, -18), (22, -8), (23.6, -2), (27.2, 3.4), (24.4, 6.4), (24.6, 10), (23, 15), (14, 22), (2, 24),
                   (-12, 20), (-20, 8), (-20, -8), (-12, -20)])], PELE, sombra=2.4, dentro=pele)
    b.linha([(20.6, -8.6), (23.4, -8.2)], 2.2, CABELO)  # a ponta da sobrancelha e dos cílios
    b.linha([(20.8, -1.6), (23.6, -2.2)], 1.8)
    cab = [(-2, -27.5), (10, -25), (19, -18), (21.5, -10), (17.5, -8), (16.4, 0), (13, 1.5), (10, -2), (7, 3), (8, 14), (4, 20), (0, 17),
           (-4, 21), (-9, 18), (-13, 20), (-17, 13), (-22, 8), (-24.6, -4), (-21, -18), (-12, -26)]

    def fios(d):
        d.linha([(-15, -17), (-6, -22.5), (5, -22)], 2.4, (92, 62, 42))
        for a, c in (((-12, -10), (-13, 10)), ((-4, -12), (-4, 12)), ((4, -12), (3, 8)), ((-18, -6), (-18, 6))):
            d.linha([a, c], 1.1, (24, 14, 8))
        d.elipse((24, 14, 8), -2, -14, 1.6, 1.2)  # redemoinho
    b.peca([("c", cab)], CABELO, dentro=fios, sombra=3.4, escuro=(150, 140, 140), claro=(30, 22, 14))
    b.peca([("e", 11.5, 5.5, 4.6, 6.8)], PELE, sombra=1.6, luz=1,
           dentro=lambda d: d.elipse(PELE_ESCURA, 11.8, 5.8, 2.2, 4))


def _cabeca_lado(b, olhos="abertos"):
    """Cabeça de lado (para a direita), olhando para baixo, do mesmo jeito do estudante da tela do ENEM."""
    franja = [(-13, 1), (-9, -8), (-3.5, -6.5), (2.5, -13), (8, -8), (14, -14), (18.5, -9), (22.5, -11)]
    topo = [(math.cos(math.radians(a)) * 25.4, math.sin(math.radians(a)) * 25.6 - 1) for a in range(-22, -229, -12)]

    def pele(d):
        d.poli(PELE_ESCURA, [(x, y + 3) for x, y in franja] + [(26, -30), (-30, -30), (-30, 10)])
    b.peca([("c", [(0, -23), (13, -19.5), (20, -9), (21, 0), (27.5, 5.2), (26, 9.4), (20.6, 10.4), (18.5, 16), (12, 21.8), (2, 22.8),
                   (-9, 20), (-18, 12), (-22, 0), (-18, -14), (-9, -21)])], PELE, sombra=4, dentro=pele)

    def fios(d):
        d.linha([(-15, -16), (-5, -22), (6, -22)], 2.4, (92, 62, 42))
        for a, c in (((-16, -10), (-15, 6)), ((-8, -14), (-8, -2)), ((2, -18), (2, -10)), ((10, -18), (13, -11))):
            d.linha([a, c], 1.1, (24, 14, 8))
    b.peca([("p", topo + franja)], CABELO, dentro=fios, sombra=3, escuro=(150, 140, 140), claro=(30, 22, 14))
    b.peca([("e", -9, 4.5, 4.6, 6)], PELE, sombra=1.4, luz=0, dentro=lambda d: d.elipse(PELE_ESCURA, -8.4, 4.8, 2.2, 3.4))
    for cx, cy, sob in ((3.4, 1.6, ((-5.4, -3.4), (3.6, -9.8))), (15.6, 1.2, ((4.6, -3.2), (-2.6, -8.8)))):
        if olhos == "fechados":
            b.linha([(cx - 4, cy + 0.8), (cx, cy + 2.8), (cx + 4, cy + 0.8)], 2.2)
            b.linha([(cx + sob[0][0], cy + sob[0][1]), (cx + sob[1][0], cy + sob[1][1])], 2.7, CABELO)
            continue
        b.elipse(CONTORNO, cx, cy + 0.8, 4.4, 4.2)
        b.elipse((244, 242, 238), cx, cy + 1.2, 3.6, 3.3)
        b.elipse((44, 28, 18), cx + 1.4, cy + 2.8, 2.3, 2.1)
        b.elipse((255, 255, 255), cx + 0.8, cy + 2.0, 0.8, 0.8)
        b.peca([("e", cx, cy - 2.4, 4.6, 3.1)], PELE, o=0, sombra=0, luz=0)  # pálpebra pesada
        b.linha([(cx - 4.2, cy + 1.0), (cx, cy - 0.2), (cx + 4.2, cy + 0.4)], 1.7)
        b.linha([(cx + sob[0][0], cy + sob[0][1]), (cx + sob[1][0], cy + sob[1][1])], 2.7, CABELO)
    b.veu((235, 100, 84), 60, 6, 10.5, 5, 3)
    b.peca([("c", [(3.0, 7.4), (5.0, 11.6), (3.0, 13.8), (1.0, 11.6)])], (150, 214, 255), o=0.9, sombra=0, luz=0.8)  # uma lágrima
    b.linha([(8.4, 18.2), (11.4, 15.2), (16, 15.6)], 2.1)


# ---------------------------------------------------------------- poses (cada uma desenha o corpo; a cabeça é à parte)
def _ik(a, b, l1, l2, dobra):
    return ve._ik(a, b, l1, l2, dobra)


def _frente(b, p):
    """Corpo de frente ou de costas, a partir das juntas."""
    costas = p.get("costas", False)
    for lado, j, t in zip((-1, 1), p["joelhos"], p["pes"]):
        hx, hy = p["quadril"]
        _perna(b, (hx + lado * 14, hy), j, t, lado, costas)
    _calcao(b, p["quadril"], p["joelhos"], costas)
    maos = p.get("maos_tipo", ("solta", "solta"))
    frente = p.get("na_frente", (False, False))
    for i, lado in enumerate((-1, 1)):
        _braco(b, p["ombros"][i], p["cots"][i], p["maos"][i], ("braco",) if frente[i] else ("braco", "ante"))
        if not frente[i]:
            (_punho if maos[i] == "punho" else _mao_solta)(b, p["maos"][i], lado)
    _camisa(b, p["peito"], p["quadril"], p["ombros"], p["cots"], costas, p.get("numero", True), p.get("dobras", ()),
            p.get("giro_num", 0), p.get("cava", (1, 1)))
    if p.get("gola", True) and not costas:
        _gola(b, p["peito"], p.get("pescoco", (p["peito"][0], p["peito"][1] - 24)))
    elif costas:
        sx, sy = p["peito"]
        b.peca([("m", (sx, sy - 10), (sx + 1, sy - 26), 9.2, 8.8)], PELE, sombra=4, luz=0)
        b.peca([("c", [(sx - 16, sy - 9), (sx, sy - 5), (sx + 16, sy - 9), (sx + 14, sy - 3), (sx, sy + 1), (sx - 14, sy - 3)])], VERDE,
               o=1.2, sombra=1.2, luz=0.6, contorno=VERDE_ESCURO)
    for i, lado in enumerate((-1, 1)):
        if frente[i]:
            _braco(b, p["ombros"][i], p["cots"][i], p["maos"][i], ("ante",))
            (_punho if maos[i] == "punho" else _mao_solta)(b, p["maos"][i], lado)


def pose_punho(f):
    """Comemorando com o punho no alto. f: 0 a 1, a volta do soco no ar."""
    s = math.sin(f * 2 * math.pi)
    return {"corpo": _frente, "cabeca": (-1, -230 + s * 1.2), "giro": 5, "rosto": "sorriso",
            "quadril": (2, -112), "peito": (-2, -190 + s), "ombros": [(-30, -187 + s), (28, -193 + s * 2)],
            "cots": [(-60, -158 + s * 3), (54, -230 + s * 4)], "maos": [(-47, -200 - s * 5), (42, -283 + s * 8)],
            "joelhos": [(-21, -63), (25, -64)], "pes": [(-27, -14), (32, -15)],
            "maos_tipo": ("punho", "punho"), "na_frente": (True, False), "pescoco": (-1, -210 + s),
            "dobras": [((20, -176), (8, -158)), ((24, -160), (14, -146))], "cava": (1, 0)}


def pose_salto(f):
    """No ar, de braços abertos em V, gritando."""
    s = math.sin(f * 2 * math.pi)
    return {"corpo": _frente, "cabeca": (0, -233 + s), "giro": -4, "rosto": "grito",
            "quadril": (0, -112), "peito": (0, -192), "ombros": [(-29, -194), (29, -194)],
            "cots": [(-62, -226 - s * 3), (60, -230 + s * 3)], "maos": [(-74, -272 - s * 6), (72, -277 + s * 6)],
            "joelhos": [(-46, -84 + s * 2), (36, -66 - s)], "pes": [(-28, -44 + s * 4), (62, -26 - s * 3)],
            "maos_tipo": ("punho", "punho"), "pescoco": (0, -216),
            "dobras": [((-20, -178), (-8, -160)), ((20, -178), (8, -160)), ((-22, -160), (-14, -148)), ((22, -160), (14, -148))],
            "cava": (0, 0)}


def pose_terceiro(f):
    """De pé, ombros caídos, cabeça baixa. f: 0 a 1, o peito cheio."""
    d = 1.6 * f
    return {"corpo": _frente, "cabeca": (0, -214 - d * 1.2), "giro": 0, "rosto": "triste", "baixa": 0.8,
            "quadril": (0, -110), "peito": (0, -184 - d), "ombros": [(-28, -174 - d), (28, -174 - d)],
            "cots": [(-39, -130 - d * 0.6), (39, -130 - d * 0.6)], "maos": [(-36, -86 - d * 0.4), (36, -86 - d * 0.4)],
            "joelhos": [(-17, -60), (17, -60)], "pes": [(-20, -14), (20, -14)], "pescoco": (0, -200), "numero": False}


def pose_quarto(f):
    """Curvado para a frente, com as mãos nos joelhos."""
    d = 2.4 * f
    return {"corpo": _corpo_curvado, "cabeca": (0, -144 - d), "giro": 0, "rosto": "triste", "baixa": 1.25, "d": d}


def _corpo_curvado(b, p):
    d = p["d"]
    joelhos, pes = [(-25, -60), (25, -60)], [(-23, -14), (23, -14)]
    hx, hy = 0, -104
    for lado, j, t in zip((-1, 1), joelhos, pes):
        _perna(b, (lado * 16, hy), j, t, lado)
    _calcao(b, (hx, hy), joelhos)
    ombros = [(-33, -150 - d), (33, -150 - d)]
    cots = [(-55, -108 - d * 0.5), (55, -108 - d * 0.5)]
    maos = [(-29, -66), (29, -66)]
    for i in range(2):
        _braco(b, ombros[i], cots[i], maos[i])
    _camisa_curvada(b, ombros, cots, hy, d)
    for i, lado in enumerate((-1, 1)):  # as mãos apoiadas no joelho, dedos para dentro
        x, y = maos[i]

        def dentro(dt, x=x, y=y, lado=lado):
            for k in range(3):
                dt.linha([(x - lado * 2, y + 1 + k * 3.4), (x - lado * 11, y + 3.4 + k * 3.4)], 1.1, PELE_ESCURA)
        dedos = [("m", (x - lado * 1, y - 1.4 + k * 3.4), (x - lado * 10, y + 1.6 + k * 3.4), 2.7, 2.3) for k in range(4)]
        b.peca([("e", x + lado * 1, y + 2, 8.4, 8.6), ("m", (x + lado * 2, y - 4), (x - lado * 4, y - 8), 2.9, 2.4)] + dedos, PELE, o=1.9,
               sombra=2.2, dentro=dentro)


def _camisa_curvada(b, ombros, cots, hy, d):
    (ex, ey), (dx, dy) = ombros
    tronco = [(-15, ey - 18), (0, ey - 21), (15, ey - 18), (dx, dy - 9), (dx + 5, dy + 4), (30, -124), (27, hy - 10), (0, hy - 6),
              (-27, hy - 10), (-30, -124), (ex - 5, ey + 4), (ex, ey - 9)]
    formas = [("c", tronco)]
    mangas = []
    for o, c in zip(ombros, cots):
        fim = _meio(o, c, 0.6)
        mangas.append((o, fim))
        formas += [("p", _quad(o, fim, 13.5, 13.5)), ("e", o[0], o[1], 13, 13)]

    def dentro(dt):
        dt.elipse(AMARELO_ESCURO, 0, -122, 22, 20)  # a sombra da cabeça no peito
        for (o, fim), lado in zip(mangas, (-1, 1)):
            x, y = o
            dt.linha([(x - lado * 2, y + 14), (x - lado * 4, y + 24)], 2.0, CONTORNO)
            dt.linha([(x - lado * 3, y + 12), (x - lado * 12, y - 2)], 1.6, AMARELO_ESCURO)
            dt.poli(VERDE, _quad(o, fim, 18, 18, 0.80, 1.05))
            dt.poli(VERDE_ESCURO, _quad(o, fim, 18, 18, 0.78, 0.81))
            dt.linha([(lado * 24, hy - 14), (lado * 10, hy - 20)], 1.8, AMARELO_ESCURO)
    b.peca(formas, AMARELO, dentro=dentro, sombra=4.5, escuro=(232, 196, 120))


def pose_costas(f):
    d = 1.4 * f
    return {"corpo": _frente, "costas": True, "cabeca": (1, -229 - d * 1.2), "giro": 4, "rosto": "costas",
            "quadril": (0, -112), "peito": (0, -190 - d), "ombros": [(-29, -186 - d), (29, -186 - d)],
            "cots": [(-39, -140 - d * 0.6), (39, -140 - d * 0.6)], "maos": [(-37, -97 - d * 0.4), (38, -97 - d * 0.4)],
            "joelhos": [(-17, -62), (17, -62)], "pes": [(-20, -14), (20, -14)], "maos_tipo": ("solta", "punho")}


def pose_sentado(f):
    d = 1.5 * f
    return {"corpo": _corpo_sentado, "cabeca": (38, -115 - d * 1.3), "giro": -25, "rosto": "lado", "d": d}


def _pe_lado(b, torn, escuro=False):
    tx, ty = torn
    cor = VERMELHO if not escuro else (160, 20, 26)

    def dentro(dt):
        dt.poli((110, 12, 18), [(tx - 14, ty + 6), (tx + 28, ty + 6), (tx + 28, ty + 14), (tx - 14, ty + 14)])
        for i in range(3):
            dt.linha([(tx + 4 + i * 4.4, ty - 8 + i * 2.6), (tx + 7.4 + i * 4.4, ty - 2 + i * 2.4)], 1.5, BRANCO)
    b.peca([("c", [(tx - 9, ty - 6), (tx + 4, ty - 8), (tx + 13, ty - 2), (tx + 23, ty + 3), (tx + 25, ty + 9), (tx + 8, ty + 10), (tx - 10, ty + 10),
                   (tx - 11, ty + 2)])], cor, dentro=dentro)


def _perna_lado(b, quadril, joelho, torn, escuro=False):
    pele = lerp_cor(PELE, (60, 40, 50), 0.28) if escuro else PELE
    b.peca([("m", quadril, joelho, 15, 11.5), ("m", joelho, torn, 11, 7.6)], pele)
    ini = _meio(joelho, torn, 0.4)
    branco = (176, 178, 192) if escuro else BRANCO

    def meia(d):
        d.poli(VERDE_ESCURO if escuro else VERDE, _quad(ini, torn, 14, 12, 0.02, 0.17))
        d.poli(branco, _quad(ini, torn, 14, 12, 0.07, 0.115))
    b.peca([("p", _quad(ini, torn, 10.6, 8.4)), ("e", torn[0], torn[1], 8.4, 8)], branco, dentro=meia, escuro=(186, 190, 208))
    _pe_lado(b, torn, escuro)


def _corpo_sentado(b, p):
    """Sentado na grama, de lado, com os braços apoiados nos joelhos."""
    d = p["d"]
    pele_t = lerp_cor(PELE, (60, 40, 50), 0.28)
    _perna_lado(b, (6, -16), (48, -56), (72, -10), True)
    # braço de trás
    ombro_t = (14, -84 - d)
    cot_t = (52, -66 - d * 0.5)
    mao_t = (83, -40 - d * 0.2)
    b.peca([("m", ombro_t, cot_t, 9.5, 8), ("m", cot_t, mao_t, 8, 6.2)], pele_t)
    b.peca([("e", mao_t[0] + 3, mao_t[1] + 4, 7, 7.6)], pele_t)
    # calção e perna da frente
    quadril, joelho, torn = (0, -17), (39, -57), (57, -10)
    _perna_lado(b, quadril, joelho, torn)

    def calcao(dt):
        dt.linha([(-10, -14), _meio(quadril, joelho, 0.6)], 4.4, BRANCO)
        dt.linha([(4, -32), (16, -24)], 1.6, AZUL_ESCURO)
        dt.linha([(0, -6), (14, -12)], 1.6, AZUL_ESCURO)
    b.peca([("c", [(-17, -3), (-21, -18), (-16, -34), (2, -38), (16, -30), (16, -8), (4, -1)]),
            ("p", _quad(quadril, joelho, 17, 18, 0.0, 0.62))], AZUL, dentro=calcao, escuro=(170, 170, 190))
    # camisa: as costas curvadas
    y = -d
    tronco = [(-18, -26), (-25, -44), (-26, -64 + y * 0.5), (-18, -84 + y), (-2, -98 + y), (14, -101 + y), (24, -94 + y), (29, -78 + y),
              (24, -56 + y * 0.5), (20, -38), (12, -28), (-4, -23)]

    def camisa(dt):
        for a, c in (((24, -50), (6, -56)), ((20, -40), (2, -42)), ((-22, -40), (-8, -46))):
            dt.linha([a, c], 1.8, AMARELO_ESCURO)
        dt.poli((255, 228, 70), [(-20, -60 + y), (-12, -84 + y), (2, -94 + y), (4, -88 + y), (-6, -78 + y), (-12, -58 + y)])
        dt.poli(VERDE, [(8, -104 + y), (26, -100 + y), (30, -88 + y), (25, -88 + y), (20, -95 + y), (8, -98 + y)])
    b.peca([("c", tronco)], AMARELO, dentro=camisa, sombra=4.5, escuro=(232, 196, 120))
    b.peca([("m", (14, -94 + y), (30, -106 + y), 9, 8.6)], PELE, sombra=4, luz=0)
    # braço da frente, apoiado no joelho
    ombro, cot, mao = (2, -82 + y), (43, -69 + y * 0.5), (74, -42 + y * 0.2)
    b.peca([("m", ombro, cot, 10, 8.4), ("m", cot, mao, 8.6, 6.6)], PELE)
    dedos = [("m", (mao[0] + 4, mao[1] + 3 + i * 1.6), (mao[0] + 8 - i * 2.2, mao[1] + 15 + i * 0.8), 2.7, 2.2) for i in range(4)]
    b.peca([("e", mao[0] + 3, mao[1] + 4, 8, 8)] + dedos, PELE, o=1.9, sombra=2,
           dentro=lambda dt: [dt.linha([(mao[0] + 6 - i * 2, mao[1] + 8), (mao[0] + 6 - i * 2.2, mao[1] + 16)], 1.0, PELE_ESCURA) for i in range(3)])
    fim = _meio(ombro, cot, 0.62)

    def manga(dt):
        dt.poli(VERDE, _quad(ombro, fim, 18, 18, 0.80, 1.05))
        dt.poli(VERDE_ESCURO, _quad(ombro, fim, 18, 18, 0.78, 0.81))
        dt.linha([(ombro[0] + 2, ombro[1] + 10), (ombro[0] + 14, ombro[1] + 6)], 1.6, AMARELO_ESCURO)
    b.peca([("p", _quad(ombro, fim, 14, 13.5)), ("e", *ombro, 14, 14)], AMARELO, dentro=manga, escuro=(232, 196, 120))


def _medalha(b, pescoco, alvo, cores, r=13.5, meia=13):
    """Fita verde e amarela saindo dos dois lados do pescoço até a medalha, no alvo. Com meia = 0, uma fita só."""
    base, escura, clara = cores
    x, y = alvo
    for lado in (-1, 1) if meia else (1,):
        a = (pescoco[0] + lado * meia, pescoco[1])
        c = (x + lado * (3 if meia else 0), y - r + 1)
        b.peca([("p", _quad(a, c, 4.6, 4.2))], VERDE, o=1.3, sombra=1.2, luz=0,
               dentro=lambda d, a=a, c=c: d.poli(AMARELO, _quad(a, c, 1.7, 1.5, -0.1, 1.1)))
    b.peca([("e", x, y - r + 0.5, 4, 3.4)], escura, o=1.4, sombra=0, luz=0.8)

    def dentro(d):
        d.elipse(escura, x, y, r - 2.4, r - 2.4)
        d.elipse(base, x + 0.3, y + 0.3, r - 4, r - 4)
        d.poli(clara, ve.estrela_pts(x - 0.2, y - 0.2, r * 0.58, r * 0.25))
    b.peca([("e", x, y, r, r)], base, dentro=dentro, o=1.9, sombra=2.6, luz=2.0, escuro=(190, 176, 176), claro=(50, 46, 40))
    b.elipse((255, 255, 250), x - r * 0.45, y - r * 0.5, 2.0, 1.5)


POSES = {"semifinal": pose_punho, "final": pose_salto, "quartas": pose_sentado, "terceiro": pose_terceiro, "quarto": pose_quarto,
         "vice": pose_costas}
LIMITES_POSE = {"semifinal": (-82, -306, 68, 6), "final": (-100, -302, 98, 6), "quartas": (-36, -150, 106, 6),
                "terceiro": (-64, -252, 64, 6), "quarto": (-76, -186, 76, 6), "vice": (-64, -268, 70, 6)}


# ---------------------------------------------------------------- estádio
BASE_TORCIDA = 342  # onde começam as placas de LED
CAMPO_Y = 360  # e onde começa o gramado
ESQ, DIR = -134, 934  # pontas da janela
TORRES = ((-76, 100), (876, 100))  # refletores

CLIMAS = {
    "festa": {"ceu": [(0, (6, 8, 28)), (0.6, (32, 28, 70)), (1, (72, 54, 110))], "lotacao": 1.0, "luz_gente": (0.44, 0.40),
              "campo": ((26, 98, 46), (38, 126, 60)), "estrelas": 90},
    "chuva": {"ceu": [(0, (30, 36, 50)), (0.7, (70, 80, 102)), (1, (98, 108, 130))], "lotacao": 0.5, "luz_gente": (0.46, 0.30),
              "campo": ((58, 92, 72), (70, 108, 84)), "estrelas": 0},
    "saudade": {"ceu": [(0, (14, 14, 40)), (0.6, (44, 38, 88)), (1, (86, 66, 120))], "lotacao": 0.94, "luz_gente": (0.48, 0.34),
                "campo": ((36, 92, 66), (48, 112, 80)), "estrelas": 70},
}


def _teto_y(x):
    """Bordas de baixo e de cima da cobertura, como na capa."""
    k = ((x - 400) / 400) ** 2
    return 196 - 22 * k, 180 - 30 * k


def _degrade(w, h, paradas):
    faixa = pygame.Surface((1, 64))
    for i in range(64):
        faixa.set_at((0, i), _cor_em(paradas, i / 63))
    return pygame.transform.smoothscale(faixa, (max(1, round(w)), max(2, round(h))))


def _somar(s, img, centro):
    s.blit(img, img.get_rect(center=centro), special_flags=pygame.BLEND_RGB_ADD)


def _ceu(s, mm, clima, rnd):
    w, h = s.get_size()
    s.blit(_degrade(w, mm.v(205), clima["ceu"]), (0, 0))
    for _ in range(clima["estrelas"]):
        x, y = rnd.uniform(ESQ, DIR), rnd.uniform(0, 150)
        c = rnd.randint(110, 235)
        pygame.draw.circle(s, (c, c, min(255, c + 20)), mm.p(x, y), mm.v(rnd.choice((0.6, 0.6, 0.8, 1.1))))
    if not clima["estrelas"]:  # nuvens pesadas
        alto = round(mm.v(205))
        nuvens = ve.manchas(w, alto, 41, max(2, round(mm.v(64))), 70, 255)
        s.blit(nuvens, (0, 0), special_flags=pygame.BLEND_RGB_MULT)


def _estrutura(s, mm):
    """Arquibancadas vazias, cobertura e torres."""
    pygame.draw.polygon(s, (26, 28, 48), mm.pts([(x, _teto_y(x)[0] - 8) for x in range(ESQ, DIR + 20, 20)] + [(DIR + 10, 362), (ESQ, 362)]))
    for y in range(206, 262, 9):
        pygame.draw.line(s, (36, 38, 62), mm.p(ESQ, y + 8), mm.p(DIR, y + 8), max(1, round(mm.v(1.4))))
    for y in range(292, 342, 11):
        pygame.draw.line(s, (40, 42, 68), mm.p(ESQ, y + 4), mm.p(DIR, y + 4), max(1, round(mm.v(1.6))))


def _anel(s, mm):
    """O anel entre as duas arquibancadas, com a fita de luz."""
    pygame.draw.rect(s, (12, 13, 24), mm.ret(ESQ, 263, DIR - ESQ, 13))
    pygame.draw.rect(s, (40, 44, 70), mm.ret(ESQ, 262.4, DIR - ESQ, 1.4))
    for x in range(ESQ, DIR, 14):
        pygame.draw.rect(s, (74, 128, 184), mm.ret(x, 268.4, 8, 1.6))


def _cobertura(s, mm, acesas=True):
    xs = list(range(ESQ - 6, DIR + 20, 20))
    baixo = [(x, _teto_y(x)[0]) for x in xs]
    cima = [(x, _teto_y(x)[1]) for x in xs]
    pygame.draw.polygon(s, (20, 22, 36), mm.pts(baixo + cima[::-1]))
    pygame.draw.lines(s, (66, 70, 98), False, mm.pts(cima), max(1, round(mm.v(1.8))))
    pygame.draw.lines(s, (10, 10, 18), False, mm.pts(baixo), max(1, round(mm.v(1.4))))
    for x in range(ESQ, DIR, 26):
        yb, yc = _teto_y(x)
        pygame.draw.line(s, (36, 38, 58), mm.p(x, yc + 2), mm.p(x + 8, yb - 2), max(1, round(mm.v(1.2))))
        pygame.draw.line(s, (30, 32, 50), mm.p(x + 18, yc + 2), mm.p(x + 8, yb - 2), max(1, round(mm.v(1.2))))
    for x in range(ESQ, DIR, 16):
        pygame.draw.circle(s, (226, 224, 200) if acesas else (112, 118, 134), mm.p(x, _teto_y(x)[0] - 2), mm.v(1.5))


def _torre(s, mm, tx, ty, acesa=True):
    cor = (26, 28, 42)
    for dx in (-8, 8):
        pygame.draw.line(s, cor, mm.p(tx + dx, 205), mm.p(tx + dx * 0.6, ty + 24), max(1, round(mm.v(2.6))))
    for y in range(ty + 30, 200, 14):
        pygame.draw.line(s, cor, mm.p(tx - 8, y + 14), mm.p(tx + 8, y), max(1, round(mm.v(1.6))))
        pygame.draw.line(s, cor, mm.p(tx + 8, y + 14), mm.p(tx - 8, y), max(1, round(mm.v(1.6))))
    pygame.draw.rect(s, (12, 12, 20), mm.ret(tx - 41, ty - 29, 82, 58), border_radius=round(mm.v(4)))
    pygame.draw.rect(s, (40, 42, 58), mm.ret(tx - 39, ty - 27, 78, 54), border_radius=round(mm.v(3)))
    for i in range(5):
        for j in range(3):
            c = mm.p(tx - 30 + i * 15, ty - 17 + j * 17)
            pygame.draw.circle(s, (16, 16, 24), c, mm.v(7))
            pygame.draw.circle(s, (255, 250, 226) if acesa else (74, 80, 94), c, mm.v(5.8))
            if not acesa:
                pygame.draw.circle(s, (112, 120, 136), (c[0] - mm.v(1.6), c[1] - mm.v(1.6)), mm.v(1.8))


def _brilho_torre(s, m, tx, ty, forca=1.0):
    for raio, cor, ex in ((190, (44, 42, 34), 1.4), (90, (90, 84, 64), 1.5), (46, (170, 160, 124), 1.5)):
        _somar(s, ve.brilho_radial(m.v(raio), m.v(raio * 0.86), tuple(int(c * forca) for c in cor), ex), m.p(tx, ty))


def _gente(rnd, clima):
    """Os torcedores: (faixa, x, y, tamanho, camisa, pele, cabelo, jeito), de trás para a frente."""
    camisas = [AMARELO] * 9 + [VERDE] * 4 + [BRANCO] * 2 + [AZUL] * 3 + [(220, 60, 50), (240, 140, 30), (96, 96, 108)]
    cinzas = [(96, 100, 116), (70, 76, 100), (120, 120, 130)]
    fileiras = [(203 + 9 * i, 0.92, i // 4) for i in range(7)] + [(285 + 10.5 * i, 1.14, 2 + i // 3) for i in range(6)]
    pessoas = []
    for y, e, faixa in fileiras:
        x = ESQ - 8 + rnd.uniform(0, 10)
        while x < DIR + 8:
            corredor = abs(((x - 400) * (1.0 - (y - 200) / 1500) + 1000) % 190 - 95) < 5  # escadas
            if not corredor and rnd.random() < clima["lotacao"]:
                camisa = rnd.choice(camisas if clima["lotacao"] > 0.6 or rnd.random() < 0.72 else cinzas)
                pessoas.append((faixa, x + rnd.uniform(-1.6, 1.6), y + rnd.uniform(-1, 1), e, camisa, rnd.choice(ve.PELES),
                                rnd.choice(ve.CABELOS_TORCIDA), rnd.random()))
            x += 10 * e * rnd.uniform(0.9, 1.12)
    return pessoas


def _torcedor(s, mm, pessoa, clima, erguidos=False):
    _, x, y, e, camisa, pele, cabelo, jeito = pessoa
    a, g = clima["luz_gente"]
    luz = (a + g * (y - 190) / 150) * (1 - 0.34 * min(1.0, ((x - 400) / 560) ** 2))

    def noite(cor, f=1.0):
        cinza = sum(cor) / 3
        return lerp_cor((6, 8, 24), lerp_cor(cor, (cinza, cinza, cinza + 12), 0.2), min(1.0, luz * f))
    c, p = noite(camisa, 1.12), noite(pele, 0.88)
    w = 9.2 * e
    if erguidos or jeito < 0.1 and clima["lotacao"] >= 1:
        for lado in (-1, 1):
            capsula(s, p, mm.p(x + lado * w * 0.42, y + 2 * e), mm.p(x + lado * (w * 0.42 + 1.8 + jeito * 1.6), y - 8.4 * e), mm.v(1.25 * e), mm.v(1.05 * e))
        if jeito > 0.82:  # cachecol esticado
            pygame.draw.line(s, noite((250, 215, 40), 1.1), mm.p(x - w * 0.7, y - 8.6 * e), mm.p(x + w * 0.7, y - 8.6 * e), max(1, round(mm.v(2.4 * e))))
    pygame.draw.rect(s, noite(camisa, 0.66), mm.ret(x - w / 2, y, w, 11 * e), border_radius=round(mm.v(3 * e)))
    pygame.draw.rect(s, c, mm.ret(x - w / 2, y, w * 0.72, 11 * e), border_radius=round(mm.v(3 * e)))
    pygame.draw.circle(s, p, mm.p(x, y - 3.2 * e), mm.v(3.5 * e))
    pygame.draw.circle(s, noite(cabelo, 0.9), mm.p(x, y - 4.2 * e), mm.v(3.6 * e), draw_top_left=True, draw_top_right=True)
    if clima["lotacao"] < 0.7 and jeito > 0.9:  # guarda-chuva
        cor = noite([(190, 50, 50), (50, 80, 160), (60, 130, 80), (210, 190, 70), (110, 70, 130)][int(jeito * 1000) % 5], 0.9)
        topo = [(x + math.cos(t) * 9 * e, y - 8 * e + math.sin(t) * 7.5 * e) for t in (math.pi + i * math.pi / 10 for i in range(11))]
        pygame.draw.polygon(s, cor, mm.pts(topo))
        pygame.draw.lines(s, noite((20, 20, 30)), False, mm.pts(topo), max(1, round(mm.v(0.7))))


def _placas(m, textos, cores, apagada=1.0):
    """Faixa das placas de LED, com duas voltas do texto, para correr sem emenda. Devolve (imagem, largura da volta)."""
    f = ve.fonte("letreiro", max(8, round(m.v(13.5))))
    alto = round(m.v(17))
    blocos = []
    for i, msg in enumerate(textos):
        img = f.render(msg, True, cores[i % len(cores)][1])
        larg = img.get_width() + round(m.v(70))
        s = pygame.Surface((larg, alto))
        s.fill(cores[i % len(cores)][0])
        s.blit(img, img.get_rect(center=(larg // 2, alto // 2)))
        for lado in (round(m.v(16)), larg - round(m.v(16))):
            pygame.draw.polygon(s, cores[i % len(cores)][1], ve.estrela_pts(lado, alto / 2, m.v(5), m.v(2.1)))
        blocos.append(s)
    volta = sum(b.get_width() for b in blocos)
    n = math.ceil(m.v(DIR - ESQ) / volta) + 1
    faixa = pygame.Surface((volta * n, alto))
    x = 0
    for _ in range(n):
        for b in blocos:
            faixa.blit(b, (x, 0))
            x += b.get_width()
    escuro = pygame.Surface((faixa.get_width(), 1))  # linhas de LED
    escuro.set_alpha(70)
    for y in range(0, alto, max(3, round(m.v(2.4)))):
        faixa.blit(escuro, (0, y))
    faixa.fill((round(255 * apagada),) * 3, special_flags=pygame.BLEND_RGB_MULT)
    return faixa, volta


def _gramado(s, mm, clima, rnd):
    """Gramado em perspectiva, com as listras do corte, as marcas e as folhas."""
    clara, escura = clima["campo"][1], clima["campo"][0]
    faixas = [CAMPO_Y + (604 - CAMPO_Y) * (i / 9) ** 1.45 for i in range(10)]
    for i, (y0, y1) in enumerate(zip(faixas, faixas[1:])):
        longe = 0.4 * (1 - i / 9)
        pygame.draw.rect(s, lerp_cor(escura if i % 2 else clara, (14, 34, 30), longe), mm.ret(ESQ, y0, DIR - ESQ, y1 - y0 + 1))
    for _ in range(5200):  # folhas de grama, maiores perto da câmera
        k = rnd.random() ** 0.62
        y = CAMPO_Y + 4 + (602 - CAMPO_Y) * k
        i = sum(1 for f in faixas[1:-1] if y >= f)
        cor = lerp_cor(escura if i % 2 else clara, (14, 34, 30), 0.4 * (1 - i / 9))
        cor = lerp_cor(cor, (150, 200, 110) if rnd.random() < 0.55 else (8, 28, 20), rnd.uniform(0.08, 0.26))
        x = rnd.uniform(ESQ, DIR)
        alt = 1.2 + 6.4 * k * rnd.uniform(0.5, 1.1)
        pygame.draw.line(s, cor, mm.p(x, y), mm.p(x + rnd.uniform(-1.6, 1.6) * (0.4 + k), y - alt), max(1, round(mm.v(0.5 + 0.5 * k))))


def _marcas(s, mm, cor, gol=None):
    """Linhas do campo. gol: x do meio do gol (None: o círculo central, como na capa)."""
    cam = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    cam.fill((*cor, 0))
    c = (*cor, 150)

    def linha(pts, larg):
        for a, b in zip(pts, pts[1:]):
            pygame.draw.line(cam, c, mm.p(*a), mm.p(*b), max(1, round(mm.v(larg))))
    if gol is None:
        linha([(ESQ, 462), (DIR, 462)], 1.8)
        pygame.draw.ellipse(cam, c, mm.ret(60, 404, 680, 132), max(1, round(mm.v(2.0))))
    else:
        g = gol
        linha([(ESQ, 372), (DIR, 372)], 1.6)
        linha([(g - 190, 372), (g - 236, 404), (g + 236, 404), (g + 190, 372)], 1.7)
        linha([(g - 340, 372), (g - 500, 470), (g + 500, 470), (g + 340, 372)], 2.2)
        pygame.draw.ellipse(cam, c, mm.ret(g - 5, 434, 10, 3.6))
        pygame.draw.arc(cam, c, mm.ret(g - 130, 440, 260, 58), math.pi, 2 * math.pi, max(1, round(mm.v(2.0))))
    s.blit(cam, (0, 0))


def _gol(s, mm, cx, meia, alto, base=373):
    """A trave e a rede, vistas de frente."""
    rede = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    rede.fill((230, 236, 246, 0))
    x0, x1, y0 = cx - meia, cx + meia, base - alto
    fx, fy = meia * 0.9, base - alto * 0.8  # o fundo da rede
    fio = max(1, round(mm.v(0.6)))
    cor = (226, 232, 244, 84)
    n = 22
    for i in range(n + 1):
        k = i / n
        a, b, c = (lerp(x0, x1, k), y0), (lerp(cx - fx, cx + fx, k), fy), (lerp(cx - fx, cx + fx, k), base - 4)
        pygame.draw.line(rede, cor, mm.p(*a), mm.p(*b), fio)
        pygame.draw.line(rede, cor, mm.p(*b), mm.p(*c), fio)
    for i in range(9):
        k = i / 8
        y = lerp(fy, base - 4, k)
        pygame.draw.line(rede, cor, mm.p(cx - fx, y), mm.p(cx + fx, y), fio)
        for lado in (-1, 1):  # as laterais
            pygame.draw.line(rede, cor, mm.p(cx + lado * meia, lerp(y0, base, k)), mm.p(cx + lado * fx, y), fio)
    s.blit(rede, (0, 0))
    for cor, r in ((CONTORNO, 4.4), ((168, 176, 190), 3.0), ((240, 242, 246), 2.0)):
        d = 0 if cor != (240, 242, 246) else -0.8
        for a, b in (((x0, base), (x0, y0)), ((x0, y0), (x1, y0)), ((x1, y0), (x1, base))):
            capsula(s, cor, mm.p(a[0] + d, a[1] + d), mm.p(b[0] + d, b[1] + d), mm.v(r), mm.v(r))


def _banho(s, w, h, funcao):
    """Multiplica a tela por um mapa de luz; funcao(x, y) devolve a cor em cada ponto (coordenadas lógicas)."""
    s.blit(ve.mapa_cor(w, h, lambda u, v: tuple(int(limitar(c, 0, 255)) for c in funcao(lerp(ESQ, DIR, u), v * 600)), (80, 46)), (0, 0),
           special_flags=pygame.BLEND_RGB_MULT)


def _vinheta(x, y, forca=0.5):
    dx = max(0.0, abs(x - 400) / 533 - 0.5) / 0.5
    dy = max(0.0, (y - 470) / 130)
    return 1 - forca * dx ** 1.6 - forca * 0.55 * dy ** 1.6


# ---------------------------------------------------------------- letreiros, faixas e placas
def _texto_borda(msg, tam, cor, borda, r, nome="letreiro"):
    f = ve.fonte(nome, max(8, round(tam)))
    img, atras = f.render(msg, True, cor), f.render(msg, True, borda)
    r = max(1, round(r))
    s = pygame.Surface((img.get_width() + r * 2, img.get_height() + r * 2), pygame.SRCALPHA)
    s.fill((*borda, 0))
    for x in range(-r, r + 1):
        for y in range(-r, r + 1):
            if x * x + y * y <= r * r + 1:
                s.blit(atras, (r + x, r + y))
    s.blit(img, (r, r))
    return s


def _letreiro(msg, m, tam, largura_max, cima, baixo, volume, giro=0.0):
    """Título com contorno preto, volume na diagonal, a frente em degradê e um filete de luz, como o letreiro da tela
    do ENEM. Gerador (para o preparo não travar o jogo): devolve a imagem e a máscara branca das letras, por onde
    passa o reflexo."""
    k = m.k * 2
    f = ve.fonte("grafite", round(tam * k))
    borda, prof = max(2, round(3.4 * k)), max(3, round(6 * k))
    branco = f.render(msg, True, (255, 255, 255))
    caixa = branco.get_bounding_rect()
    frente = branco.copy()
    meio = lerp_cor(cima, baixo, 0.42)
    tinta = pygame.Surface(branco.get_size())
    tinta.blit(_degrade(branco.get_width(), caixa.h, [(0, cima), (0.5, meio), (0.53, lerp_cor(meio, baixo, 0.55)), (1, baixo)]), (0, caixa.y))
    frente.blit(tinta, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    preto, lado = f.render(msg, True, TINTA_PRETA), f.render(msg, True, volume)
    mg = borda * 2 + prof + 2
    s = pygame.Surface((branco.get_width() + mg * 2, caixa.h + mg * 2), pygame.SRCALPHA)
    s.fill((*TINTA_PRETA, 0))
    oy = mg - caixa.y
    voltas = [(round(math.cos(a) * borda), round(math.sin(a) * borda)) for a in (i * math.pi / 14 for i in range(28))]
    for i in range(prof + round(2 * m.k), -1, -2):
        for n, (x, y) in enumerate(voltas):
            s.blit(preto, (mg + i + x, oy + i + y))
            if n % 10 == 9:
                yield
    for i in range(prof, 0, -1):
        s.blit(lado, (mg + i, oy + i))
        if i % 10 == 0:
            yield
    for n, (x, y) in enumerate(voltas):
        s.blit(preto, (mg + x, oy + y))
        if n % 10 == 9:
            yield
    s.blit(f.render(msg, True, lerp_cor(cima, (255, 255, 255), 0.75)), (mg, oy - max(1, round(0.9 * k))))
    s.blit(frente, (mg, oy))
    mascara = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    mascara.fill((255, 255, 255, 0))
    mascara.blit(branco, (mg, oy))
    yield
    esc = min(0.5, largura_max * m.k / s.get_width())
    saida = []
    for img in (s, mascara):
        img = pygame.transform.smoothscale(img, (round(img.get_width() * esc), round(img.get_height() * esc)))
        yield
        saida.append(pygame.transform.rotozoom(img, giro, 1) if giro else img)
        yield
    return saida


def _faixa_festa(m, msg, largura):
    """Fita verde com pontas dobradas e o texto em dourado."""
    mm = m.vezes(SUPER)
    w, h = largura + 130, 84
    s = pygame.Surface((round(mm.v(w)), round(mm.v(h))), pygame.SRCALPHA)
    s.fill((*TINTA_PRETA, 0))
    q = Mapa(mm.k, s.get_width() / 2, s.get_height() / 2)
    meia, o = largura / 2, mm.v(2.4)
    for lado in (-1, 1):
        cauda = [(lado * (meia - 20), -14), (lado * (meia + 56), -14), (lado * (meia + 38), 9), (lado * (meia + 56), 32), (lado * (meia - 20), 32)]
        ve.poligono(s, (14, 88, 44), q.pts(cauda), o, TINTA_PRETA)
        for y in (-9, 27):
            pygame.draw.line(s, (214, 180, 60), q.p(lado * (meia - 18), y), q.p(lado * (meia + 48), y), max(1, round(mm.v(1.4))))
        ve.poligono(s, (6, 52, 26), q.pts([(lado * (meia - 20), 25), (lado * meia, 25), (lado * (meia - 20), 34)]), o, TINTA_PRETA)
    corpo = q.ret(-meia, -27, largura, 52)
    pygame.draw.rect(s, TINTA_PRETA, corpo.inflate(round(o * 2), round(o * 2)), border_radius=round(mm.v(3)))
    s.blit(_degrade(corpo.w, corpo.h, [(0, (52, 178, 92)), (0.1, (38, 156, 78)), (0.55, (24, 128, 60)), (1, (14, 98, 46))]), corpo)
    for y in (-23, 20):
        pygame.draw.line(s, (240, 206, 80), q.p(-meia + 6, y), q.p(meia - 6, y), max(1, round(mm.v(1.4))))
    txt = _texto_borda(msg, mm.v(33), (255, 222, 74), TINTA_PRETA, mm.v(2.2))
    if txt.get_width() > corpo.w - mm.v(36):
        txt = pygame.transform.smoothscale_by(txt, (corpo.w - mm.v(36)) / txt.get_width())
    s.blit(txt, txt.get_rect(center=(corpo.centerx, corpo.centery)))
    for lado in (-1, 1):
        c = q.p(lado * (meia - 18), -1)
        if txt.get_width() < corpo.w - mm.v(70):
            pygame.draw.polygon(s, (240, 206, 80), ve.estrela_pts(*c, mm.v(8), mm.v(3.4)))
    return pygame.transform.smoothscale(s, (s.get_width() // SUPER, s.get_height() // SUPER))


def _frase(m, msg, tam=27, cor=CREME, fio=(150, 164, 196)):
    """Subtítulo das derrotas: o texto sobre uma faixa escura que some nas pontas, com dois filetes, como na capa."""
    txt = _texto_borda(msg, m.v(tam), cor, TINTA_PRETA, m.v(2))
    w, h = round(min(m.v(1020), txt.get_width() + m.v(220))), round(txt.get_height() * 0.98)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    ponta = m.v(120)
    for x in range(w):
        a = min(1.0, x / ponta, (w - 1 - x) / ponta)
        pygame.draw.line(s, (6, 9, 22, int(190 * a)), (x, 0), (x, h))
        pygame.draw.line(s, (*fio, int(200 * a)), (x, 0), (x, max(0, round(m.v(1)) - 1)))
        pygame.draw.line(s, (*fio, int(200 * a)), (x, h - max(1, round(m.v(1)))), (x, h))
    s.blit(txt, txt.get_rect(center=(w // 2, h // 2)))
    return s


def _placa(m, grande, pequeno, cores, giro, gasta=False):
    """Placa de metal parafusada, com o texto em relevo."""
    mm = m.vezes(SUPER)
    base, escura, clara = cores
    w, h = 208, 92
    s = pygame.Surface((round(mm.v(w + 24)), round(mm.v(h + 24))), pygame.SRCALPHA)
    s.fill((*CONTORNO, 0))
    q = Mapa(mm.k, s.get_width() / 2, s.get_height() / 2)

    def caixa(d, raio):
        return q.ret(-w / 2 + d, -h / 2 + d, w - 2 * d, h - 2 * d), round(mm.v(raio))
    r, raio = caixa(-3, 16)
    pygame.draw.rect(s, (0, 0, 0, 110), r.move(round(mm.v(4)), round(mm.v(6))), border_radius=raio)
    pygame.draw.rect(s, CONTORNO, r, border_radius=raio)

    def metal(d, raio, paradas):
        r, raio = caixa(d, raio)
        mk = pygame.Surface(r.size, pygame.SRCALPHA)
        pygame.draw.rect(mk, (255, 255, 255, 255), mk.get_rect(), border_radius=raio)
        mk.blit(_degrade(r.w, r.h, paradas), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        s.blit(mk, r)
    metal(0, 13, [(0, clara), (0.5, base), (1, escura)])
    metal(6, 9, [(0, escura), (1, lerp_cor(escura, base, 0.4))])
    metal(8, 8, [(0, lerp_cor(base, clara, 0.35)), (0.46, base), (0.5, lerp_cor(base, escura, 0.3)), (1, lerp_cor(base, escura, 0.55))])
    r8, _ = caixa(8, 8)
    risco = random.Random(8)
    for _ in range(26):  # metal escovado
        y = risco.uniform(r8.y + 2, r8.bottom - 2)
        x = risco.uniform(r8.x, r8.right - mm.v(40))
        veio = pygame.Surface((round(mm.v(risco.uniform(16, 60))), 1), pygame.SRCALPHA)
        veio.fill((*clara, 60) if risco.random() < 0.5 else (*escura, 60))
        s.blit(veio, (min(x, r8.right - veio.get_width()), y))
    for px in (-1, 1):
        for py in (-1, 1):
            c = q.p(px * (w / 2 - 17), py * (h / 2 - 17))
            pygame.draw.circle(s, escura, c, mm.v(4.6))
            pygame.draw.circle(s, clara, (c[0] - mm.v(0.8), c[1] - mm.v(0.8)), mm.v(3.2))
            pygame.draw.line(s, escura, (c[0] - mm.v(2.2), c[1] + mm.v(1.2)), (c[0] + mm.v(1.6), c[1] - mm.v(2.4)), max(1, round(mm.v(1))))
    textos = []
    for msg, tam in ((grande, 54), (pequeno, 38)):
        f = ve.fonte("grafite", round(mm.v(tam)))
        textos.append([f.render(msg, True, c) for c in (lerp_cor(escura, (20, 12, 10), 0.72), lerp_cor(clara, (255, 255, 255), 0.4))])
    larg = sum(t[0].get_width() for t in textos) + mm.v(9)
    if larg > mm.v(w - 36):
        f = mm.v(w - 36) / larg
        textos = [[pygame.transform.smoothscale_by(i, f) for i in par] for par in textos]
        larg = sum(t[0].get_width() for t in textos) + mm.v(9)
    x, cy = s.get_width() / 2 - larg / 2, s.get_height() / 2
    base_y = cy + textos[0][0].get_height() * 0.5
    for escuro_t, claro_t in textos:
        y = base_y - escuro_t.get_height() * (1 if escuro_t is textos[0][0] else 1.14)
        s.blit(claro_t, (x + mm.v(1.4), y + mm.v(1.6)))
        s.blit(escuro_t, (x, y))
        x += escuro_t.get_width() + mm.v(9)
    if gasta:  # rachada e arranhada
        for pts in ([(w / 2 - 8, -20), (w / 2 - 26, -14), (w / 2 - 36, -24), (w / 2 - 52, -19)], [(-w / 2 + 12, 30), (-w / 2 + 30, 22), (-w / 2 + 40, 30)]):
            pygame.draw.lines(s, escura, False, q.pts(pts), max(1, round(mm.v(1.8))))
            pygame.draw.lines(s, clara, False, q.pts([(a, b + 1.6) for a, b in pts]), max(1, round(mm.v(0.7))))
    s = pygame.transform.smoothscale(s, (s.get_width() // SUPER, s.get_height() // SUPER))
    return pygame.transform.rotozoom(s, giro, 1)


# ---------------------------------------------------------------- a taça e a vitrine
def _taca(b, ox=0.0, oy=0.0, t=1.0):
    """A taça da tela de campeão, com o meio da base em (ox, oy); t: tamanho (1 = uns 93 de altura)."""
    def g(pts):
        return [(ox + x * t, oy + y * t) for x, y in pts]

    def ouro(d):
        x0, x1 = ox - 36 * t, ox + 36 * t
        n = 40
        for i in range(n):
            a, c = lerp(x0, x1, i / n), lerp(x0, x1, (i + 1) / n)
            d.poli(_cor_em(OURO, (i + 0.5) / n), [(a, oy - 110 * t), (c + 0.3, oy - 110 * t), (c + 0.3, oy + 4), (a, oy + 4)])
    for lado in (-1, 1):  # alças
        arco = [(lado * (27 + 17 * math.sin(a)), -72 - 15 * math.cos(a)) for a in (i * math.pi / 10 for i in range(11))]
        b.linha(g(arco), 8.4 * t, (80, 44, 6))
        b.linha(g(arco), 5 * t, (214, 150, 36))
        b.linha(g([(x - 0.8, y - 0.8) for x, y in arco[:6]]), 1.6 * t, (255, 238, 160))
    topo = [(35 - 70 * i / 12, -88 - 5 * (1 - ((35 - 70 * i / 12) / 35) ** 2)) for i in range(13)]
    bojo = [(7, -44), (15, -47), (23, -54), (29, -64), (32, -75), (33, -83)] + topo + [(-33, -83), (-32, -75), (-29, -64), (-23, -54),
                                                                                      (-15, -47), (-7, -44)]
    opc = {"o": 2.0 * t, "sombra": 2.4 * t, "luz": 1.0 * t, "dentro": ouro, "contorno": (80, 44, 6), "escuro": (206, 176, 140)}
    b.peca([("p", g([(-8, -21), (8, -21), (4.5, -28), (4, -36), (7, -44), (-7, -44), (-4, -36), (-4.5, -28)])), ("e", ox, oy - 31 * t, 7.5 * t, 4.5 * t)],
           (235, 180, 50), **opc)
    b.peca([("p", g([(-13, -15), (13, -15), (10, -21), (-10, -21)]))], (235, 180, 50), **opc)
    b.peca([("p", g([(-19, 0), (19, 0), (17, -15), (-17, -15)]))], (235, 180, 50), **opc)
    b.poli((120, 70, 12), g([(-18, -10), (18, -10), (18.4, -5.5), (-18.4, -5.5)]))
    b.peca([("p", g(bojo))], (235, 180, 50), **opc)
    b.poli((255, 228, 130), g(topo + [(x, y + 5) for x, y in reversed(topo)]))
    faixa = [(-29.5 + 59 * i / 10, -60 - 2.5 * (1 - ((-29.5 + 59 * i / 10) / 29.5) ** 2)) for i in range(11)]
    b.linha(g(faixa), 2.2 * t, (150, 92, 14))
    b.poli((170, 108, 18), [(ox + x * t, oy + y * t) for x, y in ve.estrela_pts(0.6, -73.4, 8.5, 3.6)])
    b.poli((255, 240, 160), [(ox + x * t, oy + y * t) for x, y in ve.estrela_pts(0, -74, 8, 3.4)])
    b.poli((255, 250, 220), g([(-18, -50), (-15, -50.5), (-21, -66), (-24, -80), (-27, -80), (-25, -66)]))


VITRINE = {"x": 590, "meia": 98, "topo": 196, "base": 392, "chao": 545, "prof": (34, -20)}
X_TACA = 618  # a taça fica um pouco à direita, para o reflexo dele caber ao lado


def _vitrine_fundo(s, mm):
    """Pedestal de madeira, com a plaquinha, e o fundo da caixa de vidro (o vidro da frente é desenhado por cima da taça)."""
    v = VITRINE
    x0, x1, y0, y1, dx, dy = v["x"] - v["meia"], v["x"] + v["meia"], v["base"], v["chao"], *v["prof"]
    o = mm.v(1.8)
    madeira, sombra, luz = (122, 74, 46), (72, 42, 30), (166, 108, 68)
    # sombra no chão
    mancha = ve.mancha_suave(mm.v(150), mm.v(20), (4, 8, 12), 210)
    s.blit(mancha, mancha.get_rect(center=mm.p(v["x"] + 20, y1 + 2)))
    ve.poligono(s, sombra, mm.pts([(x1, y0 + 10), (x1 + dx, y0 + dy + 8), (x1 + dx, y1 + dy * 0.7), (x1, y1)]), o)
    ve.poligono(s, madeira, mm.pts([(x0, y0 + 10), (x1, y0 + 10), (x1, y1), (x0, y1)]), o)
    r = random.Random(4)
    for _ in range(30):  # veios
        x = r.uniform(x0 + 4, x1 - 4)
        y = r.uniform(y0 + 14, y1 - 30)
        pygame.draw.line(s, lerp_cor(madeira, sombra, r.uniform(0.2, 0.5)), mm.p(x, y), mm.p(x + r.uniform(-1, 1), y + r.uniform(10, 40)), max(1, round(mm.v(0.8))))
    ve.poligono(s, lerp_cor(madeira, sombra, 0.35), mm.pts([(x0 + 14, y0 + 28), (x1 - 14, y0 + 28), (x1 - 14, y1 - 22), (x0 + 14, y1 - 22)]), mm.v(0.9))
    pygame.draw.line(s, luz, mm.p(x0 + 14, y1 - 21), mm.p(x1 - 14, y1 - 21), max(1, round(mm.v(1.2))))
    ve.poligono(s, madeira, mm.pts([(x0 - 7, y1 - 14), (x1 + 7, y1 - 14), (x1 + 7, y1 + 1), (x0 - 7, y1 + 1)]), o)
    ve.poligono(s, sombra, mm.pts([(x1 + 7, y1 - 14), (x1 + dx + 5, y1 + dy * 0.7 - 12), (x1 + dx + 5, y1 + dy * 0.7 + 1), (x1 + 7, y1 + 1)]), o)
    # tampo
    ve.poligono(s, sombra, mm.pts([(x1 + 7, y0), (x1 + dx + 6, y0 + dy), (x1 + dx + 6, y0 + dy + 11), (x1 + 7, y0 + 12)]), o)
    ve.poligono(s, madeira, mm.pts([(x0 - 7, y0), (x1 + 7, y0), (x1 + 7, y0 + 12), (x0 - 7, y0 + 12)]), o)
    ve.poligono(s, luz, mm.pts([(x0 - 7, y0), (x0 + dx - 6, y0 + dy), (x1 + dx + 6, y0 + dy), (x1 + 7, y0)]), o)
    pygame.draw.line(s, luz, mm.p(x0 - 5, y0 + 2.4), mm.p(x1 + 5, y0 + 2.4), max(1, round(mm.v(1.4))))
    # veludo verde onde a taça fica
    ve.poligono(s, (22, 96, 58), mm.pts([(x0 + 14, y0 - 3), (x0 + dx + 8, y0 + dy + 4), (x1 + dx - 14, y0 + dy + 4), (x1 - 8, y0 - 3)]), mm.v(1))
    # plaquinha de latão
    px0, px1, py0, py1 = v["x"] - 62, v["x"] + 62, y0 + 46, y0 + 84
    pygame.draw.rect(s, CONTORNO, mm.ret(px0 - 2, py0 - 2, px1 - px0 + 4, py1 - py0 + 4), border_radius=round(mm.v(5)))
    caixa = mm.ret(px0, py0, px1 - px0, py1 - py0)
    s.blit(_degrade(caixa.w, caixa.h, [(0, (255, 232, 140)), (0.5, (222, 176, 66)), (1, (160, 112, 34))]), caixa)
    pygame.draw.rect(s, (128, 84, 20), caixa.inflate(-round(mm.v(5)), -round(mm.v(5))), max(1, round(mm.v(1))))
    for i, msg in enumerate(("NÃO FOI", "DESSA VEZ")):
        f = ve.fonte("grafite", round(mm.v(13.5)))
        for cor, d in (((255, 240, 180), 0.9), ((66, 38, 12), 0)):
            img = f.render(msg, True, cor)
            c = mm.p(v["x"], py0 + 11.5 + i * 15)
            s.blit(img, img.get_rect(center=(c[0] + mm.v(d), c[1] + mm.v(d))))
    # fundo do vidro: as arestas de trás
    fio = max(1, round(mm.v(1.2)))
    t = v["topo"]
    for a, b in (((x0 + dx, t + dy), (x0 + dx, y0 + dy)), ((x0 + dx, y0 + dy), (x1 + dx, y0 + dy)), ((x0, y0), (x0 + dx, y0 + dy))):
        pygame.draw.line(s, (120, 150, 176), mm.p(*a), mm.p(*b), fio)


def _vidro_frente(mm, tam):
    """O vidro da frente, do lado e do alto, com os reflexos, numa camada transparente (gerador, como o _letreiro)."""
    v = VITRINE
    x0, x1, y0, y1, dx, dy = v["x"] - v["meia"], v["x"] + v["meia"], v["topo"], v["base"], *v["prof"]
    s = pygame.Surface(tam, pygame.SRCALPHA)
    s.fill((210, 232, 250, 0))
    faces = ([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 22), ([(x1, y0), (x1 + dx, y0 + dy), (x1 + dx, y1 + dy), (x1, y1)], 34), \
            ([(x0, y0), (x0 + dx, y0 + dy), (x1 + dx, y0 + dy), (x1, y0)], 44)
    for pts, alfa in faces:
        pygame.draw.polygon(s, (190, 220, 245, alfa), mm.pts(pts))
    for a, larg, alfa in ((0.34, 0.07, 40), (0.46, 0.03, 54), (0.80, 0.08, 30)):  # riscos de reflexo
        w, h = x1 - x0, y1 - y0
        cima, baixo = x0 + w * (a + 0.16), x0 + w * (a - 0.10)
        cam = pygame.Surface(tam, pygame.SRCALPHA)
        cam.fill((255, 255, 255, 0))
        pygame.draw.polygon(cam, (240, 248, 255, alfa), mm.pts([(cima, y0 + 2), (cima + w * larg, y0 + 2), (baixo + w * larg, y1 - 2), (baixo, y1 - 2)]))
        s.blit(cam, (0, 0))
        yield
    grosso, fino = max(2, round(mm.v(2.2))), max(1, round(mm.v(1.3)))
    for a, b, larg, alfa in (((x0, y0), (x0, y1), grosso, 220), ((x1, y0), (x1, y1), grosso, 240), ((x0, y0), (x1, y0), grosso, 240),
                             ((x0, y1), (x1, y1), fino, 150), ((x0, y0), (x0 + dx, y0 + dy), fino, 200), ((x1, y0), (x1 + dx, y0 + dy), fino, 220),
                             ((x0 + dx, y0 + dy), (x1 + dx, y0 + dy), fino, 190), ((x1 + dx, y0 + dy), (x1 + dx, y1 + dy), fino, 190),
                             ((x1, y1), (x1 + dx, y1 + dy), fino, 140)):
        pygame.draw.line(s, (226, 240, 252, alfa), mm.p(*a), mm.p(*b), larg)
    for c in ((x0, y0), (x1, y0)):
        pygame.draw.circle(s, (255, 255, 255, 255), mm.p(*c), mm.v(2))
    return s


# ---------------------------------------------------------------- luz no jogador
def _iluminar(img, cor, beira=None, larg=2, desloc=(1, 0.6)):
    """Banha o jogador com a cor do lugar e acende a beirada do lado de onde vem a luz. desloc aponta para a luz."""
    img.fill(cor, special_flags=pygame.BLEND_RGB_MULT)
    if beira:
        mk = pygame.mask.from_surface(img, 110)
        borda = mk.copy()
        borda.erase(mk, (-round(desloc[0] * larg), -round(desloc[1] * larg)))
        luz = borda.to_surface(setcolor=(*beira, 255), unsetcolor=(0, 0, 0, 255)).convert(24)
        img.blit(ve.desfocar(luz, 0.5), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    return img


# ---------------------------------------------------------------- as cenas
class _Arte:
    """O que uma tela já tem pronto (imagens, medidas e listas de partículas)."""


# jogador: x e y dos pés (ou do quadril, no sentado), tamanho (pixels lógicos por unidade), quadros e duração da volta
JOGADOR = {"semifinal": (76, 560, 1.42, 12, 0.95), "final": (742, 548, 1.46, 12, 1.0), "quartas": (292, 536, 1.75, 12, 4.4),
           "terceiro": (400, 538, 1.32, 16, 4.2), "quarto": (400, 538, 1.56, 12, 3.2), "vice": (268, 537, 1.34, 16, 4.6)}
CENTRO_FESTA = {"semifinal": 540, "final": 262}  # o meio do título, da faixa e da trilha
CENTRO_AVISO = {"semifinal": (540, 562), "final": (262, 562), "quartas": (400, 567), "terceiro": (400, 567), "quarto": (400, 567),
                "vice": (400, 567)}
TEXTOS = {"semifinal": ("CLASSIFICADO!", "RUMO À SEMIFINAL"), "final": ("CLASSIFICADO!", "RUMO À GRANDE FINAL"),
          "quartas": ("ELIMINADO", "O sonho do hexa foi adiado mais uma vez..."),
          "terceiro": ("ELIMINADO", "Bateu na trave... mas o bronze é seu."),
          "quarto": ("ELIMINADO", "Tão perto da medalha... e de mãos vazias."),
          "vice": ("VICE-CAMPEÃO...", "Faltou só um passo. A taça ficou do outro lado do vidro.")}
R_BOLA = 27
BOLA = (520, 536 - R_BOLA + 2)
POCAS = ((600, 572, 120, 13), (150, 566, 84, 9), (770, 500, 70, 6))
LUZ_FACHO = {"terceiro": 1.0, "quarto": 0.62, "quartas": 0.34}


class CenaFim:
    """As seis telas de fim de rodada. preparar() ou adiantar() deixam a arte pronta; desenhar() desenha um quadro."""

    def __init__(self):
        self.tam = None
        self.prontas = {}
        self.obras = {}

    # -------------------------------------------------- preparo
    def _medir(self, tam):
        if self.tam != tuple(tam):
            self.tam = tuple(tam)
            self.m = Mapa.da_tela(*tam)
            self.prontas, self.obras = {}, {}

    def adiantar(self, nomes, tam, ms=5.0):
        """Trabalha uns milissegundos na arte das telas que podem aparecer. Devolve True quando está tudo pronto."""
        self._medir(tam)
        fim = time.perf_counter() + ms / 1000
        for nome in nomes:
            if nome in self.prontas:
                continue
            if nome not in self.obras:
                self.obras[nome] = self._montar(nome)
            while True:
                try:
                    next(self.obras[nome])
                except StopIteration:
                    del self.obras[nome]
                    break
                if time.perf_counter() >= fim:
                    return False
        return True

    def preparar(self, nome, tam):
        self.adiantar((nome,), tam, 1e9)

    def _montar(self, nome):
        a = _Arte()
        a.nome = nome
        yield from {"semifinal": self._montar_festa, "final": self._montar_festa, "vice": self._montar_vice}.get(nome, self._montar_chuva)(a)
        yield from self._montar_jogador(a)
        yield from self._montar_textos(a)
        self.prontas[nome] = a

    def _base(self, a, clima, gol=None, medida_gol=(150, 108), torcida=True, acesas=(True, True), marcas=(176, 206, 180), torres=TORRES):
        """O cenário parado, em cores "de dia" (a luz vem depois)."""
        w, h = self.tam
        mm = self.m.vezes(SUPER)
        rnd = random.Random(2026)
        g = a.grande = pygame.Surface((w * SUPER, h * SUPER))
        _ceu(g, mm, clima, rnd)
        yield
        for (tx, ty), acesa in zip(torres, acesas):
            _torre(g, mm, tx, ty, acesa)
        _estrutura(g, mm)
        yield
        a.gente = _gente(rnd, clima)
        yield
        if torcida:
            for i, p in enumerate(a.gente):
                if p[0] < 2:
                    _torcedor(g, mm, p, clima)
                if i % 60 == 59:
                    yield
        _anel(g, mm)
        if torcida:
            for i, p in enumerate(a.gente):
                if p[0] >= 2:
                    _torcedor(g, mm, p, clima)
                if i % 60 == 59:
                    yield
        _cobertura(g, mm, acesas[0])
        pygame.draw.rect(g, (8, 8, 14), mm.ret(ESQ, BASE_TORCIDA - 1, DIR - ESQ, CAMPO_Y - BASE_TORCIDA + 2))
        yield
        _gramado(g, mm, clima, rnd)
        yield
        _marcas(g, mm, marcas, gol)
        yield
        if gol is not None:
            _gol(g, mm, gol, *medida_gol)
            yield

    def _reduzir(self, a):
        a.fundo = pygame.transform.smoothscale(a.grande, self.tam)
        del a.grande
        yield

    def _fechar_fundo(self, a, seed):
        ve._grao(a.fundo, seed, 238)
        a.fundo = a.fundo.convert()
        yield

    # ---- vitórias
    def _montar_festa(self, a):
        w, h = self.tam
        m, mm = self.m, self.m.vezes(SUPER)
        grande = a.nome == "final"
        clima = CLIMAS["festa"]
        torres = TORRES[1:] if grande else TORRES[:1]  # a outra ficaria atrás do título
        yield from self._base(a, clima, torcida=False, torres=torres)
        yield from self._reduzir(a)
        jx = JOGADOR[a.nome][0]
        _banho(a.fundo, w, h, lambda x, y: (255 * _vinheta(x, y, 0.42) * (1.0 if y < 350 else 0.9),) * 3)
        yield
        for tx, ty in torres:
            _brilho_torre(a.fundo, m, tx, ty)
        _somar(a.fundo, ve.brilho_radial(m.v(430), m.v(120), (44, 64, 34), 1.3), m.p(400, 500))
        _somar(a.fundo, ve.brilho_radial(m.v(210), m.v(60), (60, 74, 36), 1.3), m.p(jx, 560))
        _somar(a.fundo, ve.brilho_radial(m.v(560), m.v(34), (34, 40, 16), 1.2), m.p(400, CAMPO_Y + 4))  # o LED na grama
        yield from self._fechar_fundo(a, 21)
        # torcida em blocos que pulam: cada torcedor pertence a um só
        largura, folga = 54, 12
        blocos = {}
        for p in a.gente:
            blocos.setdefault((p[0], int((p[1] - ESQ) // largura)), []).append(p)
        a.torcida = []
        rnd = random.Random(5)
        for (faixa, col), pessoas in sorted(blocos.items()):
            x0, y0 = ESQ + col * largura - folga, min(p[2] for p in pessoas) - 17
            bw, bh = largura + folga * 2, max(p[2] for p in pessoas) + 13 - y0
            variantes = []
            for erguidos in (False, True):
                s = pygame.Surface((round(mm.v(bw)), round(mm.v(bh))), pygame.SRCALPHA)
                s.fill((14, 14, 30, 0))
                q = Mapa(mm.k, -x0 * mm.k, -y0 * mm.k)
                for p in sorted(pessoas, key=lambda p: p[2]):
                    _torcedor(s, q, p, clima, erguidos)
                variantes.append(pygame.transform.smoothscale(s, (round(m.v(bw)), round(m.v(bh)))).convert_alpha())
            px, py = m.p(x0, y0)
            a.torcida.append((round(px), round(py), variantes, rnd.uniform(0, 6.28), x0 + bw / 2))
            yield
        # o anel de luz e as placas cobrem o pé de cada arquibancada
        s = pygame.Surface((w * SUPER, round(mm.v(16))))
        q = Mapa(mm.k, mm.ox, -mm.v(262))
        _anel(s, q)
        a.anel = (pygame.transform.smoothscale(s, (w, round(m.v(16)))).subsurface((0, 0, w, round(m.v(14)))).convert(), round(m.v(262)))
        nomes = ("DA VÁRZEA À COPA", "GRANDE FINAL" if grande else "SEMIFINAL", "RUMO AO HEXA", "É CLASSIFICAÇÃO!")
        verde, ouro, azul = ((0, 104, 50), (255, 222, 60)), ((236, 192, 30), (0, 92, 44)), ((24, 50, 150), (250, 250, 250))
        a.led, a.led_volta = _placas(m, nomes, (verde, ouro, verde, azul))
        a.led = a.led.convert()
        yield
        yield from self._montar_confete(a, 190 if grande else 120, 26 if grande else 14)
        yield
        r2 = random.Random(77)
        a.flashes = [(r2.uniform(ESQ, DIR), r2.uniform(200, 335), r2.uniform(0, 2.8), r2.uniform(1.9, 3.2)) for _ in range(26 if grande else 15)]
        a.flash = [ve.brilho_radial(m.v(13), m.v(13), (int(255 * f),) * 3, 1.6).convert() for f in (1, 0.6, 0.3)]
        # o halo e os raios atrás do jogador
        a.halo = ve.brilho_radial(m.v(260), m.v(290), (92, 76, 26) if grande else (44, 46, 30), 1.5).convert()
        a.ponto = ve.brilho_radial(m.v(8), m.v(8), (255, 220, 120), 1.6).convert()
        a.luz_baixa = pygame.Surface((w // 6, h // 6))
        a.tmp_baixa = pygame.Surface(a.luz_baixa.get_size())
        a.raios = pygame.Surface(a.luz_baixa.get_size())
        a.some = _degrade(w // 6, h // 6, [(0, (255, 255, 255)), (0.3, (235, 235, 235)), (0.58, (120, 120, 120)), (0.8, (0, 0, 0)), (1, (0, 0, 0))])
        k = a.luz_baixa.get_height() / 600
        r = ve.brilho_radial(340 * k, 340 * k, (255, 255, 255), 0.9)
        a.roda = pygame.Surface(a.luz_baixa.get_size())
        a.roda.blit(r, r.get_rect(center=((w // 6 - 800 * k) / 2 + jx * k, 310 * k)))
        a.luz_alta = pygame.Surface((w, h)).convert()
        a.vez = 0
        a.fogos = {}
        yield

    def _montar_confete(self, a, n, n_frente):
        m = self.m
        rnd = random.Random(99)

        def papeis(tw, th):
            por_cor = []
            for cor in CORES_FESTA:
                quadros = []
                for i in range(16):
                    vira = math.cos(i / 16 * 2 * math.pi)
                    s = pygame.Surface((round(tw * 4 * 1.5), round(tw * 4 * 1.5)), pygame.SRCALPHA)
                    c = cor if vira > 0 else lerp_cor(cor, (0, 0, 0), 0.4)
                    s.fill((*c, 0))
                    alt = max(1.0, th * 4 * abs(vira))
                    pygame.draw.rect(s, c, pygame.Rect(0, 0, round(tw * 4), max(2, round(alt))).move(
                        round(s.get_width() / 2 - tw * 2), round(s.get_height() / 2 - alt / 2)))
                    s = pygame.transform.rotozoom(s, i * 22.5 * 2 + 20, 1)
                    quadros.append(pygame.transform.smoothscale(s, (max(2, round(s.get_width() / 4)), max(2, round(s.get_height() / 4)))).convert_alpha())
                por_cor.append(quadros)
                yield
            return por_cor
        tamanhos = []
        for tw, th in ((5.5, 3.4), (9, 5.4), (17, 10)):
            tamanhos.append((yield from papeis(m.v(tw), m.v(th))))

        def sortear(camada):
            vy = {0: rnd.uniform(34, 56), 1: rnd.uniform(56, 88), 2: rnd.uniform(120, 170)}[camada]
            return (tamanhos[camada][rnd.randrange(len(CORES_FESTA))], rnd.uniform(ESQ, DIR), rnd.uniform(0, 660), vy, rnd.uniform(8, 26),
                    rnd.uniform(0.8, 1.9), rnd.uniform(0, 6.28), rnd.uniform(9, 22) * rnd.choice((-1, 1)))
        a.confete = [[sortear(0) for _ in range(n // 2)], [sortear(1) for _ in range(n // 2)], [sortear(2) for _ in range(n_frente)]]
        a.serpentinas = [(rnd.choice((rnd.uniform(ESQ, 610), rnd.uniform(870, DIR))), rnd.uniform(0, 760), rnd.uniform(52, 84), rnd.uniform(0, 6.28), rnd.choice(CORES_FESTA), 4.4 if i % 2 else 3)
                         for i in range(11)] if a.nome == "final" else []

    # ---- derrotas na chuva
    def _montar_chuva(self, a):
        w, h = self.tam
        m, mm = self.m, self.m.vezes(SUPER)
        nome = a.nome
        seco = nome == "quartas"
        clima = {**CLIMAS["chuva"], "lotacao": {"quartas": 0.30, "terceiro": 0.62, "quarto": 0.44}[nome]}
        if seco:
            yield from self._base(a, clima, 610, (120, 84), acesas=(True, False))
        else:
            yield from self._base(a, clima, 400, (218, 166), acesas=(True, nome == "terceiro"))
        for x, y, rx, ry in POCAS if seco else POCAS[1:]:  # poças
            pygame.draw.ellipse(a.grande, (52, 78, 66), mm.ret(x - rx - 3, y - ry - 1.5, rx * 2 + 6, ry * 2 + 3))
            pygame.draw.ellipse(a.grande, (112, 130, 158), mm.ret(x - rx, y - ry, rx * 2, ry * 2))
            pygame.draw.ellipse(a.grande, (146, 164, 190), mm.ret(x - rx * 0.7, y - ry * 0.75, rx * 1.1, ry * 0.8))
        yield from self._reduzir(a)
        jx, jy = JOGADOR[nome][:2]
        forca = LUZ_FACHO[nome]
        cx = jx + (60 if seco else 0)
        escuro = {"quartas": 0.8, "terceiro": 1.0, "quarto": 0.84}[nome]

        def luz(x, y):
            v = _vinheta(x, y, 0.55) * escuro
            if y < 175:
                amb = (104, 118, 158)
            elif y < 350:
                amb = (104, 116, 162)
            else:
                amb = lerp_cor((108, 128, 172), (124, 146, 190), (y - 350) / 250)
            alto = max(0.0, 1 - max(0.0, 168 - y) / 168) * 0.28 + 0.72
            poca = max(0.0, 1 - math.hypot((x - cx) / 235, (y - jy - 4) / 74)) ** 1.1 if y > 350 else 0
            atras = max(0.0, 1 - abs(x - cx) / 190) ** 1.4 * 0.34 if 170 < y <= 372 else 0
            e = max(0.0, 1 - math.hypot((x - TORRES[0][0]) / 420, (y - TORRES[0][1]) / 330)) ** 1.5 * 0.5
            f = forca * (poca * 1.5 + atras * 0.9)
            return [amb[i] * v * alto + (170, 190, 226)[i] * f + (96, 112, 150)[i] * e for i in range(3)]
        _banho(a.fundo, w, h, luz)
        yield
        _brilho_torre(a.fundo, m, *TORRES[0], 0.8)
        if nome == "terceiro":
            _brilho_torre(a.fundo, m, *TORRES[1], 0.5)
        # o facho de luz que desce sobre o jogador, e a neblina
        cone = pygame.Surface((w // 4, h // 4))
        q = Mapa(m.k / 4, m.ox / 4)
        for meia, cor in ((1.0, 15), (0.72, 15), (0.42, 14)):
            tmp = pygame.Surface(cone.get_size())
            pygame.draw.polygon(tmp, (int(cor * 0.8), int(cor * 0.92), int(cor * 1.2)),
                                q.pts([(cx - 26 * meia, -40), (cx + 26 * meia, -40), (cx + 190 * meia, jy + 14), (cx - 190 * meia, jy + 14)]))
            pygame.draw.ellipse(tmp, (int(cor * 0.8), int(cor * 0.92), int(cor * 1.2)), q.ret(cx - 190 * meia, jy - 22, 380 * meia, 72))
            cone.blit(tmp, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        cone = pygame.transform.smoothscale(ve.desfocar(cone, 0.3), (w, h))
        cone.fill((round(255 * forca),) * 3, special_flags=pygame.BLEND_RGB_MULT)
        a.fundo.blit(cone, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        yield
        _somar(a.fundo, ve.brilho_radial(m.v(640), m.v(70), (18, 22, 34), 1.2), m.p(400, 362))
        # sombra do jogador (e da bola) no gramado
        if seco:
            for x, y, rx, ry in ((jx + 70, jy + 2, 150, 13), (BOLA[0] + 6, jy + 3, 46, 8)):
                img = ve.mancha_suave(m.v(rx), m.v(ry), (4, 8, 16), 200)
                a.fundo.blit(img, img.get_rect(center=m.p(x, y)))
            bola = ve._bola_quadro(m.v(R_BOLA), 0.5)
            _iluminar(bola, (190, 202, 228), (60, 74, 104), max(2, round(m.v(1.6))), (-0.8, -0.6))
            a.fundo.blit(bola, bola.get_rect(center=m.p(*BOLA)))
        else:
            img = ve.mancha_suave(m.v(104), m.v(15), (4, 8, 16), 215)
            a.fundo.blit(img, img.get_rect(center=m.p(jx, jy + 1)))
        # as placas de LED apagadas
        a.led, a.led_volta = _placas(m, ("FIM DE JOGO", "DA VÁRZEA À COPA"), (((14, 24, 44), (116, 134, 172)), ((10, 16, 30), (72, 86, 118))), 0.8)
        a.fundo.blit(a.led, (0, round(m.v(BASE_TORCIDA + 0.5))), area=(0, 0, w, a.led.get_height()))
        yield from self._fechar_fundo(a, 33)
        a.led = None
        # chuva e respingos
        rnd = random.Random(12)
        quantas = {"quartas": (130, 44), "terceiro": (90, 30), "quarto": (150, 62)}[nome]
        a.chuva = []
        for n, (comp, alfa, vel, larg) in zip(quantas, ((17, 120, 560, 1.1), (34, 165, 860, 1.6))):
            img = self._gota(comp, alfa, larg)
            a.chuva.append((img, vel, [(rnd.uniform(ESQ, DIR + 120), rnd.uniform(0, 660), rnd.uniform(0.88, 1.12)) for _ in range(n)]))
        a.respingos = []
        for _ in range(34 if nome == "quarto" else 24):
            k = rnd.random() ** 0.8
            a.respingos.append((rnd.uniform(ESQ, DIR), lerp(384, 596, k), 0.5 + 0.8 * k, rnd.uniform(0, 2), rnd.uniform(0.7, 1.3)))
        a.aneis = [self._respingo(i / 6) for i in range(6)]
        a.ondas = [(x + rx * 0.7 * math.cos(g), y + ry * 0.5 * math.sin(g), rnd.uniform(0, 2), rnd.uniform(1.2, 2.0))
                   for x, y, rx, ry in (POCAS if seco else POCAS[1:]) for g in (0.3, 1.8, 2.9, 4.4)]
        yield

    def _gota(self, comp, alfa, larg):
        m = self.m
        k = 3
        h, dx = m.v(comp) * k, m.v(comp) * 0.16 * k
        s = pygame.Surface((round(dx + m.v(larg) * k + 2), round(h)), pygame.SRCALPHA)
        s.fill((200, 216, 240, 0))
        n = 12
        for i in range(n):
            pygame.draw.line(s, (200, 216, 240, round(alfa * (0.2 + 0.8 * (i + 1) / n))), (s.get_width() - 2 - dx * i / n, h * i / n),
                             (s.get_width() - 2 - dx * (i + 1) / n, h * (i + 1) / n), max(1, round(m.v(larg) * k * 0.8)))
        return pygame.transform.smoothscale(s, (max(1, s.get_width() // k), max(2, s.get_height() // k))).convert_alpha()

    def _respingo(self, f):
        """Um quadro do respingo da chuva no gramado: o anel que abre e as gotinhas que saltam."""
        m = self.m
        k = 3
        s = pygame.Surface((round(m.v(22) * k), round(m.v(18) * k)), pygame.SRCALPHA)
        s.fill((206, 222, 246, 0))
        cx, cy = s.get_width() / 2, s.get_height() * 0.74
        rx = m.v(2 + 7 * f) * k
        alfa = round(190 * (1 - f) ** 1.2)
        pygame.draw.ellipse(s, (206, 222, 246, alfa), (cx - rx, cy - rx * 0.3, rx * 2, rx * 0.6), max(1, round(m.v(0.9) * k)))
        for lado, alto, vai in ((-1, 9, 5), (1, 11, 4), (0.3, 13, 2)):
            x, y = cx + lado * m.v(vai) * f * k, cy - m.v(alto) * k * math.sin(math.pi * min(1, f * 1.15))
            pygame.draw.circle(s, (220, 234, 252, alfa), (x, y), max(1, m.v(0.9) * k))
        return pygame.transform.smoothscale(s, (s.get_width() // k, s.get_height() // k)).convert_alpha()

    # ---- vice
    def _montar_vice(self, a):
        w, h = self.tam
        m, mm = self.m, self.m.vezes(SUPER)
        v = VITRINE
        yield from self._base(a, CLIMAS["saudade"])
        rnd = random.Random(3)
        for _ in range(90):  # o confete dos outros, caído na grama
            k = rnd.random() ** 0.7
            x, y, t = rnd.uniform(ESQ, DIR), lerp(372, 598, k), 1.4 + 3.2 * k
            pygame.draw.polygon(a.grande, lerp_cor(rnd.choice(CORES_FESTA), (60, 70, 110), 0.35),
                                mm.pts([(x - t, y), (x, y - t * 0.4), (x + t, y), (x, y + t * 0.4)]))
        yield from self._reduzir(a)

        def luz(x, y):
            vig = _vinheta(x, y, 0.6)
            amb = lerp_cor((112, 104, 178), (96, 110, 166), y / 600)
            alto = 1 - 0.35 * max(0.0, 1 - y / 170)
            poca = max(0.0, 1 - math.hypot((x - v["x"]) / 290, (y - v["chao"]) / 92)) ** 1.1 if y > 350 else 0
            atras = max(0.0, 1 - math.hypot((x - v["x"]) / 220, (y - 290) / 150)) ** 1.4 * 0.5 if y <= 372 else 0
            f = poca * 1.1 + atras
            return [amb[i] * vig * alto + (236, 200, 120)[i] * f for i in range(3)]
        _banho(a.fundo, w, h, luz)
        yield
        for tx, ty in TORRES:
            _brilho_torre(a.fundo, m, tx, ty, 0.34)
        # o holofote sobre a vitrine
        cone = pygame.Surface((w // 4, h // 4))
        q = Mapa(m.k / 4, m.ox / 4)
        for meia, cor in ((1.0, 13), (0.74, 13), (0.46, 14)):
            tmp = pygame.Surface(cone.get_size())
            pts = [(v["x"] + 20 - 24 * meia, -30), (v["x"] + 20 + 24 * meia, -30), (v["x"] + 12 + 180 * meia, v["chao"] + 6), (v["x"] + 12 - 180 * meia, v["chao"] + 6)]
            pygame.draw.polygon(tmp, (cor, int(cor * 0.88), int(cor * 0.58)), q.pts(pts))
            pygame.draw.ellipse(tmp, (cor, int(cor * 0.88), int(cor * 0.58)), q.ret(v["x"] + 12 - 180 * meia, v["chao"] - 24, 360 * meia, 60))
            cone.blit(tmp, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        a.fundo.blit(pygame.transform.smoothscale(ve.desfocar(cone, 0.3), (w, h)), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        yield
        a.led, a.led_volta = _placas(m, ("FIM DE JOGO", "GRANDE FINAL"), (((34, 28, 70), (170, 160, 214)), ((56, 44, 20), (190, 160, 90))), 0.62)
        a.fundo.blit(a.led, (0, round(m.v(BASE_TORCIDA + 0.5))), area=(0, 0, w, a.led.get_height()))
        a.led = None
        # pedestal, taça e vidro
        camada = pygame.Surface((w * SUPER, h * SUPER), pygame.SRCALPHA)
        camada.fill((*CONTORNO, 0))
        _vitrine_fundo(camada, mm)
        yield
        _somar(a.fundo, ve.brilho_radial(m.v(150), m.v(150), (110, 84, 30), 1.5), m.p(X_TACA, 300))
        a.fundo.blit(pygame.transform.smoothscale(camada, (w, h)), (0, 0))
        yield
        e = m.v(1.5) * SUPER
        b = Folha(-54, -102, 54, 8, e)
        _taca(b)
        yield from b.passos()
        a.taca = b.pronta().convert_alpha()
        tx, ty = m.p(X_TACA, v["base"] - 7)
        a.taca_pos = (round(tx - 54 * e / SUPER), round(ty - 102 * e / SUPER))
        img = ve.mancha_suave(m.v(50), m.v(9), (4, 14, 8), 190)
        a.fundo.blit(img, img.get_rect(center=(tx, ty)))
        a.fundo.blit(a.taca, a.taca_pos)
        yield
        # o reflexo do jogador e da taça no vidro: o rosto dele, de frente, quase apagado
        fantasma = yield from self._fantasma()
        ret = m.ret(v["x"] - v["meia"], v["topo"], v["meia"] * 2, v["base"] - v["topo"])
        corte = pygame.Surface(ret.size, pygame.SRCALPHA)
        fx, fy = m.p(v["x"] - 56, v["base"] + 130)
        corte.blit(fantasma, (round(fx - fantasma.get_width() / 2 - ret.x), round(fy - fantasma.get_height() - ret.y)))
        corte.set_alpha(104)
        a.fundo.blit(corte, ret)
        eco = pygame.transform.smoothscale_by(pygame.transform.flip(a.taca, True, False), 0.86)
        eco.set_alpha(30)
        a.fundo.set_clip(ret)
        a.fundo.blit(eco, eco.get_rect(midbottom=(tx + m.v(44), ty - m.v(8))))
        a.fundo.set_clip(None)
        yield
        camada.fill((210, 232, 250, 0))
        vidro = yield from _vidro_frente(mm, camada.get_size())
        yield
        camada.blit(vidro, (0, 0))
        yield
        a.fundo.blit(pygame.transform.smoothscale(camada, (w, h)), (0, 0))
        yield
        jx, jy = JOGADOR["vice"][:2]
        img = ve.mancha_suave(m.v(112), m.v(14), (4, 6, 16), 210)
        a.fundo.blit(img, img.get_rect(center=m.p(jx - 10, jy + 1)))
        yield from self._fechar_fundo(a, 45)
        r = random.Random(31)
        a.poeira = [(r.uniform(-1, 1), r.uniform(0, 1), r.uniform(0, 6.28), r.uniform(0.5, 1.3)) for _ in range(46)]
        a.cisco = [ve.ponto_suave((255, 232, 176), m.v(t)).convert_alpha() for t in (0.9, 1.3, 1.9)]
        a.brilho_taca = ve.brilho_radial(m.v(120), m.v(112), (80, 62, 22), 1.7).convert()
        a.estrelinha = ve.brilho_radial(m.v(15), m.v(15), (255, 240, 190), 1.8).convert()
        a.reflexo = self._reflexo_vidro(ret.size)
        a.ret_vidro = ret
        r = random.Random(8)
        a.confete_longe = [(r.uniform(ESQ, DIR), r.uniform(0, 330), r.uniform(10, 18), r.uniform(0, 6.28), lerp_cor(r.choice(CORES_FESTA), (50, 50, 100), 0.5))
                           for _ in range(34)]
        yield

    def _reflexo_vidro(self, tam):
        """Faixa de luz que atravessa o vidro de tempos em tempos (para somar)."""
        w, h = tam
        s = pygame.Surface((round(w * 0.42), h))
        lw = s.get_width()
        inclina = lw * 0.5
        for i in range(24):
            f = i / 23
            c = round(46 * math.sin(math.pi * f) ** 2)
            x = f * (lw - inclina)
            pygame.draw.polygon(s, (c, c, round(c * 1.05)), [(x + inclina, 0), (x + inclina + lw / 40 + 2, 0), (x + lw / 40 + 2, h), (x, h)])
        return ve.desfocar(s, 0.3).convert()

    def _fantasma(self):
        e = self.m.v(1.08) * SUPER
        b = Folha(-64, -262, 64, 6, e)
        p = {**pose_terceiro(0), "cabeca": (0, -229), "peito": (0, -188), "ombros": [(-28, -184), (28, -184)], "pescoco": (0, -206)}
        p["corpo"](b, p)
        yield from b.passos()
        img = b.pronta()
        c = Folha(*CABECA, e)
        _cabeca_frente(c, "triste", 0.2)
        yield from c.passos()
        cab = c.pronta()
        k = e / SUPER
        img.blit(cab, (round((64 + CABECA[0]) * k), round((262 - 229 + CABECA[1]) * k)))
        img = pygame.transform.flip(img, True, False)
        img.fill((46, 52, 70), special_flags=pygame.BLEND_RGB_ADD)
        yield
        return img

    # ---- o jogador
    def _montar_jogador(self, a):
        nome, m = a.nome, self.m
        x, y, esc, n, _ = JOGADOR[nome]
        e = m.v(esc) * SUPER
        x0, y0, x1, y1 = LIMITES_POSE[nome]
        festa = nome in ("semifinal", "final")
        rostos = {"semifinal": ("sorriso", "pisca"), "quartas": ("lado", "lado_fechado")}.get(nome)
        cabecas = {}
        a.quadros = []
        for i in range(n):
            f = i / n if festa else 0.5 - 0.5 * math.cos(i / n * 2 * math.pi)
            p = POSES[nome](f)
            b = Folha(x0, y0, x1, y1, e)
            p["corpo"](b, p)
            if nome == "terceiro":
                g = math.radians(5) * math.sin(i / n * 4 * math.pi)
                sy = p["peito"][1]
                _medalha(b, (0, sy - 8), (math.sin(g) * 62, sy - 8 + math.cos(g) * 62), BRONZE, 14.5)
            elif nome == "vice":
                g = math.radians(6) * math.sin(i / n * 4 * math.pi)
                mx, my = p["maos"][1]
                _medalha(b, (mx, my + 4), (mx + math.sin(g) * 44, my + 4 + math.cos(g) * 44), PRATA, 12, 0)
                _punho(b, (mx, my), 1)
            yield from b.passos()
            corpo = b.pronta()
            yield
            variantes = []
            for rosto in rostos or (p["rosto"],):
                chave = (rosto, p["giro"])
                if chave not in cabecas:
                    c = Folha(*CABECA, e)
                    if rosto == "costas":
                        _cabeca_costas(c)
                    elif rosto.startswith("lado"):
                        _cabeca_lado(c, "fechados" if rosto.endswith("fechado") else "abertos")
                    else:
                        _cabeca_frente(c, rosto, p.get("baixa", 0.0))
                    yield from c.passos()
                    c.s = pygame.transform.rotozoom(c.s, p["giro"], 1) if p["giro"] else c.s
                    cabecas[chave] = c.pronta()
                    yield
                cab = cabecas[chave]
                k = e / SUPER
                cx, cy = (CABECA[0] + CABECA[2]) / 2, (CABECA[1] + CABECA[3]) / 2
                g = math.radians(-p["giro"])
                cx, cy = cx * math.cos(g) - cy * math.sin(g), cx * math.sin(g) + cy * math.cos(g)
                centro = ((p["cabeca"][0] + cx - x0) * k, (p["cabeca"][1] + cy - y0) * k)
                img = corpo.copy()
                img.blit(cab, (round(centro[0] - cab.get_width() / 2), round(centro[1] - cab.get_height() / 2)))
                self._acender(nome, img)
                variantes.append(img.convert_alpha())
                yield
            a.quadros.append(variantes)
        px, py = m.p(x, y)
        a.pos = (px + x0 * e / SUPER, py + y0 * e / SUPER)
        a.centro = m.p(x, y - 150 * esc)
        a.sombra = ve.mancha_suave(m.v(92), m.v(13), (2, 14, 8), 220).convert_alpha()

    def _acender(self, nome, img):
        fino = max(2, round(self.m.v(2)))
        if nome == "semifinal":
            _iluminar(img, (255, 252, 244), (64, 56, 34), fino, (0.9, -0.2))
        elif nome == "final":
            _iluminar(img, (255, 252, 240), (96, 78, 34), fino, (-0.9, -0.2))
        elif nome == "quartas":
            _iluminar(img, (186, 194, 220), (104, 122, 158), fino, (-0.8, -0.6))
        elif nome == "terceiro":
            _iluminar(img, (218, 224, 240), (76, 88, 112), fino, (-0.5, -0.9))
        elif nome == "quarto":
            _iluminar(img, (184, 194, 224), (74, 88, 118), fino, (-0.5, -0.9))
        else:
            _iluminar(img, (178, 172, 206), (240, 188, 88), max(2, round(self.m.v(3.6))), (1, -0.25))

    # ---- letreiros
    def _montar_textos(self, a):
        m, nome = self.m, a.nome
        titulo, sub = TEXTOS[nome]
        if nome in CENTRO_FESTA:
            a.titulo, a.mascara = yield from _letreiro(titulo, m, 88, 690, (255, 250, 190), (250, 176, 28), (16, 104, 50), 2.2 if nome == "semifinal" else -2.2)
            yield
            a.sub = _faixa_festa(m, sub, 400 if nome == "semifinal" else 440).convert_alpha()
            yield
            yield from self._montar_trilha(a)
        else:
            cores = {"vice": ((255, 255, 255), (150, 164, 196), (44, 50, 92))}.get(nome, ((255, 255, 255), (150, 168, 202), (122, 22, 36)))
            a.titulo, a.mascara = yield from _letreiro(titulo, m, 82, 760, *cores)
            yield
            a.sub = _frase(m, sub).convert_alpha()
            yield
            if nome == "terceiro":
                a.selo = _placa(m, "3º", "LUGAR", BRONZE, 5).convert_alpha()
            elif nome == "quarto":
                a.selo = _placa(m, "4º", "LUGAR", ((120, 128, 144), (62, 68, 84), (176, 184, 198)), -5, True).convert_alpha()
        a.titulo = a.titulo.convert_alpha()
        a.mascara = a.mascara.convert_alpha()
        a.veu = pygame.Surface(self.tam).convert()
        a.risco = pygame.Surface(a.mascara.get_size(), pygame.SRCALPHA)
        yield

    def _montar_trilha(self, a):
        """A trilha QUARTAS, SEMI, FINAL: o painel, as linhas e os nós parados; o que pulsa é desenhado a cada quadro."""
        m = self.m
        mm = m.vezes(SUPER)
        atual = 1 if a.nome == "semifinal" else 2
        w, h = 560, 148
        s = pygame.Surface((round(mm.v(w)), round(mm.v(h))), pygame.SRCALPHA)
        s.fill((8, 14, 34, 0))
        q = Mapa(mm.k, s.get_width() / 2, mm.v(60))
        r = s.get_rect().inflate(-round(mm.v(4)), -round(mm.v(4)))
        pygame.draw.rect(s, (6, 11, 30, 205), r, border_radius=round(mm.v(26)))
        pygame.draw.rect(s, (*DOURADO, 220), r, max(1, round(mm.v(1.8))), border_radius=round(mm.v(26)))
        pygame.draw.rect(s, (*DOURADO, 70), r.inflate(-round(mm.v(8)), -round(mm.v(8))), max(1, round(mm.v(1))), border_radius=round(mm.v(22)))
        xs = (-190, 0, 190)
        for i in range(2):
            feito = i < atual
            x0, x1 = xs[i], xs[i + 1]
            capsula(s, TINTA_PRETA, q.p(x0, 0), q.p(x1, 0), mm.v(8), mm.v(8))
            capsula(s, (214, 154, 30) if feito else (58, 64, 88), q.p(x0, 0), q.p(x1, 0), mm.v(5.6), mm.v(5.6))
            capsula(s, (255, 224, 90) if feito else (84, 92, 120), q.p(x0, -1.6), q.p(x1, -1.6), mm.v(2.6), mm.v(2.6))
        for i, (x, nome) in enumerate(zip(xs, ("QUARTAS", "SEMI", "FINAL"))):
            feito, agora = i < atual, i == atual
            anel = (255, 214, 64) if feito or agora else (110, 118, 146)
            raio = 33 if agora else 29
            pygame.draw.circle(s, TINTA_PRETA, q.p(x, 0), mm.v(raio + 3))
            pygame.draw.circle(s, anel, q.p(x, 0), mm.v(raio))
            pygame.draw.circle(s, lerp_cor(anel, (110, 60, 0), 0.4), q.p(x, 0), mm.v(raio - 4))
            pygame.draw.circle(s, (18, 34, 84) if not agora else (22, 84, 56), q.p(x, 0), mm.v(raio - 5))
            if i < 2:
                bola = ve._bola_quadro(mm.v(20), 0.4 + i)
                s.blit(bola, bola.get_rect(center=q.p(x, 0)))
            else:
                b = Folha(-54, -102, 54, 8, mm.v(0.56))
                _taca(b)
                yield from b.passos()
                img = b.s
                if not agora:
                    img.fill((176, 176, 190), special_flags=pygame.BLEND_RGB_MULT)
                cx, cy = q.p(x, 24)
                s.blit(img, (cx - mm.v(0.56) * 54, cy - mm.v(0.56) * 102))
            if feito:  # visto de fase cumprida
                c = q.p(x + 21, 19)
                pygame.draw.circle(s, TINTA_PRETA, c, mm.v(12.5))
                pygame.draw.circle(s, (34, 166, 82), c, mm.v(10.4))
                ve.linha_grossa(s, (255, 255, 255), [(c[0] + mm.v(dx), c[1] + mm.v(dy)) for dx, dy in ((-4.6, 0.2), (-1.4, 3.8), (5, -3.8))], mm.v(3.2))
            cor = (255, 222, 74) if agora else (250, 246, 232) if feito else (150, 156, 178)
            txt = _texto_borda(nome, mm.v(27 if agora else 23), cor, TINTA_PRETA, mm.v(2))
            s.blit(txt, txt.get_rect(center=q.p(x, 59)))
        a.trilha = pygame.transform.smoothscale(s, (s.get_width() // SUPER, s.get_height() // SUPER)).convert_alpha()
        a.trilha_atual = xs[atual]
        a.pulso = ve.brilho_radial(m.v(78), m.v(78), (190, 142, 34), 1.4).convert()
        lado = round(m.v(36)) * 2  # o nó da fase atual, recortado, para ficar por cima do halo
        a.no = pygame.Surface((lado, lado), pygame.SRCALPHA)
        pygame.draw.circle(a.no, (255, 255, 255, 255), (lado // 2, lado // 2), lado // 2)
        a.no_canto = (round(a.trilha.get_width() / 2 + m.v(xs[atual]) - lado / 2), round(m.v(60) - lado / 2))
        a.no.blit(a.trilha, (0, 0), area=(*a.no_canto, lado, lado), special_flags=pygame.BLEND_RGBA_MULT)
        a.no = a.no.convert_alpha()
        yield

    # -------------------------------------------------- um quadro
    def desenhar(self, tela, nome, t, tempo):
        """t: relógio do jogo; tempo: segundos desde que a tela apareceu (para as entradas)."""
        self._medir(tela.get_size())
        if nome not in self.prontas:
            self.preparar(nome, self.tam)
        a = self.prontas[nome]
        if nome in CENTRO_FESTA:
            self._quadro_festa(tela, a, t, tempo)
        elif nome == "vice":
            self._quadro_vice(tela, a, t, tempo)
        else:
            self._quadro_chuva(tela, a, t, tempo)
        # a entrada: um clarão na vitória, um escurecer que se abre na derrota
        festa = nome in CENTRO_FESTA
        dur = 0.35 if festa else 0.8
        if tempo < dur:
            a.veu.fill((255, 250, 226) if festa else (4, 6, 14))
            a.veu.set_alpha(round(255 * (1 - suave(tempo / dur))))
            tela.blit(a.veu, (0, 0))

    def _jogador(self, tela, a, t, sobe=0.0, dx=0.0):
        n, volta = JOGADOR[a.nome][3:]
        variantes = a.quadros[int(t / volta * n) % n]
        c = t % 3.7
        img = variantes[1 if len(variantes) > 1 and (c < 0.13 or 0.3 < c < 0.4) else 0]
        tela.blit(img, (round(a.pos[0] + self.m.v(dx)), round(a.pos[1] - self.m.v(sobe))))

    def _quadro_festa(self, tela, a, t, tempo):
        m = self.m
        w, h = self.tam
        grande = a.nome == "final"
        tela.blit(a.fundo, (0, 0))
        if grande:
            self._fogos(tela, a, t)
        # torcida em pé, pulando, com a ola
        excita = 0.95 if grande else 0.72
        x_ola = (t * 300) % 1900 - 400
        anel_feito = False
        tres = m.v(1)
        for px, py, variantes, fase, x in a.torcida:
            if not anel_feito and py > a.anel[1]:
                tela.blit(a.anel[0], (0, a.anel[1]))
                anel_feito = True
            onda = math.exp(-((x - x_ola) / 80) ** 2)
            cima = onda > 0.35 or (math.sin(t * 2.1 + fase * 2.3) + 1) / 2 < excita * 0.9
            pulo = max(0.0, math.sin(t * 9 + fase)) * 3.0 * excita + 4 * onda
            tela.blit(variantes[cima], (px, py - round(pulo * tres)))
        self._bandeiras(tela, t, grande)
        for x, y, ini, per in a.flashes:
            f = (t + ini) % per
            if f < 0.12:
                _somar(tela, a.flash[min(2, int(f / 0.04))], m.p(x, y))
        desl = int(t * m.v(34)) % a.led_volta
        tela.blit(a.led, (0, round(m.v(BASE_TORCIDA + 0.5))), area=(desl, 0, w, a.led.get_height()))
        self._refletores(tela, a, t, grande)
        self._bandeirinhas(tela, t)
        self._confete(tela, a, t, 0)
        # o jogador
        x, y, esc = JOGADOR[a.nome][:3]
        if grande:
            f = (t / 1.0) % 1.0
            sobe = 14 + 50 * 4 * f * (1 - f)
            _somar(tela, a.halo, a.centro)
        else:
            sobe = 13 * abs(math.sin(t * 2 * math.pi / 0.95))
            _somar(tela, a.halo, a.centro)
        somb = pygame.transform.smoothscale_by(a.sombra, 1 - sobe / (150 if grande else 60))
        tela.blit(somb, somb.get_rect(center=m.p(x, y + (14 if grande else 2))))
        self._jogador(tela, a, t, sobe)
        self._confete(tela, a, t, 1)
        for sx, sy, vel, fase, cor, larg in a.serpentinas:
            self._serpentina(tela, sx, (sy + vel * t) % 760 - 60, t, fase, cor, larg)
        self._confete(tela, a, t, 2)
        # letreiros
        cx = CENTRO_FESTA[a.nome]
        self._entrar_titulo(tela, a, t, tempo, (cx, 88))
        k = suave((tempo - 0.45) / 0.35)
        if k > 0:
            r = a.sub.get_rect(center=m.p(cx, 188))
            corte = round(r.w * k / 2) * 2
            tela.blit(a.sub, (r.centerx - corte // 2, r.y), area=((r.w - corte) // 2, 0, corte, r.h))
        self._trilha(tela, a, t, tempo, cx)

    def _trilha(self, tela, a, t, tempo, cx):
        m = self.m
        k = suave((tempo - 0.75) / 0.4)
        if k <= 0:
            return
        topo = 352 + (1 - k) * 26
        a.trilha.set_alpha(round(255 * k))
        r = a.trilha.get_rect(midtop=m.p(cx, topo))
        tela.blit(a.trilha, r)
        if k < 1:
            return
        y = topo + 60
        p = 0.5 + 0.5 * math.sin(t * 4.2)
        centro = m.p(cx + a.trilha_atual, y)
        # o nó atual: um halo que respira e um anel que se abre
        img = pygame.transform.smoothscale_by(a.pulso, 0.78 + 0.3 * p)
        tela.blit(img, img.get_rect(center=centro), special_flags=pygame.BLEND_RGB_ADD)
        tela.blit(a.no, (r.x + a.no_canto[0], r.y + a.no_canto[1]))
        f = (t * 0.8) % 1.0
        pygame.draw.circle(tela, lerp_cor((255, 222, 74), (60, 60, 40), f), centro, m.v(35 + 15 * f), max(1, round(m.v(3 * (1 - f)))))
        if a.nome == "final":
            for i, (dx, dy) in enumerate(((-13, -16), (12, -20), (2, 4))):
                self._cintilar(tela, (centro[0] + m.v(dx), centro[1] + m.v(dy)), (t * 0.9 + i * 0.37) % 1.2, a.ponto, 7)
        # a luz que corre pela linha até a fase atual
        g = (t * 0.45) % 1.0
        x = lerp(-190, a.trilha_atual, suave(g))
        if abs(x + 190) > 32 and abs(x - a.trilha_atual) > 34 and abs(x) > (34 if a.trilha_atual else 0):
            _somar(tela, a.ponto, m.p(cx + x, y))
            pygame.draw.circle(tela, (255, 252, 230), m.p(cx + x, y), m.v(2.6))

    def _cintilar(self, tela, c, f, brilho, tam):
        """Faísca em cruz, que aparece e some (f em segundos; dura 0,4)."""
        if f > 0.4:
            return
        k = math.sin(math.pi * f / 0.4)
        _somar(tela, brilho, c)
        r = self.m.v(tam) * k
        larg = max(1, round(self.m.v(1.4) * k))
        pygame.draw.line(tela, (255, 252, 232), (c[0] - r, c[1]), (c[0] + r, c[1]), larg)
        pygame.draw.line(tela, (255, 252, 232), (c[0], c[1] - r), (c[0], c[1] + r), larg)

    def _bandeiras(self, tela, t, grande):
        """Bandeiras tremulando na arquibancada."""
        m = self.m
        lista = ((-62, 266, 46, (50, 30), 1, (VERDE, AMARELO)), (118, 344, 54, (54, 32), 1, (AMARELO, VERDE, AMARELO)),
                 (262, 264, 42, (44, 27), -1, (AZUL, BRANCO)), (470, 266, 44, (48, 29), 1, (VERDE, AMARELO)),
                 (640, 344, 54, (54, 32), -1, (VERDE, AMARELO, VERDE)), (700, 264, 42, (46, 28), 1, (BRANCO, VERDE, BRANCO)),
                 (868, 266, 46, (50, 30), -1, (AMARELO, AZUL)), (-20, 344, 52, (50, 30), 1, (AZUL, AMARELO)), (380, 344, 54, (58, 34), 1, (VERDE, AMARELO)),
                 (820, 344, 54, (54, 32), -1, (AMARELO, VERDE)))
        for i, (mx, my, mastro, (bw, bh), sentido, cores) in enumerate(lista if grande else lista[:7]):
            balanco = math.sin(t * 1.6 + i * 2.1) * 5
            topo = (mx + balanco, my - mastro)
            pygame.draw.line(tela, (46, 40, 40), m.p(mx, my), m.p(*topo), max(1, round(m.v(2.2))))
            pts = []
            for j in range(9):
                k = j / 8
                fase = t * 6 + i * 1.3 - j * 0.75
                pts.append((topo[0] + sentido * bw * k, topo[1] + math.sin(fase) * 4 * k, 0.76 + 0.24 * math.cos(fase)))
            alt = bh / len(cores)
            for (x1, y1, l1), (x2, y2, l2) in zip(pts, pts[1:]):
                for j, cor in enumerate(cores):
                    pygame.draw.polygon(tela, lerp_cor((10, 12, 34), cor, (l1 + l2) * 0.42),
                                        [m.p(x1, y1 + alt * j), m.p(x2, y2 + alt * j), m.p(x2, y2 + alt * (j + 1)), m.p(x1, y1 + alt * (j + 1))])

    def _bandeirinhas(self, tela, t):
        """Dois varais de bandeirinhas, de ponta a ponta, lá no alto."""
        m = self.m
        for v, (x0, x1, y, cai, n) in enumerate(((ESQ - 20, 420, -14, 46, 22), (390, DIR + 20, -16, 44, 25))):
            pts = []
            for i in range(n + 1):
                k = i / n
                pts.append((lerp(x0, x1, k) + math.sin(t * 1.3 + i * 0.5) * 1.2, y + cai * 4 * k * (1 - k) + math.sin(t * 1.9 + i * 0.4 + v) * 1.6))
            pygame.draw.lines(tela, (24, 22, 34), False, [m.p(*p) for p in pts], max(1, round(m.v(1.3))))
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                d = math.sin(t * 3.4 + i * 0.9) * 3
                w = (b[0] - a[0]) * 0.1
                cor = (VERDE, AMARELO, AZUL, BRANCO)[(i + v) % 4]
                meio = (a[0] + b[0]) / 2 + d
                pygame.draw.polygon(tela, lerp_cor(cor, (20, 20, 50), 0.22 + 0.06 * d / 3),
                                    [m.p(a[0] + w, a[1]), m.p(b[0] - w, b[1]), m.p(meio, (a[1] + b[1]) / 2 + 17)])

    def _refletores(self, tela, a, t, grande):
        """Feixes que varrem o estádio, desenhados pequenos e ampliados (o que já os deixa macios)."""
        w, h = self.tam
        a.vez += 1
        if a.vez % 2 == 1:
            s = a.luz_baixa
            s.fill((0, 0, 0))
            k = s.get_height() / 600
            ox = (s.get_width() - 800 * k) / 2

            def p(x, y):
                return (ox + x * k, y * k)
            # a torre que ficaria atrás do título saiu do desenho: o feixe dela nasce fora da tela
            esq, dir_ = (-215, 876) if grande else (-76, 1015)
            feixes = [(esq, 96, 52, 20, 0.50, 0.0, (58, 58, 48)), (dir_, 96, 128, 20, 0.46, 1.4, (58, 58, 48)),
                      (150, 188, 74, 24, 0.62, 2.2, (24, 56, 34)), (650, 188, 106, 24, 0.58, 4.0, (60, 52, 18))]
            if grande:
                feixes += [(-30, 178, 48, 26, 0.8, 1.0, (60, 52, 14)), (830, 178, 132, 26, 0.76, 3.0, (24, 58, 34)), (400, 196, 90, 34, 0.7, 5.0, (36, 42, 66))]
            tmp = a.tmp_baixa
            for x, y, ang, amp, vel, fase, cor in feixes:
                g = math.radians(ang + amp * math.sin(t * vel + fase))
                for abre, f in ((0.085, 1.0), (0.04, 1.2)):
                    tmp.fill((0, 0, 0))
                    c, sn, boca = math.cos(g), math.sin(g), 140 * abre  # a boca larga evita o serrilhado perto da lâmpada
                    pts = [p(x + sn * boca, y - c * boca), p(x - sn * boca, y + c * boca)]
                    pts += [p(x + math.cos(g + d) * 700, y + math.sin(g + d) * 700) for d in (abre, -abre)]
                    pygame.draw.polygon(tmp, tuple(int(v * f) for v in cor), pts)
                    s.blit(tmp, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            s.blit(a.some, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            if grande:  # os raios de ouro girando atrás do jogador
                x, y = JOGADOR["final"][0], 310
                a.raios.fill((0, 0, 0))
                for i in range(12):
                    g = t * 0.22 + i * math.pi / 6
                    pygame.draw.polygon(a.raios, (118, 88, 18), [p(x, y)] + [p(x + math.cos(g + d) * 380, y + math.sin(g + d) * 380) for d in (-0.13, 0.13)])
                a.raios.blit(a.roda, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
                s.blit(a.raios, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            macio = pygame.transform.smoothscale(s, (s.get_width() // 2, s.get_height() // 2))
            pygame.transform.smoothscale(macio, (w, h), a.luz_alta)
        tela.blit(a.luz_alta, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

    def _confete(self, tela, a, t, camada):
        m = self.m
        k, ox = m.k, m.ox
        sin = math.sin
        lote = []
        for quadros, x, y, vy, amp, vel, fase, giro in a.confete[camada]:
            yy = (y + vy * t) % 660 - 30
            xx = x + amp * sin(t * vel + fase)
            img = quadros[int(t * giro + fase * 3) % 16]
            lote.append((img, (ox + xx * k, yy * k)))
        tela.blits(lote, False)

    def _serpentina(self, tela, x, y, t, fase, cor, larg):
        m = self.m
        escura = lerp_cor(cor, (0, 0, 0), 0.4)
        ant = None
        for i in range(10):
            px = x + 9 * math.sin(t * 2.2 + fase + i * 0.65)
            py = y - i * 8
            torce = math.cos(t * 3 + fase * 2 + i * 0.55)
            meia = larg * abs(torce) + 0.6
            if ant:
                pygame.draw.polygon(tela, cor if torce > 0 else escura, [m.p(ant[0] - ant[2], ant[1]), m.p(ant[0] + ant[2], ant[1]), m.p(px + meia, py), m.p(px - meia, py)])
            ant = (px, py, meia)

    def _fogos(self, tela, a, t):
        """Fogos de artifício no céu, atrás da cobertura. Cada um é sorteado pela sua vez, sem guardar estado."""
        m = self.m
        tela.set_clip((0, 0, self.tam[0], round(m.v(176))))
        for i, (per, ini) in enumerate(((2.3, 0.0), (2.9, 1.1), (3.4, 2.0), (2.6, 0.6))):
            n, f = divmod(t + ini, per)
            if f > 1.7:
                continue
            chave = (i, int(n))
            if chave not in a.fogos:
                if len(a.fogos) > 12:
                    a.fogos.clear()
                r = random.Random(i * 7919 + int(n) * 13)
                cor = r.choice([(255, 210, 80), (255, 250, 235), (90, 235, 130), (130, 180, 255), (255, 120, 110)])
                a.fogos[chave] = (r.uniform(-60, 860), r.uniform(50, 128), cor,
                                  [(j / 44 * 2 * math.pi + r.uniform(-0.06, 0.06), r.uniform(0.82, 1.05)) for j in range(44)])
            x, y, cor, pontas = a.fogos[chave]
            d = (1 - math.exp(-3.0 * f)) * 66
            d0 = (1 - math.exp(-3.0 * max(0.0, f - 0.13))) * 66
            cai, cai0 = 16 * f * f, 16 * max(0.0, f - 0.13) ** 2
            k = max(0.0, 1 - f / 1.7)
            c = lerp_cor((36, 30, 72), lerp_cor(cor, (255, 255, 255), max(0.0, 0.8 - f * 3)), k ** 0.7)
            larg = max(1, round(m.v(2.0 * k + 0.4)))
            for g, v in pontas:
                cg, sg = math.cos(g) * v, math.sin(g) * v
                pygame.draw.line(tela, c, m.p(x + cg * d0, y + sg * d0 + cai0), m.p(x + cg * d, y + sg * d + cai), larg)
            if f < 0.35:
                _somar(tela, a.flash[0], m.p(x, y))
        tela.set_clip(None)

    def _entrar_titulo(self, tela, a, t, tempo, centro):
        """O título chega grande, pousa, e de tempos em tempos um brilho passa pelas letras."""
        m = self.m
        dur = 0.5
        k = limitar((tempo - 0.1) / dur, 0.0, 1.0)
        if k <= 0:
            return
        c = m.p(*centro)
        if k < 1:
            volta = 1 + 2.7 * (k - 1) ** 3 + 1.7 * (k - 1) ** 2
            esc = lerp(1.55 if a.nome in CENTRO_FESTA else 1.2, 1.0, volta)
            img = pygame.transform.smoothscale_by(a.titulo, esc)
            img.set_alpha(round(255 * min(1.0, k * 2.6)))
            tela.blit(img, img.get_rect(center=c))
            return
        r = a.titulo.get_rect(center=(round(c[0]), round(c[1])))
        tela.blit(a.titulo, r)
        ciclo = (tempo - 1.0) % (4.2 if a.nome in CENTRO_FESTA else 7.0)
        if 0 <= tempo - 1.0 and ciclo < 0.8:
            w, h = a.mascara.get_size()
            x = lerp(-h, w + h * 0.4, ciclo / 0.8)
            s = a.risco
            s.fill((255, 255, 255, 0))
            pygame.draw.polygon(s, (255, 255, 255, 170), [(x, 0), (x + h * 0.4, 0), (x + h * 0.1, h), (x - h * 0.3, h)])
            s.blit(a.mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            tela.blit(s, r)

    def _entrar_frase(self, tela, a, tempo, y):
        k = suave((tempo - 0.55) / 0.5)
        if k > 0:
            a.sub.set_alpha(round(255 * k))
            tela.blit(a.sub, a.sub.get_rect(center=self.m.p(400, y + (1 - k) * 8)))

    def _quadro_chuva(self, tela, a, t, tempo):
        m = self.m
        w, h = self.tam
        nome = a.nome
        tela.blit(a.fundo, (0, 0))
        self._cair(tela, a, t, 0)
        # respingos no gramado e ondas nas poças
        lote = []
        for i, (x, y, esc, ini, per) in enumerate(a.respingos):
            n, f = divmod(t + ini, per)
            f /= 0.34
            if f < 1:
                dx = (n * 173.7 + i * 61) % (DIR - ESQ)
                img = a.aneis[int(f * 6)]
                c = m.p(ESQ + dx, y)
                lote.append((img, (c[0] - img.get_width() / 2, c[1] - img.get_height() * 0.74)))
        tela.blits(lote, False)
        for x, y, ini, per in a.ondas:
            f = ((t + ini) % per) / per
            rx = m.v(3 + 17 * f)
            cor = lerp_cor((150, 168, 198), (84, 98, 128), f)
            c = m.p(x, y)
            pygame.draw.ellipse(tela, cor, (c[0] - rx, c[1] - rx * 0.15, rx * 2, rx * 0.3 + 1), 1)
        self._jogador(tela, a, t)
        self._cair(tela, a, t, 1)
        self._entrar_titulo(tela, a, t, tempo, (400, 78))
        self._entrar_frase(tela, a, tempo, 150)
        if nome != "quartas":
            self._selo(tela, a, tempo, t)

    def _selo(self, tela, a, tempo, t):
        """A placa do lugar cai e bate, como um carimbo."""
        k = limitar((tempo - 0.95) / 0.28, 0.0, 1.0)
        if k <= 0:
            return
        c = self.m.p(*((738, 300) if a.nome == "terceiro" else (740, 312)))
        if k < 1:
            img = pygame.transform.smoothscale_by(a.selo, lerp(1.8, 1.0, k * k))
            img.set_alpha(round(255 * min(1.0, k * 1.6)))
        else:
            img = a.selo
            img.set_alpha(255)
            d = tempo - 1.23
            if d < 0.25:  # treme ao bater
                c = (c[0] + math.sin(d * 90) * self.m.v(2.5) * (1 - d / 0.25), c[1])
        tela.blit(img, img.get_rect(center=c))

    def _cair(self, tela, a, t, camada):
        """Uma camada da chuva, com o vento levando para a esquerda."""
        m = self.m
        img, vel, gotas = a.chuva[camada]
        k, ox = m.k, m.ox
        lote = []
        for x, y, v in gotas:
            yy = (y + vel * v * t) % 660 - 40
            lote.append((img, (ox + (x - yy * 0.16) * k, yy * k)))
        tela.blits(lote, False)

    def _quadro_vice(self, tela, a, t, tempo):
        m = self.m
        v = VITRINE
        tela.blit(a.fundo, (0, 0))
        for x, y, vel, fase, cor in a.confete_longe:  # a festa dos outros, lá longe
            yy = 176 + (y + vel * t) % 190
            c = math.cos(t * 2.4 + fase)
            alt = max(1, round(m.v(2.4) * abs(c)))
            p = m.p(x + 5 * math.sin(t + fase), yy)
            pygame.draw.rect(tela, cor, (p[0], p[1], max(1, round(m.v(2.8))), alt))
        # a taça respira luz, e um reflexo atravessa o vidro
        k = 0.5 + 0.5 * math.sin(t * 1.5)
        a.brilho_taca.set_alpha(None)
        img = pygame.transform.smoothscale_by(a.brilho_taca, 0.9 + 0.12 * k)
        tela.blit(img, img.get_rect(center=m.p(X_TACA, 318)), special_flags=pygame.BLEND_RGB_ADD)
        for i, (dx, dy) in enumerate(((-38, -126), (44, -118), (-14, -84), (20, -140), (6, -40))):
            self._cintilar(tela, m.p(X_TACA + dx, v["base"] - 8 + dy), (t * 0.75 + i * 0.63) % 2.6, a.estrelinha, 11)
        f = (t % 5.2) / 1.5
        if f < 1:
            r = a.ret_vidro
            tela.set_clip(r)
            tela.blit(a.reflexo, (round(lerp(r.x - a.reflexo.get_width(), r.right, suave(f))), r.y), special_flags=pygame.BLEND_RGB_ADD)
            tela.set_clip(None)
        # poeira na luz do holofote
        for i, (u, d, fase, vel) in enumerate(a.poeira):
            d2 = (d + t * 0.016 * vel) % 1.0
            y = lerp(20, v["chao"] - 10, d2)
            meia = lerp(26, 160, (y + 30) / (v["chao"] + 36))
            x = v["x"] + 14 + u * meia + math.sin(t * 0.5 * vel + fase) * 9
            img = a.cisco[i % 3]
            img.set_alpha(round(210 * math.sin(d2 * math.pi) * (0.45 + 0.55 * math.sin(t * vel * 1.1 + fase) ** 2)))
            tela.blit(img, img.get_rect(center=m.p(x, y)))
        self._jogador(tela, a, t)
        self._entrar_titulo(tela, a, t, tempo, (400, 72))
        self._entrar_frase(tela, a, tempo, 140)


def _ver(nome):
    """Abre uma janela só com estas telas: 1 a 6 trocam de tela, ESPAÇO recomeça a entrada e ESC sai."""
    from classes.janela import escala_do_windows, tamanho_da_janela
    from utils.textos import desenhar_aviso_espaco
    escala = escala_do_windows()
    pygame.init()
    tela = pygame.display.set_mode(tamanho_da_janela(escala))
    cena, relogio, inicio = CenaFim(), pygame.time.Clock(), None
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                return
            if ev.type == pygame.KEYDOWN:
                if pygame.K_1 <= ev.key <= pygame.K_6:
                    nome = TELAS[ev.key - pygame.K_1]
                    inicio = None
                elif ev.key == pygame.K_SPACE:
                    inicio = None
        if inicio is None:
            cena.preparar(nome, tela.get_size())
            pygame.display.set_caption(f"{TELAS.index(nome) + 1} - {nome}")
            inicio = pygame.time.get_ticks() / 1000
        t = pygame.time.get_ticks() / 1000
        cena.desenhar(tela, nome, t, t - inicio)
        if t - inicio >= T_AVISO:
            desenhar_aviso_espaco(tela, "PARA CONTINUAR", cena.m.p(*CENTRO_AVISO[nome]), t - inicio - T_AVISO,
                                       escala=cena.m.k, antes="PRESSIONE")
        pygame.display.flip()
        relogio.tick(60)


if __name__ == "__main__":
    import sys
    pedida = sys.argv[1] if len(sys.argv) > 1 else TELAS[0]
    if pedida not in TELAS:
        sys.exit("telas: " + ", ".join(TELAS))
    _ver(pedida)
    pygame.quit()
