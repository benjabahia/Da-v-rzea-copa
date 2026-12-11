"""Ícones desenhados por código: chuteira, energético, camisa, flecha e corações."""
import math

import pygame

from constants import AMARELO, BRANCO, PRATA, PRETO, TINTA, VERDE, VERMELHO
from utils.helpers import lerp_cor
from utils.textos import fonte


def desenhar_flecha(tela, x, y, cor=BRANCO):
    pts = [(x - 20, y - 6), (x + 5, y - 6), (x + 5, y - 14), (x + 22, y),
           (x + 5, y + 14), (x + 5, y + 6), (x - 20, y + 6)]
    pygame.draw.polygon(tela, cor, pts)


# ---------------------------------------------------------------- desenhos
def desenhar_chuteira(tela, x, y, s=1.0):
    def p(dx, dy):
        return (x + dx * s, y + dy * s)

    pts = [p(-14, -12), p(-3, -12), p(-1, -3), p(13, 0), p(17, 7), p(-14, 7)]
    pygame.draw.polygon(tela, VERMELHO, pts)
    pygame.draw.polygon(tela, PRETO, pts, max(1, round(2 * s)))
    pygame.draw.line(tela, BRANCO, p(-11, -6), p(-2, -6), max(1, round(2 * s)))
    pygame.draw.line(tela, BRANCO, p(-11, -2), p(0, -2), max(1, round(2 * s)))
    for i in range(4):  # travas
        pygame.draw.circle(tela, PRETO, p(-10 + i * 8, 9), max(1, round(2 * s)))


def desenhar_energetico(tela, x, y, s=1.0):
    def p(dx, dy):
        return (x + dx * s, y + dy * s)

    corpo = pygame.Rect(round(x - 10 * s), round(y - 15 * s), round(20 * s), round(32 * s))
    pygame.draw.rect(tela, (0, 165, 200), corpo, border_radius=max(1, round(4 * s)))
    pygame.draw.rect(tela, PRETO, corpo, max(1, round(2 * s)), border_radius=max(1, round(4 * s)))
    tampa = pygame.Rect(round(x - 8 * s), round(y - 18 * s), round(16 * s), round(6 * s))
    pygame.draw.ellipse(tela, PRATA, tampa)
    pygame.draw.ellipse(tela, PRETO, tampa, 1)
    pygame.draw.line(tela, PRETO, p(-2, -15), p(3, -15), max(1, round(2 * s)))  # lacre
    raio = [p(2, -9), p(-6, 3), p(-1, 3), p(-3, 13), p(6, -1), p(1, -1), p(5, -9)]
    pygame.draw.polygon(tela, AMARELO, raio)
    pygame.draw.polygon(tela, PRETO, raio, 1)


def desenhar_camisa(tela, x, y, s=1.0):
    def p(dx, dy):
        return (x + dx * s, y + dy * s)

    pts = [p(-4, -16), p(4, -16), p(10, -14), p(20, -6), p(14, 0), p(10, -4),
           p(10, 16), p(-10, 16), p(-10, -4), p(-14, 0), p(-20, -6), p(-10, -14)]
    pygame.draw.polygon(tela, AMARELO, pts)
    pygame.draw.polygon(tela, VERDE, pts, max(1, round(2 * s)))
    pygame.draw.line(tela, VERDE, p(-4, -16), p(0, -11), max(2, round(3 * s)))
    pygame.draw.line(tela, VERDE, p(0, -11), p(4, -16), max(2, round(3 * s)))
    img = fonte(max(10, round(16 * s))).render("10", True, VERDE)
    tela.blit(img, img.get_rect(center=p(0, 3)))


def desenhar_coracao(tela, cx, cy, tam, cor, cheio=True):
    """Coração de largura tam centrado em (cx, cy); vazio desenha só o contorno."""
    k = tam / 32
    pts = []
    for i in range(36):
        a = i / 36 * 2 * math.pi
        x = 16 * math.sin(a) ** 3
        y = -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
        pts.append((cx + x * k, cy + (y - 2.5) * k))
    if cheio:
        pygame.draw.polygon(tela, cor, pts)
        pygame.draw.polygon(tela, (120, 10, 10), pts, 1)
    else:
        pygame.draw.polygon(tela, cor, pts, 2)


_coracoes = {}


def imagem_coracao(tam, cor, miolo=23 / 30, brilho=True):
    """Coração de spray de tam pixels de largura: contorno preto, o miolo colorido e um reflexo, com supersampling."""
    chave = (tam, cor, round(miolo, 3), brilho)
    if chave not in _coracoes:
        ss = 3
        n = round(tam * 1.3) * ss
        s = pygame.Surface((n, n), pygame.SRCALPHA)
        c = n / 2
        sombra = pygame.Surface((n, n), pygame.SRCALPHA)
        desenhar_coracao(sombra, c + tam * 0.07 * ss, c + tam * 0.09 * ss, tam * ss, TINTA)
        sombra.set_alpha(90)
        s.blit(sombra, (0, 0))
        desenhar_coracao(s, c, c, tam * ss, TINTA)
        desenhar_coracao(s, c, c, tam * miolo * ss, cor)
        if brilho:
            e = tam * miolo * ss / 32
            pygame.draw.ellipse(s, lerp_cor(cor, BRANCO, 0.6), (c - 11 * e, c - 11.5 * e, 6 * e, 4.5 * e))
        _coracoes[chave] = pygame.transform.smoothscale(s, (n // ss, n // ss))
    return _coracoes[chave]
