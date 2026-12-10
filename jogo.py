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
VOLUME_TORCIDA = 0.15  # torcida de fundo no pênalti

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
VISUAL_GOLEIRO = {"camisa": (255, 120, 0), "calcao": PRETO, "meia": (255, 120, 0), "pe": PRETO, "luvas": BRANCO}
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


def desenhar_bola(tela, x, y, r):
    r = max(3, round(r))
    pygame.draw.circle(tela, BRANCO, (round(x), round(y)), r)
    pygame.draw.circle(tela, PRETO, (round(x), round(y)), max(2, r // 3))
    pygame.draw.circle(tela, PRETO, (round(x), round(y)), r, 1)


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


def desenhar_seta(tela, origem, ang_graus, comp, cor):
    a = math.radians(ang_graus)
    dx, dy = math.sin(a), -math.cos(a)
    fim = (origem[0] + dx * comp, origem[1] + dy * comp)
    pygame.draw.line(tela, cor, origem, fim, 6)
    px, py = -dy, dx
    ponta = [(fim[0] + dx * 20, fim[1] + dy * 20),
             (fim[0] + px * 12, fim[1] + py * 12),
             (fim[0] - px * 12, fim[1] - py * 12)]
    pygame.draw.polygon(tela, cor, ponta)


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


def fundo_estadio():
    s = pygame.Surface((LARGURA, ALTURA))
    s.fill((20, 25, 45))
    pygame.draw.rect(s, (45, 45, 60), (0, 40, LARGURA, 170))
    rnd = random.Random(7)
    torcida = [AMARELO, AMARELO, VERDE, VERDE, AZUL, BRANCO, (255, 120, 0), (200, 30, 30)]
    for _ in range(1500):
        pygame.draw.circle(s, rnd.choice(torcida), (rnd.randint(0, LARGURA), rnd.randint(46, 205)), 3)
    for i, y in enumerate(range(200, ALTURA, 40)):
        pygame.draw.rect(s, (40, 150, 60) if i % 2 == 0 else (50, 165, 70), (0, y, LARGURA, 40))
    pygame.draw.line(s, BRANCO, (0, 250), (LARGURA, 250), 3)
    pygame.draw.polygon(s, BRANCO, [(130, 250), (670, 250), (760, 420), (40, 420)], 3)
    pygame.draw.polygon(s, BRANCO, [(220, 250), (580, 250), (610, 310), (190, 310)], 3)
    for x in (60, 740):  # refletores
        pygame.draw.circle(s, (255, 255, 220), (x, 20), 14)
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
                self.invencivel = 90  # também impede que o mesmo contato tire outra vida
                self.aviso = 90
                self.vidas -= 1
                self.destaque = 60

        ix, iy = self.item
        return self.rect().colliderect(pygame.Rect(ix - 18, iy - 18, 36, 36))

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

        pessoas = [(r[1], r[0], self.visual_rival, 1.0) for r in self.rivais]
        pessoas.append((self.guarda[1], self.guarda[0], self.visual_rival, ESCALA_GUARDA))
        if self.invencivel == 0 or (self.invencivel // 6) % 2 == 0:
            pessoas.append((self.y, self.x, VISUAL_JOGADOR[self.numero], 1.0))
        for y, x, v, s in sorted(pessoas, key=lambda p: p[0]):
            desenhar_pessoa(tela, x, y, v, s)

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


# ---------------------------------------------------------------- etapa 4: pênalti
class Penalti:
    GOL = pygame.Rect(250, 110, 300, 140)
    BOLA = (400, 500)
    GOLEIRO_Y = 208

    def __init__(self):
        self.fundo = fundo_estadio()
        self.estado = "mirar"  # mirar -> forca -> chute -> resultado
        self.tempo = 0.0
        self.t_forca = 0.0
        self.angulo = 0.0
        self.forca = 0.0
        self.p = 0.0
        self.timer = 0
        self.alvo = self.BOLA
        self.resultado = None
        self.msg = ""
        self.kx0 = 400
        self.goleiro_destino = 400
        self.goleiro_rot = 0

    def espaco(self):
        if self.estado == "mirar":
            self.estado = "forca"
            self.t_forca = 0
        elif self.estado == "forca":
            self.chutar()

    def chutar(self):
        f = self.forca
        ax = 400 + math.tan(math.radians(self.angulo)) * 300
        ay = 70 if f > 90 else 245 - f / 90 * 120
        self.alvo = (ax, ay)

        zona_bola = 0 if ax < 350 else (2 if ax > 450 else 1)
        zona_goleiro = random.choice([0, 0, 1, 2, 2])
        destino = [300, 400, 500][zona_goleiro]
        self.kx0 = 400 + math.sin(self.tempo * 1.5) * 18

        if f > 90:
            res, msg = "fora", "POR CIMA DO GOL!"
        elif 240 <= ax <= 254 or 546 <= ax <= 560:
            res, msg = "fora", "NA TRAVE!"
        elif ax < 250 or ax > 550:
            res, msg = "fora", "PRA FORA!"
        elif f < 30:
            res, msg = "defesa", "FRACO DEMAIS... DEFENDEU!"
        elif zona_bola == zona_goleiro and f < 75:
            res, msg = "defesa", "O GOLEIRO DEFENDEU!"
        else:
            res, msg = "gol", "GOOOOOL!"

        if res == "defesa":
            if abs(ax - 400) < 50:
                destino, self.goleiro_rot = ax, 0
            else:
                lado = -1 if ax < 400 else 1
                destino, self.goleiro_rot = ax - lado * 30, -lado * 70
        else:
            self.goleiro_rot = 0 if zona_goleiro == 1 else (70 if zona_goleiro == 0 else -70)
        self.goleiro_destino = destino
        self.resultado, self.msg = res, msg
        self.estado = "chute"
        self.p = 0

    def atualizar(self):
        self.tempo += 1 / FPS
        if self.estado == "mirar":
            self.angulo = math.sin(self.tempo * 2.2) * 45
        elif self.estado == "forca":
            self.t_forca += 1 / FPS
            self.forca = (1 - math.cos(self.t_forca * 3.5)) / 2 * 100
        elif self.estado == "chute":
            self.p = min(1, self.p + 1 / 40)
            if self.p >= 1:
                self.estado = "resultado"
                self.timer = 150
        elif self.estado == "resultado":
            self.timer -= 1
            if self.timer <= 0:
                return "campeao" if self.resultado == "gol" else "vice"
        return None

    def pos_bola(self):
        ax, ay = self.alvo
        if self.estado in ("mirar", "forca"):
            return self.BOLA[0], self.BOLA[1], 12
        if self.estado == "chute":
            p = self.p
            x = lerp(self.BOLA[0], ax, p)
            y = lerp(self.BOLA[1], ay, p) - math.sin(p * math.pi) * 40
            return x, y, 12 - 5 * p
        if self.resultado == "defesa":  # rebote
            q = min(1, (150 - self.timer) / 40)
            rx = ax + (-60 if ax < 400 else 60)
            return lerp(ax, rx, q), lerp(ay, 330, q) - math.sin(q * math.pi) * 30, 7 + 2 * q
        return ax, ay, 7

    def desenhar_goleiro(self, tela):
        if self.estado in ("mirar", "forca"):
            kx, rot, dy = 400 + math.sin(self.tempo * 1.5) * 18, 0, 0
        else:
            k = min(1, self.p * 1.3) if self.estado == "chute" else 1
            kx = lerp(self.kx0, self.goleiro_destino, k)
            rot = self.goleiro_rot * k
            dy = k * 15 if rot else -math.sin(k * math.pi) * 12
        surf = pygame.Surface((120, 120), pygame.SRCALPHA)
        desenhar_pessoa(surf, 60, 60, VISUAL_GOLEIRO, 1.3, bracos_cima=True)
        if rot:
            surf = pygame.transform.rotate(surf, rot)
        tela.blit(surf, surf.get_rect(center=(kx, self.GOLEIRO_Y + dy)))

    def desenhar(self, tela, t):
        tela.blit(self.fundo, (0, 0))

        # gol: rede + traves
        g = self.GOL
        rede = pygame.Surface(g.size, pygame.SRCALPHA)
        rede.fill((255, 255, 255, 35))
        tela.blit(rede, g.topleft)
        for x in range(g.left, g.right + 1, 15):
            pygame.draw.line(tela, (210, 210, 220), (x, g.top), (x, g.bottom), 1)
        for y in range(g.top, g.bottom + 1, 15):
            pygame.draw.line(tela, (210, 210, 220), (g.left, y), (g.right, y), 1)
        pygame.draw.rect(tela, BRANCO, (g.left - 6, g.top - 6, 6, g.height + 6))
        pygame.draw.rect(tela, BRANCO, (g.right, g.top - 6, 6, g.height + 6))
        pygame.draw.rect(tela, BRANCO, (g.left - 6, g.top - 6, g.width + 12, 6))

        self.desenhar_goleiro(tela)

        # batedor
        avanco = min(1, self.p * 4) if self.estado in ("chute", "resultado") else 0
        desenhar_pessoa(tela, 340 + avanco * 30, 470, VISUAL_JOGADOR[4], 1.6)

        # bola + sombra
        bx, by, br = self.pos_bola()
        if self.estado == "chute":
            sombra_y = lerp(self.BOLA[1] + 10, 252, self.p)
            pygame.draw.ellipse(tela, (20, 80, 30), (bx - br, sombra_y - 3, br * 2, 6))
        desenhar_bola(tela, bx, by, br)

        # seta de direção
        if self.estado == "mirar":
            desenhar_seta(tela, self.BOLA, self.angulo, 110, AMARELO)
        elif self.estado == "forca":
            desenhar_seta(tela, self.BOLA, self.angulo, 110, (255, 160, 0))

        # barra de força
        if self.estado != "mirar":
            self.desenhar_barra(tela)

        # HUD
        faixa = pygame.Surface((LARGURA, 40), pygame.SRCALPHA)
        faixa.fill((0, 0, 0, 190))
        tela.blit(faixa, (0, 0))
        texto(tela, "ETAPA 4/4 - FINAL DA COPA DO MUNDO", 34, AMARELO, (LARGURA // 2, 21))
        if self.estado == "mirar":
            texto(tela, "DIREÇÃO: aperte ESPAÇO para travar a seta", 30, TEXTO, (LARGURA // 2, 575))
        elif self.estado == "forca":
            texto(tela, "FORÇA: aperte ESPAÇO para chutar (mire na zona ideal)", 30, TEXTO, (LARGURA // 2, 575))
        elif self.estado == "resultado":
            cor = AMARELO if self.resultado == "gol" else (255, 90, 90)
            tam = 96 if self.resultado == "gol" else 60
            texto(tela, self.msg, tam, cor, (LARGURA // 2, 340))

    def desenhar_barra(self, tela):
        x, y, w, h = 700, 330, 40, 200
        pygame.draw.rect(tela, (30, 30, 30), (x - 4, y - 4, w + 8, h + 8), border_radius=6)
        cheio = int(h * self.forca / 100)
        for i in range(cheio):
            k = i / h
            cor = lerp_cor((40, 200, 60), AMARELO, k * 2) if k < 0.5 else lerp_cor(AMARELO, (230, 30, 30), (k - 0.5) * 2)
            pygame.draw.line(tela, cor, (x, y + h - i), (x + w, y + h - i))
        # zona ideal (70 a 90)
        zy1, zy2 = y + h - int(h * 0.9), y + h - int(h * 0.7)
        pygame.draw.rect(tela, BRANCO, (x - 8, zy1, w + 16, zy2 - zy1), 2)
        texto(tela, "IDEAL", 22, BRANCO, (x + w // 2, zy1 - 12))
        texto(tela, "FORÇA", 28, TEXTO, (x + w // 2, y + h + 22))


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
    texto(tela, "Pegue a CHUTEIRA, o ENERGÉTICO e a CAMISA AMARELA e bata o pênalti da final!", 26, TEXTO,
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
                  "Etapa 4: FINAL DA COPA DO MUNDO.",
                  "Tudo será decidido no pênalti..."]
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


def criar_confetes(n=160):
    cores = [AMARELO, VERDE, AZUL, BRANCO]
    return [[random.uniform(0, LARGURA), random.uniform(-ALTURA, 0), random.uniform(1.5, 3.5),
             random.uniform(-1, 1), random.choice(cores), random.uniform(0, 6.28)] for _ in range(n)]


def atualizar_confetes(confetes, t):
    for c in confetes:
        c[1] += c[2]
        c[0] += c[3] + math.sin(t * 3 + c[5]) * 0.8
        if c[1] > ALTURA:
            c[0], c[1] = random.uniform(0, LARGURA), random.uniform(-40, 0)


def desenhar_confetes(tela, confetes, t):
    for c in confetes:
        largura = abs(math.sin(t * 5 + c[5])) * 6 + 2
        pygame.draw.rect(tela, c[4], (c[0], c[1], largura, 6))


def desenhar_raios(tela, centro, t):
    s = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
    for i in range(12):
        a = t * 0.4 + i * math.pi / 6
        p1 = (centro[0] + math.cos(a) * 900, centro[1] + math.sin(a) * 900)
        p2 = (centro[0] + math.cos(a + 0.15) * 900, centro[1] + math.sin(a + 0.15) * 900)
        pygame.draw.polygon(s, (255, 230, 120, 40), [centro, p1, p2])
    tela.blit(s, (0, 0))


def desenhar_campeao(tela, fundo, confetes, t):
    tela.blit(fundo, (0, 0))
    desenhar_raios(tela, (LARGURA // 2, 210), t)
    pygame.draw.rect(tela, (40, 150, 60), (0, 497, LARGURA, ALTURA - 497))
    desenhar_pessoa(tela, 400, 400, VISUAL_JOGADOR[4], 3, bracos_cima=True, humor="feliz")
    desenhar_taca(tela, 400, 290, 1.3)
    desenhar_confetes(tela, confetes, t)
    texto(tela, "CAMPEÃO DO MUNDO!", 84, DOURADO, (LARGURA // 2, 50))
    texto(tela, "Do campo de barro ao topo do mundo!", 32, TEXTO, (LARGURA // 2, 100))
    texto(tela, "R - jogar de novo    |    ESC - sair", 30, TEXTO, (LARGURA // 2, 560))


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


def desenhar_derrota(tela, fundo, t, mostrar_rodape=True):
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

    texto(tela, "VOCÊ FALHOU EM SER JOGADOR", 60, (255, 100, 90), (LARGURA // 2, 52))
    texto(tela, "Tente novamente", 34, TEXTO, (LARGURA // 2, 102))
    if mostrar_rodape:
        texto(tela, "R - tentar de novo    |    ESC - sair", 30, TEXTO, (LARGURA // 2, 565))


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


class Som:
    """Carrega e toca os sons. Sem dispositivo de áudio, todos os métodos viram nada."""

    GERADORES = {"apito": (som_apito, VOLUME_APITO), "chute": (som_chute, VOLUME_CHUTE),
                 "gol": (som_gol, VOLUME_GOL), "lamento": (som_lamento, VOLUME_LAMENTO),
                 "item": (som_item, VOLUME_ITEM), "vida": (som_vida, VOLUME_VIDA),
                 "derrota": (som_derrota, VOLUME_DERROTA), "torcida": (som_torcida, VOLUME_TORCIDA)}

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
    fundo_campeao = gradiente((20, 40, 110), (10, 90, 50))
    fundo_vice = gradiente((25, 30, 50), (60, 65, 85))
    fundo_derrota = fundo_quarto()

    estado = "menu"
    fase = None
    penalti = None
    confetes = []
    t = 0.0
    inicio_derrota = 0.0

    while True:
        t += 1 / FPS
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                return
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
            if evento.key == pygame.K_SPACE:
                if estado == "menu":
                    fase, estado = Fase(1), "fase"
                    som.tocar("apito")
                elif estado == "trans1":
                    fase, estado = Fase(2), "fase"
                    som.tocar("apito")
                elif estado == "trans2":
                    fase, estado = Fase(3), "fase"
                    som.tocar("apito")
                elif estado == "trans3":
                    penalti, estado = Penalti(), "penalti"
                    som.tocar("apito")
                    som.iniciar_torcida()
                elif estado == "penalti":
                    antes = penalti.estado
                    penalti.espaco()
                    if antes != "chute" and penalti.estado == "chute":
                        som.tocar("chute")
            elif evento.key == pygame.K_r and estado in ("campeao", "vice", "derrota"):
                estado, fase, penalti, confetes = "menu", None, None, []
                som.parar_tudo()

        # atualização
        if estado == "fase":
            vidas_antes = fase.vidas
            pegou = fase.atualizar(pygame.key.get_pressed())
            if fase.vidas < vidas_antes:
                som.tocar("vida")
            if fase.vidas == 0:
                estado, inicio_derrota = "derrota", t
                som.tocar("derrota")
            elif pegou:
                estado = f"trans{fase.numero}"
                som.tocar("item")
        elif estado == "penalti":
            antes = penalti.estado
            fim = penalti.atualizar()
            if antes == "chute" and penalti.estado == "resultado":  # a bola chegou
                som.tocar("gol" if penalti.resultado == "gol" else "lamento")
            if fim:
                som.parar_torcida()
                estado = fim
                confetes = criar_confetes()
        elif estado == "campeao":
            atualizar_confetes(confetes, t)

        # desenho
        if estado == "menu":
            desenhar_menu(tela, fundo_menu, t)
        elif estado == "fase":
            fase.desenhar(tela, t)
        elif estado in ("trans1", "trans2", "trans3"):
            fase.desenhar(tela, t)
            desenhar_transicao(tela, fase.numero, t)
        elif estado == "penalti":
            penalti.desenhar(tela, t)
        elif estado == "campeao":
            desenhar_campeao(tela, fundo_campeao, confetes, t)
        elif estado == "vice":
            desenhar_vice(tela, fundo_vice)
        elif estado == "derrota":
            desenhar_derrota(tela, fundo_derrota, t, t - inicio_derrota >= 1)

        pygame.display.flip()
        relogio.tick(FPS)


if __name__ == "__main__":
    main()