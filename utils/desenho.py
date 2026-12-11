"""Peças de desenho reaproveitadas: degradês, desfoque, brilhos, cápsulas, membros e polígonos."""
import math

import pygame

from constants import CONTORNO, DOURADO, LUZ
from utils.helpers import cor_em, lerp


def faixa_gradiente(largura, altura, paradas, vertical=True):
    s = pygame.Surface((largura, altura), pygame.SRCALPHA)
    n = altura if vertical else largura
    for i in range(n):
        cor = cor_em(paradas, i / max(1, n - 1))
        if vertical:
            pygame.draw.line(s, cor, (0, i), (largura, i))
        else:
            pygame.draw.line(s, cor, (i, 0), (i, altura))
    return s


def pintar(mascara, tinta):
    """Pinta a parte desenhada em branco da máscara com a tinta, do mesmo tamanho."""
    s = mascara.copy()
    s.blit(tinta, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return s


def desfocar(s, k=0.5):
    """Desfoque barato: reduz e amplia de volta."""
    w, h = s.get_size()
    menor = pygame.transform.smoothscale(s, (max(1, round(w * k)), max(1, round(h * k))))
    return pygame.transform.smoothscale(menor, (w, h))


_brilhos = {}


def brilho_radial(rx, ry, cor, expoente=2.0):
    """Mancha de luz para somar à tela (BLEND_RGB_ADD): forte no centro, sumindo até a borda."""
    chave = (rx, ry, tuple(cor), expoente)
    if chave not in _brilhos:
        _brilhos[chave] = _criar_brilho(rx, ry, cor, expoente)
    return _brilhos[chave]


def _criar_brilho(rx, ry, cor, expoente):
    n = 32
    dados = bytearray()
    for y in range(n):
        for x in range(n):
            k = max(0.0, 1 - math.hypot((x + 0.5) / n * 2 - 1, (y + 0.5) / n * 2 - 1)) ** expoente
            dados += bytes((int(cor[0] * k), int(cor[1] * k), int(cor[2] * k)))
    img = pygame.image.frombytes(bytes(dados), (n, n), "RGB")
    return pygame.transform.smoothscale(img, (round(rx * 2), round(ry * 2))).convert()


def capsula(s, cor, a, b, ra, rb):
    """Segmento com pontas redondas, de raio ra em a até rb em b."""
    (ax, ay), (bx, by) = a, b
    d = math.hypot(bx - ax, by - ay) or 1
    nx, ny = -(by - ay) / d, (bx - ax) / d
    pygame.draw.polygon(s, cor, [(ax + nx * ra, ay + ny * ra), (bx + nx * rb, by + ny * rb),
                                 (bx - nx * rb, by - ny * rb), (ax - nx * ra, ay - ny * ra)])
    pygame.draw.circle(s, cor, a, ra)
    pygame.draw.circle(s, cor, b, rb)


def membro(s, segmentos, cores, contorno):
    """Braço ou perna em segmentos ligados [(a, b, raio em a, raio em b), ...]: contorno só por fora,
    lado da sombra e um reflexo do lado da luz."""
    base, sombra, luz = cores
    dx, dy = LUZ
    for a, b, ra, rb in segmentos:
        capsula(s, CONTORNO, a, b, ra + contorno, rb + contorno)
    for a, b, ra, rb in segmentos:
        capsula(s, sombra, a, b, ra, rb)
    for k, raio, cor in ((0.25, 0.75, base), (0.55, 0.2, luz)):
        for a, b, ra, rb in segmentos:
            capsula(s, cor, (a[0] + dx * ra * k, a[1] + dy * ra * k), (b[0] + dx * rb * k, b[1] + dy * rb * k),
                    ra * raio, rb * raio)


def faixa_membro(s, cor, a, b, ra, rb, t0, t1, desvio=0.0, encolher=1.0):
    """Faixa que veste o membro entre t0 e t1 (0 em a, 1 em b), como meia, punho ou manga."""
    (ax, ay), (bx, by) = a, b
    d = math.hypot(bx - ax, by - ay) or 1
    nx, ny = -(by - ay) / d, (bx - ax) / d
    pts = []
    for t, lado in ((t0, 1), (t1, 1), (t1, -1), (t0, -1)):
        r = lerp(ra, rb, t) * encolher
        cx, cy = lerp(ax, bx, t) + nx * desvio, lerp(ay, by, t) + ny * desvio
        pts.append((cx + nx * r * lado, cy + ny * r * lado))
    pygame.draw.polygon(s, cor, pts)


def poligono(s, cor, pts, contorno=0, cor_contorno=CONTORNO):
    if contorno:
        pygame.draw.polygon(s, cor_contorno, pts)
        for p, q in zip(pts, pts[1:] + pts[:1]):
            pygame.draw.line(s, cor_contorno, p, q, max(1, round(contorno * 2)))
            pygame.draw.circle(s, cor_contorno, p, contorno)
    pygame.draw.polygon(s, cor, pts)


def elipse(s, cor, rect, contorno=0, cor_contorno=CONTORNO):
    r = pygame.Rect(rect)
    if contorno:
        pygame.draw.ellipse(s, cor_contorno, r.inflate(round(contorno * 2), round(contorno * 2)))
    pygame.draw.ellipse(s, cor, r)


def titulo_pousando(img, k):
    """Título entrando grande e pousando com um quique (k de 0 a 1)."""
    c1, c3 = 1.70158, 2.70158
    escala = 1 + 0.9 * (1 - (1 + c3 * (k - 1) ** 3 + c1 * (k - 1) ** 2))
    if k < 1:
        tam = (round(img.get_width() * escala), round(img.get_height() * escala))
        img = pygame.transform.smoothscale(img, tam)
        img.set_alpha(int(255 * min(1, k * 3)))
    return img


def reflexo_titulo(tela, titulo, mascara, centro, k):
    """Faixa de brilho que passa pelas letras do título (k de 0 a 1)."""
    w, h = mascara.get_size()
    faixa = pygame.Surface((w, h), pygame.SRCALPHA)
    x = lerp(-120, w + 60, k)
    pygame.draw.polygon(faixa, (255, 255, 255, 150), [(x, 0), (x + 46, 0), (x + 16, h), (x - 30, h)])
    brilho = mascara.copy()
    brilho.blit(faixa, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    r = titulo.get_rect(center=centro)
    tela.blit(brilho, (r.x + 14, r.y + 14))


def painel_escuro(w, h, raio=10, alfa=210, borda=DOURADO, espessura=1, fundo=(6, 10, 30)):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, (*fundo, alfa), s.get_rect(), border_radius=raio)
    if borda:
        pygame.draw.rect(s, (*borda, 230), s.get_rect(), espessura, border_radius=raio)
    return s


def botao_pulsando(tela, img, brilho, centro, t):
    """O botão grande da capa: pulsa devagar, sem piscar."""
    pulso = (math.sin(t * 3.2) + 1) / 2
    b = brilho.copy()
    b.fill((int(255 * (0.4 + 0.6 * pulso)),) * 3, special_flags=pygame.BLEND_RGB_MULT)
    tela.blit(b, b.get_rect(center=centro), special_flags=pygame.BLEND_RGB_ADD)
    tam = 1 + 0.03 * pulso
    img = pygame.transform.smoothscale(img, (round(img.get_width() * tam), round(img.get_height() * tam)))
    tela.blit(img, img.get_rect(center=centro))
