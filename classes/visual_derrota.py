"""Arte da tela de derrota: o quarto de madrugada, onde o jogador largou o futebol e estuda para o ENEM.

Como nas etapas (visual_etapas.py), a cena é desenhada direto na resolução da janela, já em 16:9, nas coordenadas
lógicas do jogo (y de 0 a 600; x de -133 a 933, com o meio de 0 a 800).

O que não se move é desenhado uma vez, com supersampling, em cores "de dia", e depois multiplicado por um mapa de
luz: o azul da madrugada, a luz fria do monitor, a quente da luminária e a da lua. O que brilha sozinho (o céu da
janela, a tela do computador, a lâmpada) é colado depois da luz, e os brilhos são somados por cima. A cada quadro
só se colam as partes que mexem: o estudante, as cortinas, as estrelas, o vapor do café, a poeira na luz, o
ponteiro do relógio, o texto do simulado e os letreiros.

Só depende do pygame e do visual_etapas.py, e não sorteia nada com o random global do jogo.
"""
import math
import random

import pygame

from classes import visual_etapas as ve
from classes.visual_etapas import CONTORNO, SUPER, Mapa, capsula, elipse, lerp, lerp_cor, limitar, poligono, suave, tons

# ---------------------------------------------------------------- números da cena (coordenadas lógicas)
CHAO = 452  # onde a parede encontra o chão
RODAPE = 440
PISO = 490  # pés dos móveis (cama, cadeira, mesa)
JANELA = pygame.Rect(-92, 150, 150, 172)  # vão da janela
MESA_Y = 405  # beirada da frente do tampo
MESA_X = (352, 802)
MONITOR = pygame.Rect(468, 258, 156, 110)  # moldura do monitor
TELA_PC = pygame.Rect(476, 266, 140, 92)  # a parte que brilha
QUADRIL = (306, 428)  # quadril do estudante sentado
E_EST = 3.0  # tamanho do estudante: pixels lógicos por unidade do jogador das etapas (que tem 63 de altura em pé)
LUZ_EST = (0.82, -0.57)  # no estudante, a luz principal é a do monitor, à direita
RELOGIO, R_RELOGIO = (300, 206), 24
CANECA = (640, 378)  # boca da caneca
LAMPADA = (720, 286)  # boca da cúpula da luminária
EIXO_LAMPADA = (-0.62, 0.78)  # para onde a luminária aponta
BOLA, R_BOLA = (124, 544), 25
POSTER = pygame.Rect(628, 148, 86, 108)

COR_TITULO = ((255, 138, 108), (228, 58, 56))  # degradê da frente do letreiro, de cima para baixo
VOLUME_TITULO = (104, 16, 34)
TINTA = (15, 15, 15)
CREME = (246, 238, 220)
LARGURA_MEIO = 400  # o meio da tela, nas coordenadas lógicas
TITULO_PADRAO = ("VOCÊ FALHOU EM SER JOGADOR", "Tente novamente")
RODAPE_TEXTO = "R - tentar de novo    |    ESC - sair"

CICLO = 13.0  # segundos da rotina do estudante: digita, olha para a bola, volta, suspira
T_OLHA = (4.6, 7.4)  # olhando para a bola
T_SUSPIRO = (9.6, 12.2)


# ---------------------------------------------------------------- luz
def _luz(x, y, ator=False):
    """Cor que multiplica a cena no ponto (x, y): 255 deixa a cor como está."""
    amb = lerp_cor((54, 62, 110), (70, 80, 128), limitar(y / 600, 0, 1))
    if ator:  # o personagem fica um pouco mais claro que o fundo, para se destacar
        amb = lerp_cor(amb, (110, 118, 160), 0.45)
    d = math.hypot((x - 546) * 0.92, (y - 318) * 1.12)
    monitor = max(0.0, 1 - d / 400) ** 1.45 * lerp(0.42, 1.0, suave((y - 180) / 100))
    d = math.hypot(x - 690, (y - 392) * 1.3)
    lampada = max(0.0, 1 - d / 240) ** 1.5 * (1.0 if y > 290 else 0.4)
    d = math.hypot(x + 17, (y - 300) * 0.9)
    lua = max(0.0, 1 - d / 400) ** 2
    cor = [amb[i] + (150, 174, 210)[i] * monitor + (225, 148, 66)[i] * lampada + (40, 52, 86)[i] * lua for i in range(3)]
    return tuple(int(limitar(c, 0, 255)) for c in cor)


def _mapa_luz(m, w, h, ator=False):
    def f(u, v):
        return _luz((u * w - m.ox) / m.k, v * h / m.k, ator)
    return ve.mapa_cor(w, h, f, (160, 90))


def _iluminar(img, pos, luz):
    """Multiplica a imagem pelo pedaço do mapa de luz que fica embaixo dela na tela."""
    r = pygame.Rect(pos, img.get_size()).clip(luz.get_rect())
    if r.w and r.h:
        img.blit(luz.subsurface(r), (r.x - pos[0], r.y - pos[1]), special_flags=pygame.BLEND_RGB_MULT)


def _contraluz(img, cor, larg, limite_y=None, fraco=0.3):
    """Borda iluminada do lado direito (o lado do monitor). Abaixo de limite_y (o tampo da mesa), mais fraca."""
    mk = pygame.mask.from_surface(img, 100)
    borda = mk.copy()
    borda.erase(mk, (-larg, 0))
    w, h = img.get_size()
    luz = borda.to_surface(setcolor=(*cor, 255), unsetcolor=(0, 0, 0, 255)).convert()
    luz = ve.desfocar(luz, 0.5)
    if limite_y is not None and 0 < limite_y < h:
        sombra = pygame.Surface((w, h - limite_y))
        sombra.fill((round(255 * fraco),) * 3)
        luz.blit(sombra, (0, limite_y), special_flags=pygame.BLEND_RGB_MULT)
    img.blit(luz, (0, 0), special_flags=pygame.BLEND_RGB_ADD)


def _degrade_v(w, h, cima, baixo):
    s = pygame.Surface((1, 2))
    s.set_at((0, 0), cima)
    s.set_at((0, 1), baixo)
    return pygame.transform.smoothscale(s, (max(1, w), max(2, h)))


# ---------------------------------------------------------------- formas
def _caixa(s, mm, cor, x, y, w, h, o=1.1, raio=0, luz=None):
    """Retângulo com contorno e, se luz, uma faixa clara em cima."""
    r = mm.ret(x, y, w, h)
    if o:
        oo = round(mm.v(o))
        pygame.draw.rect(s, CONTORNO, r.inflate(oo * 2, oo * 2), border_radius=round(mm.v(raio)) + oo if raio else 0)
    pygame.draw.rect(s, cor, r, border_radius=round(mm.v(raio)))
    if luz:
        pygame.draw.rect(s, luz, mm.ret(x + 1, y + 0.6, w - 2, min(1.6, h * 0.3)), border_radius=round(mm.v(raio)))


def _poli(s, mm, cor, pts, o=1.1):
    poligono(s, cor, mm.pts(pts), mm.v(o) if o else 0)


def _linha(s, mm, cor, a, b, larg):
    capsula(s, cor, mm.p(*a), mm.p(*b), mm.v(larg) / 2, mm.v(larg) / 2)


def _texto(s, mm, msg, tam, cor, centro, nome="letreiro", giro=0.0):
    img = ve.fonte(nome, max(6, round(mm.v(tam)))).render(msg, True, cor)
    if giro:
        img = pygame.transform.rotozoom(img, giro, 1)
    s.blit(img, img.get_rect(center=mm.p(*centro)))


def _girado(s, mm, desenho, centro, tam, giro, escala=1.0):
    """Desenha numa camada à parte (em coordenadas locais com centro em 0, 0) e cola girada."""
    w, h = tam
    cam = pygame.Surface((round(mm.v(w) * escala), round(mm.v(h) * escala)), pygame.SRCALPHA)
    cam.fill((*CONTORNO, 0))
    local = Mapa(mm.k * escala, cam.get_width() / 2, cam.get_height() / 2)
    desenho(cam, local)
    cam = pygame.transform.rotozoom(cam, giro, 1)
    s.blit(cam, cam.get_rect(center=mm.p(*centro)))


def _papel_amassado(s, mm, cx, cy, r, rnd, cor=(232, 226, 208)):
    pts = [(cx + math.cos(a) * r * rnd.uniform(0.78, 1.08), cy + math.sin(a) * r * rnd.uniform(0.72, 1.0))
           for a in (i * 2 * math.pi / 9 + rnd.uniform(-0.15, 0.15) for i in range(9))]
    _poli(s, mm, cor, pts, 0.9)
    escuro = lerp_cor(cor, (120, 110, 100), 0.5)
    for _ in range(3):
        a = rnd.uniform(0, 2 * math.pi)
        p0 = (cx + math.cos(a) * r * 0.2, cy + math.sin(a) * r * 0.2)
        p1 = (cx + math.cos(a + 0.9) * r * 0.75, cy + math.sin(a + 0.9) * r * 0.7)
        pygame.draw.line(s, escuro, mm.p(*p0), mm.p(*p1), max(1, round(mm.v(0.6))))
    pygame.draw.ellipse(s, (252, 250, 242), mm.ret(cx - r * 0.55, cy - r * 0.6, r * 0.6, r * 0.4))


def _sombra_de(fundo, camada, desloc, alfa, desfoque=0.12, cor=(18, 14, 30)):
    """Sombra suave de tudo o que está na camada, deslocada, colada no fundo (antes da camada)."""
    sombra = pygame.mask.from_surface(camada, 40).to_surface(setcolor=(*cor, 255), unsetcolor=(*cor, 0))
    sombra = ve.desfocar(sombra, desfoque)
    sombra.set_alpha(alfa)
    fundo.blit(sombra, desloc)


def _mancha(s, mm, cx, cy, rx, ry, alfa, cor=(12, 10, 24)):
    img = ve.mancha_suave(mm.v(rx), mm.v(ry), cor, alfa)
    s.blit(img, img.get_rect(center=mm.p(cx, cy)))


