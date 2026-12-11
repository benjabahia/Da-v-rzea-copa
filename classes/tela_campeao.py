"""A tela de campeão: o jogador erguendo a taça, fogos e confetes."""
import math
import random

import pygame

from constants import (
    ALTURA, AMARELO, AZUL, BRANCO, CONTORNO_OURO, DOURADO, DUR_TITULO, ESCALA_CRAQUE, ESCALA_TACA, FPS, LAMPADAS,
    LARGURA, MARGEM_LARGA, SUPER, VERDE)
from utils.cenario import (
    criar_ceu, criar_estadio, criar_luzes, criar_palco, criar_placa_led, criar_teto, criar_torcida,
    desenhar_bandeiras)
from utils.craque import quadro_craque
from utils.desenho import brilho_radial, desfocar, faixa_gradiente, pintar, poligono, reflexo_titulo, titulo_pousando
from utils.helpers import estrela, lerp, lerp_cor
from utils.textos import criar_ao_vivo, criar_botao, criar_subtitulo, criar_titulo
from classes.lados_estadio import LadosEstadio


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
