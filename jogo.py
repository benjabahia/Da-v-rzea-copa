import array
import math
import os
import random

import pygame

LARGURA, ALTURA = 800, 600
FPS = 60
TOPO_HUD = 50

# ---------------------------------------------------------------- dificuldade
VIDAS = 4  # vidas em cada fase de coleta; voltam ao máximo ao passar de fase

# velocidades verticais em pixels por frame, por fase
VEL_ITEM = {1: 5, 2: 8, 3: 11}
VEL_GUARDA = {1: 2.5, 2: 4, 3: 6}

# o guarda é maior que os outros rivais, para alcançar todos os pontos de onde se pega o item
ESCALA_GUARDA = 1.3
LARGURA_GUARDA, ALTURA_GUARDA = 42, 84  # área de colisão, igual ao desenho (braços incluídos)
X_GUARDA = LARGURA - 73  # logo à frente do item

# ---------------------------------------------------------------- som
# volumes de 0.0 (mudo) a 1.0 (máximo)
VOLUME_APITO = 0.35
VOLUME_CHUTE = 0.8
VOLUME_GOL = 0.7
VOLUME_LAMENTO = 0.7
VOLUME_ITEM = 0.5
VOLUME_VIDA = 0.5
VOLUME_DERROTA = 0.6
VOLUME_TORCIDA = 0.15  # torcida de fundo nas cobranças de pênalti
VOLUME_VITORIA = 0.7  # fanfarra da tela de campeão

# um arquivo com o nome do som nesta pasta (ex.: sons/apito.wav) substitui o som gerado
PASTA_SONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sons")
EXTENSOES_SOM = (".wav", ".ogg", ".mp3")
TAXA = 22050  # amostras por segundo; mais que isso só deixa a abertura do jogo lenta

# ---------------------------------------------------------------- cores
PELE = (224, 172, 105)
CABELO = (40, 25, 15)
BRANCO = (245, 245, 245)
PRETO = (15, 15, 15)
AMARELO = (255, 215, 0)
VERDE = (0, 150, 60)
AZUL = (30, 70, 200)
VERMELHO = (220, 30, 30)
DOURADO = (235, 185, 40)
PRATA = (195, 200, 210)
BRONZE = (190, 120, 60)
TEXTO = (245, 245, 245)

# O visual do jogador muda a cada consumível pego
VISUAL_JOGADOR = {
    1: {"camisa": (170, 165, 150), "calcao": (100, 70, 45), "meia": None, "pe": PELE},  # descalço
    2: {"camisa": (170, 165, 150), "calcao": (100, 70, 45), "meia": None, "pe": VERMELHO},  # com chuteira
    3: {"camisa": BRANCO, "listra": VERMELHO, "calcao": PRETO, "meia": BRANCO, "pe": VERMELHO},  # uniforme do clube
    4: {"camisa": AMARELO, "gola": VERDE, "calcao": AZUL, "meia": BRANCO, "pe": VERMELHO, "numero": "10"},
}
VISUAL_RIVAL_BARRO = {"camisa": (60, 90, 160), "calcao": (80, 60, 40), "meia": None, "pe": PELE}
VISUAL_RIVAL_BAIRRO = {"camisa": (125, 50, 165), "calcao": (70, 70, 80), "meia": (125, 50, 165), "pe": PRETO}
VISUAL_ZAGUEIRO = {"camisa": (140, 0, 30), "calcao": BRANCO, "meia": (140, 0, 30), "pe": PRETO}
VISUAL_ADV_FINAL = {"camisa": (230, 230, 230), "listra": (20, 40, 140), "calcao": (20, 40, 140),
                    "meia": BRANCO, "pe": PRETO}
VISUAL_TERCEIRO = {"camisa": (0, 110, 70), "calcao": BRANCO, "meia": (0, 110, 70), "pe": PRETO}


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


def lerp(a, b, k):
    return a + (b - a) * k


def lerp_cor(c1, c2, k):
    return tuple(int(lerp(a, b, k)) for a, b in zip(c1, c2))


def limitar(v, lo, hi):
    return max(lo, min(hi, v))


def gradiente(c1, c2):
    s = pygame.Surface((LARGURA, ALTURA))
    for y in range(ALTURA):
        pygame.draw.line(s, lerp_cor(c1, c2, y / ALTURA), (0, y), (LARGURA, y))
    return s


def escurecer(tela, alfa=150):
    camada = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
    camada.fill((0, 0, 0, alfa))
    tela.blit(camada, (0, 0))


def desenhar_flecha(tela, x, y, cor=BRANCO):
    pts = [(x - 20, y - 6), (x + 5, y - 6), (x + 5, y - 14), (x + 22, y),
           (x + 5, y + 14), (x + 5, y + 6), (x - 20, y + 6)]
    pygame.draw.polygon(tela, cor, pts)


# ---------------------------------------------------------------- desenhos
def desenhar_pessoa(tela, cx, cy, v, s=1.0, bracos_cima=False, humor=None):
    """Desenha um jogador centrado em (cx, cy). Altura ~63*s (da cabeça aos pés)."""

    def r(x, y, w, h):
        return pygame.Rect(round(cx + x * s), round(cy + y * s), max(1, round(w * s)), max(1, round(h * s)))

    def p(x, y):
        return (round(cx + x * s), round(cy + y * s))

    camisa = v["camisa"]
    mao = v.get("luvas", PELE)

    # pernas, meias e pés
    for lx in (-8, 2):
        pygame.draw.rect(tela, PELE, r(lx, 15, 6, 13))
        if v.get("meia"):
            pygame.draw.rect(tela, v["meia"], r(lx, 20, 6, 8))
    for lx in (-11, 2):
        pygame.draw.ellipse(tela, v["pe"], r(lx, 27, 9, 5))

    # braços
    if bracos_cima:
        for ax in (-17, 12):
            pygame.draw.rect(tela, PELE, r(ax, -38, 5, 26))
            pygame.draw.rect(tela, camisa, r(ax, -14, 5, 6))
            pygame.draw.circle(tela, mao, p(ax + 2.5, -38), max(2, round(4 * s)))
    else:
        for ax in (-16, 11):
            pygame.draw.rect(tela, camisa, r(ax, -12, 5, 7))
            pygame.draw.rect(tela, PELE, r(ax, -5, 5, 10))
            pygame.draw.circle(tela, mao, p(ax + 2.5, 6), max(2, round(3 * s)))

    # tronco
    pygame.draw.rect(tela, camisa, r(-11, -13, 22, 21), border_radius=max(1, round(3 * s)))
    if v.get("listra"):
        pygame.draw.rect(tela, v["listra"], r(-2, -13, 4, 21))
    if v.get("gola"):
        pygame.draw.rect(tela, v["gola"], r(-5, -13, 10, 3))
    if v.get("numero"):
        img = fonte(max(10, round(15 * s))).render(v["numero"], True, v.get("gola", PRETO))
        tela.blit(img, img.get_rect(center=p(0, -2)))
    pygame.draw.rect(tela, v["calcao"], r(-11, 7, 22, 9))

    # cabeça
    pygame.draw.circle(tela, PELE, p(0, -22), round(9 * s))
    pygame.draw.ellipse(tela, CABELO, r(-9, -32, 18, 8))
    olho = max(1, round(1.3 * s))
    pygame.draw.circle(tela, PRETO, p(-3.5, -23), olho)
    pygame.draw.circle(tela, PRETO, p(3.5, -23), olho)
    espessura = max(1, round(s))
    if humor == "feliz":
        pygame.draw.arc(tela, PRETO, r(-4, -22, 8, 6), math.pi, 2 * math.pi, espessura)
    elif humor == "triste":
        pygame.draw.arc(tela, PRETO, r(-4, -18, 8, 5), 0, math.pi, espessura)
    else:
        pygame.draw.line(tela, PRETO, p(-3, -18), p(3, -18), espessura)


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


def desenhar_brilho(tela, x, y, t, raio=28):
    r = int(raio + math.sin(t * 5) * 4)
    s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
    pygame.draw.circle(s, (255, 255, 150, 90), (r, r), r)
    tela.blit(s, (x - r, y - r))


