"""O jogador detalhado da capa, da coletiva e da tela de campeão."""
import math

import pygame

from constants import (
    AMARELO, BRANCO, CABELO, CALCAO_CRAQUE, CAMISA_CRAQUE, CHUTEIRA_CRAQUE, CONTORNO, ESCALA_CRAQUE, ESCALA_TACA,
    MEIA_CRAQUE, PELE_CRAQUE, SUPER, VERDE, VERDE_ESCURO)
from utils.desenho import capsula, elipse, faixa_membro, membro, poligono
from utils.helpers import arco_pontos, cotovelo, estrela, lerp
from utils.textos import texto_contornado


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