# ---------------------------------------------------------------- parede e chão
def _parede(s, mm, rnd):
    s.fill((146, 152, 188))
    x = -140
    while x < 940:  # papel de parede listrado, com um raminho entre as listras
        pygame.draw.rect(s, (154, 160, 196), mm.ret(x, 0, 13, RODAPE))
        pygame.draw.line(s, (136, 142, 180), mm.p(x, 0), mm.p(x, RODAPE), max(1, round(mm.v(0.6))))
        for y in range(18 + (x // 26) % 2 * 30, RODAPE - 10, 60):
            c = (x + 19.5, y)
            pygame.draw.circle(s, (162, 168, 204), mm.p(*c), mm.v(1.6))
            pygame.draw.line(s, (162, 168, 204), mm.p(c[0], c[1] - 4), mm.p(c[0], c[1] + 4), max(1, round(mm.v(0.8))))
        x += 26
    # rodapé de madeira pintada
    pygame.draw.rect(s, CONTORNO, mm.ret(-140, RODAPE - 1.2, 1080, CHAO - RODAPE + 1.2))
    pygame.draw.rect(s, (210, 200, 182), mm.ret(-140, RODAPE, 1080, CHAO - RODAPE))
    pygame.draw.rect(s, (232, 224, 208), mm.ret(-140, RODAPE + 0.5, 1080, 2.2))
    pygame.draw.rect(s, (168, 156, 138), mm.ret(-140, CHAO - 2.5, 1080, 2.5))


def _piso(s, mm, rnd):
    """Tábuas de madeira em perspectiva, saindo da parede em direção à frente."""
    fuga = (400, -560)

    def em(x0, y):  # ponto da linha que sai de x0 (no pé da parede), na altura y
        return (x0 + (x0 - fuga[0]) * (y - CHAO) / (CHAO - fuga[1]), y)
    larg = 36
    xs = list(range(-230, 1060, larg))
    fino = max(1, round(mm.v(0.7)))
    for i, x0 in enumerate(xs[:-1]):
        x1 = xs[i + 1]
        cor = lerp_cor((150, 100, 62), (176, 122, 76), rnd.random())
        pygame.draw.polygon(s, cor, mm.pts([em(x0, CHAO), em(x1, CHAO), em(x1, 601), em(x0, 601)]))
        for _ in range(4):  # veios
            f = rnd.uniform(0.15, 0.85)
            xa = lerp(x0, x1, f)
            y0 = rnd.uniform(CHAO, 590)
            y1 = min(601, y0 + rnd.uniform(25, 90))
            pygame.draw.line(s, lerp_cor(cor, (96, 60, 38), 0.4), mm.p(*em(xa, y0)), mm.p(*em(xa, y1)), fino)
        pygame.draw.line(s, lerp_cor(cor, (230, 190, 140), 0.35), mm.p(*em(x0 + 1.4, CHAO)), mm.p(*em(x0 + 1.4, 601)), fino)
        y = CHAO + rnd.uniform(0, 70)
        while y < 600:  # emendas das tábuas
            pygame.draw.line(s, (86, 54, 34), mm.p(*em(x0, y)), mm.p(*em(x1, y)), max(1, round(mm.v(1.1))))
            y += rnd.uniform(80, 170)
    for x0 in xs:  # frestas
        pygame.draw.line(s, (66, 40, 28), mm.p(*em(x0, CHAO)), mm.p(*em(x0, 601)), max(1, round(mm.v(1.4))))


def _tapete(s, mm):
    cx, cy, rx, ry = 338, 524, 196, 40
    pygame.draw.ellipse(s, CONTORNO, mm.ret(cx - rx - 1.2, cy - ry - 1.2 + 2.5, rx * 2 + 2.4, ry * 2 + 2.4))
    pygame.draw.ellipse(s, (110, 50, 46), mm.ret(cx - rx, cy - ry + 2.5, rx * 2, ry * 2))
    cores = [(158, 66, 60), (206, 162, 86), (158, 66, 60), (224, 208, 172), (74, 120, 122), (206, 162, 86),
             (158, 66, 60), (224, 208, 172), (74, 120, 122)]
    for i, cor in enumerate(cores):  # tapete trançado, em voltas
        k = 1 - i * 0.105
        r = mm.ret(cx - rx * k, cy - ry * k, rx * 2 * k, ry * 2 * k)
        pygame.draw.ellipse(s, cor, r)
        pygame.draw.ellipse(s, lerp_cor(cor, (40, 20, 20), 0.25), r, max(1, round(mm.v(0.7))))


# ---------------------------------------------------------------- objetos da parede
def _janela(s, mm):
    j = JANELA
    branco = (228, 222, 208)
    _caixa(s, mm, (206, 198, 182), j.x - 10, j.y - 10, j.w + 20, j.h + 20, luz=(236, 230, 218))
    _caixa(s, mm, branco, j.x - 4, j.y - 4, j.w + 8, j.h + 8)
    pygame.draw.rect(s, (18, 22, 52), mm.ret(*j))
    mx, my = j.centerx, j.y + j.h * 0.45
    _caixa(s, mm, branco, mx - 3, j.y, 6, j.h)
    _caixa(s, mm, branco, j.x, my - 3, j.w, 6)
    _caixa(s, mm, (220, 212, 196), j.x - 18, j.bottom + 6, j.w + 36, 8, luz=(240, 234, 222))  # peitoril
    # vaso com um cacto no peitoril
    vx, vy = j.centerx - 38, j.bottom + 6
    _poli(s, mm, (70, 140, 84), [(vx - 3.5, vy - 10), (vx - 3.5, vy - 26), (vx, vy - 30), (vx + 3.5, vy - 26), (vx + 3.5, vy - 10)])
    _poli(s, mm, (70, 140, 84), [(vx + 3, vy - 16), (vx + 8.5, vy - 16), (vx + 8.5, vy - 23), (vx + 11, vy - 23),
                                 (vx + 11, vy - 13), (vx + 3, vy - 13)])
    pygame.draw.line(s, (120, 190, 120), mm.p(vx - 1, vy - 27), mm.p(vx - 1, vy - 12), max(1, round(mm.v(0.8))))
    _poli(s, mm, (188, 104, 66), [(vx - 8, vy - 11), (vx + 8, vy - 11), (vx + 6, vy), (vx - 6, vy)])
    pygame.draw.rect(s, (210, 130, 90), mm.ret(vx - 8, vy - 11, 16, 2.5))
    # varão da cortina (as cortinas mexem e são desenhadas à parte)
    _linha(s, mm, CONTORNO, (-150, 140), (106, 140), 5.4)
    _linha(s, mm, (120, 84, 54), (-150, 140), (106, 140), 3.2)
    pygame.draw.circle(s, CONTORNO, mm.p(106, 140), mm.v(5.2))
    pygame.draw.circle(s, (150, 106, 66), mm.p(106, 140), mm.v(4))
    pygame.draw.circle(s, (190, 150, 100), mm.p(105, 139), mm.v(1.5))


def vidros():
    """Os quatro vidros da janela (coordenadas lógicas)."""
    j = JANELA
    mx, my = j.centerx, j.y + j.h * 0.45
    return [pygame.Rect(j.x, j.y, mx - 3 - j.x, my - 3 - j.y), pygame.Rect(mx + 3, j.y, j.right - mx - 3, my - 3 - j.y),
            pygame.Rect(j.x, my + 3, mx - 3 - j.x, j.bottom - my - 3),
            pygame.Rect(mx + 3, my + 3, j.right - mx - 3, j.bottom - my - 3)]


def _relogio(s, mm):
    cx, cy = RELOGIO
    r = R_RELOGIO
    pygame.draw.circle(s, CONTORNO, mm.p(cx, cy), mm.v(r + 1.2))
    pygame.draw.circle(s, (176, 70, 60), mm.p(cx, cy), mm.v(r))
    pygame.draw.circle(s, (206, 96, 80), mm.p(cx - 1, cy - 1), mm.v(r - 2))
    pygame.draw.circle(s, CONTORNO, mm.p(cx, cy), mm.v(r - 3.6))
    pygame.draw.circle(s, (244, 238, 222), mm.p(cx, cy), mm.v(r - 4.6))
    for i in range(12):
        a = i * math.pi / 6
        dentro = r - (9.5 if i % 3 == 0 else 7.6)
        pygame.draw.line(s, (60, 50, 50), mm.p(cx + math.sin(a) * (r - 5.8), cy - math.cos(a) * (r - 5.8)),
                         mm.p(cx + math.sin(a) * dentro, cy - math.cos(a) * dentro), max(1, round(mm.v(1.3 if i % 3 == 0 else 0.7))))
    # três da manhã: o ponteiro das horas no 3 e o dos minutos no 12
    _linha(s, mm, (40, 34, 36), (cx - 2, cy), (cx + 10.5, cy), 2.6)
    _linha(s, mm, (40, 34, 36), (cx, cy + 2.5), (cx, cy - 15), 1.8)
    pygame.draw.ellipse(s, (255, 255, 255), mm.ret(cx - 13, cy - 14, 9, 5))  # reflexo no vidro


def _calendario(s, mm):
    x, y, w, h = 404, 170, 54, 68
    pygame.draw.circle(s, (90, 90, 96), mm.p(x + w / 2, y - 5), mm.v(1.6))
    _linha(s, mm, (90, 90, 96), (x + w / 2, y - 5), (x + 12, y + 1), 0.7)
    _linha(s, mm, (90, 90, 96), (x + w / 2, y - 5), (x + w - 12, y + 1), 0.7)
    _caixa(s, mm, (240, 236, 226), x, y, w, h)
    pygame.draw.rect(s, (196, 52, 50), mm.ret(x, y, w, 14))
    _texto(s, mm, "NOVEMBRO", 8.5, (255, 244, 230), (x + w / 2, y + 7))
    cel_w, cel_h = (w - 6) / 7, (h - 20) / 5
    for i in range(35):
        cx, cy = x + 3 + (i % 7) * cel_w, y + 17 + (i // 7) * cel_h
        pygame.draw.rect(s, (200, 194, 182), mm.ret(cx, cy, cel_w, cel_h), max(1, round(mm.v(0.5))))
        if i < 17:  # dias riscados até hoje
            pygame.draw.line(s, (60, 64, 120), mm.p(cx + 1.4, cy + 1.4), mm.p(cx + cel_w - 1.4, cy + cel_h - 1.4), max(1, round(mm.v(0.7))))
            pygame.draw.line(s, (60, 64, 120), mm.p(cx + cel_w - 1.4, cy + 1.4), mm.p(cx + 1.4, cy + cel_h - 1.4), max(1, round(mm.v(0.7))))
    # o dia da prova, circulado de caneta vermelha
    cx, cy = x + 3 + 4 * cel_w, y + 17 + 3 * cel_h
    for k in range(2):
        pygame.draw.ellipse(s, (210, 40, 40), mm.ret(cx - 2.2 + k * 0.6, cy - 1.8 + k * 0.4, cel_w + 4, cel_h + 3.6),
                            max(1, round(mm.v(1.0))))
    _texto(s, mm, "PROVA!", 6.5, (210, 40, 40), (cx + cel_w / 2 + 1, cy + cel_h + 5.5), giro=-6)
    # a folha de baixo enrolando
    pygame.draw.polygon(s, (214, 208, 196), mm.pts([(x + w, y + h - 10), (x + w, y + h), (x + w - 10, y + h)]))
    pygame.draw.line(s, (170, 160, 146), mm.p(x + w, y + h - 10), mm.p(x + w - 10, y + h), max(1, round(mm.v(0.8))))


def _postit(s, mm, cx, cy, cor, linhas, giro):
    def desenho(cam, lm):
        _caixa(cam, lm, cor, -11, -11, 22, 22, 0.8)
        pygame.draw.rect(cam, lerp_cor(cor, (255, 255, 255), 0.35), lm.ret(-11, -11, 22, 4))
        for i, l in enumerate(linhas):
            img = ve.fonte(None, max(6, round(lm.v(9)))).render(l, True, (40, 46, 110))
            cam.blit(img, img.get_rect(center=lm.p(0, -1.5 + (i - (len(linhas) - 1) / 2) * 7.5)))
    _girado(s, mm, desenho, (cx, cy), (30, 30), giro)


def _camisa10(s, mm):
    """A camisa amarela 10 num cabide, esquecida na parede."""
    def desenho(cam, lm):
        amarelo = tons((240, 204, 40), 0.72, 0.35)
        verde = (0, 140, 60)
        pygame.draw.circle(cam, (110, 110, 118), lm.p(0, -50), lm.v(2.4))  # prego
        pygame.draw.arc(cam, (150, 150, 160), lm.ret(-4, -50, 8, 8), math.pi * 0.0, math.pi * 1.0, max(1, round(lm.v(1.2))))
        _linha(cam, lm, (150, 150, 160), (0, -42), (0, -38), 1.2)
        _linha(cam, lm, (120, 84, 54), (-30, -26), (0, -38), 2.6)  # cabide
        _linha(cam, lm, (120, 84, 54), (30, -26), (0, -38), 2.6)
        corpo = [(-16, -33), (-6, -31), (0, -26), (6, -31), (16, -33), (33, -22), (27, -8), (21, -11), (21, 36),
                 (12, 38), (0, 36), (-12, 38), (-21, 36), (-21, -11), (-27, -8), (-33, -22)]
        _poli(cam, lm, amarelo[1], corpo, 1.2)
        brilho = [(-14, -31), (-6, -29), (0, -24), (6, -29), (14, -31), (28, -22), (24, -12), (18, -14), (17, 31),
                  (0, 31), (-17, 30), (-18, -14), (-24, -12), (-29, -22)]
        pygame.draw.polygon(cam, amarelo[0], lm.pts(brilho))
        for a, b in (((-14, -12), (-9, 30)), ((8, -6), (13, 30)), ((-24, -18), (-19, -12))):  # dobras
            pygame.draw.line(cam, amarelo[1], lm.p(*a), lm.p(*b), max(1, round(lm.v(1.4))))
        pygame.draw.polygon(cam, verde, lm.pts([(-7, -31), (0, -21), (7, -31), (5, -32), (0, -25), (-5, -32)]))
        for lado in (-1, 1):  # punhos verdes
            pygame.draw.line(cam, verde, lm.p(lado * 33, -22), lm.p(lado * 27, -8), max(1, round(lm.v(2.4))))
        f = ve.fonte("grafite", max(8, round(lm.v(22))))
        num = f.render("10", True, verde)
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            borda = f.render("10", True, (0, 80, 36))
            cam.blit(borda, borda.get_rect(center=(lm.p(0, 8)[0] + ox * lm.v(0.9), lm.p(0, 8)[1] + oy * lm.v(0.9))))
        cam.blit(num, num.get_rect(center=lm.p(0, 8)))
    _girado(s, mm, desenho, (176, 222), (76, 112), 4)


def _poster(s, mm):
    """Pôster desbotado de um craque qualquer erguendo uma taça, com a fita descolando num canto."""
    p = POSTER

    def desenho(cam, lm):
        w, h = p.w, p.h
        x0, y0 = -w / 2, -h / 2
        _caixa(cam, lm, (150, 172, 146), x0, y0, w, h, 1.0)
        cx, cy = 0, y0 + 56
        cam.set_clip(lm.ret(x0, y0, w, h))
        for i in range(16):  # raios de sol atrás do craque
            if i % 2:
                continue
            a0, a1 = i * math.pi / 8, (i + 1) * math.pi / 8
            pts = [(cx, cy), (cx + math.cos(a0) * 90, cy + math.sin(a0) * 90), (cx + math.cos(a1) * 90, cy + math.sin(a1) * 90)]
            pygame.draw.polygon(cam, (172, 186, 150), lm.pts(pts))
        cam.set_clip(None)
        pygame.draw.rect(cam, (150, 172, 146), lm.ret(x0, y0, w, 18))
        tinta = (70, 88, 112)
        pes = y0 + h - 8
        # silhueta do craque: pernas abertas, braços para cima segurando a taça
        for a, b, r in (((cx - 4, pes - 30), (cx - 12, pes), 4.2), ((cx + 4, pes - 30), (cx + 12, pes), 4.2),
                        ((cx, pes - 32), (cx, pes - 56), 7.5), ((cx - 6, pes - 54), (cx - 9, pes - 74), 2.8),
                        ((cx + 6, pes - 54), (cx + 9, pes - 74), 2.8)):
            capsula(cam, tinta, lm.p(*a), lm.p(*b), lm.v(r), lm.v(r * 0.86))
        pygame.draw.circle(cam, tinta, lm.p(cx, pes - 64), lm.v(6.5))
        ouro = (226, 190, 92)
        ty = pes - 78
        poligono(cam, ouro, lm.pts([(cx - 11, ty - 19), (cx + 11, ty - 19), (cx + 7, ty - 6), (cx + 2.5, ty - 2),
                                    (cx + 3.5, ty + 2), (cx - 3.5, ty + 2), (cx - 2.5, ty - 2), (cx - 7, ty - 6)]), lm.v(0.9), (110, 90, 50))
        pygame.draw.line(cam, (250, 230, 160), lm.p(cx - 6, ty - 16), lm.p(cx - 4, ty - 8), max(1, round(lm.v(1.4))))
        for lado in (-1, 1):
            pygame.draw.arc(cam, ouro, lm.ret(cx + lado * 11 - 4, ty - 18, 8, 9), -math.pi / 2 if lado > 0 else math.pi / 2,
                            math.pi / 2 if lado > 0 else math.pi * 1.5, max(1, round(lm.v(1.4))))
        pygame.draw.rect(cam, ouro, lm.ret(cx - 4.5, ty + 2, 9, 3))
        for i in range(5):  # estrelinhas
            a = -math.pi / 2 + (i - 2) * 0.34
            pygame.draw.polygon(cam, (226, 214, 150), lm.pts(ve.estrela_pts(cx + math.cos(a) * 30, ty - 4 + math.sin(a) * 18 + 14, 3.2, 1.3)))
        _texto(cam, lm, "CAMPEÃO", 13, (196, 98, 86), (0, y0 + 9.5))
        # desbotado: tudo puxado para a cor do papel, com manchas
        papel = pygame.Surface(cam.get_size(), pygame.SRCALPHA)
        papel.fill((236, 228, 206, 0))
        pygame.draw.rect(papel, (226, 216, 190, 70), lm.ret(x0, y0, w, h))
        cam.blit(papel, (0, 0))
        rnd = random.Random(5)
        for _ in range(4):
            pygame.draw.ellipse(cam, (196, 182, 140), lm.ret(rnd.uniform(x0, -x0 - 14), rnd.uniform(y0, -y0 - 10), 12, 8),
                                max(1, round(lm.v(0.8))))
        # o canto de baixo descolando: dobra mostrando o verso
        pygame.draw.polygon(cam, (0, 0, 0, 0), lm.pts([(-x0 + 2, -y0 - 18), (-x0 + 2, -y0 + 2), (-x0 - 18, -y0 + 2)]))
        _poli(cam, lm, (226, 220, 200), [(-x0, -y0 - 18), (-x0 - 18, -y0), (-x0 - 13, -y0 - 13)], 0.9)
        # fitas: três presas, uma solta
        for fx, fy, g in ((x0 + 2, y0 + 1, 30), (-x0 - 2, y0 + 1, -30), (x0 + 2, -y0 - 1, -28)):
            def fita(c2, l2):
                pygame.draw.rect(c2, (238, 226, 196, 220), l2.ret(-8, -3, 16, 6))
            _girado(cam, lm, fita, (fx, fy), (20, 10), g)
    _girado(s, mm, desenho, p.center, (p.w + 26, p.h + 26), -2.5)


def _prateleira(s, mm):
    """Prateleira com um troféu pequeno, empoeirado, e chuteiras penduradas pelos cadarços."""
    y = 214
    for bx in (812, 906):  # mãos-francesas
        _poli(s, mm, (90, 90, 98), [(bx - 2, y + 4), (bx + 2, y + 4), (bx + 2, y + 18), (bx - 2, y + 12)], 0.8)
    _caixa(s, mm, (156, 108, 66), 792, y - 2, 140, 7, luz=(196, 146, 96))
    # troféu
    tx = 834
    _caixa(s, mm, (90, 58, 38), tx - 13, y - 13, 26, 11, luz=(120, 82, 54))
    pygame.draw.rect(s, (212, 196, 140), mm.ret(tx - 8, y - 10, 16, 5))
    ouro = tons((222, 176, 70), 0.62, 0.4)
    _poli(s, mm, ouro[1], [(tx - 4, y - 13), (tx + 4, y - 13), (tx + 2.4, y - 20), (tx - 2.4, y - 20)], 1.0)
    _poli(s, mm, ouro[0], [(tx - 13, y - 42), (tx + 13, y - 42), (tx + 10, y - 30), (tx + 4, y - 22), (tx - 4, y - 22),
                           (tx - 10, y - 30)], 1.0)
    for lado in (-1, 1):
        pygame.draw.arc(s, CONTORNO, mm.ret(tx + lado * 13 - 5.5, y - 41, 11, 11),
                        -math.pi / 2 if lado > 0 else math.pi / 2, math.pi / 2 if lado > 0 else math.pi * 1.5, max(1, round(mm.v(3.2))))
        pygame.draw.arc(s, ouro[0], mm.ret(tx + lado * 13 - 4.5, y - 40, 9, 9),
                        -math.pi / 2 if lado > 0 else math.pi / 2, math.pi / 2 if lado > 0 else math.pi * 1.5, max(1, round(mm.v(1.6))))
    pygame.draw.polygon(s, ouro[2], mm.pts([(tx - 9, y - 40), (tx - 5, y - 40), (tx - 6, y - 28), (tx - 8, y - 31)]))
    # poeira em cima de tudo
    poeira = (196, 190, 182)
    for (a, b) in (((tx - 12, y - 42.2), (tx + 12, y - 42.2)), ((tx - 12, y - 13.2), (tx + 12, y - 13.2)),
                   ((796, y - 2.4), (928, y - 2.4))):
        pygame.draw.line(s, poeira, mm.p(*a), mm.p(*b), max(1, round(mm.v(1.2))))
    # dois livros e um porta-retrato virado para a parede
    _caixa(s, mm, (70, 110, 150), 870, y - 30, 9, 28, luz=(100, 140, 180))
    _poli(s, mm, (150, 70, 64), [(881, y - 2), (889, y - 2), (898, y - 27), (890, y - 29)])
    _poli(s, mm, (120, 92, 70), [(906, y - 2), (922, y - 2), (918, y - 22), (910, y - 22)])
    # teia entre o troféu e a parede
    teia = (200, 204, 216)
    for a, b in (((tx + 13, y - 36), (tx + 26, y - 46)), ((tx + 12, y - 30), (tx + 26, y - 46)), ((tx + 18, y - 38), (tx + 22, y - 31))):
        pygame.draw.line(s, teia, mm.p(*a), mm.p(*b), 1)
    # chuteiras penduradas pelo cadarço num prego embaixo da prateleira
    px, py = 878, 252
    pygame.draw.circle(s, (110, 110, 118), mm.p(px, py), mm.v(2))
    for lado, dx, dy, giro in ((-1, -11, 46, 8), (1, 10, 54, -6)):
        _linha(s, mm, CONTORNO, (px, py), (px + dx, py + dy - 17), 2.2)
        _linha(s, mm, (236, 236, 236), (px, py), (px + dx, py + dy - 17), 1.1)

        def chuteira(cam, lm, lado=lado):
            vermelho = tons((206, 46, 42), 0.6, 0.4)
            pts = [(-5, -12), (4, -12), (5, 2), (12, 7), (12, 12), (-6, 12), (-7, 4)]
            pts = [(x * lado, y) for x, y in pts]
            _poli(cam, lm, vermelho[0], pts, 1.1)
            pygame.draw.polygon(cam, vermelho[1], lm.pts([(-6 * lado, 9.5), (12 * lado, 9.5), (12 * lado, 12), (-6 * lado, 12)]))
            pygame.draw.line(cam, vermelho[2], lm.p(-3 * lado, -10), lm.p(-4 * lado, 4), max(1, round(lm.v(1.2))))
            for i in range(3):
                pygame.draw.line(cam, (240, 240, 240), lm.p((-1 + i * 0.5) * lado, -8 + i * 3.4),
                                 lm.p((3 + i * 0.5) * lado, -7 + i * 3.4), max(1, round(lm.v(1.0))))
            for i in range(3):  # travas
                pygame.draw.rect(cam, (40, 40, 44), lm.ret((-4 + i * 6) * lado - 1.2, 12, 2.4, 2.4))
        _girado(s, mm, chuteira, (px + dx, py + dy), (34, 34), giro, 1.4)


def _tomada(s, mm):
    _caixa(s, mm, (226, 222, 210), 832, 404, 14, 20, 0.9, 1.5)
    for y in (409, 418):
        pygame.draw.circle(s, (80, 80, 84), mm.p(837, y), mm.v(1))
        pygame.draw.circle(s, (80, 80, 84), mm.p(841, y), mm.v(1))
    pts = [(839, 418), (836, 432), (818, 438), (800, 420)]  # o fio do monitor
    pygame.draw.lines(s, (40, 40, 46), False, mm.pts(pts), max(1, round(mm.v(1.6))))


# ---------------------------------------------------------------- móveis
def _cama(s, mm, rnd):
    madeira = tons((128, 84, 52), 0.62, 0.35)
    # pernas e estrado
    for x in (-118, 104):
        _caixa(s, mm, madeira[1], x, 440, 11, PISO - 440, luz=madeira[0])
    _caixa(s, mm, madeira[0], -150, 424, 266, 20, luz=madeira[2])
    # pé da cama (cabeceira de trás fica fora da tela)
    _caixa(s, mm, madeira[0], 106, 360, 13, PISO - 360, 1.1, 2, luz=madeira[2])
    pygame.draw.circle(s, CONTORNO, mm.p(112.5, 356), mm.v(7.6))
    pygame.draw.circle(s, madeira[0], mm.p(112.5, 356), mm.v(6.4))
    pygame.draw.circle(s, madeira[2], mm.p(110.5, 354), mm.v(2.2))
    # colchão e lençol
    _caixa(s, mm, (226, 224, 216), -150, 394, 258, 32, 1.1, 4)
    # travesseiro amassado
    travesseiro = [(-150, 366), (-130, 358), (-100, 357), (-80, 364), (-72, 380), (-78, 396), (-110, 400), (-150, 398)]
    _poli(s, mm, (232, 230, 224), travesseiro, 1.2)
    pygame.draw.polygon(s, (246, 244, 240), mm.pts([(-146, 368), (-126, 362), (-100, 361), (-86, 368), (-100, 372), (-130, 374)]))
    pygame.draw.lines(s, (190, 188, 182), False, mm.pts([(-112, 366), (-104, 380), (-108, 394)]), max(1, round(mm.v(1))))
    # cobertor embolado, caindo pela beirada
    cob = tons((66, 124, 138), 0.62, 0.4)
    topo = [(x, 386 - 7 * abs(math.sin(x * 0.045 + 0.6)) - 3 * math.sin(x * 0.11)) for x in range(-150, 92, 4)]

    def barra(x):
        return 462 + 7 * math.sin(x * 0.075 + 1.2) + 3 * math.sin(x * 0.19)
    lado = [(92, 384), (98, 400), (101, 424), (99, 446)]
    frente = [(x, barra(x)) for x in range(96, -154, -4)]
    _poli(s, mm, cob[0], topo + lado + frente, 1.2)
    for x in range(-136, 90, 30):  # dobras que caem pela beirada
        dobra = [(x + 4, 394), (x + 1, 420), (x - 2, barra(x - 2) - 2)]
        pygame.draw.lines(s, cob[1], False, mm.pts(dobra), max(1, round(mm.v(2.4))))
        pygame.draw.lines(s, cob[2], False, mm.pts([(px + 5, py) for px, py in dobra[:2]]), max(1, round(mm.v(1.0))))
    for dy in (-12, -8):  # listras perto da barra
        pygame.draw.lines(s, (226, 204, 130), False, mm.pts([(x, barra(x) + dy) for x in range(-150, 98, 4)]),
                          max(1, round(mm.v(1.6))))
    pygame.draw.lines(s, cob[2], False, mm.pts(topo[2:-2]), max(1, round(mm.v(1.2))))
    # o lençol aparecendo onde o cobertor foi chutado
    _poli(s, mm, (240, 238, 232), [(66, 392), (98, 390), (104, 404), (90, 412), (72, 404)], 0.9)


def _cadeira(s, mm):
    madeira = tons((140, 92, 56), 0.6, 0.35)
    hx = QUADRIL[0]
    assento = QUADRIL[1] + 3.4 * E_EST
    # pernas de trás (mais escuras, um pouco mais para o fundo)
    for x in (hx - 22, hx + 28):
        _caixa(s, mm, madeira[1], x, assento + 4, 6, PISO - 8 - assento - 4)
    # encosto: montante inclinado com a travessa de cima
    _poli(s, mm, madeira[0], [(hx - 39, assento + 2), (hx - 32, assento + 2), (hx - 42, assento - 96), (hx - 49, assento - 96)])
    _caixa(s, mm, madeira[0], hx - 53, assento - 104, 15, 14, 1.1, 2, luz=madeira[2])
    _caixa(s, mm, madeira[0], hx - 37, assento + 1, 74, 7, 1.1, 2, luz=madeira[2])
    for x in (hx - 34, hx + 30):
        _caixa(s, mm, madeira[0], x, assento + 8, 6, PISO - assento - 8, luz=madeira[2])
    _caixa(s, mm, madeira[1], hx - 30, assento + 32, 62, 4)


def _mesa(s, mm):
    madeira = tons((160, 110, 68), 0.6, 0.35)
    x0, x1 = MESA_X
    # pernas de trás e o fundo
    _caixa(s, mm, madeira[1], x0 + 30, MESA_Y + 10, 8, PISO - 14 - MESA_Y - 10)
    # tampo: a face de cima (um pouco em perspectiva) e a borda da frente
    _poli(s, mm, madeira[2], [(x0 + 6, MESA_Y - 7), (x1 - 4, MESA_Y - 7), (x1, MESA_Y), (x0, MESA_Y)])
    _caixa(s, mm, madeira[0], x0, MESA_Y, x1 - x0, 11, luz=madeira[2])
    _caixa(s, mm, madeira[0], x0 + 4, MESA_Y + 11, 11, PISO - MESA_Y - 11, luz=madeira[2])
    # gaveteiro
    gx, gw = 704, 94
    _caixa(s, mm, madeira[0], gx, MESA_Y + 11, gw, PISO - MESA_Y - 11)
    altura = (PISO - MESA_Y - 15) / 3
    for i in range(3):
        y = MESA_Y + 13 + i * altura
        _caixa(s, mm, madeira[0], gx + 4, y, gw - 8, altura - 3, 0.9, 1.5, luz=madeira[2])
        pygame.draw.rect(s, CONTORNO, mm.ret(gx + gw / 2 - 9, y + altura / 2 - 3.2, 18, 4.4), border_radius=round(mm.v(2)))
        pygame.draw.rect(s, (210, 176, 90), mm.ret(gx + gw / 2 - 8, y + altura / 2 - 2.4, 16, 2.8), border_radius=round(mm.v(1.4)))
    # uma meia saindo da gaveta do meio
    y = MESA_Y + 13 + altura
    _poli(s, mm, (232, 232, 228), [(gx + 20, y - 1), (gx + 30, y - 1), (gx + 31, y + 10), (gx + 36, y + 16), (gx + 30, y + 19),
                                   (gx + 22, y + 12)], 0.9)


def _teclado_mouse(s, mm):
    x0, x1 = 378, 462
    _poli(s, mm, (52, 54, 64), [(x0, MESA_Y - 1), (x1, MESA_Y - 1), (x1 - 4, MESA_Y - 8), (x0 + 5, MESA_Y - 8)], 1.0)
    pygame.draw.rect(s, (36, 38, 46), mm.ret(x0, MESA_Y - 1.5, x1 - x0, 2))
    for fileira in range(3):
        y = MESA_Y - 7 + fileira * 2
        xa = x0 + 6 - fileira * 0.6
        while xa < x1 - 6:
            pygame.draw.rect(s, (108, 110, 124), mm.ret(xa, y, 3.6, 1.2))
            xa += 4.6
    # mouse com o fio indo para trás do monitor
    pygame.draw.lines(s, (40, 40, 46), False, mm.pts([(470, MESA_Y - 5), (466, MESA_Y - 9), (476, MESA_Y - 9), (490, MESA_Y - 7)]),
                      max(1, round(mm.v(1.1))))
    elipse(s, (70, 72, 84), mm.ret(464, MESA_Y - 6, 15, 6), mm.v(1.0))
    pygame.draw.ellipse(s, (110, 112, 126), mm.ret(466, MESA_Y - 5.5, 7, 2.4))


def _monitor(s, mm):
    pygame.draw.ellipse(s, CONTORNO, mm.ret(518, MESA_Y - 7.5, 56, 9))
    pygame.draw.ellipse(s, (58, 60, 70), mm.ret(519, MESA_Y - 6.8, 54, 7))
    _caixa(s, mm, (52, 54, 64), 539, MONITOR.bottom - 2, 14, MESA_Y - 6 - MONITOR.bottom + 2, luz=(80, 82, 94))
    _caixa(s, mm, (40, 42, 50), *MONITOR, 1.2, 5, luz=(84, 86, 100))
    pygame.draw.rect(s, (20, 20, 26), mm.ret(*TELA_PC.inflate(2, 2)))
    pygame.draw.circle(s, (20, 20, 26), mm.p(MONITOR.centerx, MONITOR.y + 4), mm.v(1.4))  # câmera
    # post-its grudados na moldura
    _postit(s, mm, MONITOR.right - 3, MONITOR.y + 30, (250, 150, 170), ["Δ=b²", "-4ac"], -8)
    _postit(s, mm, MONITOR.x + 4, MONITOR.y - 4, (250, 230, 110), ["E=mc²"], 9)


def _caneca_canetas(s, mm, rnd):
    cx, cy = CANECA
    caneca = tons((214, 84, 70), 0.64, 0.4)
    pygame.draw.arc(s, CONTORNO, mm.ret(cx + 7, cy + 5, 12, 14), -math.pi / 2, math.pi / 2, max(1, round(mm.v(5))))
    pygame.draw.arc(s, caneca[0], mm.ret(cx + 8, cy + 6, 10, 12), -math.pi / 2, math.pi / 2, max(1, round(mm.v(2.6))))
    _poli(s, mm, caneca[0], [(cx - 11, cy), (cx + 11, cy), (cx + 10, MESA_Y - 2), (cx - 10, MESA_Y - 2)])
    pygame.draw.polygon(s, caneca[1], mm.pts([(cx + 4, cy + 1), (cx + 11, cy + 1), (cx + 10, MESA_Y - 2), (cx + 4, MESA_Y - 2)]))
    pygame.draw.line(s, caneca[2], mm.p(cx - 7, cy + 4), mm.p(cx - 7, MESA_Y - 6), max(1, round(mm.v(1.6))))
    elipse(s, (226, 220, 210), mm.ret(cx - 11, cy - 3, 22, 6), mm.v(1.0))
    pygame.draw.ellipse(s, (70, 40, 24), mm.ret(cx - 9, cy - 2, 18, 4))
    # canetas e um lápis largados na mesa
    for (a, b, cor) in (((600, MESA_Y - 2), (628, MESA_Y - 3), (40, 70, 180)), ((604, MESA_Y - 0.5), (626, MESA_Y + 0.5), (200, 40, 40))):
        _linha(s, mm, CONTORNO, a, b, 3.4)
        _linha(s, mm, cor, a, b, 2)
    # bolinhas de papel perto do teclado
    for x, y, r in ((362, MESA_Y - 5, 5), (371, MESA_Y - 4, 4)):
        _papel_amassado(s, mm, x, y, r, rnd)


def _caderno(s, mm):
    """Caderno do ENEM em pé, encostado na pilha de livros."""
    def desenho(cam, lm):
        _caixa(cam, lm, (44, 86, 176), -26, -42, 52, 84, 1.2, 2)
        pygame.draw.rect(cam, (64, 110, 200), lm.ret(-20, -42, 46, 3))
        pygame.draw.rect(cam, (250, 214, 60), lm.ret(-20, -10, 46, 20))
        _texto(cam, lm, "ENEM", 15, (30, 60, 140), (3, 0), nome="grafite")
        _texto(cam, lm, "CADERNO DE ESTUDOS", 5.2, (230, 236, 250), (3, 17))
        for i in range(10):  # espiral
            y = -38 + i * 8.2
            pygame.draw.ellipse(cam, CONTORNO, lm.ret(-30, y - 1.2, 9, 4.4))
            pygame.draw.ellipse(cam, (200, 204, 214), lm.ret(-29.4, y - 0.8, 7.8, 3.4), max(1, round(lm.v(1))))
        pygame.draw.rect(cam, (240, 236, 224), lm.ret(24, -40, 3, 80))  # folhas
    _girado(s, mm, desenho, (684, MESA_Y - 42), (64, 92), -9)


def _livros(s, mm):
    x0 = 720
    y = MESA_Y
    for i, (nome, cor, w, h, dx) in enumerate((("MAT", (60, 132, 82), 78, 17, 0), ("FÍS", (186, 62, 52), 72, 16, 4),
                                                 ("QUÍ", (204, 160, 44), 76, 15, -2), ("HIST", (66, 98, 184), 70, 15, 3))):
        b, sm, cl = tons(cor, 0.62, 0.35)
        x = x0 + dx
        y -= h
        _poli(s, mm, (236, 230, 212), [(x + 2, y + 0.5), (x + w - 2, y + 0.5), (x + w - 4, y - 4), (x + 4, y - 4)], 0.9)  # páginas
        for k in range(3):
            pygame.draw.line(s, (200, 192, 172), mm.p(x + 6, y - 1 - k * 1.2), mm.p(x + w - 6, y - 1 - k * 1.2), 1)
        _caixa(s, mm, b, x, y, w, h, 1.0, 2.5)
        pygame.draw.rect(s, cl, mm.ret(x + 1.5, y + 1, w - 3, 2))
        pygame.draw.rect(s, sm, mm.ret(x + 1.5, y + h - 3, w - 3, 2))
        pygame.draw.rect(s, lerp_cor(cor, (250, 240, 210), 0.75), mm.ret(x + w / 2 - 15, y + 3, 30, h - 6))
        _texto(s, mm, nome, h - 5.5, lerp_cor(cor, (20, 20, 30), 0.45), (x + w / 2, y + h / 2))
        for lx in (x + 8, x + w - 8):
            pygame.draw.line(s, cl, mm.p(lx, y + 2), mm.p(lx, y + h - 2), max(1, round(mm.v(1.2))))
    return y


def _luminaria(s, mm, topo_livros):
    """Luminária de braço, de pé em cima dos livros, apontando para o caderno e a caneca."""
    base = (774, topo_livros)
    cot = (790, topo_livros - 50)
    ombro = (754, 262)
    verde = tons((62, 108, 86), 0.6, 0.4)
    pygame.draw.ellipse(s, CONTORNO, mm.ret(base[0] - 17, base[1] - 6, 34, 9))
    pygame.draw.ellipse(s, verde[0], mm.ret(base[0] - 16, base[1] - 5.4, 32, 7.4))
    for a, b in ((base, cot), (cot, ombro)):
        _linha(s, mm, CONTORNO, a, b, 4.2)
        _linha(s, mm, (150, 152, 160), a, b, 2.2)
        meio = ((a[0] + b[0]) / 2 + 3, (a[1] + b[1]) / 2)
        pygame.draw.line(s, (120, 122, 130), mm.p(*a), mm.p(*meio), max(1, round(mm.v(0.8))))
    for p in (cot, ombro):
        pygame.draw.circle(s, CONTORNO, mm.p(*p), mm.v(3.6))
        pygame.draw.circle(s, (150, 152, 160), mm.p(*p), mm.v(2.4))
    ax, ay = EIXO_LAMPADA
    nx, ny = -ay, ax
    bx, by = LAMPADA
    fundo = (bx - ax * 26, by - ay * 26)
    cupula = [(fundo[0] + nx * 5, fundo[1] + ny * 5), (bx + nx * 17, by + ny * 17), (bx - nx * 17, by - ny * 17),
              (fundo[0] - nx * 5, fundo[1] - ny * 5)]
    _poli(s, mm, verde[0], cupula, 1.2)
    pygame.draw.polygon(s, verde[2], mm.pts([cupula[0], (bx + nx * 12, by + ny * 12), (bx + nx * 8, by + ny * 8),
                                             (fundo[0] + nx * 2, fundo[1] + ny * 2)]))
    _linha(s, mm, CONTORNO, ombro, fundo, 4)
    _linha(s, mm, (150, 152, 160), ombro, fundo, 2)


def _bola_murcha(s, mm):
    """A bola de futebol esquecida no chão: murcha (achatada, com um amassado) e com teia."""
    cx, cy = BOLA
    r = R_BOLA
    lado = round(mm.v(r * 2 + 8))
    b = pygame.Surface((lado, lado), pygame.SRCALPHA)
    b.fill((*CONTORNO, 0))
    c = lado / 2
    rr = mm.v(r)
    pygame.draw.circle(b, CONTORNO, (c, c), rr + mm.v(1.3))
    pygame.draw.circle(b, (236, 236, 232), (c, c), rr)
    preto = (34, 34, 42)
    giro = 0.35
    centros = [(c + rr * 0.08, c - rr * 0.05, rr * 0.3, giro)]
    for j in range(5):
        a = giro + j * 2 * math.pi / 5 + math.pi / 5
        centros.append((c + math.cos(a) * rr * 0.84, c + math.sin(a) * rr * 0.84, rr * 0.28, a + math.pi / 5))
    cx0, cy0 = centros[0][:2]
    for j in range(5):  # costuras entre os gomos
        a = giro + j * 2 * math.pi / 5 - math.pi / 2 + math.pi / 5
        p0 = (cx0 + math.cos(a) * rr * 0.3, cy0 + math.sin(a) * rr * 0.3)
        p1 = (cx0 + math.cos(a) * rr * 0.62, cy0 + math.sin(a) * rr * 0.62)
        pygame.draw.line(b, (150, 150, 156), p0, p1, max(1, round(mm.v(0.8))))
    for x, y, rp, a in centros:
        pygame.draw.polygon(b, preto, ve.estrela_pts(x, y, rp, rp * 0.81, 5, a))
    corte = pygame.Surface((lado, lado), pygame.SRCALPHA)
    pygame.draw.circle(corte, (255, 255, 255, 255), (c, c), rr + mm.v(1.3))
    b.blit(corte, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    pygame.draw.circle(b, CONTORNO, (c, c), rr + mm.v(1.3), max(1, round(mm.v(1.3))))
    sombra = ve.mancha_suave(rr * 1.1, rr * 1.1, (40, 40, 70), 150)  # volume: sombra embaixo à direita
    b.blit(sombra, sombra.get_rect(center=(c + rr * 0.55, c + rr * 0.6)), special_flags=pygame.BLEND_RGBA_SUB)
    pygame.draw.ellipse(b, (255, 255, 255), (c - rr * 0.6, c - rr * 0.62, rr * 0.42, rr * 0.26))
    # murcha: achatada e com um amassado em cima
    b = pygame.transform.smoothscale(b, (round(lado * 1.08), round(lado * 0.8)))
    w2, h2 = b.get_size()
    amassado = [(w2 * 0.34, h2 * 0.14), (w2 * 0.5, h2 * 0.26), (w2 * 0.66, h2 * 0.15)]
    pygame.draw.lines(b, (150, 150, 158), False, amassado, max(1, round(mm.v(1.4))))
    pygame.draw.lines(b, (255, 255, 255), False, [(x, y - mm.v(1.4)) for x, y in amassado], max(1, round(mm.v(0.8))))
    base = mm.p(cx, cy + r * 0.8)
    s.blit(b, b.get_rect(midbottom=(base[0], base[1] + mm.v(4) * 0.8)))


def _teia(s, mm):
    """Teia entre a bola, a perna da cama e o chão."""
    cam = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    cam.fill((220, 224, 236, 0))
    centro = (110, 516)
    pontas = [(110, 452), (115, 470), (116, 488), (118, 525), (128, 528), (96, 568), (84, 548), (92, 506)]
    fio = max(1, round(mm.v(0.55)))
    for p in pontas:
        pygame.draw.line(cam, (236, 240, 250, 220), mm.p(*centro), mm.p(*p), fio)
    for k in (0.25, 0.45, 0.68, 0.9):
        pts = [mm.p(lerp(centro[0], x, k), lerp(centro[1], y, k) + 1.5 * k) for x, y in pontas]
        pygame.draw.lines(cam, (236, 240, 250, 190), True, pts, fio)
    s.blit(cam, (0, 0))


def _lixeira(s, mm, rnd):
    x0, x1, y0, y1 = 838, 900, 496, 566
    for x, y, r in ((850, 492, 8), (866, 488, 9), (884, 493, 8), (872, 498, 7)):
        _papel_amassado(s, mm, x, y, r, rnd)
    pts = [(x0, y0), (x1, y0), (x1 - 6, y1), (x0 + 6, y1)]
    _poli(s, mm, (70, 76, 90), pts, 1.2)
    for i in range(1, 9):  # tela de arame
        k = i / 9
        pygame.draw.line(s, (40, 44, 54), mm.p(lerp(x0, x1, k), y0), mm.p(lerp(x0 + 6, x1 - 6, k), y1), max(1, round(mm.v(1))))
    for k in (0.33, 0.66):
        pygame.draw.line(s, (40, 44, 54), mm.p(lerp(x0, x0 + 6, k), lerp(y0, y1, k)), mm.p(lerp(x1, x1 - 6, k), lerp(y0, y1, k)),
                         max(1, round(mm.v(1))))
    _caixa(s, mm, (110, 116, 130), x0 - 2, y0 - 2, x1 - x0 + 4, 4, 1.0, 1.5)
    for x, y, r in ((824, 568, 7), (914, 556, 6.5), (800, 534, 5.5), (618, 536, 6), (660, 552, 5)):
        _papel_amassado(s, mm, x, y, r, rnd)


# ---------------------------------------------------------------- céu, tela do computador e cortinas
def _ceu(m, w, h):
    """O que se vê pela janela (sem as estrelas, que cintilam): céu, cidade e lua. Na resolução final."""
    j = JANELA
    r = m.ret(*j)
    s = _degrade_v(r.w, r.h, (8, 12, 38), (46, 44, 92))
    lm = Mapa(m.k, m.ox - r.x, m.oy - r.y)
    rnd = random.Random(31)
    for fileira, (cor, alt, luzes) in enumerate((((30, 32, 66), (36, 70), 0.06), ((14, 16, 34), (20, 56), 0.14))):
        x = j.x - 6
        while x < j.right:
            bw = rnd.uniform(12, 24)
            bh = rnd.uniform(*alt)
            topo = j.bottom - bh
            pygame.draw.rect(s, cor, lm.ret(x, topo, bw + 0.5, bh))
            if fileira and rnd.random() < 0.35:  # antena
                pygame.draw.line(s, cor, lm.p(x + bw / 2, topo), lm.p(x + bw / 2, topo - 7), max(1, round(m.v(0.8))))
            yy = topo + 4
            while yy < j.bottom - 3:
                xx = x + 3
                while xx < x + bw - 3:
                    if rnd.random() < luzes:
                        pygame.draw.rect(s, rnd.choice(((255, 214, 130), (255, 236, 180), (170, 200, 255))), lm.ret(xx, yy, 2, 2.4))
                    xx += 4.5
                yy += 6
            x += bw + rnd.uniform(0, 3)
    # lua minguante com crateras
    lx, ly = j.right - 34, j.y + 30
    cor_lua = (240, 236, 210)
    pygame.draw.circle(s, cor_lua, lm.p(lx, ly), m.v(14))
    for dx, dy, rr in ((-4, -3, 2.6), (3, 4, 2), (5, -5, 1.4)):
        pygame.draw.circle(s, (214, 210, 186), lm.p(lx + dx, ly + dy), m.v(rr))
    sombra = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    pygame.draw.circle(sombra, (14, 18, 50, 215), lm.p(lx - 7, ly - 3), m.v(13.5))
    s.blit(sombra, (0, 0))
    halo = ve.brilho_radial(m.v(48), m.v(48), (58, 60, 88), 2.2)
    s.blit(halo, halo.get_rect(center=lm.p(lx, ly)), special_flags=pygame.BLEND_RGB_ADD)
    return s, r


def _estrelas():
    rnd = random.Random(9)
    lista = []
    for v in vidros():
        for _ in range(4):
            x, y = rnd.uniform(v.x + 4, v.right - 4), rnd.uniform(v.y + 4, min(v.bottom - 4, JANELA.bottom - 66))
            if y > v.y + 3:
                lista.append((x, y, rnd.uniform(0, 6.28), rnd.uniform(1.2, 3.2), rnd.random() < 0.25))
    return lista


def _tela_pc(m):
    """A tela do simulado, sem o texto que está sendo digitado. Na resolução final."""
    r = m.ret(*TELA_PC)
    s = pygame.Surface(r.size)
    s.blit(_degrade_v(r.w, r.h, (226, 236, 252), (196, 212, 240)), (0, 0))
    lm = Mapa(m.k, m.ox - r.x, m.oy - r.y)
    x0, y0 = TELA_PC.topleft
    pygame.draw.rect(s, (40, 92, 192), lm.ret(x0, y0, TELA_PC.w, 15))
    img = ve.fonte("grafite", max(7, round(m.v(8.4)))).render("SIMULADO ENEM", True, (255, 255, 255))
    s.blit(img, img.get_rect(midleft=lm.p(x0 + 5, y0 + 7.8)))
    img = ve.fonte("letreiro", max(7, round(m.v(8.5)))).render("03:00", True, (255, 220, 90))
    s.blit(img, img.get_rect(midright=lm.p(TELA_PC.right - 5, y0 + 7.5)))
    img = ve.fonte("letreiro", max(7, round(m.v(8.6)))).render("REDAÇÃO  ·  rascunho 7", True, (40, 52, 96))
    s.blit(img, img.get_rect(midleft=lm.p(x0 + 6, y0 + 23)))
    pygame.draw.line(s, (170, 186, 220), lm.p(x0 + 6, y0 + 30), lm.p(TELA_PC.right - 6, y0 + 30), 1)
    # botão de enviar e a barra de rolagem
    pygame.draw.rect(s, (52, 160, 90), lm.ret(TELA_PC.right - 34, TELA_PC.bottom - 13, 28, 9), border_radius=round(m.v(2)))
    img = ve.fonte("letreiro", max(6, round(m.v(6.5)))).render("ENVIAR", True, (255, 255, 255))
    s.blit(img, img.get_rect(center=lm.p(TELA_PC.right - 20, TELA_PC.bottom - 8.5)))
    pygame.draw.rect(s, (180, 194, 222), lm.ret(TELA_PC.right - 4, y0 + 32, 2, TELA_PC.h - 50))
    pygame.draw.rect(s, (110, 130, 180), lm.ret(TELA_PC.right - 4, y0 + 44, 2, 14))
    return s, r


LINHAS_PC = 5


def _palavras(seed):
    """Tamanhos das palavras de cada linha da redação."""
    rnd = random.Random(seed)
    linhas = []
    for i in range(LINHAS_PC):
        x, pal = 0.0, []
        fim = TELA_PC.w - 18 - (rnd.uniform(10, 50) if i == LINHAS_PC - 1 else rnd.uniform(0, 8))
        while True:
            w = rnd.uniform(5, 19)
            if x + w > fim:
                break
            pal.append((x, w))
            x += w + 3
        linhas.append(pal)
    return linhas


def _cortina(mm, fase, lado):
    """Uma das cortinas (lado -1: esquerda; 1: direita), com a barra balançando com a brisa."""
    x0, x1 = (-140, -72) if lado < 0 else (38, 104)
    y0, y1 = 141, 352
    n = 6
    cor = tons((168, 70, 80), 0.62, 0.3)

    def borda(i, y):
        k = ((y - y0) / (y1 - y0)) ** 1.6
        balanco = math.sin(fase + i * 0.45) * 4.2 * k
        franzido = -lado * k * 6  # a barra puxa um pouco para o lado da parede
        return x0 + (x1 - x0) * i / n + balanco + franzido * (1 - i / n if lado > 0 else i / n)
    ys = [y0 + (y1 - y0) * k / 10 for k in range(11)]
    barra = [(borda(i, y1), y1 + (3 if i % 2 else -1) + math.sin(fase + i) * 0.8) for i in range(n + 1)]
    contorno = [(borda(0, y), y) for y in ys] + barra[1:-1] + [(borda(n, y), y) for y in reversed(ys)]
    margem = 12
    caixa = mm.ret(min(x0, x1) - margem, y0 - 6, abs(x1 - x0) + margem * 2, y1 - y0 + 14)
    s = pygame.Surface(caixa.size, pygame.SRCALPHA)
    s.fill((*CONTORNO, 0))
    local = Mapa(mm.k, mm.ox - caixa.x, mm.oy - caixa.y)
    poligono(s, cor[0], local.pts(contorno), mm.v(1.2))
    for i in range(n):  # dobras: metade clara, metade escura
        meio = [(lerp(borda(i, y), borda(i + 1, y), 0.5), y) for y in ys]
        esq = [(borda(i, y), y) for y in ys]
        dir_ = [(borda(i + 1, y), y) for y in ys]
        pygame.draw.polygon(s, cor[2] if lado < 0 else cor[0], local.pts(esq + list(reversed(meio))))
        pygame.draw.polygon(s, cor[1], local.pts(meio + list(reversed(dir_))))
        pygame.draw.lines(s, lerp_cor(cor[1], (40, 10, 20), 0.3), False, local.pts(dir_), max(1, round(mm.v(0.8))))
    for i in range(n + 1):  # argolas no varão
        pygame.draw.circle(s, CONTORNO, local.p(borda(i, y0), y0 - 1), mm.v(2.8), max(1, round(mm.v(1.6))))
    return s, caixa


# ---------------------------------------------------------------- o estudante
def _membro(s, segs, cores, o, luz):
    """Braço ou perna (como no visual_etapas), com a luz vindo do lado que se quer."""
    base, sombra, clara = cores
    dx, dy = luz
    for a, b, ra, rb in segs:
        capsula(s, CONTORNO, a, b, ra + o, rb + o)
    for a, b, ra, rb in segs:
        capsula(s, sombra, a, b, ra, rb)
    for k, raio, cor in ((0.28, 0.74, base), (0.55, 0.22, clara)):
        for a, b, ra, rb in segs:
            capsula(s, cor, (a[0] + dx * ra * k, a[1] + dy * ra * k), (b[0] + dx * rb * k, b[1] + dy * rb * k), ra * raio, rb * raio)


def _volume(s, cores, pts, o, luz, k=0.84, desloc=2.2):
    base, sombra, clara = cores
    poligono(s, sombra, pts, o)
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    pygame.draw.polygon(s, base, [(cx + (x - cx) * k + luz[0] * o * desloc, cy + (y - cy) * k + luz[1] * o * desloc) for x, y in pts])


# poses de digitação: quanto cada dedo sobe (unidades) e quanto o punho sobe, mão de trás e mão da frente
DIGITA = [((0, 0.9, 0), -0.2, (0.9, 0, 0), 0.0), ((0.9, 0, 0), 0.0, (0, 0, 0.9), -0.25),
          ((0, 0, 0.9), -0.15, (0, 0.9, 0), 0.0), ((0, 0, 0), 0.0, (0.9, 0.9, 0), -0.2)]
PARADO = ((0, 0, 0), -0.5, (0, 0, 0), -0.6)
CANVAS_CORPO = (-14, -28, 42, 22)  # x0, y0, x1, y1 do corpo, em unidades (origem no quadril)


def _subir(y, queda):
    """Quanto o ombro (e o que está acima) desce no suspiro: nada no quadril, tudo da altura do ombro para cima."""
    return y + queda * limitar(-y / 19, 0.0, 1.0)


def pontos_estudante(queda):
    """Pontos de referência do estudante (unidades, origem no quadril): ombro e centro da cabeça."""
    return {"cabeca": (17.6, _subir(-29.6, queda)), "pescoco": ((9.8, _subir(-19.4, queda)), (13.4, _subir(-23.6, queda)))}


def _desenhar_corpo(s, q, e, ap, queda, digita):
    o = 1.15 * e
    luz = LUZ_EST
    pele = tons(PELE_EST, 0.72, 0.35)
    pele_tras = tons(lerp_cor(PELE_EST, (60, 40, 50), 0.25), 0.72, 0.3)
    camisa = tons(ap["camisa"], 0.62, 0.38)
    camisa_tras = tons(lerp_cor(ap["camisa"], (30, 20, 40), 0.3), 0.62, 0.3)
    calcao = tons(ap["calcao"], 0.62, 0.4)
    dedos_tras, punho_tras, dedos_frente, punho_frente = digita

    def up(x, y):
        return q(x, _subir(y, queda))

    def braco(ombro, punho, dedos, cores, manga):
        cot = ve._ik(ombro, punho, 12.6, 12.2, (0.15, 1))
        a, b, c = q(*ombro), q(*cot), q(*punho)
        _membro(s, [(a, b, 2.3 * e, 2.0 * e), (b, c, 2.0 * e, 1.65 * e)], cores, o, luz)
        mb, ms, ml = manga
        ve._faixa(s, CONTORNO, a, b, 3.5 * e + o, 3.0 * e + o, 0, 0.5)
        ve._faixa(s, ms, a, b, 3.5 * e, 3.0 * e, 0, 0.5)
        ve._faixa(s, mb, (a[0] + luz[0] * e * 0.7, a[1] + luz[1] * e * 0.7), b, 2.6 * e, 2.2 * e, 0, 0.46)
        _mao(s, q, e, o, punho, dedos, cores, luz)

    # braço de trás
    ombro_tras = (8.4, _subir(-18.8, queda))
    braco(ombro_tras, (31.4, Y_PUNHO - 0.4 + punho_tras), dedos_tras, pele_tras, camisa_tras)
    # perna de trás e perna da frente (coxa no assento, canela até o chão, pés descalços)
    for quadril, joelho, tornozelo, cores in (((1.6, -0.8), (15.6, -0.6), (18.6, 16.4), pele_tras),
                                              ((0, 0), (14.6, 0.6), (16.0, 17.2), pele)):
        a, b, c = q(*quadril), q(*joelho), q(*tornozelo)
        _membro(s, [(a, b, 3.6 * e, 3.0 * e), (b, c, 2.9 * e, 2.1 * e)], cores, o, luz)
        ve._pe(s, q, e, o, {"pele": PELE_EST if cores is pele else lerp_cor(PELE_EST, (60, 40, 50), 0.25)}, tornozelo, 0, False, None)
    # calção
    _volume(s, calcao, [q(x, y) for x, y in [(-6, -4.6), (2, -5.2), (9.4, -4.2), (10.8, 3.4), (5, 4.6), (-4.6, 4.2),
                                              (-6.6, 0.8)]], o, luz)
    ve._faixa(s, CONTORNO, q(0, 0), q(14.6, 0.6), 4.4 * e + o, 4.0 * e + o, 0.3, 0.62, ponta=False)
    ve._faixa(s, calcao[0], q(0, 0), q(14.6, 0.6), 4.4 * e, 4.0 * e, 0.3, 0.62, ponta=False)
    pygame.draw.line(s, calcao[1], q(9.2, 3.6), q(9.4, -3.6), max(1, round(0.9 * e)))
    # camisa: as costas curvadas, o peito para a frente
    tronco = [(-5.2, -3.4), (-6.6, -9.2), (-5.8, -14.6), (-2.6, -19.2), (2.6, -21.6), (8.6, -21.2), (12.2, -18.2),
              (13.0, -12.6), (11.6, -6.8), (10.0, -3.0), (3.0, -2.2)]
    _volume(s, camisa, [up(x, y) for x, y in tronco], o, luz, 0.86, 2.6)
    for a, b in (((-3.8, -12), (1.6, -16.6)), ((-3.4, -7.4), (3.2, -11)), ((6.6, -4.6), (10.6, -7.2))):  # amassados
        pygame.draw.line(s, camisa[1], up(*a), up(*b), max(1, round(0.9 * e)))
    pygame.draw.lines(s, camisa[1], False, [up(5.8, -21.2), up(8.4, -18.8), up(11.4, -19.8)], max(1, round(1.1 * e)))  # gola
    # pescoço
    p0, p1 = pontos_estudante(queda)["pescoco"]
    capsula(s, CONTORNO, q(*p0), q(*p1), 2.7 * e + o, 2.7 * e + o)
    capsula(s, pele[1], q(*p0), q(*p1), 2.7 * e, 2.7 * e)
    capsula(s, pele[0], q(p0[0] + 0.7, p0[1]), q(p1[0] + 0.7, p1[1]), 1.8 * e, 1.8 * e)
    # braço da frente, por cima do corpo
    ombro = (6.8, _subir(-17.8, queda))
    braco(ombro, (27.6, Y_PUNHO + punho_frente), dedos_frente, pele, camisa)


def _mao(s, q, e, o, punho, dedos, cores, luz):
    """Mão sobre o teclado, de lado: palma, três dedos dobrados até as teclas e o polegar."""
    base, sombra, clara = cores
    wx, wy = punho
    pontas = []
    for j, sobe in enumerate(dedos):
        k = (wx + 4.0 + j * 0.2, wy - 1.2 + j * 0.65)
        ponta = (wx + 6.0 + j * 0.4, wy + 1.7 + j * 0.3 - sobe)
        pontas.append((q(*k), q(*ponta)))
    polegar = (q(wx + 1.8, wy + 0.6), q(wx + 3.8, wy + 1.9))
    palma = [(wx - 0.8, wy - 1.7), (wx + 2.6, wy - 2.3), (wx + 4.6, wy - 1.6), (wx + 4.9, wy + 0.6), (wx + 2.0, wy + 1.4),
             (wx - 0.8, wy + 1.2)]
    for a, b in pontas + [polegar]:
        capsula(s, CONTORNO, a, b, 0.85 * e + o, 0.72 * e + o)
    poligono(s, base, [q(x, y) for x, y in palma], o)
    for i, (a, b) in enumerate(reversed(pontas)):
        capsula(s, sombra if i < 2 else base, a, b, 0.85 * e, 0.72 * e)
    capsula(s, base, *polegar, 0.8 * e, 0.7 * e)
    pygame.draw.polygon(s, clara, [q(wx + 0.6, wy - 1.5), q(wx + 3.6, wy - 1.9), q(wx + 4.0, wy - 1.2), q(wx + 1.0, wy - 0.8)])
    for a, b in pontas:  # unhas
        pygame.draw.circle(s, lerp_cor(base, (255, 230, 220), 0.4), (b[0] + luz[0] * e * 0.25, b[1] - e * 0.2), 0.32 * e)


PELE_EST = ve.PELE
Y_PUNHO = (MESA_Y - 4 - QUADRIL[1]) / E_EST - 2.0  # punho logo acima do teclado (unidades)


def _desenhar_cabeca(s, q, e, ap, olhos):
    """Cabeça de perfil, olhando para a direita, centro em (0, 0). olhos: 'tela', 'fechado' ou 'bola'."""
    o = 1.15 * e
    pele = tons(PELE_EST, 0.72, 0.35)
    tinta = CONTORNO
    larg = max(1, round(1.2 * e))

    def ret(x, y, w, h):
        a, b = q(x, y), q(x + w, y + h)
        return pygame.Rect(round(a[0]), round(a[1]), max(1, round(b[0] - a[0])), max(1, round(b[1] - a[1])))
    cab = ret(-10, -9.7, 20, 19.4)
    elipse(s, pele[1], cab, o)
    pygame.draw.ellipse(s, pele[0], cab.inflate(-round(e * 2.2), -round(e * 2.4)).move(round(e * 1.0), round(-e * 0.7)))
    pygame.draw.ellipse(s, pele[2], ret(2.5, -7.2, 5, 3))
    ve._cabelo(s, q, e, o, ap, 0, 0, 1, False, "frente")
    orelha = ret(-5.2, -1.0, 3.0, 4.2)
    elipse(s, pele[0], orelha, o)
    pygame.draw.ellipse(s, pele[1], orelha.inflate(-round(e * 1.8), -round(e * 2.2)).move(round(e * 0.3), 0))
    olheira = lerp_cor(PELE_EST, (120, 70, 110), 0.42)
    pos = [(0.8, 0.9), (6.6, 0.6)]
    for j, (ox, oy) in enumerate(pos):
        pygame.draw.ellipse(s, olheira, ret(ox - 2.1, oy + 1.2, 4.2, 2.2))  # olheiras
        pygame.draw.arc(s, lerp_cor(olheira, tinta, 0.35), ret(ox - 1.9, oy + 0.4, 3.8, 2.6), math.pi * 1.1, math.pi * 1.9,
                        max(1, round(0.7 * e)))
        if olhos == "fechado":
            pygame.draw.lines(s, tinta, False, [q(ox - 1.7, oy - 0.1), q(ox, oy + 0.7), q(ox + 1.7, oy - 0.1)], larg)
            continue
        branco = ret(ox - 1.55, oy - 1.9, 3.1, 3.8)
        pygame.draw.ellipse(s, tinta, branco.inflate(round(o * 0.9), round(o * 0.9)))
        pygame.draw.ellipse(s, (240, 240, 236), branco)
        olhar = (0.7, 0.4) if olhos == "tela" else (-0.75, 0.75)
        pygame.draw.circle(s, (30, 24, 26), q(ox + olhar[0], oy + olhar[1]), 1.15 * e)
        pygame.draw.circle(s, (230, 240, 255), q(ox + olhar[0] + 0.35, oy + olhar[1] - 0.35), 0.38 * e)
        # pálpebra pesada, cobrindo metade do olho
        palpebra = -0.35 if olhos == "tela" else -0.95
        pygame.draw.rect(s, pele[0], ret(ox - 2.3, oy - 2.8, 4.6, 2.45 + palpebra + 0.35))
        pygame.draw.line(s, tinta, q(ox - 1.9, oy + palpebra - 0.1), q(ox + 1.9, oy + palpebra - 0.25), larg)
    # sobrancelhas caídas: a ponta de dentro levantada
    cor_s = lerp_cor(ap.get("cabelo", ve.CABELO), (20, 14, 12), 0.3)
    sobe = 0.5 if olhos == "bola" else 0.0
    for j, (ox, oy) in enumerate(pos):
        dentro, fora = (ox + 1.9, ox - 1.9) if j == 0 else (ox - 1.9, ox + 1.9)
        pygame.draw.line(s, cor_s, q(fora, oy - 2.7), q(dentro, oy - 3.7 - sobe), max(1, round(1.2 * e)))
    nariz = q(9.6, 2.6)
    pygame.draw.circle(s, tinta, nariz, 1.55 * e + o * 0.7)
    pygame.draw.circle(s, pele[0], nariz, 1.55 * e)
    pygame.draw.circle(s, pele[0], q(8.4, 2.4), 1.6 * e)
    pygame.draw.circle(s, pele[2], q(9.9, 2.0), 0.5 * e)
    # boca: reta, caída no canto
    pygame.draw.lines(s, tinta, False, [q(3.6, 6.6), q(5.2, 6.0), q(6.8, 6.2)], larg)


# ---------------------------------------------------------------- letreiros
def _letreiro(msg, tam, largura_max, borda, prof):
    """Título com contorno preto, volume na diagonal e a frente em degradê, como os letreiros das outras telas."""
    f = ve.fonte("grafite", tam)
    frente = f.render(msg, True, (255, 255, 255))
    frente.blit(_degrade_v(*frente.get_size(), *COR_TITULO), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    lado, preto = f.render(msg, True, VOLUME_TITULO), f.render(msg, True, TINTA)
    brilho = f.render(msg, True, (255, 236, 200))
    mg = borda * 2 + prof + 2
    s = pygame.Surface((frente.get_width() + mg * 2, frente.get_height() + mg * 2), pygame.SRCALPHA)
    voltas = [(x, y) for x in range(-borda, borda + 1) for y in range(-borda, borda + 1) if x * x + y * y <= borda * borda]
    for i in range(prof + 2, -1, -1):
        for ox, oy in voltas:
            s.blit(preto, (mg + i + ox, mg + i + oy))
    for i in range(prof, 0, -1):
        s.blit(lado, (mg + i, mg + i))
    for ox, oy in voltas:
        s.blit(preto, (mg + ox, mg + oy))
    s.blit(brilho, (mg - max(1, borda // 2), mg - max(1, borda // 2)))
    s.blit(frente, (mg, mg))
    if s.get_width() > largura_max:
        s = pygame.transform.smoothscale(s, (largura_max, round(s.get_height() * largura_max / s.get_width())))
    return s


def _letra_contorno(msg, tam, cor, contorno, borda, largura_max, nome="letreiro"):
    f = ve.fonte(nome, tam)
    img = f.render(msg, True, cor)
    preto = f.render(msg, True, contorno)
    s = pygame.Surface((img.get_width() + borda * 2 + 3, img.get_height() + borda * 2 + 3), pygame.SRCALPHA)
    sombra = f.render(msg, True, (0, 0, 0))
    sombra.set_alpha(140)
    s.blit(sombra, (borda + 3, borda + 3))
    for ox in range(-borda, borda + 1):
        for oy in range(-borda, borda + 1):
            if ox * ox + oy * oy <= borda * borda + 1:
                s.blit(preto, (borda + ox, borda + oy))
    s.blit(img, (borda, borda))
    if s.get_width() > largura_max:
        s = pygame.transform.smoothscale(s, (largura_max, round(s.get_height() * largura_max / s.get_width())))
    return s


def _volta(k):
    """Entrada com um pouco de sobra (passa do ponto e volta), de 0 a 1."""
    k = limitar(k, 0.0, 1.0)
    c = 1.7
    return 1 + (c + 1) * (k - 1) ** 3 + c * (k - 1) ** 2


# ---------------------------------------------------------------- a cena
class CenaDerrota:
    """O quarto da derrota: prepara o cenário para o tamanho da janela e desenha um quadro a cada chamada."""

    def __init__(self, visual_jogador):
        self.ap = ve.aparencia_jogador(visual_jogador)
        self.tam = None
        self.textos = {}
        self.corpos = {}
        self.cabecas = {}
        self.digitado = 0.0  # letras digitadas no simulado
        self.t_ant = None
        self.palavras = _palavras(1)
        self.pagina = 1

    # -------------------------------------------------- preparo (uma vez por tamanho de janela)
    def preparar(self, w, h):
        if self.tam == (w, h):
            return
        self.tam = (w, h)
        self.textos.clear()
        self.corpos.clear()
        self.cabecas.clear()
        m = self.m = Mapa.da_tela(w, h)
        mm = m.vezes(SUPER)
        rnd = random.Random(2024)
        grande = pygame.Surface((w * SUPER, h * SUPER))
        _parede(grande, mm, rnd)
        _piso(grande, mm, rnd)
        # sombra que a mesa e a cama fazem na parede, logo abaixo delas
        oclusao = pygame.Surface(grande.get_size(), pygame.SRCALPHA)
        oclusao.fill((12, 10, 26, 0))
        pygame.draw.rect(oclusao, (12, 10, 26, 150), mm.ret(MESA_X[0], MESA_Y + 6, MESA_X[1] - MESA_X[0], CHAO - MESA_Y))
        pygame.draw.rect(oclusao, (12, 10, 26, 120), mm.ret(-150, 420, 270, CHAO - 420))
        grande.blit(ve.desfocar(oclusao, 0.08), (0, 0))
        # o que está pendurado na parede, com sombra
        parede = pygame.Surface(grande.get_size(), pygame.SRCALPHA)
        parede.fill((*CONTORNO, 0))
        _janela(parede, mm)
        _relogio(parede, mm)
        _calendario(parede, mm)
        _camisa10(parede, mm)
        _poster(parede, mm)
        _prateleira(parede, mm)
        _postit(parede, mm, 384, 248, (160, 230, 150), ["π≈3,14"], 6)
        _postit(parede, mm, 640, 286, (250, 230, 110), ["H₂O"], -10)
        _tomada(parede, mm)
        _sombra_de(grande, parede, (round(mm.v(3)), round(mm.v(5))), 120)
        grande.blit(parede, (0, 0))
        # chão: tapete e sombras de contato
        _tapete(grande, mm)
        for cx, cy, rx, ry, a in ((-20, PISO + 2, 150, 9, 170), (110, PISO, 14, 4, 200), (305, PISO + 1, 50, 6, 170),
                                  (348, PISO + 1, 16, 4, 160), (360, PISO + 1, 14, 4, 190), (575, PISO - 4, 230, 10, 150),
                                  (752, PISO + 1, 58, 6, 200), (126, BOLA[1] + 21, 30, 6, 190), (870, 567, 38, 6, 180)):
            _mancha(grande, mm, cx, cy, rx, ry, a)
        _cama(grande, mm, rnd)
        _cadeira(grande, mm)
        _mesa(grande, mm)
        # o que está em cima da mesa, com sombra de contato no tampo
        for cx, w2 in ((415, 50), (546, 34), (640, 14), (684, 28), (760, 44)):
            _mancha(grande, mm, cx, MESA_Y - 2, w2, 3.5, 170)
        _teclado_mouse(grande, mm)
        _monitor(grande, mm)
        _caneca_canetas(grande, mm, rnd)
        _caderno(grande, mm)
        topo_livros = _livros(grande, mm)
        _luminaria(grande, mm, topo_livros)
        _teia(grande, mm)
        _bola_murcha(grande, mm)
        _lixeira(grande, mm, rnd)

        fundo = pygame.transform.smoothscale(grande, (w, h))
        del grande, parede, oclusao
        fundo.blit(ve.manchas(w, h, 77, max(2, round(m.v(22))), 222, 255), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        # luz
        self.luz = _mapa_luz(m, w, h)
        self.luz_ator = _mapa_luz(m, w, h, ator=True)
        fundo.blit(self.luz, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        # o que brilha sozinho: o céu nos vidros e a tela do computador
        self.ceu, self.r_ceu = _ceu(m, w, h)
        self.vidros = [m.ret(*v).inflate(-2, -2) for v in vidros()]
        for v in self.vidros:
            fundo.blit(self.ceu, v, area=v.move(-self.r_ceu.x, -self.r_ceu.y))
        self.pc, self.r_pc = _tela_pc(m)
        # brilhos somados por cima
        self._brilhos(fundo, m)
        self._vinheta(fundo, m)
        ve._grao(fundo, 13, 236)
        self.fundo = fundo.convert() if pygame.display.get_surface() else fundo

        # o que mexe
        self.cortinas = []
        for lado in (-1, 1):
            quadros = []
            for i in range(24):
                img, caixa = _cortina(mm, i / 24 * 2 * math.pi + (0 if lado < 0 else 1.7), lado)
                img = pygame.transform.smoothscale(img, (round(img.get_width() / SUPER), round(img.get_height() / SUPER)))
                pos = (round(caixa.x / SUPER), round(caixa.y / SUPER))
                _iluminar(img, pos, self.luz)
                quadros.append((img, pos))
            self.cortinas.append(quadros)
        self.estrelas = _estrelas()
        self.ponto_estrela = ve.ponto_suave((236, 240, 255), m.v(1.6))
        self.cisco_lua = ve.ponto_suave((190, 206, 255), m.v(1.2))
        self.cisco_quente = ve.ponto_suave((255, 210, 150), m.v(1.1))
        self.vapor = [ve.mancha_suave(m.v(2.6 + i * 1.2), m.v(2.6 + i * 1.2), (222, 222, 232), 190, 1.1) for i in range(6)]
        rc = random.Random(3)
        self.ciscos = [(rc.uniform(0, 1), rc.uniform(0, 1), rc.uniform(0, 6.28), rc.uniform(0.5, 1.2)) for _ in range(22)]
        self.ciscos_lampada = [(rc.uniform(-1, 1), rc.uniform(0, 1), rc.uniform(0, 6.28), rc.uniform(0.6, 1.3)) for _ in range(10)]
        self.cor_ponteiro = tuple(int(c * l / 255) for c, l in zip((210, 50, 50), _luz(*RELOGIO)))
        self.escuro_pc = tuple(int(c) for c in (64, 78, 122))
        # o estudante: os quadros mais usados já prontos
        for queda in (-0.4, -0.2, 0.0, 0.2):
            for i in range(4):
                self._corpo(queda, i)
        for olhos in ("tela", "fechado"):
            self._cabeca(olhos, 0)

    def _brilhos(self, fundo, m):
        """Brilhos somados à cena: o monitor, a luminária e a lua (no ar e no chão)."""
        w, h = fundo.get_size()

        def somar(img, centro):
            fundo.blit(img, img.get_rect(center=m.p(*centro)), special_flags=pygame.BLEND_RGB_ADD)
        somar(ve.brilho_radial(m.v(170), m.v(130), (34, 50, 82), 1.6), TELA_PC.center)
        somar(ve.brilho_radial(m.v(110), m.v(12), (34, 46, 70), 1.4), (546, MESA_Y - 2))
        # luminária: o cone de luz e a poça no tampo
        cone = pygame.Surface((w, h))
        ax, ay = EIXO_LAMPADA
        nx, ny = -ay, ax
        bx, by = LAMPADA
        alcance = (MESA_Y - by) / ay
        pts = [(bx + nx * 15, by + ny * 15), (bx - nx * 15, by - ny * 15),
               (bx + ax * alcance - nx * 46, MESA_Y), (bx + ax * alcance + nx * 46, MESA_Y)]
        pygame.draw.polygon(cone, (26, 17, 6), m.pts(pts))
        fundo.blit(ve.desfocar(cone, 0.06), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        somar(ve.brilho_radial(m.v(80), m.v(16), (120, 80, 32), 1.3), (bx + ax * alcance, MESA_Y - 4))
        somar(ve.brilho_radial(m.v(34), m.v(34), (150, 110, 50), 1.8), LAMPADA)
        # lâmpada (por dentro da cúpula)
        boca = [(bx + nx * 13 * math.cos(a) + ax * 3 * math.sin(a), by + ny * 13 * math.cos(a) + ay * 3 * math.sin(a))
                for a in (i * 2 * math.pi / 16 for i in range(16))]
        pygame.draw.polygon(fundo, (255, 236, 190), m.pts(boca))
        # luar: o facho no ar e o desenho da janela no chão
        j = JANELA
        facho = pygame.Surface((w, h))
        chao = [(-24, 500), (126, 500), (244, 598), (54, 598)]
        pygame.draw.polygon(facho, (10, 13, 24), m.pts([(j.x + 6, j.y + 6), (j.right - 6, j.y + 6), chao[2], chao[3]]))
        fundo.blit(ve.desfocar(facho, 0.05), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        mancha = pygame.Surface((w, h))
        pygame.draw.polygon(mancha, (46, 56, 88), m.pts(chao))
        meio_cima, meio_baixo = ((chao[0][0] + chao[1][0]) / 2, chao[0][1]), ((chao[2][0] + chao[3][0]) / 2, chao[2][1])
        pygame.draw.line(mancha, (0, 0, 0), m.p(*meio_cima), m.p(*meio_baixo), round(m.v(6)))
        e0 = (lerp(chao[0][0], chao[3][0], 0.45), lerp(chao[0][1], chao[3][1], 0.45))
        e1 = (lerp(chao[1][0], chao[2][0], 0.45), lerp(chao[1][1], chao[2][1], 0.45))
        pygame.draw.line(mancha, (0, 0, 0), m.p(*e0), m.p(*e1), round(m.v(6)))
        fundo.blit(ve.desfocar(mancha, 0.25), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        somar(ve.brilho_radial(m.v(120), m.v(110), (22, 26, 46), 1.6), j.center)

    def _vinheta(self, fundo, m):
        """Escurece as pontas e, de leve, o alto (onde ficam os títulos) e o pé da tela (o rodapé)."""
        w, h = fundo.get_size()

        def f(u, v):
            x = abs(u - 0.5) * 2
            lados = max(0.0, x - 0.55) / 0.45
            e = 1 - 0.5 * lados ** 1.4
            e -= 0.4 * (max(0.0, 0.25 - v) / 0.25) ** 1.3
            e -= 0.35 * (max(0.0, v - 0.86) / 0.14) ** 1.5
            c = int(limitar(255 * e, 0, 255))
            return (c, c, c)
        fundo.blit(ve.mapa_cor(w, h, f, (64, 36)), (0, 0), special_flags=pygame.BLEND_RGB_MULT)

    # -------------------------------------------------- quadros do estudante
    def _corpo(self, queda, i, parado=False):
        chave = (round(queda, 2), i, parado)
        if chave not in self.corpos:
            m = self.m
            e = m.v(E_EST) * SUPER
            x0, y0, x1, y1 = CANVAS_CORPO
            s = pygame.Surface((round((x1 - x0) * e), round((y1 - y0) * e)), pygame.SRCALPHA)
            s.fill((*CONTORNO, 0))

            def q(x, y):
                return (-x0 * e + x * e, -y0 * e + y * e)
            _desenhar_corpo(s, q, e, self.ap, queda, PARADO if parado else DIGITA[i])
            img = pygame.transform.smoothscale(s, (round(s.get_width() / SUPER), round(s.get_height() / SUPER)))
            ox, oy = m.p(QUADRIL[0] + x0 * E_EST, QUADRIL[1] + y0 * E_EST)
            pos = (round(ox), round(oy))
            _iluminar(img, pos, self.luz_ator)
            _contraluz(img, (70, 96, 150), max(2, round(m.v(2.2))), round(m.p(0, MESA_Y)[1] - pos[1]))
            self.corpos[chave] = (img, pos)
        return self.corpos[chave]

    def _cabeca(self, olhos, giro):
        chave = (olhos, giro)
        if chave not in self.cabecas:
            m = self.m
            e = m.v(E_EST) * SUPER
            meio = 17 * e
            s = pygame.Surface((round(meio * 2), round(meio * 2)), pygame.SRCALPHA)
            s.fill((*CONTORNO, 0))

            def q(x, y):
                return (meio + x * e, meio + y * e)
            _desenhar_cabeca(s, q, e, self.ap, olhos)
            if giro:
                s = pygame.transform.rotozoom(s, giro, 1)
            img = pygame.transform.smoothscale(s, (round(s.get_width() / SUPER), round(s.get_height() / SUPER)))
            self.cabecas[chave] = img
        return self.cabecas[chave]

    def _cabeca_acesa(self, olhos, giro, centro):
        """A cabeça já iluminada no lugar onde vai ser colada (a luz muda pouco quando ela sobe e desce)."""
        chave = (olhos, giro, "luz")
        if chave not in self.cabecas:
            img = self._cabeca(olhos, giro).copy()
            pos = (round(centro[0] - img.get_width() / 2), round(centro[1] - img.get_height() / 2))
            _iluminar(img, pos, self.luz_ator)
            _contraluz(img, (90, 120, 180), max(2, round(self.m.v(2.4))))
            self.cabecas[chave] = img
        return self.cabecas[chave]

    # -------------------------------------------------- textos
    def _titulos(self, motivo):
        if motivo not in self.textos:
            k = self.m.k
            titulo, sub = motivo or TITULO_PADRAO
            tam = 50 if motivo else 54
            img = _letreiro(titulo, round(tam * k), round(860 * k), max(2, round(3.2 * k)), max(3, round(5.5 * k)))
            img_sub = _letra_contorno(sub, round((26 if motivo else 30) * k), CREME, TINTA, max(2, round(2.4 * k)), round(820 * k))
            self.textos[motivo] = (img, img_sub)
        return self.textos[motivo]

    def _rodape(self):
        if "rodape" not in self.textos:
            k = self.m.k
            self.textos["rodape"] = _letra_contorno(RODAPE_TEXTO, round(23 * k), (236, 236, 236), TINTA, max(2, round(2 * k)),
                                                    round(800 * k))
        return self.textos["rodape"]

    # -------------------------------------------------- rotina do estudante
    @staticmethod
    def rotina(t):
        """O que o estudante está fazendo no instante t: queda dos ombros, se digita, olhos e giro da cabeça."""
        c = t % CICLO
        respira = -0.32 * math.sin(t * 2 * math.pi / 3.8)
        queda = respira
        olhando = T_OLHA[0] <= c < T_OLHA[1]
        giro = 0.0
        if olhando:  # vira a cabeça para baixo e para trás, devagar, e volta
            k = min(suave((c - T_OLHA[0]) / 0.45), suave((T_OLHA[1] - c) / 0.45))
            giro = -12 * k
        if T_SUSPIRO[0] <= c < T_SUSPIRO[1]:  # enche o peito e deixa os ombros caírem
            k = c - T_SUSPIRO[0]
            if k < 0.7:
                queda += -0.9 * suave(k / 0.7)
            elif k < 1.2:
                queda += lerp(-0.9, 1.5, suave((k - 0.7) / 0.5))
            else:
                queda += 1.5 * (1 - suave((k - 1.2) / 1.4))
        pausa = olhando or (T_SUSPIRO[0] - 0.2 <= c < T_SUSPIRO[0] + 1.8)
        rajada = math.sin(t * 1.7) + math.sin(t * 0.63 + 1) > -0.9  # digita em rajadas, com pausas curtas
        digita = not pausa and rajada
        # piscadas em intervalos irregulares
        n = int(t / 3.3)
        fase = t - n * 3.3
        pisca = fase < 0.13 and (n * 7) % 5 != 3
        olhos = "fechado" if pisca else ("bola" if olhando and giro < -3 else "tela")
        return queda, digita, olhos, round(giro)

    # -------------------------------------------------- um quadro
    def desenhar(self, tela, t, tempo, mostrar_rodape=True, motivo=None):
        """t: relógio do jogo; tempo: segundos desde que a derrota começou (para a entrada dos letreiros)."""
        w, h = tela.get_size()
        self.preparar(w, h)
        m = self.m
        dt = 0.0 if self.t_ant is None else limitar(t - self.t_ant, 0.0, 0.1)
        self.t_ant = t
        tela.blit(self.fundo, (0, 0))
        queda, digita, olhos, giro = self.rotina(t)

        # estrelas e cortinas
        for x, y, fase, vel, grande in self.estrelas:
            brilho = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * vel + fase)) ** 2
            img = self.ponto_estrela
            img.set_alpha(round(255 * brilho))
            tela.blit(img, img.get_rect(center=m.p(x, y)))
            if grande and brilho > 0.8:
                p = m.p(x, y)
                cor = (round(150 * brilho), round(160 * brilho), round(200 * brilho))
                pygame.draw.line(tela, cor, (p[0] - m.v(3), p[1]), (p[0] + m.v(3), p[1]))
                pygame.draw.line(tela, cor, (p[0], p[1] - m.v(3)), (p[0], p[1] + m.v(3)))
        for lado, quadros in enumerate(self.cortinas):
            img, pos = quadros[int((t / 5.0 + lado * 0.37) * len(quadros)) % len(quadros)]
            tela.blit(img, pos)

        # tela do computador: a redação sendo digitada
        if digita:
            self.digitado += dt * 14
        self._desenhar_pc(tela, t)

        # relógio: ponteiro dos segundos, com o tique
        seg = math.floor(t)
        a = (seg + suave(min(1.0, (t - seg) / 0.12))) * math.pi / 30
        cx, cy = RELOGIO
        ponta = m.p(cx + math.sin(a) * (R_RELOGIO - 7), cy - math.cos(a) * (R_RELOGIO - 7))
        cauda = m.p(cx - math.sin(a) * 4, cy + math.cos(a) * 4)
        pygame.draw.line(tela, self.cor_ponteiro, cauda, ponta, max(1, round(m.v(1.1))))
        pygame.draw.circle(tela, (34, 30, 34), m.p(cx, cy), m.v(1.8))

        # o estudante
        q = queda if abs(queda) > 0.05 else 0.0
        queda_q = round(q / 0.2) * 0.2
        i = int(t * 9) % 4 if digita else 0
        img, pos = self._corpo(queda_q, i, parado=not digita)
        tela.blit(img, pos)
        cab = pontos_estudante(queda_q)["cabeca"]
        centro = m.p(QUADRIL[0] + cab[0] * E_EST, QUADRIL[1] + cab[1] * E_EST)
        cabeca = self._cabeca_acesa(olhos, giro, centro)
        tela.blit(cabeca, cabeca.get_rect(center=(round(centro[0]), round(centro[1]))))

        # vapor do café e poeira na luz
        cx, cy = CANECA
        for fio in range(3):
            for k in range(6):
                f = ((t * 0.35 + k / 6 + fio * 0.21) % 1.0)
                y = cy - 4 - f * 62
                x = cx - 4 + fio * 4 + math.sin(f * 7 + t * 1.3 + fio * 2) * (2 + f * 5)
                img = self.vapor[min(5, int(f * 6))]
                img.set_alpha(round(150 * math.sin(f * math.pi) ** 1.2))
                tela.blit(img, img.get_rect(center=m.p(x, y)))
        j = JANELA
        for u, v, fase, vel in self.ciscos:
            v2 = (v + t * 0.012 * vel) % 1.0
            topo = (lerp(j.x + 10, j.right - 10, u), j.y + 10)
            chao = (lerp(54, 244, u), 598)
            x = lerp(topo[0], chao[0], v2) + math.sin(t * 0.4 * vel + fase) * 6
            y = lerp(topo[1], chao[1], v2)
            img = self.cisco_lua
            img.set_alpha(round(170 * math.sin(v2 * math.pi) * (0.5 + 0.5 * math.sin(t * vel + fase))))
            tela.blit(img, img.get_rect(center=m.p(x, y)))
        ax, ay = EIXO_LAMPADA
        for u, v, fase, vel in self.ciscos_lampada:
            v2 = (v + t * 0.03 * vel) % 1.0
            d = 10 + v2 * 90
            x = LAMPADA[0] + ax * d + (-ay) * u * (10 + d * 0.35) + math.sin(t * 0.5 + fase) * 3
            y = LAMPADA[1] + ay * d + ax * u * (10 + d * 0.35)
            img = self.cisco_quente
            img.set_alpha(round(190 * math.sin(v2 * math.pi) * (0.5 + 0.5 * math.sin(t * vel * 1.4 + fase))))
            tela.blit(img, img.get_rect(center=m.p(x, y)))

        self._desenhar_textos(tela, tempo, mostrar_rodape, motivo)

    def _desenhar_pc(self, tela, t):
        m = self.m
        tela.blit(self.pc, self.r_pc)
        x0, y0 = TELA_PC.x + 7, TELA_PC.y + 35
        restante = self.digitado
        cursor = None
        for li, linha in enumerate(self.palavras):
            y = y0 + li * 9
            for x, wp in linha:
                if restante <= 0:
                    break
                larg = min(wp, restante * 2.2)
                pygame.draw.rect(tela, self.escuro_pc, m.ret(x0 + x, y, larg, 3.2))
                restante -= wp / 2.2 + 1.4
                cursor = (x0 + x + larg + 1, y)
            if restante <= 0:
                break
        if restante > 0:  # a página encheu: apaga e começa um rascunho novo
            self.digitado = 0.0
            self.pagina += 1
            self.palavras = _palavras(self.pagina)
        if cursor is None:
            cursor = (x0, y0)
        if int(t * 2.4) % 2:
            pygame.draw.rect(tela, (30, 40, 80), m.ret(cursor[0], cursor[1] - 1.6, 1.2, 6.4))

    def _desenhar_textos(self, tela, tempo, mostrar_rodape, motivo):
        m = self.m
        titulo, sub = self._titulos(motivo)
        k = _volta(tempo / 0.55)
        alfa = limitar(tempo / 0.22, 0.0, 1.0)
        if k < 0.999 or alfa < 1:
            escala = lerp(1.18, 1.0, limitar(k, 0, 1.2))
            img = pygame.transform.smoothscale(titulo, (round(titulo.get_width() * escala), round(titulo.get_height() * escala)))
            img.set_alpha(round(255 * alfa))
            y = lerp(30, 64, k)
        else:
            img, y = titulo, 64
            img.set_alpha(255)
        tela.blit(img, img.get_rect(center=m.p(LARGURA_MEIO, y)))
        ks = suave((tempo - 0.3) / 0.4)
        if ks > 0:
            sub.set_alpha(round(255 * ks))
            tela.blit(sub, sub.get_rect(center=m.p(LARGURA_MEIO, 122 + (1 - ks) * 10)))
        if mostrar_rodape:
            rod = self._rodape()
            kr = suave((tempo - 1.0) / 0.3)
            rod.set_alpha(round(255 * kr))
            tela.blit(rod, rod.get_rect(center=m.p(LARGURA_MEIO, 574)))

