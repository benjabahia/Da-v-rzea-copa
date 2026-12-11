"""O estádio à noite da capa e da tela de campeão: céu, arquibancada, torcida, luzes e palco."""
import math
import random

import pygame

from constants import ALTURA, AMARELO, AZUL, BRANCO, DOURADO, LAMPADAS, LARGURA, SUPER, VERDE
from utils.desenho import brilho_radial, desfocar, faixa_gradiente, pintar
from utils.helpers import cor_em, estrela, lerp, lerp_cor, limitar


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
