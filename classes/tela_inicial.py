"""A capa animada (tela inicial)."""
import math
import random

import pygame

from constants import (
    ALTURA, AMARELO, AZUL, BRANCO, DOURADO, DUR_TITULO, ESTILOS_ESTAGIOS, FPS, LAMPADAS, LARGURA, MARGEM_LARGA,
    SUPER, TEXTO, VERDE)
from utils.cenario import (
    criar_ceu, criar_estadio, criar_luzes, criar_palco, criar_placa_led, criar_teto, criar_torcida,
    desenhar_bandeiras)
from utils.craque import quadro_craque
from utils.desenho import brilho_radial, desfocar, reflexo_titulo, titulo_pousando
from utils.helpers import lerp, lerp_cor, ponto_bezier
from utils.itens import desenhar_camisa, desenhar_chuteira, desenhar_energetico
from utils.textos import criar_ao_vivo, criar_botao, criar_subtitulo, criar_titulo, desenhar_tecla, texto_contornado
from classes.lados_estadio import LadosEstadio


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


# ---------------------------------------------------------------- telas
def desenhar_menu(tela, capa):
    """Tela inicial: a capa animada (TelaInicial)."""
    capa.desenhar(tela)
