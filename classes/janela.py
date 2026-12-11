"""A janela do jogo: tamanho pela escala do Windows e ampliação das telas internas."""
import sys

import pygame


# ---------------------------------------------------------------- janela
# A janela tem 1280x720 vezes a escala do Windows (1600x900 com 125%), sem passar do tamanho do monitor. Sem isso,
# o Windows esticaria a janela de 1280x720 e o jogo ficaria borrado.
#   - as etapas 1 a 3 (com as transições), o fim de rodada dos pênaltis e a derrota são desenhados direto no tamanho da
#     janela, já em 16:9;
#   - as outras telas de 800x600 (capa e campeão) são montadas em 1067x600 (16:9), com o cenário
#     continuando pelas bordas, e depois ampliadas para a janela;
#   - a coletiva é desenhada em 1280x720 e os pênaltis (penaltis.py) em 960x540; as duas são ampliadas.
LARGURA_JANELA, ALTURA_JANELA = 1280, 720
COR_FAIXAS = (5, 7, 20)  # fundo da janela, caso alguma tela não ocupe tudo


def escala_do_windows():
    """Avisa o Windows que o jogo cuida da própria escala (assim ele não estica a janela) e devolve essa escala:
    1.25 com a tela em 125%. Fora do Windows, ou se algo falhar, 1."""
    if sys.platform != "win32":
        return 1.0
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            ctypes.windll.user32.SetProcessDPIAware()
        try:
            dpi = ctypes.windll.user32.GetDpiForSystem()
        except AttributeError:
            dc = ctypes.windll.user32.GetDC(0)
            dpi = ctypes.windll.gdi32.GetDeviceCaps(dc, 88)  # LOGPIXELSX
            ctypes.windll.user32.ReleaseDC(0, dc)
        return max(1.0, dpi / 96)
    except (OSError, AttributeError, ValueError):
        return 1.0


def tamanho_da_janela(escala):
    """1280x720 vezes a escala, sem passar do monitor (sobra espaço para a barra de título e a de tarefas)."""
    try:
        largura_tela, altura_tela = pygame.display.get_desktop_sizes()[0]
        escala = min(escala, largura_tela * 0.98 / LARGURA_JANELA, altura_tela * 0.86 / ALTURA_JANELA)
    except (pygame.error, IndexError, AttributeError):
        pass
    return round(LARGURA_JANELA * escala / 2) * 2, round(ALTURA_JANELA * escala / 2) * 2


class Janela:
    """A janela do jogo e a ampliação das telas internas para ela."""

    def __init__(self, escala=1.0):
        self.tamanho = tamanho_da_janela(escala)
        self.janela = pygame.display.set_mode(self.tamanho)
        self.area = None  # retângulo da janela onde a tela interna aparece

    def area_da_tela(self, tela):
        """Retângulo da janela ocupado pela tela interna: o maior que cabe sem distorcer, no centro."""
        w, h = tela.get_size()
        lj, aj = self.tamanho
        escala = min(lj / w, aj / h)
        area = pygame.Rect(0, 0, round(w * escala), round(h * escala))
        area.center = (lj // 2, aj // 2)
        return area

    def mostrar(self, tela):
        """Amplia a tela interna para a janela."""
        area = self.area_da_tela(tela)
        if area != self.area:  # mudou o formato da tela: repinta as faixas dos lados
            self.janela.fill(COR_FAIXAS)
            self.area = area
        if area.size == tela.get_size():  # as etapas já vêm no tamanho da janela
            self.janela.blit(tela, area)
        else:
            self.janela.blit(pygame.transform.smoothscale(tela, area.size), area)
        pygame.display.flip()

    def para_tela(self, pos, tela):
        """Converte uma posição do mouse na janela para a posição na tela interna."""
        area = self.area or self.area_da_tela(tela)
        w, h = tela.get_size()
        return ((pos[0] - area.x) * w / area.w, (pos[1] - area.y) * h / area.h)
