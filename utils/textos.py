"""Fontes e letreiros: grafite, fita crepe, teclas, títulos, subtítulos e botões."""
import math
import os

import pygame

from constants import AMARELO_GRAFITE, BRANCO, CONTORNO_OURO, FITA, FONTS_PATH, TEXTO, TINTA, VERDE_GRAFITE
from utils.desenho import desfocar, faixa_gradiente, pintar


# ---------------------------------------------------------------- utilidades
_fontes = {}


def fonte(tam):
    if tam not in _fontes:
        _fontes[tam] = pygame.font.Font(None, tam)
    return _fontes[tam]


def texto(tela, msg, tam, cor, centro, sombra=True):
    f = fonte(tam)
    if sombra:
        img = f.render(msg, True, (0, 0, 0))
        tela.blit(img, img.get_rect(center=(centro[0] + 3, centro[1] + 3)))
    img = f.render(msg, True, cor)
    tela.blit(img, img.get_rect(center=centro))
_fontes_estilo = {}
_cache_imagens = {}


def fonte_estilo(nome, tam):
    """nome: 'grafite' (Archivo Black) ou 'letreiro' (Anton)."""
    chave = (nome, tam)
    if chave not in _fontes_estilo:
        arquivo = {"grafite": "ArchivoBlack-Regular.ttf", "letreiro": "Anton-Regular.ttf"}[nome]
        caminho = os.path.join(FONTS_PATH, arquivo)
        try:
            _fontes_estilo[chave] = pygame.font.Font(caminho, tam)
        except (FileNotFoundError, OSError):
            _fontes_estilo[chave] = pygame.font.Font(None, round(tam * 1.35))
    return _fontes_estilo[chave]


def texto_grafite(msg, tam, cor=AMARELO_GRAFITE, volume=VERDE_GRAFITE, borda=3, prof=5, largura_max=None):
    """Texto com contorno preto e volume na diagonal, como as letras do título dos pênaltis."""
    chave = ("grafite", msg, tam, cor, volume, borda, prof, largura_max)
    if chave in _cache_imagens:
        return _cache_imagens[chave]
    f = fonte_estilo("grafite", tam)
    frente, lado, preto = f.render(msg, True, cor), f.render(msg, True, volume), f.render(msg, True, TINTA)
    m = borda * 2 + prof + 2
    s = pygame.Surface((frente.get_width() + m * 2, frente.get_height() + m * 2), pygame.SRCALPHA)
    voltas = [(x, y) for x in range(-borda, borda + 1) for y in range(-borda, borda + 1) if x * x + y * y <= borda * borda]
    for i in range(prof + 2, -1, -1):  # contorno preto em volta de todo o volume
        for ox, oy in voltas:
            s.blit(preto, (m + i + ox, m + i + oy))
    for i in range(prof, 0, -1):
        s.blit(lado, (m + i, m + i))
    for ox, oy in voltas:
        s.blit(preto, (m + ox, m + oy))
    s.blit(frente, (m, m))
    if largura_max and s.get_width() > largura_max:
        k = largura_max / s.get_width()
        s = pygame.transform.smoothscale(s, (largura_max, round(s.get_height() * k)))
    _cache_imagens[chave] = s
    return s


def texto_letreiro(msg, tam, cor=TEXTO, contorno=None, borda=2):
    f = fonte_estilo("letreiro", tam)
    img = f.render(msg, True, cor)
    if not contorno:
        return img
    preto = f.render(msg, True, contorno)
    s = pygame.Surface((img.get_width() + borda * 2, img.get_height() + borda * 2), pygame.SRCALPHA)
    for ox in range(-borda, borda + 1):
        for oy in range(-borda, borda + 1):
            s.blit(preto, (borda + ox, borda + oy))
    s.blit(img, (borda, borda))
    return s


