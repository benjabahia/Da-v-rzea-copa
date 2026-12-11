"""As telas de transição entre as etapas 1, 2, 3 e os pênaltis."""
import math

import pygame

from constants import AMARELO_GRAFITE, LARGURA, PAPEL, TEXTO, TINTA, VISUAL_JOGADOR
from utils.helpers import lerp_cor, limitar
from utils.textos import desenhar_aviso_espaco, seta_grafite, texto_grafite, texto_letreiro
from classes import visual_etapas


TEXTOS_TRANSICAO = {
    1: ("VOCÊ CONSEGUIU A CHUTEIRA!", ["Seu talento chamou a atenção do time do bairro.",
                                       "Etapa 2: no campinho, pegue o ENERGÉTICO!",
                                       "Cuidado: um rival vai te marcar de perto."]),
    2: ("ENERGÉTICO CONQUISTADO!", ["Com todo o gás, você foi para um clube profissional.",
                                    "Etapa 3: no gramado, pegue a CAMISA AMARELA!",
                                    "Cuidado: alguns zagueiros vão te marcar de perto."]),
    3: ("CAMISA AMARELA CONQUISTADA!", ["Você foi convocado para a Seleção!",
                                        "Etapa 4: a COPA DO MUNDO, decidida nos pênaltis.",
                                        "Quartas, semi e final, com coletivas no meio: traga o hexa!"]),
}
_transicoes = {}


def camada_transicao(numero, w, h):
    """O que não muda na transição, numa camada transparente do tamanho da tela: título, os cartazes do jogador
    antes e depois (com o uniforme da etapa seguinte, comemorando), as setas e o texto."""
    chave = (numero, w, h)
    if chave not in _transicoes:
        _transicoes.clear()
        m = visual_etapas.Mapa.da_tela(w, h)
        k = m.k
        camada = pygame.Surface((w, h), pygame.SRCALPHA)
        titulo, linhas = TEXTOS_TRANSICAO[numero]
        img = texto_grafite(titulo, round(40 * k), borda=round(3 * k), prof=round(5 * k), largura_max=round(760 * k))
        img = pygame.transform.rotozoom(img, 2, 1)
        camada.blit(img, img.get_rect(center=m.p(LARGURA // 2, 78)))
        # antes -> item -> depois, em cartazes colados
        for cx, n, tipo, giro in ((200, numero, "parado", -3), (600, numero + 1, "comemora", 3)):
            b = round(3 * k)
            papel = pygame.Surface((round(150 * k), round(180 * k)), pygame.SRCALPHA)
            pw, ph = round(142 * k), round(172 * k)
            pygame.draw.rect(papel, (0, 0, 0, 115), (round(8 * k), round(8 * k), pw, ph))
            pygame.draw.rect(papel, TINTA, (0, 0, pw, ph))
            pygame.draw.rect(papel, PAPEL, (b, b, pw - 2 * b, ph - 2 * b))
            luz = pygame.Surface((pw - 2 * b, ph - 2 * b), pygame.SRCALPHA)  # papel um pouco gasto nas bordas
            pygame.draw.rect(luz, (120, 96, 60, 40), luz.get_rect(), round(6 * k))
            papel.blit(luz, (b, b))
            ap = visual_etapas.aparencia_jogador(VISUAL_JOGADOR[n])
            if tipo == "comemora":
                ap = {**ap, "humor": "feliz"}
            sp = visual_etapas.quadro(ap, tipo, 0, 1, k * 2.0, 63, ("cartaz", n, tipo))
            sombra = visual_etapas.sombra_eliptica(m.v(54), m.v(12), 70, (60, 40, 20))
            papel.blit(sombra, sombra.get_rect(center=(pw // 2, round(158 * k))))
            papel.blit(sp.img, (round(pw / 2 - sp.ax), round(158 * k - sp.ay)))
            papel = pygame.transform.rotozoom(papel, giro, 1)
            camada.blit(papel, papel.get_rect(center=m.p(cx, 250)))
            fita = pygame.Surface(m.ret(0, 0, 54, 16).size, pygame.SRCALPHA)  # fita crepe
            fita.fill((239, 228, 201, 235))
            camada.blit(fita, m.p(cx - 27, 158))
        seta_grafite(camada, *m.p(312, 250), k)
        seta_grafite(camada, *m.p(488, 250), k)
        for i, l in enumerate(linhas):
            frase = texto_letreiro(l.upper(), round(21 * k), TEXTO if i else AMARELO_GRAFITE, TINTA, round(2 * k))
            camada.blit(frase, frase.get_rect(center=m.p(LARGURA // 2, 395 + i * 36)))
        escuro = pygame.Surface((w, h))
        escuro.fill((0, 0, 0))
        _transicoes[chave] = (camada, escuro)
    return _transicoes[chave]


def desenhar_transicao(tela, numero, t, desde=None):
    """Tela entre as etapas, por cima da etapa que acabou (na largura toda). desde: quando o item foi pego; a tela
    escurece aos poucos depois disso, para dar tempo de ver a comemoração."""
    w, h = tela.get_size()
    m = visual_etapas.Mapa.da_tela(w, h)
    k = m.k
    entrada = 1.0 if desde is None else limitar((t - desde - 0.35) / 0.45, 0.0, 1.0)
    if entrada <= 0:
        return
    camada, escuro = camada_transicao(numero, w, h)
    escuro.set_alpha(round(195 * entrada))
    tela.blit(escuro, (0, 0))
    camada.set_alpha(round(255 * entrada))
    tela.blit(camada, (0, 0))
    centro = m.p(LARGURA // 2, 247)
    brilho = visual_etapas.brilho_radial(m.v(44), m.v(44), lerp_cor((0, 0, 0), visual_etapas.COR_ITEM[numero][0], 0.55), 1.4)
    raio = m.v(46 + math.sin(t * 5) * 5)
    brilho = pygame.transform.smoothscale(brilho, (round(raio * 2), round(raio * 2)))
    if entrada < 1:
        brilho.fill((round(255 * entrada),) * 3, special_flags=pygame.BLEND_RGB_MULT)
    tela.blit(brilho, brilho.get_rect(center=centro), special_flags=pygame.BLEND_RGB_ADD)
    item = visual_etapas.imagem_item(numero, k, 1.8 if numero < 3 else 1.6)
    item.set_alpha(round(255 * entrada))
    tela.blit(item, item.get_rect(center=(centro[0], centro[1] + m.v(math.sin(t * 2.6) * 2))))
    item.set_alpha(255)
    if entrada >= 1:
        desenhar_aviso_espaco(tela, "PARA CONTINUAR", m.p(LARGURA // 2, 548), t, escala=k)
