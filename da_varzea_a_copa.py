import array
import math
import os
import random
from types import SimpleNamespace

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
    if angulo is not None:  # gomos girando junto com a bola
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


# ---------------------------------------------------------------- cenários
# Os campos das etapas 1 a 3 são gerados já na largura da janela 16:9 (LARGURA_LARGA): o campo de 800x600
# fica no meio, com MARGEM_LARGA de cada lado, e o piso (terra ou grama) continua pelas bordas.
# A Fase recorta o meio para o jogo e usa a imagem inteira para preencher as bordas da janela.
LARGURA_LARGA = round(ALTURA * 16 / 9)  # 1067: 800x600 com as bordas, em 16:9
MARGEM_LARGA = (LARGURA_LARGA - LARGURA) // 2  # 133 px de piso a mais de cada lado


def recortar_campo(largo):
    """O meio da imagem larga: a parte de 800 px de largura onde o jogo acontece."""
    return largo.subsurface((MARGEM_LARGA, 0, LARGURA, largo.get_height())).copy()


def fundo_barro():
    w, m = LARGURA_LARGA, MARGEM_LARGA
    s = pygame.Surface((w, ALTURA))
    s.fill((150, 100, 60))
    rnd = random.Random(3)
    for _ in range(213):
        cor = rnd.choice([(135, 88, 50), (165, 115, 72), (125, 82, 46), (170, 125, 80)])
        pygame.draw.ellipse(s, cor, (rnd.randint(-20, w), rnd.randint(TOPO_HUD, ALTURA),
                                     rnd.randint(10, 70), rnd.randint(5, 25)))
    for _ in range(60):  # tufos de mato
        x, y = rnd.randint(0, w), rnd.randint(TOPO_HUD + 8, ALTURA)
        for k in (-3, 0, 3):
            pygame.draw.line(s, (90, 120, 40), (x, y), (x + k, y - 7), 2)
    linha = (205, 175, 135)
    meio = (TOPO_HUD + ALTURA) // 2
    pygame.draw.line(s, linha, (m + LARGURA // 2, TOPO_HUD), (m + LARGURA // 2, ALTURA), 3)
    pygame.draw.circle(s, linha, (m + LARGURA // 2, meio), 60, 3)
    madeira = (100, 65, 30)
    for x in (m + 6, m + LARGURA - 12):  # traves de madeira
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


def listras_gramado(s, cor_par, cor_impar):
    """Faixas de 80 px alinhadas com o campo do meio, continuando pelas bordas."""
    for k in range(-(MARGEM_LARGA // 80) - 1, (s.get_width() - MARGEM_LARGA) // 80 + 1):
        pygame.draw.rect(s, cor_par if k % 2 == 0 else cor_impar, (MARGEM_LARGA + k * 80, 0, 80, ALTURA))


def fundo_bairro():
    w, m = LARGURA_LARGA, MARGEM_LARGA
    s = pygame.Surface((w, ALTURA))
    listras_gramado(s, (80, 128, 52), (86, 136, 56))
    rnd = random.Random(5)
    for _ in range(293):  # grama irregular
        cor = rnd.choice([(72, 115, 45), (98, 140, 55), (120, 138, 60), (68, 122, 50)])
        pygame.draw.ellipse(s, cor, (rnd.randint(-20, w), rnd.randint(TOPO_HUD, ALTURA),
                                     rnd.randint(8, 45), rnd.randint(4, 14)))
    meio = (TOPO_HUD + ALTURA) // 2
    falhas = [(m + 60, meio), (m + LARGURA - 60, meio), (m + LARGURA // 2, meio)]  # terra onde mais se pisa
    falhas += [(rnd.randint(m + 60, m + LARGURA - 60), rnd.randint(TOPO_HUD + 30, ALTURA - 30)) for _ in range(7)]
    falhas += [(rnd.randint(20, m - 30), rnd.randint(TOPO_HUD + 30, ALTURA - 30)),  # e fora do campo também
               (rnd.randint(m + LARGURA + 30, w - 20), rnd.randint(TOPO_HUD + 30, ALTURA - 30))]
    for fx, fy in falhas:
        for _ in range(14):
            cor = rnd.choice([(150, 112, 68), (138, 102, 60), (160, 125, 78)])
            pygame.draw.ellipse(s, cor, (fx + rnd.randint(-40, 20), fy + rnd.randint(-18, 8),
                                         rnd.randint(12, 36), rnd.randint(6, 18)))
    for _ in range(80):  # tufos de mato
        x, y = rnd.randint(0, w), rnd.randint(TOPO_HUD + 8, ALTURA)
        for k in (-3, 0, 3):
            pygame.draw.line(s, (55, 100, 35), (x, y), (x + k, y - 6), 2)
    campo = pygame.Rect(m + 20, TOPO_HUD + 15, LARGURA - 40, ALTURA - TOPO_HUD - 30)
    linha_gasta(s, [campo.topleft, campo.topright, campo.bottomright, campo.bottomleft, campo.topleft], rnd)
    linha_gasta(s, [(campo.centerx, campo.top), (campo.centerx, campo.bottom)], rnd)
    circulo = [(campo.centerx + math.cos(a * math.pi / 18) * 65, campo.centery + math.sin(a * math.pi / 18) * 65)
               for a in range(37)]
    linha_gasta(s, circulo, rnd)
    for borda, fundo_area in ((campo.left, campo.left + 80), (campo.right, campo.right - 80)):
        linha_gasta(s, [(borda, campo.centery - 90), (fundo_area, campo.centery - 90),
                        (fundo_area, campo.centery + 90), (borda, campo.centery + 90)], rnd)
    for x in (m + 6, m + LARGURA - 12):  # traves simples, sem rede
        pygame.draw.rect(s, (215, 215, 210), (x, campo.centery - 50, 6, 100))
        pygame.draw.circle(s, (170, 170, 165), (x + 3, campo.centery - 50), 5)
        pygame.draw.circle(s, (170, 170, 165), (x + 3, campo.centery + 50), 5)
    return s


def fundo_gramado():
    w, m = LARGURA_LARGA, MARGEM_LARGA
    s = pygame.Surface((w, ALTURA))
    listras_gramado(s, (40, 140, 55), (50, 155, 65))
    campo = pygame.Rect(m + 20, TOPO_HUD + 15, LARGURA - 40, ALTURA - TOPO_HUD - 30)
    pygame.draw.rect(s, BRANCO, campo, 3)
    pygame.draw.line(s, BRANCO, (campo.centerx, campo.top), (campo.centerx, campo.bottom), 3)
    pygame.draw.circle(s, BRANCO, (campo.centerx, campo.centery), 70, 3)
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
def muro_hud_largo():
    """Muro de tijolos do placar na largura 16:9; o placar usa o meio, e as bordas mostram o resto."""
    if "muro_hud_largo" not in _cache_imagens:
        faixa = criar_muro(LARGURA_LARGA, TOPO_HUD, tijolo=(54, 18), junta=3, seed=7)
        escuro = pygame.Surface(faixa.get_size(), pygame.SRCALPHA)
        escuro.fill((20, 10, 30, 70))
        faixa.blit(escuro, (0, 0))
        _cache_imagens["muro_hud_largo"] = faixa.convert()
    return _cache_imagens["muro_hud_largo"]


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
            self.fundo_largo = fundo_barro()
            self.visual_rival = VISUAL_RIVAL_BARRO
            for _ in range(5):
                self.lama.append(pygame.Rect(random.randint(160, 600), random.randint(TOPO_HUD + 30, ALTURA - 90),
                                             random.randint(70, 120), random.randint(40, 70)))
            qtd, vmin, vmax = 3, 1.5, 2.5
        elif numero == 2:
            self.fundo_largo = fundo_bairro()
            self.visual_rival = VISUAL_RIVAL_BAIRRO
            for xmin, xmax in ((180, 330), (450, 600)):  # uma poça em cada metade
                self.lama.append(pygame.Rect(random.randint(xmin, xmax), random.randint(TOPO_HUD + 30, ALTURA - 90),
                                             random.randint(45, 65), random.randint(28, 40)))
            qtd, vmin, vmax = 4, 1.8, 2.8
        else:
            self.fundo_largo = fundo_gramado()
            self.visual_rival = VISUAL_ZAGUEIRO
            qtd, vmin, vmax = 5, 2.2, 3.2
        self.fundo = recortar_campo(self.fundo_largo)  # o jogo acontece só no campo do meio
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
        if True:  # em todas as etapas (inclusive no barro), o jogador conduz a bola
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
        com_bola = True  # a bola aparece em todas as etapas, inclusive no barro
        for y, x, v, s, eh_jogador in sorted(pessoas, key=lambda p: p[0]):
            if eh_jogador and com_bola and self.dir_y_bola < 0:  # subindo: a bola fica atrás do jogador
                self.desenhar_bola_no_pe(tela)
            desenhar_pessoa(tela, x, y, v, s)
            if eh_jogador and com_bola and self.dir_y_bola >= 0:
                self.desenhar_bola_no_pe(tela)

        self.desenhar_hud(tela)
        if self.aviso:
            aviso = texto_grafite("DESARMADO! VOLTE AO INÍCIO", 34, (255, 95, 85), (120, 20, 20), largura_max=760)
            tela.blit(aviso, aviso.get_rect(center=(LARGURA // 2, ALTURA // 2 - 6)))
            restam = "RESTA 1 VIDA" if self.vidas == 1 else f"RESTAM {self.vidas} VIDAS"
            fita = fita_crepe(restam, 22, -1.5)
            tela.blit(fita, fita.get_rect(center=(LARGURA // 2, ALTURA // 2 + 42)))

    def desenhar_bordas(self, tela_larga, tela, escuro=0):
        """Monta a tela 16:9: piso das bordas e o muro do placar continuando dos lados, com o campo no meio.
        escuro: o quanto escurecer as bordas (0 a 255), para acompanhar o meio nas transições."""
        tela_larga.blit(self.fundo_largo, (0, 0))
        tela_larga.blit(muro_hud_largo(), (0, 0))
        pygame.draw.rect(tela_larga, (70, 60, 52), (0, TOPO_HUD - 4, LARGURA_LARGA, 4))
        tela_larga.blit(tela, (MARGEM_LARGA, 0))
        if escuro:
            camada = pygame.Surface((MARGEM_LARGA + 1, ALTURA), pygame.SRCALPHA)
            camada.fill((0, 0, 0, escuro))
            tela_larga.blit(camada, (0, 0))
            tela_larga.blit(camada, (MARGEM_LARGA + LARGURA, 0))

    def desenhar_hud(self, tela):
        """Faixa de tijolo no topo: etapa pichada, corações de spray e o objetivo num adesivo."""
        if "muro_hud" not in _cache_imagens:  # o meio do muro largo, para emendar com o das bordas
            _cache_imagens["muro_hud"] = recortar_campo(muro_hud_largo())
        tela.blit(_cache_imagens["muro_hud"], (0, 0))
        pygame.draw.rect(tela, (70, 60, 52), (0, TOPO_HUD - 4, LARGURA, 4))

        etapa = pygame.transform.rotate(texto_grafite(f"ETAPA {self.numero}/4", 22, prof=3, borda=2), 3)
        tela.blit(etapa, etapa.get_rect(midleft=(8, TOPO_HUD // 2)))
        lugar = fita_crepe(NOMES_ETAPAS[self.numero], 15, -2)
        tela.blit(lugar, lugar.get_rect(midleft=(16 + etapa.get_width(), TOPO_HUD // 2 + 1)))

        self.desenhar_vidas(tela)

        # adesivo com o objetivo
        objetivo = texto_letreiro(ITENS_ETAPAS[self.numero], 17, TINTA)
        w, h = objetivo.get_width() + 52, 34
        adesivo = pygame.Surface((w + 4, h + 4), pygame.SRCALPHA)
        pygame.draw.rect(adesivo, TINTA, (3, 3, w, h))
        pygame.draw.rect(adesivo, TINTA, (0, 0, w, h))
        pygame.draw.rect(adesivo, (245, 245, 238), (3, 3, w - 6, h - 6))
        if self.numero == 1:
            desenhar_chuteira(adesivo, 22, h // 2 + 1, 0.75)
        elif self.numero == 2:
            desenhar_energetico(adesivo, 22, h // 2 + 1, 0.7)
        else:
            desenhar_camisa(adesivo, 22, h // 2 + 1, 0.7)
        adesivo.blit(objetivo, objetivo.get_rect(midleft=(42, h // 2)))
        adesivo = pygame.transform.rotate(adesivo, -1.5)
        tela.blit(adesivo, adesivo.get_rect(midright=(LARGURA - 10, TOPO_HUD // 2)))

        # a caminhada: 1, 2 e 3, com a etapa atual em destaque
        caixa = pygame.Surface((168, 40), pygame.SRCALPHA)
        pygame.draw.rect(caixa, (15, 15, 15, 175), caixa.get_rect(), border_radius=6)
        caixa.blit(texto_letreiro("A CAMINHADA", 13, FITA), (8, 11))
        for i in range(3):
            r = pygame.Rect(84 + i * 27, 7, 24, 26)
            n = i + 1
            if n < self.numero:
                pygame.draw.rect(caixa, AMARELO_GRAFITE, r, border_radius=4)
                cor_n = TINTA
            elif n == self.numero:
                pygame.draw.rect(caixa, AMARELO_GRAFITE, r, 2, border_radius=4)
                cor_n = AMARELO_GRAFITE
            else:
                pygame.draw.rect(caixa, (120, 112, 104), r, 2, border_radius=4)
                cor_n = (150, 143, 132)
            num = texto_letreiro(str(n), 15, cor_n)
            caixa.blit(num, num.get_rect(center=r.center))
        tela.blit(caixa, (10, ALTURA - 50))

    def desenhar_vidas(self, tela):
        """Corações de spray, com contorno preto, no meio da faixa do topo."""
        passo = 32
        x0 = LARGURA // 2 - passo * (VIDAS - 1) / 2
        y = TOPO_HUD // 2 + 1
        for i in range(VIDAS):
            x = x0 + i * passo
            if i < self.vidas:
                desenhar_coracao(tela, x, y, 30, TINTA)
                desenhar_coracao(tela, x, y, 23, (230, 40, 30))
            elif i == self.vidas and self.destaque:  # o que acabou de ser perdido pulsa e pisca
                tam = 23 * (1 + 0.35 * abs(math.sin(self.destaque * math.pi / 15)))
                cor = BRANCO if (self.destaque // 5) % 2 else (230, 40, 30)
                desenhar_coracao(tela, x, y, tam + 7, TINTA)
                desenhar_coracao(tela, x, y, tam, cor)
            else:
                desenhar_coracao(tela, x, y, 30, TINTA)
                desenhar_coracao(tela, x, y, 21, (70, 58, 52))


# ---------------------------------------------------------------- visual "muro grafitado"
# Letras de grafite, fita crepe, cartazes colados e muro de tijolo, no mesmo estilo das telas dos pênaltis.
# As fontes ficam na pasta fontes/ (licença livre OFL); sem elas, o jogo usa a fonte padrão.
PASTA_FONTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fontes")
VERDE_GRAFITE = (30, 130, 60)
AMARELO_GRAFITE = (250, 220, 70)
PAPEL = (242, 234, 214)
FITA = (239, 228, 201)
TINTA = (15, 15, 15)
NOMES_ETAPAS = {1: "CAMPO DE BARRO", 2: "TIME DE BAIRRO", 3: "CLUBE PROFISSIONAL"}
ITENS_ETAPAS = {1: "PEGUE A CHUTEIRA", 2: "PEGUE O ENERGÉTICO", 3: "PEGUE A CAMISA AMARELA"}
_fontes_estilo = {}
_cache_imagens = {}


def fonte_estilo(nome, tam):
    """nome: 'grafite' (Archivo Black) ou 'letreiro' (Anton)."""
    chave = (nome, tam)
    if chave not in _fontes_estilo:
        arquivo = {"grafite": "ArchivoBlack-Regular.ttf", "letreiro": "Anton-Regular.ttf"}[nome]
        caminho = os.path.join(PASTA_FONTES, arquivo)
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


def fita_crepe(msg, tam, giro=0, cor_fundo=FITA, cor_texto=(42, 34, 32)):
    """Texto escrito num pedaço de fita crepe colado."""
    chave = ("fita", msg, tam, giro, cor_fundo, cor_texto)
    if chave in _cache_imagens:
        return _cache_imagens[chave]
    t = texto_letreiro(msg, tam, cor_texto)
    s = pygame.Surface((t.get_width() + 24, t.get_height() + 6), pygame.SRCALPHA)
    pygame.draw.rect(s, (0, 0, 0, 90), (3, 4, s.get_width() - 3, s.get_height() - 4))
    pygame.draw.rect(s, cor_fundo, (0, 0, s.get_width() - 3, s.get_height() - 4))
    s.blit(t, t.get_rect(center=((s.get_width() - 3) // 2, (s.get_height() - 4) // 2)))
    if giro:
        s = pygame.transform.rotate(s, giro)
    _cache_imagens[chave] = s
    return s


def tecla(rotulo, tam=18):
    """Tecla desenhada, com a parte de baixo escura dando profundidade."""
    chave = ("tecla", rotulo, tam)
    if chave in _cache_imagens:
        return _cache_imagens[chave]
    t = fonte_estilo("grafite", tam).render(rotulo, True, (30, 30, 30))
    w, h = max(44, t.get_width() + 26), t.get_height() + 12
    s = pygame.Surface((w + 6, h + 9), pygame.SRCALPHA)
    pygame.draw.rect(s, TINTA, (0, 3, w + 6, h + 6), border_radius=9)
    pygame.draw.rect(s, TINTA, (0, 0, w + 6, h + 4), border_radius=9)
    pygame.draw.rect(s, (175, 175, 168), (3, 3, w, h), border_radius=7)
    pygame.draw.rect(s, (245, 245, 238), (3, 3, w, h - 5), border_radius=7)
    s.blit(t, t.get_rect(center=(3 + w // 2, 3 + (h - 5) // 2)))
    _cache_imagens[chave] = s
    return s


def com_contorno(img, cor=TINTA, espessura=3):
    """Contorno em volta do desenho (estilo adesivo/estêncil)."""
    mascara = pygame.mask.from_surface(img).to_surface(setcolor=cor, unsetcolor=(0, 0, 0, 0))
    s = pygame.Surface((img.get_width() + espessura * 2, img.get_height() + espessura * 2), pygame.SRCALPHA)
    for ox in range(-espessura, espessura + 1):
        for oy in range(-espessura, espessura + 1):
            if ox * ox + oy * oy <= espessura * espessura:
                s.blit(mascara, (espessura + ox, espessura + oy))
    s.blit(img, (espessura, espessura))
    return s


def seta_grafite(tela, x, y, escala=1.0):
    """Seta amarela de spray com contorno preto, apontando para a direita, centrada em (x, y)."""
    pts = [(-20, -6), (5, -6), (5, -14), (22, 0), (5, 14), (5, 6), (-20, 6)]

    def pontos(k):
        return [(x + px * escala * k, y + py * escala * k) for px, py in pts]
    pygame.draw.polygon(tela, TINTA, pontos(1.25))
    pygame.draw.polygon(tela, AMARELO_GRAFITE, pontos(1.0))


def criar_muro(largura, altura, tijolo=(86, 30), junta=4, seed=1):
    s = pygame.Surface((largura, altura))
    s.fill((95, 80, 70))
    rnd = random.Random(seed)
    tw, th = tijolo
    for linha in range(altura // (th + junta) + 2):
        y = linha * (th + junta)
        desloc = -(tw // 2) if linha % 2 else 0
        for col in range(largura // (tw + junta) + 2):
            x = col * (tw + junta) + desloc
            cor = (rnd.randint(150, 185), rnd.randint(68, 92), rnd.randint(52, 70))
            pygame.draw.rect(s, cor, (x, y, tw, th))
    luz = pygame.Surface((largura, altura), pygame.SRCALPHA)
    for y in range(altura):
        k = y / max(1, altura - 1)
        pygame.draw.line(luz, (255, 150, 50, int(80 * (1 - k))) if k < 0.6 else (20, 10, 30, int(90 * (k - 0.6) / 0.4)),
                         (0, y), (largura, y))
    s.blit(luz, (0, 0))
    return s


# ======================================================================================
# ARTE DA CAPA: estádio noturno, refletores, torcida, jogador detalhado, título e botões.
# (vem da tela de campeão do jogo.py; aqui só o que a capa usa)
# ======================================================================================
# ---------------------------------------------------------------- tela de campeão
# Final da Copa à noite, com cara de transmissão de TV. O que fica parado é desenhado uma vez,
# ao abrir o jogo; a cada quadro só se desenha o que se move.
SUPER = 2  # jogador, taça e palco são desenhados com o dobro do tamanho e reduzidos, para suavizar as bordas


ESCALA_CRAQUE = 0.88


ESCALA_TACA = 1.15  # a taça em relação ao jogador


CONTORNO = (34, 22, 20)


CONTORNO_OURO = (80, 44, 6)


LUZ = (-0.85, -0.53)  # direção de onde vem a luz principal: de cima, à esquerda


PELE_CRAQUE = (PELE, (186, 128, 72), (242, 200, 142))  # base, sombra e luz


CAMISA_CRAQUE = (AMARELO, (222, 158, 0), (255, 238, 125))


CALCAO_CRAQUE = (AZUL, (20, 44, 140), (80, 120, 235))


MEIA_CRAQUE = (BRANCO, (185, 190, 205), (255, 255, 255))


CHUTEIRA_CRAQUE = (VERMELHO, (140, 14, 20), (255, 120, 110))


VERDE_ESCURO = (0, 96, 38)


LAMPADAS = ((26, 104), (774, 104))  # centro dos refletores de cada torre


DUR_TITULO = 0.45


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


def quadro_craque(alt, taca, estilo=None, escala=ESCALA_CRAQUE):
    """Jogador detalhado segurando a taça; alt vai de 0 (taça na cintura) a 1 (bem no alto).

    estilo (opcional) troca roupa, pose e rosto, para os estágios da capa; sem estilo, é o campeão.
    Devolve a imagem já reduzida, o ponto dos pés e o meio da base da taça, ambos dentro dela."""
    e = estilo or {}
    camisa_c = e.get("camisa", CAMISA_CRAQUE)
    calcao_c = e.get("calcao", CALCAO_CRAQUE)
    meia_c = e.get("meia", MEIA_CRAQUE)  # None: sem meia
    chuteira_c = e.get("chuteira", CHUTEIRA_CRAQUE)  # None: descalço
    pose = e.get("pose", "taca")
    rosto = e.get("rosto", "grito")
    k = escala * SUPER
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
        punho_alvo = (lado * 20, y_mao) if pose == "taca" else POSES_MAOS[pose](lado)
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
        if meia_c:
            faixa_membro(s, meia_c[1], *canela, 0.45, 1.0)
            faixa_membro(s, meia_c[0], *canela, 0.45, 1.0, desvio=r(-2) * lado, encolher=0.7)
            if e.get("faixa_meia", VERDE):
                faixa_membro(s, e.get("faixa_meia", VERDE), *canela, 0.42, 0.5)
            faixa_membro(s, CONTORNO, *canela, 0.41, 0.42)
        if not chuteira_c:  # pé descalço
            pe = [(lado * 6, -16), (lado * 20, -13), (lado * 31, -8), (lado * 32, -2), (lado * 5, 0), (lado * 4, -9)]
            poligono(s, pele, [p(x, y) for x, y in pe], o)
            pygame.draw.polygon(s, pele_sombra, [p(lado * 5, -3), p(lado * 32, -3.5), p(lado * 32, -2), p(lado * 5, 0)])
            for i in range(3):  # dedos
                pygame.draw.line(s, pele_sombra, p(lado * (22 + i * 3.2), -8), p(lado * (23 + i * 3.2), -3),
                                 max(1, round(r(1))))
            continue
        chuteira = [(lado * 7, -21), (lado * 27, -17), (lado * 38, -10), (lado * 38, -2), (lado * 4, 0), (lado * 3, -12)]
        poligono(s, chuteira_c[0], [p(x, y) for x, y in chuteira], o)
        sola = [(lado * 4, -4.5), (lado * 38, -5.5), (lado * 38, -2), (lado * 4, 0)]
        pygame.draw.polygon(s, chuteira_c[1], [p(x, y) for x, y in sola])
        pygame.draw.line(s, chuteira_c[2], p(lado * 9, -17), p(lado * 26, -14), max(1, round(r(1.6))))
        for i in range(3):  # cadarço
            pygame.draw.line(s, BRANCO, p(lado * (10 + i * 4), -18 + i * 0.8), p(lado * (12 + i * 4), -13 + i * 0.8),
                             max(1, round(r(1.3))))

    if e.get("bola_pe"):  # bola de meia, encostada no pé direito
        elipse(s, (188, 182, 170), ret(24, -21, 21, 20), o)
        pygame.draw.ellipse(s, (222, 218, 206), ret(26, -20, 14, 12))
        for d in (-4, 1, 6):  # voltas da meia enrolada
            pygame.draw.arc(s, (140, 132, 120), ret(25 + d, -21, 16, 20), math.pi * 0.6, math.pi * 1.4, max(1, round(r(1.3))))

    # calção
    calcao = [(-27, -134), (27, -134), (31, -112), (34, -85), (4, -82), (0, -97), (-4, -82), (-34, -85), (-31, -112)]
    poligono(s, calcao_c[0], [p(x, y) for x, y in calcao], o)
    pygame.draw.polygon(s, calcao_c[1], [p(x, y) for x, y in [(13, -134), (27, -134), (31, -112), (34, -85),
                                                                    (17, -83), (16, -112)]])
    pygame.draw.polygon(s, calcao_c[1], [p(-2, -106), p(0, -97), p(-4, -82), p(-9, -83)])
    pygame.draw.polygon(s, calcao_c[2], [p(-26, -130), p(-16, -130), p(-19, -90), p(-29, -90)])
    for lado in (-1, 1) if e.get("listra_calcao", True) else ():  # listra branca na lateral
        pygame.draw.line(s, BRANCO, p(lado * 28.5, -130), p(lado * 32.5, -87), max(1, round(r(2.4))))

    # camisa
    camisa = [(-26, -117), (0, -115), (26, -117), (28, -140), (30, -168), (32, -186), (15, -198), (-15, -198),
              (-32, -186), (-30, -168), (-28, -140)]
    poligono(s, camisa_c[0], [p(x, y) for x, y in camisa], o)
    pygame.draw.polygon(s, camisa_c[1], [p(x, y) for x, y in [(13, -116), (26, -117), (28, -140), (30, -168),
                                                                    (32, -186), (22, -190), (19, -160), (16, -132)]])
    pygame.draw.polygon(s, camisa_c[2], [p(x, y) for x, y in [(-25, -122), (-19, -122), (-20, -170), (-27, -178),
                                                                    (-29, -160)]])
    if e.get("listra"):  # listra vertical do uniforme do clube
        pygame.draw.polygon(s, e["listra"][0], [p(-6, -197), p(6, -197), p(6, -116), p(-6, -116)])
        pygame.draw.polygon(s, e["listra"][1], [p(2, -197), p(6, -197), p(6, -116), p(2, -116)])
    for lado in (-1, 1) if alt > 0.6 else ():  # dobras que a camisa faz com os braços erguidos
        pygame.draw.line(s, camisa_c[1], p(lado * 27, -172), p(lado * 12, -152), max(1, round(r(2))))
        pygame.draw.line(s, camisa_c[1], p(lado * 26, -150), p(lado * 16, -138), max(1, round(r(1.5))))

    # mangas curtas: um tubo do ombro até o meio do braço, com punho verde
    for lado, ombro, cot, _, _ in bracos:
        fim = (lerp(ombro[0], cot[0], 0.55), lerp(ombro[1], cot[1], 0.55))
        manga = (p(*ombro), p(*fim), r(13), r(12))
        pygame.draw.circle(s, CONTORNO, p(*ombro), r(13) + o)
        faixa_membro(s, CONTORNO, manga[0], manga[1], manga[2] + o, manga[3] + o, 0, 1.06)
        pygame.draw.circle(s, camisa_c[1], p(*ombro), r(13))
        faixa_membro(s, camisa_c[1], *manga, 0, 1)
        pygame.draw.circle(s, camisa_c[0], p(ombro[0] - lado * 2, ombro[1] - 1.5), r(10.5))
        faixa_membro(s, camisa_c[0], *manga, 0, 0.9, desvio=r(-2.5) * lado, encolher=0.75)
        if e.get("punho", VERDE):
            faixa_membro(s, e.get("punho", VERDE), *manga, 0.82, 1.0)

    # pescoço, gola em V, fita e medalha, número
    y_pescoco = -186 if e.get("gola", "v") == "v" else -199  # com gola redonda, o pescoço não desce na camisa
    capsula(s, CONTORNO, p(0, y_pescoco), p(0, -214), r(10), r(10))
    capsula(s, pele_sombra, p(0, y_pescoco), p(0, -214), r(8), r(8))
    capsula(s, pele, p(-1.5, y_pescoco), p(-1.5, -214), r(6), r(6))
    if e.get("gola", "v") == "v":
        pygame.draw.polygon(s, pele_sombra, [p(-11, -198), p(11, -198), p(0, -184)])
        pygame.draw.polygon(s, VERDE, [p(-16, -199), p(0, -177), p(16, -199), p(11, -200), p(0, -184.5), p(-11, -200)])
        pygame.draw.lines(s, VERDE_ESCURO, False, [p(-16, -199), p(0, -177), p(16, -199)], max(1, round(r(1))))
    else:  # gola redonda, de camiseta
        pygame.draw.arc(s, camisa_c[1], ret(-13, -207, 26, 14), math.pi * 1.05, math.pi * 1.95, max(1, round(r(3))))
        pygame.draw.arc(s, CONTORNO, ret(-13, -207, 26, 14), math.pi * 1.05, math.pi * 1.95, max(1, round(r(1))))
    if e.get("medalha", True):
        for lado in (-1, 1):
            pygame.draw.line(s, VERDE_ESCURO, p(lado * 12, -197), p(lado * 2, -168), round(r(5)))
            pygame.draw.line(s, AMARELO, p(lado * 12, -197), p(lado * 2, -168), round(r(2)))
        elipse(s, (190, 130, 20), ret(-9, -170, 18, 18), r(1.6))
        pygame.draw.circle(s, (255, 214, 80), p(-0.8, -161.8), r(7.2))
        pygame.draw.circle(s, (255, 244, 190), p(-3, -164), r(2.6))
        pygame.draw.polygon(s, (205, 145, 25), [p(x, y) for x, y in estrela(0.4, -160.6, 4.6, 2)])
    if e.get("numero", "10"):
        numero = texto_contornado(e.get("numero", "10"), round(r(25)), VERDE, VERDE_ESCURO, max(1, round(r(1.2))))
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
        if rosto == "grito":  # olhos fechados de alegria
            pygame.draw.arc(s, CONTORNO, ret(lado * 9 - 5.5, -238.5, 11, 9), math.pi * 0.05, math.pi * 0.95,
                            max(1, round(r(2.6))))
        else:  # olhos abertos, olhando um pouco para a frente
            pygame.draw.ellipse(s, BRANCO, ret(lado * 9 - 3.5, -237.5, 7, 6))
            pygame.draw.circle(s, CONTORNO, p(lado * 9 + 0.4, -234.4), r(2.2))
            pygame.draw.circle(s, BRANCO, p(lado * 9 - 0.4, -235.3), r(0.7))
            pygame.draw.arc(s, CONTORNO, ret(lado * 9 - 4, -238, 8, 7), math.pi * 0.1, math.pi * 0.9, max(1, round(r(1.4))))
        pygame.draw.line(s, pele_sombra, p(lado * 15, -233), p(lado * 17, -230), max(1, round(r(1.2))))
        bochecha = pygame.Surface((round(r(9)), round(r(5))), pygame.SRCALPHA)
        pygame.draw.ellipse(bochecha, (235, 110, 90, 90), bochecha.get_rect())
        s.blit(bochecha, bochecha.get_rect(center=p(lado * 12.5, -224)))
    pygame.draw.lines(s, pele_sombra, False, [p(0.5, -233), p(2.5, -226), p(-1, -225)], max(1, round(r(1.5))))
    if rosto == "grito":
        boca = [(-9.5, -221), (9.5, -221), (7, -213), (3, -209.5), (-3, -209.5), (-7, -213)]
        poligono(s, (120, 22, 30), [p(x, y) for x, y in boca], r(1.4))
        pygame.draw.polygon(s, BRANCO, [p(-7.6, -220.3), p(7.6, -220.3), p(6.6, -217.6), p(-6.6, -217.6)])
        pygame.draw.polygon(s, (225, 95, 105), [p(-4.5, -212.5), p(4.5, -212.5), p(2.5, -210.3), p(-2.5, -210.3)])
    elif rosto == "sorriso":  # sorriso aberto
        boca = [(-7.5, -221.5), (7.5, -221.5), (5, -216.5), (0, -215), (-5, -216.5)]
        poligono(s, (120, 22, 30), [p(x, y) for x, y in boca], r(1.2))
        pygame.draw.polygon(s, BRANCO, [p(-6.4, -221), p(6.4, -221), p(5.4, -219.4), p(-5.4, -219.4)])
    elif rosto == "triste":  # boca para baixo, de quem foi cortado
        pygame.draw.arc(s, CONTORNO, ret(-7, -218, 14, 9), math.pi * 0.15, math.pi * 0.85, max(1, round(r(1.8))))
    else:  # "confiante": meio sorriso de lado
        pygame.draw.lines(s, CONTORNO, False, [p(-6, -219.5), p(0, -218.5), p(5, -219.5), p(7.5, -221.5)],
                          max(1, round(r(1.8))))

    # antebraços (na frente do corpo quando a taça está baixa), a taça e as mãos fechadas na base
    for lado, ombro, cot, pulso, _ in bracos:
        membro(s, [(p(*cot), p(*pulso), r(8.5), r(6.8))], PELE_CRAQUE, o)
    base_taca = (0, y_mao + 8 * ESCALA_TACA)
    if pose == "taca":
        s.blit(taca[0], (p(*base_taca)[0] - taca[1][0], p(*base_taca)[1] - taca[1][1]))
    elif pose == "bola":  # bola de futebol presa na cintura, embaixo da mão direita
        bx, by = 38, -110
        elipse(s, BRANCO, ret(bx - 16, by - 16, 32, 32), o)
        pygame.draw.ellipse(s, (205, 208, 218), ret(bx - 4, by - 12, 20, 28))
        pygame.draw.polygon(s, CONTORNO, [p(bx + x, by + y) for x, y in estrela(0, 0, 6.5, 6.5, 5)])
        for a in range(5):  # gomos em volta
            ang = -math.pi / 2 + a * 2 * math.pi / 5
            cx, cy = bx + math.cos(ang) * 13, by + math.sin(ang) * 13
            pygame.draw.line(s, CONTORNO, p(bx + math.cos(ang) * 6.5, by + math.sin(ang) * 6.5), p(cx, cy),
                             max(1, round(r(1.2))))
        pygame.draw.circle(s, (255, 255, 255), p(bx - 7, by - 8), r(3))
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
    return final, (ox * escala, oy * escala), (base_taca[0] * escala + ox * escala,
                                                base_taca[1] * escala + oy * escala)


# onde ficam os punhos em cada pose (fora a taça erguida), em função do lado (-1 esquerda, 1 direita)
POSES_MAOS = {
    "baixo": lambda lado: (lado * 37, -97),  # braços soltos ao lado do corpo
    "cruzados": lambda lado: (-lado * 17, -154),  # braços cruzados no peito
    "bola": lambda lado: (33, -124) if lado == 1 else (-37, -97),  # bola presa na cintura, do lado direito
}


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


def criar_estadio(barro=False):
    """Arquibancadas, placas e gramado, de y=140 para baixo. O que fica acima da cobertura é transparente.

    barro=True (capa): o gramado começa em barro à esquerda e vira grama listrada à direita."""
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
    if barro:
        s.blit(criar_barro(faixas), (0, 360 - 140))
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


def criar_barro(faixas):
    """Campo de terra em perspectiva, com poças, que some suavemente para a direita (de y=360 para baixo)."""
    h = ALTURA - 360
    terra = pygame.Surface((LARGURA, h))
    for i, (y1, y2) in enumerate(zip(faixas, faixas[1:])):
        cor = (104, 70, 44) if i % 2 == 0 else (116, 79, 49)
        pygame.draw.rect(terra, lerp_cor(cor, (30, 24, 28), 0.5 * (1 - i / 10)), (0, y1 - 360, LARGURA, y2 - y1 + 1))
    rnd = random.Random(17)
    for _ in range(40):  # manchas de terra, maiores perto da câmera
        y = rnd.uniform(4, h)
        esc = 0.35 + y / h
        w = rnd.uniform(30, 90) * esc
        cor = rnd.choice([(80, 54, 36), (92, 62, 40), (126, 88, 56), (70, 48, 34)])
        pygame.draw.ellipse(terra, cor, (rnd.uniform(-30, 430), y, w, max(3, w * 0.2)))
    for x, y, w in ((40, 120, 120), (170, 70, 80), (250, 175, 140), (90, 30, 60), (320, 115, 70)):  # poças
        poca = pygame.Rect(x, y, w, w * 0.24)
        pygame.draw.ellipse(terra, (44, 40, 46), poca.inflate(8, 4))
        pygame.draw.ellipse(terra, (58, 62, 82), poca)
        pygame.draw.arc(terra, (120, 132, 160), poca.inflate(-w * 0.3, -poca.h * 0.3), math.pi * 0.15, math.pi * 0.6, 2)
    for _ in range(60):  # tufos de mato
        x, y = rnd.uniform(0, 420), rnd.uniform(8, h)
        for d in (-2, 0, 2):
            pygame.draw.line(terra, (62, 84, 40), (x, y), (x + d, y - 5 * (0.4 + y / h)), 1)
    s = pygame.Surface((LARGURA, h), pygame.SRCALPHA)
    s.blit(terra, (0, 0))
    mascara = pygame.Surface((LARGURA, h), pygame.SRCALPHA)
    for x in range(LARGURA):  # barro até x=200, transição suave até x=520
        k = limitar((x - 200) / 320, 0, 1)
        k = k * k * (3 - 2 * k)
        pygame.draw.line(mascara, (255, 255, 255, round(255 * (1 - k))), (x, 0), (x, h))
    s.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return s


def criar_teto(torres=True):
    """Cobertura do estádio e as torres dos refletores, com fundo transparente."""
    s = pygame.Surface((LARGURA, 200), pygame.SRCALPHA)
    for tx, ty in LAMPADAS if torres else ():  # torres treliçadas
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


def criar_torcida(rnd, brilho=1.0):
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
            luz = (0.36 + 0.3 * (y - 190) / 150) * (1 - 0.45 * ((x - 400) / 400) ** 2) * brilho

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


def criar_placa_led(texto_placa="CAMPEÕES DO MUNDO"):
    """Conteúdo das placas de publicidade: duas telas de largura, para correr sem emenda."""
    s = pygame.Surface((LARGURA, 13))
    f = pygame.font.Font(None, 17)
    for i in range(2):
        x0 = i * 400
        pygame.draw.rect(s, (0, 110, 50), (x0, 0, 270, 13))
        img = f.render(texto_placa, True, (255, 220, 40))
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


_luzes_prontas = {}


def criar_luzes(lampada, alvo):
    """Feixes e brilho de uma torre de refletores, para somar à tela (calculados uma vez só)."""
    if (lampada, alvo) in _luzes_prontas:
        return _luzes_prontas[(lampada, alvo)]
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
    _luzes_prontas[(lampada, alvo)] = s
    return s


PALCO_CAMPEAO = {
    "caixa": (180, 474, 440, 106),
    "cilindros": ((400, 530, 208, 28, 18, (22, 38, 96)), (400, 494, 88, 13, 36, (34, 56, 130))),
    "luzinhas": (400, 539, 205, 28, 36),  # centro, raios e quantidade das luzinhas na lateral
    "estrela": (400, 515),
    "canhoes": ((400, 532, 170, 24, (70, 70, 60)), (400, 494, 84, 12, (90, 85, 70))),
}


def criar_palco(caixa=PALCO_CAMPEAO["caixa"], cilindros=PALCO_CAMPEAO["cilindros"],
                luzinhas=PALCO_CAMPEAO["luzinhas"], estrela_centro=PALCO_CAMPEAO["estrela"],
                canhoes=PALCO_CAMPEAO["canhoes"]):
    """Palco redondo com o pódio do campeão no meio, iluminado por um canhão de luz.

    Com outros parâmetros, desenha qualquer pedestal: cilindros (cx, cy, rx, ry, altura, cor do topo)."""
    k = SUPER
    caixa = pygame.Rect(caixa)
    tam = (caixa.w * k, caixa.h * k)
    s = pygame.Surface(tam, pygame.SRCALPHA)

    def ret(x, y, w, h):
        return pygame.Rect(round((x - caixa.x) * k), round((y - caixa.y) * k), round(w * k), round(h * k))

    def p(x, y):
        return ((x - caixa.x) * k, (y - caixa.y) * k)

    lateral_escura = [(0, (8, 12, 32)), (0.5, (30, 44, 100)), (1, (8, 12, 32))]
    for cx, cy, rx, ry, altura, topo in cilindros:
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
    lx, ly, lrx, lry, n = luzinhas
    for i in range(1, n):  # luzinhas na lateral do palco
        a = math.pi * i / n
        x, y = lx + math.cos(a) * lrx, ly + math.sin(a) * lry
        pygame.draw.circle(s, (255, 230, 160), p(x, y), 1.3 * k)
    if estrela_centro:
        ex, ey = estrela_centro
        pygame.draw.polygon(s, DOURADO, [p(x, y) for x, y in estrela(ex, ey, 9, 3.8)])
        pygame.draw.polygon(s, (255, 240, 170), [p(x, y) for x, y in estrela(ex - 1, ey - 1, 5, 2)])
    # canhão de luz no tampo do pódio e no palco
    luz = pygame.Surface(tam, pygame.SRCALPHA)
    for cx, cy, rx, ry, cor in canhoes:
        g = brilho_radial(rx, ry, cor, 1.3)
        g = pygame.transform.smoothscale(g, (round(rx * 2 * k), round(ry * 2 * k)))
        luz.blit(g, ret(cx - rx, cy - ry, 0, 0).topleft)
    s.blit(luz, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    final = pygame.transform.smoothscale(s, caixa.size)
    return final, caixa.topleft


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


BANDEIRAS = [  # mastro (x, y da base), altura do mastro, tamanho do pano, lado para onde tremula e listras
    (96, 266, 44, (46, 28), 1, [(VERDE, 0.5), (AMARELO, 0.5)]),
    (214, 342, 52, (50, 30), 1, [(AMARELO, 0.34), (VERDE, 0.32), (AMARELO, 0.34)]),
    (268, 262, 40, (40, 24), -1, [(AZUL, 0.5), (BRANCO, 0.5)]),
    (546, 264, 42, (44, 26), 1, [(BRANCO, 0.3), (VERDE, 0.4), (BRANCO, 0.3)]),
    (604, 342, 52, (50, 30), -1, [(VERDE, 0.5), (AMARELO, 0.5)]),
    (712, 264, 44, (46, 28), -1, [(AMARELO, 0.5), (AZUL, 0.5)]),
]


def desenhar_bandeiras(tela, t, bandeiras=BANDEIRAS, luz=0.62):
    """Bandeiras tremulando na arquibancada; luz menor = mais apagadas."""
    for i, (mx, my, mastro, (w, h), sentido, listras) in enumerate(bandeiras):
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
                c = lerp_cor((10, 12, 30), cor, (l1 + l2) / 2 * luz)
                pygame.draw.polygon(tela, c, [(x1, y1 + a), (x2, y2 + a), (x2, y2 + b), (x1, y1 + b)])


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


# ======================================================================================
# CAPA (tela inicial): mesma equipe da tela de campeão, contando a evolução do barro à Copa
# ======================================================================================
X_ESTAGIOS = (130, 310, 490, 670)


PES_ESTAGIOS = (420, 405, 390, 375)  # cada pedestal um pouco mais alto que o anterior


BASE_PEDESTAL = 462


ESCALA_ESTAGIO = 0.64  # jogador com cerca de 170 px de altura


NOMES_ESTAGIOS = ("1. Base", "2. Bairro", "3. Profissional", "4. Seleção")


T_CAPA_LUZ_ESQ, T_CAPA_LUZ_DIR = 0.15, 0.3


T_CAPA_TITULO = 0.35  # o título começa a cair; pousa em T_CAPA_TITULO + DUR_TITULO


T_CAPA_ESTAGIO = (0.8, 0.98, 1.16, 1.34)  # cada estágio aparece em 0.3 s


T_CAPA_INTERFACE = 1.45  # painel, controles e o botão; tudo pronto antes de 2 s


T_CAPA_RASTRO = 1.8


CICLO_RASTRO = 3.6


BANDEIRAS_CAPA = [  # entre os estágios, recuadas na arquibancada
    (222, 272, 36, (34, 20), 1, [(VERDE, 0.5), (AMARELO, 0.5)]),
    (404, 266, 38, (36, 22), -1, [(AMARELO, 0.34), (VERDE, 0.32), (AMARELO, 0.34)]),
    (582, 270, 36, (34, 20), 1, [(AZUL, 0.5), (BRANCO, 0.5)]),
]


ESTILOS_ESTAGIOS = (
    {  # 1. Base: camiseta e calção simples, descalço, com a bola de meia no pé (mesmas cores do jogo)
        "camisa": ((170, 165, 150), (128, 122, 108), (205, 200, 186)), "calcao": ((100, 70, 45), (70, 48, 30), (134, 98, 66)),
        "meia": None, "chuteira": None, "pose": "baixo", "rosto": "sorriso", "gola": "redonda", "medalha": False,
        "numero": None, "punho": None, "listra_calcao": False, "bola_pe": True},
    {  # 2. Bairro: a mesma roupa, agora com a chuteira vermelha
        "camisa": ((170, 165, 150), (128, 122, 108), (205, 200, 186)), "calcao": ((100, 70, 45), (70, 48, 30), (134, 98, 66)),
        "meia": None, "chuteira": CHUTEIRA_CRAQUE, "pose": "baixo", "rosto": "sorriso", "gola": "redonda",
        "medalha": False, "numero": None, "punho": None, "listra_calcao": False},
    {  # 3. Profissional: uniforme branco com listra vermelha, calção preto, braços cruzados
        "camisa": ((236, 236, 240), (186, 188, 202), (255, 255, 255)), "calcao": ((40, 40, 46), (18, 18, 22), (78, 78, 88)),
        "meia": MEIA_CRAQUE, "faixa_meia": VERMELHO, "chuteira": ((34, 34, 40), (14, 14, 18), (120, 120, 130)),
        "pose": "cruzados", "rosto": "confiante", "gola": "redonda", "medalha": False, "numero": None,
        "punho": VERMELHO, "listra": ((206, 30, 36), (150, 16, 24))},
    {  # 4. Seleção: camisa amarela 10, gola verde, segurando a bola
        "pose": "bola", "rosto": "sorriso", "medalha": False},
)


def criar_pedestal(x, pes, numero):
    """Pedestal no estilo do pódio do campeão: o mesmo criar_palco, com um cilindro só e uma placa na frente."""
    altura = BASE_PEDESTAL - pes
    rx, ry = 60, 11
    caixa = (x - rx - 8, pes - ry - 6, rx * 2 + 16, altura + ry * 2 + 14)
    img, pos = criar_palco(caixa=caixa, cilindros=((x, pes, rx, ry, altura, (30, 50, 118)),),
                           luzinhas=(x, pes + altura - 7, rx - 3, ry, 18), estrela_centro=None,
                           canhoes=((x, pes, rx - 6, ry - 2, (60, 58, 50)),))
    placa = texto_contornado(NOMES_ESTAGIOS[numero], 22, TEXTO, (6, 10, 26), 2)
    w = max(placa.get_width() + 16, 64)
    fundo = pygame.Surface((w, 20), pygame.SRCALPHA)
    pygame.draw.rect(fundo, (8, 12, 34, 230), fundo.get_rect(), border_radius=4)
    pygame.draw.rect(fundo, DOURADO, fundo.get_rect(), 1, border_radius=4)
    fundo.blit(placa, placa.get_rect(center=(w // 2, 11)))
    centro_placa = (x - pos[0], pes - pos[1] + ry + (altura - ry - 8) / 2)
    img.blit(fundo, fundo.get_rect(center=centro_placa))
    return img, pos


def ponto_bezier(a, c, b, k):
    return ((1 - k) ** 2 * a[0] + 2 * (1 - k) * k * c[0] + k * k * b[0],
            (1 - k) ** 2 * a[1] + 2 * (1 - k) * k * c[1] + k * k * b[1])


def caminho_rastro():
    """Pontos da curva dourada que passa pelos quatro estágios, de pedestal em pedestal."""
    pontos = []
    for i in range(3):
        a = (X_ESTAGIOS[i] + 44, PES_ESTAGIOS[i] - 4)
        b = (X_ESTAGIOS[i + 1] - 44, PES_ESTAGIOS[i + 1] - 4)
        c = ((a[0] + b[0]) / 2, min(a[1], b[1]) - 48)
        pontos += [ponto_bezier(a, c, b, j / 40) for j in range(41)]
    return pontos


def criar_rastro(pontos):
    """O rastro parado: um filete dourado discreto com um brilho em volta (para somar à tela)."""
    k = SUPER
    s = pygame.Surface((LARGURA * k, ALTURA * k))
    for i in range(3):
        trecho = [(x * k, y * k) for x, y in pontos[i * 41:(i + 1) * 41]]
        pygame.draw.lines(s, (70, 50, 12), False, trecho, 7 * k)
        pygame.draw.lines(s, (120, 90, 24), False, trecho, 2 * k)
    s = desfocar(pygame.transform.smoothscale(s, (LARGURA, ALTURA)), 0.5)
    for i in range(3):
        pygame.draw.aalines(s, (150, 112, 34), False, pontos[i * 41:(i + 1) * 41])
    return s


def criar_painel_objetivo():
    """Painel escuro com filete dourado: os três itens do jogo até os pênaltis da Copa, com pouco texto."""
    itens = []  # (ícone, rótulo) e setas entre eles, montados numa fila e depois centrados
    for desenho, nome, cor in ((desenhar_chuteira, "CHUTEIRA", TEXTO), (desenhar_energetico, "ENERGÉTICO", TEXTO),
                               (desenhar_camisa, "CAMISA AMARELA", TEXTO), (None, "PÊNALTIS DA COPA", AMARELO)):
        itens.append((desenho, texto_contornado(nome, 20, cor, (6, 10, 26), 2)))
    largura_icone, folga, largura_seta = 28, 5, 26
    conteudo = sum((largura_icone + folga if d else 0) + img.get_width() for d, img in itens) + largura_seta * 3
    w, h = conteudo + 70, 40
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    for x in range(w):
        borda = min(1, x / 50, (w - 1 - x) / 50)
        pygame.draw.line(s, (6, 10, 30, int(200 * borda)), (x, 0), (x, h))
        ouro = (235, 185, 40, int(230 * borda))
        s.set_at((x, 0), ouro)
        s.set_at((x, h - 1), ouro)
    x = 35
    for i, (desenho, img) in enumerate(itens):
        if desenho:
            if desenho is desenhar_chuteira:
                desenho(s, x + largura_icone / 2, 19, 0.9)
            else:
                desenho(s, x + largura_icone / 2, 19, 0.66)
            x += largura_icone + folga
        s.blit(img, img.get_rect(midleft=(x, 21)))
        x += img.get_width()
        if i < 3:
            pygame.draw.polygon(s, DOURADO, [(x + 10, 15), (x + 17, 20), (x + 10, 25)])
            x += largura_seta
    return s


def criar_aviso_perigos():
    """Linha curta embaixo do painel: o que tira vida e o que atrasa."""
    a = texto_contornado("Adversários tiram vida  ·  a lama deixa lento", 20, (215, 220, 235), (6, 10, 26), 2)
    return a


def criar_controles_mover(escala=0.85):
    """Pílula com as quatro setas em T invertido e a palavra MOVER (ou WASD)."""

    def e(v):
        return round(v * escala)
    lado = e(24)
    acao = texto_contornado("MOVER", e(28), TEXTO, (0, 0, 0), 2)
    wasd = texto_contornado("ou WASD", e(20), (200, 204, 220), (0, 0, 0), 2)
    h = lado * 2 + e(16)
    w = e(14) + lado * 3 + e(8) + e(12) + max(acao.get_width(), wasd.get_width()) + e(16)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, (6, 10, 26, 175), s.get_rect(), border_radius=e(20))
    pygame.draw.rect(s, (235, 185, 40, 140), s.get_rect(), 1, border_radius=e(20))
    x0, y0 = e(14), e(5)
    for rotulo, (cx, cy) in (("^", (1, 0)), ("<", (0, 1)), ("v", (1, 1)), (">", (2, 1))):
        r = pygame.Rect(x0 + cx * (lado + e(4)), y0 + cy * (lado + e(1)), lado, lado - e(3))
        desenhar_tecla(s, r, rotulo, escala * 0.75)
    tx = x0 + 3 * (lado + e(4)) + e(10)
    s.blit(acao, (tx, h // 2 - acao.get_height() + e(2)))
    s.blit(wasd, (tx, h // 2 + e(2)))
    return s


# ---------------------------------------------------------------- bordas 16:9 das telas de 800x600
# As telas de 800x600 vão no meio de uma tela de LARGURA_LARGA x 600 (16:9). Estas peças desenham o cenário
# que continua pelas bordas: o estádio (capa e campeão), espelhado a partir das beiradas, e o quarto (derrota).
LARGURA_BORDA_DIR = LARGURA_LARGA - MARGEM_LARGA - LARGURA  # 134 px; a da esquerda tem MARGEM_LARGA (133)


def espelhar_lados(img):
    """As duas bordas a partir de uma imagem de 800 px de largura: cada beirada espelhada para fora."""
    h = img.get_height()
    esq = pygame.transform.flip(img.subsurface((0, 0, MARGEM_LARGA, h)), True, False)
    dir_ = pygame.transform.flip(img.subsurface((LARGURA - LARGURA_BORDA_DIR, 0, LARGURA_BORDA_DIR, h)), True, False)
    return esq, dir_


def sombra_lados(forca=0.45):
    """Escurece as bordas em direção às pontas da janela (para multiplicar por cima delas)."""
    lados = []
    for w in (MARGEM_LARGA, LARGURA_BORDA_DIR):
        s = pygame.Surface((w, ALTURA))
        for x in range(w):
            fora = (x + 1) / w
            v = round(255 * (1 - forca * fora ** 1.4))
            pygame.draw.line(s, (v, v, v), (x, 0), (x, ALTURA))
        lados.append(s)
    lados[0] = pygame.transform.flip(lados[0], True, False)  # na esquerda, a ponta fica no x = 0
    return lados


def desenhar_lados(tela_larga, lados, y=0, flags=0):
    tela_larga.blit(lados[0], (0, y), special_flags=flags)
    tela_larga.blit(lados[1], (MARGEM_LARGA + LARGURA, y), special_flags=flags)


class LadosEstadio:
    """Bordas 16:9 do estádio noturno (capa e tela de campeão): céu, arquibancada e gramado espelhados,
    a torcida espelhada e animada junto com a do meio, a cobertura sem as torres (para não repetirem),
    a placa de LED correndo e a luz dos refletores."""

    def __init__(self, ceu, estadio, torcida, luzes, led):
        base = pygame.Surface((LARGURA, ALTURA))
        base.blit(ceu, (0, 0))
        base.blit(estadio, (0, 140))
        self.atras = espelhar_lados(base.convert())
        self.frente = espelhar_lados(criar_teto(torres=False))
        self.luz = espelhar_lados(luzes)
        self.sombra = sombra_lados()
        self.led = led
        self.torcida = []  # (índice do bloco, x espelhado na esquerda, x espelhado na direita, y, imagens viradas)
        for i, b in enumerate(torcida):
            x0, y0 = b["pos"]
            w = b["img"][0].get_width()
            x_esq = MARGEM_LARGA - (x0 + w) if x0 < MARGEM_LARGA else None
            x_dir = MARGEM_LARGA + 2 * LARGURA - (x0 + w) if x0 + w > LARGURA - LARGURA_BORDA_DIR else None
            if x_esq is not None or x_dir is not None:
                imgs = [pygame.transform.flip(img, True, False) for img in b["img"]]
                self.torcida.append((i, x_esq, x_dir, y0, imgs))

    def desenhar(self, tela_larga, desloc_led, torcida, luzes=1.0, escuridao=0, clarao=0):
        """torcida: (variante, quanto sobe) de cada bloco, igual ao meio. luzes: 0 a 1, refletores acesos.
        escuridao e clarao: camadas preta e branca por cima (0 a 255). O meio é desenhado depois, por cima."""
        desenhar_lados(tela_larga, self.atras)
        for i, x_esq, x_dir, y0, imgs in self.torcida:
            variante, dy = torcida[i]
            for x in (x_esq, x_dir):
                if x is not None:
                    tela_larga.blit(imgs[variante], (x, y0 - dy))
        desenhar_lados(tela_larga, self.frente)
        for x in range(MARGEM_LARGA - desloc_led - 2 * LARGURA, LARGURA_LARGA, LARGURA):  # a mesma placa do meio
            tela_larga.blit(self.led, (x, 345))
        if luzes > 0:
            if luzes < 1:
                luz = [l.copy() for l in self.luz]
                for l in luz:
                    l.fill((round(255 * luzes),) * 3, special_flags=pygame.BLEND_RGB_MULT)
            else:
                luz = self.luz
            desenhar_lados(tela_larga, luz, flags=pygame.BLEND_RGB_ADD)
        desenhar_lados(tela_larga, self.sombra, flags=pygame.BLEND_RGB_MULT)
        for cor, alfa in (((0, 0, 0), escuridao), ((255, 255, 255), clarao)):
            if alfa > 0:
                camada = pygame.Surface((LARGURA_LARGA, ALTURA))
                camada.fill(cor)
                camada.set_alpha(alfa)
                tela_larga.blit(camada, (0, 0))


def criar_lados_quarto():
    """Bordas 16:9 do quarto da derrota: o papel de parede listrado, o rodapé e o chão de tacos continuam,
    alinhados com o meio, e escurecem para as pontas, longe da luz do computador."""
    s = pygame.Surface((LARGURA_LARGA, ALTURA))
    s.fill((36, 40, 74))
    m = MARGEM_LARGA
    for x in range(m - 40 * (m // 40 + 1), LARGURA_LARGA, 40):  # listras com o mesmo passo do meio
        pygame.draw.rect(s, (40, 45, 80), (x, 0, 20, 478))
    pygame.draw.rect(s, (80, 58, 42), (0, 478, LARGURA_LARGA, ALTURA - 478))
    pygame.draw.rect(s, (55, 40, 30), (0, 470, LARGURA_LARGA, 8))  # rodapé
    for i, y in enumerate(range(478, ALTURA, 24)):
        pygame.draw.line(s, (62, 44, 32), (0, y), (LARGURA_LARGA, y), 2)
        inicio = m + (i % 2) * 70
        for x in range(inicio - 140 * (inicio // 140 + 1), LARGURA_LARGA, 140):
            pygame.draw.line(s, (62, 44, 32), (x, y), (x, y + 24), 2)
    desenhar_lados(s, sombra_lados(0.35), flags=pygame.BLEND_RGB_MULT)
    return s.convert()


class TelaInicial:
    """Capa do jogo: o estádio da tela de campeão, à noite e mais calmo, com os quatro estágios do jogador."""

    def __init__(self):
        rnd = random.Random(2026)
        self.rnd = random.Random()
        self.ceu = criar_ceu(rnd)
        self.estadio = criar_estadio(barro=True).convert_alpha()
        self.teto = criar_teto().convert_alpha()
        self.torcida = [{**b, "img": [i.convert_alpha() for i in b["img"]]} for b in criar_torcida(rnd, brilho=0.62)]
        self.led = criar_placa_led("DA VÁRZEA À COPA")
        alvo = (400, 360)
        self.luz_esq = criar_luzes(LAMPADAS[0], alvo)  # os mesmos refletores da tela de campeão (calculados uma vez)
        self.luz_dir = criar_luzes(LAMPADAS[1], alvo)
        self.luzes = self.luz_esq.copy()
        self.luzes.blit(self.luz_dir, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        self.halo = brilho_radial(72, 110, (70, 64, 40), 1.5)
        self.halo_selecao = brilho_radial(100, 132, (175, 145, 60), 1.3)
        self.flash = [brilho_radial(14, 14, (int(255 * k), int(255 * k), int(255 * k)), 1.6) for k in (1, 0.6, 0.3)]
        self.brilho_cometa = brilho_radial(16, 16, (200, 150, 50), 1.6)
        self.brilho_botao = brilho_radial(190, 46, (70, 52, 12), 1.4)

        # cada estágio: pedestal + jogador, já prontos
        self.estagios = []
        for i, (x, pes) in enumerate(zip(X_ESTAGIOS, PES_ESTAGIOS)):
            img, pes_img, _ = quadro_craque(0, None, ESTILOS_ESTAGIOS[i], ESCALA_ESTAGIO)
            pedestal, pos = criar_pedestal(x, pes, i)
            self.estagios.append((img.convert_alpha(), pes_img, pedestal.convert_alpha(), pos))
        self.sombra = pygame.Surface((70, 14), pygame.SRCALPHA)
        pygame.draw.ellipse(self.sombra, (0, 0, 20, 150), self.sombra.get_rect())
        self.sombra = desfocar(self.sombra, 0.4)
        self.rastro_pontos = caminho_rastro()
        self.rastro = criar_rastro(self.rastro_pontos).convert()

        self.titulo, self.titulo_mascara = criar_titulo("DA VÁRZEA À COPA", 92)
        self.titulo = self.titulo.convert_alpha()
        self.subtitulo = criar_subtitulo("Do campo de barro até a final da Copa do Mundo", 620).convert_alpha()
        self.painel = criar_painel_objetivo().convert_alpha()
        self.perigos = criar_aviso_perigos().convert_alpha()
        self.mover = criar_controles_mover().convert_alpha()
        self.botao_som = criar_botao("M", "SOM", 0.85).convert_alpha()
        self.botao_sair = criar_botao("ESC", "SAIR", 0.85).convert_alpha()
        botao = criar_botao("ESPAÇO", "COMEÇAR", 1.2, fundo=215, borda=230)
        self.botao = [pygame.transform.smoothscale_by(botao, 1 + 0.035 * i / 7).convert_alpha() for i in range(8)]
        self.ao_vivo = criar_ao_vivo().convert_alpha()
        self.escuro = pygame.Surface((LARGURA, ALTURA))
        self.lados = LadosEstadio(self.ceu, self.estadio, self.torcida, self.luzes, self.led)
        self.iniciar()

    def escuridao(self):
        """O quanto a cena ainda está escura na entrada (0 a 255), enquanto os refletores acendem."""
        t = self.t
        esq = t >= T_CAPA_LUZ_ESQ and not (T_CAPA_LUZ_ESQ + 0.04 < t < T_CAPA_LUZ_ESQ + 0.08)
        dir_ = t >= T_CAPA_LUZ_DIR and not (T_CAPA_LUZ_DIR + 0.04 < t < T_CAPA_LUZ_DIR + 0.08)
        if t < T_CAPA_LUZ_DIR + 0.08:
            return 205 - 85 * esq - 85 * dir_
        return int(lerp(35, 0, min(1, (t - T_CAPA_LUZ_DIR - 0.08) / 0.3)))

    def balanco_torcida(self):
        """Quanto cada bloco da torcida sobe neste quadro: quase parada, só balançando."""
        t = self.t
        return [(0, round(max(0.0, math.sin(t * 2.4 + b["fase"] * 2.3)) * 1.2)) for b in self.torcida]

    def desenhar_bordas(self, tela_larga, tela):
        """Monta a tela 16:9: o estádio continuando dos lados e a capa no meio."""
        self.lados.desenhar(tela_larga, int(self.t * 40) % 400, self.balanco_torcida(), escuridao=self.escuridao())
        tela_larga.blit(tela, (MARGEM_LARGA, 0))

    def iniciar(self):
        self.t = 0.0
        self.flashes = []

    def atualizar(self):
        self.t += 1 / FPS
        if self.rnd.random() < 0.05:  # poucos flashes: a capa é mais calma que a festa
            self.flashes.append([self.rnd.uniform(0, LARGURA), self.rnd.uniform(196, 330), 0])
        for f in self.flashes:
            f[2] += 1
        self.flashes = [f for f in self.flashes if f[2] < 5]

    def desenhar(self, tela):
        t = self.t
        tela.blit(self.ceu, (0, 0))
        tela.blit(self.estadio, (0, 140))
        for b, (_, dy) in zip(self.torcida, self.balanco_torcida()):  # torcida quase parada, só balançando
            tela.blit(b["img"][0], (b["pos"][0], b["pos"][1] - dy))
        tela.blit(self.teto, (0, 0))
        desenhar_bandeiras(tela, t * 0.6, BANDEIRAS_CAPA, 0.5)
        for x, y, idade in self.flashes:
            tela.blit(self.flash[min(2, idade // 2)], (x - 14, y - 14), special_flags=pygame.BLEND_RGB_ADD)
        desloc = int(t * 40) % 400
        tela.blit(self.led, (-desloc, 345))
        tela.blit(self.led, (LARGURA - desloc, 345))

        # refletores: o mesmo pisca-pisca da tela de campeão, mais rápido
        esq = t >= T_CAPA_LUZ_ESQ and not (T_CAPA_LUZ_ESQ + 0.04 < t < T_CAPA_LUZ_ESQ + 0.08)
        dir_ = t >= T_CAPA_LUZ_DIR and not (T_CAPA_LUZ_DIR + 0.04 < t < T_CAPA_LUZ_DIR + 0.08)
        if esq and dir_:
            tela.blit(self.luzes, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        elif esq or dir_:
            tela.blit(self.luz_esq if esq else self.luz_dir, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        escuridao = self.escuridao()
        if escuridao > 0:
            self.escuro.set_alpha(escuridao)
            tela.blit(self.escuro, (0, 0))

        self.desenhar_estagios(tela)
        self.desenhar_interface(tela)

    def desenhar_estagios(self, tela):
        t = self.t
        if t >= T_CAPA_RASTRO:
            k = min(1.0, (t - T_CAPA_RASTRO) / 0.4)
            self.rastro.set_alpha(int(255 * k))
            tela.blit(self.rastro, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        # o cometa percorre o rastro em ciclo e acende cada estágio por onde passa
        fase = ((t - T_CAPA_RASTRO) % CICLO_RASTRO) / (CICLO_RASTRO - 0.8) if t >= T_CAPA_RASTRO + 0.2 else -1
        for i, (img, pes, pedestal, pos) in enumerate(self.estagios):
            inicio = T_CAPA_ESTAGIO[i]
            if t < inicio:
                continue
            k = min(1.0, (t - inicio) / 0.3)
            sobe = round(14 * (1 - k) ** 2)
            alfa = int(255 * k)
            pedestal.set_alpha(alfa)
            tela.blit(pedestal, (pos[0], pos[1] + sobe))
            x, y = X_ESTAGIOS[i], PES_ESTAGIOS[i]
            perto = 0.0
            if 0 <= fase <= 1.1:  # quanto o cometa está perto deste estágio
                perto = max(0.0, 1 - abs(fase * 3 - i) * 2.2)
            if i == 3:  # o halo da Seleção, que respira devagar
                forca = 0.75 + 0.25 * math.sin(t * 2) + 0.4 * perto
                halo = self.halo_selecao.copy()
                halo.fill((int(255 * min(1, forca) * k),) * 3, special_flags=pygame.BLEND_RGB_MULT)
                tela.blit(halo, halo.get_rect(center=(x, y - 92 + sobe)), special_flags=pygame.BLEND_RGB_ADD)
            elif perto > 0:
                halo = self.halo.copy()
                halo.fill((int(150 * perto * k),) * 3, special_flags=pygame.BLEND_RGB_MULT)
                tela.blit(halo, halo.get_rect(center=(x, y - 92)), special_flags=pygame.BLEND_RGB_ADD)
            sombra = self.sombra
            sombra.set_alpha(alfa)
            tela.blit(sombra, sombra.get_rect(center=(x, y + 1 + sobe)))
            respira = math.sin(t * 2.1 + i * 1.6) * 1.4  # respiração e balanço, defasados entre si
            balanco = math.sin(t * 1.2 + i * 2.3) * 0.8
            img.set_alpha(alfa)
            tela.blit(img, (round(x - pes[0] + balanco), round(y - pes[1] + respira * 0.6 - abs(respira) * 0.4 + sobe)))
        if 0 <= fase <= 1:
            self.desenhar_cometa(tela, fase)

    def desenhar_cometa(self, tela, fase):
        pontos = self.rastro_pontos
        n = len(pontos) - 1
        for j in range(14):  # cauda
            pos = fase * n - j * 1.6
            if pos < 0:
                break
            x, y = pontos[min(n, int(pos))]
            r = max(1, 4.5 - j * 0.3)
            cor = lerp_cor((255, 248, 210), (150, 100, 20), j / 14)
            pygame.draw.circle(tela, cor, (x, y), r)
        x, y = pontos[min(n, int(fase * n))]
        tela.blit(self.brilho_cometa, (x - 16, y - 16), special_flags=pygame.BLEND_RGB_ADD)
        pygame.draw.circle(tela, BRANCO, (x, y), 2.5)

    def desenhar_interface(self, tela):
        t = self.t
        tela.blit(self.ao_vivo, (12, 10))
        if int(t * 2) % 2 == 0:
            pygame.draw.circle(tela, BRANCO, (21, 19), 3)

        if t >= T_CAPA_TITULO:  # título: mesmo quique da tela de campeão, depois o reflexo de tempos em tempos
            pousou = T_CAPA_TITULO + DUR_TITULO
            img = titulo_pousando(self.titulo, min(1.0, (t - T_CAPA_TITULO) / DUR_TITULO))
            tela.blit(img, img.get_rect(center=(400, 66)))
            ciclo = (t - pousou - 0.6) % 4.0
            if t > pousou + 0.6 and ciclo < 0.7:
                reflexo_titulo(tela, self.titulo, self.titulo_mascara, (400, 66), ciclo / 0.7)
        inicio_sub = T_CAPA_TITULO + DUR_TITULO - 0.05
        if t >= inicio_sub:
            k = min(1.0, (t - inicio_sub) / 0.3)
            self.subtitulo.set_alpha(int(255 * k))
            tela.blit(self.subtitulo, self.subtitulo.get_rect(center=(400, 122 + round(8 * (1 - k) ** 2))))

        if t < T_CAPA_INTERFACE:
            return
        k = min(1.0, (t - T_CAPA_INTERFACE) / 0.3)
        alfa = int(255 * k)
        for img, pos in ((self.painel, self.painel.get_rect(midtop=(400, 476))),
                         (self.perigos, self.perigos.get_rect(midtop=(400, 519))),
                         (self.mover, self.mover.get_rect(midleft=(14, 564))),
                         (self.botao_som, self.botao_som.get_rect(midright=(LARGURA - 14 - self.botao_sair.get_width() - 10, 564))),
                         (self.botao_sair, self.botao_sair.get_rect(midright=(LARGURA - 14, 564)))):
            img.set_alpha(alfa)
            tela.blit(img, pos)

        # botão de começar: surge com um quique curto e depois pulsa devagar (sem piscar)
        kb = min(1.0, (t - T_CAPA_INTERFACE - 0.1) / 0.35)
        if kb <= 0:
            return
        pulso = (math.sin((t - T_CAPA_INTERFACE) * 3.2) + 1) / 2 if kb >= 1 else 0
        img = self.botao[round(pulso * 7)]
        if kb < 1:
            img = titulo_pousando(self.botao[0], kb)
        centro = (400, 564)
        brilho = self.brilho_botao.copy()
        brilho.fill((int(255 * (0.45 + 0.55 * pulso) * kb),) * 3, special_flags=pygame.BLEND_RGB_MULT)
        tela.blit(brilho, brilho.get_rect(center=centro), special_flags=pygame.BLEND_RGB_ADD)
        tela.blit(img, img.get_rect(center=centro))


# ======================================================================================
# TELA DE CAMPEÃO: a mesma arte da capa (estádio à noite, refletores, torcida), com o jogador
# erguendo a taça, fogos e confetes. Aparece quando o jogador vence a final dos pênaltis.
# ======================================================================================
PES_CRAQUE = (400, 494)  # pés do jogador, no alto do pódio


OURO = [(0.0, (104, 60, 8)), (0.16, (196, 134, 28)), (0.33, (255, 240, 170)), (0.46, (248, 200, 70)),
        (0.72, (206, 140, 28)), (0.9, (140, 84, 14)), (1.0, (96, 56, 8))]


CORES_FESTA = [AMARELO, VERDE, AZUL, BRANCO, DOURADO, (70, 205, 110)]


CEU_NOITE = (30, 26, 62)  # cor para onde somem as faíscas dos fogos


# momentos da entrada, em segundos desde que a tela aparece
T_LUZ_ESQ, T_LUZ_DIR = 0.25, 0.45  # os refletores acendem


T_ERGUER, DUR_ERGUER = 0.55, 0.8  # o jogador ergue a taça


T_FESTA = 1.65  # o título pousa; começam fogos, confetes e a explosão da torcida


T_SUBTITULO = 1.9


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
        self.lados = LadosEstadio(self.ceu, self.estadio, self.torcida, self.luzes, self.led)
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

    def pulos_torcida(self):
        """Cada bloco da torcida neste quadro: (braços para cima?, quanto sobe), com pulos e a ola."""
        t = self.t
        excit = self.excitacao()
        x_ola = ((t - T_FESTA - 3) * 300) % 1600 - 200 if t > T_FESTA + 3 else -999
        estado = []
        for b in self.torcida:
            onda = math.exp(-((b["x"] - x_ola) / 80) ** 2)
            cima = onda > 0.35 or (math.sin(t * 2.1 + b["fase"] * 2.3) + 1) / 2 < excit
            dy = round(max(0.0, math.sin(t * 9 + b["fase"])) * 2.6 * excit + 3 * onda)
            estado.append((int(cima), dy))
        return estado

    def escuridao(self):
        """O quanto a cena ainda está escura na entrada (0 a 255), enquanto os refletores acendem."""
        t = self.t
        esq = t >= T_LUZ_ESQ and not (T_LUZ_ESQ + 0.05 < t < T_LUZ_ESQ + 0.1)
        dir_ = t >= T_LUZ_DIR and not (T_LUZ_DIR + 0.05 < t < T_LUZ_DIR + 0.1)
        if t < T_LUZ_DIR + 0.1:
            return 205 - 85 * esq - 85 * dir_
        return int(lerp(35, 0, min(1, (t - T_LUZ_DIR - 0.1) / 0.35)))

    def desenhar_bordas(self, tela_larga, tela):
        """Monta a tela 16:9: o estádio em festa continuando dos lados e a tela de campeão no meio."""
        t = self.t
        clarao = int(70 * (1 - (t - T_FESTA) / 0.3)) if T_FESTA <= t < T_FESTA + 0.3 else 0
        self.lados.desenhar(tela_larga, int(t * 50) % 400, self.pulos_torcida(), escuridao=self.escuridao(),
                            clarao=clarao)
        tela_larga.blit(tela, (MARGEM_LARGA, 0))

    def desenhar(self, tela):
        t = self.t
        tela.blit(self.ceu, (0, 0))
        self.desenhar_fogos(tela)
        tela.blit(self.estadio, (0, 140))

        for b, (cima, dy) in zip(self.torcida, self.pulos_torcida()):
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
        escuridao = self.escuridao()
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
        desenhar_bandeiras(tela, self.t)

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
            img = titulo_pousando(self.titulo, min(1.0, (t - inicio) / DUR_TITULO))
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
        reflexo_titulo(tela, self.titulo, self.titulo_mascara, (400, 54), k)


# ---------------------------------------------------------------- telas
def desenhar_menu(tela, capa):
    """Tela inicial: a capa animada (TelaInicial)."""
    capa.desenhar(tela)


def desenhar_aviso_espaco(tela, acao, centro, t, piscar=True):
    """Tecla ESPAÇO + texto de grafite. Pisca como o aviso original."""
    k = tecla("ESPAÇO")
    txt = texto_grafite(acao, 24, AMARELO_GRAFITE, TINTA, borda=2, prof=2)
    w = k.get_width() + 10 + txt.get_width()
    x = centro[0] - w // 2
    tela.blit(k, k.get_rect(midleft=(x, centro[1])))
    if not piscar or int(t * 2) % 2 == 0:
        tela.blit(txt, txt.get_rect(midleft=(x + k.get_width() + 10, centro[1] - 2)))


def desenhar_transicao(tela, numero, t):
    escurecer(tela, 195)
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
                  "Quartas, semi e final, com coletivas no meio: traga o hexa!"]
    img = pygame.transform.rotate(texto_grafite(titulo, 40, largura_max=760), 2)
    tela.blit(img, img.get_rect(center=(LARGURA // 2, 78)))

    # antes -> item -> depois, em cartazes colados
    for cx, visual, humor, giro in ((200, VISUAL_JOGADOR[numero], None, -3), (600, VISUAL_JOGADOR[numero + 1], "feliz", 3)):
        papel = pygame.Surface((150, 180), pygame.SRCALPHA)
        pygame.draw.rect(papel, (0, 0, 0, 115), (8, 8, 142, 172))
        pygame.draw.rect(papel, TINTA, (0, 0, 142, 172))
        pygame.draw.rect(papel, PAPEL, (3, 3, 136, 166))
        jogador = pygame.Surface((110, 160), pygame.SRCALPHA)
        desenhar_pessoa(jogador, 55, 82, visual, 2.2, humor=humor)
        jogador = com_contorno(jogador, TINTA, 2)
        papel.blit(jogador, jogador.get_rect(center=(71, 86)))
        papel = pygame.transform.rotate(papel, giro)
        tela.blit(papel, papel.get_rect(center=(cx, 250)))
        pygame.draw.rect(tela, (239, 228, 201), (cx - 27, 158, 54, 16))  # fita crepe
    desenhar_brilho(tela, 400, 245, t, 44)
    if numero == 1:
        desenhar_chuteira(tela, 400, 250, 1.8)
    elif numero == 2:
        desenhar_energetico(tela, 400, 245, 1.8)
    else:
        desenhar_camisa(tela, 400, 245, 1.6)
    seta_grafite(tela, 312, 250)
    seta_grafite(tela, 488, 250)

    for i, l in enumerate(linhas):
        frase = texto_letreiro(l.upper(), 21, TEXTO if i else AMARELO_GRAFITE, TINTA, 2)
        tela.blit(frase, frase.get_rect(center=(LARGURA // 2, 395 + i * 36)))
    desenhar_aviso_espaco(tela, "PARA CONTINUAR", (LARGURA // 2, 548), t)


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


# ---------------------------------------------------------------- coletiva de imprensa (Reigns)
# Entre as fases dos pênaltis (antes da semifinal e antes da final). Os efeitos dela valem para os pênaltis
# da fase seguinte (penaltis.py): reserva bate a 1ª, seta mais rápida, força mais rápida e goleiro que lê o canto.
FASES_COPA = (("quartas", "QUARTAS DE FINAL", 2), ("semifinal", "SEMIFINAL", 3), ("final", "FINAL", 3))  # imagem, nome e gols para passar
LIMITE_BAIXO_PILAR = 25
LIMITE_ALTO_PILAR = 80
PERGUNTAS_POR_COLETIVA = 2
VEL_DIGITACAO = 45  # letras por segundo da pergunta aparecendo na tela
DUR_ENTRADA_RESPOSTA = 0.22  # segundos de cada resposta aparecendo, depois que a pergunta termina
ATRASO_ENTRE_RESPOSTAS = 0.07
T_CARIMBO = 0.6  # quando o jogador é cortado: segundos até o carimbo cair
T_LIBERA_CORTE = 0.9  # e até o ESPAÇO voltar a funcionar

# manchete da repercussão: o que sai na TV quando a resposta sobe ou derruba cada pilar
MANCHETES = {
    "tecnico": ("TÉCNICO APROVA", "TÉCNICO FECHA A CARA"),
    "torcida": ("TORCIDA VIBRA", "TORCIDA VAIA"),
    "elenco": ("ELENCO FECHA COM O CAMISA 10", "VESTIÁRIO ESTRANHA"),
    "midia": ("FALA VIRALIZA", "IMPRENSA CRITICA"),
}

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



# ---- arte da coletiva: a mesma da capa e da tela de campeão (noite, dourado, painéis escuros com filete)
# A coletiva é desenhada direto em 1280x720 (16:9), o tamanho da janela, sem faixas dos lados.
LARGURA_COLETIVA, ALTURA_COLETIVA = 1280, 720
CENTRO_COLETIVA = LARGURA_COLETIVA // 2
Y_CENA, Y_CENA_FIM = 222, 452  # faixa da sala de imprensa
X_REPORTER, PES_REPORTER = 170, 446
X_ENTREVISTADO, PES_ENTREVISTADO = 1070, 466
ESCALA_COLETIVA = 0.66
_arte_coletiva = {}


def painel_escuro(w, h, raio=10, alfa=210, borda=DOURADO, espessura=1, fundo=(6, 10, 30)):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, (*fundo, alfa), s.get_rect(), border_radius=raio)
    if borda:
        pygame.draw.rect(s, (*borda, 230), s.get_rect(), espessura, border_radius=raio)
    return s


def estilo_reporter(cor):
    """Roupa do repórter para o quadro_craque: camisa da emissora, calça e sapatos escuros."""
    return {"camisa": (cor, lerp_cor(cor, (0, 0, 0), 0.35), lerp_cor(cor, (255, 255, 255), 0.3)),
            "calcao": ((40, 42, 56), (22, 24, 34), (70, 74, 92)), "meia": ((40, 42, 56), (22, 24, 34), (70, 74, 92)),
            "faixa_meia": None, "chuteira": ((28, 28, 34), (12, 12, 16), (90, 90, 100)), "pose": "baixo",
            "rosto": "confiante", "gola": "redonda", "medalha": False, "numero": None, "punho": None,
            "listra_calcao": False}


def criar_sala_imprensa():
    """A parte parada: céu de fundo, parede de patrocínio iluminada e a vinheta."""
    w, h = LARGURA_COLETIVA, ALTURA_COLETIVA
    s = faixa_gradiente(w, h, [(0, (5, 7, 22)), (0.35, (16, 18, 46)), (1, (8, 10, 26))]).convert()
    parede = pygame.Rect(0, Y_CENA, w, Y_CENA_FIM - Y_CENA)
    pygame.draw.rect(s, (20, 26, 58), parede)
    f = pygame.font.Font(None, 19)
    for fila, y in enumerate(range(Y_CENA + 12, Y_CENA_FIM - 24, 48)):  # placas da parede de patrocínio
        for x in range(-48 + (fila % 2) * 72, w, 144):
            placa = pygame.Rect(x, y, 130, 36)
            pygame.draw.rect(s, (28, 36, 76), placa, border_radius=5)
            img = f.render("COPA DO MUNDO", True, (58, 72, 124))
            s.blit(img, img.get_rect(center=(placa.centerx + 10, placa.centery)))
            pygame.draw.polygon(s, (90, 78, 40), estrela(placa.x + 13, placa.centery, 6, 2.6))
    for cx, cy, rx, ry, cor in ((420, Y_CENA, 340, 180, (46, 44, 40)),
                                (X_ENTREVISTADO, Y_CENA + 48, 210, 180, (60, 56, 44))):
        s.blit(brilho_radial(rx, ry, cor, 1.4), (cx - rx, cy - ry), special_flags=pygame.BLEND_RGB_ADD)
    pygame.draw.line(s, DOURADO, (0, Y_CENA - 1), (w, Y_CENA - 1), 1)
    pygame.draw.line(s, DOURADO, (0, Y_CENA_FIM), (w, Y_CENA_FIM), 1)
    vinheta = brilho_radial(900, 460, (255, 255, 255), 0.9)
    escuro = pygame.Surface(s.get_size())
    escuro.fill((120, 120, 132))
    escuro.blit(vinheta, (w // 2 - 900, h // 2 - 460), special_flags=pygame.BLEND_RGB_ADD)
    s.blit(escuro, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    return s


def criar_mesa():
    """Mesa da coletiva com os microfones das emissoras, na frente do jogador."""
    s = pygame.Surface((LARGURA_COLETIVA, ALTURA_COLETIVA), pygame.SRCALPHA)
    topo = 402
    microfones = ((X_ENTREVISTADO - 36, (225, 55, 55)), (X_ENTREVISTADO, (245, 195, 45)),
                  (X_ENTREVISTADO + 36, (70, 180, 240)))
    for (mx, cor), inclina in zip(microfones, (10, 0, -10)):
        pygame.draw.line(s, (150, 156, 176), (mx, topo), (mx + inclina, 382), 4)
        pygame.draw.rect(s, cor, (mx + inclina - 8, 376, 17, 10), border_radius=3)
        pygame.draw.circle(s, (40, 40, 48), (mx + inclina, 375), 6)
    mesa = pygame.Rect(X_ENTREVISTADO - 170, topo, LARGURA_COLETIVA - (X_ENTREVISTADO - 170), Y_CENA_FIM - topo)
    pygame.draw.rect(s, (22, 38, 96), mesa)
    pygame.draw.rect(s, (34, 56, 130), (mesa.x, mesa.y, mesa.w, 8))
    pygame.draw.line(s, DOURADO, (mesa.x, mesa.y + 8), (mesa.right, mesa.y + 8), 2)
    for i in range(1, mesa.w // 22):  # luzinhas na frente da mesa, como no pódio
        pygame.draw.circle(s, (255, 230, 160), (mesa.x + i * 22, mesa.bottom - 11), 1.8)
    return s


def criar_plateia():
    """Jornalistas sentados em primeiro plano, em silhueta: cabeças e ombros com um filete de luz,
    alguns celulares erguidos com a tela acesa e câmeras de TV no ombro. Deixa livres o repórter e a mesa."""
    s = pygame.Surface((LARGURA_COLETIVA, ALTURA_COLETIVA), pygame.SRCALPHA)
    rnd = random.Random(11)
    corpo, cabeca, filete = (10, 12, 30), (15, 17, 38), (70, 72, 110)
    x = -12
    while x < X_ENTREVISTADO - 190:
        if X_REPORTER - 60 < x < X_REPORTER + 62:  # o repórter fica à vista
            x = X_REPORTER + 62
            continue
        r = rnd.uniform(15, 19)
        hy = Y_CENA_FIM - rnd.uniform(20, 28)
        ombros = pygame.Rect(0, 0, r * 3.4, 60)
        ombros.midtop = (x, hy + r * 0.7)
        pygame.draw.rect(s, corpo, ombros, border_radius=round(r))
        pygame.draw.arc(s, filete, ombros, math.radians(35), math.radians(145), 2)
        pygame.draw.circle(s, cabeca, (x, hy), r)
        pygame.draw.arc(s, filete, (x - r, hy - r, r * 2, r * 2), math.radians(40), math.radians(140), 2)
        extra = rnd.random()
        if extra < 0.3:  # celular erguido, gravando
            lado = rnd.choice((-1, 1))
            mao = (x + lado * r * 1.5, hy - 26)
            pygame.draw.line(s, corpo, (x + lado * r * 1.2, hy + r), mao, 7)
            cel = pygame.Rect(0, 0, 13, 21)
            cel.midbottom = (mao[0], mao[1] + 4)
            pygame.draw.rect(s, (20, 20, 26), cel, border_radius=3)
            pygame.draw.rect(s, (150, 190, 245), cel.inflate(-4, -5), border_radius=2)
        elif extra < 0.45 and abs(x - X_REPORTER) > 140:  # câmera de TV no ombro (longe do repórter)
            cam = pygame.Rect(0, 0, 48, 26)
            cam.midleft = (x - 6, hy - 2)
            pygame.draw.rect(s, (22, 24, 34), cam, border_radius=4)
            pygame.draw.rect(s, (50, 52, 70), cam, 1, border_radius=4)
            pygame.draw.circle(s, (30, 32, 44), (cam.right + 4, cam.centery), 10)
            pygame.draw.circle(s, (90, 120, 170), (cam.right + 4, cam.centery), 6)
            pygame.draw.circle(s, (230, 50, 50), (cam.x + 8, cam.y + 7), 3)
        x += rnd.uniform(52, 66)
    return s


def criar_carimbo():
    """Carimbo vermelho "CORTADO!", com falhas de tinta, um pouco torto."""
    vermelho = (215, 40, 40, 255)
    img = texto_contornado("CORTADO!", 118, vermelho[:3], vermelho[:3], 1)
    w, h = img.get_width() + 60, img.get_height() + 34
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, vermelho, s.get_rect(), 8, border_radius=14)
    pygame.draw.rect(s, vermelho, s.get_rect().inflate(-22, -22), 3, border_radius=8)
    s.blit(img, img.get_rect(center=(w // 2, h // 2 + 3)))
    rnd = random.Random(4)
    for _ in range(380):  # falhas de tinta
        pygame.draw.circle(s, (0, 0, 0, 0), (rnd.uniform(0, w), rnd.uniform(0, h)), rnd.uniform(0.8, 2.6))
    return pygame.transform.rotozoom(s, 8, 1.0)


def arte_coletiva():
    """Monta uma vez (na primeira coletiva) o que não muda: sala, mesa, jogador e repórteres."""
    if not _arte_coletiva:
        a = _arte_coletiva
        a["sala"] = criar_sala_imprensa()
        a["mesa"] = criar_mesa().convert_alpha()
        estilo = dict(ESTILOS_ESTAGIOS[3], pose="baixo")
        a["jogador"] = {}
        for rosto in ("confiante", "sorriso", "triste"):
            img, pes, _ = quadro_craque(0, None, dict(estilo, rosto=rosto), ESCALA_COLETIVA)
            a["jogador"][rosto] = (img.convert_alpha(), pes)
        a["reporteres"] = []
        for _, visual, _ in REPORTERES:
            img, pes, _ = quadro_craque(0, None, estilo_reporter(visual["camisa"]), ESCALA_COLETIVA)
            a["reporteres"].append((img.convert_alpha(), pes))
        a["sombra"] = desfocar(pygame.transform.smoothscale(painel_escuro(72, 14, 7, 160, None, fundo=(0, 0, 10)), (72, 14)), 0.4)
        ao_vivo = criar_ao_vivo()
        a["ao_vivo"] = pygame.transform.smoothscale(ao_vivo, (round(ao_vivo.get_width() * 1.2),
                                                              round(ao_vivo.get_height() * 1.2))).convert_alpha()
        a["brilho"] = brilho_radial(600, 48, (60, 46, 12), 1.4)
        a["botao_continuar"] = criar_botao("ESPAÇO", "CONTINUAR", 1.2, fundo=215, borda=230).convert_alpha()
        a["botao_campo"] = criar_botao("ESPAÇO", "ENTRAR EM CAMPO", 1.2, fundo=215, borda=230).convert_alpha()
        a["ajuda"] = [criar_botao("1 2 3", "RESPONDER", 0.8).convert_alpha(),
                      criar_botao("ESPAÇO", "CONFIRMAR", 0.8).convert_alpha()]
        a["titulos"] = {}
        a["plateia"] = criar_plateia().convert_alpha()
        a["carimbo"] = criar_carimbo().convert_alpha()
        a["flash"] = [brilho_radial(22, 22, (round(255 * k),) * 3, 1.6) for k in (1, 0.6, 0.3)]
        a["ponta"] = brilho_radial(16, 16, (200, 190, 150), 1.5)  # brilho na ponta da barra que se mexe
    return _arte_coletiva


def titulo_coletiva(msg):
    a = arte_coletiva()
    if msg not in a["titulos"]:
        img, mascara = criar_titulo(msg, 70)
        a["titulos"][msg] = (img.convert_alpha(), mascara)
    return a["titulos"][msg]


def botao_pulsando(tela, img, brilho, centro, t):
    """O botão grande da capa: pulsa devagar, sem piscar."""
    pulso = (math.sin(t * 3.2) + 1) / 2
    b = brilho.copy()
    b.fill((int(255 * (0.4 + 0.6 * pulso)),) * 3, special_flags=pygame.BLEND_RGB_MULT)
    tela.blit(b, b.get_rect(center=centro), special_flags=pygame.BLEND_RGB_ADD)
    tam = 1 + 0.03 * pulso
    img = pygame.transform.smoothscale(img, (round(img.get_width() * tam), round(img.get_height() * tam)))
    tela.blit(img, img.get_rect(center=centro))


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
        self.quadros = 0  # quadros desde o começo da coletiva (animações)
        self.flashes = []  # [x, y, idade] dos flashes de câmera na parede
        self.pilar_derrota = None  # chave do pilar que cortou o jogador
        self.polemica = False  # a última resposta mexeu forte nos pilares: mais flashes
        self.mudar_etapa("pergunta")

    def mudar_etapa(self, etapa):
        self.etapa = etapa
        self.inicio_etapa = self.quadros
        self.digitado = 0.0  # letras da pergunta já na tela
        self.fim_digitacao = None  # quadro em que a pergunta terminou de aparecer

    def tempo_etapa(self):
        return (self.quadros - self.inicio_etapa) / FPS

    def completar_digitacao(self):
        """Mostra a pergunta inteira de uma vez. Devolve True se ainda estava aparecendo."""
        if self.fim_digitacao is not None:
            return False
        self.digitado = len(self.pergunta_atual()[2])
        self.fim_digitacao = self.quadros
        return True

    def respostas_liberadas(self):
        return self.etapa == "pergunta" and self.fim_digitacao is not None

    def entrada_resposta(self, i):
        """De 0 a 1: o quanto a resposta i já apareceu (todas esperam a pergunta terminar)."""
        if self.fim_digitacao is None:
            return 0.0
        tt = (self.quadros - self.fim_digitacao) / FPS - i * ATRASO_ENTRE_RESPOSTAS
        return limitar(tt / DUR_ENTRADA_RESPOSTA, 0.0, 1.0)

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
        if self.respostas_liberadas():
            self.selecionada = (self.selecionada + delta) % 3

    def escolher_indice(self, idx):
        if self.etapa == "pergunta" and not self.respostas_liberadas():
            self.completar_digitacao()  # qualquer tecla enquanto a pergunta aparece só completa o texto
        elif self.etapa == "pergunta" and 0 <= idx < 3:
            self.selecionada = idx
            self.confirmar()

    def confirmar(self):
        if self.etapa == "pergunta":
            if self.completar_digitacao():
                return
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
                    self.pilar_derrota = chave
                elif novo >= 100 and not self.eliminado:
                    self.eliminado = True
                    self.motivo_derrota = p["derrota_cem"]
                    self.pilar_derrota = chave
            self.polemica = self.eliminado or max(abs(d) for d in efeitos.values()) >= 16
            self.mudar_etapa("reacao")
        elif self.etapa == "reacao":
            if self.eliminado:
                if self.tempo_etapa() >= T_LIBERA_CORTE:  # o corte não pode ser pulado antes do carimbo
                    self.concluida = True
                return
            self.indice += 1
            if self.indice < len(self.perguntas):
                self.selecionada = 0
                self.mudar_etapa("pergunta")
            else:
                self.mudar_etapa("resumo")
        elif self.etapa == "resumo":
            self.concluida = True

    def clicar(self, pos):
        if self.etapa == "pergunta":
            if not self.respostas_liberadas():
                self.completar_digitacao()
                return
            for i, rect in enumerate(self.rects_opcoes):
                if rect.collidepoint(pos):
                    self.escolher_indice(i)
                    return
        else:
            self.confirmar()

    def atualizar_hover(self, pos):
        if self.respostas_liberadas():
            for i, rect in enumerate(self.rects_opcoes):
                if rect.collidepoint(pos):
                    self.selecionada = i
                    return

    def manchete(self):
        """A manchete da repercussão: o pilar que mais subiu e o que mais caiu."""
        if self.eliminado:
            return self.motivo_derrota[0]
        subiu = max(self.deltas_atuais, key=self.deltas_atuais.get)
        caiu = min(self.deltas_atuais, key=self.deltas_atuais.get)
        partes = []
        if self.deltas_atuais[subiu] > 0:
            partes.append(MANCHETES[subiu][0])
        if self.deltas_atuais[caiu] < 0:
            partes.append(MANCHETES[caiu][1])
        return ", MAS ".join(partes) if len(partes) == 2 else (partes[0] if partes else "COLETIVA MORNA")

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
        self.quadros += 1
        for chave, alvo in self.valores.items():
            self.valores_visuais[chave] = lerp(self.valores_visuais[chave], alvo, 0.16)
        if self.etapa == "pergunta" and self.fim_digitacao is None:  # a pergunta aparecendo letra por letra
            self.digitado += VEL_DIGITACAO / FPS
            if self.digitado >= len(self.pergunta_atual()[2]):
                self.fim_digitacao = self.quadros
        # flashes de câmera: de vez em quando, e uma rajada logo depois de cada resposta
        chance = 0.025
        if self.etapa == "reacao" and self.tempo_etapa() < 1.0:
            chance = 0.3 if self.polemica else 0.08
        if random.random() < chance:
            self.flashes.append([random.uniform(20, LARGURA_COLETIVA - 20),
                                 random.uniform(Y_CENA + 14, Y_CENA_FIM - 70), 0])
        for f in self.flashes:
            f[2] += 1
        self.flashes = [f for f in self.flashes if f[2] < 6]

    def desenhar_pilar(self, tela, i, impactos_preview, tremor=0):
        """Um pilar: nome, valor, barra com as zonas de risco, a prévia da resposta marcada e,
        na repercussão, o brilho na ponta da barra e quanto ela mudou, subindo e sumindo."""
        a = arte_coletiva()
        p = PILARES_ENTREVISTA[i]
        chave = p["chave"]
        val = self.valores_visuais[chave]
        real = self.valores[chave]
        em_risco = real <= LIMITE_BAIXO_PILAR or real >= LIMITE_ALTO_PILAR
        caixa = pygame.Rect(33 + i * 308 + tremor, 136, 290, 70)
        tela.blit(painel_escuro(caixa.w, caixa.h, 10, 205, (235, 75, 65) if em_risco else DOURADO), caixa)
        cor_nome = (255, 125, 105) if em_risco else TEXTO
        nome = texto_contornado(p["nome"].upper(), 26, cor_nome, (6, 10, 26), 2)
        if "altura_nome" not in a:  # todos os nomes na mesma linha de base, com ou sem acento
            a["altura_nome"] = texto_contornado("ELENCO", 26, TEXTO, (6, 10, 26), 2).get_height()
        nome_r = nome.get_rect(bottomleft=(caixa.x + 12, caixa.y + 7 + a["altura_nome"]))
        tela.blit(nome, nome_r)
        valor = texto_contornado(f"{round(val)}", 29, AMARELO if not em_risco else (255, 125, 105), (6, 10, 26), 2)
        valor_r = valor.get_rect(topright=(caixa.right - 12, caixa.y + 5))
        tela.blit(valor, valor_r)
        barra = pygame.Rect(caixa.x + 12, caixa.y + 42, caixa.w - 24, 14)
        pygame.draw.rect(tela, (26, 30, 52), barra, border_radius=6)
        pygame.draw.rect(tela, (92, 30, 36), (barra.x, barra.y, round(barra.w * 0.25), barra.h), border_radius=6)
        pygame.draw.rect(tela, (92, 30, 36), (barra.x + round(barra.w * 0.8), barra.y, barra.w - round(barra.w * 0.8),
                                              barra.h), border_radius=6)
        cheio = max(5, round(barra.w * val / 100))
        pygame.draw.rect(tela, (235, 75, 65) if em_risco else p["cor"], (barra.x, barra.y, cheio, barra.h), border_radius=6)
        pygame.draw.rect(tela, (235, 185, 40, 200), barra, 1, border_radius=6)
        if self.etapa == "pergunta" and chave in impactos_preview:  # a resposta marcada mexe neste pilar
            raio = 6 if abs(impactos_preview[chave]) >= 14 else 4
            pygame.draw.circle(tela, AMARELO, (barra.centerx, barra.bottom + 7), raio)
        if self.etapa == "reacao" and chave in self.deltas_atuais:
            ponta = (barra.x + cheio, barra.centery)
            if abs(val - real) > 0.4:  # a barra ainda está correndo
                tela.blit(a["ponta"], a["ponta"].get_rect(center=ponta), special_flags=pygame.BLEND_RGB_ADD)
            tt = self.tempo_etapa()
            if tt < 1.4:  # quanto mudou: sai da ponta da barra, sobe e some
                d = self.deltas_atuais[chave]
                dimg = texto_contornado(f"{d:+d}", 28, (95, 230, 125) if d > 0 else (255, 105, 95), (6, 10, 26), 2)
                k = tt / 1.4
                dimg.set_alpha(255 if tt < 0.7 else round(255 * (1 - (tt - 0.7) / 0.7)))
                meia = dimg.get_width() / 2  # sobe da ponta da barra, mas no vão entre o nome e o valor
                x = limitar(ponta[0], nome_r.right + 8 + meia, valor_r.left - 8 - meia)
                tela.blit(dimg, dimg.get_rect(midbottom=(x, barra.y - 2 - round(26 * (1 - (1 - k) ** 2)))))

    def desenhar_pilares(self, tela, impactos_preview):
        """Cabeçalho de transmissão: selo AO VIVO, título dourado, subtítulo e os 4 pilares em painéis."""
        a = arte_coletiva()
        t = self.quadros / FPS
        tela.blit(a["ao_vivo"], (16, 14))
        if int(t * 2) % 2 == 0:
            pygame.draw.circle(tela, BRANCO, (27, 25), 4)
        proxima = FASES_COPA[self.fase_origem + 1][1]
        titulo, mascara = titulo_coletiva(f"COLETIVA PRÉ-{proxima}")
        img = titulo_pousando(titulo, min(1.0, t / DUR_TITULO))
        centro_titulo = (CENTRO_COLETIVA, 52)
        tela.blit(img, img.get_rect(center=centro_titulo))
        ciclo = (t - 1.0) % 5.0
        if t > 1.0 and ciclo < 0.7:
            reflexo_titulo(tela, titulo, mascara, centro_titulo, ciclo / 0.7)
        sub = (f"Pergunta {min(self.indice + 1, len(self.perguntas))} de {len(self.perguntas)}"
               if self.etapa != "resumo" else "Resumo pré-jogo") + "  ·  0 ou 100 num pilar: cortado"
        chave_sub = ("sub", sub)
        if chave_sub not in a["titulos"]:
            a["titulos"][chave_sub] = criar_subtitulo(sub, 860).convert_alpha()
        tela.blit(a["titulos"][chave_sub], a["titulos"][chave_sub].get_rect(center=(CENTRO_COLETIVA, 110)))
        for i in range(len(PILARES_ENTREVISTA)):
            self.desenhar_pilar(tela, i, impactos_preview)

    def desenhar_cena_imprensa(self, tela, id_reporter, pergunta, humor_jogador, letras=None):
        """Sala de imprensa à noite: flashes na parede, repórter com microfone, jogador à mesa, jornalistas
        em primeiro plano e o balão da fala. letras: quantas letras da fala já apareceram (None: todas)."""
        a = arte_coletiva()
        tela.set_clip(pygame.Rect(0, Y_CENA, LARGURA_COLETIVA, Y_CENA_FIM - Y_CENA))
        for x, y, idade in self.flashes:
            img = a["flash"][min(2, idade // 2)]
            tela.blit(img, img.get_rect(center=(x, y)), special_flags=pygame.BLEND_RGB_ADD)
            if idade < 2:
                pygame.draw.line(tela, BRANCO, (x - 6, y), (x + 6, y))
                pygame.draw.line(tela, BRANCO, (x, y - 6), (x, y + 6))
        img, pes = a["reporteres"][id_reporter]
        respira = math.sin(self.quadros / FPS * 2.1) * 1.4
        tela.blit(a["sombra"], a["sombra"].get_rect(center=(X_REPORTER, PES_REPORTER)))
        tela.blit(img, (round(X_REPORTER - pes[0]), round(PES_REPORTER - pes[1] + respira * 0.5)))
        nome_rep, _, cor_mic = REPORTERES[id_reporter]
        cracha = pygame.Rect(X_REPORTER + 5, round(PES_REPORTER - 108 + respira * 0.5), 14, 18)  # crachá da emissora
        pygame.draw.line(tela, cor_mic, (X_REPORTER - 6, cracha.y - 17), (cracha.centerx, cracha.y), 2)
        pygame.draw.rect(tela, cor_mic, cracha, border_radius=2)
        pygame.draw.rect(tela, BRANCO, cracha.inflate(-7, -11).move(0, 2))
        rosto = {"feliz": "sorriso", "triste": "triste"}.get(humor_jogador, "confiante")
        img, pes = a["jogador"][rosto]
        respira = math.sin(self.quadros / FPS * 2.1 + 1.6) * 1.4
        tela.blit(img, (round(X_ENTREVISTADO - pes[0]), round(PES_ENTREVISTADO - pes[1] + respira * 0.5)))
        tela.blit(a["mesa"], (0, 0))
        tela.blit(a["plateia"], (0, 0))
        tela.set_clip(None)

        # balão da fala, escuro com filete dourado, com o nome da emissora num selo
        balao = pygame.Rect(260, 246, 620, 146)
        ponta = (X_REPORTER + 44, balao.y + 74)  # o bico do balão aponta para o repórter
        tela.blit(painel_escuro(balao.w, balao.h, 14, 225), balao)
        pygame.draw.polygon(tela, (6, 10, 30), [(balao.x + 1, balao.y + 55), ponta, (balao.x + 1, balao.y + 84)])
        pygame.draw.lines(tela, DOURADO, False, [(balao.x, balao.y + 55), ponta, (balao.x, balao.y + 84)], 1)
        selo = texto_contornado(nome_rep.upper(), 22, BRANCO, (6, 10, 26), 2)
        caixa_selo = pygame.Rect(balao.x + 17, balao.y - 13, selo.get_width() + 19, 26)
        pygame.draw.rect(tela, cor_mic, caixa_selo, border_radius=6)
        pygame.draw.rect(tela, (6, 10, 30), caixa_selo, 1, border_radius=6)
        tela.blit(selo, selo.get_rect(center=caixa_selo.center))
        f = fonte(29)
        linhas = quebrar_texto(pergunta, f, balao.width - 40)[:4]  # quebra pelo texto inteiro: nada pula de linha
        y0 = balao.centery - len(linhas) * 28 // 2 + 7
        restam = len(pergunta) if letras is None else int(letras)
        x_fim, y_fim = balao.x + 20, y0
        for k, linha in enumerate(linhas):
            parte = linha[:max(0, restam)]
            restam -= len(linha) + 1  # +1: o espaço que a quebra de linha engoliu
            if parte:
                img = f.render(parte, True, TEXTO)
                tela.blit(img, (balao.x + 20, y0 + k * 28))
                x_fim, y_fim = balao.x + 20 + img.get_width(), y0 + k * 28
            if restam < 0:
                break
        if letras is not None and letras < len(pergunta) and int(self.quadros / FPS * 6) % 2 == 0:
            pygame.draw.rect(tela, TEXTO, (x_fim + 3, y_fim + 2, 3, 20))  # cursor piscando enquanto digita

    def desenhar_respostas(self, tela, opcoes):
        """As três respostas: só aparecem quando a pergunta termina, uma após a outra, subindo um pouco."""
        a = arte_coletiva()
        self.rects_opcoes = []
        f_op = fonte(29)
        for i, (fala, _, _) in enumerate(opcoes):
            rect = pygame.Rect(60, 464 + i * 70, LARGURA_COLETIVA - 120, 60)
            self.rects_opcoes.append(rect)
            k = self.entrada_resposta(i)
            if k <= 0:
                continue
            k = 1 - (1 - k) ** 3  # desacelera no fim
            camada = pygame.Surface((rect.w + 40, rect.h + 40), pygame.SRCALPHA)
            r = rect.move(-rect.x + 20, -rect.y + 20)
            ativo = i == self.selecionada and self.respostas_liberadas()
            if ativo:
                camada.blit(a["brilho"], a["brilho"].get_rect(center=r.center), special_flags=pygame.BLEND_RGB_ADD)
            camada.blit(painel_escuro(r.w, r.h, 30, 235 if ativo else 190, DOURADO if ativo else (70, 80, 120),
                                      2 if ativo else 1, (20, 30, 74) if ativo else (6, 10, 30)), r)
            tecla_r = pygame.Rect(r.x + 16, r.centery - 18, 38, 34)
            desenhar_tecla(camada, tecla_r, fonte(29).render(str(i + 1), True, (30, 30, 42)), 1.08)
            linhas = quebrar_texto(fala, f_op, r.width - 100)[:2]
            y0 = r.centery - len(linhas) * 25 // 2 + 1
            for n, linha in enumerate(linhas):
                img = f_op.render(linha, True, BRANCO if ativo else (196, 204, 226))
                camada.blit(img, (r.x + 74, y0 + n * 25))
            camada.set_alpha(round(255 * k))
            tela.blit(camada, (rect.x - 20, rect.y - 20 + round(10 * (1 - k))))
        k = self.entrada_resposta(2)
        if k > 0:
            x = CENTRO_COLETIVA - (sum(b.get_width() for b in a["ajuda"]) + 24) // 2
            for b in a["ajuda"]:
                b.set_alpha(round(255 * k))
                tela.blit(b, (x, 692 - b.get_height() // 2))
                x += b.get_width() + 24

    def desenhar_manchete(self, tela, tempo):
        """A repercussão como plantão de TV: selo URGENTE, a manchete e, embaixo, a frase da reação."""
        vermelho = (255, 105, 95)
        frase = self.motivo_derrota[1] if self.eliminado else self.reacao_atual
        linhas = quebrar_texto(frase, fonte(30), LARGURA_COLETIVA - 300)[:3]
        painel = pygame.Rect(120, 466, LARGURA_COLETIVA - 240, 86 + len(linhas) * 30)
        tela.blit(painel_escuro(painel.w, painel.h, 14, 228, vermelho if self.eliminado else DOURADO, 2), painel)
        selo = texto_contornado("URGENTE", 24, BRANCO, (90, 10, 10), 2)
        caixa = pygame.Rect(painel.x + 20, painel.y + 18, selo.get_width() + 34, 34)
        pygame.draw.rect(tela, (205, 40, 40), caixa, border_radius=6)
        if int(tempo * 2) % 2 == 0:
            pygame.draw.circle(tela, BRANCO, (caixa.x + 13, caixa.centery), 4)
        tela.blit(selo, selo.get_rect(midleft=(caixa.x + 24, caixa.centery)))
        titulo = texto_contornado(self.manchete(), 38, vermelho if self.eliminado else AMARELO, (6, 10, 26), 3)
        largura_max = painel.right - 20 - (caixa.right + 16)
        if titulo.get_width() > largura_max:  # manchete longa: aperta um pouco, sem quebrar a linha
            titulo = pygame.transform.smoothscale(titulo, (largura_max, titulo.get_height()))
        tela.blit(titulo, titulo.get_rect(midleft=(caixa.right + 16, caixa.centery + 1)))
        pygame.draw.line(tela, (70, 80, 120), (painel.x + 20, caixa.bottom + 12), (painel.right - 20, caixa.bottom + 12))
        for k, linha in enumerate(linhas):
            img = texto_contornado(linha, 30, TEXTO, (6, 10, 26), 2)
            tela.blit(img, (painel.x + 22, caixa.bottom + 22 + k * 30))
        return painel

    def desenhar_corte(self, tela, tempo):
        """Quando o jogador é cortado: a cena escurece, o pilar culpado treme em vermelho e cai o carimbo."""
        a = arte_coletiva()
        escuro = pygame.Surface((LARGURA_COLETIVA, ALTURA_COLETIVA))
        escuro.set_alpha(round(150 * min(1.0, tempo / 0.5)))
        tela.blit(escuro, (0, 0))
        i = [p["chave"] for p in PILARES_ENTREVISTA].index(self.pilar_derrota)
        tremor = round(math.sin(tempo * 55) * 5 * max(0.25, 1 - tempo / 1.2))
        self.desenhar_pilar(tela, i, {}, tremor)
        if tempo >= T_CARIMBO:  # o carimbo bate: começa grande e assenta
            k = min(1.0, (tempo - T_CARIMBO) / 0.15)
            img = a["carimbo"]
            if k < 1:
                img = pygame.transform.smoothscale_by(img, 1.6 - 0.6 * k)
                img.set_alpha(round(255 * k))
            tela.blit(img, img.get_rect(center=(CENTRO_COLETIVA, 318)))

    def desenhar(self, tela, t):
        a = arte_coletiva()
        tela.blit(a["sala"], (0, 0))
        if self.etapa in ("pergunta", "reacao"):
            _, id_rep, texto_pergunta, opcoes = self.pergunta_atual()
        else:
            _, id_rep, texto_pergunta, opcoes = self.perguntas[-1]
        impactos_preview = opcoes[self.selecionada][1] if self.respostas_liberadas() else {}
        self.desenhar_pilares(tela, impactos_preview)
        tempo = self.quadros / FPS
        tempo_etapa = self.tempo_etapa()

        if self.etapa == "pergunta":
            self.desenhar_cena_imprensa(tela, id_rep, texto_pergunta, None, self.digitado)
            self.desenhar_respostas(tela, opcoes)

        elif self.etapa == "reacao":
            humor = "triste" if self.eliminado else "feliz"
            self.desenhar_cena_imprensa(tela, id_rep, self.reacao_atual, humor)
            if self.eliminado:
                self.desenhar_corte(tela, tempo_etapa)
            painel = self.desenhar_manchete(tela, tempo)
            if not self.eliminado or tempo_etapa >= T_LIBERA_CORTE:
                botao_pulsando(tela, a["botao_continuar"], a["brilho"],
                               (CENTRO_COLETIVA, min(max(painel.bottom + 52, 656), ALTURA_COLETIVA - 40)), tempo)

        else:  # resumo pré-jogo
            efeitos = self.efeitos_ativos()
            self.desenhar_cena_imprensa(tela, id_rep, "Coletiva encerrada! Hora de ir para a marca da cal.", "feliz")
            n_linhas = 1 if not efeitos["alertas"] else (len(efeitos["alertas"][:4]) + 1) // 2
            painel = pygame.Rect(120, 466, LARGURA_COLETIVA - 240, 85 + n_linhas * 38)
            tela.blit(painel_escuro(painel.w, painel.h, 14, 220, DOURADO, 2), painel)
            proxima = FASES_COPA[self.fase_origem + 1][1]
            titulo = f"CONDIÇÕES PARA AS {proxima}" if "QUARTAS" in proxima else f"CONDIÇÕES PARA A {proxima}"
            img = texto_contornado(titulo, 38, AMARELO, (6, 10, 26), 3)
            tela.blit(img, img.get_rect(center=(CENTRO_COLETIVA, painel.y + 31)))
            if not efeitos["alertas"]:
                img = texto_contornado("Clima equilibrado! Você entra titular e sem penalidades.", 31, (95, 230, 125),
                                       (6, 10, 26), 2)
                tela.blit(img, img.get_rect(center=(CENTRO_COLETIVA, painel.y + 84)))
            else:
                alertas = efeitos["alertas"][:4]
                for k, alerta in enumerate(alertas):  # em duas colunas, cada um com um sinal de atenção
                    cx = painel.x + 60 + (k % 2) * (painel.w // 2)
                    cy = painel.y + 78 + (k // 2) * 38
                    pygame.draw.circle(tela, (255, 155, 80), (cx, cy), 13)
                    sinal = texto_contornado("!", 26, (20, 16, 10), (255, 155, 80), 1)
                    tela.blit(sinal, sinal.get_rect(center=(cx, cy + 1)))
                    img = texto_contornado(alerta, 29, (255, 205, 160), (6, 10, 26), 2)
                    tela.blit(img, img.get_rect(midleft=(cx + 24, cy)))
            botao_pulsando(tela, a["botao_campo"], a["brilho"],
                           (CENTRO_COLETIVA, min(max(painel.bottom + 52, 656), ALTURA_COLETIVA - 40)), tempo)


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
# A janela tem sempre 1280x720. Cada tela é desenhada numa tela interna no tamanho original e depois
# ampliada para a janela:
#   - as telas de 800x600 (capa, etapas 1 a 3 com as transições, derrota e campeão) são montadas em
#     1067x600 (16:9), com o cenário continuando pelas bordas, e depois viram 1280x720;
#   - a coletiva já é desenhada em 1280x720 e aparece sem ampliar;
#   - os pênaltis (penaltis.py), em 960x540, viram 1280x720 e ocupam a janela inteira.
# Os pênaltis rodam a 200 quadros por segundo, mas a janela só é redesenhada até 60 vezes por segundo,
# porque ampliar a imagem a cada quadro deixaria o jogo lento.
LARGURA_JANELA, ALTURA_JANELA = 1280, 720
FPS_PENALTI = 200
COR_FAIXAS = (5, 7, 20)  # fundo da janela, caso alguma tela não ocupe tudo


class Janela:
    """A janela de 1280x720 e a ampliação das telas internas para ela."""

    def __init__(self):
        self.janela = pygame.display.set_mode((LARGURA_JANELA, ALTURA_JANELA))
        self.ultima = -1.0  # quando a janela foi redesenhada pela última vez
        self.area = None  # retângulo da janela onde a tela interna aparece

    def area_da_tela(self, tela):
        """Retângulo da janela ocupado pela tela interna: o maior que cabe sem distorcer, no centro."""
        w, h = tela.get_size()
        escala = min(LARGURA_JANELA / w, ALTURA_JANELA / h)
        area = pygame.Rect(0, 0, round(w * escala), round(h * escala))
        area.center = (LARGURA_JANELA // 2, ALTURA_JANELA // 2)
        return area

    def mostrar(self, tela, agora, limite_fps=None):
        """Amplia a tela interna para a janela. Com limite_fps, pula quadros para não passar desse ritmo."""
        if limite_fps and agora - self.ultima < 1 / limite_fps:
            return
        self.ultima = agora
        area = self.area_da_tela(tela)
        if area != self.area:  # mudou o formato da tela: repinta as faixas dos lados
            self.janela.fill(COR_FAIXAS)
            self.area = area
        self.janela.blit(pygame.transform.smoothscale(tela, area.size), area)
        pygame.display.flip()

    def para_tela(self, pos, tela):
        """Converte uma posição do mouse na janela para a posição na tela interna."""
        area = self.area or self.area_da_tela(tela)
        w, h = tela.get_size()
        return ((pos[0] - area.x) * w / area.w, (pos[1] - area.y) * h / area.h)


def main():
    pygame.init()
    janela = Janela()
    tela_4x3 = pygame.Surface((LARGURA, ALTURA)).convert()  # capa, etapas, derrota e campeão
    tela_16x9 = pygame.Surface((LARGURA_COLETIVA, ALTURA_COLETIVA)).convert()  # coletiva, do tamanho da janela
    tela_larga = pygame.Surface((LARGURA_LARGA, ALTURA)).convert()  # capa e etapas com as bordas preenchidas
    tela = tela_4x3  # a tela interna em uso; nos pênaltis, a do penaltis.py
    pygame.display.set_caption("Da Várzea à Copa")
    relogio = pygame.time.Clock()
    som = Som()

    capa = TelaInicial()
    tela_campeao = TelaCampeao()
    fundo_derrota = fundo_quarto()
    lados_quarto = criar_lados_quarto()  # bordas 16:9 da tela de derrota
    penaltis = None  # o penaltis.py é carregado na primeira vez que o jogador chega lá

    estado = "menu"
    fase = None
    entrevista = None  # coletiva de imprensa entre as fases dos pênaltis
    motivo_derrota = None  # título e frase da derrota quando o jogador é cortado na coletiva
    t = 0.0
    inicio_derrota = 0.0

    while True:
        fps = FPS_PENALTI if estado == "penalti" else FPS
        t += 1 / fps
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                return
            if evento.type == pygame.MOUSEMOTION and estado == "entrevista":
                entrevista.atualizar_hover(janela.para_tela(evento.pos, tela))
                continue
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1 and estado == "entrevista":
                entrevista.clicar(janela.para_tela(evento.pos, tela))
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

            if estado == "penalti":
                acao = penaltis.evento(evento)
                if acao in ("enem", "menu"):
                    tela = tela_4x3
                    som.parar_tudo()
                    motivo_derrota = None
                    if acao == "enem":  # perdeu nos pênaltis: depois da tela de derrota, vem a do ENEM
                        estado, inicio_derrota = "derrota", t
                    else:  # campeão: R volta para a capa
                        estado, fase, entrevista = "menu", None, None
                        capa.iniciar()
                elif acao == "coletiva":  # passou de fase: coletiva de imprensa antes da próxima
                    tela = tela_16x9
                    entrevista.iniciar_coletiva(SimpleNamespace(fase=penaltis.fase - 1, gols=penaltis.pontuacao,
                                                                total_cobrancas=penaltis.total_cobrancas))
                    estado = "entrevista"
                continue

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
                    if penaltis is None:
                        import penaltis
                    tela = penaltis.tela
                    penaltis.comecar()
                    entrevista, motivo_derrota = EntrevistaCopa(), None
                    estado = "penalti"
            elif evento.key == pygame.K_r and estado in ("derrota", "campeao"):
                estado, fase, entrevista, motivo_derrota = "menu", None, None, None
                som.parar_tudo()
                capa.iniciar()  # a capa recomeça a animação de entrada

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
        elif estado == "entrevista":
            entrevista.atualizar()
            if entrevista.concluida:
                if entrevista.eliminado:  # cortado na coletiva: tela de derrota com o motivo
                    motivo_derrota = entrevista.motivo_derrota
                    tela = tela_4x3
                    estado, inicio_derrota = "derrota", t
                    som.tocar("derrota")
                else:  # volta aos pênaltis, com os efeitos da coletiva
                    tela = penaltis.tela
                    penaltis.proxima_fase(entrevista.efeitos_ativos())
                    estado = "penalti"
        elif estado == "menu":
            capa.atualizar()
        elif estado == "campeao":
            tela_campeao.atualizar()

        # desenho
        if estado == "menu":
            desenhar_menu(tela, capa)
        elif estado == "fase":
            fase.desenhar(tela, t)
        elif estado in ("trans1", "trans2", "trans3"):
            fase.desenhar(tela, t)
            desenhar_transicao(tela, fase.numero, t)
        elif estado == "penalti":
            penaltis.quadro()
            for nome in penaltis.sons_pendentes:  # sons que aconteceram nos pênaltis neste quadro
                if nome == "iniciar_torcida":
                    som.iniciar_torcida()
                elif nome == "parar_torcida":
                    som.parar_torcida()
                else:
                    som.tocar(nome)
            penaltis.sons_pendentes.clear()
            if penaltis.campeao:  # venceu a final: a tela de campeão, desenhada pelo código, em 800x600
                tela = tela_4x3
                tela_campeao.iniciar()
                estado = "campeao"
        elif estado == "campeao":
            tela_campeao.desenhar(tela)
        elif estado == "entrevista":
            entrevista.desenhar(tela, t)
        elif estado == "derrota":
            desenhar_derrota(tela, fundo_derrota, t, t - inicio_derrota >= 1, motivo=motivo_derrota)

        # capa, etapas e transições: o cenário continua nas bordas e a tela 800x600 vai no meio, em 16:9
        if estado == "menu":
            capa.desenhar_bordas(tela_larga, tela)
            janela.mostrar(tela_larga, t)
        elif estado == "campeao":
            tela_campeao.desenhar_bordas(tela_larga, tela)
            janela.mostrar(tela_larga, t)
        elif estado == "derrota":
            tela_larga.blit(lados_quarto, (0, 0))
            tela_larga.blit(tela, (MARGEM_LARGA, 0))
            janela.mostrar(tela_larga, t)
        elif estado in ("fase", "trans1", "trans2", "trans3"):
            fase.desenhar_bordas(tela_larga, tela, 0 if estado == "fase" else 195)
            janela.mostrar(tela_larga, t)
        else:
            janela.mostrar(tela, t, FPS if estado == "penalti" else None)
        relogio.tick(fps)


if __name__ == "__main__":
    main()