def fita_crepe(msg, tam, giro=0, cor_fundo=FITA, cor_texto=(42, 34, 32), escala=1.0):
    """Texto escrito num pedaço de fita crepe colado. escala: para telas maiores que 800x600 (as etapas)."""
    chave = ("fita", msg, tam, giro, cor_fundo, cor_texto, escala)
    if chave in _cache_imagens:
        return _cache_imagens[chave]
    t = texto_letreiro(msg, round(tam * escala), cor_texto)
    dx, dy = round(3 * escala), round(4 * escala)
    s = pygame.Surface((t.get_width() + round(24 * escala), t.get_height() + round(6 * escala)), pygame.SRCALPHA)
    pygame.draw.rect(s, (0, 0, 0, 90), (dx, dy, s.get_width() - dx, s.get_height() - dy))
    pygame.draw.rect(s, cor_fundo, (0, 0, s.get_width() - dx, s.get_height() - dy))
    s.blit(t, t.get_rect(center=((s.get_width() - dx) // 2, (s.get_height() - dy) // 2)))
    if giro:
        s = pygame.transform.rotate(s, giro) if escala == 1 else pygame.transform.rotozoom(s, giro, 1)
    _cache_imagens[chave] = s
    return s


def tecla(rotulo, tam=18, escala=1.0):
    """Tecla desenhada, com a parte de baixo escura dando profundidade."""
    chave = ("tecla", rotulo, tam, escala)
    if chave in _cache_imagens:
        return _cache_imagens[chave]

    def e(v):
        return round(v * escala)
    t = fonte_estilo("grafite", e(tam)).render(rotulo, True, (30, 30, 30))
    w, h = max(e(44), t.get_width() + e(26)), t.get_height() + e(12)
    s = pygame.Surface((w + e(6), h + e(9)), pygame.SRCALPHA)
    pygame.draw.rect(s, TINTA, (0, e(3), w + e(6), h + e(6)), border_radius=e(9))
    pygame.draw.rect(s, TINTA, (0, 0, w + e(6), h + e(4)), border_radius=e(9))
    pygame.draw.rect(s, (175, 175, 168), (e(3), e(3), w, h), border_radius=e(7))
    pygame.draw.rect(s, (245, 245, 238), (e(3), e(3), w, h - e(5)), border_radius=e(7))
    s.blit(t, t.get_rect(center=(e(3) + w // 2, e(3) + (h - e(5)) // 2)))
    _cache_imagens[chave] = s
    return s


def seta_grafite(tela, x, y, escala=1.0):
    """Seta amarela de spray com contorno preto, apontando para a direita, centrada em (x, y)."""
    pts = [(-20, -6), (5, -6), (5, -14), (22, 0), (5, 14), (5, 6), (-20, 6)]

    def pontos(k):
        return [(x + px * escala * k, y + py * escala * k) for px, py in pts]
    pygame.draw.polygon(tela, TINTA, pontos(1.25))
    pygame.draw.polygon(tela, AMARELO_GRAFITE, pontos(1.0))


def texto_contornado(msg, tam, cor, cor_contorno, espessura, condensar=1.0):
    """Texto com contorno grosso, desenhado uma vez."""
    f = pygame.font.Font(None, tam)
    frente, atras = f.render(msg, True, cor), f.render(msg, True, cor_contorno)
    if condensar != 1.0:
        w, h = frente.get_size()
        frente = pygame.transform.smoothscale(frente, (round(w * condensar), h))
        atras = pygame.transform.smoothscale(atras, (round(w * condensar), h))
    w, h = frente.get_size()
    s = pygame.Surface((w + espessura * 2, h + espessura * 2), pygame.SRCALPHA)
    for i in range(24):
        a = i / 24 * 2 * math.pi
        s.blit(atras, (espessura + math.cos(a) * espessura, espessura + math.sin(a) * espessura))
    s.blit(frente, (espessura, espessura))
    return s


def criar_titulo(msg="CAMPEÃO DO MUNDO!", tam=86):
    """Título em dourado, com contorno, filete claro e sombra (CAMPEÃO DO MUNDO! na tela de campeão)."""
    f = pygame.font.Font(None, tam)
    condensar = 0.8

    def render(cor):
        img = f.render(msg, True, cor)
        return pygame.transform.smoothscale(img, (round(img.get_width() * condensar), img.get_height()))

    branco = render((255, 255, 255))
    w, h = branco.get_size()
    folga = 14
    s = pygame.Surface((w + folga * 2, h + folga * 2), pygame.SRCALPHA)
    sombra = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    escuro = render((0, 0, 0))
    for i in range(16):
        a = i / 16 * 2 * math.pi
        sombra.blit(escuro, (folga + math.cos(a) * 5, folga + 7 + math.sin(a) * 5))
    sombra = desfocar(sombra, 0.35)
    sombra.fill((255, 255, 255, 170), special_flags=pygame.BLEND_RGBA_MULT)
    s.blit(sombra, (0, 0))
    contorno = render(CONTORNO_OURO)
    for i in range(24):
        a = i / 24 * 2 * math.pi
        s.blit(contorno, (folga + math.cos(a) * 4.5, folga + math.sin(a) * 4.5))
    s.blit(render((255, 248, 215)), (folga, folga - 2))
    tinta = faixa_gradiente(w, h, [(0, (255, 252, 225)), (0.32, (255, 226, 96)), (0.52, (242, 182, 34)),
                                   (0.54, (214, 140, 18)), (0.78, (246, 196, 60)), (1, (170, 98, 12))])
    s.blit(pintar(branco, tinta), (folga, folga))
    return s, branco


def criar_subtitulo(frase="Do campo de barro ao topo do mundo!", w=600):
    msg = texto_contornado(frase, 32, TEXTO, (10, 14, 30), 2)
    h = 36
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    for x in range(w):
        borda = min(1, x / 110, (w - 1 - x) / 110)
        pygame.draw.line(s, (8, 14, 40, int(185 * borda)), (x, 0), (x, h))
        ouro = (235, 185, 40, int(230 * borda))
        s.set_at((x, 0), ouro)
        s.set_at((x, h - 1), ouro)
    s.blit(msg, msg.get_rect(center=(w // 2, h // 2 + 1)))
    return s


def criar_botao(tecla, acao, escala=1.0, fundo=175, borda=140):
    """Tecla desenhada como um botão, com a ação ao lado, sobre uma pílula escura."""

    def e(v):
        return round(v * escala)
    ft = pygame.font.Font(None, e(26))
    rotulo = ft.render(tecla, True, (30, 30, 42))
    w_tecla, h_tecla = max(e(34), rotulo.get_width() + e(20)), e(30)
    acao_img = texto_contornado(acao, e(28), TEXTO, (0, 0, 0), max(2, e(2)))
    w = e(10) + w_tecla + e(10) + acao_img.get_width() + e(8)
    h = e(44)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, (6, 10, 26, fundo), s.get_rect(), border_radius=h // 2)
    pygame.draw.rect(s, (235, 185, 40, borda), s.get_rect(), max(1, e(1)), border_radius=h // 2)
    tecla_r = pygame.Rect(e(10), (h - h_tecla) // 2 - e(2), w_tecla, h_tecla)
    desenhar_tecla(s, tecla_r, rotulo, escala)
    s.blit(acao_img, acao_img.get_rect(midleft=(tecla_r.right + e(8), h // 2)))
    return s


def desenhar_tecla(s, tecla_r, rotulo, escala=1.0):
    """Tecla de teclado em relevo; rotulo é uma imagem ou uma seta ("^", "v", "<", ">")."""

    def e(v):
        return round(v * escala)
    pygame.draw.rect(s, (25, 25, 34), tecla_r.inflate(e(4), e(4)).move(0, e(3)), border_radius=e(8))
    pygame.draw.rect(s, (140, 144, 162), tecla_r.move(0, e(3)), border_radius=e(7))
    topo = pygame.Surface(tecla_r.size, pygame.SRCALPHA)
    pygame.draw.rect(topo, BRANCO, topo.get_rect(), border_radius=e(7))
    topo = pintar(topo, faixa_gradiente(*tecla_r.size, [(0, (255, 255, 255)), (1, (200, 204, 216))]))
    s.blit(topo, tecla_r)
    if isinstance(rotulo, str):
        cx, cy, m = tecla_r.centerx, tecla_r.centery, tecla_r.h * 0.22
        giro = {"^": (0, -1), "v": (0, 1), "<": (-1, 0), ">": (1, 0)}[rotulo]
        ux, uy = giro
        pygame.draw.polygon(s, (30, 30, 42), [(cx + ux * m * 1.1, cy + uy * m * 1.1),
                                              (cx - ux * m * 0.7 - uy * m, cy - uy * m * 0.7 - ux * m),
                                              (cx - ux * m * 0.7 + uy * m, cy - uy * m * 0.7 + ux * m)])
    else:
        s.blit(rotulo, rotulo.get_rect(center=tecla_r.center))


def criar_ao_vivo():
    f = pygame.font.Font(None, 19)
    img = f.render("AO VIVO", True, BRANCO)
    s = pygame.Surface((img.get_width() + 24, 18), pygame.SRCALPHA)
    pygame.draw.rect(s, (175, 22, 32), s.get_rect(), border_radius=3)
    s.blit(img, (18, 3))
    return s


def desenhar_aviso_espaco(tela, acao, centro, t, piscar=True, escala=1.0, antes=""):
    """Tecla ESPAÇO + texto de grafite. Pisca como o aviso original. antes: texto à esquerda da tecla (opcional)."""
    k = tecla("ESPAÇO", escala=escala)
    txt = texto_grafite(acao, round(24 * escala), AMARELO_GRAFITE, TINTA, borda=round(2 * escala), prof=round(2 * escala))
    ini = texto_grafite(antes, round(24 * escala), AMARELO_GRAFITE, TINTA, borda=round(2 * escala), prof=round(2 * escala)) if antes else None
    espaco = round(10 * escala)
    w = k.get_width() + espaco + txt.get_width() + (ini.get_width() + espaco if ini else 0)
    x = centro[0] - w // 2
    if ini:
        if not piscar or int(t * 2) % 2 == 0:
            tela.blit(ini, ini.get_rect(midleft=(x, centro[1] - round(2 * escala))))
        x += ini.get_width() + espaco
    tela.blit(k, k.get_rect(midleft=(x, centro[1])))
    if not piscar or int(t * 2) % 2 == 0:
        tela.blit(txt, txt.get_rect(midleft=(x + k.get_width() + espaco, centro[1] - round(2 * escala))))
