"""Etapas 1 a 3: a classe Fase, com as regras (jogador, rivais, item, vidas e placar)."""
import math
import random

import pygame

from constants import (
    ALTURA, ALTURA_GUARDA, AMARELO_GRAFITE, BRANCO, FITA, LARGURA, LARGURA_GUARDA, MARGEM_LARGA, TINTA, TOPO_HUD,
    VEL_GUARDA, VEL_ITEM, VEL_JOGADOR, VIDAS, VISUAL_JOGADOR, VISUAL_RIVAL_BAIRRO, VISUAL_RIVAL_BARRO,
    VISUAL_ZAGUEIRO, X_GUARDA)
from utils.helpers import limitar
from utils.itens import imagem_coracao
from utils.textos import fita_crepe, texto_grafite, texto_letreiro
from classes import visual_etapas
from classes.transicao import camada_transicao


# ---------------------------------------------------------------- etapas 1 a 3
class Fase:
    def __init__(self, numero, tamanho=None):
        self.numero = numero
        self.inicio = (70, (TOPO_HUD + ALTURA) // 2)
        self.x, self.y = self.inicio
        self.vel = VEL_JOGADOR[numero]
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
        self.lama = []
        self.rivais = []  # [x, y, vx, vy, persegue]
        if numero == 1:
            self.visual_rival = VISUAL_RIVAL_BARRO
            for _ in range(5):
                self.lama.append(pygame.Rect(random.randint(160, 600), random.randint(TOPO_HUD + 30, ALTURA - 90),
                                             random.randint(70, 120), random.randint(40, 70)))
            qtd, vmin, vmax = 3, 1.5, 2.5
        elif numero == 2:
            self.visual_rival = VISUAL_RIVAL_BAIRRO
            for xmin, xmax in ((180, 330), (450, 600)):  # uma poça em cada metade
                self.lama.append(pygame.Rect(random.randint(xmin, xmax), random.randint(TOPO_HUD + 30, ALTURA - 90),
                                             random.randint(45, 65), random.randint(28, 40)))
            qtd, vmin, vmax = 4, 1.8, 2.8
        else:
            self.visual_rival = VISUAL_ZAGUEIRO
            qtd, vmin, vmax = 5, 2.2, 3.2
        for i in range(qtd):
            ang = random.uniform(0, 2 * math.pi)
            v = random.uniform(vmin, vmax)
            x = 220 + i * (400 / max(1, qtd - 1))
            y = random.randint(TOPO_HUD + 50, ALTURA - 50)
            persegue = (numero == 2 and i == 2) or (numero == 3 and i % 2 == 0)
            self.rivais.append([x, y, math.cos(ang) * v, math.sin(ang) * v, persegue])
        # a arte da etapa (visual_etapas.py): só lê o estado da fase e não sorteia nada do random do jogo
        self.cena = visual_etapas.CenaEtapa(numero, VISUAL_JOGADOR[numero], self.visual_rival, self.lama,
                                            [r[4] for r in self.rivais])
        self.mapa = None  # converte as coordenadas do jogo para os pixels da tela
        if tamanho:
            self.preparar(tamanho)

    def preparar(self, tamanho):
        """Desenha o cenário com o placar fixo no tamanho da tela e deixa prontos os quadros dos personagens."""
        self.cena.preparar(tamanho[0], tamanho[1], self.desenhar_placar_fixo)
        self.mapa = self.cena.m
        camada_transicao(self.numero, *tamanho)  # a tela que vem depois do item já fica pronta
        k = self.mapa.k  # e os avisos de desarme, para o primeiro não travar o jogo
        texto_grafite("DESARMADO! VOLTE AO INÍCIO", round(34 * k), (255, 95, 85), (120, 20, 20), borda=round(3 * k),
                      prof=round(5 * k), largura_max=round(760 * k))
        for restam in ("RESTAM 3 VIDAS", "RESTAM 2 VIDAS", "RESTA 1 VIDA"):
            fita_crepe(restam, 22, -1.5, escala=k)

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

    def desenhar(self, tela, t):
        """A etapa inteira em 16:9, no tamanho da tela (a da janela): cenário, jogadores, efeitos e placar."""
        if self.mapa is None or self.cena.tam != tela.get_size():
            self.preparar(tela.get_size())
        self.cena.desenhar(tela, self, t)
        m = self.mapa
        k = m.k
        self.desenhar_vidas(tela, m)
        if self.aviso:
            aviso = texto_grafite("DESARMADO! VOLTE AO INÍCIO", round(34 * k), (255, 95, 85), (120, 20, 20), borda=round(3 * k),
                                  prof=round(5 * k), largura_max=round(760 * k))
            tela.blit(aviso, aviso.get_rect(center=m.p(LARGURA // 2, ALTURA // 2 - 6)))
            restam = "RESTA 1 VIDA" if self.vidas == 1 else f"RESTAM {self.vidas} VIDAS"
            fita = fita_crepe(restam, 22, -1.5, escala=k)
            tela.blit(fita, fita.get_rect(center=m.p(LARGURA // 2, ALTURA // 2 + 42)))

    def desenhar_placar_fixo(self, fundo, m):
        """O que não muda no placar, desenhado uma vez sobre o cenário: o muro de tijolos, a etapa pichada, o lugar
        na fita crepe, o objetivo num adesivo e "A caminhada" (1, 2 e 3) na ponta esquerda do muro, fora do campo."""
        k = m.k
        meio = TOPO_HUD / 2
        visual_etapas.muro_placar(fundo, m, self.numero)

        etapa = texto_grafite(f"ETAPA {self.numero}/4", round(22 * k), prof=round(3 * k), borda=round(2 * k))
        etapa = pygame.transform.rotozoom(etapa, 3, 1)
        r_etapa = etapa.get_rect(midleft=m.p(6, meio))
        fundo.blit(etapa, r_etapa)
        lugar = fita_crepe(NOMES_ETAPAS[self.numero], 15, -2, escala=k)
        fundo.blit(lugar, lugar.get_rect(midleft=(r_etapa.right + m.v(2), m.p(0, meio + 1)[1])))

        # adesivo com o objetivo
        objetivo = texto_letreiro(ITENS_ETAPAS[self.numero], round(17 * k), TINTA)
        b = round(3 * k)
        w, h = objetivo.get_width() + round(52 * k), round(34 * k)
        adesivo = pygame.Surface((w + b, h + b), pygame.SRCALPHA)
        pygame.draw.rect(adesivo, (0, 0, 0, 110), (b, b, w, h), border_radius=round(3 * k))
        pygame.draw.rect(adesivo, TINTA, (0, 0, w, h), border_radius=round(3 * k))
        pygame.draw.rect(adesivo, (245, 245, 238), (b, b, w - 2 * b, h - 2 * b), border_radius=round(2 * k))
        icone = visual_etapas.imagem_item(self.numero, k, 0.66)
        adesivo.blit(icone, icone.get_rect(center=(round(23 * k), h // 2)))
        adesivo.blit(objetivo, objetivo.get_rect(midleft=(round(42 * k), h // 2)))
        adesivo = pygame.transform.rotozoom(adesivo, -1.5, 1)
        fundo.blit(adesivo, adesivo.get_rect(midright=m.p(LARGURA - 8, meio)))

        # a caminhada: 1, 2 e 3, com a etapa atual em destaque, na ponta do muro (não cobre o campo)
        cx = -MARGEM_LARGA / 2
        placa = pygame.Surface(m.ret(0, 0, 118, 42).size, pygame.SRCALPHA)
        pygame.draw.rect(placa, (15, 15, 15, 190), placa.get_rect(), border_radius=round(6 * k))
        pygame.draw.rect(placa, (250, 220, 70, 70), placa.get_rect(), max(1, round(k)), border_radius=round(6 * k))
        fundo.blit(placa, placa.get_rect(center=m.p(cx, meio)))
        rotulo = texto_letreiro("A CAMINHADA", round(12 * k), FITA)
        fundo.blit(rotulo, rotulo.get_rect(center=m.p(cx, meio - 10)))
        for i in range(3):
            r = m.ret(cx - 37 + i * 26, meio - 2, 22, 20)
            n = i + 1
            if n < self.numero:
                pygame.draw.rect(fundo, AMARELO_GRAFITE, r, border_radius=round(4 * k))
                cor_n = TINTA
            elif n == self.numero:
                pygame.draw.rect(fundo, AMARELO_GRAFITE, r, round(2 * k), border_radius=round(4 * k))
                cor_n = AMARELO_GRAFITE
            else:
                pygame.draw.rect(fundo, (120, 112, 104), r, round(2 * k), border_radius=round(4 * k))
                cor_n = (150, 143, 132)
            num = texto_letreiro(str(n), round(14 * k), cor_n)
            fundo.blit(num, num.get_rect(center=r.center))

    def desenhar_vidas(self, tela, m):
        """Corações de spray, com contorno preto, no meio da faixa do topo."""
        k = m.k
        passo = 32
        x0 = LARGURA // 2 - passo * (VIDAS - 1) / 2
        y = TOPO_HUD // 2 + 1
        for i in range(VIDAS):
            centro = m.p(x0 + i * passo, y)
            if i < self.vidas:
                img = imagem_coracao(round(30 * k), (230, 40, 30))
            elif i == self.vidas and self.destaque:  # o que acabou de ser perdido pulsa e pisca
                tam = 23 * (1 + 0.35 * abs(math.sin(self.destaque * math.pi / 15)))
                cor = BRANCO if (self.destaque // 5) % 2 else (230, 40, 30)
                img = imagem_coracao(round((tam + 7) * k), cor, tam / (tam + 7))
            else:
                img = imagem_coracao(round(30 * k), (70, 58, 52), 0.7, brilho=False)
            tela.blit(img, img.get_rect(center=centro))
NOMES_ETAPAS = {1: "CAMPO DE BARRO", 2: "TIME DE BAIRRO", 3: "CLUBE PROFISSIONAL"}
ITENS_ETAPAS = {1: "PEGUE A CHUTEIRA", 2: "PEGUE O ENERGÉTICO", 3: "PEGUE A CAMISA AMARELA"}
