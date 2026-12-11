"""As bordas 16:9 das telas de 800x600: o estádio continuando pelos lados."""
import pygame

from constants import ALTURA, LARGURA, LARGURA_LARGA, MARGEM_LARGA
from utils.cenario import criar_teto


# ---------------------------------------------------------------- bordas 16:9 das telas de 800x600
# As telas de 800x600 vão no meio de uma tela de LARGURA_LARGA x 600 (16:9). Estas peças desenham o cenário
# que continua pelas bordas: o estádio da capa e do campeão, espelhado a partir das beiradas.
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
