"""Os sons do jogo, gerados por código (ou lidos de assets/sounds/, se existirem)."""
import array
import math
import os
import random

import pygame

from constants import (
    EXTENSOES_SOM, SOUNDS_PATH, TAXA, VOLUME_APITO, VOLUME_CHUTE, VOLUME_DERROTA, VOLUME_GOL, VOLUME_ITEM,
    VOLUME_LAMENTO, VOLUME_TORCIDA, VOLUME_VIDA, VOLUME_VITORIA)
from utils.helpers import lerp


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
            caminho = os.path.join(SOUNDS_PATH, nome + ext)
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