def desenhar_bola(tela, x, y, r, angulo=None):
    r = max(3, round(r))
    cx, cy = round(x), round(y)
    pygame.draw.circle(tela, BRANCO, (cx, cy), r)
    if angulo is not None:
        ox = round(math.cos(angulo) * r * 0.28)
        oy = round(math.sin(angulo) * r * 0.28)
        pygame.draw.circle(tela, PRETO, (cx + ox, cy + oy), max(2, r // 3))
        for k in range(3):
            a = angulo + k * (2 * math.pi / 3)
            px = round(cx + math.cos(a) * r * 0.78)
            py = round(cy + math.sin(a) * r * 0.78)
            pygame.draw.circle(tela, PRETO, (px, py), max(1, r // 4))
    else:
        pygame.draw.circle(tela, PRETO, (cx, cy), max(2, r // 3))
    pygame.draw.circle(tela, PRETO, (cx, cy), r, 1)


def desenhar_taca(tela, x, base_y, s=1.0):
    """Taça dourada genérica, com a base apoiada em base_y."""
    w = max(3, round(6 * s))
    pygame.draw.circle(tela, DOURADO, (x - 36 * s, base_y - 92 * s), 15 * s, w)
    pygame.draw.circle(tela, DOURADO, (x + 36 * s, base_y - 92 * s), 15 * s, w)
    pygame.draw.rect(tela, (120, 80, 20), (x - 28 * s, base_y - 14 * s, 56 * s, 14 * s), border_radius=3)
    pygame.draw.rect(tela, DOURADO, (x - 7 * s, base_y - 42 * s, 14 * s, 30 * s))
    pygame.draw.ellipse(tela, DOURADO, (x - 18 * s, base_y - 48 * s, 36 * s, 12 * s))
    pygame.draw.ellipse(tela, DOURADO, (x - 34 * s, base_y - 122 * s, 68 * s, 80 * s))
    pygame.draw.ellipse(tela, (255, 225, 110), (x - 34 * s, base_y - 126 * s, 68 * s, 14 * s))
    pygame.draw.ellipse(tela, (255, 245, 180), (x - 22 * s, base_y - 108 * s, 9 * s, 36 * s))


# ---------------------------------------------------------------- cenários
def fundo_barro():
    s = pygame.Surface((LARGURA, ALTURA))
    s.fill((150, 100, 60))
    rnd = random.Random(3)
    for _ in range(160):
        cor = rnd.choice([(135, 88, 50), (165, 115, 72), (125, 82, 46), (170, 125, 80)])
        pygame.draw.ellipse(s, cor, (rnd.randint(-20, LARGURA), rnd.randint(TOPO_HUD, ALTURA),
                                     rnd.randint(10, 70), rnd.randint(5, 25)))
    for _ in range(45):  # tufos de mato
        x, y = rnd.randint(0, LARGURA), rnd.randint(TOPO_HUD + 8, ALTURA)
        for k in (-3, 0, 3):
            pygame.draw.line(s, (90, 120, 40), (x, y), (x + k, y - 7), 2)
    linha = (205, 175, 135)
    meio = (TOPO_HUD + ALTURA) // 2
    pygame.draw.line(s, linha, (LARGURA // 2, TOPO_HUD), (LARGURA // 2, ALTURA), 3)
    pygame.draw.circle(s, linha, (LARGURA // 2, meio), 60, 3)
    madeira = (100, 65, 30)
    for x in (6, LARGURA - 12):  # traves de madeira
        pygame.draw.rect(s, madeira, (x, meio - 50, 6, 100))
        pygame.draw.circle(s, (70, 45, 20), (x + 3, meio - 50), 5)
        pygame.draw.circle(s, (70, 45, 20), (x + 3, meio + 50), 5)
    return s


def linha_gasta(s, pontos, rnd):
    """Linha branca desgastada: liga os pontos em trechos curtos, com falhas."""
    for (x1, y1), (x2, y2) in zip(pontos, pontos[1:]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) // 12))
        for i in range(n):
            if rnd.random() < 0.18:
                continue
            ini = (lerp(x1, x2, i / n), lerp(y1, y2, i / n))
            fim = (lerp(x1, x2, (i + 1) / n), lerp(y1, y2, (i + 1) / n))
            cor = rnd.choice([(220, 222, 205), (195, 200, 175), (170, 180, 140)])
            pygame.draw.line(s, cor, ini, fim, 3)


def fundo_bairro():
    s = pygame.Surface((LARGURA, ALTURA))
    for i, x in enumerate(range(0, LARGURA, 80)):
        pygame.draw.rect(s, (80, 128, 52) if i % 2 == 0 else (86, 136, 56), (x, 0, 80, ALTURA))
    rnd = random.Random(5)
    for _ in range(220):  # grama irregular
        cor = rnd.choice([(72, 115, 45), (98, 140, 55), (120, 138, 60), (68, 122, 50)])
        pygame.draw.ellipse(s, cor, (rnd.randint(-20, LARGURA), rnd.randint(TOPO_HUD, ALTURA),
                                     rnd.randint(8, 45), rnd.randint(4, 14)))
    meio = (TOPO_HUD + ALTURA) // 2
    falhas = [(60, meio), (LARGURA - 60, meio), (LARGURA // 2, meio)]  # terra onde mais se pisa
    falhas += [(rnd.randint(60, LARGURA - 60), rnd.randint(TOPO_HUD + 30, ALTURA - 30)) for _ in range(7)]
    for fx, fy in falhas:
        for _ in range(14):
            cor = rnd.choice([(150, 112, 68), (138, 102, 60), (160, 125, 78)])
            pygame.draw.ellipse(s, cor, (fx + rnd.randint(-40, 20), fy + rnd.randint(-18, 8),
                                         rnd.randint(12, 36), rnd.randint(6, 18)))
    for _ in range(60):  # tufos de mato
        x, y = rnd.randint(0, LARGURA), rnd.randint(TOPO_HUD + 8, ALTURA)
        for k in (-3, 0, 3):
            pygame.draw.line(s, (55, 100, 35), (x, y), (x + k, y - 6), 2)
    campo = pygame.Rect(20, TOPO_HUD + 15, LARGURA - 40, ALTURA - TOPO_HUD - 30)
    linha_gasta(s, [campo.topleft, campo.topright, campo.bottomright, campo.bottomleft, campo.topleft], rnd)
    linha_gasta(s, [(LARGURA // 2, campo.top), (LARGURA // 2, campo.bottom)], rnd)
    circulo = [(LARGURA // 2 + math.cos(a * math.pi / 18) * 65, campo.centery + math.sin(a * math.pi / 18) * 65)
               for a in range(37)]
    linha_gasta(s, circulo, rnd)
    for borda, fundo_area in ((campo.left, campo.left + 80), (campo.right, campo.right - 80)):
        linha_gasta(s, [(borda, campo.centery - 90), (fundo_area, campo.centery - 90),
                        (fundo_area, campo.centery + 90), (borda, campo.centery + 90)], rnd)
    for x in (6, LARGURA - 12):  # traves simples, sem rede
        pygame.draw.rect(s, (215, 215, 210), (x, campo.centery - 50, 6, 100))
        pygame.draw.circle(s, (170, 170, 165), (x + 3, campo.centery - 50), 5)
        pygame.draw.circle(s, (170, 170, 165), (x + 3, campo.centery + 50), 5)
    return s


def fundo_gramado():
    s = pygame.Surface((LARGURA, ALTURA))
    for i, x in enumerate(range(0, LARGURA, 80)):
        pygame.draw.rect(s, (40, 140, 55) if i % 2 == 0 else (50, 155, 65), (x, 0, 80, ALTURA))
    campo = pygame.Rect(20, TOPO_HUD + 15, LARGURA - 40, ALTURA - TOPO_HUD - 30)
    pygame.draw.rect(s, BRANCO, campo, 3)
    pygame.draw.line(s, BRANCO, (LARGURA // 2, campo.top), (LARGURA // 2, campo.bottom), 3)
    pygame.draw.circle(s, BRANCO, (LARGURA // 2, campo.centery), 70, 3)
    for lado in (campo.left, campo.right - 110):
        pygame.draw.rect(s, BRANCO, (lado, campo.centery - 120, 110, 240), 3)
    pygame.draw.rect(s, BRANCO, (campo.left - 14, campo.centery - 45, 14, 90), 3)
    pygame.draw.rect(s, BRANCO, (campo.right, campo.centery - 45, 14, 90), 3)
    return s


def fundo_quarto():
    """Quarto à noite: parede, janela com lua, pôster velho, chão e a bola esquecida no canto."""
    s = pygame.Surface((LARGURA, ALTURA))
    s.fill((36, 40, 74))
    for x in range(0, LARGURA, 40):  # papel de parede listrado
        pygame.draw.rect(s, (40, 45, 80), (x, 0, 20, 478))

    # janela com lua e cortinas
    janela = pygame.Rect(60, 150, 150, 118)
    pygame.draw.rect(s, (14, 18, 46), janela)
    pygame.draw.circle(s, (240, 235, 200), (178, 182), 17)
    pygame.draw.circle(s, (14, 18, 46), (186, 176), 15)
    madeira = (95, 68, 45)
    pygame.draw.rect(s, madeira, janela, 6)
    pygame.draw.line(s, madeira, (janela.centerx, janela.top), (janela.centerx, janela.bottom), 5)
    pygame.draw.line(s, madeira, (janela.left, janela.centery), (janela.right, janela.centery), 5)
    pygame.draw.rect(s, (110, 80, 55), (janela.left - 10, janela.bottom, janela.width + 20, 8))
    pygame.draw.line(s, (60, 45, 35), (30, 138), (240, 138), 4)
    pygame.draw.polygon(s, (120, 45, 60), [(38, 138), (72, 138), (62, 296), (38, 296)])
    pygame.draw.polygon(s, (120, 45, 60), [(198, 138), (232, 138), (232, 296), (208, 296)])

    # pôster do sonho antigo, com o canto descolando
    poster = pygame.Rect(616, 140, 100, 124)
    pygame.draw.rect(s, (60, 110, 70), poster)
    pygame.draw.circle(s, (225, 225, 215), (poster.centerx, poster.top + 50), 24)
    pygame.draw.circle(s, (60, 60, 60), (poster.centerx, poster.top + 50), 8)
    img = fonte(26).render("CRAQUE", True, (230, 220, 150))
    s.blit(img, img.get_rect(center=(poster.centerx, poster.top + 92)))
    pygame.draw.polygon(s, (36, 40, 74), [(poster.right, poster.bottom - 22), poster.bottomright,
                                          (poster.right - 22, poster.bottom)])
    pygame.draw.polygon(s, (175, 190, 170), [(poster.right, poster.bottom - 22), (poster.right - 22, poster.bottom),
                                             (poster.right - 19, poster.bottom - 19)])
    for canto in (poster.topleft, poster.topright, poster.bottomleft):
        pygame.draw.rect(s, (235, 225, 170), (canto[0] - 7, canto[1] - 4, 14, 8))

    # chão de tacos
    pygame.draw.rect(s, (80, 58, 42), (0, 478, LARGURA, ALTURA - 478))
    pygame.draw.rect(s, (55, 40, 30), (0, 470, LARGURA, 8))  # rodapé
    for i, y in enumerate(range(478, ALTURA, 24)):
        pygame.draw.line(s, (62, 44, 32), (0, y), (LARGURA, y), 2)
        for x in range((i % 2) * 70, LARGURA, 140):
            pygame.draw.line(s, (62, 44, 32), (x, y), (x, y + 24), 2)

    # bola e chuteira esquecidas no canto, com teia de aranha
    desenhar_bola(s, 40, 457, 20)
    desenhar_chuteira(s, 100, 466, 1.1)
    teia = (170, 170, 185)
    centro = (0, 410)
    raios = [(30, 438), (52, 446), (62, 470), (14, 476)]
    for ponta in raios:
        pygame.draw.line(s, teia, centro, ponta, 1)
    for k in (0.35, 0.6, 0.85):
        pygame.draw.lines(s, teia, False, [(lerp(centro[0], x, k), lerp(centro[1], y, k)) for x, y in raios], 1)
    return s


# ---------------------------------------------------------------- etapas 1 a 3
class Fase:
    def __init__(self, numero):
        self.numero = numero
        self.inicio = (70, (TOPO_HUD + ALTURA) // 2)
        self.x, self.y = self.inicio
        self.vel = {1: 3.2, 2: 3.6, 3: 4.0}[numero]
        self.vel_marcador = 2.3 if numero == 2 else 2.6  # velocidade máxima de quem persegue
        self.item = (LARGURA - 70, random.randint(TOPO_HUD + 60, ALTURA - 60))
        self.item_vy = random.choice([-1, 1]) * VEL_ITEM[numero]
        self.guarda = [X_GUARDA, random.randint(TOPO_HUD + 60, ALTURA - 60),
                       random.choice([-1, 1]) * VEL_GUARDA[numero]]  # [x, y, vy]
        self.invencivel = 0
        self.aviso = 0
        self.vidas = VIDAS
        self.destaque = 0  # quadros em que o coração recém-perdido pisca
        self.lado_bola = 1
        self.dir_y_bola = 0
        self.passo_bola = 0.0
        self.rot_bola = 0.0
        self.sombra_bola = pygame.Surface((16, 6), pygame.SRCALPHA)
        pygame.draw.ellipse(self.sombra_bola, (0, 0, 0, 75), (0, 0, 16, 6))
        self.lama = []
        self.rivais = []  # [x, y, vx, vy, persegue]
        if numero == 1:
            self.fundo = fundo_barro()
            self.visual_rival = VISUAL_RIVAL_BARRO
            for _ in range(5):
                self.lama.append(pygame.Rect(random.randint(160, 600), random.randint(TOPO_HUD + 30, ALTURA - 90),
                                             random.randint(70, 120), random.randint(40, 70)))
            qtd, vmin, vmax = 3, 1.5, 2.5
        elif numero == 2:
            self.fundo = fundo_bairro()
            self.visual_rival = VISUAL_RIVAL_BAIRRO
            for xmin, xmax in ((180, 330), (450, 600)):  # uma poça em cada metade
                self.lama.append(pygame.Rect(random.randint(xmin, xmax), random.randint(TOPO_HUD + 30, ALTURA - 90),
                                             random.randint(45, 65), random.randint(28, 40)))
            qtd, vmin, vmax = 4, 1.8, 2.8
        else:
            self.fundo = fundo_gramado()
            self.visual_rival = VISUAL_ZAGUEIRO
            qtd, vmin, vmax = 5, 2.2, 3.2
        for i in range(qtd):
            ang = random.uniform(0, 2 * math.pi)
            v = random.uniform(vmin, vmax)
            x = 220 + i * (400 / max(1, qtd - 1))
            y = random.randint(TOPO_HUD + 50, ALTURA - 50)
            persegue = (numero == 2 and i == 2) or (numero == 3 and i % 2 == 0)
            self.rivais.append([x, y, math.cos(ang) * v, math.sin(ang) * v, persegue])

    def rect(self):
        return pygame.Rect(int(self.x) - 12, int(self.y) - 31, 24, 63)

    def rect_guarda(self):
        gx, gy, _ = self.guarda
        return pygame.Rect(gx - LARGURA_GUARDA // 2, int(gy) - ALTURA_GUARDA // 2, LARGURA_GUARDA, ALTURA_GUARDA)

    def mover_item_e_guarda(self):
        """Os dois sobem e descem, invertendo nas bordas da área abaixo do HUD."""
        ix, iy = self.item
        iy += self.item_vy
        if not TOPO_HUD + 18 <= iy <= ALTURA - 18:
            self.item_vy *= -1
            iy = limitar(iy, TOPO_HUD + 18, ALTURA - 18)
        self.item = (ix, iy)

        g = self.guarda
        g[1] += g[2]
        topo, base = TOPO_HUD + ALTURA_GUARDA // 2, ALTURA - ALTURA_GUARDA // 2
        if not topo <= g[1] <= base:
            g[2] *= -1
            g[1] = limitar(g[1], topo, base)

    def atualizar(self, teclas):
        """Retorna True quando o jogador pega o consumível."""
        dx = (teclas[pygame.K_RIGHT] or teclas[pygame.K_d]) - (teclas[pygame.K_LEFT] or teclas[pygame.K_a])
        dy = (teclas[pygame.K_DOWN] or teclas[pygame.K_s]) - (teclas[pygame.K_UP] or teclas[pygame.K_w])
        vel = self.vel
        pes = pygame.Rect(int(self.x) - 10, int(self.y) + 20, 20, 12)
        if any(pes.colliderect(l) for l in self.lama):
            vel *= 0.45
        if dx and dy:
            vel /= math.sqrt(2)
        self.x = limitar(self.x + dx * vel, 15, LARGURA - 15)
        self.y = limitar(self.y + dy * vel, TOPO_HUD + 35, ALTURA - 35)
        if self.numero >= 2:
            if dx:
                self.lado_bola = dx
            if dx or dy:
                self.dir_y_bola = dy
                self.passo_bola += 0.26
                self.rot_bola += 0.22 * (dx if dx else self.lado_bola)
            else:
                self.dir_y_bola = 0
                self.passo_bola = 0.0

        for r in self.rivais:
            if r[4]:  # zagueiro que marca o jogador
                ddx, ddy = self.x - r[0], self.y - r[1]
                d = math.hypot(ddx, ddy) or 1
                r[2] += ddx / d * 0.04
                r[3] += ddy / d * 0.04
                sp = math.hypot(r[2], r[3])
                if sp > self.vel_marcador:
                    r[2] *= self.vel_marcador / sp
                    r[3] *= self.vel_marcador / sp
            r[0] += r[2]
            r[1] += r[3]
            if not 180 <= r[0] <= LARGURA - 140:
                r[2] *= -1
                r[0] = limitar(r[0], 180, LARGURA - 140)
            if not TOPO_HUD + 35 <= r[1] <= ALTURA - 35:
                r[3] *= -1
                r[1] = limitar(r[1], TOPO_HUD + 35, ALTURA - 35)

        self.mover_item_e_guarda()

        if self.aviso > 0:
            self.aviso -= 1
        if self.destaque > 0:
            self.destaque -= 1
        if self.invencivel > 0:
            self.invencivel -= 1
        else:
            adversarios = [pygame.Rect(int(r[0]) - 10, int(r[1]) - 28, 20, 58) for r in self.rivais]
            adversarios.append(self.rect_guarda())
            if self.rect().collidelist(adversarios) >= 0:
                self.x, self.y = self.inicio
                self.lado_bola = 1
                self.dir_y_bola = 0
                self.passo_bola = 0.0
                self.invencivel = 90  # também impede que o mesmo contato tire outra vida
                self.aviso = 90
                self.vidas -= 1
                self.destaque = 60

        ix, iy = self.item
        return self.rect().colliderect(pygame.Rect(ix - 18, iy - 18, 36, 36))

    def bola_pos(self):
        toque = abs(math.sin(self.passo_bola))
        bx = limitar(self.x + self.lado_bola * (13 + toque * 5), 10, LARGURA - 10)
        by_chao = self.y + 27 + self.dir_y_bola * 4
        by = by_chao - toque * 2.5
        return bx, by, by_chao

    def desenhar_bola_no_pe(self, tela):
        bx, by, by_chao = self.bola_pos()
        tela.blit(self.sombra_bola, (round(bx - 8), round(by_chao + 3)))
        desenhar_bola(tela, bx, by, 7, angulo=self.rot_bola)

    def desenhar(self, tela, t):
        tela.blit(self.fundo, (0, 0))
        for l in self.lama:
            pygame.draw.ellipse(tela, (95, 60, 30), l)
            pygame.draw.ellipse(tela, (80, 50, 25), l.inflate(-24, -16))

        ix, iy = self.item
        desenhar_brilho(tela, ix, iy, t)
        if self.numero == 1:
            desenhar_chuteira(tela, ix, iy)
        elif self.numero == 2:
            desenhar_energetico(tela, ix, iy)
        else:
            desenhar_camisa(tela, ix, iy)

        pessoas = [(r[1], r[0], self.visual_rival, 1.0, False) for r in self.rivais]
        pessoas.append((self.guarda[1], self.guarda[0], self.visual_rival, ESCALA_GUARDA, False))
        if self.invencivel == 0 or (self.invencivel // 6) % 2 == 0:
            pessoas.append((self.y, self.x, VISUAL_JOGADOR[self.numero], 1.0, True))
        com_bola = self.numero >= 2
        for y, x, v, s, eh_jogador in sorted(pessoas, key=lambda p: p[0]):
            if eh_jogador and com_bola and self.dir_y_bola < 0:
                self.desenhar_bola_no_pe(tela)
            desenhar_pessoa(tela, x, y, v, s)
            if eh_jogador and com_bola and self.dir_y_bola >= 0:
                self.desenhar_bola_no_pe(tela)

        pygame.draw.rect(tela, (0, 0, 0), (0, 0, LARGURA, TOPO_HUD))
        if self.numero == 1:
            esq, dir_ = "ETAPA 1/4 - Campo de barro", "Pegue a CHUTEIRA"
        elif self.numero == 2:
            esq, dir_ = "ETAPA 2/4 - Time de bairro", "Pegue o ENERGÉTICO"
        else:
            esq, dir_ = "ETAPA 3/4 - Clube profissional", "Pegue a CAMISA AMARELA"
        img = fonte(30).render(esq, True, TEXTO)
        tela.blit(img, (14, 14))
        img = fonte(30).render(dir_, True, AMARELO)
        tela.blit(img, (LARGURA - img.get_width() - 14, 14))
        self.desenhar_vidas(tela)
        if self.aviso:
            texto(tela, "Desarmado! Volte ao início.", 44, (255, 90, 90), (LARGURA // 2, ALTURA // 2))
            restam = "Resta 1 vida" if self.vidas == 1 else f"Restam {self.vidas} vidas"
            texto(tela, restam, 36, TEXTO, (LARGURA // 2, ALTURA // 2 + 40))

    def desenhar_vidas(self, tela):
        """Corações no meio da barra do HUD, entre os dois textos."""
        passo = 28
        x0 = LARGURA // 2 - passo * (VIDAS - 1) / 2
        for i in range(VIDAS):
            x = x0 + i * passo
            if i < self.vidas:
                desenhar_coracao(tela, x, TOPO_HUD // 2, 22, VERMELHO)
            elif i == self.vidas and self.destaque:  # o que acabou de ser perdido pulsa e pisca
                tam = 22 * (1 + 0.35 * abs(math.sin(self.destaque * math.pi / 15)))
                cor = BRANCO if (self.destaque // 5) % 2 else VERMELHO
                desenhar_coracao(tela, x, TOPO_HUD // 2, tam, cor)
            else:
                desenhar_coracao(tela, x, TOPO_HUD // 2, 22, VERMELHO, cheio=False)


# ---------------------------------------------------------------- etapa 4: Copa do Mundo nos pênaltis
# A disputa vem de pênaltis_pygame.py, de um colega: a mesma lógica, as mesmas imagens e os mesmos números.
# O original rodava a 200 quadros por segundo e andava um passo por quadro. Aqui a lógica anda em passos
# fixos de 1/200 s (10 passos a cada 3 quadros de 60 FPS), então a velocidade real e as colisões são as
# mesmas. A cena é desenhada em 960x540, como no original, e reduzida para 800x450 entre duas faixas de texto.
PASTA_PENALTI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "penalti")
PASSOS_POR_SEGUNDO = 200
TAMANHO_COBRANCA = (960, 540)
AREA_COBRANCA = pygame.Rect(0, 75, 800, 450)  # onde a cena reduzida fica na janela
MARCA_PENALTI = (480, 452)
AREA_GOL = pygame.Rect(300, 112, 360, 143)  # para valer, a bola tem de ficar inteira aqui dentro
BARRA_FORCA = pygame.Rect(560, 300, 22, 130)
ANGULO_MAX = 45
VEL_SETA = 0.3  # graus por passo
VEL_FORCA = 0.5  # pontos de força por passo
ESPERA_RESULTADO = 500  # passos (2,5 s) com o resultado na tela
COBRANCAS = 3  # por fase
FASES_COPA = (("quartas", "QUARTAS DE FINAL", 2), ("semifinal", "SEMIFINAL", 3), ("final", "FINAL", 3))  # imagem, nome e gols para passar
CORES_RESULTADO = {"GOL!": (250, 215, 40), "DEFENDEU!": (240, 240, 240), "FORA!": (220, 60, 50)}
QUADROS_BATEDOR = ("0_parado", "1_corrida_a", "2_corrida_b", "3_preparo", "4_contato", "5_finalizacao",
                   "6_comemorando", "7_lamento_a", "8_lamento_b", "9_lamento_c")
QUADROS_GOLEIRO = ("0_parado", "1_agachado", "dir_2_impulso", "dir_3_mergulho_alto", "dir_4_mergulho_baixo",
                   "dir_5_caido", "esq_2_impulso", "esq_3_mergulho_alto", "esq_4_mergulho_baixo", "esq_5_caido")


def carregar_imagens_copa():
    """Carrega as imagens da disputa uma vez só, com a janela já aberta."""
    def abrir(nome, alfa=True):
        img = pygame.image.load(os.path.join(PASTA_PENALTI, nome + ".png"))
        return img.convert_alpha() if alfa else img.convert()

    goleiro = [abrir("goleiro_" + nome) for nome in QUADROS_GOLEIRO]
    k = 110 / goleiro[0].get_height()  # o goleiro parado fica com 110 px de altura
    seta = abrir("seta")
    seta_dupla = pygame.Surface((seta.get_width(), seta.get_height() * 2), pygame.SRCALPHA)
    seta_dupla.blit(seta, (0, 0))  # com a metade de baixo vazia, a seta gira em torno da própria base
    return {
        "estadios": {nome: abrir("estadio_" + nome, alfa=False) for nome, _, _ in FASES_COPA},
        "gol": abrir("gol"),
        "bola": pygame.transform.scale(abrir("bola"), (31, 31)),  # 60% dos 52 px, arredondado como no original
        "seta": seta_dupla,
        "placar": {nome: abrir("placar_" + nome) for nome in ("vazio", "gol", "erro")},
        "goleiro": [pygame.transform.scale(img, (round(img.get_width() * k), round(img.get_height() * k)))
                    for img in goleiro],
        "batedor": [pygame.transform.scale(abrir("chute_" + nome), (128, 168)) for nome in QUADROS_BATEDOR],
    }


class GoleiroCopa:
    """Fica parado até o chute; então agacha e pula para um lado sorteado, alto ou baixo, ou fica no meio."""

    SEQUENCIAS = {"direita_alto": (1, 2, 3, 5), "direita_baixo": (1, 2, 4, 5),
                  "esquerda_alto": (1, 6, 7, 9), "esquerda_baixo": (1, 6, 8, 9),
                  "meio": (1, 0, 0, 0)}  # agacha e se levanta no mesmo lugar
    PES = (480, 258)

    def __init__(self, quadros):
        self.quadros = quadros
        self.image = quadros[0]
        self.rect = self.image.get_rect(midbottom=self.PES)
        self.reiniciar()

    def reiniciar(self):
        self.pulo = None
        self.pulando = False
        self.atual = 0
        self.x = self.PES[0]
        self.vel_x = 0

    def pular(self, pulo):
        self.pulo = pulo
        self.pulando = True
        self.vel_x = {"direita": 1.2, "esquerda": -1.2, "meio": 0}[pulo.split("_")[0]]

    def atualizar(self):
        if self.pulando:
            sequencia = self.SEQUENCIAS[self.pulo]
            self.atual += 0.018
            if self.atual >= len(sequencia):
                self.atual = len(sequencia) - 1
                self.pulando = False
            if 1 <= self.atual < len(sequencia) - 1:  # só se desloca no impulso e no mergulho
                self.x += self.vel_x
            quadro = sequencia[int(self.atual)]
        elif self.pulo is None:
            quadro = 0
        else:
            quadro = self.SEQUENCIAS[self.pulo][-1]  # caído, ou de pé no meio
        self.image = self.quadros[quadro]
        self.rect = self.image.get_rect(midbottom=(round(self.x), self.PES[1]))


class BatedorCopa:
    """Nosso camisa 10, de costas: corre até a bola, chuta e, com o resultado, comemora ou lamenta."""

    INICIO = (200, 300)

    def __init__(self, quadros):
        self.quadros = quadros
        self.rect = quadros[0].get_rect(topleft=self.INICIO)  # é este retângulo que toca a bola
        self.reiniciar()

    def reiniciar(self):
        self.correndo = False
        self.atual = 0
        self.x, self.y = self.INICIO
        self.rect.topleft = self.INICIO
        self.image = self.quadros[0]
        self.reacao = None  # "gol" ou "erro", quando sai o resultado
        self.passos_reacao = 0

    def chutar(self):
        self.correndo = True
        self.x, self.y = self.INICIO

    def atualizar(self):
        if self.correndo:  # quadros 0 a 5: corrida, preparo, contato e finalização
            self.atual += 0.018
            self.x += 0.65
            self.y -= 0.07
            self.rect.topleft = (round(self.x), round(self.y))
            if self.atual >= 6:
                self.atual = 0
                self.correndo = False
            self.image = self.quadros[int(self.atual)]
        elif self.reacao:  # quadros 6 a 9, que o original carregava mas não mostrava
            self.passos_reacao += 1
            self.image = self.quadros[6 if self.reacao == "gol" else 7 + min(2, self.passos_reacao // 50)]

    def desenhar(self, tela):
        pulo = 0
        if self.reacao == "gol" and not self.correndo:
            pulo = abs(math.sin(self.passos_reacao / PASSOS_POR_SEGUNDO * math.pi * 3)) * 10
        tela.blit(self.image, self.rect.move(0, -round(pulo)))


class CopaPenaltis:
    """Etapa 4: quartas, semifinal e final, com 3 cobranças em cada fase (ou 4 com reserva).

    Espaço trava a mira e depois a força. Quando o batedor encosta na bola, ela sai na direção da seta e
    sobe mais quanto mais forte o chute; o goleiro pula para um lado sorteado ou fica no meio. Para passar de fase são
    precisos 2 gols nas quartas e 3 na semifinal e na final."""

    def __init__(self, imagens):
        self.imagens = imagens
        self.cena = pygame.Surface(TAMANHO_COBRANCA)
        self.reduzida = pygame.Surface(AREA_COBRANCA.size)
        self.centro_bola = imagens["bola"].get_rect(midbottom=MARCA_PENALTI).center
        self.goleiro = GoleiroCopa(imagens["goleiro"])
        self.batedor = BatedorCopa(imagens["batedor"])
        self.eventos = []  # sons a tocar: "chute", "gol" ou "lamento", um por acontecimento
        self.iniciar_fase(0)

    @property
    def nome_fase(self):
        return FASES_COPA[self.fase][1]

    @property
    def gols_para_passar(self):
        return FASES_COPA[self.fase][2]

    @property
    def final(self):
        return self.fase == len(FASES_COPA) - 1

    def eh_vez_reserva(self):
        return self.efeitos["reserva"] and self.cobrancas == 0

    def iniciar_fase(self, fase, efeitos=None):
        self.fase = fase
        self.efeitos = efeitos or {
            "reserva": False,
            "vel_seta_mult": 1.0,
            "vel_forca_mult": 1.0,
            "leitura_goleiro": 0.0,
            "alertas": [],
        }
        # Na semi/final são precisos 3 gols: se começar no banco, o reserva bate 1 extra para manter vencível
        self.total_cobrancas = COBRANCAS + (1 if self.efeitos["reserva"] and FASES_COPA[fase][2] == COBRANCAS else 0)
        self.placar = ["vazio"] * self.total_cobrancas
        self.cobrancas = 0
        self.gols = 0
        self.quadros = self.passos = 0
        self.nova_cobranca()

    def nova_cobranca(self):
        self.bola = self.imagens["bola"].get_rect(midbottom=MARCA_PENALTI)
        self.desloc_x = self.desloc_y = 0
        self.chutando = self.chegou = self.agarrou = False
        self.etapa = "mirando"  # mirando -> forca -> chutando
        self.angulo = 0  # positivo aponta para a esquerda
        self.seta_sobe, self.seta_desce = True, False
        self.forca = 0
        self.vel_forca = VEL_FORCA * self.efeitos["vel_forca_mult"]
        self.alvo_altura = 0
        self.resultado = ""
        self.fim_espera = None
        self.ia_passos = 0
        if self.eh_vez_reserva():
            # Reserva entra nervoso e isola por cima do travessão ou para fora da trave
            if random.random() < 0.5:
                self.ia_alvo_angulo = random.choice([-10, 10])
                self.ia_alvo_forca = 93
            else:
                self.ia_alvo_angulo = random.choice([-37, 37])
                self.ia_alvo_forca = 58
        self.goleiro.reiniciar()
        self.batedor.reiniciar()

    def espaco(self):
        if self.eh_vez_reserva():
            return
        if self.etapa == "mirando":
            self.etapa = "forca"
        elif self.etapa == "forca":
            self.etapa = "chutando"
            self.batedor.chutar()

    def sortear_pulo(self):
        chances = self.efeitos["leitura_goleiro"]
        if chances > 0 and random.random() < chances:
            if self.angulo > 10:
                return random.choice(["esquerda_alto", "esquerda_baixo"])
            if self.angulo < -10:
                return random.choice(["direita_alto", "direita_baixo"])
            return "meio"
        return random.choice(list(GoleiroCopa.SEQUENCIAS))

    def atualizar(self):
        """Avança um quadro. Devolve "classificado" ou "eliminado" quando a série termina."""
        self.quadros += 1
        while self.passos < self.quadros * PASSOS_POR_SEGUNDO // FPS:
            self.passos += 1
            fim = self.passo()
            if fim:
                return fim
        return None

    def passo(self):
        """Um passo de 1/200 s, na mesma ordem do laço do original."""
        if self.chutando:
            self.mover_bola()
        if self.eh_vez_reserva() and self.etapa in ("mirando", "forca"):
            self.ia_passos += 1
            if self.etapa == "mirando" and self.ia_passos > 110 and abs(self.angulo - self.ia_alvo_angulo) < 1.8:
                self.etapa = "forca"
            elif self.etapa == "forca" and self.forca >= self.ia_alvo_forca:
                self.etapa = "chutando"
                self.batedor.chutar()
        if self.etapa == "mirando":
            self.girar_seta()
        elif self.etapa == "forca":
            self.mover_forca()
        if not (self.chutando or self.chegou or self.agarrou) and self.batedor.rect.colliderect(self.bola):
            self.alvo_altura = 238 - self.forca * 1.32  # quanto mais forte, mais alto
            self.chutando = True
            self.goleiro.pular(self.sortear_pulo())
            self.eventos.append("chute")
        if self.chegou:
            self.chegou = False
            self.decidir()
        fim = None
        if self.fim_espera is not None and self.passos >= self.fim_espera:
            self.fim_espera = None
            self.resultado = ""
            if self.cobrancas == self.total_cobrancas:
                fim = "classificado" if self.gols >= self.gols_para_passar else "eliminado"
            else:
                self.nova_cobranca()
        self.batedor.atualizar()
        self.goleiro.atualizar()
        return fim

    def girar_seta(self):
        vel = VEL_SETA * self.efeitos["vel_seta_mult"]
        if self.seta_sobe:
            self.angulo += vel
            if self.angulo >= ANGULO_MAX:
                self.seta_sobe, self.seta_desce = False, True
        if self.seta_desce:
            self.angulo -= vel
            if self.angulo <= -ANGULO_MAX:
                self.seta_sobe, self.seta_desce = True, False

    def mover_forca(self):
        self.forca += self.vel_forca
        if self.forca >= 100:
            self.forca = 100
            self.vel_forca = -abs(self.vel_forca)
        if self.forca <= 0:
            self.forca = 0
            self.vel_forca = abs(self.vel_forca)

    def mover_bola(self):
        vel_y = 1 + self.forca / 45
        vel_x = math.tan(math.radians(self.angulo)) * vel_y
        self.desloc_x -= vel_x
        self.desloc_y -= vel_y
        if self.bola.centery <= self.alvo_altura:  # como no original, a bola ainda anda este passo
            self.chutando = False
            self.chegou = True
        x0, y0 = self.centro_bola
        self.bola = self.imagens["bola"].get_rect(center=(x0 + self.desloc_x, y0 + self.desloc_y))

    def decidir(self):
        # só contam os pixels visíveis: o retângulo da imagem do goleiro é quase todo transparente
        goleiro = pygame.mask.from_surface(self.goleiro.image)
        bola = pygame.mask.from_surface(self.imagens["bola"])
        if goleiro.overlap(bola, (self.bola.x - self.goleiro.rect.x, self.bola.y - self.goleiro.rect.y)):
            self.agarrou = True
        if AREA_GOL.contains(self.bola):
            self.resultado = "DEFENDEU!" if self.agarrou else "GOL!"
        else:
            self.resultado = "FORA!"
        gol = self.resultado == "GOL!"
        self.placar[self.cobrancas] = "gol" if gol else "erro"
        self.gols += gol
        self.cobrancas += 1
        self.fim_espera = self.passos + ESPERA_RESULTADO
        self.eventos.append("gol" if gol else "lamento")
        self.batedor.reacao = "gol" if gol else "erro"

    # ---- desenho
    def desenhar(self, tela):
        img, cena = self.imagens, self.cena
        cena.blit(img["estadios"][FASES_COPA[self.fase][0]], (0, 0))
        cena.blit(img["gol"], (0, 0))
        cena.blit(img["bola"], self.bola)
        base_placar = 808 if self.total_cobrancas == 3 else 754
        for i, estado in enumerate(self.placar):
            cena.blit(img["placar"][estado], (base_placar + i * 54, 18))
        if self.etapa != "chutando":
            girada = pygame.transform.rotate(img["seta"], self.angulo)
            cena.blit(girada, girada.get_rect(center=self.bola.center))
        if self.etapa == "forca":
            self.desenhar_barra(cena)
        self.batedor.desenhar(cena)
        if self.eh_vez_reserva() or (self.efeitos["reserva"] and self.cobrancas == 1 and self.resultado):
            texto(cena, "RESERVA", 28, (255, 130, 80), (self.batedor.rect.centerx, self.batedor.rect.top - 14))
        cena.blit(self.goleiro.image, self.goleiro.rect)
        if self.resultado:
            self.desenhar_resultado(cena)
        pygame.transform.smoothscale(cena, AREA_COBRANCA.size, self.reduzida)
        tela.blit(self.reduzida, AREA_COBRANCA)
        self.desenhar_faixas(tela)

    def desenhar_barra(self, tela):
        pygame.draw.rect(tela, (15, 15, 15), BARRA_FORCA.inflate(8, 8), border_radius=6)
        pygame.draw.rect(tela, (50, 40, 35), BARRA_FORCA, border_radius=4)
        altura = int(BARRA_FORCA.height * self.forca / 100)
        cheia = pygame.Rect(BARRA_FORCA.x, BARRA_FORCA.bottom - altura, BARRA_FORCA.width, altura)
        cor = (30, 150, 70) if self.forca < 50 else ((250, 215, 40) if self.forca < 80 else (220, 50, 40))
        pygame.draw.rect(tela, cor, cheia, border_radius=4)
        y_limite = BARRA_FORCA.bottom - int(BARRA_FORCA.height * 0.8)  # dali para cima, a força é alta
        pygame.draw.line(tela, (255, 255, 255), (BARRA_FORCA.x - 4, y_limite), (BARRA_FORCA.right + 4, y_limite), 2)

    def desenhar_resultado(self, tela):
        f = fonte(110)
        img = f.render(self.resultado, True, CORES_RESULTADO[self.resultado])
        contorno = f.render(self.resultado, True, (15, 15, 15))
        # abaixo dos pés do batedor (no original ficava em y = 330, atrás dele e cobrindo a comemoração)
        r = img.get_rect(center=(TAMANHO_COBRANCA[0] // 2, 492))
        for dx in (-4, 0, 4):
            for dy in (-4, 0, 4):
                tela.blit(contorno, r.move(dx, dy))
        tela.blit(img, r)

    def desenhar_faixas(self, tela):
        """Nome da fase em cima; instruções embaixo."""
        for y in (0, AREA_COBRANCA.bottom):
            pygame.draw.rect(tela, (10, 14, 26), (0, y, LARGURA, AREA_COBRANCA.top))
        pygame.draw.line(tela, DOURADO, (0, AREA_COBRANCA.top - 2), (LARGURA, AREA_COBRANCA.top - 2), 2)
        pygame.draw.line(tela, DOURADO, (0, AREA_COBRANCA.bottom), (LARGURA, AREA_COBRANCA.bottom), 2)

        texto(tela, f"ETAPA 4/4 - COPA DO MUNDO: {self.nome_fase}", 38, AMARELO, (LARGURA // 2, 25))
        n = self.cobrancas + (0 if self.resultado else 1)
        gols = "1 gol" if self.gols == 1 else f"{self.gols} gols"
        info = f"Cobrança {min(n, self.total_cobrancas)} de {self.total_cobrancas}   |   Feitos: {gols}   |   Para passar: "
        info += f"{self.gols_para_passar} gols em {self.total_cobrancas}"
        texto(tela, info, 27, TEXTO, (LARGURA // 2, 57))

        if self.eh_vez_reserva():
            linha = "NO BANCO: O reserva está batendo a 1ª cobrança!"
        elif self.etapa == "mirando":
            linha = "DIREÇÃO: aperte ESPAÇO para travar a seta"
        elif self.etapa == "forca":
            linha = "FORÇA: aperte ESPAÇO para chutar"
        elif self.resultado and self.cobrancas < self.total_cobrancas:
            linha = "Você saiu do banco! Prepare-se para bater..." if (
                self.efeitos["reserva"] and self.cobrancas == 1
            ) else "Prepare a próxima cobrança..."
        elif self.resultado:
            linha = "Fim das cobranças desta fase"
        else:
            linha = ""
        if linha:
            cor_linha = (255, 160, 90) if self.eh_vez_reserva() else TEXTO
            texto(tela, linha, 32, cor_linha, (LARGURA // 2, AREA_COBRANCA.bottom + 26))
        if self.efeitos["alertas"] and self.etapa != "forca":
            dica = "Coletiva: " + "  |  ".join(self.efeitos["alertas"][:2])
            cor_dica = (255, 175, 110)
        elif self.etapa == "forca":
            dica = "Acima da linha branca da barra, a bola vai por cima do gol"
            cor_dica = (175, 182, 200)
        else:
            dica = "M liga e desliga o som   |   ESC fecha o jogo"
            cor_dica = (175, 182, 200)
        texto(tela, dica, 22, cor_dica, (LARGURA // 2, AREA_COBRANCA.bottom + 56), sombra=False)


# ---------------------------------------------------------------- coletiva de imprensa (Reigns)
LIMITE_BAIXO_PILAR = 25
LIMITE_ALTO_PILAR = 80
PERGUNTAS_POR_COLETIVA = 2

PILARES_ENTREVISTA = (
    {
        "chave": "tecnico",
        "nome": "Técnico",
        "cor": (75, 175, 255),
        "alerta_baixo": "Banco: reserva bate a 1ª",
        "alerta_alto": "Pressão tática: força +25%",
        "derrota_zero": ("BARRADO PELO TÉCNICO", "Você perdeu a moral com o treinador e foi cortado!"),
        "derrota_cem": ("PRESSÃO DO PROTEGIDO", "Virou o 'queridinho' do técnico, travou de medo e caiu!"),
    },
    {
        "chave": "torcida",
        "nome": "Torcida",
        "cor": (255, 205, 50),
        "alerta_baixo": "Vaias: mira +30% vel.",
        "alerta_alto": "Euforia: mira +20% vel.",
        "derrota_zero": ("REVOLTA DA TORCIDA", "A arquibancada perdeu a paciência e você foi afastado!"),
        "derrota_cem": ("IDOLATRIA SUFOCANTE", "A cobrança de milhões na arquibancada travou sua perna!"),
    },
    {
        "chave": "elenco",
        "nome": "Elenco",
        "cor": (75, 215, 120),
        "alerta_baixo": "Vestiário rachado: força +30%",
        "alerta_alto": "Peso nas costas: mira +20%",
        "derrota_zero": ("ISOLADO DO ELENCO", "Sem clima no vestiário, a comissão tirou você da Copa!"),
        "derrota_cem": ("SOZINHO NO MUNDO", "Achou que carregava o time inteiro e sucumbiu à pressão!"),
    },
    {
        "chave": "midia",
        "nome": "Mídia",
        "cor": (215, 125, 255),
        "alerta_baixo": "Crise: goleiro te estuda",
        "alerta_alto": "Hype: goleiro lê seu canto",
        "derrota_zero": ("ESCÂNDALO NA IMPRENSA", "A crise nos jornais custou sua vaga na Seleção!"),
        "derrota_cem": ("FAMA SUBIU À CABEÇA", "Mais flashes que treino: perdeu o foco e foi cortado!"),
    },
)

REPORTERES = (
    ("TV Aberta", {"camisa": (35, 55, 110), "calcao": (25, 35, 65), "meia": PRETO, "pe": PRETO}, (225, 55, 55)),
    ("Rádio da Várzea", {"camisa": (155, 70, 30), "calcao": (55, 45, 35), "meia": PRETO, "pe": PRETO}, (245, 195, 45)),
    ("Jornal Tático", {"camisa": (60, 65, 80), "calcao": (35, 38, 48), "meia": PRETO, "pe": PRETO}, (70, 180, 240)),
    ("Canal de Cortes", {"camisa": (120, 40, 160), "calcao": (30, 30, 45), "meia": PRETO, "pe": PRETO}, (100, 225, 130)),
)

# (tags, id_reporter, pergunta, ((opcao, efeitos, reacao), ...))
PERGUNTAS_ENTREVISTA = (
    (
        ("geral", "quartas"),
        0,
        "Você já prometeu gol de cavadinha na próxima fase. Não acha soberba demais?",
        (
            ("Quem cresceu no barro não treme. O goleiro que escolha o canto!", {"torcida": 16, "midia": 14, "tecnico": -18, "elenco": -12},
             "A torcida vibra na rede, mas o técnico fecha a cara no fundo da sala."),
            ("Respeito o adversário; bato como o professor mandar.", {"tecnico": 15, "elenco": 14, "torcida": -12, "midia": -14},
             "O treinador assente satisfeito, embora a imprensa boceje."),
            ("Se entrar vira poesia; se perder a gente culpa a grama.", {"midia": 14, "torcida": 8, "tecnico": -10, "elenco": 6},
             "Risos na bancada! Virou corte viral, mas o técnico anotou no bloquinho."),
        ),
    ),
    (
        ("geral", "raspando"),
        2,
        "A classificação veio no sufoco. Faltou treino de pênalti ou sobrou nervosismo?",
        (
            ("Faltou nada! Eu escolhi dar emoção pro público.", {"torcida": 14, "midia": 10, "tecnico": -16, "elenco": -12},
             "Os torcedores gostam da marra, mas os zagueiros não curtem a brincadeira."),
            ("O grupo todo sentiu o jogo. Precisamos ajustar juntos.", {"elenco": 16, "tecnico": 12, "midia": -12, "torcida": -10},
             "Vestiário fechado com você, mas os críticos acham falta de confiança."),
            ("No treino eu acerto todas, hoje a bola que estava quadrada.", {"midia": 12, "elenco": 6, "tecnico": -12, "torcida": -8},
             "Manchete garantida amanhã cedo, e o treinador suspira fundo."),
        ),
    ),
    (
        ("geral", "folgado"),
        3,
        "Com esse aproveitamento perfeito, você já se considera o dono da camisa 10?",
        (
            ("Dono não, proprietário! Ninguém tira essa bola de mim.", {"torcida": 16, "midia": 15, "elenco": -18, "tecnico": -14},
             "Chuva de flashes! Só que o resto do elenco torce o nariz no corredor."),
            ("Camisa 10 é só um número; o mérito é de todo o time.", {"elenco": 16, "tecnico": 14, "torcida": -12, "midia": -12},
             "Discurso de capitão! Os colegas aplaudem, mas não rendeu manchete."),
            ("Enquanto o Pix do patrocínio cair, eu sigo batendo todas.", {"midia": 16, "torcida": -10, "tecnico": -15, "elenco": -8},
             "Os memes explodiram, e a comissão técnica não achou a menor graça."),
        ),
    ),
    (
        ("geral", "quartas"),
        1,
        "A Rádio da Várzea quer saber: você esqueceu o campinho de barro depois da fama?",
        (
            ("Jamais! É de lá que vem minha marra e meu chute forte.", {"torcida": 16, "elenco": 10, "midia": -10, "tecnico": -8},
             "A galera da várzea vai à loucura, mas a mídia acha papo repetido."),
            ("Agora sou atleta de elite, o foco é 100% tático.", {"tecnico": 16, "midia": 10, "torcida": -16, "elenco": -8},
             "O professor gostou do profissionalismo, mas a torcida achou você esnobe."),
            ("Saudade só do churrasco pós-jogo; aqui a dieta é triste!", {"midia": 14, "elenco": 12, "tecnico": -14, "torcida": 6},
             "O vestiário caiu na gargalhada, já o preparador físico ficou furioso."),
        ),
    ),
    (
        ("geral", "semi"),
        0,
        "O goleiro rival disse que já decorou o seu canto favorito. Vai mudar?",
        (
            ("Ele pode saber o canto e mesmo assim não vai alcançar.", {"torcida": 15, "midia": 14, "tecnico": -14, "elenco": -10},
             "Frase de efeito para a TV! O técnico preferia menos exposição."),
            ("Estudamos o goleiro com a comissão e vamos seguir o plano.", {"tecnico": 16, "elenco": 10, "midia": -14, "torcida": -10},
             "Resposta cirúrgica para o técnico, mas o rival não sentiu pressão."),
            ("Vou olhar pra esquerda, chutar pra direita e piscar pra câmera.", {"midia": 16, "torcida": 10, "tecnico": -16, "elenco": -8},
             "Auditório riu alto, mas o treinador balança a cabeça preocupado."),
        ),
    ),
    (
        ("geral", "semi"),
        2,
        "Dizem que você discutiu com um companheiro no treino de pênaltis. É verdade?",
        (
            ("Quem bate mal tem que ouvir mesmo; aqui é Copa do Mundo!", {"midia": 14, "tecnico": -12, "elenco": -18, "torcida": 8},
             "Clima esquentou no vestiário! A imprensa adorou a polêmica."),
            ("Coisa normal de treino, nosso grupo está mais unido do que nunca.", {"elenco": 16, "tecnico": 12, "midia": -14, "torcida": -6},
             "Paz no vestiário e alívio do técnico, mesmo com os repórteres frustrados."),
            ("A gente só apostava quem pagava o açaí depois do treino.", {"elenco": 12, "torcida": 10, "midia": 8, "tecnico": -12},
             "Desarmou a crise com humor, embora o técnico ache tudo muito solto."),
        ),
    ),
    (
        ("geral", "final"),
        0,
        "Falta um passo para a taça! Você garante o título para o país hoje?",
        (
            ("Pode gravar meu nome na taça, ninguém para a gente agora!", {"torcida": 18, "midia": 16, "tecnico": -18, "elenco": -14},
             "O estádio inteiro entra em transe, e a comissão sua frio com o salto alto!"),
            ("Vamos dar a vida em cada cobrança, passo a passo com o grupo.", {"tecnico": 15, "elenco": 15, "torcida": -12, "midia": -12},
             "Maturidade elogiada no vestiário, mas parte da torcida queria mais fogo."),
            ("Se eu garantir e perder, vou ter que estudar pro ENEM de novo!", {"torcida": 12, "midia": 14, "tecnico": -14, "elenco": 6},
             "Referência sincera arrancou risadas, mas o técnico pediu seriedade."),
        ),
    ),
    (
        ("geral", "final"),
        3,
        "Seu vídeo dançando no vestiário viralizou antes da decisão. Faltou foco?",
        (
            ("Alegria é nossa arma! Quem entra travado perde nos pênaltis.", {"torcida": 14, "elenco": 14, "tecnico": -16, "midia": -10},
             "O elenco fecha com você na resenha, mas o treinador ferve de raiva."),
            ("Peço desculpas, já apaguei e estou 100% concentrado no jogo.", {"tecnico": 16, "midia": 10, "torcida": -14, "elenco": -10},
             "Técnico e jornalistas aprovam, mas o grupo achou que você arregou."),
            ("Foi só aquecimento pro passinho da comemoração do título!", {"midia": 16, "torcida": 12, "tecnico": -14, "elenco": -8},
             "Mais milhões de visualizações, e o técnico anotando seu nome no banco."),
        ),
    ),
    (
        ("geral",),
        1,
        "O técnico anda cobrando mais disciplina tática. Você concorda com ele?",
        (
            ("Tática é boa, mas na marca da cal quem decide é o craque.", {"torcida": 14, "midia": 10, "tecnico": -18, "elenco": -8},
             "Recado direto que o treinador não vai engolir fácil."),
            ("O professor manda, a gente obedece. É assim que se ganha Copa.", {"tecnico": 18, "elenco": 8, "torcida": -14, "midia": -12},
             "O técnico sorriu de orelha a orelha, mas a torcida achou sem sangue."),
            ("Concordo com metade: eu obedeço no campo e improviso no chute.", {"elenco": 10, "midia": 12, "tecnico": -10, "torcida": 8},
             "Equilíbrio malandro que agradou a mídia e dividiu a comissão."),
        ),
    ),
    (
        ("geral",),
        2,
        "A imprensa internacional disse que você só sabe bater forte no meio. O que responde?",
        (
            ("Manda eles avisarem pro goleiro tentar segurar então!", {"torcida": 16, "midia": -14, "tecnico": -10, "elenco": 10},
             "A torcida vibra com a resposta atravessada; os gringos ficaram mordidos."),
            ("Eles têm razão em estudar, por isso vario os cantos nos treinos.", {"midia": 15, "tecnico": 12, "torcida": -12, "elenco": -8},
             "Os analistas aplaudem sua leitura, mas a arquibancada queria resposta firme."),
            ("Chuto forte mesmo, lá na várzea não tinha rede pra segurar bola!", {"torcida": 12, "midia": 12, "tecnico": -12, "elenco": -6},
             "Frase folclórica virou capa de jornal pelo mundo todo."),
        ),
    ),
    (
        ("geral", "quartas"),
        3,
        "Tem torcedor tatuando seu rosto antes mesmo da próxima fase. Qual a sensação?",
        (
            ("Se já tatuou antes do título, é porque sabe quem é o melhor!", {"torcida": 16, "midia": 14, "tecnico": -16, "elenco": -14},
             "Ego lá no alto! A torcida ama, mas o vestiário começa a torcer o nariz."),
            ("É lindo demais, mas ainda não ganhamos nada. Pé no chão.", {"tecnico": 14, "elenco": 14, "torcida": -12, "midia": -10},
             "Postura exemplar para o grupo, embora esfrie um pouco o oba-oba."),
            ("Espero que o tatuador tenha desenhado minha chuteira vermelha certa!", {"midia": 15, "torcida": 10, "tecnico": -10, "elenco": -6},
             "Descontração virou tendência nas redes, com leve incômodo do técnico."),
        ),
    ),
    (
        ("geral", "semi"),
        1,
        "Se a disputa ficar apertada, você prefere bater o primeiro ou o último pênalti?",
        (
            ("O último, óbvio! A foto da taça tem que ser comigo decidindo.", {"torcida": 14, "midia": 14, "tecnico": -14, "elenco": -16},
             "Ambição pura que empolga a TV, mas soou egoísta para os colegas."),
            ("Bato o que o técnico escolher para ajudar a equipe.", {"tecnico": 16, "elenco": 14, "midia": -14, "torcida": -10},
             "Resposta de manual: grupo feliz, manchete zero."),
            ("Qualquer um, desde que o goleiro pule pro lado errado.", {"midia": 10, "torcida": 10, "tecnico": -10, "elenco": 6},
             "Leveza que manteve o astral bom, sem agradar muito o professor."),
        ),
    ),
    (
        ("geral", "raspando"),
        0,
        "Os comentaristas acharam que o time sentiu a pressão. Como está sua cabeça?",
        (
            ("Pressão é boleto vencido; pênalti em Copa é diversão!", {"torcida": 16, "midia": 14, "tecnico": -14, "elenco": -10},
             "O país inteiro adotou a frase, mas o técnico pediu mais concentração."),
            ("Temos feito trabalho mental com o grupo todo para manter a calma.", {"tecnico": 14, "elenco": 14, "midia": -12, "torcida": -10},
             "Transmite segurança ao elenco e ao treinador, sem brilho midiático."),
            ("Confesso que o coração bateu forte, mas ninguém aqui desiste.", {"torcida": 10, "elenco": 12, "midia": 8, "tecnico": -12},
             "Sinceridade comoveu parte do público, mas gerou dúvida na comissão."),
        ),
    ),
    (
        ("geral", "folgado"),
        2,
        "Com tantos gols seguidos, surgiu proposta da Europa. Você já está negociando?",
        (
            ("Meu empresário já está no telefone; depois da taça eu parto!", {"midia": 16, "torcida": -16, "tecnico": -16, "elenco": -12},
             "Bomba na imprensa! Mas torcida e técnico odiaram ver sua cabeça fora da Copa."),
            ("Não quero saber de contrato agora, minha vida é essa Seleção!", {"torcida": 15, "tecnico": 14, "elenco": 12, "midia": -16},
             "A arquibancada aplaude de pé e o técnico sorri; a mídia ficou sem furo."),
            ("Só aceito se deixarem eu levar meu time inteiro do bairro junto.", {"elenco": 16, "torcida": 12, "midia": 10, "tecnico": -14},
             "Os companheiros adoraram a lealdade, já o técnico quer menos conversa."),
        ),
    ),
    (
        ("geral", "final"),
        1,
        "Última coletiva antes do grande dia! Qual mensagem deixa para os garotos do barro?",
        (
            ("Olhem pra mim: com talento e confiança ninguém segura você!", {"torcida": 14, "midia": 12, "tecnico": -14, "elenco": -12},
             "Inspirador e marrento ao mesmo tempo — dividiu opiniões na sala."),
            ("Treinem duro, respeitem o técnico e acreditem nos amigos!", {"tecnico": 16, "elenco": 16, "torcida": -10, "midia": -14},
             "Comissão e elenco emocionados; a imprensa achou discurso morno."),
            ("Guardem a chuteira velha porque o sonho não tem preço!", {"torcida": 16, "elenco": 10, "midia": 10, "tecnico": -12},
             "A torcida se emocionou em peso, e o clima ficou elétrico para a final."),
        ),
    ),
    (
        ("geral",),
        3,
        "Um influenciador desafiou você a acertar o ângulo sem olhar para a bola. Aceita?",
        (
            ("Aceito ao vivo! Aqui tem habilidade de sobra pra dar show.", {"midia": 18, "torcida": 12, "tecnico": -18, "elenco": -12},
             "Engajamento recorde! O técnico quase arrancou os cabelos na hora."),
            ("Desafio eu aceito dentro de campo, valendo vaga contra o rival.", {"tecnico": 15, "elenco": 12, "torcida": 6, "midia": -16},
             "Postura séria elogiada pelo técnico; os canais de corte reclamaram."),
            ("Só se ele pagar o energético de todo o elenco depois!", {"elenco": 16, "midia": 12, "tecnico": -12, "torcida": -8},
             "O elenco vibrou com a moral, mas o treinador não curtiu a distração."),
        ),
    ),
    (
        ("geral", "raspando"),
        2,
        "Se houvesse outro pênalti decisivo agora, o que você faria diferente?",
        (
            ("Nada! Eu bateria exatamente igual, confio no meu taco.", {"torcida": 12, "midia": 10, "tecnico": -16, "elenco": -10},
             "Teimosia admirada por uns, vista como arrogância pelo treinador."),
            ("Ajustaria a corrida e ouviria as dicas do nosso treinador de goleiros.", {"tecnico": 16, "elenco": 10, "midia": -12, "torcida": -12},
             "O professor gostou de ver humildade para corrigir os detalhes."),
            ("Respiraria mais fundo e olharia menos para a barra de força.", {"elenco": 14, "torcida": 8, "midia": -10, "tecnico": -8},
             "Papo transparente que aproximou o grupo, mesmo sem render manchete."),
        ),
    ),
    (
        ("geral", "quartas"),
        0,
        "O técnico adversário disse que você é o elo fraco emocional do time. E aí?",
        (
            ("Anota meu nome porque hoje eu faço gol e mando beijo pro banco dele!", {"torcida": 18, "midia": 16, "tecnico": -16, "elenco": -10},
             "Clima de guerra! A torcida inflamou, mas o técnico teme cartão ou descontrole."),
            ("Deixo ele falar; nossa resposta vai ser dentro das quatro linhas.", {"tecnico": 16, "elenco": 14, "torcida": -12, "midia": -14},
             "Elegância aprovada pela comissão, embora o público quisesse troco."),
            ("Elo fraco é a defesa dele que vai ter que me segurar!", {"torcida": 12, "elenco": 12, "midia": 10, "tecnico": -12},
             "Devolveu na medida certa para o vestiário, deixando o técnico alerta."),
        ),
    ),
)


def quebrar_texto(msg, f, max_largura):
    """Divide um texto em linhas que caibam dentro de max_largura pixels."""
    linhas = []
    atual = ""
    for palavra in msg.split():
        tentativa = f"{atual} {palavra}".strip()
        if f.size(tentativa)[0] <= max_largura:
            atual = tentativa
        else:
            if atual:
                linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


class EntrevistaCopa:
    """Coletiva de imprensa estilo Reigns entre as fases do mata-mata da Copa."""

    def __init__(self):
        self.valores = {p["chave"]: 50 for p in PILARES_ENTREVISTA}
        self.valores_visuais = dict(self.valores)
        self.usadas = set()
        self.resetar_estado_tela()

    def resetar_estado_tela(self):
        self.perguntas = []
        self.indice = 0
        self.selecionada = 0
        self.etapa = "pergunta"  # pergunta -> reacao -> resumo
        self.reacao_atual = ""
        self.deltas_atuais = {}
        self.eliminado = False
        self.motivo_derrota = None
        self.concluida = False
        self.fase_origem = 0
        self.rects_opcoes = []

    def sortear_perguntas(self, fase_atual, gols, total_cobrancas):
        tag_fase = {0: "semi", 1: "final"}.get(fase_atual, "geral")
        tag_placar = "folgado" if gols >= total_cobrancas else "raspando"
        disponiveis = [i for i in range(len(PERGUNTAS_ENTREVISTA)) if i not in self.usadas]
        if len(disponiveis) < PERGUNTAS_POR_COLETIVA:
            self.usadas.clear()
            disponiveis = list(range(len(PERGUNTAS_ENTREVISTA)))

        def pontuar(i):
            tags = PERGUNTAS_ENTREVISTA[i][0]
            peso = 0
            if tag_fase in tags:
                peso += 3
            if tag_placar in tags:
                peso += 2
            return peso + random.random() * 2.5

        escolhidas = sorted(disponiveis, key=pontuar, reverse=True)[:PERGUNTAS_POR_COLETIVA]
        self.usadas.update(escolhidas)
        return [PERGUNTAS_ENTREVISTA[i] for i in escolhidas]

    def iniciar_coletiva(self, copa):
        self.resetar_estado_tela()
        self.fase_origem = copa.fase
        self.perguntas = self.sortear_perguntas(copa.fase, copa.gols, copa.total_cobrancas)

    def pergunta_atual(self):
        return self.perguntas[self.indice]

    def mover_selecao(self, delta):
        if self.etapa == "pergunta":
            self.selecionada = (self.selecionada + delta) % 3

    def escolher_indice(self, idx):
        if self.etapa == "pergunta" and 0 <= idx < 3:
            self.selecionada = idx
            self.confirmar()

    def confirmar(self):
        if self.etapa == "pergunta":
            _, _, _, opcoes = self.pergunta_atual()
            _, efeitos, reacao = opcoes[self.selecionada]
            self.deltas_atuais = dict(efeitos)
            self.reacao_atual = reacao
            for p in PILARES_ENTREVISTA:
                chave = p["chave"]
                novo = limitar(self.valores[chave] + efeitos.get(chave, 0), 0, 100)
                self.valores[chave] = novo
                if novo <= 0 and not self.eliminado:
                    self.eliminado = True
                    self.motivo_derrota = p["derrota_zero"]
                elif novo >= 100 and not self.eliminado:
                    self.eliminado = True
                    self.motivo_derrota = p["derrota_cem"]
            self.etapa = "reacao"
        elif self.etapa == "reacao":
            if self.eliminado:
                self.concluida = True
                return
            self.indice += 1
            if self.indice < len(self.perguntas):
                self.selecionada = 0
                self.etapa = "pergunta"
            else:
                self.etapa = "resumo"
        elif self.etapa == "resumo":
            self.concluida = True

    def clicar(self, pos):
        if self.etapa == "pergunta":
            for i, rect in enumerate(self.rects_opcoes):
                if rect.collidepoint(pos):
                    self.escolher_indice(i)
                    return
        else:
            self.confirmar()

    def atualizar_hover(self, pos):
        if self.etapa == "pergunta":
            for i, rect in enumerate(self.rects_opcoes):
                if rect.collidepoint(pos):
                    self.selecionada = i
                    return

    def efeitos_ativos(self):
        v = self.valores
        reserva = v["tecnico"] <= LIMITE_BAIXO_PILAR
        vel_seta_mult = 1.0
        vel_forca_mult = 1.0
        leitura_goleiro = 0.0
        alertas = []

        if v["tecnico"] <= LIMITE_BAIXO_PILAR:
            alertas.append(PILARES_ENTREVISTA[0]["alerta_baixo"])
        elif v["tecnico"] >= LIMITE_ALTO_PILAR:
            vel_forca_mult *= 1.25
            alertas.append(PILARES_ENTREVISTA[0]["alerta_alto"])

        if v["torcida"] <= LIMITE_BAIXO_PILAR:
            vel_seta_mult *= 1.30
            alertas.append(PILARES_ENTREVISTA[1]["alerta_baixo"])
        elif v["torcida"] >= LIMITE_ALTO_PILAR:
            vel_seta_mult *= 1.20
            alertas.append(PILARES_ENTREVISTA[1]["alerta_alto"])

        if v["elenco"] <= LIMITE_BAIXO_PILAR:
            vel_forca_mult *= 1.30
            alertas.append(PILARES_ENTREVISTA[2]["alerta_baixo"])
        elif v["elenco"] >= LIMITE_ALTO_PILAR:
            vel_seta_mult *= 1.20
            alertas.append(PILARES_ENTREVISTA[2]["alerta_alto"])

        if v["midia"] <= LIMITE_BAIXO_PILAR:
            leitura_goleiro = max(leitura_goleiro, 0.35)
            alertas.append(PILARES_ENTREVISTA[3]["alerta_baixo"])
        elif v["midia"] >= LIMITE_ALTO_PILAR:
            leitura_goleiro = max(leitura_goleiro, 0.25)
            alertas.append(PILARES_ENTREVISTA[3]["alerta_alto"])

        return {
            "reserva": reserva,
            "vel_seta_mult": vel_seta_mult,
            "vel_forca_mult": vel_forca_mult,
            "leitura_goleiro": leitura_goleiro,
            "alertas": alertas,
        }

    def atualizar(self):
        for chave, alvo in self.valores.items():
            self.valores_visuais[chave] = lerp(self.valores_visuais[chave], alvo, 0.16)

    def desenhar_pilares(self, tela, impactos_preview):
        pygame.draw.rect(tela, (12, 16, 28), (0, 0, LARGURA, 108))
        pygame.draw.line(tela, DOURADO, (0, 108), (LARGURA, 108), 2)
        proxima = FASES_COPA[self.fase_origem + 1][1]
        titulo = f"COLETIVA PRÉ-{proxima}"
        texto(tela, titulo, 30, AMARELO, (LARGURA // 2, 18))
        sub = "Equilibre os 4 pilares (0 ou 100 elimina!)   |   " + (
            f"Pergunta {min(self.indice + 1, len(self.perguntas))} de {len(self.perguntas)}"
            if self.etapa != "resumo" else "Resumo pré-jogo"
        )
        texto(tela, sub, 20, (185, 192, 210), (LARGURA // 2, 41), sombra=False)

        largura_col = LARGURA // 4
        for i, p in enumerate(PILARES_ENTREVISTA):
            chave = p["chave"]
            cx = i * largura_col + largura_col // 2
            val = self.valores_visuais[chave]
            real = self.valores[chave]
            em_risco = real <= LIMITE_BAIXO_PILAR or real >= LIMITE_ALTO_PILAR

            nome_cor = (255, 115, 95) if em_risco else TEXTO
            img_nome = fonte(22).render(p["nome"], True, nome_cor)
            tela.blit(img_nome, img_nome.get_rect(midleft=(cx - 72, 66)))
            img_val = fonte(22).render(f"{round(val)}", True, nome_cor)
            tela.blit(img_val, img_val.get_rect(midright=(cx + 72, 66)))

            # Barra com marcações das zonas seguras (25..80) e perigo nas extremidades
            barra = pygame.Rect(cx - 72, 79, 144, 14)
            pygame.draw.rect(tela, (32, 36, 52), barra, border_radius=4)
            pygame.draw.rect(tela, (90, 32, 35), (barra.x, barra.y, int(barra.width * 0.25), barra.height), border_radius=4)
            pygame.draw.rect(tela, (90, 32, 35), (barra.x + int(barra.width * 0.80), barra.y,
                                                  barra.width - int(barra.width * 0.80), barra.height), border_radius=4)
            preenchido = max(2, int(barra.width * val / 100))
            cor_barra = (235, 75, 65) if em_risco else p["cor"]
            pygame.draw.rect(tela, cor_barra, (barra.x, barra.y, preenchido, barra.height), border_radius=4)
            pygame.draw.rect(tela, (220, 225, 240), barra, 1, border_radius=4)

            if self.etapa == "pergunta" and chave in impactos_preview:
                mag = abs(impactos_preview[chave])
                raio = 5 if mag >= 14 else 3
                pygame.draw.circle(tela, AMARELO, (cx, 100), raio)
            elif self.etapa == "reacao" and chave in self.deltas_atuais:
                d = self.deltas_atuais[chave]
                cor_d = (95, 230, 125) if d > 0 else (255, 105, 95)
                texto(tela, f"{d:+d}", 20, cor_d, (cx, 100), sombra=False)

    def desenhar_cena_imprensa(self, tela, id_reporter, pergunta, humor_jogador, t):
        # Fundo da sala de imprensa com painel de patrocinadores
        pygame.draw.rect(tela, (26, 34, 58), (0, 110, LARGURA, 185))
        for x in range(25, LARGURA, 130):
            for y in (126, 166, 206):
                pygame.draw.rect(tela, (34, 45, 76), (x, y, 105, 24), border_radius=4)
                img = fonte(16).render("COPA DO MUNDO", True, (62, 78, 120))
                tela.blit(img, img.get_rect(center=(x + 52, y + 12)))

        # Mesa de coletiva e jogador sentado à direita
        desenhar_pessoa(tela, 665, 218, VISUAL_JOGADOR[4], 1.55, humor=humor_jogador)
        pygame.draw.rect(tela, (46, 54, 82), (530, 240, 255, 55), border_radius=6)
        pygame.draw.rect(tela, (85, 100, 145), (530, 240, 255, 8), border_radius=4)
        for mx, cor_mic in ((620, (225, 55, 55)), (655, (245, 195, 45)), (690, (70, 180, 240))):
            pygame.draw.line(tela, (190, 195, 210), (mx, 240), (mx + 4, 224), 3)
            pygame.draw.circle(tela, cor_mic, (mx + 4, 222), 5)

        # Repórter à esquerda com microfone e crachá
        nome_rep, visual_rep, cor_mic = REPORTERES[id_reporter]
        desenhar_pessoa(tela, 85, 232, visual_rep, 1.55)
        pygame.draw.line(tela, (210, 210, 220), (105, 232), (128, 212), 3)
        pygame.draw.circle(tela, cor_mic, (129, 210), 6)
        pygame.draw.rect(tela, cor_mic, (20, 270, 132, 20), border_radius=5)
        texto(tela, nome_rep, 18, BRANCO, (86, 280), sombra=False)

        # Balão de fala da pergunta ou reação
        balao = pygame.Rect(148, 122, 415, 110)
        pygame.draw.rect(tela, (245, 247, 252), balao, border_radius=10)
        pygame.draw.rect(tela, (30, 35, 55), balao, 2, border_radius=10)
        pygame.draw.polygon(tela, (245, 247, 252), [(148, 178), (132, 190), (148, 196)])
        f = fonte(24)
        linhas = quebrar_texto(pergunta, f, balao.width - 26)
        y0 = balao.centery - (len(linhas) * 24) // 2 + 12
        for k, linha in enumerate(linhas[:4]):
            img = f.render(linha, True, (22, 26, 42))
            tela.blit(img, img.get_rect(midleft=(balao.left + 14, y0 + k * 24)))

    def desenhar(self, tela, t):
        tela.fill((16, 20, 34))
        if self.etapa in ("pergunta", "reacao"):
            _, id_rep, texto_pergunta, opcoes = self.pergunta_atual()
        else:
            _, id_rep, texto_pergunta, opcoes = self.perguntas[-1]
        impactos_preview = opcoes[self.selecionada][1] if self.etapa == "pergunta" else {}
        self.desenhar_pilares(tela, impactos_preview)

        if self.etapa == "pergunta":
            self.desenhar_cena_imprensa(tela, id_rep, texto_pergunta, None, t)
            self.rects_opcoes = []
            f_op = fonte(24)
            for i, (fala, _, _) in enumerate(opcoes):
                rect = pygame.Rect(40, 312 + i * 78, LARGURA - 80, 68)
                self.rects_opcoes.append(rect)
                ativo = (i == self.selecionada)
                fundo_c = (44, 62, 108) if ativo else (24, 30, 50)
                borda_c = AMARELO if ativo else (65, 76, 110)
                pygame.draw.rect(tela, fundo_c, rect, border_radius=10)
                pygame.draw.rect(tela, borda_c, rect, 3 if ativo else 1, border_radius=10)
                badge = pygame.Rect(rect.left + 12, rect.centery - 15, 30, 30)
                pygame.draw.rect(tela, AMARELO if ativo else (55, 65, 95), badge, border_radius=6)
                texto(tela, str(i + 1), 24, PRETO if ativo else TEXTO, badge.center, sombra=False)
                linhas = quebrar_texto(fala, f_op, rect.width - 70)
                y0 = rect.centery - (len(linhas) * 23) // 2 + 11
                for k, linha in enumerate(linhas[:2]):
                    img = f_op.render(linha, True, BRANCO if ativo else (210, 215, 230))
                    tela.blit(img, img.get_rect(midleft=(rect.left + 54, y0 + k * 23)))
            texto(tela, "Setas / 1-3 ou clique para escolher   |   ESPAÇO confirma", 22,
                  (175, 182, 205), (LARGURA // 2, 574), sombra=False)

        elif self.etapa == "reacao":
            humor = "triste" if self.eliminado else "feliz"
            self.desenhar_cena_imprensa(tela, id_rep, self.reacao_atual, humor, t)
            painel = pygame.Rect(70, 325, LARGURA - 140, 175)
            pygame.draw.rect(tela, (24, 30, 50), painel, border_radius=12)
            pygame.draw.rect(tela, (255, 95, 85) if self.eliminado else DOURADO, painel, 2, border_radius=12)
            titulo = "CRISE GRAVE! VOCÊ FOI CORTADO!" if self.eliminado else "REPERCUSSÃO NA COLETIVA"
            texto(tela, titulo, 32, (255, 105, 95) if self.eliminado else AMARELO, (LARGURA // 2, 362))
            linhas = quebrar_texto(self.motivo_derrota[1] if self.eliminado else self.reacao_atual, fonte(26), painel.width - 50)
            for k, linha in enumerate(linhas[:3]):
                texto(tela, linha, 26, TEXTO, (LARGURA // 2, 412 + k * 30), sombra=False)
            if int(t * 2) % 2 == 0:
                texto(tela, "Pressione ESPAÇO para continuar", 32, AMARELO, (LARGURA // 2, 550))

        else:  # resumo pré-jogo
            efeitos = self.efeitos_ativos()
            self.desenhar_cena_imprensa(tela, id_rep, "Coletiva encerrada! Hora de ir para a marca da cal.", None, t)
            painel = pygame.Rect(60, 312, LARGURA - 120, 205)
            pygame.draw.rect(tela, (24, 30, 50), painel, border_radius=12)
            pygame.draw.rect(tela, DOURADO, painel, 2, border_radius=12)
            proxima = FASES_COPA[self.fase_origem + 1][1]
            texto(tela, f"CONDIÇÕES PARA AS {proxima}" if "QUARTAS" in proxima else f"CONDIÇÕES PARA A {proxima}",
                  30, AMARELO, (LARGURA // 2, 344))
            if not efeitos["alertas"]:
                texto(tela, "Clima equilibrado! Você entra titular e sem penalidades.", 28,
                      (95, 230, 125), (LARGURA // 2, 420), sombra=False)
            else:
                for k, alerta in enumerate(efeitos["alertas"][:4]):
                    texto(tela, f"! {alerta}", 26, (255, 155, 100), (LARGURA // 2, 386 + k * 31), sombra=False)
            if int(t * 2) % 2 == 0:
                texto(tela, "Pressione ESPAÇO para entrar em campo", 34, AMARELO, (LARGURA // 2, 556))


# ---------------------------------------------------------------- telas
def desenhar_menu(tela, fundo, t):
    tela.blit(fundo, (0, 0))
    escurecer(tela, 150)
    texto(tela, "DA VÁRZEA À COPA", 84, AMARELO, (LARGURA // 2, 90))
    texto(tela, "Do campo de barro até a final da Copa do Mundo", 30, TEXTO, (LARGURA // 2, 145))
    nomes = ["1. Base", "2. Bairro", "3. Profissional", "4. Seleção"]
    for i, x in enumerate((130, 310, 490, 670)):
        desenhar_pessoa(tela, x, 300 + math.sin(t * 3 + i) * 4, VISUAL_JOGADOR[i + 1], 2, humor="feliz")
        texto(tela, nomes[i], 30, TEXTO, (x, 390))
    for x in (220, 400, 580):
        desenhar_flecha(tela, x, 300)
    texto(tela, "Pegue a CHUTEIRA, o ENERGÉTICO e a CAMISA AMARELA e vença a Copa nos pênaltis!", 26, TEXTO,
          (LARGURA // 2, 445))
    texto(tela, "Mover: setas ou WASD  |  Desvie dos adversários (e da lama!)", 26, TEXTO, (LARGURA // 2, 480))
    if int(t * 2) % 2 == 0:
        texto(tela, "Pressione ESPAÇO para começar", 40, AMARELO, (LARGURA // 2, 545))


def desenhar_transicao(tela, numero, t):
    escurecer(tela, 185)
    if numero == 1:
        titulo = "VOCÊ CONSEGUIU A CHUTEIRA!"
        linhas = ["Seu talento chamou a atenção do time do bairro.",
                  "Etapa 2: no campinho, pegue o ENERGÉTICO!",
                  "Cuidado: um rival vai te marcar de perto."]
    elif numero == 2:
        titulo = "ENERGÉTICO CONQUISTADO!"
        linhas = ["Com todo o gás, você foi para um clube profissional.",
                  "Etapa 3: no gramado, pegue a CAMISA AMARELA!",
                  "Cuidado: alguns zagueiros vão te marcar de perto."]
    else:
        titulo = "CAMISA AMARELA CONQUISTADA!"
        linhas = ["Você foi convocado para a Seleção!",
                  "Etapa 4: a COPA DO MUNDO, decidida nos pênaltis.",
                  "Quartas, semi e final: 3 cobranças em cada."]
    texto(tela, titulo, 56, AMARELO, (LARGURA // 2, 85))
    desenhar_pessoa(tela, 220, 250, VISUAL_JOGADOR[numero], 2.2)
    desenhar_brilho(tela, 400, 245, t, 40)
    if numero == 1:
        desenhar_chuteira(tela, 400, 250, 1.8)
    elif numero == 2:
        desenhar_energetico(tela, 400, 245, 1.8)
    else:
        desenhar_camisa(tela, 400, 245, 1.6)
    desenhar_pessoa(tela, 580, 250, VISUAL_JOGADOR[numero + 1], 2.2, humor="feliz")
    desenhar_flecha(tela, 310, 250)
    desenhar_flecha(tela, 490, 250)
    for i, l in enumerate(linhas):
        texto(tela, l, 30, TEXTO, (LARGURA // 2, 385 + i * 36))
    if int(t * 2) % 2 == 0:
        texto(tela, "Pressione ESPAÇO para continuar", 36, AMARELO, (LARGURA // 2, 545))


def desenhar_transicao_copa(tela, copa, t):
    """Entre as fases do mata-mata: o placar da fase vencida, o caminho até a final e o que vem a seguir."""
    escurecer(tela, 222)  # mais escuro que nas outras transições: a cena da cobrança tem muito detalhe
    proxima = copa.fase + 1
    _, nome, gols = FASES_COPA[proxima]
    titulo = "VOCÊ ESTÁ NA FINAL!" if proxima == len(FASES_COPA) - 1 else "CLASSIFICADO PARA A SEMIFINAL!"
    texto(tela, titulo, 56, AMARELO, (LARGURA // 2, 85))
    feitos = "1 gol" if copa.gols == 1 else f"{copa.gols} gols"
    texto(tela, f"{copa.nome_fase.capitalize()}: {feitos} em {copa.total_cobrancas} cobranças", 30, TEXTO,
          (LARGURA // 2, 138))
    for i, estado in enumerate(copa.placar):
        img = copa.imagens["placar"][estado]
        tela.blit(img, img.get_rect(center=(LARGURA // 2 + (i - (len(copa.placar) - 1) / 2) * 54, 182)))

    # caminho até a taça: fases vencidas em dourado, a próxima piscando, as outras apagadas
    xs = (190, 400, 610)
    y = 290
    for i, x in enumerate(xs[:-1]):
        desenhar_flecha(tela, (x + xs[i + 1]) // 2, y, DOURADO if i < proxima else (90, 95, 110))
    for i, (x, (_, nome_fase, _)) in enumerate(zip(xs, FASES_COPA)):
        if i == proxima:
            desenhar_brilho(tela, x, y, t, 46)
        cor = DOURADO if i < proxima else (BRANCO if i == proxima else (70, 75, 90))
        pygame.draw.circle(tela, (20, 24, 40), (x, y), 34)
        pygame.draw.circle(tela, cor, (x, y), 34, 4)
        if i < proxima:
            img = copa.imagens["placar"]["gol"]
            tela.blit(img, img.get_rect(center=(x, y)))
        elif i == len(FASES_COPA) - 1:
            desenhar_taca(tela, x, y + 22, 0.33)
        else:
            texto(tela, str(i + 1), 40, cor, (x, y + 1), sombra=False)
        rotulo = nome_fase.replace(" DE FINAL", "")
        texto(tela, rotulo, 28, cor if i <= proxima else (120, 125, 140), (x, y + 56))

    linhas = [f"Próxima fase: {nome}",
              f"{COBRANCAS} cobranças: " + (f"faça pelo menos {gols} gols para passar." if gols < COBRANCAS
                                            else f"faça os {COBRANCAS} gols para passar.")]
    if proxima == len(FASES_COPA) - 1:
        linhas.append("Vencendo, você é campeão do mundo!")
    for i, linha in enumerate(linhas):
        texto(tela, linha, 30, TEXTO, (LARGURA // 2, 405 + i * 36))
    if int(t * 2) % 2 == 0:
        texto(tela, "Pressione ESPAÇO para continuar", 36, AMARELO, (LARGURA // 2, 545))


def desenhar_vice(tela, fundo):
    tela.blit(fundo, (0, 0))
    pygame.draw.rect(tela, (40, 110, 55), (0, 520, LARGURA, ALTURA - 520))
    blocos = [(pygame.Rect(325, 350, 150, 170), DOURADO, "1"),
              (pygame.Rect(175, 400, 150, 120), PRATA, "2"),
              (pygame.Rect(475, 430, 150, 90), BRONZE, "3")]
    for rect, cor, num in blocos:
        pygame.draw.rect(tela, cor, rect)
        pygame.draw.rect(tela, PRETO, rect, 3)
        texto(tela, num, 64, BRANCO, rect.center)

    # 1º lugar (adversário) com a taça
    desenhar_pessoa(tela, 400, 286, VISUAL_ADV_FINAL, 2, bracos_cima=True, humor="feliz")
    desenhar_taca(tela, 400, 212, 0.6)
    # 3º lugar
    desenhar_pessoa(tela, 550, 366, VISUAL_TERCEIRO, 2)
    # nosso jogador em 2º, com medalha de prata
    cx, cy = 250, 336
    desenhar_pessoa(tela, cx, cy, VISUAL_JOGADOR[4], 2, humor="triste")
    pygame.draw.line(tela, AZUL, (cx - 10, cy - 26), (cx, cy - 4), 3)
    pygame.draw.line(tela, AZUL, (cx + 10, cy - 26), (cx, cy - 4), 3)
    pygame.draw.circle(tela, PRATA, (cx, cy), 9)
    pygame.draw.circle(tela, (130, 135, 145), (cx, cy), 9, 2)

    texto(tela, "VICE-CAMPEÃO DO MUNDO", 72, PRATA, (LARGURA // 2, 50))
    texto(tela, "Foi por pouco... sair do barro e chegar à final já é história!", 28, TEXTO,
          (LARGURA // 2, 97))
    texto(tela, "R - tentar de novo    |    ESC - sair", 30, TEXTO, (LARGURA // 2, 565))


def desenhar_estudante(tela, hx, assento, t):
    """Nosso jogador, com a roupa da fase 1, sentado de lado e digitando. hx é o quadril; assento, o topo da cadeira."""
    v = VISUAL_JOGADOR[1]
    chao = 478

    def sombra(c):
        return lerp_cor(c, PRETO, 0.3)

    # pernas dobradas: coxa no assento, joelho, canela até o chão (a de trás mais escura)
    for dx, dy, pele, calcao in ((7, -4, sombra(PELE), sombra(v["calcao"])), (0, 0, PELE, v["calcao"])):
        pygame.draw.rect(tela, pele, (hx + dx, assento - 13 + dy, 50, 13), border_radius=5)
        pygame.draw.rect(tela, pele, (hx + 40 + dx, assento - 10 + dy, 12, chao - 4 - assento + 10 - dy),
                         border_radius=4)
        pygame.draw.ellipse(tela, pele, (hx + 36 + dx, chao - 10 + dy // 2, 26, 10))
        pygame.draw.rect(tela, calcao, (hx - 16 + dx, assento - 16 + dy, 44, 17), border_radius=4)

    # tronco curvado para a frente
    pygame.draw.polygon(tela, v["camisa"], [(hx - 16, assento - 12), (hx - 19, assento - 40), (hx - 12, assento - 68),
                                            (hx + 2, assento - 76), (hx + 20, assento - 72), (hx + 26, assento - 56),
                                            (hx + 22, assento - 12)])
    pygame.draw.line(tela, PELE, (hx + 12, assento - 72), (hx + 22, assento - 82), 10)  # pescoço

    # cabeça de perfil, olhando para a tela
    cx, cy = hx + 30, assento - 96
    pygame.draw.circle(tela, PELE, (cx, cy), 17)
    pygame.draw.polygon(tela, PELE, [(cx + 15, cy - 4), (cx + 22, cy + 4), (cx + 15, cy + 6)])  # nariz
    cabelo = [(cx + math.cos(math.radians(a)) * 18, cy + math.sin(math.radians(a)) * 18) for a in range(150, 350, 10)]
    pygame.draw.polygon(tela, CABELO, cabelo + [(cx + 8, cy - 9), (cx - 6, cy - 4), (cx - 10, cy + 8)])
    pygame.draw.circle(tela, sombra(PELE), (cx - 3, cy + 2), 4)  # orelha
    ex, ey = cx + 9, cy - 1
    if t % 3.2 < 0.14:  # piscada
        pygame.draw.line(tela, PRETO, (ex - 4, ey), (ex + 4, ey + 1), 2)
    else:  # olho meio fechado, de quem se conformou
        pygame.draw.ellipse(tela, BRANCO, (ex - 4, ey - 3, 9, 6))
        pygame.draw.circle(tela, PRETO, (ex + 2, ey), 2)
        pygame.draw.rect(tela, PELE, (ex - 5, ey - 5, 11, 4))
        pygame.draw.line(tela, PRETO, (ex - 4, ey - 1), (ex + 5, ey - 1), 2)
    pygame.draw.arc(tela, (160, 110, 80), (ex - 4, ey + 2, 9, 5), math.pi, 2 * math.pi, 1)  # olheira
    pygame.draw.line(tela, CABELO, (ex - 5, ey - 6), (ex + 5, ey - 9), 2)  # sobrancelha caída
    boca = (120, 55, 45)
    pygame.draw.line(tela, boca, (cx + 10, cy + 11), (cx + 14, cy + 11), 2)  # boca reta, caída no canto
    pygame.draw.line(tela, boca, (cx + 10, cy + 11), (cx + 8, cy + 13), 2)

    # braços até o teclado, digitando (as mãos se alternam)
    tecla = int(t * 8) % 2
    ombro = (hx + 6, assento - 66)
    for mao_x, desce, cor_pele, cor_camisa in ((hx + 96, tecla, sombra(PELE), sombra(v["camisa"])),
                                               (hx + 78, 1 - tecla, PELE, v["camisa"])):
        cotovelo = (hx + 26, assento - 30)
        mao = (mao_x, assento - 40 + desce * 3)
        pygame.draw.line(tela, cor_pele, ombro, cotovelo, 11)
        manga = (lerp(ombro[0], cotovelo[0], 0.5), lerp(ombro[1], cotovelo[1], 0.5))
        pygame.draw.line(tela, cor_camisa, ombro, manga, 15)
        pygame.draw.circle(tela, cor_camisa, ombro, 7)
        pygame.draw.line(tela, cor_pele, cotovelo, mao, 9)
        pygame.draw.circle(tela, cor_pele, cotovelo, 5)
        pygame.draw.circle(tela, cor_pele, mao, 6)


def desenhar_derrota(tela, fundo, t, mostrar_rodape=True, motivo=None):
    tela.blit(fundo, (0, 0))
    for i, (x, y) in enumerate(((80, 165), (122, 190), (95, 240), (160, 240), (195, 226), (75, 200))):  # estrelas
        br = 150 + int(100 * abs(math.sin(t * 2 + i * 1.7)))
        pygame.draw.circle(tela, (br, br, br - 30), (x, y), 2 if br > 220 else 1)

    # cadeira
    madeira = (110, 72, 42)
    sombra_madeira = lerp_cor(madeira, PRETO, 0.3)
    for x in (262, 326):
        pygame.draw.rect(tela, sombra_madeira, (x, 418, 7, 60))
    pygame.draw.rect(tela, madeira, (256, 316, 9, 100), border_radius=3)
    pygame.draw.rect(tela, madeira, (256, 412, 80, 8), border_radius=3)

    # mesa
    pygame.draw.rect(tela, sombra_madeira, (334, 400, 9, 78))
    gaveteiro = pygame.Rect(688, 400, 84, 78)
    pygame.draw.rect(tela, (115, 80, 50), gaveteiro)
    for y in (426, 452):
        pygame.draw.line(tela, (80, 55, 35), (gaveteiro.left, y), (gaveteiro.right, y), 2)
    for y in (413, 439, 465):
        pygame.draw.circle(tela, DOURADO, (gaveteiro.centerx, y), 3)
    pygame.draw.polygon(tela, (150, 108, 70), [(325, 388), (775, 388), (770, 378), (330, 378)])
    pygame.draw.rect(tela, (120, 85, 52), (325, 388, 450, 12))

    desenhar_estudante(tela, 300, 412, t)

    # teclado
    pygame.draw.polygon(tela, (45, 45, 52), [(352, 385), (440, 385), (436, 377), (358, 377)])
    for i in range(8):
        pygame.draw.rect(tela, (110, 110, 120), (362 + i * 9, 379, 6, 3))

    # computador ligado com um simulado
    pygame.draw.ellipse(tela, (28, 28, 34), (486, 378, 58, 8))
    pygame.draw.rect(tela, (28, 28, 34), (507, 364, 16, 16))
    pygame.draw.rect(tela, (28, 28, 34), (436, 258, 158, 110), border_radius=6)
    tela_pc = pygame.Rect(444, 266, 142, 94)
    pygame.draw.rect(tela, lerp_cor((185, 215, 255), (220, 238, 255), 0.5 + 0.5 * math.sin(t * 2)), tela_pc)
    pygame.draw.rect(tela, (40, 90, 190), (tela_pc.left, tela_pc.top, tela_pc.width, 19))
    img = fonte(21).render("SIMULADO ENEM", True, BRANCO)
    tela.blit(img, img.get_rect(center=(tela_pc.centerx, tela_pc.top + 10)))
    img = fonte(18).render("Questão 37", True, (30, 40, 70))
    tela.blit(img, (tela_pc.left + 8, tela_pc.top + 24))
    for i, w in enumerate((118, 96, 110)):
        pygame.draw.rect(tela, (120, 140, 180), (tela_pc.left + 8, tela_pc.top + 42 + i * 11, w, 5))
    digitado = min(110, int(t * 40) % 140)
    pygame.draw.rect(tela, (40, 60, 110), (tela_pc.left + 8, tela_pc.top + 78, digitado, 5))
    if int(t * 3) % 2:
        pygame.draw.rect(tela, (30, 40, 70), (tela_pc.left + 10 + digitado, tela_pc.top + 75, 3, 11))

    # caderno do ENEM em pé, apoiado na pilha de livros
    caderno = [(596, 384), (700, 384), (706, 296), (602, 296)]
    pygame.draw.polygon(tela, (30, 70, 160), caderno)
    pygame.draw.polygon(tela, PRETO, caderno, 2)
    for k in range(9):  # espiral
        y = 302 + k * 10
        x = 596 + (384 - y) / 88 * 6
        pygame.draw.ellipse(tela, PRATA, (x - 4, y - 2, 9, 5), 2)
    texto(tela, "ENEM", 44, AMARELO, (655, 330))
    texto(tela, "ESTUDOS", 20, BRANCO, (655, 360), sombra=False)

    # pilha de livros com uma caneca em cima
    livros = [((708, 366, 64, 18), (60, 130, 80), "MAT"), ((711, 350, 58, 16), (190, 60, 50), "FÍS"),
              ((706, 335, 66, 15), (200, 160, 40), "QUÍ"), ((712, 321, 56, 14), (70, 100, 190), "HIST")]
    for rect, cor, nome in livros:
        pygame.draw.rect(tela, cor, rect)
        pygame.draw.rect(tela, PRETO, rect, 1)
        img = fonte(14).render(nome, True, BRANCO)
        tela.blit(img, img.get_rect(center=pygame.Rect(rect).center))
    pygame.draw.circle(tela, (230, 230, 230), (750, 309), 6, 3)
    pygame.draw.rect(tela, (235, 235, 235), (728, 298, 20, 23), border_radius=3)
    pygame.draw.ellipse(tela, (90, 55, 30), (729, 296, 18, 5))
    for j in range(3):  # vapor do café
        fumaca = [(733 + j * 5 + math.sin(t * 3 + k * 0.8 + j) * 2.5, 292 - k * 4) for k in range(6)]
        pygame.draw.lines(tela, (190, 195, 210), False, fumaca, 2)

    # luz da tela iluminando o quarto
    brilho = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
    a = int(12 + 4 * math.sin(t * 2.3))
    for k in range(5):  # camadas sobrepostas para a luz se espalhar sem borda marcada
        pygame.draw.ellipse(brilho, (160, 200, 255, a), pygame.Rect(0, 0, 460 - k * 70, 320 - k * 50)
                            .move(515 - (460 - k * 70) // 2, 314 - (320 - k * 50) // 2))
    tela.blit(brilho, (0, 0))

    titulo, subtitulo = motivo or ("VOCÊ FALHOU EM SER JOGADOR", "Tente novamente")
    tam_titulo = 52 if motivo else 60
    tam_sub = 26 if motivo else 34
    texto(tela, titulo, tam_titulo, (255, 100, 90), (LARGURA // 2, 52))
    texto(tela, subtitulo, tam_sub, TEXTO, (LARGURA // 2, 102))
    if mostrar_rodape:
        texto(tela, "R - tentar de novo    |    ESC - sair", 30, TEXTO, (LARGURA // 2, 565))


# ---------------------------------------------------------------- tela de campeão
# Final da Copa à noite, com cara de transmissão de TV. O que fica parado é desenhado uma vez,
# ao abrir o jogo; a cada quadro só se desenha o que se move.
SUPER = 2  # jogador, taça e palco são desenhados com o dobro do tamanho e reduzidos, para suavizar as bordas
ESCALA_CRAQUE = 0.88
ESCALA_TACA = 1.15  # a taça em relação ao jogador
PES_CRAQUE = (400, 494)  # pés do jogador, no alto do pódio
CONTORNO = (34, 22, 20)
CONTORNO_OURO = (80, 44, 6)
LUZ = (-0.85, -0.53)  # direção de onde vem a luz principal: de cima, à esquerda
OURO = [(0.0, (104, 60, 8)), (0.16, (196, 134, 28)), (0.33, (255, 240, 170)), (0.46, (248, 200, 70)),
        (0.72, (206, 140, 28)), (0.9, (140, 84, 14)), (1.0, (96, 56, 8))]
PELE_CRAQUE = (PELE, (186, 128, 72), (242, 200, 142))  # base, sombra e luz
CAMISA_CRAQUE = (AMARELO, (222, 158, 0), (255, 238, 125))
CALCAO_CRAQUE = (AZUL, (20, 44, 140), (80, 120, 235))
MEIA_CRAQUE = (BRANCO, (185, 190, 205), (255, 255, 255))
CHUTEIRA_CRAQUE = (VERMELHO, (140, 14, 20), (255, 120, 110))
VERDE_ESCURO = (0, 96, 38)
CORES_FESTA = [AMARELO, VERDE, AZUL, BRANCO, DOURADO, (70, 205, 110)]
CEU_NOITE = (30, 26, 62)  # cor para onde somem as faíscas dos fogos
LAMPADAS = ((26, 104), (774, 104))  # centro dos refletores de cada torre

# momentos da entrada, em segundos desde que a tela aparece
T_LUZ_ESQ, T_LUZ_DIR = 0.25, 0.45  # os refletores acendem
T_ERGUER, DUR_ERGUER = 0.55, 0.8  # o jogador ergue a taça
T_FESTA = 1.65  # o título pousa; começam fogos, confetes e a explosão da torcida
DUR_TITULO = 0.45
T_SUBTITULO = 1.9


def cor_em(paradas, k):
    """Cor de um gradiente com paradas [(posição de 0 a 1, cor), ...]."""
    k = limitar(k, 0, 1)
    for (p1, c1), (p2, c2) in zip(paradas, paradas[1:]):
        if k <= p2:
            return lerp_cor(c1, c2, (k - p1) / (p2 - p1) if p2 > p1 else 0)
    return paradas[-1][1]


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


def cotovelo(ombro, mao, l1, l2, lado):
    """Cinemática inversa de dois ossos: onde fica o cotovelo, dobrado para fora do corpo."""
    (sx, sy), (hx, hy) = ombro, mao
    dist = math.hypot(hx - sx, hy - sy) or 1
    ux, uy = (hx - sx) / dist, (hy - sy) / dist
    d = min(dist, l1 + l2 - 0.01)
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    nx, ny = -uy, ux
    if nx * lado < 0:
        nx, ny = -nx, -ny
    return sx + ux * a + nx * h, sy + uy * a + ny * h


def estrela(cx, cy, r_fora, r_dentro, pontas=5, giro=-math.pi / 2):
    return [(cx + math.cos(giro + i * math.pi / pontas) * (r_fora if i % 2 == 0 else r_dentro),
             cy + math.sin(giro + i * math.pi / pontas) * (r_fora if i % 2 == 0 else r_dentro))
            for i in range(pontas * 2)]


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


# ---- a taça e o jogador, em alta resolução
def desenhar_taca_detalhada():
    """Taça dourada genérica, em tamanho SUPER. Devolve a imagem e o meio da base dentro dela."""
    k = ESCALA_CRAQUE * ESCALA_TACA * SUPER
    ox, oy = 52, 101

    def p(x, y):
        return ((ox + x) * k, (oy + y) * k)

    def ret(x, y, w, h):
        return pygame.Rect(round((ox + x) * k), round((oy + y) * k), round(w * k), round(h * k))

    tam = (round(104 * k), round(104 * k))
    o = 1.8 * k
    topo = [(35 - 70 * i / 12, -88 - 5 * (1 - ((35 - 70 * i / 12) / 35) ** 2)) for i in range(13)]
    bojo = [(7, -44), (15, -47), (23, -54), (29, -64), (32, -75), (33, -83)] + topo + \
           [(-33, -83), (-32, -75), (-29, -64), (-23, -54), (-15, -47), (-7, -44)]
    pecas = [[(-19, 0), (19, 0), (17, -15), (-17, -15)],  # base
             [(-13, -15), (13, -15), (10, -21), (-10, -21)],  # degrau
             [(-8, -21), (8, -21), (4.5, -28), (4, -36), (7, -44), (-7, -44), (-4, -36), (-4.5, -28)],  # haste
             bojo]

    def formas(s, cor, crescer):
        for lado in (-1, 1):  # alças, atrás do bojo
            r = ret(lado * 37 - 11, -86, 22, 30)
            pygame.draw.ellipse(s, cor, r.inflate(crescer * 2, crescer * 2), round(5.5 * k + crescer * 2))
        for pts in pecas:
            pts = [p(x, y) for x, y in pts]
            if crescer:
                poligono(s, cor, pts, crescer, cor)
            else:
                pygame.draw.polygon(s, cor, pts)
        pygame.draw.ellipse(s, cor, ret(-7.5, -35.5, 15, 9).inflate(crescer * 2, crescer * 2))  # nó da haste

    s = pygame.Surface(tam, pygame.SRCALPHA)
    formas(s, CONTORNO_OURO, o)
    mascara = pygame.Surface(tam, pygame.SRCALPHA)
    formas(mascara, BRANCO, 0)
    tinta = faixa_gradiente(tam[0], tam[1], OURO, vertical=False)
    escurece = faixa_gradiente(tam[0], tam[1], [(0, (255, 255, 255)), (0.45, (255, 255, 255)),
                                                (0.62, (200, 200, 200)), (0.8, (235, 235, 235)),
                                                (1, (190, 190, 190))])
    tinta.blit(escurece, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    s.blit(pintar(mascara, tinta), (0, 0))

    # detalhes: friso da boca, faixa do bojo, estrela, gravação da base e reflexos
    friso = [p(x, y) for x, y in topo] + [p(x, y + 5) for x, y in reversed(topo)]
    pygame.draw.polygon(s, (255, 226, 120), friso)
    pygame.draw.lines(s, CONTORNO_OURO, False, [p(x, y + 5) for x, y in topo], max(1, round(0.8 * k)))
    faixa = [(-29.5 + 59 * i / 10, -63 - 2.5 * (1 - ((-29.5 + 59 * i / 10) / 29.5) ** 2)) for i in range(11)]
    pygame.draw.lines(s, (150, 92, 14), False, [p(x, y) for x, y in faixa], round(2.4 * k))
    pygame.draw.lines(s, (255, 236, 150), False, [p(x, y - 1.6) for x, y in faixa], max(1, round(0.8 * k)))
    pygame.draw.polygon(s, (170, 108, 18), [p(x, y) for x, y in estrela(0.6, -74.4, 8.5, 3.6)])
    pygame.draw.polygon(s, (255, 236, 140), [p(x, y) for x, y in estrela(0, -75, 8, 3.4)])
    pygame.draw.rect(s, (120, 70, 12), ret(-18, -10, 36, 4.5))
    pygame.draw.line(s, (240, 200, 110), p(-17.5, -5.2), p(17.5, -5.2), max(1, round(0.7 * k)))
    reflexo = pygame.Surface(tam, pygame.SRCALPHA)
    pygame.draw.polygon(reflexo, (255, 255, 255, 150),
                        [p(-15, -49), p(-11, -50), p(-17, -66), p(-20, -82), p(-24, -82), p(-22, -66)])
    pygame.draw.polygon(reflexo, (255, 255, 255, 120), [p(-3, -22), p(-1, -22), p(-1.5, -42), p(-3.5, -42)])
    pygame.draw.circle(reflexo, (255, 255, 255, 200), p(-21, -86), 1.8 * k)
    pygame.draw.arc(reflexo, (255, 245, 200, 170), ret(-48, -86, 22, 30), math.pi * 0.55, math.pi * 1.2,
                    max(1, round(1.6 * k)))
    s.blit(reflexo, (0, 0))
    return s, (ox * k, oy * k)


def quadro_craque(alt, taca):
    """Jogador detalhado segurando a taça; alt vai de 0 (taça na cintura) a 1 (bem no alto).

    Devolve a imagem já reduzida, o ponto dos pés e o meio da base da taça, ambos dentro dela."""
    k = ESCALA_CRAQUE * SUPER
    ox, oy = 76, 400
    s = pygame.Surface((round(152 * k), round(408 * k)), pygame.SRCALPHA)

    def p(x, y):
        return ((ox + x) * k, (oy + y) * k)

    def r(v):
        return v * k

    def ret(x, y, w, h):
        return pygame.Rect(round((ox + x) * k), round((oy + y) * k), round(w * k), round(h * k))

    o = r(2)
    pele, pele_sombra, pele_luz = PELE_CRAQUE

    # braços: o ombro, o cotovelo e a mão que segura a base da taça
    y_mao = lerp(-98, -277, alt)
    bracos = []
    for lado in (-1, 1):
        ombro = (lado * 29, -190)
        punho_alvo = (lado * 20, y_mao)
        cot = cotovelo(ombro, punho_alvo, 48, 51, lado)
        dx, dy = punho_alvo[0] - cot[0], punho_alvo[1] - cot[1]
        d = math.hypot(dx, dy) or 1
        pulso = (punho_alvo[0] - dx / d * 6, punho_alvo[1] - dy / d * 6)
        bracos.append((lado, ombro, cot, pulso, punho_alvo))
    for lado, ombro, cot, _, _ in bracos:
        membro(s, [(p(*ombro), p(*cot), r(9.5), r(8))], PELE_CRAQUE, o)

    # pernas, meias e chuteiras
    for lado in (-1, 1):
        quadril, joelho, tornozelo = (lado * 14, -112), (lado * 18, -62), (lado * 21, -14)
        canela = (p(*joelho), p(*tornozelo), r(10.5), r(7.5))
        membro(s, [(p(*quadril), p(*joelho), r(14), r(11)), canela], PELE_CRAQUE, o)
        faixa_membro(s, MEIA_CRAQUE[1], *canela, 0.45, 1.0)
        faixa_membro(s, MEIA_CRAQUE[0], *canela, 0.45, 1.0, desvio=r(-2) * lado, encolher=0.7)
        faixa_membro(s, VERDE, *canela, 0.42, 0.5)
        faixa_membro(s, CONTORNO, *canela, 0.41, 0.42)
        chuteira = [(lado * 7, -21), (lado * 27, -17), (lado * 38, -10), (lado * 38, -2), (lado * 4, 0), (lado * 3, -12)]
        poligono(s, CHUTEIRA_CRAQUE[0], [p(x, y) for x, y in chuteira], o)
        sola = [(lado * 4, -4.5), (lado * 38, -5.5), (lado * 38, -2), (lado * 4, 0)]
        pygame.draw.polygon(s, CHUTEIRA_CRAQUE[1], [p(x, y) for x, y in sola])
        pygame.draw.line(s, CHUTEIRA_CRAQUE[2], p(lado * 9, -17), p(lado * 26, -14), max(1, round(r(1.6))))
        for i in range(3):  # cadarço
            pygame.draw.line(s, BRANCO, p(lado * (10 + i * 4), -18 + i * 0.8), p(lado * (12 + i * 4), -13 + i * 0.8),
                             max(1, round(r(1.3))))

    # calção
    calcao = [(-27, -134), (27, -134), (31, -112), (34, -85), (4, -82), (0, -97), (-4, -82), (-34, -85), (-31, -112)]
    poligono(s, CALCAO_CRAQUE[0], [p(x, y) for x, y in calcao], o)
    pygame.draw.polygon(s, CALCAO_CRAQUE[1], [p(x, y) for x, y in [(13, -134), (27, -134), (31, -112), (34, -85),
                                                                    (17, -83), (16, -112)]])
    pygame.draw.polygon(s, CALCAO_CRAQUE[1], [p(-2, -106), p(0, -97), p(-4, -82), p(-9, -83)])
    pygame.draw.polygon(s, CALCAO_CRAQUE[2], [p(-26, -130), p(-16, -130), p(-19, -90), p(-29, -90)])
    for lado in (-1, 1):  # listra branca na lateral
        pygame.draw.line(s, BRANCO, p(lado * 28.5, -130), p(lado * 32.5, -87), max(1, round(r(2.4))))

    # camisa
    camisa = [(-26, -117), (0, -115), (26, -117), (28, -140), (30, -168), (32, -186), (15, -198), (-15, -198),
              (-32, -186), (-30, -168), (-28, -140)]
    poligono(s, CAMISA_CRAQUE[0], [p(x, y) for x, y in camisa], o)
    pygame.draw.polygon(s, CAMISA_CRAQUE[1], [p(x, y) for x, y in [(13, -116), (26, -117), (28, -140), (30, -168),
                                                                    (32, -186), (22, -190), (19, -160), (16, -132)]])
    pygame.draw.polygon(s, CAMISA_CRAQUE[2], [p(x, y) for x, y in [(-25, -122), (-19, -122), (-20, -170), (-27, -178),
                                                                    (-29, -160)]])
    for lado in (-1, 1) if alt > 0.6 else ():  # dobras que a camisa faz com os braços erguidos
        pygame.draw.line(s, CAMISA_CRAQUE[1], p(lado * 27, -172), p(lado * 12, -152), max(1, round(r(2))))
        pygame.draw.line(s, CAMISA_CRAQUE[1], p(lado * 26, -150), p(lado * 16, -138), max(1, round(r(1.5))))

    # mangas curtas: um tubo do ombro até o meio do braço, com punho verde
    for lado, ombro, cot, _, _ in bracos:
        fim = (lerp(ombro[0], cot[0], 0.55), lerp(ombro[1], cot[1], 0.55))
        manga = (p(*ombro), p(*fim), r(13), r(12))
        pygame.draw.circle(s, CONTORNO, p(*ombro), r(13) + o)
        faixa_membro(s, CONTORNO, manga[0], manga[1], manga[2] + o, manga[3] + o, 0, 1.06)
        pygame.draw.circle(s, CAMISA_CRAQUE[1], p(*ombro), r(13))
        faixa_membro(s, CAMISA_CRAQUE[1], *manga, 0, 1)
        pygame.draw.circle(s, CAMISA_CRAQUE[0], p(ombro[0] - lado * 2, ombro[1] - 1.5), r(10.5))
        faixa_membro(s, CAMISA_CRAQUE[0], *manga, 0, 0.9, desvio=r(-2.5) * lado, encolher=0.75)
        faixa_membro(s, VERDE, *manga, 0.82, 1.0)

    # pescoço, gola em V, fita e medalha, número
    capsula(s, CONTORNO, p(0, -186), p(0, -214), r(10), r(10))
    capsula(s, pele_sombra, p(0, -186), p(0, -214), r(8), r(8))
    capsula(s, pele, p(-1.5, -186), p(-1.5, -214), r(6), r(6))
    pygame.draw.polygon(s, pele_sombra, [p(-11, -198), p(11, -198), p(0, -184)])
    pygame.draw.polygon(s, VERDE, [p(-16, -199), p(0, -177), p(16, -199), p(11, -200), p(0, -184.5), p(-11, -200)])
    pygame.draw.lines(s, VERDE_ESCURO, False, [p(-16, -199), p(0, -177), p(16, -199)], max(1, round(r(1))))
    for lado in (-1, 1):
        pygame.draw.line(s, VERDE_ESCURO, p(lado * 12, -197), p(lado * 2, -168), round(r(5)))
        pygame.draw.line(s, AMARELO, p(lado * 12, -197), p(lado * 2, -168), round(r(2)))
    elipse(s, (190, 130, 20), ret(-9, -170, 18, 18), r(1.6))
    pygame.draw.circle(s, (255, 214, 80), p(-0.8, -161.8), r(7.2))
    pygame.draw.circle(s, (255, 244, 190), p(-3, -164), r(2.6))
    pygame.draw.polygon(s, (205, 145, 25), [p(x, y) for x, y in estrela(0.4, -160.6, 4.6, 2)])
    numero = texto_contornado("10", round(r(25)), VERDE, VERDE_ESCURO, max(1, round(r(1.2))))
    s.blit(numero, numero.get_rect(center=p(0, -136)))

    # cabeça: orelhas, rosto com sombra, cabelo, sobrancelhas, olhos fechados de alegria e boca gritando
    for lado in (-1, 1):
        elipse(s, pele, ret(lado * 21 - 4.5, -243, 9, 14), o)
        pygame.draw.ellipse(s, pele_sombra, ret(lado * 21 - 2, -239, 4, 7))
    elipse(s, pele_sombra, ret(-22, -260, 44, 48), o)
    pygame.draw.ellipse(s, pele, ret(-22, -260, 40, 45))
    pygame.draw.ellipse(s, pele_luz, ret(-14, -252, 12, 8))
    cabelo = [(x, y) for x, y in arco_pontos(0, -236, 23.5, 26, math.pi * 1.06, math.pi * 1.94, 14)]
    cabelo += [(21, -238), (17, -249), (11, -246), (7, -251), (1, -247), (-5, -252), (-10, -247), (-16, -250),
               (-21, -238)]
    poligono(s, CABELO, [p(x, y) for x, y in cabelo], o)
    pygame.draw.lines(s, (85, 58, 40), False, [p(-12, -257), p(-3, -260), p(7, -259)], max(1, round(r(2))))
    for lado in (-1, 1):
        pygame.draw.lines(s, CABELO, False, [p(lado * 15, -242), p(lado * 10, -246.5), p(lado * 4.5, -245)],
                          max(1, round(r(2.6))))
        pygame.draw.arc(s, CONTORNO, ret(lado * 9 - 5.5, -238.5, 11, 9), math.pi * 0.05, math.pi * 0.95,
                        max(1, round(r(2.6))))
        pygame.draw.line(s, pele_sombra, p(lado * 15, -233), p(lado * 17, -230), max(1, round(r(1.2))))
        bochecha = pygame.Surface((round(r(9)), round(r(5))), pygame.SRCALPHA)
        pygame.draw.ellipse(bochecha, (235, 110, 90, 90), bochecha.get_rect())
        s.blit(bochecha, bochecha.get_rect(center=p(lado * 12.5, -224)))
    pygame.draw.lines(s, pele_sombra, False, [p(0.5, -233), p(2.5, -226), p(-1, -225)], max(1, round(r(1.5))))
    boca = [(-9.5, -221), (9.5, -221), (7, -213), (3, -209.5), (-3, -209.5), (-7, -213)]
    poligono(s, (120, 22, 30), [p(x, y) for x, y in boca], r(1.4))
    pygame.draw.polygon(s, BRANCO, [p(-7.6, -220.3), p(7.6, -220.3), p(6.6, -217.6), p(-6.6, -217.6)])
    pygame.draw.polygon(s, (225, 95, 105), [p(-4.5, -212.5), p(4.5, -212.5), p(2.5, -210.3), p(-2.5, -210.3)])

    # antebraços (na frente do corpo quando a taça está baixa), a taça e as mãos fechadas na base
    for lado, ombro, cot, pulso, _ in bracos:
        membro(s, [(p(*cot), p(*pulso), r(8.5), r(6.8))], PELE_CRAQUE, o)
    base_taca = (0, y_mao + 8 * ESCALA_TACA)
    s.blit(taca[0], (p(*base_taca)[0] - taca[1][0], p(*base_taca)[1] - taca[1][1]))
    for lado, ombro, cot, pulso, punho in bracos:
        elipse(s, pele_sombra, ret(punho[0] - 8, punho[1] - 9, 16, 18), o)
        pygame.draw.ellipse(s, pele, ret(punho[0] - 8.5 - lado * 0.5, punho[1] - 9, 14.5, 16))
        pygame.draw.ellipse(s, pele_luz, ret(punho[0] - 6 - lado * 0.5, punho[1] - 7, 5, 4))
        polegar = (p(punho[0] - lado * 2, punho[1] - 2), p(punho[0] - lado * 9, punho[1] - 0.5))
        capsula(s, CONTORNO, *polegar, r(3.6), r(3.2))
        capsula(s, pele, *polegar, r(2.4), r(2.1))
        for i in range(3):  # dedos
            y = punho[1] - 4 + i * 4
            pygame.draw.line(s, pele_sombra, p(punho[0] + lado * 2, y), p(punho[0] + lado * 6.5, y + 0.5),
                             max(1, round(r(1.2))))

    final = pygame.transform.smoothscale(s, (round(s.get_width() / SUPER), round(s.get_height() / SUPER)))
    return final, (ox * ESCALA_CRAQUE, oy * ESCALA_CRAQUE), (base_taca[0] * ESCALA_CRAQUE + ox * ESCALA_CRAQUE,
                                                              base_taca[1] * ESCALA_CRAQUE + oy * ESCALA_CRAQUE)


def arco_pontos(cx, cy, rx, ry, a0, a1, n):
    return [(cx + math.cos(a0 + (a1 - a0) * i / n) * rx, cy + math.sin(a0 + (a1 - a0) * i / n) * ry)
            for i in range(n + 1)]


# ---- cenário
def teto_y(x):
    """Bordas de baixo e de cima da cobertura do estádio, mais altas nas laterais."""
    k = ((x - 400) / 400) ** 2
    return 196 - 22 * k, 180 - 30 * k


def criar_ceu(rnd):
    s = pygame.Surface((LARGURA, 200))
    for y in range(200):
        pygame.draw.line(s, cor_em([(0, (5, 7, 22)), (0.75, (30, 26, 64)), (1, (58, 46, 96))], y / 199), (0, y),
                         (LARGURA, y))
    for _ in range(70):
        x, y = rnd.uniform(0, LARGURA), rnd.uniform(0, 150)
        b = rnd.randint(110, 230)
        pygame.draw.circle(s, (b, b, min(255, b + 20)), (x, y), rnd.choice((1, 1, 1, 1.5)))
    brilho = brilho_radial(520, 110, (34, 26, 40), 1.6)
    s.blit(brilho, (400 - 520, 200 - 110), special_flags=pygame.BLEND_RGB_ADD)
    return s.convert()


def criar_estadio():
    """Arquibancadas, placas e gramado, de y=140 para baixo. O que fica acima da cobertura é transparente."""
    s = pygame.Surface((LARGURA, ALTURA - 140))
    s.fill((26, 28, 48))
    for y in range(150, 262, 9):  # degraus da arquibancada de cima
        pygame.draw.line(s, (34, 36, 60), (0, y - 140), (LARGURA, y - 140), 2)
    pygame.draw.rect(s, (14, 16, 28), (0, 262 - 140, LARGURA, 14))  # anel entre as arquibancadas
    for x in range(6, LARGURA, 14):
        pygame.draw.line(s, (70, 120, 170), (x, 269 - 140), (x + 7, 269 - 140), 2)
    pygame.draw.rect(s, (30, 32, 54), (0, 276 - 140, LARGURA, 66))
    for y in range(282, 342, 11):
        pygame.draw.line(s, (38, 40, 64), (0, y - 140), (LARGURA, y - 140), 2)
    s = desfocar(s, 0.5)

    # placas de LED (o conteúdo que corre é desenhado a cada quadro) e gramado em perspectiva
    pygame.draw.rect(s, (8, 8, 14), (0, 342 - 140, LARGURA, 18))
    faixas = [360 + (ALTURA - 360) * (i / 10) ** 1.5 for i in range(11)]
    for i, (y1, y2) in enumerate(zip(faixas, faixas[1:])):
        cor = (24, 90, 42) if i % 2 == 0 else (34, 114, 56)
        pygame.draw.rect(s, lerp_cor(cor, (14, 40, 30), 0.45 * (1 - i / 10)), (0, y1 - 140, LARGURA, y2 - y1 + 1))
    linha = (104, 140, 112)
    pygame.draw.line(s, linha, (0, 470 - 140), (LARGURA, 470 - 140), 2)
    pygame.draw.ellipse(s, linha, (70, 402 - 140, 660, 136), 2)
    poca = brilho_radial(330, 95, (34, 52, 30), 1.3)  # gramado iluminado em volta do palco
    s.blit(poca, (400 - 330, 525 - 140 - 95), special_flags=pygame.BLEND_RGB_ADD)
    # vinheta: cantos de baixo mais escuros
    vinheta = brilho_radial(560, 330, (255, 255, 255), 0.9)
    escuro = pygame.Surface(s.get_size())
    escuro.fill((110, 110, 120))
    escuro.blit(vinheta, (400 - 560, 380 - 140 - 330), special_flags=pygame.BLEND_RGB_ADD)
    s.blit(escuro, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    chave = (255, 0, 255)
    for x in range(LARGURA):  # acima do meio da cobertura fica o céu
        pygame.draw.line(s, chave, (x, 0), (x, sum(teto_y(x)) / 2 - 140))
    s = s.convert()
    s.set_colorkey(chave, pygame.RLEACCEL)
    return s


def criar_teto():
    """Cobertura do estádio e as torres dos refletores, com fundo transparente."""
    s = pygame.Surface((LARGURA, 200), pygame.SRCALPHA)
    for tx, ty in LAMPADAS:  # torres treliçadas
        for dx in (-7, 7):
            pygame.draw.line(s, (24, 26, 40), (tx + dx, 200), (tx + dx * 0.6, ty + 20), 3)
        for y in range(ty + 26, 200, 14):
            pygame.draw.line(s, (24, 26, 40), (tx - 7, y + 14), (tx + 7, y), 2)
            pygame.draw.line(s, (24, 26, 40), (tx + 7, y + 14), (tx - 7, y), 2)
        quadro = pygame.Rect(tx - 31, ty - 24, 62, 48)
        pygame.draw.rect(s, (30, 32, 46), quadro, border_radius=4)
        pygame.draw.rect(s, (60, 62, 80), quadro, 2, border_radius=4)
        for i in range(4):
            for j in range(3):
                pygame.draw.circle(s, (70, 72, 86), (quadro.x + 10 + i * 14, quadro.y + 10 + j * 14), 6)
                pygame.draw.circle(s, (20, 20, 28), (quadro.x + 10 + i * 14, quadro.y + 10 + j * 14), 6, 1)
    baixo = [(x, teto_y(x)[0]) for x in range(0, LARGURA + 1, 20)]
    cima = [(x, teto_y(x)[1]) for x in range(LARGURA, -1, -20)]
    pygame.draw.polygon(s, (20, 22, 36), baixo + cima)
    pygame.draw.lines(s, (58, 60, 84), False, cima, 2)
    for x in range(0, LARGURA, 26):  # vigas da cobertura
        yb, yc = teto_y(x)
        pygame.draw.line(s, (30, 32, 50), (x, yc + 2), (x + 8, yb - 2), 2)
    for x in range(8, LARGURA, 16):  # luzes embaixo da cobertura
        pygame.draw.circle(s, (210, 210, 190), (x, teto_y(x)[0] - 2), 1.6)
    return s


def criar_torcida(rnd):
    """Torcedores em blocos que pulam e erguem os braços sem se cortar: cada um pertence a um só bloco."""
    fileiras = [(198 + 9 * i, 0.9, i // 4) for i in range(8)] + [(283 + 10.5 * i, 1.12, 2 + i // 3) for i in range(6)]
    camisas = [AMARELO] * 8 + [VERDE] * 4 + [BRANCO] * 2 + [AZUL] * 3 + [(220, 60, 50), (240, 140, 30), (90, 90, 100)]
    peles = [(224, 172, 105), (190, 135, 85), (150, 100, 60), (240, 200, 160), (110, 72, 45)]
    largura_bloco, folga = 40, 10
    blocos = {}
    for y, e, faixa in fileiras:
        passo = 10 * e
        x = rnd.uniform(-passo, 0) + (passo / 2 if round(y) % 2 else 0)
        while x < LARGURA + passo:
            luz = (0.36 + 0.3 * (y - 190) / 150) * (1 - 0.45 * ((x - 400) / 400) ** 2)

            def apagar(cor):  # noite: mais escuro, menos saturado e puxado para o azul
                cinza = sum(cor) / 3
                return lerp_cor((6, 8, 22), lerp_cor(cor, (cinza, cinza, cinza + 12), 0.3), luz)
            pessoa = (x + rnd.uniform(-2, 2), y + rnd.uniform(-1, 1), e, apagar(rnd.choice(camisas)),
                      apagar(rnd.choice(peles)), apagar((40, 28, 20)), rnd.random() < 0.18)
            col = int(limitar(pessoa[0], 0, LARGURA - 1) // largura_bloco)
            blocos.setdefault((faixa, col), []).append(pessoa)
            x += passo * rnd.uniform(0.85, 1.15)
    resultado = []
    for (faixa, col), pessoas in sorted(blocos.items()):
        y0 = min(p[1] for p in pessoas) - 16
        y1 = max(p[1] for p in pessoas) + 12
        x0 = col * largura_bloco - folga
        variantes = []
        for erguidos in (False, True):
            s = pygame.Surface((largura_bloco + folga * 2, round(y1 - y0)), pygame.SRCALPHA)
            for x, y, e, camisa, pele, cabelo, cachecol in sorted(pessoas, key=lambda p: p[1]):
                desenhar_torcedor(s, x - x0, y - y0, e, camisa, pele, cabelo, erguidos or rnd.random() < 0.12,
                                  cachecol)
            variantes.append(desfocar(s, 0.5))
        resultado.append({"pos": (x0, y0), "img": variantes, "fase": rnd.uniform(0, 2 * math.pi),
                          "x": x0 + largura_bloco / 2 + folga})
    return resultado


def desenhar_torcedor(s, x, y, e, camisa, pele, cabelo, bracos_cima, cachecol):
    w = 9 * e
    if bracos_cima:
        for lado in (-1, 1):
            ax = x + lado * w * 0.4
            mao = (ax + lado * 2.2 * e, y - 8 * e)
            pygame.draw.line(s, pele, (ax, y + 2 * e), mao, max(1, round(2 * e)))
            pygame.draw.circle(s, pele, mao, 1.6 * e)
        if cachecol:
            pygame.draw.line(s, (240, 210, 30), (x - w * 0.6, y - 8 * e), (x + w * 0.6, y - 8 * e),
                             max(2, round(2.4 * e)))
    pygame.draw.rect(s, camisa, (x - w / 2, y, w, 10 * e), border_radius=max(1, round(3 * e)))
    pygame.draw.circle(s, pele, (x, y - 3.4 * e), 3.4 * e)
    pygame.draw.ellipse(s, cabelo, (x - 3.6 * e, y - 7.4 * e, 7.2 * e, 3.8 * e))


def criar_placa_led():
    """Conteúdo das placas de publicidade: duas telas de largura, para correr sem emenda."""
    s = pygame.Surface((LARGURA, 13))
    f = pygame.font.Font(None, 17)
    for i in range(2):
        x0 = i * 400
        pygame.draw.rect(s, (0, 110, 50), (x0, 0, 270, 13))
        img = f.render("CAMPEÕES DO MUNDO", True, (255, 220, 40))
        s.blit(img, img.get_rect(center=(x0 + 135, 7)))
        pygame.draw.rect(s, (230, 190, 20), (x0 + 270, 0, 130, 13))
        for j in range(3):
            pygame.draw.polygon(s, (0, 110, 50), estrela(x0 + 305 + j * 30, 6.5, 5.5, 2.3))
    for y in range(0, 13, 2):  # linhas de LED
        pygame.draw.line(s, (0, 0, 0), (0, y), (LARGURA, y))
    escuro = pygame.Surface(s.get_size())
    escuro.fill((185, 185, 185))
    s.blit(escuro, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    return s.convert()


def feixe(x, y, origem, alvo, largura, abertura, forca):
    """Intensidade de um feixe de refletor no ponto (x, y): mais forte no eixo e perto da lâmpada."""
    ox, oy = origem
    ux, uy = alvo[0] - ox, alvo[1] - oy
    d = math.hypot(ux, uy)
    ux, uy = ux / d, uy / d
    ao_longo = (x - ox) * ux + (y - oy) * uy
    if ao_longo <= 0:
        return 0.0
    meia = largura + ao_longo * abertura
    k = 1 - ((abs((x - ox) * uy - (y - oy) * ux)) / meia) ** 2
    if k <= 0:
        return 0.0
    return forca * k ** 1.5 * (0.35 + 0.65 * math.exp(-ao_longo / 360))


def criar_luzes(lampada, alvo):
    """Feixes e brilho de uma torre de refletores, para somar à tela."""
    passo = 8
    w, h = LARGURA // passo, ALTURA // passo
    dados = bytearray()
    alvo_campo = (lerp(lampada[0], 400, 0.75), 600)
    for py in range(h):
        for px in range(w):
            x, y = (px + 0.5) * passo, (py + 0.5) * passo
            v = feixe(x, y, lampada, alvo, 6, 0.15, 105) + feixe(x, y, lampada, alvo_campo, 10, 0.2, 40)
            dados += bytes((min(255, int(v * 0.88)), min(255, int(v * 0.94)), min(255, int(v))))
    s = pygame.transform.smoothscale(pygame.image.frombytes(bytes(dados), (w, h), "RGB"), (LARGURA, ALTURA))
    s = s.convert()
    for raio, cor in ((80, (60, 56, 44)), (34, (200, 190, 150)), (16, (255, 250, 220))):
        g = brilho_radial(raio, raio, cor, 1.4)
        s.blit(g, (lampada[0] - raio, lampada[1] - raio), special_flags=pygame.BLEND_RGB_ADD)
    for i in range(4):  # cada lâmpada acesa
        for j in range(3):
            c = (lampada[0] - 21 + i * 14, lampada[1] - 14 + j * 14)
            g = brilho_radial(9, 9, (255, 245, 210), 1.2)
            s.blit(g, (c[0] - 9, c[1] - 9), special_flags=pygame.BLEND_RGB_ADD)
    return s


def criar_palco():
    """Palco redondo com o pódio do campeão no meio, iluminado por um canhão de luz."""
    k = SUPER
    caixa = pygame.Rect(180, 474, 440, 106)
    tam = (caixa.w * k, caixa.h * k)
    s = pygame.Surface(tam, pygame.SRCALPHA)

    def ret(x, y, w, h):
        return pygame.Rect(round((x - caixa.x) * k), round((y - caixa.y) * k), round(w * k), round(h * k))

    def p(x, y):
        return ((x - caixa.x) * k, (y - caixa.y) * k)

    lateral_escura = [(0, (8, 12, 32)), (0.5, (30, 44, 100)), (1, (8, 12, 32))]
    for cx, cy, rx, ry, altura, topo in ((400, 530, 208, 28, 18, (22, 38, 96)), (400, 494, 88, 13, 36, (34, 56, 130))):
        mascara = pygame.Surface(tam, pygame.SRCALPHA)
        pygame.draw.ellipse(mascara, BRANCO, ret(cx - rx, cy - ry + altura, rx * 2, ry * 2))
        pygame.draw.rect(mascara, BRANCO, ret(cx - rx, cy, rx * 2, altura))
        tinta = pygame.Surface(tam, pygame.SRCALPHA)
        faixa = faixa_gradiente(round(rx * 2 * k), tam[1], lateral_escura, vertical=False)
        tinta.blit(faixa, (round((cx - rx - caixa.x) * k), 0))
        s.blit(pintar(mascara, tinta), (0, 0))
        pygame.draw.arc(s, DOURADO, ret(cx - rx, cy - ry + altura, rx * 2, ry * 2), math.pi, 2 * math.pi, round(1.5 * k))
        pygame.draw.ellipse(s, topo, ret(cx - rx, cy - ry, rx * 2, ry * 2))
        pygame.draw.ellipse(s, DOURADO, ret(cx - rx, cy - ry, rx * 2, ry * 2), round(1.5 * k))
    for i in range(1, 36):  # luzinhas na lateral do palco
        a = math.pi * i / 36
        x, y = 400 + math.cos(a) * 205, 539 + math.sin(a) * 28
        pygame.draw.circle(s, (255, 230, 160), p(x, y), 1.3 * k)
    pygame.draw.polygon(s, DOURADO, [p(x, y) for x, y in estrela(400, 515, 9, 3.8)])
    pygame.draw.polygon(s, (255, 240, 170), [p(x, y) for x, y in estrela(399, 514, 5, 2)])
    # canhão de luz no tampo do pódio e no palco
    luz = pygame.Surface(tam, pygame.SRCALPHA)
    for cx, cy, rx, ry, cor in ((400, 532, 170, 24, (70, 70, 60)), (400, 494, 84, 12, (90, 85, 70))):
        g = brilho_radial(rx, ry, cor, 1.3)
        g = pygame.transform.smoothscale(g, (round(rx * 2 * k), round(ry * 2 * k)))
        luz.blit(g, ret(cx - rx, cy - ry, 0, 0).topleft)
    s.blit(luz, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    final = pygame.transform.smoothscale(s, caixa.size)
    return final, caixa.topleft


def criar_titulo():
    """CAMPEÃO DO MUNDO! em dourado, com contorno, filete claro e sombra."""
    f = pygame.font.Font(None, 86)
    msg = "CAMPEÃO DO MUNDO!"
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


def criar_subtitulo():
    msg = texto_contornado("Do campo de barro ao topo do mundo!", 32, TEXTO, (10, 14, 30), 2)
    w, h = 600, 36
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    for x in range(w):
        borda = min(1, x / 110, (w - 1 - x) / 110)
        pygame.draw.line(s, (8, 14, 40, int(185 * borda)), (x, 0), (x, h))
        ouro = (235, 185, 40, int(230 * borda))
        s.set_at((x, 0), ouro)
        s.set_at((x, h - 1), ouro)
    s.blit(msg, msg.get_rect(center=(w // 2, h // 2 + 1)))
    return s


def criar_botao(tecla, acao):
    """Tecla desenhada como um botão, com a ação ao lado, sobre uma pílula escura."""
    ft, fa = pygame.font.Font(None, 26), pygame.font.Font(None, 28)
    rotulo = ft.render(tecla, True, (30, 30, 42))
    w_tecla, h_tecla = max(34, rotulo.get_width() + 20), 30
    acao_img = texto_contornado(acao, 28, TEXTO, (0, 0, 0), 2)
    w = 10 + w_tecla + 10 + acao_img.get_width() + 8
    h = 44
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, (6, 10, 26, 175), s.get_rect(), border_radius=h // 2)
    pygame.draw.rect(s, (235, 185, 40, 140), s.get_rect(), 1, border_radius=h // 2)
    tecla_r = pygame.Rect(10, (h - h_tecla) // 2 - 2, w_tecla, h_tecla)
    pygame.draw.rect(s, (25, 25, 34), tecla_r.inflate(4, 4).move(0, 3), border_radius=8)
    pygame.draw.rect(s, (140, 144, 162), tecla_r.move(0, 3), border_radius=7)
    topo = pygame.Surface(tecla_r.size, pygame.SRCALPHA)
    pygame.draw.rect(topo, BRANCO, topo.get_rect(), border_radius=7)
    topo = pintar(topo, faixa_gradiente(*tecla_r.size, [(0, (255, 255, 255)), (1, (200, 204, 216))]))
    s.blit(topo, tecla_r)
    s.blit(rotulo, rotulo.get_rect(center=tecla_r.center))
    s.blit(acao_img, acao_img.get_rect(midleft=(tecla_r.right + 8, h // 2)))
    return s


def criar_ao_vivo():
    f = pygame.font.Font(None, 19)
    img = f.render("AO VIVO", True, BRANCO)
    s = pygame.Surface((img.get_width() + 24, 18), pygame.SRCALPHA)
    pygame.draw.rect(s, (175, 22, 32), s.get_rect(), border_radius=3)
    s.blit(img, (18, 3))
    return s


BANDEIRAS = [  # mastro (x, y da base), altura do mastro, tamanho do pano, lado para onde tremula e listras
    (96, 266, 44, (46, 28), 1, [(VERDE, 0.5), (AMARELO, 0.5)]),
    (214, 342, 52, (50, 30), 1, [(AMARELO, 0.34), (VERDE, 0.32), (AMARELO, 0.34)]),
    (268, 262, 40, (40, 24), -1, [(AZUL, 0.5), (BRANCO, 0.5)]),
    (546, 264, 42, (44, 26), 1, [(BRANCO, 0.3), (VERDE, 0.4), (BRANCO, 0.3)]),
    (604, 342, 52, (50, 30), -1, [(VERDE, 0.5), (AMARELO, 0.5)]),
    (712, 264, 44, (46, 28), -1, [(AMARELO, 0.5), (AZUL, 0.5)]),
]


class TelaCampeao:
    def __init__(self):
        rnd = random.Random(2026)
        self.rnd = random.Random()
        self.ceu = criar_ceu(rnd)
        self.estadio = criar_estadio()
        self.teto = criar_teto().convert_alpha()
        self.torcida = [{**b, "img": [i.convert_alpha() for i in b["img"]]} for b in criar_torcida(rnd)]
        self.led = criar_placa_led()
        alvo = (400, 360)
        self.luz_esq = criar_luzes(LAMPADAS[0], alvo)
        self.luz_dir = criar_luzes(LAMPADAS[1], alvo)
        self.luzes = self.luz_esq.copy()
        self.luzes.blit(self.luz_dir, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        self.halo = brilho_radial(210, 240, (78, 74, 66), 1.6)
        self.palco, self.palco_pos = criar_palco()
        self.palco = self.palco.convert_alpha()
        taca = desenhar_taca_detalhada()
        alturas = [i / 14 * 0.86 for i in range(14)] + [0.86 + i / 13 * 0.14 for i in range(14)]
        self.quadros = []
        for a in alturas:
            img, pes, base_taca = quadro_craque(a, taca)
            self.quadros.append((a, img.convert_alpha(), pes, base_taca))
        self.sombra = pygame.Surface((90, 18), pygame.SRCALPHA)
        pygame.draw.ellipse(self.sombra, (0, 0, 20, 150), self.sombra.get_rect())
        self.sombra = desfocar(self.sombra, 0.4)
        self.titulo, self.titulo_mascara = criar_titulo()
        self.titulo = self.titulo.convert_alpha()
        self.subtitulo = criar_subtitulo().convert_alpha()
        self.botao_r = criar_botao("R", "JOGAR DE NOVO").convert_alpha()
        self.botao_esc = criar_botao("ESC", "SAIR").convert_alpha()
        self.ao_vivo = criar_ao_vivo().convert_alpha()
        self.clarao = [brilho_radial(90, 90, (int(110 * k), int(100 * k), int(80 * k)), 2.2)
                       for k in (1, 0.6, 0.35, 0.15)]
        self.flash = [brilho_radial(14, 14, (int(255 * k), int(255 * k), int(255 * k)), 1.6) for k in (1, 0.6, 0.3)]
        self.escuro = pygame.Surface((LARGURA, ALTURA))
        self.branco = pygame.Surface((LARGURA, ALTURA))
        self.branco.fill(BRANCO)
        self.iniciar()

    # ---- estado
    def iniciar(self):
        self.t = 0.0
        self.quadro = 0
        self.foguetes = []
        self.faiscas = []
        self.claroes = []
        self.flashes = []
        self.confetes = []
        self.fitas = []
        self.agenda = [(T_FESTA - 0.55, 150, 120), (T_FESTA - 0.55, 652, 112), (2.4 - 0.55, 236, 138),
                       (3.2 - 0.55, 570, 130)]  # os primeiros fogos acompanham os estouros do som
        self.proximo_fogo = 3.9
        self.festa_lancada = False

    def excitacao(self):
        """Animação da torcida: 0 calma, 1 explosão."""
        t = self.t
        if t < T_ERGUER + 0.4:
            return 0.08
        if t < T_FESTA:
            return lerp(0.08, 0.55, (t - T_ERGUER - 0.4) / (T_FESTA - T_ERGUER - 0.4))
        if t < T_FESTA + 1.5:
            return 1.0
        return lerp(1.0, 0.35, min(1, (t - T_FESTA - 1.5) / 2))

    def lancar_foguete(self, x, y_alvo):
        n = 33
        g = 0.06
        self.foguetes.append([x, 205, self.rnd.uniform(-0.3, 0.3), (y_alvo - 205 - 0.5 * g * n * n) / n, n,
                              self.rnd.choice([(255, 210, 80), (255, 250, 235), (90, 235, 130), (130, 180, 255),
                                               (255, 236, 90)]), []])

    def explodir(self, x, y, cor):
        rnd = self.rnd
        n = rnd.randint(84, 100)
        vel = rnd.uniform(3.0, 3.8)
        brilha = rnd.random() < 0.4
        segunda = rnd.choice([cor, (255, 250, 235), (255, 215, 90)])
        for i in range(n):
            a = i / n * 2 * math.pi + rnd.uniform(-0.05, 0.05)
            v = vel * rnd.uniform(0.9, 1.05)
            vida = rnd.randint(70, 95)
            self.faiscas.append([x, y, math.cos(a) * v, math.sin(a) * v, vida, vida, cor if i % 3 else segunda, brilha])
        self.claroes.append([x, y, 0])

    def soltar_confete(self, x, y, vx, vy, frente):
        rnd = self.rnd
        cor = rnd.choice(CORES_FESTA)
        w, h = (rnd.uniform(9, 13), rnd.uniform(5, 7)) if frente else (rnd.uniform(4, 6), rnd.uniform(2.5, 4))
        self.confetes.append([x, y, vx, vy, rnd.uniform(0, 6.3), rnd.uniform(-0.12, 0.12), rnd.uniform(0, 6.3),
                              rnd.uniform(0.08, 0.2), w, h, cor, lerp_cor(cor, (0, 0, 0), 0.45), frente,
                              rnd.uniform(0, 6.3)])

    def soltar_fita(self, frente, y=None):
        rnd = self.rnd
        self.fitas.append([rnd.uniform(20, LARGURA - 20), rnd.uniform(-160, -40) if y is None else y,
                           rnd.uniform(0.9, 1.5) if frente else rnd.uniform(0.6, 1.0), rnd.uniform(0, 6.3),
                           rnd.choice(CORES_FESTA), frente, 9 if frente else 7, 4.2 if frente else 2.6])

    def atualizar(self):
        self.t += 1 / FPS
        self.quadro += 1
        t, rnd = self.t, self.rnd

        # fogos: os da agenda e depois um a cada pouco, alternando os lados
        while self.agenda and t >= self.agenda[0][0]:
            _, x, y = self.agenda.pop(0)
            self.lancar_foguete(x, y)
        if t >= self.proximo_fogo:
            esquerda = rnd.random() < 0.5
            self.lancar_foguete(rnd.uniform(90, 260) if esquerda else rnd.uniform(540, 710), rnd.uniform(96, 140))
            self.proximo_fogo = t + rnd.uniform(0.5, 1.0)
        for f in self.foguetes:
            f[6].append((f[0], f[1]))
            del f[6][:-7]
            f[0] += f[2]
            f[1] += f[3]
            f[3] += 0.06
            f[4] -= 1
            if f[4] <= 0:
                self.explodir(f[0], f[1], f[5])
        self.foguetes = [f for f in self.foguetes if f[4] > 0]
        for p in self.faiscas:
            p[0] += p[2]
            p[1] += p[3]
            p[2] *= 0.965
            p[3] = p[3] * 0.965 + 0.035
            p[4] -= 1
        self.faiscas = [p for p in self.faiscas if p[4] > 0]
        for c in self.claroes:
            c[2] += 1
        self.claroes = [c for c in self.claroes if c[2] < 24]

        # flashes de câmera na torcida, mais numerosos quando a taça sobe
        taxa = 0.08 + (0.5 if T_ERGUER + 0.3 < t < T_FESTA + 1.2 else 0) + 0.12 * (t > T_FESTA)
        while rnd.random() < taxa:
            taxa -= 1
            self.flashes.append([rnd.uniform(0, LARGURA), rnd.uniform(196, 338), 0])
        for f in self.flashes:
            f[2] += 1
        self.flashes = [f for f in self.flashes if f[2] < 5]

        # confetes: dois canhões no palco e depois uma chuva contínua
        if t >= T_FESTA and not self.festa_lancada:
            self.festa_lancada = True
            for x0, sentido in ((205, 1), (595, -1)):
                for _ in range(95):
                    self.soltar_confete(x0 + rnd.uniform(-12, 12), 532 + rnd.uniform(-6, 6),
                                        sentido * rnd.uniform(-3.5, 6.5), rnd.uniform(-19, -7), rnd.random() < 0.35)
            for i in range(10):
                self.soltar_fita(i % 2 == 0)
        if self.festa_lancada:
            atras = sum(1 for c in self.confetes if not c[12])
            if atras < 170 and rnd.random() < 0.95:
                self.soltar_confete(rnd.uniform(0, LARGURA), -10, rnd.uniform(-0.5, 0.5), rnd.uniform(0.5, 1.2), False)
            if len(self.confetes) - atras < 48 and rnd.random() < 0.4:
                self.soltar_confete(rnd.uniform(0, LARGURA), -14, rnd.uniform(-0.5, 0.5), rnd.uniform(1, 2), True)
            if len(self.fitas) < 10 and rnd.random() < 0.03:
                self.soltar_fita(rnd.random() < 0.5)
        for c in self.confetes:
            limite = 2.3 if c[12] else 1.5
            c[2] *= 0.97
            c[3] = min(limite, c[3] * 0.97 + 0.09)
            c[0] += c[2] + math.sin(t * 2.2 + c[13]) * 0.7 * min(1, c[3] + 1)
            c[1] += c[3]
            c[4] += c[5]
            c[6] += c[7]
        self.confetes = [c for c in self.confetes if c[1] < ALTURA + 12]
        for f in self.fitas:
            f[1] += f[2]
            f[0] += math.sin(t * 1.3 + f[3]) * 0.4
        self.fitas = [f for f in self.fitas if f[1] - f[6] * 8 < ALTURA]

    # ---- desenho
    def pose(self):
        """Altura da taça (0 a 1), altura do pulo e o índice do quadro do jogador."""
        t = self.t
        if t < T_ERGUER:
            alt, pulo = 0.0, 0.0
        elif t < T_ERGUER + DUR_ERGUER:
            k = (t - T_ERGUER) / DUR_ERGUER
            alt, pulo = 0.9 * (k * k * (3 - 2 * k)), 0.0
        else:
            fase = ((t - T_ERGUER - DUR_ERGUER) / 0.7) % 1
            alt, pulo = 0.9 + 0.1 * math.sin(math.pi * fase), 11 * math.sin(math.pi * fase)
        indice = min(range(len(self.quadros)), key=lambda i: abs(self.quadros[i][0] - alt))
        return indice, pulo

    def desenhar(self, tela):
        t = self.t
        tela.blit(self.ceu, (0, 0))
        self.desenhar_fogos(tela)
        tela.blit(self.estadio, (0, 140))

        excit = self.excitacao()
        x_ola = ((t - T_FESTA - 3) * 300) % 1600 - 200 if t > T_FESTA + 3 else -999
        for b in self.torcida:
            onda = math.exp(-((b["x"] - x_ola) / 80) ** 2)
            cima = onda > 0.35 or (math.sin(t * 2.1 + b["fase"] * 2.3) + 1) / 2 < excit
            dy = round(max(0.0, math.sin(t * 9 + b["fase"])) * 2.6 * excit + 3 * onda)
            tela.blit(b["img"][cima], (b["pos"][0], b["pos"][1] - dy))
        tela.blit(self.teto, (0, 0))
        self.desenhar_bandeiras(tela)
        for x, y, idade in self.flashes:
            img = self.flash[min(2, idade // 2)]
            tela.blit(img, (x - 14, y - 14), special_flags=pygame.BLEND_RGB_ADD)
            if idade < 2:
                pygame.draw.line(tela, BRANCO, (x - 5, y), (x + 5, y))
                pygame.draw.line(tela, BRANCO, (x, y - 5), (x, y + 5))
        desloc = int(t * 50) % 400
        tela.blit(self.led, (-desloc, 345))
        tela.blit(self.led, (LARGURA - desloc, 345))

        # refletores: piscam ao acender, primeiro o da esquerda, depois o da direita
        esq = t >= T_LUZ_ESQ and not (T_LUZ_ESQ + 0.05 < t < T_LUZ_ESQ + 0.1)
        dir_ = t >= T_LUZ_DIR and not (T_LUZ_DIR + 0.05 < t < T_LUZ_DIR + 0.1)
        if esq and dir_:
            tela.blit(self.luzes, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        elif esq or dir_:
            tela.blit(self.luz_esq if esq else self.luz_dir, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        if t < T_LUZ_DIR + 0.1:
            escuridao = 205 - 85 * esq - 85 * dir_
        else:
            escuridao = int(lerp(35, 0, min(1, (t - T_LUZ_DIR - 0.1) / 0.35)))
        if escuridao > 0:
            self.escuro.set_alpha(escuridao)
            tela.blit(self.escuro, (0, 0))
        tela.blit(self.halo, (400 - 200, 330 - 220), special_flags=pygame.BLEND_RGB_ADD)

        self.desenhar_fitas(tela, False)
        self.desenhar_confetes(tela, False)
        tela.blit(self.palco, self.palco_pos)
        indice, pulo = self.pose()
        _, img, pes, base_taca = self.quadros[indice]
        largura_sombra = round(lerp(86, 60, pulo / 11))
        sombra = pygame.transform.smoothscale(self.sombra, (largura_sombra, round(largura_sombra * 0.2)))
        tela.blit(sombra, sombra.get_rect(center=(PES_CRAQUE[0], PES_CRAQUE[1] + 1)))
        x0, y0 = PES_CRAQUE[0] - pes[0], PES_CRAQUE[1] - pes[1] - pulo
        tela.blit(img, (round(x0), round(y0)))
        self.desenhar_brilhos(tela, x0 + base_taca[0], y0 + base_taca[1])
        self.desenhar_confetes(tela, True)
        self.desenhar_fitas(tela, True)

        if T_FESTA <= t < T_FESTA + 0.3:  # clarão quando o título pousa
            self.branco.set_alpha(int(70 * (1 - (t - T_FESTA) / 0.3)))
            tela.blit(self.branco, (0, 0))
        self.desenhar_interface(tela)

    def desenhar_fogos(self, tela):
        for x, y, vx, vy, _, cor, rastro in self.foguetes:
            for i, (rx, ry) in enumerate(rastro):
                pygame.draw.circle(tela, lerp_cor(CEU_NOITE, (255, 220, 150), i / len(rastro)), (rx, ry), 1)
            pygame.draw.circle(tela, (255, 245, 220), (x, y), 2)
        for x, y, idade in self.claroes:
            img = self.clarao[min(3, idade // 6)]
            tela.blit(img, img.get_rect(center=(x, y)), special_flags=pygame.BLEND_RGB_ADD)
        quadro = self.quadro
        for i, (x, y, vx, vy, vida, vida_max, cor, brilha) in enumerate(self.faiscas):
            k = vida / vida_max
            if brilha and k < 0.5 and (quadro + i) % 3 == 0:
                continue
            idade = vida_max - vida
            c = lerp_cor(BRANCO, cor, min(1, idade / 8)) if idade < 8 else lerp_cor(CEU_NOITE, cor, min(1, k * 2.2))
            pygame.draw.line(tela, c, (x - vx * 3.5, y - vy * 3.5), (x, y), 3 if k > 0.55 else (2 if k > 0.25 else 1))
            if k > 0.3:
                pygame.draw.circle(tela, lerp_cor(c, BRANCO, 0.5), (x, y), 1.5)

    def desenhar_bandeiras(self, tela):
        t = self.t
        for i, (mx, my, mastro, (w, h), sentido, listras) in enumerate(BANDEIRAS):
            topo = my - mastro
            pygame.draw.line(tela, (120, 110, 100), (mx, my), (mx, topo - 2), 2)
            fatias = 7
            pontos = []
            for j in range(fatias + 1):
                k = j / fatias
                fase = t * 5 + i * 1.3 - j * 0.9
                pontos.append((mx + sentido * w * k, topo + math.sin(fase) * 4 * k, 0.72 + 0.22 * math.cos(fase)))
            for j in range(fatias):
                (x1, y1, l1), (x2, y2, l2) = pontos[j], pontos[j + 1]
                acumulado = 0.0
                for cor, fracao in listras:
                    a, b = acumulado * h, (acumulado + fracao) * h
                    acumulado += fracao
                    c = lerp_cor((10, 12, 30), cor, (l1 + l2) / 2 * 0.62)
                    pygame.draw.polygon(tela, c, [(x1, y1 + a), (x2, y2 + a), (x2, y2 + b), (x1, y1 + b)])

    def desenhar_confetes(self, tela, frente):
        for x, y, _, _, ang, _, giro, _, w, h, cor, verso, camada, _ in self.confetes:
            if camada != frente:
                continue
            c = math.cos(giro)
            hh = h / 2 * abs(c)
            hw = w / 2
            if not frente:
                pygame.draw.rect(tela, cor if c > 0 else verso, (x - hw, y - hh, w, max(1, hh * 2)))
                continue
            ca, sa = math.cos(ang), math.sin(ang)
            ax, ay, bx, by = hw * ca, hw * sa, hh * sa, hh * ca
            pygame.draw.polygon(tela, cor if c > 0 else verso,
                                [(x - ax + bx, y - ay - by), (x + ax + bx, y + ay - by),
                                 (x + ax - bx, y + ay + by), (x - ax - bx, y - ay + by)])

    def desenhar_fitas(self, tela, frente):
        t = self.t
        for x, y, _, fase, cor, camada, n, largura in self.fitas:
            if camada != frente:
                continue
            escura = lerp_cor(cor, (0, 0, 0), 0.45)
            anterior = None
            for i in range(n):
                px = x + 8 * math.sin(t * 2.2 + fase + i * 0.65)
                py = y - i * 8
                torcao = math.cos(t * 3 + fase * 2 + i * 0.55)
                meia = largura * abs(torcao) + 0.6
                if anterior:
                    ax, ay, am, ac = anterior
                    pygame.draw.polygon(tela, cor if torcao > 0 else escura,
                                        [(ax - am, ay), (ax + am, ay), (px + meia, py), (px - meia, py)])
                anterior = (px, py, meia, torcao)

    def desenhar_brilhos(self, tela, bx, by):
        """Faíscas que piscam na taça."""
        t = self.t
        if t < T_ERGUER + DUR_ERGUER:
            return
        e = ESCALA_CRAQUE
        e *= ESCALA_TACA
        for i, (dx, dy) in enumerate(((-26, -88), (-15, -66), (39, -80), (-3, -31), (20, -86))):
            local = (t * 0.8 + i * 0.47) % 1.6
            if local > 0.4:
                continue
            k = math.sin(math.pi * local / 0.4)
            x, y = bx + dx * e, by + dy * e
            tela.blit(self.flash[0 if k > 0.6 else 1], (x - 14, y - 14), special_flags=pygame.BLEND_RGB_ADD)
            r = 3 + 8 * k
            pygame.draw.line(tela, (255, 252, 230), (x - r, y), (x + r, y), 2 if k > 0.6 else 1)
            pygame.draw.line(tela, (255, 252, 230), (x, y - r), (x, y + r), 2 if k > 0.6 else 1)

    def desenhar_interface(self, tela):
        t = self.t
        # selo de transmissão
        tela.blit(self.ao_vivo, (12, 10))
        if int(t * 2) % 2 == 0:
            pygame.draw.circle(tela, BRANCO, (21, 19), 3)

        # título: entra grande e pousa; depois um brilho passa pelas letras de tempos em tempos
        inicio = T_FESTA - DUR_TITULO
        if t >= inicio:
            k = min(1.0, (t - inicio) / DUR_TITULO)
            c1, c3 = 1.70158, 2.70158
            escala = 1 + 0.9 * (1 - (1 + c3 * (k - 1) ** 3 + c1 * (k - 1) ** 2))
            img = self.titulo
            if k < 1:
                tam = (round(img.get_width() * escala), round(img.get_height() * escala))
                img = pygame.transform.smoothscale(img, tam)
                img.set_alpha(int(255 * min(1, k * 3)))
            tela.blit(img, img.get_rect(center=(400, 54)))
            ciclo = (t - T_FESTA - 0.4) % 4.0
            if t > T_FESTA + 0.4 and ciclo < 0.7:
                self.desenhar_reflexo_titulo(tela, ciclo / 0.7)

        if t >= T_SUBTITULO:
            k = min(1.0, (t - T_SUBTITULO) / 0.4)
            img = self.subtitulo
            img.set_alpha(int(255 * k))
            tela.blit(img, img.get_rect(center=(400, 106 + round(8 * (1 - k) ** 2))))

        alfa = int(255 * min(1, t / 0.35))
        x_esc = LARGURA - 16 - self.botao_esc.get_width()
        for img, pos in ((self.botao_r, (16, ALTURA - 56)), (self.botao_esc, (x_esc, ALTURA - 56))):
            img.set_alpha(alfa)
            tela.blit(img, pos)

    def desenhar_reflexo_titulo(self, tela, k):
        mascara = self.titulo_mascara
        w, h = mascara.get_size()
        faixa = pygame.Surface((w, h), pygame.SRCALPHA)
        x = lerp(-120, w + 60, k)
        pygame.draw.polygon(faixa, (255, 255, 255, 150), [(x, 0), (x + 46, 0), (x + 16, h), (x - 30, h)])
        brilho = mascara.copy()
        brilho.blit(faixa, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        r = self.titulo.get_rect(center=(400, 54))
        tela.blit(brilho, (r.x + 14, r.y + 14))


# ---------------------------------------------------------------- síntese dos sons
# Cada função devolve uma lista de amostras entre -1 e 1.
def silencio(dur):
    return [0.0] * int(TAXA * dur)


def envelope(amostras, ataque=0.01, queda=0.05):
    """Suaviza o começo e o fim, para o som não estalar."""
    n = len(amostras)
    na, nq = max(1, int(TAXA * ataque)), max(1, int(TAXA * queda))
    return [v * min(1.0, i / na, (n - 1 - i) / nq) for i, v in enumerate(amostras)]


def tom(dur, f_ini, f_fim=None, harmonicos=(1.0,)):
    """Tom que desliza de f_ini até f_fim; harmonicos são os pesos de cada múltiplo."""
    f_fim = f_ini if f_fim is None else f_fim
    n = int(TAXA * dur)
    total = sum(harmonicos)
    fase, saida = 0.0, []
    for i in range(n):
        fase += 2 * math.pi * lerp(f_ini, f_fim, i / n) / TAXA
        saida.append(sum(a * math.sin(fase * k) for k, a in enumerate(harmonicos, 1)) / total)
    return saida


def ruido_torcida(dur, rnd):
    """Ruído abafado, na faixa das vozes, que lembra uma multidão."""
    grave = medio = base = 0.0
    saida = []
    for _ in range(int(TAXA * dur)):
        medio += 0.3 * (rnd.uniform(-1, 1) - medio)  # corta os agudos
        grave += 0.3 * (medio - grave)
        base += 0.06 * (grave - base)  # o que sobra abaixo disso é retirado
        saida.append((grave - base) * 3.5)
    return saida


def misturar(*camadas):
    """Soma camadas (amostras, ganho, início em segundos)."""
    n = max(int(TAXA * ini) + len(a) for a, _, ini in camadas)
    saida = [0.0] * n
    for amostras, ganho, ini in camadas:
        d = int(TAXA * ini)
        for i, v in enumerate(amostras):
            saida[d + i] += v * ganho
    return saida


def som_apito(rnd):
    n = int(TAXA * 0.6)
    fase, saida = 0.0, []
    for i in range(n):
        trinado = math.sin(2 * math.pi * 38 * i / TAXA)  # a bolinha girando dentro do apito
        fase += 2 * math.pi * (2900 + 110 * trinado) / TAXA
        saida.append((math.sin(fase) * 0.8 + rnd.uniform(-0.08, 0.08)) * (0.75 + 0.25 * trinado))
    return envelope(saida, 0.015, 0.07)


def som_chute(rnd):
    corpo = [v * math.exp(-i / (TAXA * 0.06)) for i, v in enumerate(tom(0.25, 170, 45))]
    estalo = [rnd.uniform(-1, 1) * math.exp(-i / (TAXA * 0.008)) for i in range(int(TAXA * 0.05))]
    return envelope(misturar((corpo, 0.9, 0), (estalo, 0.4, 0)), 0.002, 0.04)


def som_gol(rnd):
    camadas = [(envelope(ruido_torcida(2.6, rnd), 0.35, 1.0), 0.8, 0)]
    for f in (330, 415, 494, 392, 523):  # gritos subindo
        grito = tom(2.0, f * 0.85, f * rnd.uniform(1.05, 1.15), (1.0, 0.5, 0.3))
        camadas.append((envelope(grito, 0.3, 0.9), 0.07, rnd.uniform(0, 0.15)))
    for i, f in enumerate((523, 659, 784, 1047)):  # corneta da comemoração
        nota = tom(0.45 if i == 3 else 0.14, f, f, (1.0, 0.6, 0.35, 0.2))
        camadas.append((envelope(nota, 0.01, 0.05), 0.3, i * 0.14))
    return misturar(*camadas)


def som_lamento(rnd):
    camadas = [(envelope(ruido_torcida(1.8, rnd), 0.15, 1.1), 0.45, 0)]
    for f in (220, 262, 294, 330):  # "uuuuh" descendo
        voz = tom(1.5, f * rnd.uniform(0.98, 1.02), f * 0.62, (1.0, 0.45, 0.15))
        camadas.append((envelope(voz, 0.18, 0.8), 0.17, rnd.uniform(0, 0.1)))
    return misturar(*camadas)


def som_item(rnd):
    return misturar(*[(envelope(tom(0.12, f, f, (1.0, 0.3)), 0.005, 0.06), 0.7, i * 0.08)
                      for i, f in enumerate((660, 880, 1320))])


def som_vida(rnd):
    return envelope(tom(0.38, 420, 130, (1.0, 0.0, 0.45, 0.0, 0.25)), 0.005, 0.12)


def som_derrota(rnd):
    # começa depois do som da última vida perdida, que acontece no mesmo instante
    saida = silencio(0.45)
    for f, dur in ((392, 0.35), (370, 0.35), (349, 0.35), (311, 1.0)):
        saida += envelope(tom(dur, f, f * 0.96, (1.0, 0.55, 0.3, 0.15)), 0.04, 0.15)
    return saida


def som_torcida(rnd):
    """Trecho de 4 s que emenda no próprio começo, para tocar em repetição."""
    dur, emenda = 4.0, int(TAXA * 0.5)
    bruto = ruido_torcida(dur + 0.5, rnd)
    laco = bruto[:int(TAXA * dur)]
    for i in range(emenda):
        k = i / emenda
        laco[i] = laco[i] * k + bruto[len(laco) + i] * (1 - k)
    return [v * (0.85 + 0.15 * math.sin(2 * math.pi * 3 * i / len(laco))) for i, v in enumerate(laco)]


def tabela_onda(harmonicos, n=2048):
    """Um ciclo de onda com os harmônicos pedidos, para ler rápido em qualquer frequência."""
    total = sum(harmonicos)
    return [sum(a * math.sin(2 * math.pi * k * i / n) for k, a in enumerate(harmonicos, 1)) / total
            for i in range(n)]


def nota_tabela(tabela, freq, dur, desvio):
    """Lê a tabela na frequência pedida; desvio é a fase extra acumulada (ataque e vibrato)."""
    k = len(tabela) * freq / TAXA
    m = len(tabela) - 1
    return [tabela[int(k * (i + d)) & m] for i, d in zip(range(int(TAXA * dur)), desvio)]


def som_vitoria(rnd):
    """Fanfarra de metais com tímpanos, prato, fogos e a torcida explodindo, com uns 5 s."""
    metal = tabela_onda((1, 0.85, 0.7, 0.55, 0.42, 0.32, 0.24, 0.17, 0.12, 0.08))
    desvio, acc = [], 0.0  # os metais atacam um pouco abaixo da nota e depois ganham vibrato
    for i in range(int(TAXA * 2.4)):
        tt = i / TAXA
        acc += -0.025 * math.exp(-tt / 0.03) + 0.004 * math.sin(2 * math.pi * 5.2 * tt) * min(1, tt / 0.4)
        desvio.append(acc)

    def nota(f, dur, queda=None):
        return envelope(nota_tabela(metal, f, dur, desvio), 0.02, queda or min(0.1, dur * 0.4))

    def timpano(f):
        fase, saida = 0.0, []
        for i in range(int(TAXA * 0.7)):
            tt = i / TAXA
            fase += 2 * math.pi * f * (1 + 0.3 * math.exp(-tt / 0.02)) / TAXA
            saida.append((math.sin(fase) + 0.4 * rnd.uniform(-1, 1) * math.exp(-tt / 0.01)) * math.exp(-tt / 0.25))
        return saida

    def estouro():
        fase, saida = 0.0, []
        for i in range(int(TAXA * 0.9)):
            tt = i / TAXA
            fase += 2 * math.pi * (62 - 28 * min(1, tt / 0.3)) / TAXA
            saida.append(math.sin(fase) * math.exp(-tt / 0.16) + rnd.uniform(-1, 1) * 0.5 * math.exp(-tt / 0.012))
        for _ in range(26):  # estalos das faíscas
            ini = int(TAXA * rnd.uniform(0.15, 0.8))
            forca = rnd.uniform(0.15, 0.4)
            for j in range(min(110, len(saida) - ini)):
                saida[ini + j] += rnd.uniform(-1, 1) * forca * math.exp(-j / 22)
        return saida

    LA4, SI4, DO5, RE5, FA5, LA5, RE4, FA4, RE3 = 440, 493.9, 554.4, 587.3, 740.0, 880.0, 293.7, 370.0, 146.8
    rufar = [math.sin(2 * math.pi * 73.4 * i / TAXA) * (0.55 + 0.45 * math.sin(2 * math.pi * 17 * i / TAXA))
             * (i / (TAXA * 0.6)) ** 1.5 for i in range(int(TAXA * 0.6))]
    torcida_antes = ruido_torcida(1.7, rnd)
    torcida_antes = [v * (i / len(torcida_antes)) ** 2 for i, v in enumerate(torcida_antes)]
    explosao = ruido_torcida(3.8, rnd)
    n = len(explosao)
    explosao = [v * min(1, i / (TAXA * 0.15), (n - i) / (TAXA * 0.8)) * (0.45 + 0.55 * math.exp(-i / (TAXA * 1.2)))
                for i, v in enumerate(explosao)]
    ruido = [rnd.uniform(-1, 1) for _ in range(int(TAXA * 2.2))]
    prato = [(a - b) * math.exp(-i / (TAXA * 0.7)) for i, (a, b) in enumerate(zip(ruido[1:], ruido))]

    camadas = [(rufar, 0.5, 0), (torcida_antes, 0.25, 0)]
    camadas += [(nota(LA4, 0.1), 0.5, ini) for ini in (0.25, 0.37, 0.49)]
    camadas += [(nota(f, 0.42), g, 0.61) for f, g in ((RE5, 0.42), (LA4, 0.25), (FA4, 0.25), (RE4, 0.25))]
    camadas += [(timpano(73.4), 0.7, 0.61)]
    camadas += [(nota(f, 0.1), 0.5, ini) for f, ini in ((LA4, 1.05), (SI4, 1.17), (DO5, 1.29))]
    camadas += [(nota(RE5, 0.22), 0.5, 1.41)]
    # acorde final, junto com o título: prato, tímpano, o primeiro estouro e a torcida explodindo
    camadas += [(nota(f, 2.3, 0.9), g, 1.65) for f, g in ((LA5, 0.4), (FA5, 0.28), (RE5, 0.28), (LA4, 0.2),
                                                           (RE4, 0.24), (RE3, 0.3))]
    camadas += [(timpano(55), 0.8, 1.65), (prato, 0.22, 1.65), (explosao, 1.0, 1.55)]
    camadas += [(estouro(), 0.55, ini) for ini in (1.65, 2.4, 3.2)]
    return misturar(*camadas)


class Som:
    """Carrega e toca os sons. Sem dispositivo de áudio, todos os métodos viram nada."""

    GERADORES = {"apito": (som_apito, VOLUME_APITO), "chute": (som_chute, VOLUME_CHUTE),
                 "gol": (som_gol, VOLUME_GOL), "lamento": (som_lamento, VOLUME_LAMENTO),
                 "item": (som_item, VOLUME_ITEM), "vida": (som_vida, VOLUME_VIDA),
                 "derrota": (som_derrota, VOLUME_DERROTA), "torcida": (som_torcida, VOLUME_TORCIDA),
                 "vitoria": (som_vitoria, VOLUME_VITORIA)}

    def __init__(self):
        self.ligado = True
        self.sons = {}
        self.canal_torcida = None
        try:
            pygame.mixer.quit()
            pygame.mixer.init(TAXA, -16, 1, 512, allowedchanges=0)  # 16 bits, mono
            pygame.mixer.set_reserved(1)  # o canal 0 fica só para a torcida
            self.canal_torcida = pygame.mixer.Channel(0)
            rnd = random.Random(11)  # sorteio próprio, para não interferir no do jogo
            for nome, (gerar, volume) in self.GERADORES.items():
                som = self.carregar_arquivo(nome) or self.criar(gerar(rnd))
                som.set_volume(volume)
                self.sons[nome] = som
        except (pygame.error, NotImplementedError):
            self.sons = {}

    @staticmethod
    def carregar_arquivo(nome):
        for ext in EXTENSOES_SOM:
            caminho = os.path.join(PASTA_SONS, nome + ext)
            if os.path.isfile(caminho):
                try:
                    return pygame.mixer.Sound(caminho)
                except pygame.error:
                    pass  # arquivo com problema: tenta o próximo ou usa o som gerado
        return None

    @staticmethod
    def criar(amostras):
        ganho = 0.9 / max(map(abs, amostras))  # mesmo pico em todos, sem distorcer
        dados = array.array("h", (int(v * ganho * 32767) for v in amostras))
        return pygame.mixer.Sound(buffer=dados.tobytes())

    def tocar(self, nome):
        if nome in self.sons:
            self.sons[nome].play()

    def iniciar_torcida(self):
        if "torcida" in self.sons:
            self.canal_torcida.play(self.sons["torcida"], loops=-1, fade_ms=600)

    def parar_torcida(self):
        if "torcida" in self.sons:
            self.canal_torcida.fadeout(600)

    def parar_tudo(self):
        if self.sons:
            pygame.mixer.stop()

    def alternar(self):
        """Liga ou desliga pelo volume, assim a torcida volta de onde estava."""
        self.ligado = not self.ligado
        for nome, som in self.sons.items():
            som.set_volume(self.GERADORES[nome][1] if self.ligado else 0)


# ---------------------------------------------------------------- loop principal
def main():
    pygame.init()
    tela = pygame.display.set_mode((LARGURA, ALTURA))
    pygame.display.set_caption("Da Várzea à Copa")
    relogio = pygame.time.Clock()
    som = Som()

    fundo_menu = fundo_barro()
    fundo_vice = gradiente((25, 30, 50), (60, 65, 85))
    fundo_derrota = fundo_quarto()
    tela_campeao = TelaCampeao()
    imagens_copa = carregar_imagens_copa()

    estado = "menu"
    fase = None
    copa = None
    entrevista = None
    motivo_derrota = None
    t = 0.0
    inicio_derrota = 0.0

    while True:
        t += 1 / FPS
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                return
            if evento.type == pygame.MOUSEMOTION and estado == "entrevista":
                entrevista.atualizar_hover(evento.pos)
                continue
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1 and estado == "entrevista":
                entrevista.clicar(evento.pos)
                continue
            if evento.type != pygame.KEYDOWN:
                continue
            if evento.key == pygame.K_ESCAPE:
                pygame.quit()
                return
            if evento.key == pygame.K_m:
                som.alternar()
                continue
            if estado == "derrota" and t - inicio_derrota < 1:
                continue  # no primeiro segundo da derrota, só ESC funciona
            if estado == "entrevista":
                if evento.key in (pygame.K_UP, pygame.K_w):
                    entrevista.mover_selecao(-1)
                elif evento.key in (pygame.K_DOWN, pygame.K_s):
                    entrevista.mover_selecao(1)
                elif evento.key in (pygame.K_1, pygame.K_KP1):
                    entrevista.escolher_indice(0)
                elif evento.key in (pygame.K_2, pygame.K_KP2):
                    entrevista.escolher_indice(1)
                elif evento.key in (pygame.K_3, pygame.K_KP3):
                    entrevista.escolher_indice(2)
                elif evento.key in (pygame.K_SPACE, pygame.K_RETURN):
                    entrevista.confirmar()
                continue
            if evento.key == pygame.K_SPACE:
                if estado == "menu":
                    fase, estado = Fase(1), "fase"
                    motivo_derrota = None
                    som.tocar("apito")
                elif estado == "trans1":
                    fase, estado = Fase(2), "fase"
                    som.tocar("apito")
                elif estado == "trans2":
                    fase, estado = Fase(3), "fase"
                    som.tocar("apito")
                elif estado == "trans3":
                    copa, entrevista, estado = CopaPenaltis(imagens_copa), EntrevistaCopa(), "copa"
                    motivo_derrota = None
                    som.tocar("apito")
                    som.iniciar_torcida()
                elif estado == "copa":
                    copa.espaco()
                elif estado == "trans_copa":
                    entrevista.iniciar_coletiva(copa)
                    estado = "entrevista"
            elif evento.key == pygame.K_r and estado in ("campeao", "vice", "derrota"):
                estado, fase, copa, entrevista, motivo_derrota = "menu", None, None, None, None
                som.parar_tudo()

        # atualização
        if estado == "fase":
            vidas_antes = fase.vidas
            pegou = fase.atualizar(pygame.key.get_pressed())
            if fase.vidas < vidas_antes:
                som.tocar("vida")
            if fase.vidas == 0:
                motivo_derrota = None
                estado, inicio_derrota = "derrota", t
                som.tocar("derrota")
            elif pegou:
                estado = f"trans{fase.numero}"
                som.tocar("item")
        elif estado == "copa":
            fim = copa.atualizar()
            for nome in copa.eventos:  # chute, gol ou lamento, cada um uma vez
                som.tocar(nome)
            copa.eventos.clear()
            if fim:
                som.parar_torcida()
                if fim == "classificado" and not copa.final:
                    estado = "trans_copa"
                elif fim == "classificado":
                    estado = "campeao"
                    tela_campeao.iniciar()
                    som.tocar("vitoria")
                elif copa.final:
                    estado = "vice"
                else:  # caiu nas quartas ou na semifinal
                    motivo_derrota = None
                    estado, inicio_derrota = "derrota", t
                    som.tocar("derrota")
        elif estado == "entrevista":
            entrevista.atualizar()
            if entrevista.concluida:
                if entrevista.eliminado:
                    motivo_derrota = entrevista.motivo_derrota
                    estado, inicio_derrota = "derrota", t
                    som.tocar("derrota")
                else:
                    copa.iniciar_fase(copa.fase + 1, entrevista.efeitos_ativos())
                    estado = "copa"
                    som.tocar("apito")
                    som.iniciar_torcida()
        elif estado == "campeao":
            tela_campeao.atualizar()

        # desenho
        if estado == "menu":
            desenhar_menu(tela, fundo_menu, t)
        elif estado == "fase":
            fase.desenhar(tela, t)
        elif estado in ("trans1", "trans2", "trans3"):
            fase.desenhar(tela, t)
            desenhar_transicao(tela, fase.numero, t)
        elif estado == "copa":
            copa.desenhar(tela)
        elif estado == "trans_copa":
            copa.desenhar(tela)
            desenhar_transicao_copa(tela, copa, t)
        elif estado == "entrevista":
            entrevista.desenhar(tela, t)
        elif estado == "campeao":
            tela_campeao.desenhar(tela)
        elif estado == "vice":
            desenhar_vice(tela, fundo_vice)
        elif estado == "derrota":
            desenhar_derrota(tela, fundo_derrota, t, t - inicio_derrota >= 1, motivo=motivo_derrota)

        pygame.display.flip()
        relogio.tick(FPS)


if __name__ == "__main__":
    main()