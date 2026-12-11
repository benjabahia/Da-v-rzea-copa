"""Arte das etapas 1 a 3 (campo de barro, time de bairro e clube profissional).

Cenários, jogadores, itens e efeitos, desenhados por código direto na resolução da janela. Tudo usa as
coordenadas lógicas do jogo (o campo de 800x600, com bordas de 133 px de cada lado para completar 16:9), que
são multiplicadas pela escala da janela só na hora de desenhar. O que não se move é desenhado uma vez, com
supersampling (o dobro do tamanho, reduzido depois), e guardado; a cada quadro só se cola o que já está pronto.

Este módulo só depende do pygame e não sorteia nada com o random global do jogo: cada desenho tem o seu
próprio sorteio, para não mudar as posições que o jogo sorteia.
"""
import math
import os
import random

import pygame

# os mesmos números do jogo (da_varzea_a_copa.py)
LARGURA, ALTURA = 800, 600
TOPO_HUD = 50
LARGURA_LARGA = round(ALTURA * 16 / 9)  # 1067
MARGEM = (LARGURA_LARGA - LARGURA) // 2  # 133: bordas de cada lado do campo
MEIO_Y = (TOPO_HUD + ALTURA) // 2  # 325: altura do meio do campo
CAMPO = pygame.Rect(20, TOPO_HUD + 15, LARGURA - 40, ALTURA - TOPO_HUD - 30)  # linhas do campo

SUPER = 2  # cenários e personagens são desenhados com o dobro do tamanho e reduzidos
CONTORNO = (34, 22, 20)  # o mesmo contorno da capa
LUZ = (-0.85, -0.53)  # luz de cima, à esquerda, como na capa
BRANCO = (245, 245, 245)
PRETO = (15, 15, 15)
PELE = (224, 172, 105)
CABELO = (40, 25, 15)
VERMELHO = (220, 30, 30)
AMARELO = (255, 215, 0)
VERDE = (0, 150, 60)
AZUL = (30, 70, 200)
PASTA_FONTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fontes")


# ---------------------------------------------------------------- utilidades
def lerp(a, b, k):
    return a + (b - a) * k


def lerp_cor(c1, c2, k):
    return tuple(int(round(lerp(a, b, k))) for a, b in zip(c1, c2))


def limitar(v, lo, hi):
    return max(lo, min(hi, v))


def suave(k):
    k = limitar(k, 0.0, 1.0)
    return k * k * (3 - 2 * k)


def tons(cor, sombra=0.66, luz=0.4):
    """Base, sombra (mais escura e um pouco azulada) e luz de uma cor."""
    escura = (int(cor[0] * sombra), int(cor[1] * sombra), min(255, int(cor[2] * sombra * 1.08 + 6)))
    return tuple(cor), escura, lerp_cor(cor, (255, 250, 235), luz)


_fontes = {}


def fonte(nome, tam):
    """nome: 'grafite' (Archivo Black), 'letreiro' (Anton) ou None (fonte padrão)."""
    chave = (nome, tam)
    if chave not in _fontes:
        arquivo = {"grafite": "ArchivoBlack-Regular.ttf", "letreiro": "Anton-Regular.ttf"}.get(nome)
        try:
            _fontes[chave] = pygame.font.Font(os.path.join(PASTA_FONTES, arquivo) if arquivo else None, tam)
        except (FileNotFoundError, OSError, TypeError):
            _fontes[chave] = pygame.font.Font(None, round(tam * 1.35))
    return _fontes[chave]


class Mapa:
    """Converte as coordenadas lógicas do campo em pixels de uma superfície.

    x vai de -133 (ponta esquerda da janela 16:9) a 933 (ponta direita); o campo do jogo é x de 0 a 800."""

    def __init__(self, k, ox, oy=0.0):
        self.k, self.ox, self.oy = k, ox, oy

    @classmethod
    def da_tela(cls, w, h):
        k = h / ALTURA
        return cls(k, (w - LARGURA * k) / 2)

    def vezes(self, f):
        return Mapa(self.k * f, self.ox * f, self.oy * f)

    def p(self, x, y):
        return (self.ox + x * self.k, self.oy + y * self.k)

    def pts(self, pontos):
        return [self.p(x, y) for x, y in pontos]

    def v(self, d):
        return d * self.k

    def ret(self, x, y, w, h):
        x0, y0 = self.p(x, y)
        return pygame.Rect(round(x0), round(y0), max(1, round(w * self.k)), max(1, round(h * self.k)))


def reduzir(s, tam):
    return pygame.transform.smoothscale(s, (max(1, round(tam[0])), max(1, round(tam[1]))))


def desfocar(s, k=0.5):
    """Desfoque barato: reduz e amplia de volta."""
    w, h = s.get_size()
    menor = pygame.transform.smoothscale(s, (max(1, round(w * k)), max(1, round(h * k))))
    return pygame.transform.smoothscale(menor, (w, h))


_brilhos = {}


def brilho_radial(rx, ry, cor, expoente=2.0):
    """Mancha de luz para somar à tela (BLEND_RGB_ADD): forte no centro, sumindo até a borda."""
    chave = (round(rx), round(ry), tuple(cor), expoente)
    if chave not in _brilhos:
        n = 32
        dados = bytearray()
        for y in range(n):
            for x in range(n):
                v = max(0.0, 1 - math.hypot((x + 0.5) / n * 2 - 1, (y + 0.5) / n * 2 - 1)) ** expoente
                dados += bytes((int(cor[0] * v), int(cor[1] * v), int(cor[2] * v)))
        img = pygame.image.frombytes(bytes(dados), (n, n), "RGB")
        _brilhos[chave] = pygame.transform.smoothscale(img, (max(1, round(rx * 2)), max(1, round(ry * 2))))
    return _brilhos[chave]


def mancha_suave(rx, ry, cor, alfa, expoente=1.6):
    """Elipse com borda suave e transparência (para sombras e manchas)."""
    n = 32
    dados = bytearray()
    for y in range(n):
        for x in range(n):
            v = max(0.0, 1 - math.hypot((x + 0.5) / n * 2 - 1, (y + 0.5) / n * 2 - 1))
            v = min(1.0, v * 1.8) ** expoente
            dados += bytes((cor[0], cor[1], cor[2], int(alfa * v)))
    img = pygame.image.frombytes(bytes(dados), (n, n), "RGBA")
    return pygame.transform.smoothscale(img, (max(2, round(rx * 2)), max(2, round(ry * 2))))


def _bytes_ruido(n, seed, lo, hi):
    tabela = bytes(lo + (i * (hi - lo) + 127) // 255 for i in range(256))
    return random.Random(seed).randbytes(n).translate(tabela)


def ruido_cinza(w, h, seed, lo, hi):
    """Ruído cinza de lo a hi (para multiplicar ou somar à tela)."""
    b = _bytes_ruido(w * h, seed, lo, hi)
    rgb = bytearray(w * h * 3)
    rgb[0::3] = b
    rgb[1::3] = b
    rgb[2::3] = b
    return pygame.image.frombytes(bytes(rgb), (w, h), "RGB")


def manchas(w, h, seed, celula, lo, hi):
    """Ruído de baixa frequência: manchas largas e suaves, de lo a hi."""
    pw, ph = max(2, w // celula + 2), max(2, h // celula + 2)
    s = ruido_cinza(pw, ph, seed, lo, hi)
    while pw * 4 < w:
        pw, ph = pw * 4, ph * 4
        s = pygame.transform.smoothscale(s, (pw, ph))
    return pygame.transform.smoothscale(s, (w, h))


def camada_alfa(w, h, cor, mascara):
    """Cor sólida com a transparência tirada do cinza de uma superfície (mascara, do mesmo tamanho)."""
    cinza = pygame.image.tobytes(mascara, "RGB")[0::3]
    rgba = bytearray(w * h * 4)
    rgba[0::4] = bytes((cor[0],)) * (w * h)
    rgba[1::4] = bytes((cor[1],)) * (w * h)
    rgba[2::4] = bytes((cor[2],)) * (w * h)
    rgba[3::4] = cinza
    return pygame.image.frombytes(bytes(rgba), (w, h), "RGBA")


def mapa_cor(w, h, funcao, res=(64, 36)):
    """Gradiente 2D suave: funcao(u, v) dá a cor em cada ponto (u e v de 0 a 1)."""
    rw, rh = res
    dados = bytearray()
    for j in range(rh):
        for i in range(rw):
            dados += bytes(funcao(i / (rw - 1), j / (rh - 1)))
    s = pygame.image.frombytes(bytes(dados), (rw, rh), "RGB")
    return pygame.transform.smoothscale(s, (w, h))


# ---------------------------------------------------------------- formas com contorno
def poligono(s, cor, pts, o=0.0, cor_contorno=CONTORNO):
    if o > 0:
        pygame.draw.polygon(s, cor_contorno, pts)
        for p, q in zip(pts, pts[1:] + pts[:1]):
            pygame.draw.line(s, cor_contorno, p, q, max(1, round(o * 2)))
            pygame.draw.circle(s, cor_contorno, p, o)
    pygame.draw.polygon(s, cor, pts)


def elipse(s, cor, rect, o=0.0, cor_contorno=CONTORNO):
    r = pygame.Rect(rect)
    if o > 0:
        pygame.draw.ellipse(s, cor_contorno, r.inflate(round(o * 2), round(o * 2)))
    pygame.draw.ellipse(s, cor, r)


def capsula(s, cor, a, b, ra, rb):
    """Segmento com pontas redondas, de raio ra em a até rb em b."""
    (ax, ay), (bx, by) = a, b
    d = math.hypot(bx - ax, by - ay) or 1
    nx, ny = -(by - ay) / d, (bx - ax) / d
    pygame.draw.polygon(s, cor, [(ax + nx * ra, ay + ny * ra), (bx + nx * rb, by + ny * rb),
                                 (bx - nx * rb, by - ny * rb), (ax - nx * ra, ay - ny * ra)])
    pygame.draw.circle(s, cor, a, ra)
    pygame.draw.circle(s, cor, b, rb)


def linha_grossa(s, cor, pts, larg):
    """Linha com várias partes e juntas redondas."""
    for p, q in zip(pts, pts[1:]):
        capsula(s, cor, p, q, larg / 2, larg / 2)


def arco_pts(cx, cy, rx, ry, a0, a1, n):
    return [(cx + math.cos(a0 + (a1 - a0) * i / n) * rx, cy + math.sin(a0 + (a1 - a0) * i / n) * ry)
            for i in range(n + 1)]


# ---------------------------------------------------------------- peças do cenário
class Sombras:
    """Camada de sombras projetadas: tudo com a mesma cor e transparência, sem escurecer onde se sobrepõem."""

    CHAVE = (255, 0, 255)

    def __init__(self, tam, cor=(40, 22, 30), alfa=95):
        self.s = pygame.Surface(tam)
        self.s.fill(self.CHAVE)
        self.s.set_colorkey(self.CHAVE)
        self.cor, self.alfa = cor, alfa

    def poligono(self, pts):
        pygame.draw.polygon(self.s, self.cor, pts)

    def elipse(self, rect):
        pygame.draw.ellipse(self.s, self.cor, rect)

    def aplicar(self, s):
        self.s.set_alpha(self.alfa)
        s.blit(self.s, (0, 0))


def sombra_caixa(sombras, m, x, base, w, h, proj):
    """Sombra no chão de um bloco de largura w e altura h, com a luz vindo da esquerda (proj: deslocamento do topo)."""
    dx, dy = proj[0] * h, proj[1] * h
    sombras.poligono(m.pts([(x, base), (x + w, base), (x + w + dx, base + dy), (x + w + dx, base + dy - 6),
                            (x + dx, base + dy - 6)]))


def casa(s, m, sombras, x, base, w, h, parede, telhado, tijolo=False, seed=0, proj=(0.55, 0.12), janela=True,
         caixa_dagua=False, porta_cor=(70, 90, 120)):
    """Casa simples vista de frente, com o telhado visto de cima. x, base: canto de baixo, à esquerda."""
    o = m.v(1.1)
    rnd = random.Random(seed)
    alto_telhado = h * 0.62
    sombra_caixa(sombras, m, x, base, w, h + alto_telhado * 0.5, proj)
    p_base, p_sombra, p_luz = tons(parede)
    fachada = m.pts([(x, base - h), (x + w, base - h), (x + w, base), (x, base)])
    poligono(s, p_base, fachada, o)
    pygame.draw.polygon(s, p_sombra, m.pts([(x + w - 7, base - h), (x + w, base - h), (x + w, base), (x + w - 7, base)]))
    if tijolo:  # tijolo baiano sem reboco: fiadas com juntas
        for i, yy in enumerate(range(int(base - h) + 4, int(base), 5)):
            pygame.draw.line(s, p_sombra, m.p(x + 1, yy), m.p(x + w - 1, yy), max(1, round(m.v(0.7))))
            for xx in range(int(x) + (i % 2) * 6 + 3, int(x + w) - 2, 12):
                pygame.draw.line(s, p_sombra, m.p(xx, yy - 5), m.p(xx, yy), max(1, round(m.v(0.6))))
        for _ in range(int(w * h / 160)):  # tijolos de cor diferente
            bx, by = rnd.uniform(x + 2, x + w - 10), rnd.uniform(base - h + 2, base - 5)
            pygame.draw.rect(s, lerp_cor(p_base, p_luz if rnd.random() < 0.5 else p_sombra, 0.45), m.ret(bx, by, 9, 3.4))
    else:  # reboco pintado, com manchas
        for _ in range(int(w * h / 260)):
            bx, by = rnd.uniform(x + 2, x + w - 8), rnd.uniform(base - h + 2, base - 4)
            pygame.draw.ellipse(s, lerp_cor(p_base, p_sombra, 0.25), m.ret(bx, by, rnd.uniform(4, 12), rnd.uniform(2, 5)))
    pygame.draw.line(s, p_luz, m.p(x + 1, base - h + 1), m.p(x + w - 1, base - h + 1), max(1, round(m.v(1))))
    # porta e janela
    pw = min(13, w * 0.22)
    porta = (x + w * 0.62, base - h * 0.72, pw, h * 0.72)
    poligono(s, porta_cor, m.pts([(porta[0], porta[1]), (porta[0] + pw, porta[1]), (porta[0] + pw, base),
                                  (porta[0], base)]), o * 0.8)
    pygame.draw.line(s, tons(porta_cor)[2], m.p(porta[0] + 1.5, porta[1] + 2), m.p(porta[0] + 1.5, base - 1),
                     max(1, round(m.v(0.9))))
    pygame.draw.circle(s, (230, 200, 120), m.p(porta[0] + pw - 2.5, base - h * 0.36), m.v(0.9))
    if janela:
        jx, jy, jw, jh = x + w * 0.14, base - h * 0.7, min(18, w * 0.3), h * 0.34
        poligono(s, (235, 225, 205), m.pts([(jx - 1.5, jy - 1.5), (jx + jw + 1.5, jy - 1.5), (jx + jw + 1.5, jy + jh + 1.5),
                                            (jx - 1.5, jy + jh + 1.5)]), o * 0.8)
        vidro = m.ret(jx, jy, jw, jh)
        pygame.draw.rect(s, (52, 62, 84), vidro)
        pygame.draw.polygon(s, (120, 150, 175), m.pts([(jx + 2, jy + jh), (jx + jw * 0.55, jy), (jx + jw * 0.75, jy),
                                                     (jx + jw * 0.2 + 2, jy + jh)]))
        pygame.draw.line(s, (235, 225, 205), m.p(jx + jw / 2, jy), m.p(jx + jw / 2, jy + jh), max(1, round(m.v(1.2))))
    # telhado de telha de fibrocimento, visto de cima
    t_base, t_sombra, t_luz = tons(telhado)
    topo = [(x - 4, base - h), (x + w + 4, base - h), (x + w + 1, base - h - alto_telhado), (x - 1, base - h - alto_telhado)]
    poligono(s, t_base, m.pts(topo), o)
    for xx in range(int(x - 2), int(x + w + 3), 4):  # ondas da telha
        pygame.draw.line(s, t_sombra, m.p(xx, base - h - 1), m.p(xx + (xx - x - w / 2) * -0.03, base - h - alto_telhado + 1),
                         max(1, round(m.v(1.1))))
    pygame.draw.line(s, t_luz, m.p(x - 3, base - h - 0.8), m.p(x + w + 3, base - h - 0.8), max(1, round(m.v(1.4))))
    if caixa_dagua:  # caixa d'água azul em cima da laje
        cx, cy = x + w * 0.3, base - h - alto_telhado * 0.55
        elipse(s, (40, 96, 160), m.ret(cx - 9, cy - 6, 18, 11), o)
        pygame.draw.ellipse(s, (70, 140, 205), m.ret(cx - 7.5, cy - 5, 15, 8))
        pygame.draw.ellipse(s, (30, 70, 120), m.ret(cx - 4, cy - 3, 8, 4))


def arvore(s, m, sombras, x, base, r, seed, folhas=((58, 104, 44), (34, 70, 34), (96, 146, 62)), proj=(0.55, 0.12)):
    """Árvore vista de cima e um pouco de frente: tronco e copa de bolas de folhas."""
    o = m.v(1.1)
    rnd = random.Random(seed)
    altura = r * 1.5
    sombras.elipse(m.ret(x - r * 0.9 + altura * proj[0] * 0.8, base - r * 0.45 + altura * proj[1], r * 2.1, r * 0.9))
    capsula(s, CONTORNO, m.p(x, base), m.p(x + 1, base - altura * 0.7), m.v(3.6) + o, m.v(2.8) + o)
    capsula(s, (92, 62, 40), m.p(x, base), m.p(x + 1, base - altura * 0.7), m.v(3.6), m.v(2.8))
    pygame.draw.line(s, (128, 92, 60), m.p(x - 1.5, base - 1), m.p(x - 0.5, base - altura * 0.6), max(1, round(m.v(1.2))))
    bolas = [(x + rnd.uniform(-r * 0.6, r * 0.6), base - altura - rnd.uniform(-r * 0.35, r * 0.45), r * rnd.uniform(0.45, 0.62))
             for _ in range(7)]
    bolas.append((x, base - altura, r * 0.7))
    for bx, by, br in bolas:
        pygame.draw.circle(s, CONTORNO, m.p(bx, by), m.v(br) + o)
    base_c, sombra_c, luz_c = folhas
    for bx, by, br in bolas:
        pygame.draw.circle(s, sombra_c, m.p(bx, by), m.v(br))
    for bx, by, br in bolas:
        pygame.draw.circle(s, base_c, m.p(bx + LUZ[0] * br * 0.22, by + LUZ[1] * br * 0.22), m.v(br * 0.8))
    for bx, by, br in bolas:
        pygame.draw.circle(s, luz_c, m.p(bx + LUZ[0] * br * 0.45, by + LUZ[1] * br * 0.45), m.v(br * 0.35))
    for _ in range(14):  # tufos de folha
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0, r * 0.9)
        pygame.draw.circle(s, lerp_cor(sombra_c, base_c, 0.4), m.p(x + math.cos(a) * d, base - altura + math.sin(a) * d * 0.8),
                           m.v(rnd.uniform(1.2, 2.2)))


def pessoinha(s, m, x, base, alt, roupa, pele, cabelo, pose="em_pe", d=1, calca=(60, 60, 70), seed=0):
    """Gente do cenário (torcida, crianças), menor e mais simples que os jogadores. pose: em_pe, sentado, torcendo."""
    o = m.v(0.9)
    e = alt / 30
    cab = (x, base - alt + 5 * e)
    tronco_topo, tronco_base = base - alt + 10 * e, base - alt + 21 * e
    if pose == "sentado":
        tronco_base = base - 7 * e
        tronco_topo = tronco_base - 11 * e
        cab = (x, tronco_topo - 5 * e)
        for lado in (-1, 1):  # coxas para a frente e canelas para baixo
            joelho = (x + lado * 2.4 * e + d * 3 * e, tronco_base + 1 * e)
            capsula(s, CONTORNO, m.p(x + lado * 2.4 * e, tronco_base), m.p(*joelho), m.v(2.2 * e) + o, m.v(2 * e) + o)
            capsula(s, CONTORNO, m.p(*joelho), m.p(joelho[0], base), m.v(1.8 * e) + o, m.v(1.6 * e) + o)
            capsula(s, calca, m.p(x + lado * 2.4 * e, tronco_base), m.p(*joelho), m.v(2.2 * e), m.v(2 * e))
            capsula(s, pele, m.p(*joelho), m.p(joelho[0], base), m.v(1.8 * e), m.v(1.6 * e))
    else:
        for lado in (-1, 1):
            capsula(s, CONTORNO, m.p(x + lado * 2.2 * e, tronco_base), m.p(x + lado * 2.6 * e, base - 1), m.v(1.9 * e) + o,
                    m.v(1.6 * e) + o)
            capsula(s, calca, m.p(x + lado * 2.2 * e, tronco_base), m.p(x + lado * 2.6 * e, base - 1), m.v(1.9 * e), m.v(1.6 * e))
    bracos_cima = pose == "torcendo"
    for lado in (-1, 1):
        ombro = (x + lado * 4.2 * e, tronco_topo + 1.5 * e)
        mao = (x + lado * 6.5 * e, tronco_topo - 7 * e) if bracos_cima else (x + lado * 5.6 * e, tronco_base - 1 * e)
        capsula(s, CONTORNO, m.p(*ombro), m.p(*mao), m.v(1.5 * e) + o, m.v(1.4 * e) + o)
        capsula(s, pele, m.p(*ombro), m.p(*mao), m.v(1.5 * e), m.v(1.4 * e))
    rb, rs, rl = tons(roupa)
    corpo = [(x - 4.8 * e, tronco_topo), (x + 4.8 * e, tronco_topo), (x + 4.4 * e, tronco_base), (x - 4.4 * e, tronco_base)]
    poligono(s, rb, m.pts(corpo), o)
    pygame.draw.polygon(s, rs, m.pts([(x + 1.6 * e, tronco_topo), (x + 4.8 * e, tronco_topo), (x + 4.4 * e, tronco_base),
                                      (x + 1.6 * e, tronco_base)]))
    for lado in (-1, 1):  # mangas
        pygame.draw.circle(s, rb, m.p(x + lado * 4.3 * e, tronco_topo + 1.6 * e), m.v(2 * e))
    elipse(s, pele, m.ret(cab[0] - 4 * e, cab[1] - 4.2 * e, 8 * e, 8.4 * e), o)
    pygame.draw.ellipse(s, tons(pele)[1], m.ret(cab[0] + 0.5 * e, cab[1] - 2 * e, 3.6 * e, 6 * e))
    pygame.draw.ellipse(s, pele, m.ret(cab[0] - 3.6 * e, cab[1] - 3.8 * e, 6.2 * e, 7.4 * e))
    elipse(s, cabelo, m.ret(cab[0] - 4.2 * e, cab[1] - 4.8 * e, 8.4 * e, 4.6 * e), o * 0.6)
    for lado in (-1, 1):  # olhos
        pygame.draw.circle(s, CONTORNO, m.p(cab[0] + lado * 1.6 * e + d * 0.5 * e, cab[1] + 0.3 * e), m.v(0.75 * e))


def cachorro(s, m, sombras, x, base, cor=(190, 132, 74), seed=0):
    """Vira-lata deitado, de lado, com a cabeça erguida."""
    o = m.v(1)
    cb, cs, cl = tons(cor)
    sombras.elipse(m.ret(x - 14, base - 4, 34, 8))
    pygame.draw.lines(s, CONTORNO, False, m.pts([(x - 13, base - 6), (x - 19, base - 11), (x - 21, base - 17)]),
                      max(1, round(m.v(3.6))))
    pygame.draw.lines(s, cb, False, m.pts([(x - 13, base - 6), (x - 19, base - 11), (x - 21, base - 17)]), max(1, round(m.v(2))))
    elipse(s, cs, m.ret(x - 15, base - 11, 26, 11), o)
    pygame.draw.ellipse(s, cb, m.ret(x - 14, base - 11, 22, 8))
    pygame.draw.ellipse(s, cl, m.ret(x - 10, base - 10.5, 10, 3))
    for px in (x + 4, x + 9):  # patas da frente
        elipse(s, cb, m.ret(px, base - 3.5, 7, 3.5), o * 0.8)
    elipse(s, cb, m.ret(x + 5, base - 20, 11, 10), o)  # cabeça
    poligono(s, cs, m.pts([(x + 6, base - 18), (x + 4, base - 24), (x + 9, base - 19)]), o * 0.8)  # orelha
    elipse(s, cl, m.ret(x + 11, base - 15.5, 6.5, 4.5), o * 0.7)  # focinho
    pygame.draw.circle(s, CONTORNO, m.p(x + 16.5, base - 14.5), m.v(1.1))
    pygame.draw.circle(s, CONTORNO, m.p(x + 11, base - 16.5), m.v(0.9))


def letreiro_grafite(msg, tam_px, cor, cor_borda, borda_px, inclina=0):
    """Letras de spray com contorno grosso, para muros do cenário."""
    f = fonte("grafite", max(6, round(tam_px)))
    frente, preto = f.render(msg, True, cor), f.render(msg, True, cor_borda)
    b = max(1, round(borda_px))
    s = pygame.Surface((frente.get_width() + b * 2 + 2, frente.get_height() + b * 2 + 2), pygame.SRCALPHA)
    for ox in range(-b, b + 1):
        for oy in range(-b, b + 1):
            if ox * ox + oy * oy <= b * b:
                s.blit(preto, (b + 1 + ox, b + 1 + oy))
    s.blit(frente, (b + 1, b + 1))
    if inclina:
        s = pygame.transform.rotate(s, inclina)
    return s


def muro_grafitado(s, m, sombras, x, base, w, h, seed, cores, proj=(0.55, 0.12), texto_muro="VÁRZEA"):
    """Muro baixo de reboco, com pichação colorida."""
    o = m.v(1.1)
    rnd = random.Random(seed)
    sombra_caixa(sombras, m, x, base, w, h, proj)
    reboco = (196, 186, 168)
    rb, rs, rl = tons(reboco)
    poligono(s, rb, m.pts([(x, base - h), (x + w, base - h), (x + w, base), (x, base)]), o)
    poligono(s, rl, m.pts([(x - 1.5, base - h - 4), (x + w + 1.5, base - h - 4), (x + w + 1.5, base - h), (x - 1.5, base - h)]), o)
    for _ in range(9):  # reboco caído, tijolo aparecendo
        bx, by = rnd.uniform(x + 3, x + w - 10), rnd.uniform(base - h + 3, base - 6)
        pygame.draw.ellipse(s, (176, 104, 70), m.ret(bx, by, rnd.uniform(5, 10), rnd.uniform(3, 5)))
    # manchas de tinta de fundo e o letreiro
    for i in range(3):
        cor = cores[i % len(cores)]
        bx = x + 4 + i * (w - 8) / 3
        pygame.draw.ellipse(s, lerp_cor(cor, reboco, 0.45), m.ret(bx, base - h * 0.85, (w - 8) / 3 + 4, h * 0.7))
    letras = letreiro_grafite(texto_muro, m.v(h * 0.42), cores[0], CONTORNO, m.v(1.4), rnd.uniform(-4, 4))
    if letras.get_width() > m.v(w - 6):
        k = m.v(w - 6) / letras.get_width()
        letras = pygame.transform.smoothscale(letras, (round(letras.get_width() * k), round(letras.get_height() * k)))
    s.blit(letras, letras.get_rect(center=m.p(x + w / 2, base - h * 0.5)))
    for _ in range(3):  # escorridos de tinta
        bx = rnd.uniform(x + 6, x + w - 6)
        pygame.draw.line(s, cores[1 % len(cores)], m.p(bx, base - h * 0.3), m.p(bx, base - h * 0.3 + rnd.uniform(3, 7)),
                         max(1, round(m.v(0.8))))
    pygame.draw.line(s, rs, m.p(x + 1, base - 1.5), m.p(x + w - 1, base - 1.5), max(1, round(m.v(2))))


def varal(s, m, sombras, x1, x2, base, alt, roupas, proj=(0.55, 0.12)):
    """Varal entre dois postes, com roupas penduradas."""
    o = m.v(1)
    for x in (x1, x2):
        sombras.poligono(m.pts([(x - 1, base), (x + 1, base), (x + 1 + alt * proj[0], base + alt * proj[1]),
                                (x - 1 + alt * proj[0], base + alt * proj[1])]))
        capsula(s, CONTORNO, m.p(x, base), m.p(x, base - alt), m.v(1.4) + o, m.v(1.2) + o)
        capsula(s, (120, 90, 60), m.p(x, base), m.p(x, base - alt), m.v(1.4), m.v(1.2))
    corda = [(lerp(x1, x2, i / 12), base - alt + 2 + math.sin(i / 12 * math.pi) * 5) for i in range(13)]
    pygame.draw.lines(s, (70, 60, 50), False, m.pts(corda), max(1, round(m.v(0.8))))
    n = len(roupas)
    for i, (tipo, cor) in enumerate(roupas):
        k = (i + 0.7) / (n + 0.4)
        cx = lerp(x1, x2, k)
        cy = base - alt + 2 + math.sin(k * math.pi) * 5
        cb, cs, cl = tons(cor)
        if tipo == "camisa":
            pts = [(cx - 5, cy), (cx + 5, cy), (cx + 8, cy + 3), (cx + 6, cy + 6), (cx + 4.5, cy + 4.5), (cx + 4.5, cy + 13),
                   (cx - 4.5, cy + 13), (cx - 4.5, cy + 4.5), (cx - 6, cy + 6), (cx - 8, cy + 3)]
        elif tipo == "calcao":
            pts = [(cx - 5, cy), (cx + 5, cy), (cx + 5.5, cy + 9), (cx + 1, cy + 9), (cx, cy + 5), (cx - 1, cy + 9), (cx - 5.5, cy + 9)]
        else:  # toalha
            pts = [(cx - 5, cy), (cx + 5, cy), (cx + 5.5, cy + 12), (cx - 5.5, cy + 12)]
        sombras.poligono(m.pts([(px + alt * proj[0] * 0.8, py + alt * 0.9 + alt * proj[1]) for px, py in pts]))
        poligono(s, cb, m.pts(pts), o * 0.8)
        pygame.draw.polygon(s, cs, m.pts([(cx + 1.5, cy + 0.5), (cx + 4.5, cy + 0.5), (cx + 4.5, pts[5][1] if tipo == "camisa"
                                                                                       else cy + 8.5), (cx + 1.5, cy + 8.5)]))
        pygame.draw.line(s, cl, m.p(cx - 4, cy + 1), m.p(cx - 4, cy + 7), max(1, round(m.v(0.9))))
        for px in (cx - 3, cx + 3):  # prendedores
            pygame.draw.rect(s, (230, 200, 60), m.ret(px - 0.6, cy - 1.6, 1.4, 3))


def tufo(s, m, x, y, cores, rnd, tam=1.0):
    """Tufo de mato com algumas folhas."""
    for _ in range(rnd.randint(3, 6)):
        a = rnd.uniform(-1.1, 1.1)
        comp = rnd.uniform(3, 7) * tam
        cor = rnd.choice(cores)
        pygame.draw.line(s, cor, m.p(x, y), m.p(x + math.sin(a) * comp, y - math.cos(a) * comp), max(1, round(m.v(0.9))))


def pedrinha(s, m, x, y, r, rnd):
    cor = rnd.choice([(178, 160, 140), (150, 132, 116), (198, 184, 160), (126, 112, 100)])
    pygame.draw.ellipse(s, lerp_cor(cor, (40, 25, 20), 0.6), m.ret(x - r + 0.5, y - r * 0.6 + 0.6, r * 2, r * 1.3))
    pygame.draw.ellipse(s, cor, m.ret(x - r, y - r * 0.6, r * 2, r * 1.2))
    pygame.draw.ellipse(s, lerp_cor(cor, (255, 250, 235), 0.45), m.ret(x - r * 0.6, y - r * 0.45, r * 0.8, r * 0.5))


def rachadura(s, m, x, y, rnd, cor_escura, cor_clara, passos=7):
    """Rachadura na terra seca: um caminho que se divide, com a borda clara de terra lascada."""
    pontos = [(x, y)]
    ang = rnd.uniform(0, 2 * math.pi)
    for _ in range(passos):
        ang += rnd.uniform(-0.7, 0.7)
        d = rnd.uniform(4, 10)
        x, y = x + math.cos(ang) * d, y + math.sin(ang) * d * 0.7
        pontos.append((x, y))
    pygame.draw.lines(s, cor_clara, False, m.pts([(px + 0.7, py + 0.7) for px, py in pontos]), max(1, round(m.v(0.9))))
    pygame.draw.lines(s, cor_escura, False, m.pts(pontos), max(1, round(m.v(1.1))))
    for i in range(1, len(pontos) - 1, 2):  # galhos
        if rnd.random() < 0.6:
            bx, by = pontos[i]
            a = ang + rnd.choice((-1, 1)) * rnd.uniform(0.8, 1.4)
            fim = (bx + math.cos(a) * rnd.uniform(3, 7), by + math.sin(a) * rnd.uniform(3, 6))
            pygame.draw.line(s, cor_escura, m.p(bx, by), m.p(*fim), max(1, round(m.v(0.7))))


def pegadas(camada, m, x, y, ang, n, rnd, cor, chuteira=False):
    """Uma trilha de pegadas (pé descalço ou trava de chuteira) numa camada transparente."""
    for i in range(n):
        lado = 1 if i % 2 else -1
        px = x + math.cos(ang) * i * 9 - math.sin(ang) * lado * 2.6
        py = y + math.sin(ang) * i * 9 + math.cos(ang) * lado * 2.6
        if chuteira:
            for j in range(5):
                a = ang + (j - 2) * 0.5
                pygame.draw.circle(camada, cor, m.p(px + math.cos(a) * 2.6, py + math.sin(a) * 1.4), m.v(0.6))
            pygame.draw.circle(camada, cor, m.p(px - math.cos(ang) * 3.5, py - math.sin(ang) * 1.8), m.v(0.7))
        else:
            pygame.draw.ellipse(camada, cor, m.ret(px - 2.2, py - 1.3, 4.4, 2.6))
            for j in range(4):
                a = ang + (j - 1.5) * 0.35
                pygame.draw.circle(camada, cor, m.p(px + math.cos(a) * 3.4, py + math.sin(a) * 2.0), m.v(0.55))


# ---------------------------------------------------------------- cenários das etapas
# Cada cenário é montado em três passos: o chão liso (cor, manchas, textura) na resolução final; os desenhos
# (linhas, traves, casas, gente) com o dobro do tamanho, por cima do chão ampliado; e a luz, a vinheta e o grão,
# de novo na resolução final, depois de reduzir.
def _vinheta(s, forca=0.32, cor=(255, 255, 255), centro_y=0.55):
    """Escurece as bordas da janela 16:9, mais nas pontas, deixando o campo em destaque."""
    w, h = s.get_size()

    def f(u, v):
        x = abs(u - 0.5) * 2
        y = abs(v - centro_y) * 2
        k = max(0.0, x - 0.62) / 0.38
        e = 1 - forca * (k ** 1.3) - 0.08 * y ** 2
        return tuple(int(limitar(c * e, 0, 255)) for c in cor)
    s.blit(mapa_cor(w, h, f, (48, 27)), (0, 0), special_flags=pygame.BLEND_RGB_MULT)


def _grao(s, seed, lo=228):
    """Grão fino na resolução final, para o chão não ficar liso demais."""
    w, h = s.get_size()
    s.blit(ruido_cinza(w, h, seed, lo, 255), (0, 0), special_flags=pygame.BLEND_RGB_MULT)


def _camada(s, cor_fundo=(0, 0, 0)):
    """Camada transparente do tamanho de s; a cor de fundo (invisível) evita franja escura ao reduzir."""
    c = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    c.fill((*cor_fundo, 0))
    return c


def _linha_cal(camada, m, pontos, rnd, cor, larg, alfa=(150, 230), falha=0.06, tremor=0.5):
    """Linha de cal feita à mão: contínua, um pouco torta, mais fraca em alguns trechos e com poucas falhas."""
    for (x1, y1), (x2, y2) in zip(pontos, pontos[1:]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) // 7))
        for i in range(n):
            if rnd.random() < falha:
                continue
            a = (lerp(x1, x2, i / n) + rnd.uniform(-tremor, tremor) * 0.3, lerp(y1, y2, i / n) + rnd.uniform(-tremor, tremor) * 0.3)
            b = (lerp(x1, x2, (i + 1) / n), lerp(y1, y2, (i + 1) / n))
            r = m.v(larg * rnd.uniform(0.8, 1.05) / 2)
            capsula(camada, (*cor, rnd.randint(*alfa)), m.p(*a), m.p(*b), r, r)


def _terra_gasta(s, m, rnd, cx, cy, rx, ry, cor, alfa=190):
    """Grama gasta até a terra: mancha de borda irregular e suave, com a terra manchada por dentro (desenhada numa
    superfície pequena e colada no lugar)."""
    folga = 18
    caixa = m.ret(cx - rx - folga, cy - ry - folga, (rx + folga) * 2, (ry + folga) * 2)
    camada = pygame.Surface(caixa.size, pygame.SRCALPHA)
    camada.fill((*cor, 0))
    local = Mapa(m.k, m.ox - caixa.x, m.oy - caixa.y)
    pygame.draw.polygon(camada, (*cor, alfa), local.pts(_contorno_blob(cx, cy, rx * 0.86, ry * 0.86, rnd, 0.24, 2.0)))
    for _ in range(4):  # lobos que escapam da mancha principal
        ang = rnd.uniform(0, 2 * math.pi)
        px, py = cx + math.cos(ang) * rx * 0.66, cy + math.sin(ang) * ry * 0.66
        pygame.draw.polygon(camada, (*cor, int(alfa * 0.75)), local.pts(_contorno_blob(px, py, rx * 0.36, ry * 0.36, rnd, 0.25, 2.0)))
    camada = desfocar(camada, 0.16)
    textura = manchas(caixa.w, caixa.h, rnd.randint(0, 9999), max(2, round(m.v(5))), 196, 255)
    camada.blit(textura, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    s.blit(camada, caixa)


def _folhinhas(s, m, rnd, n, clara, escura, area=(-133, TOPO_HUD, 933, ALTURA)):
    """Textura de grama: traços curtos claros e escuros, numa camada na resolução final."""
    camada = _camada(s)
    x0, y0, x1, y1 = area
    for _ in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        a = rnd.uniform(-0.6, 0.6)
        comp = rnd.uniform(1.4, 3.2)
        c = clara if rnd.random() < 0.5 else escura
        pygame.draw.line(camada, (*c, rnd.randint(45, 105)), m.p(x, y), m.p(x + math.sin(a) * comp, y - math.cos(a) * comp))
    s.blit(camada, (0, 0))


def _torroes(s, m, rnd, n, cores, area=(-133, TOPO_HUD, 933, ALTURA), tam=(2, 9), alfa=(30, 80)):
    """Torrões e manchinhas de terra, claras e escuras."""
    camada = _camada(s)
    x0, y0, x1, y1 = area
    for _ in range(n):
        cor = rnd.choice(cores)
        w = rnd.uniform(*tam)
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        pts = [(x + math.cos(a) * w * rnd.uniform(0.35, 0.6), y + math.sin(a) * w * rnd.uniform(0.2, 0.35))
               for a in (i * math.pi / 3 for i in range(6))]
        pygame.draw.polygon(camada, (*cor, rnd.randint(*alfa)), m.pts(pts))
    s.blit(camada, (0, 0))


def _ampliar(base):
    w, h = base.get_size()
    return pygame.transform.smoothscale(base, (w * SUPER, h * SUPER))


def _trave_madeira(s, m, sombras, x, lado, proj):
    """Trave de madeira torta, sem rede (lado: 1 na esquerda, -1 na direita)."""
    o = m.v(1.1)
    madeira = tons((126, 84, 48))
    postes = [((x, MEIO_Y - 50), (x - lado * 2.5, MEIO_Y - 50 - 31)), ((x + lado * 1, MEIO_Y + 50), (x + lado * 2, MEIO_Y + 50 - 29))]
    for (bx, by), (tx, ty) in postes:  # sombras no chão, para a direita
        alt = by - ty
        sombras.poligono(m.pts([(bx - 1.8, by), (bx + 1.8, by), (bx + 1.8 + alt * proj[0], by + alt * proj[1]),
                                (bx - 1.8 + alt * proj[0], by + alt * proj[1])]))
    (b1, t1), (b2, t2) = postes
    s1 = (t1[0] + (b1[1] - t1[1]) * proj[0], b1[1] + (b1[1] - t1[1]) * proj[1])
    s2 = (t2[0] + (b2[1] - t2[1]) * proj[0], b2[1] + (b2[1] - t2[1]) * proj[1])
    sombras.poligono(m.pts([s1, s2, (s2[0] + 3.5, s2[1]), (s1[0] + 3.5, s1[1])]))
    travessao = [t1, ((t1[0] + t2[0]) / 2 + lado * 1.5, (t1[1] + t2[1]) / 2 + 1.5), t2]
    for (bx, by), (tx, ty) in postes:
        capsula(s, CONTORNO, m.p(bx, by), m.p(tx, ty), m.v(3.0) + o, m.v(2.6) + o)
    linha_grossa(s, CONTORNO, m.pts(travessao), m.v(5.0) + o * 2)
    for (bx, by), (tx, ty) in postes:
        capsula(s, madeira[1], m.p(bx, by), m.p(tx, ty), m.v(3.0), m.v(2.6))
        capsula(s, madeira[0], m.p(bx - 0.8, by), m.p(tx - 0.8, ty), m.v(2.0), m.v(1.7))
        pygame.draw.line(s, madeira[2], m.p(bx - 1.6, by - 2), m.p(tx - 1.4, ty + 2), max(1, round(m.v(0.8))))
        for k in (0.3, 0.62):  # nós da madeira
            pygame.draw.circle(s, madeira[1], m.p(lerp(bx, tx, k) + 0.4, lerp(by, ty, k)), m.v(0.9))
    linha_grossa(s, madeira[1], m.pts(travessao), m.v(5.0))
    linha_grossa(s, madeira[0], m.pts([(px - 0.6, py - 0.6) for px, py in travessao]), m.v(3.2))
    linha_grossa(s, madeira[2], m.pts([(px - 0.3, py - 1.4) for px, py in travessao]), m.v(0.9))
    for (tx, ty) in (t1, t2):  # amarração de arame nas juntas
        for j in range(3):
            pygame.draw.line(s, (160, 160, 160), m.p(tx - 2.6, ty - 1 + j * 1.2), m.p(tx + 2.6, ty + j * 1.2), max(1, round(m.v(0.6))))


def _fundo_varzea(w, h):
    """Etapa 1: campo de terra no fim da tarde, com casas, muro, varal, árvores, crianças e um cachorro nas bordas."""
    mf = Mapa.da_tela(w, h)
    m = mf.vezes(SUPER)
    rnd = random.Random(101)
    proj = (0.62, 0.14)  # sombras longas para a direita: o sol baixo vem da esquerda

    def chao(u, v):  # luz quente do sol baixo, à esquerda; do outro lado a terra puxa para o lilás
        luz = limitar(1.0 - 0.5 * u - 0.16 * v + 0.08 * math.sin(u * 7 + v * 3), 0, 1.1)
        return lerp_cor((104, 70, 64), (194, 130, 86), luz)
    base = mapa_cor(w, h, chao)
    base.blit(manchas(w, h, 11, round(mf.v(60)), 192, 255), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    base.blit(manchas(w, h, 12, round(mf.v(14)), 216, 255), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    base.blit(camada_alfa(w, h, (190, 130, 72), manchas(w, h, 13, round(mf.v(48)), 0, 120)), (0, 0))
    base.blit(camada_alfa(w, h, (146, 70, 48), manchas(w, h, 15, round(mf.v(36)), 0, 80)), (0, 0))
    for cx, cy, rx, ry in ((400, MEIO_Y, 330, 95), (50, MEIO_Y, 80, 85), (750, MEIO_Y, 80, 85), (400, MEIO_Y, 90, 85)):
        g = brilho_radial(mf.v(rx), mf.v(ry), (22, 16, 10), 1.2)  # terra batida, mais clara, onde se joga
        base.blit(g, g.get_rect(center=mf.p(cx, cy)), special_flags=pygame.BLEND_RGB_ADD)
    _torroes(base, mf, rnd, 1400, [(86, 52, 36), (112, 70, 46), (206, 154, 108), (222, 176, 130)])
    marcas = _camada(base)
    for _ in range(18):
        pegadas(marcas, mf, rnd.uniform(-20, 800), rnd.uniform(TOPO_HUD + 20, ALTURA - 20), rnd.uniform(0, 2 * math.pi),
                rnd.randint(4, 9), rnd, (70, 40, 26, 105), chuteira=rnd.random() < 0.3)
    for _ in range(22):  # marcas de bola arrastada
        x, y = rnd.uniform(-20, 820), rnd.uniform(TOPO_HUD + 20, ALTURA - 20)
        a = rnd.uniform(0, 2 * math.pi)
        pygame.draw.line(marcas, (240, 200, 150, 36), mf.p(x, y), mf.p(x + math.cos(a) * 26, y + math.sin(a) * 10),
                         max(1, round(mf.v(2.4))))
    base.blit(marcas, (0, 0))
    s = _ampliar(base)

    # rachaduras nas partes secas, pedrinhas e mato
    escura, clara = (98, 62, 42), (214, 164, 116)
    for _ in range(24):
        cx, cy = rnd.choice(((rnd.uniform(-120, 160), rnd.uniform(TOPO_HUD + 10, ALTURA)),
                             (rnd.uniform(640, 920), rnd.uniform(TOPO_HUD + 10, ALTURA)),
                             (rnd.uniform(160, 640), rnd.choice((rnd.uniform(TOPO_HUD + 10, 160), rnd.uniform(500, ALTURA))))))
        for _ in range(rnd.randint(1, 3)):
            rachadura(s, m, cx + rnd.uniform(-14, 14), cy + rnd.uniform(-8, 8), rnd, escura, clara, rnd.randint(2, 5))
    for _ in range(380):
        pedrinha(s, m, rnd.uniform(-130, 930), rnd.uniform(TOPO_HUD + 4, ALTURA), rnd.uniform(0.6, 1.8), rnd)
    secas = [(150, 146, 64), (118, 124, 50), (174, 160, 84), (96, 108, 44), (80, 104, 40)]
    for _ in range(170):  # mato: denso fora do campo, pouco dentro
        x = rnd.choice((rnd.uniform(-130, -8), rnd.uniform(808, 930))) if rnd.random() < 0.7 else rnd.uniform(-8, 808)
        tufo(s, m, x, rnd.uniform(TOPO_HUD + 4, ALTURA), secas, rnd, rnd.uniform(0.8, 1.4))
    for _ in range(46):  # mato na beira do campo: marca onde o campo termina
        for x in (rnd.uniform(-22, -6), rnd.uniform(806, 822)):
            tufo(s, m, x, rnd.uniform(TOPO_HUD + 6, ALTURA), secas, rnd, rnd.uniform(1.0, 1.5))

    cal = _camada(s, (226, 204, 168))  # riscos de cal gastos: linha do meio e círculo
    _linha_cal(cal, m, [(400, TOPO_HUD + 10), (400, ALTURA - 8)], rnd, (226, 204, 168), 2.6, (90, 170), 0.18, 1.0)
    circulo = [(400 + math.cos(a / 30 * 2 * math.pi) * 60, MEIO_Y + math.sin(a / 30 * 2 * math.pi) * 58) for a in range(31)]
    _linha_cal(cal, m, circulo, rnd, (226, 204, 168), 2.4, (90, 170), 0.2, 1.0)
    s.blit(cal, (0, 0))

    sombras = Sombras(s.get_size(), (60, 26, 34), 96)
    # cenário das bordas (fora do campo de jogo: x < 0 e x > 800)
    arvore(s, m, sombras, -26, 110, 26, 3, proj=proj)
    casa(s, m, sombras, -134, 182, 104, 58, (186, 104, 68), (150, 150, 142), tijolo=True, seed=1, proj=proj,
         caixa_dagua=True, porta_cor=(64, 98, 140))
    arvore(s, m, sombras, -96, 268, 30, 5, proj=proj)
    muro_grafitado(s, m, sombras, -134, 368, 118, 32, 7, [(250, 200, 40), (40, 170, 210), (230, 60, 110)], proj=proj)
    for i, (dx, roupa, pele_c, pose) in enumerate(((-118, (240, 130, 40), (150, 100, 60), "torcendo"),
                                                   (-92, (70, 170, 90), (224, 172, 105), "sentado"),
                                                   (-66, (240, 240, 230), (110, 72, 45), "sentado"),
                                                   (-40, (220, 70, 60), (190, 135, 85), "torcendo"))):
        pessoinha(s, m, dx, 338 if pose == "sentado" else 339, 32, roupa, pele_c, CABELO, pose, 1, seed=i)
    varal(s, m, sombras, -126, -36, 462, 36, [("camisa", (230, 90, 70)), ("calcao", (60, 90, 170)),
                                             ("toalha", (250, 210, 60)), ("camisa", (240, 240, 235))], proj=proj)
    casa(s, m, sombras, -134, 590, 70, 46, (150, 170, 120), (120, 120, 116), seed=3, proj=proj, janela=False,
         porta_cor=(120, 70, 50))
    cachorro(s, m, sombras, -46, 556)

    arvore(s, m, sombras, 828, 96, 24, 4, proj=proj)
    casa(s, m, sombras, 840, 196, 96, 58, (226, 160, 150), (168, 80, 60), seed=2, proj=proj, porta_cor=(170, 110, 60))
    for i, (dx, roupa, pele_c, pose) in enumerate(((828, (90, 200, 220), (224, 172, 105), "torcendo"),
                                                   (852, (250, 170, 60), (110, 72, 45), "em_pe"))):
        pessoinha(s, m, dx, 262, 32, roupa, pele_c, CABELO, pose, -1, seed=i + 4)
    arvore(s, m, sombras, 900, 318, 34, 6, proj=proj)
    muro_grafitado(s, m, sombras, 818, 452, 116, 32, 8, [(60, 200, 120), (250, 120, 40), (250, 240, 230)], proj=proj,
                   texto_muro="CRAQUE")
    for i, dx in enumerate((834, 866, 900)):
        pessoinha(s, m, dx, 420, 32, ((230, 60, 60), (250, 230, 70), (60, 160, 90))[i], ((224, 172, 105), (150, 100, 60),
                                                                                       (190, 135, 85))[i], CABELO,
                  "sentado", -1, seed=i + 6)
    elipse(s, (40, 36, 36), m.ret(846, 532, 28, 13), m.v(1))  # pneu velho e um monte de tijolos
    pygame.draw.ellipse(s, (150, 106, 70), m.ret(853, 535.5, 14, 6))
    for i in range(6):
        bx, by = 888 + (i % 3) * 10, 572 - (i // 3) * 4.5
        poligono(s, (184, 98, 64), m.pts([(bx, by), (bx + 10, by), (bx + 10, by + 4.5), (bx, by + 4.5)]), m.v(0.8))
    _trave_madeira(s, m, sombras, 9, 1, proj)
    _trave_madeira(s, m, sombras, 791, -1, proj)
    sombras.aplicar(s)

    final = reduzir(s, (w, h))
    sol = brilho_radial(mf.v(760), mf.v(520), (62, 34, 8), 1.2)  # luz quente do fim de tarde, vinda da esquerda
    final.blit(sol, sol.get_rect(center=mf.p(-180, 60)), special_flags=pygame.BLEND_RGB_ADD)
    _vinheta(final, 0.34, (255, 238, 226))
    _grao(final, 14, 222)
    return final


def _grama(mf, w, h, seed, clara, escura, faixas=None, irregular=1.0):
    """Gramado na resolução final: cor com manchas, listras de corte (opcionais) e textura de folhinhas."""
    rnd = random.Random(seed)

    def cor(u, v):
        return lerp_cor(escura, clara, limitar(0.62 + 0.25 * math.sin(u * 5.3 + 1) * math.sin(v * 4.1) * irregular, 0, 1))
    s = mapa_cor(w, h, cor)
    if faixas:  # listras de corte, alinhadas com o campo do meio, a cada 80 px
        listras = pygame.Surface((w, h))
        for k in range(-3, 14):
            x0 = mf.p(k * 80, 0)[0]
            pygame.draw.rect(listras, faixas[k % 2], (round(x0), 0, round(mf.v(80)) + 1, h))
        s.blit(listras, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    s.blit(manchas(w, h, seed + 1, round(mf.v(70)), round(255 - 40 * irregular), 255), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    s.blit(manchas(w, h, seed + 2, round(mf.v(12)), round(255 - 24 * irregular), 255), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    s.blit(camada_alfa(w, h, (156, 160, 70), manchas(w, h, seed + 3, round(mf.v(40)), 0, round(100 * irregular))), (0, 0))
    _folhinhas(s, mf, rnd, int(5000 * irregular) + 2500, lerp_cor(clara, (230, 240, 170), 0.35), lerp_cor(escura, (10, 30, 10), 0.4))
    return s


def _alambrado(s, m, sombras, x, lado, y0, y1, proj):
    """Alambrado na beira do campo, visto de cima: postes de ferro e a tela de arame em losango, inclinada para fora."""
    o = m.v(1)
    alto, recuo = 16, 11
    tela = _camada(s, (70, 76, 82))
    passo = 4.0
    larg = max(1, round(m.v(0.55)))
    yy = y0
    while yy < y1:  # losangos entre o pé da tela (x) e o alto (recuado para fora e para cima)
        for cor, d in (((60, 66, 72, 170), 0.0), ((214, 220, 222, 110), 0.45)):
            pygame.draw.line(tela, cor, m.p(x + d, yy + d), m.p(x - lado * recuo + d, yy - alto + passo * 2 + d), larg)
            pygame.draw.line(tela, cor, m.p(x + d, yy + passo * 2 + d), m.p(x - lado * recuo + d, yy - alto + d), larg)
        yy += passo
    s.blit(tela, (0, 0))
    sombras.poligono(m.pts([(x, y0), (x + 2, y0), (x + 2 + alto * proj[0] * 2, y1), (x + alto * proj[0] * 2, y1)]))
    pygame.draw.line(s, (120, 126, 130), m.p(x - lado * recuo, y0 - alto), m.p(x - lado * recuo, y1 - alto), max(1, round(m.v(1.3))))
    yy = y0
    while yy <= y1 + 0.1:  # postes
        capsula(s, CONTORNO, m.p(x, yy), m.p(x - lado * recuo, yy - alto), m.v(1.5) + o, m.v(1.5) + o)
        capsula(s, (150, 156, 162), m.p(x, yy), m.p(x - lado * recuo, yy - alto), m.v(1.5), m.v(1.5))
        capsula(s, (196, 202, 206), m.p(x - 0.5, yy - 0.5), m.p(x - lado * recuo - 0.5, yy - alto - 0.5), m.v(0.5), m.v(0.5))
        pygame.draw.circle(s, (196, 200, 204), m.p(x - lado * recuo - 0.5, yy - alto - 0.5), m.v(0.9))
        yy += 54


def _trave_ferro(s, m, sombras, x, lado, proj, rnd, cor=(232, 232, 226), remendos=True, prof=15, alto=26, meia=50,
                 nitida=False):
    """Trave com rede vista de cima, em perspectiva: a rede vai para fora do campo (lado: 1 esquerda, -1 direita)."""
    o = m.v(1.1)
    y1, y2 = MEIO_Y - meia, MEIO_Y + meia
    fundo = x - lado * prof
    for yy in (y1, y2):  # sombra dos postes e do travessão
        sombras.poligono(m.pts([(x - 1.2, yy), (x + 1.2, yy), (x + 1.2 + alto * proj[0], yy + alto * proj[1]),
                                (x - 1.2 + alto * proj[0], yy + alto * proj[1])]))
    sombras.poligono(m.pts([(x + alto * proj[0] - 1.6, y1 + alto * proj[1]), (x + alto * proj[0] + 1.6, y1 + alto * proj[1]),
                            (x + alto * proj[0] + 1.6, y2 + alto * proj[1]), (x + alto * proj[0] - 1.6, y2 + alto * proj[1])]))
    # rede: do travessão (no alto) até o chão, atrás do gol
    r = _camada(s, (230, 230, 230))
    cor_rede = (240, 240, 240, 175) if nitida else (226, 226, 216, 150)
    topo_fundo = fundo + lado * 2
    larg = max(1, round(m.v(0.55)))
    n = 12 if nitida else 10
    for i in range(n + 1):  # fios no sentido da profundidade
        yy = lerp(y1, y2, i / n)
        pygame.draw.line(r, cor_rede, m.p(x, yy - alto), m.p(topo_fundo, yy - alto * 0.35), larg)
        pygame.draw.line(r, cor_rede, m.p(topo_fundo, yy - alto * 0.35), m.p(fundo, yy), larg)
    for j in range(1, 5):  # fios no sentido do comprimento
        k = j / 5
        pygame.draw.line(r, cor_rede, m.p(lerp(x, topo_fundo, k), y1 - lerp(alto, alto * 0.35, k)),
                         m.p(lerp(x, topo_fundo, k), y2 - lerp(alto, alto * 0.35, k)), larg)
    for j in range(1, 4):
        k = j / 4
        pygame.draw.line(r, cor_rede, m.p(lerp(topo_fundo, fundo, k), y1 - alto * 0.35 * (1 - k)),
                         m.p(lerp(topo_fundo, fundo, k), y2 - alto * 0.35 * (1 - k)), larg)
    for yy in (y1, y2):  # laterais da rede
        for j in range(5):
            k = j / 4
            pygame.draw.line(r, cor_rede, m.p(x, yy - alto * (1 - k)), m.p(lerp(x, fundo, 0.95), yy - alto * (1 - k) * 0.35), larg)
    if remendos:  # remendos de barbante colorido e um rasgo
        for _ in range(5):
            yy = rnd.uniform(y1 + 8, y2 - 8)
            xx = lerp(x, fundo, rnd.uniform(0.3, 0.8))
            pygame.draw.circle(r, (*rnd.choice([(230, 80, 60), (60, 120, 220), (240, 200, 60)]), 235), m.p(xx, yy - alto * 0.5), m.v(1.3))
        yy = rnd.uniform(y1 + 15, y2 - 15)
        pygame.draw.ellipse(r, (0, 0, 0, 0), m.ret(lerp(x, fundo, 0.55) - 2.5, yy - alto * 0.5 - 3.5, 6, 8))
    s.blit(r, (0, 0))
    # postes e travessão: tubo com contorno, sombra e brilho
    base_c, sombra_c, luz_c = tons(cor, 0.62, 0.5)
    for yy in (y1, y2):
        capsula(s, CONTORNO, m.p(x, yy), m.p(x, yy - alto), m.v(2.0) + o, m.v(2.0) + o)
    capsula(s, CONTORNO, m.p(x, y1 - alto), m.p(x, y2 - alto), m.v(2.0) + o, m.v(2.0) + o)
    for yy in (y1, y2):
        capsula(s, sombra_c, m.p(x, yy), m.p(x, yy - alto), m.v(2.0), m.v(2.0))
        capsula(s, base_c, m.p(x - 0.5, yy), m.p(x - 0.5, yy - alto), m.v(1.3), m.v(1.3))
    capsula(s, sombra_c, m.p(x, y1 - alto), m.p(x, y2 - alto), m.v(2.0), m.v(2.0))
    capsula(s, base_c, m.p(x - 0.5, y1 - alto - 0.5), m.p(x - 0.5, y2 - alto - 0.5), m.v(1.3), m.v(1.3))
    pygame.draw.line(s, luz_c, m.p(x - 1, y1 - alto - 1), m.p(x - 1, y2 - alto - 1), max(1, round(m.v(0.7))))
    if not nitida:  # tinta descascando
        for _ in range(7):
            yy = rnd.uniform(y1 - alto, y2 - alto)
            pygame.draw.circle(s, (150, 120, 96), m.p(x + rnd.uniform(-1, 1), yy), m.v(0.75))


def arquibancada(s, m, sombras, x0, x1, base, degraus, gente, proj, cor=(170, 166, 158)):
    """Arquibancada de concreto vista de frente: cada degrau mais alto e mais atrás; gente sentada nos degraus.
    gente: (x, degrau, roupa, pele, cabelo, pose)."""
    o = m.v(1)
    cb, cs, cl = tons(cor)
    alto, fundo = 7, 9
    sombras.poligono(m.pts([(x0, base), (x1, base), (x1 + degraus * alto * proj[0] * 1.6, base + 4),
                            (x0 + degraus * alto * proj[0] * 1.6, base + 4)]))
    por_degrau = {}
    for g in gente:
        por_degrau.setdefault(g[1], []).append(g)
    for i in range(degraus - 1, -1, -1):  # de trás para a frente
        y_frente = base - i * (alto + fundo)
        topo = m.pts([(x0, y_frente - alto - fundo), (x1, y_frente - alto - fundo), (x1, y_frente - alto), (x0, y_frente - alto)])
        frente = m.pts([(x0, y_frente - alto), (x1, y_frente - alto), (x1, y_frente), (x0, y_frente)])
        poligono(s, cl if i % 2 else cb, topo, o)
        poligono(s, cs, frente, o)
        for xx in range(int(x0) + 8, int(x1) - 4, 17):  # juntas do concreto
            pygame.draw.line(s, lerp_cor(cs, CONTORNO, 0.3), m.p(xx, y_frente - alto), m.p(xx, y_frente), max(1, round(m.v(0.6))))
        for gx, _, roupa, pele_c, cab, pose in sorted(por_degrau.get(i, []), key=lambda g: g[0]):
            pessoinha(s, m, gx, y_frente - alto - 2, 28, roupa, pele_c, cab, pose, 0, seed=int(gx * 7 + i))


def bandeirinhas(s, m, pontos, rnd, cores, tam=5):
    """Cordão de bandeirinhas de festa entre os pontos."""
    o = m.v(0.6)
    for (x1, y1), (x2, y2) in zip(pontos, pontos[1:]):
        n = max(2, int(math.hypot(x2 - x1, y2 - y1) // (tam * 1.6)))
        corda = [(lerp(x1, x2, i / n), lerp(y1, y2, i / n) + math.sin(i / n * math.pi) * 5) for i in range(n + 1)]
        pygame.draw.lines(s, (60, 50, 44), False, m.pts(corda), max(1, round(m.v(0.6))))
        for i in range(n):
            (ax, ay), (bx, by) = corda[i], corda[i + 1]
            poligono(s, rnd.choice(cores), m.pts([(ax, ay), (bx, by), ((ax + bx) / 2, (ay + by) / 2 + tam * 1.2)]), o)


def barraca(s, m, sombras, x, base, proj):
    """Barraca de lanche: toldo listrado visto de cima, balcão, isopor e o vendedor."""
    o = m.v(1)
    sombras.poligono(m.pts([(x - 30, base), (x + 30, base), (x + 30 + 28 * proj[0], base + 28 * proj[1]),
                            (x - 30 + 28 * proj[0], base + 28 * proj[1])]))
    pessoinha(s, m, x - 10, base - 15, 26, (240, 240, 235), (190, 135, 85), CABELO, "em_pe", 0, seed=3)
    poligono(s, (150, 98, 60), m.pts([(x - 26, base - 16), (x + 26, base - 16), (x + 26, base), (x - 26, base)]), o)
    pygame.draw.line(s, (196, 140, 92), m.p(x - 25, base - 15), m.p(x + 25, base - 15), max(1, round(m.v(1.6))))
    for i in range(4):
        pygame.draw.line(s, (120, 76, 46), m.p(x - 26, base - 12 + i * 3.5), m.p(x + 26, base - 12 + i * 3.5),
                         max(1, round(m.v(0.6))))
    letras = letreiro_grafite("LANCHE", m.v(5.5), (250, 230, 120), CONTORNO, m.v(0.8))
    s.blit(letras, letras.get_rect(center=m.p(x, base - 7)))
    for i in range(3):  # garrafas no balcão
        bx = x + 6 + i * 5
        poligono(s, ((60, 160, 60), (200, 60, 40), (240, 180, 40))[i], m.pts([(bx, base - 16), (bx + 2.5, base - 16),
                                                                            (bx + 2.5, base - 23), (bx, base - 23)]), m.v(0.6))
    toldo = [(x - 32, base - 26), (x + 32, base - 26), (x + 28, base - 52), (x - 28, base - 52)]
    poligono(s, (240, 240, 232), m.pts(toldo), o)
    for i in range(0, 8, 2):
        k0, k1 = i / 8, (i + 1) / 8
        pygame.draw.polygon(s, (220, 60, 50), m.pts([(lerp(-32, 32, k0) + x, base - 26), (lerp(-32, 32, k1) + x, base - 26),
                                                     (lerp(-28, 28, k1) + x, base - 52), (lerp(-28, 28, k0) + x, base - 52)]))
    for i in range(9):  # franja do toldo
        pygame.draw.circle(s, (220, 60, 50) if i % 2 else (240, 240, 232), m.p(x - 32 + i * 8, base - 25), m.v(2.2))
    elipse(s, (60, 140, 220), m.ret(x + 30, base - 9, 14, 10), o)  # isopor
    pygame.draw.rect(s, (240, 240, 245), m.ret(x + 30.5, base - 11, 13, 3))


ROUPAS_TORCIDA = [(240, 200, 60), (230, 90, 60), (70, 150, 220), (240, 240, 235), (60, 170, 110), (250, 140, 40),
                  (200, 80, 140), (90, 90, 100)]
PELES_TORCIDA = [(224, 172, 105), (190, 135, 85), (150, 100, 60), (240, 200, 160), (110, 72, 45)]
CABELOS_TORCIDA = [CABELO, (70, 46, 30), (20, 16, 14), (150, 110, 60), (200, 200, 200)]


def _fundo_bairro(w, h):
    """Etapa 2: campinho do bairro à tarde, com alambrado, arquibancada de concreto, vizinhos, bandeirinhas e barraca."""
    mf = Mapa.da_tela(w, h)
    m = mf.vezes(SUPER)
    rnd = random.Random(202)
    proj = (0.45, 0.16)
    base = _grama(mf, w, h, 21, (112, 164, 70), (66, 116, 48), faixas=((238, 242, 238), (255, 255, 255)))
    terra = (150, 118, 80)
    for cx, cy, rx, ry, alfa in ((42, MEIO_Y, 42, 70, 200), (758, MEIO_Y, 42, 70, 200), (400, MEIO_Y, 58, 44, 170),
                                 (222, MEIO_Y + 26, 34, 18, 120), (584, MEIO_Y - 34, 36, 18, 120), (120, 150, 22, 12, 90),
                                 (664, 512, 26, 13, 100), (300, 486, 22, 10, 90), (520, 196, 20, 10, 90)):
        _terra_gasta(base, mf, rnd, cx, cy, rx, ry, terra, alfa)
    for xc in (-80, 880):  # terra e grama rala atrás do alambrado
        for yc in range(120, 600, 140):
            _terra_gasta(base, mf, rnd, xc + rnd.uniform(-16, 16), yc, 46, 44, (140, 122, 86), 110)
    s = _ampliar(base)
    tufos = [(64, 110, 40), (92, 140, 54), (120, 150, 70)]
    for _ in range(150):
        tufo(s, m, rnd.uniform(-133, 933), rnd.uniform(TOPO_HUD, ALTURA), tufos, rnd, rnd.uniform(0.7, 1.2))

    cal = _camada(s, (232, 234, 218))  # linhas de cal desbotadas
    c = CAMPO
    for pontos in ([c.topleft, c.topright, c.bottomright, c.bottomleft, c.topleft], [(c.centerx, c.top), (c.centerx, c.bottom)],
                   [(c.centerx + math.cos(a * math.pi / 18) * 65, c.centery + math.sin(a * math.pi / 18) * 65) for a in range(37)],
                   [(c.left, c.centery - 90), (c.left + 80, c.centery - 90), (c.left + 80, c.centery + 90), (c.left, c.centery + 90)],
                   [(c.right, c.centery - 90), (c.right - 80, c.centery - 90), (c.right - 80, c.centery + 90),
                    (c.right, c.centery + 90)]):
        _linha_cal(cal, m, pontos, rnd, (232, 234, 218), 2.4, (110, 215), 0.05, 1.0)
    pygame.draw.circle(cal, (232, 234, 218, 200), m.p(c.centerx, c.centery), m.v(2.4))
    for _ in range(40):  # cal comida pela chuva em alguns trechos
        x, y = rnd.uniform(0, 800), rnd.uniform(TOPO_HUD, ALTURA)
        pygame.draw.ellipse(cal, (0, 0, 0, 0), m.ret(x, y, rnd.uniform(5, 12), rnd.uniform(3, 6)))
    s.blit(cal, (0, 0))

    sombras = Sombras(s.get_size(), (24, 40, 30), 90)
    _alambrado(s, m, sombras, -16, 1, TOPO_HUD + 14, ALTURA - 4, proj)
    _alambrado(s, m, sombras, 816, -1, TOPO_HUD + 14, ALTURA - 4, proj)
    _trave_ferro(s, m, sombras, 8, 1, proj, rnd)
    _trave_ferro(s, m, sombras, 792, -1, proj, rnd)

    def gente(xs, degraus):
        lista = []
        for i, gx in enumerate(xs):
            lista.append((gx + rnd.uniform(-2, 2), i % degraus, ROUPAS_TORCIDA[(i * 3) % 8], rnd.choice(PELES_TORCIDA),
                          rnd.choice(CABELOS_TORCIDA), "torcendo" if rnd.random() < 0.35 else "sentado"))
        return lista
    bandeirinhas(s, m, [(-130, 70), (-76, 86), (-28, 70)], rnd, [(230, 60, 50), (250, 210, 40), (40, 150, 220), (60, 180, 90),
                                                                (240, 240, 235), (240, 120, 40)])
    arquibancada(s, m, sombras, -128, -32, 200, 3, gente((-120, -104, -88, -72, -56, -116, -96, -80, -60, -44, -110, -90, -66),
                                                          3), proj)
    arvore(s, m, sombras, -96, 300, 28, 21, folhas=((60, 120, 50), (36, 80, 36), (110, 160, 70)), proj=proj)
    barraca(s, m, sombras, -78, 430, proj)
    for i, (dx, pose) in enumerate(((-118, "em_pe"), (-44, "torcendo"))):
        pessoinha(s, m, dx, 470 + i * 4, 30, ROUPAS_TORCIDA[(i + 3) % 8], PELES_TORCIDA[(i + 2) % 5], CABELOS_TORCIDA[i], pose,
                  1, seed=40 + i)
    casa(s, m, sombras, -134, 590, 96, 44, (236, 214, 160), (176, 86, 60), seed=22, proj=proj, porta_cor=(70, 110, 160))

    casa(s, m, sombras, 838, 166, 96, 54, (130, 180, 200), (150, 150, 140), seed=23, proj=proj, caixa_dagua=True,
         porta_cor=(220, 200, 80))
    arvore(s, m, sombras, 900, 262, 26, 24, folhas=((60, 120, 50), (36, 80, 36), (110, 160, 70)), proj=proj)
    for i, dx in enumerate((842, 872)):
        pessoinha(s, m, dx, 290 + i * 6, 30, ROUPAS_TORCIDA[(i + 5) % 8], PELES_TORCIDA[(i + 3) % 5], CABELOS_TORCIDA[(i + 2) % 5],
                  "em_pe", -1, seed=50 + i)
    bandeirinhas(s, m, [(824, 330), (876, 346), (930, 330)], rnd, [(230, 60, 50), (250, 210, 40), (40, 150, 220), (60, 180, 90),
                                                                 (240, 240, 235), (240, 120, 40)])
    arquibancada(s, m, sombras, 834, 930, 560, 3, gente((842, 858, 874, 890, 906, 922, 850, 868, 898, 916, 846, 880, 910), 3), proj)
    sombras.aplicar(s)

    final = reduzir(s, (w, h))
    tarde = brilho_radial(mf.v(760), mf.v(540), (40, 30, 8), 1.2)  # sol da tarde, morno, vindo da esquerda
    final.blit(tarde, tarde.get_rect(center=mf.p(-120, 40)), special_flags=pygame.BLEND_RGB_ADD)
    _vinheta(final, 0.3, (255, 246, 232))
    _grao(final, 24, 232)
    return final


def _torcedores(s, m, rnd, x0, x1, y0, y1, passo_x, passo_y, luz=1.0, sobe=0.0):
    """Torcida densa nas arquibancadas do estádio: cabeças e ombros em fileiras, apagados pela distância e pela noite."""
    camisas = [(250, 215, 40), (250, 215, 40), (0, 150, 60), (245, 245, 245), (40, 80, 200), (220, 60, 50), (240, 140, 30),
               (140, 0, 30), (90, 90, 100)]
    yy = y0
    fileira = 0
    while yy < y1:
        xx = x0 + (passo_x / 2 if fileira % 2 else 0) + rnd.uniform(-1, 1)
        while xx < x1:
            e = rnd.uniform(0.85, 1.1)
            cam = lerp_cor((14, 16, 34), rnd.choice(camisas), 0.55 * luz)
            pele_c = lerp_cor((14, 16, 34), rnd.choice(PELES_TORCIDA), 0.55 * luz)
            cab = lerp_cor((10, 10, 20), rnd.choice(CABELOS_TORCIDA), 0.5 * luz)
            px, py = xx + rnd.uniform(-1, 1), yy + rnd.uniform(-1, 1)
            if rnd.random() < 0.16:  # braços para cima
                for lado in (-1, 1):
                    pygame.draw.line(s, pele_c, m.p(px + lado * 2.4 * e, py), m.p(px + lado * 3.4 * e, py - 7 * e), max(1, round(m.v(1.3))))
            pygame.draw.ellipse(s, cam, m.ret(px - 3.2 * e, py - 1, 6.4 * e, 6 * e))
            pygame.draw.circle(s, pele_c, m.p(px, py - 2.6 * e), m.v(2.2 * e))
            pygame.draw.ellipse(s, cab, m.ret(px - 2.3 * e, py - 5.2 * e, 4.6 * e, 2.6 * e))
            xx += passo_x * rnd.uniform(0.9, 1.1)
        yy += passo_y
        fileira += 1


def _placa_led(w_px, h_px, fase=0):
    """Conteúdo das placas de LED (vertical, lido de baixo para cima), mais comprido que a placa para poder correr."""
    textos = [("DA VÁRZEA À COPA", (255, 220, 40), (0, 96, 44)), ("FUTEBOL", (255, 255, 255), (20, 50, 150)),
              ("★ GOL ★", (20, 30, 60), (250, 210, 30)), ("CRAQUE", (255, 255, 255), (170, 20, 30))]
    pecas = []
    f = fonte("grafite", max(6, round(w_px * 0.55)))
    for i in range(len(textos)):
        msg, cor_t, cor_f = textos[(i + fase) % len(textos)]
        img = f.render(msg, True, cor_t)
        larg = img.get_width() + round(w_px * 2.5)
        peca = pygame.Surface((larg, w_px))
        peca.fill(cor_f)
        peca.blit(img, img.get_rect(center=(larg // 2, w_px // 2 + 1)))
        pecas.append(peca)
    comprimento = sum(p.get_width() for p in pecas)
    tira = pygame.Surface((comprimento, w_px))
    x = 0
    for p in pecas:
        tira.blit(p, (x, 0))
        x += p.get_width()
    for y in range(0, w_px, max(2, round(w_px / 7))):  # linhas de LED
        pygame.draw.line(tira, (0, 0, 0), (0, y), (comprimento, y))
    tira = pygame.transform.rotate(tira, 90)  # de baixo para cima
    return tira


def _fundo_estadio(w, h):
    """Etapa 3: estádio à noite. Gramado listrado, linhas completas, redes, bandeirinhas de escanteio, placas de LED,
    torcida, bancos de reservas e os refletores com halo. Devolve o fundo e onde ficam as placas de LED (para correrem)."""
    mf = Mapa.da_tela(w, h)
    m = mf.vezes(SUPER)
    rnd = random.Random(303)
    proj = (0.3, 0.12)
    base = _grama(mf, w, h, 31, (66, 170, 74), (40, 128, 52), faixas=((214, 222, 214), (255, 255, 255)), irregular=0.45)
    corte = pygame.Surface((w, h))  # listras de corte no outro sentido, bem leves (xadrez de estádio)
    corte.fill((255, 255, 255))
    for i, y in enumerate(range(TOPO_HUD, ALTURA, 65)):
        if i % 2:
            pygame.draw.rect(corte, (243, 246, 243), mf.ret(-133, y, 1067, 65))
    base.blit(corte, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    # arquibancadas atrás dos gols (fora do campo): concreto escuro com a torcida
    for x0, x1 in ((-133, -26), (826, 933)):
        r = mf.ret(x0, 0, x1 - x0, ALTURA)
        pygame.draw.rect(base, (20, 22, 34), r)
        for y in range(TOPO_HUD, ALTURA, 12):
            pygame.draw.line(base, (30, 32, 48), mf.p(x0, y), mf.p(x1, y), max(1, round(mf.v(1.4))))
        _torcedores(base, mf, rnd, x0 + 4, x1 - 6, TOPO_HUD + 12, ALTURA - 4, 7.4, 8.6, 0.78)
    # pista entre o gramado e as placas
    for x0, x1 in ((-26, -2), (802, 826)):
        pygame.draw.rect(base, (56, 74, 60), mf.ret(x0, 0, x1 - x0, ALTURA))
    s = _ampliar(base)

    branco = (240, 244, 240)
    linhas = _camada(s, branco)
    c = CAMPO

    def L(pontos, larg=2.2):
        linha_grossa(linhas, (*branco, 235), m.pts(pontos), m.v(larg))
    L([c.topleft, c.topright, c.bottomright, c.bottomleft, c.topleft])
    L([(c.centerx, c.top), (c.centerx, c.bottom)])
    L(arco_pts(c.centerx, c.centery, 70, 70, 0, 2 * math.pi, 60))
    for lado, gl in ((1, c.left), (-1, c.right)):
        area = [(gl, c.centery - 124), (gl + lado * 116, c.centery - 124), (gl + lado * 116, c.centery + 124), (gl, c.centery + 124)]
        pequena = [(gl, c.centery - 56), (gl + lado * 40, c.centery - 56), (gl + lado * 40, c.centery + 56), (gl, c.centery + 56)]
        L(area)
        L(pequena)
        marca = (gl + lado * 80, c.centery)
        pygame.draw.circle(linhas, (*branco, 235), m.p(*marca), m.v(2.4))
        a = math.acos(36 / 70)  # meia-lua: o pedaço do círculo de 70 em volta da marca que fica fora da área
        if lado == 1:
            L(arco_pts(marca[0], marca[1], 70, 70, -a, a, 24))
        else:
            L(arco_pts(marca[0], marca[1], 70, 70, math.pi - a, math.pi + a, 24))
    pygame.draw.circle(linhas, (*branco, 235), m.p(c.centerx, c.centery), m.v(2.6))
    for cx, cy, a0 in ((c.left, c.top, 0), (c.right, c.top, math.pi / 2), (c.right, c.bottom, math.pi), (c.left, c.bottom, -math.pi / 2)):
        L(arco_pts(cx, cy, 9, 9, a0, a0 + math.pi / 2, 8))
    s.blit(linhas, (0, 0))

    sombras = Sombras(s.get_size(), (10, 30, 20), 80)
    _trave_ferro(s, m, sombras, c.left, 1, proj, rnd, (246, 246, 246), remendos=False, prof=17, alto=24, meia=45, nitida=True)
    _trave_ferro(s, m, sombras, c.right, -1, proj, rnd, (246, 246, 246), remendos=False, prof=17, alto=24, meia=45, nitida=True)
    o = m.v(1)
    for cx, cy in (c.topleft, c.topright, c.bottomleft, c.bottomright):  # bandeirinhas de escanteio
        sombras.poligono(m.pts([(cx, cy), (cx + 1, cy), (cx + 1 + 16 * proj[0], cy + 16 * proj[1]), (cx + 16 * proj[0], cy + 16 * proj[1])]))
        capsula(s, CONTORNO, m.p(cx, cy), m.p(cx, cy - 16), m.v(0.9) + o, m.v(0.9) + o)
        capsula(s, (250, 250, 250), m.p(cx, cy), m.p(cx, cy - 16), m.v(0.9), m.v(0.9))
        lado = 1 if cx < 400 else -1
        poligono(s, (250, 220, 30), m.pts([(cx, cy - 16), (cx + lado * 9, cy - 13), (cx, cy - 10)]), m.v(0.8))
        pygame.draw.polygon(s, (230, 60, 40), m.pts([(cx, cy - 16), (cx + lado * 4.5, cy - 14.5), (cx, cy - 13)]))
    # placas de LED (a moldura; o conteúdo corre a cada quadro) e os bancos de reservas
    placas = []
    for x0 in (-27, 811):
        for y0, y1 in ((TOPO_HUD + 10, 258), (392, ALTURA - 6)):
            r = m.ret(x0, y0, 16, y1 - y0)
            pygame.draw.rect(s, CONTORNO, r.inflate(round(o * 2), round(o * 2)))
            pygame.draw.rect(s, (10, 10, 16), r)
            placas.append(mf.ret(x0 + 1.5, y0 + 1.5, 13, y1 - y0 - 3))
    for lado, x0 in ((1, -52), (-1, 808)):  # bancos de reservas entre as placas, com cobertura de acrílico
        y0, y1, larg = 270, 380, 44
        sombras.poligono(m.pts([(x0, y1), (x0 + larg, y1), (x0 + larg + 8, y1 + 4), (x0 + 8, y1 + 4)]))
        poligono(s, (46, 48, 60), m.pts([(x0, y0), (x0 + larg, y0), (x0 + larg, y1), (x0, y1)]), o)
        parede = x0 if lado == 1 else x0 + larg - 7
        pygame.draw.rect(s, (28, 30, 42), m.ret(parede, y0, 7, y1 - y0))
        cor_time = (236, 236, 236) if lado == 1 else (150, 10, 36)
        for i in range(5):  # assentos e reservas, virados para o campo
            yy = y0 + 16 + i * 20
            sx = x0 + (17 if lado == 1 else larg - 17)
            poligono(s, (70, 74, 92), m.pts([(sx - 6, yy - 9), (sx + 6, yy - 9), (sx + 6, yy + 2), (sx - 6, yy + 2)]), o * 0.6)
            pessoinha(s, m, sx + lado * 1.5, yy + 8, 21, cor_time, PELES_TORCIDA[(i * 2 + lado) % 5], CABELOS_TORCIDA[i % 5],
                      "sentado", lado, calca=(30, 30, 40) if lado == 1 else (236, 236, 236), seed=i)
        cobertura = _camada(s, (170, 200, 230))
        r = m.ret(x0 - 2, y0 - 5, larg + 4, y1 - y0 + 9)
        pygame.draw.rect(cobertura, (150, 190, 230, 70), r, border_radius=round(m.v(11)))
        pygame.draw.rect(cobertura, (226, 240, 252, 190), r, max(1, round(m.v(1.4))), border_radius=round(m.v(11)))
        brilho_x = x0 + (6 if lado == 1 else larg - 6)
        pygame.draw.line(cobertura, (240, 248, 255, 120), m.p(brilho_x, y0 + 6), m.p(brilho_x, y1 - 26), max(1, round(m.v(2))))
        s.blit(cobertura, (0, 0))
    # torres dos refletores nas pontas
    torres = [(-112, 70), (-112, 580), (912, 70), (912, 580)]
    for tx, ty in torres:
        poligono(s, (40, 42, 56), m.pts([(tx - 16, ty - 10), (tx + 16, ty - 10), (tx + 16, ty + 10), (tx - 16, ty + 10)]), o)
        for i in range(4):
            for j in range(2):
                pygame.draw.circle(s, (236, 236, 220), m.p(tx - 11 + i * 7.3, ty - 4.5 + j * 9), m.v(2.6))
    sombras.aplicar(s)

    final = reduzir(s, (w, h))
    noite = pygame.Surface((w, h))  # noite: tudo azulado e escuro; o gramado iluminado pelos refletores
    noite.fill((84, 94, 140))
    luz = pygame.Surface((w, h))
    luz.fill((0, 0, 0))
    for tx, ty in torres:
        g = brilho_radial(mf.v(600), mf.v(430), (92, 90, 64), 1.15)
        luz.blit(g, g.get_rect(center=mf.p(tx * 0.5 + 400 * 0.5, ty * 0.55 + MEIO_Y * 0.45)), special_flags=pygame.BLEND_RGB_ADD)
    g = brilho_radial(mf.v(520), mf.v(330), (40, 40, 30), 1.0)
    luz.blit(g, g.get_rect(center=mf.p(400, MEIO_Y)), special_flags=pygame.BLEND_RGB_ADD)
    for x0, x1 in ((-133, -26), (826, 933)):  # a torcida fica mais no escuro
        pygame.draw.rect(luz, (40, 38, 34), mf.ret(x0, 0, x1 - x0, ALTURA))
    for x in (-19, 819):  # a luz das placas de LED no chão
        for y0, y1 in ((TOPO_HUD + 10, 258), (392, ALTURA - 6)):
            g = brilho_radial(mf.v(30), mf.v((y1 - y0) * 0.62), (70, 76, 70), 1.2)
            luz.blit(g, g.get_rect(center=mf.p(x, (y0 + y1) / 2)), special_flags=pygame.BLEND_RGB_ADD)
    noite.blit(luz, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    final.blit(noite, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    for tx, ty in torres:  # halo dos refletores
        for raio, cor in ((70, (60, 58, 46)), (30, (180, 176, 140)), (14, (255, 250, 220))):
            g = brilho_radial(mf.v(raio), mf.v(raio), cor, 1.4)
            final.blit(g, g.get_rect(center=mf.p(tx, ty)), special_flags=pygame.BLEND_RGB_ADD)
    _vinheta(final, 0.34, (230, 236, 255))
    _grao(final, 34, 238)
    return final, placas, [mf.p(tx, ty) for tx, ty in torres]


# ---------------------------------------------------------------- jogadores
# Os jogadores são montados sobre um esqueleto (quadril, ombros, cabeça, pés e mãos), em unidades de um jogador de
# 63 de altura, com os pés em (0, 0) e virado para a direita. Joelhos e cotovelos saem por cinemática inversa.
# Cada quadro é desenhado uma vez, com supersampling, já virado para cada lado (a luz continua vindo da esquerda).
PELES = [(224, 172, 105), (190, 135, 85), (150, 100, 60), (240, 200, 160), (110, 72, 45)]


def _ik(a, b, l1, l2, dobra):
    """Onde fica o joelho (ou o cotovelo) entre a e b, dobrado para o lado dobra (vetor)."""
    (ax, ay), (bx, by) = a, b
    dist = math.hypot(bx - ax, by - ay) or 1
    ux, uy = (bx - ax) / dist, (by - ay) / dist
    d = min(dist, l1 + l2 - 0.01)
    p = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, l1 * l1 - p * p))
    nx, ny = -uy, ux
    if nx * dobra[0] + ny * dobra[1] < 0:
        nx, ny = -nx, -ny
    return ax + ux * p + nx * h, ay + uy * p + ny * h


def _membro(s, segmentos, cores, o):
    """Braço ou perna em segmentos [(a, b, raio a, raio b)]: contorno por fora, sombra e luz do lado da luz."""
    base, sombra, luz = cores
    dx, dy = LUZ
    for a, b, ra, rb in segmentos:
        capsula(s, CONTORNO, a, b, ra + o, rb + o)
    for a, b, ra, rb in segmentos:
        capsula(s, sombra, a, b, ra, rb)
    for k, raio, cor in ((0.28, 0.74, base), (0.55, 0.22, luz)):
        for a, b, ra, rb in segmentos:
            capsula(s, cor, (a[0] + dx * ra * k, a[1] + dy * ra * k), (b[0] + dx * rb * k, b[1] + dy * rb * k), ra * raio, rb * raio)


def _faixa(s, cor, a, b, ra, rb, t0, t1, encolher=1.0, ponta=True):
    """Faixa que veste o membro entre t0 e t1 (0 em a, 1 em b): meia, manga, barra do calção."""
    (ax, ay), (bx, by) = a, b
    d = math.hypot(bx - ax, by - ay) or 1
    nx, ny = -(by - ay) / d, (bx - ax) / d
    pts = []
    for t, lado in ((t0, 1), (t1, 1), (t1, -1), (t0, -1)):
        r = lerp(ra, rb, t) * encolher
        cx, cy = lerp(ax, bx, t), lerp(ay, by, t)
        pts.append((cx + nx * r * lado, cy + ny * r * lado))
    pygame.draw.polygon(s, cor, pts)
    if ponta:
        pygame.draw.circle(s, cor, (lerp(ax, bx, t0), lerp(ay, by, t0)), lerp(ra, rb, t0) * encolher)


def _volume(s, cor, pts, o, centro=None, desloc=1.0):
    """Polígono com contorno, sombra embaixo à direita e a cor base deslocada para a luz."""
    base, sombra, luz = cor
    poligono(s, sombra, pts, o)
    cx = sum(p[0] for p in pts) / len(pts) if centro is None else centro[0]
    cy = sum(p[1] for p in pts) / len(pts) if centro is None else centro[1]
    k = 0.86
    pygame.draw.polygon(s, base, [(cx + (x - cx) * k + LUZ[0] * o * desloc, cy + (y - cy) * k + LUZ[1] * o * desloc) for x, y in pts])


def pose_jogador(tipo, i=0):
    """Juntas do jogador (unidades de 63 de altura, pés em y=0, virado para a direita).

    tipo: parado (4 quadros, respiração), corrida (8 quadros), tonto (2), comemora (2), caindo (1), guarda (6, de frente)."""
    if tipo == "parado":
        b = (1 - math.cos(2 * math.pi * i / 4)) / 2
        return {"quadril": (0, -20.5), "ombro": (0.3, -38.6 - b * 0.7), "cabeca": (0.8, -51.4 - b * 0.8),
                "pes": [(-3.4, -3.2), (3.8, -3.2)], "maos": [(-7.6, -23.4 - b * 0.4), (8.2, -23.2 - b * 0.4)]}
    if tipo == "corrida":
        f = 2 * math.pi * i / 8
        sobe = 1.7 * abs(math.sin(f))
        pes, maos = [], []
        for psi in (f + math.pi, f):  # perna de trás, perna da frente (a da frente toca a bola em f = 0)
            pes.append((6.6 * math.cos(psi), -3.2 - 5.4 * max(0.0, -math.sin(psi)) - sobe * 0.15))
        ombro = (2.4, -37.8 - sobe)
        for psi in (f, f + math.pi):  # cada braço vai ao contrário da perna do mesmo lado
            frente = -math.cos(psi)
            maos.append((ombro[0] + 6.4 * frente, ombro[1] + 13.5 - 3.6 * max(0.0, frente)))
        return {"quadril": (0.4, -20.2 - sobe), "ombro": ombro, "cabeca": (3.4, -50.4 - sobe), "pes": pes, "maos": maos,
                "inclina_pe": [0.5 * max(0.0, math.sin(f + math.pi)), 0.5 * max(0.0, math.sin(f))]}
    if tipo == "tonto":
        g = 0.9 if i else -0.9
        return {"quadril": (g * 0.4, -20.2), "ombro": (g, -38.4), "cabeca": (g * 1.6 + 0.5, -51), "pes": [(-4.4, -3.2), (4.2, -3.2)],
                "maos": [(-8.6 + g * 0.5, -22.6), (4.2 + g * 1.6, -60.5)], "rosto": "tonto"}
    if tipo == "comemora":
        j = 6.5 if i else 4.0
        return {"quadril": (0, -20.8 - j), "ombro": (0.4, -39.2 - j), "cabeca": (1, -52 - j), "pes": [(-5, -6.2 - j), (2.6, -8 - j)],
                "maos": [(-14, -48.5 - j - i), (15, -50 - j + i)], "rosto": "grito", "joelho_tras": True}
    if tipo == "caindo":
        return {"quadril": (0, -20.5), "ombro": (-1.5, -38.4), "cabeca": (-2, -51), "pes": [(-2, -3.2), (7.5, -9)],
                "maos": [(-11, -47), (9, -50)], "rosto": "dor"}
    if tipo == "virando":  # de frente por um instante, na hora de trocar de lado
        return {"quadril": (0, -20.4), "ombro": (0, -38.2), "cabeca": (0, -51), "pes": [(-4.8, -3.2), (5.2, -4.6)],
                "maos": [(-10.4, -25.5), (10.2, -27)], "frente": True}
    if tipo == "guarda":  # de frente, braços abertos, saltitando de um lado para o outro
        f = 2 * math.pi * i / 6
        sobe = 0.9 * abs(math.sin(f))
        return {"quadril": (0, -20.6 - sobe), "ombro": (0, -38.6 - sobe), "cabeca": (0, -51.2 - sobe),
                "pes": [(-6.4 - 1.3 * math.sin(f), -3.2 - 1.6 * max(0.0, math.sin(f))),
                        (6.4 - 1.3 * math.sin(f), -3.2 - 1.6 * max(0.0, -math.sin(f)))],
                "maos": [(-12.6, -27.5 - sobe + math.sin(f) * 0.8), (12.6, -27.5 - sobe - math.sin(f) * 0.8)], "frente": True}
    raise ValueError(tipo)


def _cabelo(s, q, e, o, ap, cx, cy, d, frente, camada):
    """Penteado. camada 'atras' (volume atrás da cabeça) ou 'frente' (por cima da cabeça)."""
    estilo = ap.get("penteado", "curto")
    cor = ap.get("cabelo", CABELO)
    cb, cs, cl = tons(cor, 0.6, 0.32)
    rx, ry = 10.0, 9.7

    def ponto(ang, folga_x=1.0, folga_y=1.2):  # ang em graus; 0 = para a frente (direção do olhar), -90 = para cima
        a = math.radians(ang)
        return (cx + math.cos(a) * (rx + folga_x), cy + math.sin(a) * (ry + folga_y))

    if camada == "atras":
        if estilo == "black":
            centro = (cx - (0 if frente else 1.8), cy - 3.4)
            elipse(s, cs, pygame.Rect(0, 0, 0, 0).move(*q(0, 0)) if False else _ret(q, e, centro[0] - 12.8, centro[1] - 11.6, 25.6, 23), o)
            pygame.draw.ellipse(s, cb, _ret(q, e, centro[0] - 11.8 + LUZ[0], centro[1] - 11 + LUZ[1], 23, 20.5))
        elif estilo == "coque":
            elipse(s, cb, _ret(q, e, cx - (0 if frente else 9.5) - 4, cy - 12.5 - 3.6, 8, 7.2), o)
        return
    if estilo == "careca":
        pygame.draw.ellipse(s, (255, 255, 255), _ret(q, e, cx - 4 - (0 if frente else 1.5), cy - 8.6, 5.5, 2.6))
        return
    if frente:
        topo = [ponto(a, 0.9, 1.1) for a in range(-10, -171, -16)] + [ponto(-180, 0.9, 0.2)]
        linha = [(cx - 9.6, cy - 2.6), (cx - 5, cy - 5.6), (cx, cy - 6.2), (cx + 5, cy - 5.6), (cx + 9.6, cy - 2.6)]
    else:
        topo = [ponto(a) for a in range(-18, -225, -14)]
        linha = [(cx - 5.6, cy + 0.4), (cx - 3.6, cy - 4), (cx + 1, cy - 5.6), (cx + 5.5, cy - 5.4), (cx + 9.6, cy - 4)]
    if estilo == "franja":  # o protagonista: franja em mechas, como na capa
        linha = ([(cx - 5.6, cy + 0.4), (cx - 3.2, cy - 3.6), (cx - 1, cy - 2.6), (cx + 1.6, cy - 5.6), (cx + 3.6, cy - 3.2),
                  (cx + 6, cy - 6), (cx + 8, cy - 3.6), (cx + 10.4, cy - 5)] if not frente else
                 [(cx - 9.6, cy - 2.6), (cx - 6, cy - 4.6), (cx - 4, cy - 2.8), (cx - 1.5, cy - 5.8), (cx + 1, cy - 3.4),
                  (cx + 3.5, cy - 6), (cx + 6, cy - 3.6), (cx + 9.6, cy - 2.6)])
    pts = [q(x, y) for x, y in topo + linha]
    if estilo == "raspado":
        cor_r = lerp_cor(cor, ap["pele"], 0.45)
        pygame.draw.polygon(s, cor_r, [q(x, y) for x, y in [ponto(a, 0.3, 0.4) for a in range(-14, -215, -14)] + linha])
        return
    if estilo == "moicano":
        lado_r = lerp_cor(cor, ap["pele"], 0.55)
        pygame.draw.polygon(s, lado_r, [q(x, y) for x, y in [ponto(a, 0.3, 0.4) for a in range(-14, -215, -14)] + linha])
        crista = [ponto(a, 1.0, 3.8) for a in range(-40, -151, -12)] + [ponto(a, 0.2, 0.0) for a in range(-150, -39, 12)]
        if frente:
            crista = [(cx - 2.6, cy - 9.2), (cx - 2, cy - 13.6), (cx + 2, cy - 13.6), (cx + 2.6, cy - 9.2)]
        poligono(s, cb, [q(x, y) for x, y in crista], o)
        return
    poligono(s, cs, pts, o)
    k = 0.84  # volume: a cor base deslocada para a luz, a sombra embaixo
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    pygame.draw.polygon(s, cb, [(mx + (x - mx) * k + LUZ[0] * o, my + (y - my) * k + LUZ[1] * o) for x, y in pts])
    brilho = [ponto(a, -1.2, -1.6) for a in (range(-110, -151, -10) if not frente else range(-120, -159, -9))]
    if len(brilho) > 1:
        pygame.draw.lines(s, cl, False, [q(x, y) for x, y in brilho], max(1, round(1.3 * e)))
    if estilo == "faixa":
        faixa_c = ap.get("faixa", (240, 240, 240))
        band = ([(cx - 9.8, cy - 1.8), (cx - 3, cy - 4.8), (cx + 4, cy - 5.2), (cx + 10, cy - 3.2)] if not frente else
                [(cx - 9.9, cy - 3), (cx - 4, cy - 5.6), (cx + 4, cy - 5.6), (cx + 9.9, cy - 3)])
        linha_grossa(s, CONTORNO, [q(x, y) for x, y in band], 3.4 * e + o * 2)
        linha_grossa(s, faixa_c, [q(x, y) for x, y in band], 3.4 * e)
        linha_grossa(s, tons(faixa_c)[2], [q(x, y - 0.8) for x, y in band], 1.0 * e)


def _ret(q, e, x, y, w, h):
    """Retângulo em unidades do jogador, já convertido (q devolve o canto; o tamanho vem de e, sem espelhar)."""
    x0, y0 = q(x, y)
    x1, y1 = q(x + w, y + h)
    return pygame.Rect(round(min(x0, x1)), round(min(y0, y1)), max(1, round(abs(x1 - x0))), max(1, round(abs(y1 - y0))))


def _rosto(s, q, e, o, ap, cx, cy, d, frente, humor):
    """Olhos, sobrancelhas, nariz, boca e bochechas."""
    pele = ap["pele"]
    pb, ps, pl = tons(pele, 0.72, 0.35)
    tinta = CONTORNO
    larg = max(1, round(1.2 * e))
    if frente:
        olhos = [(cx - 3.8, cy + 0.8), (cx + 3.8, cy + 0.8)]
        boca = (cx, cy + 5.6)
    else:
        olhos = [(cx + 0.8, cy + 0.9), (cx + 6.6, cy + 0.6)]
        boca = (cx + 5, cy + 5.6)
    olhar = 0.75 if not frente else 0.9  # pupila puxada para onde ele olha
    for j, (ox, oy) in enumerate(olhos):
        if humor in ("grito",):  # olhos fechados de alegria
            pygame.draw.arc(s, tinta, _ret(q, e, ox - 2, oy - 1.2, 4, 3.4), math.pi * 0.05, math.pi * 0.95, larg)
            continue
        if humor == "tonto":  # olhos em espiral (um X pequeno)
            for a, b2 in (((-1.5, -1.5), (1.5, 1.5)), ((-1.5, 1.5), (1.5, -1.5))):
                pygame.draw.line(s, tinta, q(ox + a[0], oy + a[1]), q(ox + b2[0], oy + b2[1]), larg)
            continue
        if humor == "dor":  # olhos apertados
            pygame.draw.lines(s, tinta, False, [q(ox - 1.6, oy - 1.4), q(ox + 1.2, oy), q(ox - 1.6, oy + 1.4)], larg)
            continue
        branco = _ret(q, e, ox - 1.55, oy - 1.9, 3.1, 3.8)
        pygame.draw.ellipse(s, tinta, branco.inflate(round(o * 0.9), round(o * 0.9)))
        pygame.draw.ellipse(s, (252, 250, 245), branco)
        pygame.draw.circle(s, (30, 24, 26), q(ox + olhar, oy + 0.35), 1.15 * e)
        pygame.draw.circle(s, (255, 255, 255), q(ox + olhar - 0.45, oy - 0.25), 0.4 * e)
    # sobrancelhas
    bravo = humor in ("bravo", "furioso")
    grossa = max(1, round((1.6 if humor == "furioso" else 1.25) * e))
    cor_s = lerp_cor(ap.get("cabelo", CABELO), (20, 14, 12), 0.3) if ap.get("penteado") != "careca" else ps
    for j, (ox, oy) in enumerate(olhos):
        dentro = 1 if (ox > cx if frente else j == 0) else -1  # o lado do nariz
        if frente:
            dentro = -1 if ox < cx else 1
            dentro = -dentro
        y_fora, y_dentro = oy - 3.2, oy - 3.2
        if bravo:
            y_dentro += 1.3 if humor == "bravo" else 1.8
            y_fora -= 0.4
        elif humor in ("grito", "feliz"):
            y_fora += 0.2
            y_dentro -= 0.6
        elif humor == "focado":
            y_dentro += 0.5
        x_dentro = ox + dentro * 1.9 if frente else ox + (1.9 if j == 0 else -1.9) * -1
        x_fora = ox - dentro * 1.9 if frente else ox + (-1.9 if j == 0 else 1.9) * -1
        if not frente:  # de perfil, o lado do nariz é a direita do olho de trás e a esquerda do olho da frente
            x_dentro, x_fora = (ox + 1.9, ox - 1.9) if j == 0 else (ox - 1.9, ox + 1.9)
        pygame.draw.line(s, cor_s, q(x_fora, y_fora), q(x_dentro, y_dentro), grossa)
    if ap.get("barba"):  # barba rala no queixo e na mandíbula
        barba = ([(cx - 8.6, cy + 1.2), (cx - 6.4, cy + 6.6), (cx, cy + 9.6), (cx + 6.4, cy + 6.6), (cx + 8.6, cy + 1.2),
                  (cx + 5, cy + 4.6), (cx, cy + 7.2), (cx - 5, cy + 4.6)] if frente else
                 [(cx - 5.6, cy + 1.6), (cx - 2.4, cy + 7.6), (cx + 3.8, cy + 9.6), (cx + 8.8, cy + 6.8), (cx + 8.4, cy + 4.6),
                  (cx + 3.6, cy + 6.8), (cx - 1.4, cy + 4.6)])
        pygame.draw.polygon(s, lerp_cor(pele, ap.get("cabelo", CABELO), 0.4), [q(x, y) for x, y in barba])
    # nariz
    if frente:
        pygame.draw.arc(s, ps, _ret(q, e, cx - 1.3, cy + 1.8, 2.6, 2.2), math.pi * 1.1, math.pi * 1.9, max(1, round(e)))
    else:
        nariz = q(cx + 9.6, cy + 2.6)
        pygame.draw.circle(s, tinta, nariz, 1.55 * e + o * 0.7)
        pygame.draw.circle(s, pb, nariz, 1.55 * e)
        pygame.draw.circle(s, pb, q(cx + 8.4, cy + 2.4), 1.6 * e)
    # bochechas
    for ox, oy in olhos:
        bx = ox + (0 if frente else -0.6)
        cor_b = lerp_cor(pele, (235, 110, 90), 0.28)
        pygame.draw.ellipse(s, cor_b, _ret(q, e, bx - 1.8, oy + 2.6, 3.6, 1.8))
    # boca
    bx, by = boca
    if humor in ("grito", "feliz"):
        aberta = 1.0 if humor == "grito" else 0.7
        pts = [(bx - 3 * aberta, by - 1), (bx + 3 * aberta, by - 1), (bx + 2 * aberta, by + 1.8 * aberta),
               (bx - 2 * aberta, by + 1.8 * aberta)]
        poligono(s, (120, 22, 30), [q(x, y) for x, y in pts], o * 0.6)
        pygame.draw.polygon(s, (252, 250, 245), [q(bx - 2.6 * aberta, by - 0.9), q(bx + 2.6 * aberta, by - 0.9),
                                                 q(bx + 2.3 * aberta, by - 0.1), q(bx - 2.3 * aberta, by - 0.1)])
    elif humor == "dor":
        elipse(s, (120, 22, 30), _ret(q, e, bx - 1.4, by - 1.2, 2.8, 2.8), o * 0.6)
    elif humor == "tonto":
        pygame.draw.lines(s, tinta, False, [q(bx - 2.4, by), q(bx - 1.2, by - 0.8), q(bx, by), q(bx + 1.2, by - 0.8), q(bx + 2.4, by)],
                          larg)
    elif humor in ("bravo", "furioso"):
        if humor == "furioso":  # dentes cerrados
            r = _ret(q, e, bx - 2.4, by - 1, 4.8, 2.2)
            pygame.draw.rect(s, tinta, r.inflate(round(o), round(o)))
            pygame.draw.rect(s, (245, 242, 235), r)
            pygame.draw.line(s, (150, 140, 130), q(bx - 2.2, by + 0.1), q(bx + 2.2, by + 0.1), max(1, round(0.5 * e)))
        else:
            pygame.draw.arc(s, tinta, _ret(q, e, bx - 2.2, by - 0.2, 4.4, 2.6), math.pi * 0.15, math.pi * 0.85, larg)
    else:  # focado: meio sorriso de lado
        pygame.draw.lines(s, tinta, False, [q(bx - 2.2, by - 0.2), q(bx + 0.4, by + 0.5), q(bx + 2.4, by - 0.7)], larg)


def _pe(s, q, e, o, ap, tornozelo, inclina, frente, cor_pe):
    """Chuteira (ou pé descalço) no tornozelo, apontando para a frente."""
    ax, ay = tornozelo
    descalco = cor_pe is None
    if frente:
        pts = [(ax - 2.6, ay - 0.8), (ax + 2.6, ay - 0.8), (ax + 3.2, ay + 2.8), (ax + 1.8, ay + 3.4), (ax - 1.8, ay + 3.4),
               (ax - 3.2, ay + 2.8)]
    else:
        c, sn = math.cos(inclina), math.sin(inclina)
        bruto = [(-2.8, -1.0), (1.0, -1.6), (4.6, 0.6), (5.8, 2.4), (5.2, 3.4), (-3.0, 3.4)]
        pts = [(ax + x * c - y * sn * 0.6, ay + x * sn * 0.6 + y * c) for x, y in bruto]
    cores = tons(ap["pele"], 0.72, 0.35) if descalco else tons(cor_pe, 0.55, 0.45)
    poligono(s, cores[0], [q(x, y) for x, y in pts], o)
    if descalco:  # dedos
        if not frente:
            for i in range(3):
                pygame.draw.line(s, cores[1], q(pts[3][0] - 1.4 - i * 1.2, pts[3][1] - 0.2), q(pts[3][0] - 1.4 - i * 1.2, pts[3][1] + 0.9),
                                 max(1, round(0.6 * e)))
        return
    sola = [pts[-1], pts[-2], (pts[-2][0], pts[-2][1] - 1.0), (pts[-1][0], pts[-1][1] - 1.0)] if not frente else \
        [pts[3], pts[4], (pts[4][0], pts[4][1] - 1), (pts[3][0], pts[3][1] - 1)]
    pygame.draw.polygon(s, cores[1], [q(x, y) for x, y in sola])
    if not frente:  # brilho e cadarço
        pygame.draw.line(s, cores[2], q(pts[0][0] + 0.6, pts[0][1] + 0.9), q(pts[2][0] - 0.8, pts[2][1] - 0.2), max(1, round(0.9 * e)))
        for i in range(2):
            pygame.draw.line(s, (240, 240, 240), q(ax + 0.6 + i * 1.4, ay - 0.6 + i * 0.5), q(ax + 1.4 + i * 1.4, ay + 0.8 + i * 0.5),
                             max(1, round(0.6 * e)))


def desenhar_jogador(s, ap, pose, origem, e, d=1):
    """Desenha o jogador na superfície s. origem: pixel dos pés; e: pixels por unidade; d: 1 direita, -1 esquerda."""
    ox, oy = origem
    frente = pose.get("frente", False)
    w = ap.get("porte", 1.0)

    def q(x, y):
        return (ox + d * x * e, oy + y * e)
    o = 1.15 * e * ap.get("contorno", 1.0)
    pele = tons(ap["pele"], 0.72, 0.35)
    pele_tras = tons(lerp_cor(ap["pele"], (60, 40, 50), 0.22), 0.72, 0.3)
    camisa = tons(ap["camisa"])
    camisa_tras = tons(lerp_cor(ap["camisa"], (30, 20, 40), 0.25))
    calcao = tons(ap["calcao"])
    meia = ap.get("meia")
    cor_pe = None if ap.get("pe") == PELE or ap.get("descalco") else ap.get("pe")
    hx, hy = pose["quadril"]
    sx, sy = pose["ombro"]
    cx, cy = pose["cabeca"]
    humor = pose.get("rosto") or ap.get("humor", "focado")

    if frente:
        quadris = [(hx - 3.6 * w, hy), (hx + 3.6 * w, hy)]
        ombros = [(sx - 7.6 * w, sy + 0.8), (sx + 7.6 * w, sy + 0.8)]
    else:
        quadris = [(hx - 1.6 * w, hy - 0.3), (hx + 2.0 * w, hy)]
        ombros = [(sx - 3.2 * w, sy + 0.9), (sx + 3.8 * w, sy + 0.6)]
    l_coxa, l_canela, l_braco, l_ante = 9.0, 8.8, 8.0, 7.4
    r_coxa, r_canela = 3.3 * (0.86 + 0.14 * w), 2.6 * (0.86 + 0.14 * w)
    r_braco, r_ante = 2.3 * (0.86 + 0.14 * w), 1.9 * (0.86 + 0.14 * w)

    def perna(i, cores):
        quadril, tornozelo = quadris[i], pose["pes"][i]
        dobra = (-1, 0) if pose.get("joelho_tras") else ((1 if i else -1, 0.35) if frente else (1, 0))
        joelho = _ik(quadril, tornozelo, l_coxa, l_canela, dobra)
        a, b, c = q(*quadril), q(*joelho), q(*tornozelo)
        _membro(s, [(a, b, r_coxa * e, r_canela * 1.08 * e), (b, c, r_canela * 1.08 * e, r_canela * 0.82 * e)], cores, o)
        if meia:
            mb, ms, ml = tons(meia)
            _faixa(s, CONTORNO, b, c, r_canela * 1.08 * e + o, r_canela * 0.82 * e + o, 0.38, 1.0)
            _faixa(s, ms if i == 0 and not frente else mb, b, c, r_canela * 1.08 * e, r_canela * 0.82 * e, 0.4, 1.0)
            _faixa(s, ml, b, c, r_canela * 0.5 * e, r_canela * 0.4 * e, 0.45, 0.95)
        inclina = pose.get("inclina_pe", [0, 0])[i]
        _pe(s, q, e, o, ap, tornozelo, inclina, frente, cor_pe if i or frente else (lerp_cor(cor_pe, (20, 10, 20), 0.2) if cor_pe else None))
        return joelho

    def braco(i, cores, manga):
        ombro, mao = ombros[i], pose["maos"][i]
        dobra = (-1, 0.4) if not frente else ((-1 if i == 0 else 1), 0.6)
        cotovelo = _ik(ombro, mao, l_braco, l_ante, dobra)
        a, b, c = q(*ombro), q(*cotovelo), q(*mao)
        _membro(s, [(a, b, r_braco * e, r_ante * e), (b, c, r_ante * e, r_ante * 0.9 * e)], cores, o)
        # manga curta da camisa
        mb, ms, ml = manga
        _faixa(s, CONTORNO, a, b, r_braco * 1.5 * e + o, r_braco * 1.35 * e + o, 0, 0.55)
        _faixa(s, ms, a, b, r_braco * 1.5 * e, r_braco * 1.35 * e, 0, 0.55)
        _faixa(s, mb, (a[0] + LUZ[0] * e * 0.6, a[1] + LUZ[1] * e * 0.6), b, r_braco * 1.05 * e, r_braco * 0.95 * e, 0, 0.5)
        if ap.get("bracadeira") and i == 1:
            _faixa(s, CONTORNO, a, b, r_braco * 1.55 * e + o * 0.6, r_braco * 1.4 * e + o * 0.6, 0.2, 0.5, ponta=False)
            _faixa(s, (250, 210, 30), a, b, r_braco * 1.55 * e, r_braco * 1.4 * e, 0.24, 0.46, ponta=False)
        # mão
        pygame.draw.circle(s, CONTORNO, c, 2.0 * e + o)
        pygame.draw.circle(s, cores[1], c, 2.0 * e)
        pygame.draw.circle(s, cores[0], (c[0] + LUZ[0] * e * 0.5, c[1] + LUZ[1] * e * 0.5), 1.45 * e)

    # de trás para a frente
    if not frente:
        braco(0, pele_tras, camisa_tras)
    _cabelo(s, q, e, o, ap, cx, cy, d, frente, "atras")
    perna(0, pele_tras if not frente else pele)
    perna(1, pele)
    # calção
    calcao_pts = ([(hx - 6.0 * w, hy - 4.2), (hx + 6.0 * w, hy - 4.2), (hx + 6.6 * w, hy + 4.4), (hx + 0.8, hy + 4.8),
                   (hx, hy + 2.2), (hx - 0.8, hy + 4.8), (hx - 6.6 * w, hy + 4.4)] if frente else
                  [(hx - 5.2 * w, hy - 4.2), (hx + 5.6 * w, hy - 4.2), (hx + 6.2 * w, hy + 3.4), (hx + 3.4 * w, hy + 4.4),
                   (hx - 4.4 * w, hy + 4.2), (hx - 5.8 * w, hy + 3.0)])
    _volume(s, calcao, [q(x, y) for x, y in calcao_pts], o)
    if not frente:  # barra das pernas do calção, para mostrar a passada
        for i in (0, 1):
            joelho = _ik(quadris[i], pose["pes"][i], l_coxa, l_canela, (-1, 0) if pose.get("joelho_tras") else (1, 0))
            a, b = q(*quadris[i]), q(*joelho)
            _faixa(s, CONTORNO, a, b, r_coxa * 1.32 * e + o, r_coxa * 1.25 * e + o, 0, 0.5)
            _faixa(s, calcao[1] if i == 0 else calcao[0], a, b, r_coxa * 1.32 * e, r_coxa * 1.25 * e, 0, 0.5)
    # camisa
    if frente:
        tronco = [(sx - 9.4 * w, sy - 0.4), (sx + 9.4 * w, sy - 0.4), (sx + 8.6 * w, sy + 7), (hx + 7.2 * w, hy - 3.4),
                  (hx + 6.8 * w, hy - 1.8), (hx - 6.8 * w, hy - 1.8), (hx - 7.2 * w, hy - 3.4), (sx - 8.6 * w, sy + 7)]
    else:
        tronco = [(sx - 6.0 * w, sy - 0.4), (sx + 5.4 * w, sy - 0.8), (sx + 6.9 * w, sy + 5.6), (hx + 6.2 * w, hy - 3.6),
                  (hx + 5.8 * w, hy - 1.8), (hx - 5.4 * w, hy - 1.8), (hx - 6.0 * w, hy - 4), (sx - 6.8 * w, sy + 6.4)]
    _volume(s, camisa, [q(x, y) for x, y in tronco], o)
    if ap.get("listra"):  # listra vertical do uniforme
        lx = sx + (0 if frente else 1.6)
        lb, ls, ll = tons(ap["listra"])
        pygame.draw.polygon(s, lb, [q(lx - 1.7, sy - 0.2), q(lx + 1.7, sy - 0.2), q(hx + 1.7 + (lx - sx), hy - 2),
                                    q(hx - 1.7 + (lx - sx), hy - 2)])
        pygame.draw.line(s, ls, q(lx + 1.2, sy + 1), q(hx + 1.2 + (lx - sx), hy - 2.4), max(1, round(0.8 * e)))
    if ap.get("numero"):
        f = pygame.font.Font(None, max(8, round(9.5 * e)))
        num = f.render(ap["numero"], True, ap.get("gola", VERDE))
        s.blit(num, num.get_rect(center=q(sx + (0 if frente else 1.4), sy + 9)))
    # gola
    gola_c = ap.get("gola")
    gx = sx + (0 if frente else 1.2)
    if gola_c:
        pygame.draw.polygon(s, gola_c, [q(gx - 3.2, sy - 0.4), q(gx + 3.2, sy - 0.4), q(gx, sy + 3.4)])
        pygame.draw.lines(s, tons(gola_c)[1], False, [q(gx - 3.2, sy - 0.4), q(gx, sy + 3.4), q(gx + 3.2, sy - 0.4)], max(1, round(0.8 * e)))
    else:
        pygame.draw.arc(s, camisa[1], _ret(q, e, gx - 3.4, sy - 2.2, 6.8, 4.4), math.pi * 1.05, math.pi * 1.95, max(1, round(1.2 * e)))
    if frente:  # braços dos dois lados
        braco(0, pele, camisa)
    braco(1, pele, camisa)
    # pescoço e cabeça
    capsula(s, CONTORNO, q(gx, sy + 0.5), q(cx - (0 if frente else 1.2), cy + 6.5), 2.6 * e + o, 2.6 * e + o)
    capsula(s, pele[1], q(gx, sy + 0.5), q(cx - (0 if frente else 1.2), cy + 6.5), 2.6 * e, 2.6 * e)
    if not frente:  # orelha
        orelha = _ret(q, e, cx - 7.2, cy - 1.4, 3.4, 4.6)
        elipse(s, pele[0], orelha, o)
        pygame.draw.ellipse(s, pele[1], orelha.inflate(-round(e * 1.4), -round(e * 1.6)))
    else:
        for lado in (-1, 1):
            orelha = _ret(q, e, cx + lado * 10 - 1.7, cy - 1.2, 3.4, 4.4)
            elipse(s, pele[0], orelha, o)
    cabeca = _ret(q, e, cx - 10, cy - 9.7, 20, 19.4) if not frente else _ret(q, e, cx - 9.8, cy - 9.7, 19.6, 19.4)
    elipse(s, pele[1], cabeca, o)
    luz_cab = cabeca.inflate(-round(e * 2.2), -round(e * 2.4)).move(round(LUZ[0] * e * 1.1), round(LUZ[1] * e * 1.1))
    pygame.draw.ellipse(s, pele[0], luz_cab)
    pygame.draw.ellipse(s, pele[2], _ret(q, e, cx - 5.5 - (0 if d > 0 or frente else -6), cy - 7, 5, 3.4))
    _cabelo(s, q, e, o, ap, cx, cy, d, frente, "frente")
    _rosto(s, q, e, o, ap, cx, cy, d, frente, humor)


class Sprite:
    """Um quadro pronto: a imagem e o ponto dos pés dentro dela (em pixels)."""

    __slots__ = ("img", "ax", "ay")

    def __init__(self, img, ax, ay):
        self.img, self.ax, self.ay = img, ax, ay


_sprites = {}


def quadro(ap, tipo, i, d, k, altura=63, chave_ap=None):
    """Um quadro de animação já reduzido para a escala k (pixels por unidade lógica)."""
    chave = (chave_ap or id(ap), tipo, i, d, round(k, 4), altura)
    if chave in _sprites:
        return _sprites[chave]
    e = k * SUPER * altura / 63
    largura, alto, pe_y = 64, 86, 78
    s = pygame.Surface((round(largura * e), round(alto * e)), pygame.SRCALPHA)
    s.fill((*CONTORNO, 0))
    desenhar_jogador(s, ap, pose_jogador(tipo, i), (largura * e / 2, pe_y * e), e, d)
    if tipo == "caindo":
        s = pygame.transform.rotozoom(s, 72 * d, 1.0)
    final = pygame.transform.smoothscale(s, (round(s.get_width() / SUPER), round(s.get_height() / SUPER)))
    if tipo == "caindo":
        sp = Sprite(final, final.get_width() / 2, final.get_height() / 2 + 6 * k)
    else:
        sp = Sprite(final, largura * e / 2 / SUPER, pe_y * e / SUPER)
    _sprites[chave] = sp
    return sp


# ---------------------------------------------------------------- bola, itens e efeitos
def _bola_quadro(r_px, angulo):
    """Bola com gomos, contorno, sombra e brilho, desenhada com supersampling (r_px: raio na tela)."""
    k = SUPER
    lado = math.ceil(r_px * 2 + 4) * k
    s = pygame.Surface((lado, lado), pygame.SRCALPHA)
    c = lado / 2
    r = r_px * k
    pygame.draw.circle(s, CONTORNO, (c, c), r + k * 0.9)
    pygame.draw.circle(s, (196, 200, 212), (c, c), r)
    pygame.draw.circle(s, (250, 250, 250), (c - r * 0.12, c - r * 0.12), r * 0.86)
    gomo = (36, 36, 44)
    ox, oy = math.cos(angulo) * r * 0.28, math.sin(angulo) * r * 0.28
    pygame.draw.polygon(s, gomo, estrela_pts(c + ox, c + oy, r * 0.34, r * 0.34, 5, angulo))
    for j in range(5):
        a = angulo + j * 2 * math.pi / 5
        px, py = c + math.cos(a) * r * 0.86, c + math.sin(a) * r * 0.86
        if math.hypot(px - c, py - c) < r:
            pygame.draw.polygon(s, gomo, estrela_pts(px, py, r * 0.22, r * 0.22, 5, a))
    mascara = pygame.Surface((lado, lado), pygame.SRCALPHA)  # corta o que saiu da bola
    pygame.draw.circle(mascara, (255, 255, 255, 255), (c, c), r + k * 0.9)
    s.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    pygame.draw.circle(s, CONTORNO, (c, c), r + k * 0.9, max(1, round(k * 1.0)))
    pygame.draw.circle(s, (255, 255, 255), (c - r * 0.38, c - r * 0.42), r * 0.22)
    return pygame.transform.smoothscale(s, (lado // k, lado // k))


def estrela_pts(cx, cy, r_fora, r_dentro, pontas=5, giro=-math.pi / 2):
    return [(cx + math.cos(giro + i * math.pi / pontas) * (r_fora if i % 2 == 0 else r_dentro),
             cy + math.sin(giro + i * math.pi / pontas) * (r_fora if i % 2 == 0 else r_dentro)) for i in range(pontas * 2)]


def _item_chuteira(s, q, e, o):
    vb, vs, vl = tons(VERMELHO, 0.6, 0.42)
    cano = [(-13, -9), (-5, -11), (-1.5, -3.5), (6, -1.5), (13, 1.5), (15.5, 5.5), (14.5, 8.5), (-14, 8.5), (-15.5, 1)]
    _volume(s, (vb, vs, vl), [q(x, y) for x, y in cano], o)
    pygame.draw.polygon(s, vl, [q(-12, -8), (q(-7, -9.6)), q(-8, 0), q(-12.5, 1)])
    for i in range(3):  # listras brancas
        x0 = -6 + i * 4.2
        pygame.draw.polygon(s, (250, 250, 250), [q(x0, 7), q(x0 + 2.2, 7), q(x0 + 5.6, -1.5 + i * 0.6), q(x0 + 3.4, -1.5 + i * 0.6)])
    for i in range(3):  # cadarço
        pygame.draw.line(s, (250, 250, 250), q(-1 + i * 2.6, -3.6 + i * 0.7), q(1.6 + i * 2.6, -0.6 + i * 0.7), max(1, round(1.1 * e)))
    poligono(s, (40, 40, 48), [q(-14.5, 8), q(15, 8), q(14.5, 11), q(-14, 11)], o)
    for i in range(5):  # travas
        pygame.draw.circle(s, CONTORNO, q(-11 + i * 5.6, 12.4), 1.7 * e + o * 0.6)
        pygame.draw.circle(s, (200, 200, 210), q(-11 + i * 5.6, 12.4), 1.7 * e)
    pygame.draw.ellipse(s, (60, 20, 20), _ret_c(q, e, -12, -10.5, 7, 2.6))  # boca do cano


def _ret_c(q, e, x, y, w, h):
    x0, y0 = q(x, y)
    return pygame.Rect(round(x0), round(y0), max(1, round(w * e)), max(1, round(h * e)))


def _item_energetico(s, q, e, o):
    corpo = (0, 165, 200)
    cb, cs, cl = tons(corpo, 0.6, 0.45)
    poligono(s, cs, [q(-8.5, -13.5), q(8.5, -13.5), q(8.5, 13.5), q(-8.5, 13.5)], o)
    elipse(s, cs, _ret_c(q, e, -8.5, 10.6, 17, 6), o)
    pygame.draw.ellipse(s, cs, _ret_c(q, e, -8.5, 10.6, 17, 6))
    pygame.draw.rect(s, cb, _ret_c(q, e, -6.5, -13.5, 11, 27))
    pygame.draw.rect(s, cl, _ret_c(q, e, -6, -12, 2.6, 25))
    pygame.draw.rect(s, (20, 40, 90), _ret_c(q, e, -8.4, -4, 16.8, 9))  # faixa escura do rótulo
    raio = [(1.5, -11), (-5.5, 1.5), (-0.6, 1.5), (-2.8, 11.5), (5.6, -1.6), (0.8, -1.6), (4.4, -11)]
    poligono(s, AMARELO, [q(x, y) for x, y in raio], o * 0.8)
    pygame.draw.line(s, (255, 250, 200), q(1.2, -9.5), q(-3.8, 0.5), max(1, round(0.9 * e)))
    elipse(s, (196, 200, 210), _ret_c(q, e, -8.5, -16.5, 17, 6), o)  # tampa de alumínio e o lacre
    pygame.draw.ellipse(s, (232, 234, 240), _ret_c(q, e, -6.5, -15.8, 13, 4))
    pygame.draw.ellipse(s, (120, 124, 136), _ret_c(q, e, -2, -15, 5, 2.2), max(1, round(0.8 * e)))


def _item_camisa(s, q, e, o):
    yb, ys, yl = tons(AMARELO, 0.74, 0.45)
    pts = [(-4.5, -15), (4.5, -15), (10.5, -13), (18, -6), (13.5, 0), (10, -3), (10, 15), (-10, 15), (-10, -3), (-13.5, 0),
           (-18, -6), (-10.5, -13)]
    _volume(s, (yb, ys, yl), [q(x, y) for x, y in pts], o)
    for lado in (-1, 1):  # punhos verdes nas mangas
        pygame.draw.polygon(s, VERDE, [q(lado * 18, -6), q(lado * 13.5, 0), q(lado * 12.5, -1.2), q(lado * 16.8, -7.4)])
        pygame.draw.line(s, ys, q(lado * 10, -3), q(lado * 10, 5), max(1, round(0.9 * e)))
    pygame.draw.polygon(s, VERDE, [q(-4.5, -15), q(0, -9.5), q(4.5, -15), q(2.6, -15.4), q(0, -12), q(-2.6, -15.4)])
    pygame.draw.polygon(s, (0, 100, 40), [q(-2.6, -15.4), q(0, -12), q(2.6, -15.4)])
    f = pygame.font.Font(None, max(8, round(15 * e)))
    num = f.render("10", True, VERDE)
    borda = f.render("10", True, (0, 80, 30))
    centro = q(0, 3)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        s.blit(borda, borda.get_rect(center=(centro[0] + dx * e * 0.6, centro[1] + dy * e * 0.6)))
    s.blit(num, num.get_rect(center=centro))
    pygame.draw.line(s, yl, q(-8, -10), q(-8.6, 12), max(1, round(1.2 * e)))


DESENHO_ITEM = {1: _item_chuteira, 2: _item_energetico, 3: _item_camisa}
COR_ITEM = {1: ((255, 120, 90), [(230, 40, 40), (255, 255, 255), (255, 200, 80)]),
            2: ((90, 220, 255), [(0, 190, 230), (255, 230, 60), (255, 255, 255)]),
            3: ((255, 225, 80), [(255, 215, 0), (0, 160, 70), (255, 255, 255)])}
_itens = {}


def imagem_item(numero, k, escala=1.0):
    """O item da etapa (chuteira, energético ou camisa amarela), com uns 36 px lógicos de largura vezes escala."""
    chave = (numero, round(k * escala, 4))
    if chave not in _itens:
        e = k * escala * SUPER
        lado = round(44 * e)
        s = pygame.Surface((lado, lado), pygame.SRCALPHA)
        s.fill((*CONTORNO, 0))

        def q(x, y):
            return (lado / 2 + x * e, lado / 2 + y * e)
        DESENHO_ITEM[numero](s, q, e, 1.15 * e)
        _itens[chave] = pygame.transform.smoothscale(s, (lado // SUPER, lado // SUPER))
    return _itens[chave]


_pontos = {}


def ponto_suave(cor, r_px):
    """Bolinha de borda suave (partícula); a transparência de cada uso vem de set_alpha."""
    chave = (cor, max(1, round(r_px * 2)))
    if chave not in _pontos:
        r = chave[1] / 2
        n = max(2, chave[1] * 2 + 2)
        s = pygame.Surface((n, n), pygame.SRCALPHA)
        for i in range(4, 0, -1):
            pygame.draw.circle(s, (*cor, 255 if i == 1 else 90), (n / 2, n / 2), r * (0.55 + 0.15 * i))
        _pontos[chave] = pygame.transform.smoothscale(s, (n, n))
    return _pontos[chave]


_brilhinhos = {}


def brilhinho(r_px, cor=(255, 255, 230)):
    """Estrelinha de quatro pontas para o brilho dos itens e as estrelas de quem ficou tonto."""
    chave = (round(r_px * 2), cor)
    if chave not in _brilhinhos:
        k = SUPER * 2
        n = max(4, round(r_px * 2 + 2)) * k
        s = pygame.Surface((n, n), pygame.SRCALPHA)
        c = n / 2
        r = r_px * k
        pygame.draw.polygon(s, (*cor, 255), [(c, c - r), (c + r * 0.22, c - r * 0.22), (c + r, c), (c + r * 0.22, c + r * 0.22), (c, c + r),
                                             (c - r * 0.22, c + r * 0.22), (c - r, c), (c - r * 0.22, c - r * 0.22)])
        _brilhinhos[chave] = pygame.transform.smoothscale(s, (n // k, n // k))
    return _brilhinhos[chave]


_sombras_el = {}


def sombra_eliptica(w_px, h_px, alfa=110, cor=(20, 12, 20)):
    chave = (round(w_px), round(h_px), alfa, cor)
    if chave not in _sombras_el:
        _sombras_el[chave] = mancha_suave(w_px / 2, h_px / 2, cor, alfa, 0.9)
    return _sombras_el[chave]


def _anel(w_px, h_px, cor, larg_px, alfa=200):
    k = SUPER * 2
    s = pygame.Surface((round(w_px * k) + 8, round(h_px * k) + 8), pygame.SRCALPHA)
    r = pygame.Rect(4, 4, round(w_px * k), round(h_px * k))
    pygame.draw.ellipse(s, (*cor, alfa // 3), r.inflate(round(larg_px * k * 2), round(larg_px * k * 2)), round(larg_px * k * 2))
    pygame.draw.ellipse(s, (*cor, alfa), r, max(1, round(larg_px * k)))
    return pygame.transform.smoothscale(s, (s.get_width() // k, s.get_height() // k))


def _alerta(r_px):
    """Selo de perseguidor: círculo vermelho com contorno e um ponto de exclamação."""
    k = SUPER * 2
    n = round(r_px * 2 + 4) * k
    s = pygame.Surface((n, n), pygame.SRCALPHA)
    c = n / 2
    r = r_px * k
    pygame.draw.circle(s, CONTORNO, (c, c), r + k * 1.1)
    pygame.draw.circle(s, (176, 20, 26), (c, c), r)
    pygame.draw.circle(s, (240, 60, 50), (c - r * 0.1, c - r * 0.12), r * 0.82)
    pygame.draw.rect(s, (255, 255, 255), (c - r * 0.16, c - r * 0.62, r * 0.32, r * 0.78), border_radius=round(r * 0.14))
    pygame.draw.circle(s, (255, 255, 255), (c, c + r * 0.45), r * 0.17)
    return pygame.transform.smoothscale(s, (n // k, n // k))


def _contorno_blob(cx, cy, rx, ry, rnd, tremor, p=2.4, n=56):
    """Contorno irregular entre elipse e retângulo arredondado (p maior: mais quadrado)."""
    fases = [rnd.uniform(0, 6.28) for _ in range(4)]
    pts = []
    for i in range(n):
        a = i / n * 2 * math.pi
        c, sn = math.cos(a), math.sin(a)
        r = 1 / ((abs(c) ** p + abs(sn) ** p) ** (1 / p))
        r *= 1 + tremor * (math.sin(a * 2 + fases[0]) * 0.35 + math.sin(a * 3 + fases[1]) * 0.3 + math.sin(a * 5 + fases[2]) * 0.2
                           + math.sin(a * 9 + fases[3]) * 0.15)
        pts.append((cx + c * r * rx, cy + sn * r * ry))
    return pts


def _poca_lama(m, rect, rnd, estilo):
    """Poça de lama no retângulo da lama (onde o jogador fica lento): terra encharcada em volta, lama molhada e
    brilhante, afundada no chão, com o céu refletido e respingos. Desenhada com supersampling. Devolve a imagem,
    a posição e a camada de brilho da água, que pulsa devagar."""
    folga = 9
    caixa = m.ret(rect.x - folga, rect.y - folga, rect.w + folga * 2, rect.h + folga * 2)
    ss = 3
    grande = (caixa.w * ss, caixa.h * ss)
    s = pygame.Surface(grande, pygame.SRCALPHA)
    brilho = pygame.Surface(grande, pygame.SRCALPHA)
    local = Mapa(m.k * ss, (m.ox - caixa.x) * ss, (m.oy - caixa.y) * ss)
    cx, cy = rect.center
    rx, ry = rect.w / 2, rect.h / 2
    if estilo == 1:
        umido, lama, ceu = (118, 66, 40), (92, 54, 32), (236, 160, 100)
    else:
        umido, lama, ceu = (74, 72, 38), (88, 62, 38), (200, 216, 222)

    def camada():
        return pygame.Surface(grande, pygame.SRCALPHA)
    # terra encharcada em volta, com a borda suave
    c = camada()
    pygame.draw.polygon(c, (*umido, 130), local.pts(_contorno_blob(cx, cy, rx + 5, ry + 4, rnd, 0.06)))
    s.blit(desfocar(c, 0.12), (0, 0))
    # a lama, com um contorno escuro fino
    corpo = _contorno_blob(cx, cy, rx, ry, rnd, 0.08)
    pygame.draw.polygon(s, (*lerp_cor(lama, CONTORNO, 0.45), 255), local.pts(_contorno_blob(cx, cy + 0.3, rx + 1.0, ry + 0.9, rnd, 0.08)))
    pygame.draw.polygon(s, (*lama, 255), local.pts(corpo))
    # afundada: sombra suave na borda de cima e à esquerda, luz na de baixo
    for desloc, cor, alfa in (((2.2, 2.4), (30, 18, 12), 150), ((-1.8, -2.0), (255, 226, 190), 60)):
        c = camada()
        pygame.draw.polygon(c, (*cor, alfa), local.pts(corpo))
        pygame.draw.polygon(c, (0, 0, 0, 0), local.pts([(x + desloc[0], y + desloc[1]) for x, y in corpo]))
        c = desfocar(c, 0.3)
        mascara = camada()
        pygame.draw.polygon(mascara, (255, 255, 255, 255), local.pts(corpo))
        c.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        s.blit(c, (0, 0))
    # lama molhada: uma área mais clara e lisa no meio, refletindo o céu, e ondinhas que seguem a borda
    clara = mancha_suave(local.v(rx * 0.8), local.v(ry * 0.62), lerp_cor(lama, ceu, 0.35), 110, 1.3)
    c = camada()
    c.blit(clara, clara.get_rect(center=local.p(cx + rx * 0.08, cy + ry * 0.12)))
    mascara = camada()
    pygame.draw.polygon(mascara, (255, 255, 255, 255), local.pts(corpo))
    c.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    s.blit(c, (0, 0))
    onda = lerp_cor(lama, ceu, 0.28)
    for esc, a0, a1 in ((0.7, 0.18, 0.46), (0.84, 0.64, 0.84)):
        pygame.draw.lines(s, (*onda, 80), False, local.pts(arco_pts(cx, cy, rx * esc, ry * esc, math.pi * 2 * a0, math.pi * 2 * a1, 16)),
                          max(1, round(local.v(0.8))))
    # poucos torrões na borda
    for _ in range(max(3, int(rect.w / 18))):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0.74, 0.9)
        x, y = cx + math.cos(a) * rx * d, cy + math.sin(a) * ry * d
        r = rnd.uniform(1.4, 2.4)
        pygame.draw.ellipse(s, (*lerp_cor(lama, CONTORNO, 0.25), 180), local.ret(x - r + 0.5, y - r * 0.45 + 0.6, r * 2, r * 0.95))
        pygame.draw.ellipse(s, (*lerp_cor(lama, (240, 200, 150), 0.12), 255), local.ret(x - r, y - r * 0.5, r * 2, r * 0.9))
    # brilhos da água (pulsam): reflexos curvos da luz, do lado de cima e à esquerda, seguindo a borda
    for esc, a0, a1, larg in ((0.8, 0.56, 0.7, 1.9), (0.8, 0.72, 0.76, 1.5), (0.6, 0.6, 0.66, 1.2)):
        fora, dentro = [], []
        n = 12
        for i in range(n + 1):
            t = i / n
            ang = math.pi * 2 * lerp(a0, a1, t)
            w = larg * math.sin(math.pi * t) ** 0.7 / 2
            fora.append((cx + math.cos(ang) * (rx * esc + w), cy + math.sin(ang) * (ry * esc + w)))
            dentro.append((cx + math.cos(ang) * (rx * esc - w), cy + math.sin(ang) * (ry * esc - w)))
        pygame.draw.polygon(brilho, (255, 250, 238, 235), local.pts(fora + dentro[::-1]))
    for dx, dy, r in ((-0.36, -0.08, 0.9), (-0.22, -0.3, 0.6)):
        pygame.draw.circle(brilho, (255, 252, 244, 235), local.p(cx + rx * dx, cy + ry * dy), local.v(r))
    # respingos de lama em volta
    for _ in range(int(rect.w / 6)):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(1.06, 1.25)
        x, y = cx + math.cos(a) * (rx * d + 1), cy + math.sin(a) * (ry * d + 1)
        pygame.draw.circle(s, (*lerp_cor(lama, CONTORNO, 0.2), 220), local.p(x, y), local.v(rnd.uniform(0.5, 1.2)))
    final = pygame.transform.smoothscale(s, caixa.size)
    brilho = pygame.transform.smoothscale(brilho, caixa.size)
    return final, caixa.topleft, brilho


# ---------------------------------------------------------------- placar
LUZ_MURO = {1: ((255, 212, 168), (196, 150, 140)), 2: ((246, 238, 226), (186, 176, 172)), 3: ((152, 158, 204), (104, 106, 146))}


def muro_placar(s, m, numero):
    """O muro de tijolos do placar, na largura toda, com a luz da etapa, o rufo de concreto embaixo e a sombra
    que ele faz no chão."""
    w = s.get_width()
    alto = round(m.p(0, TOPO_HUD)[1])
    rnd = random.Random(70 + numero)
    muro = pygame.Surface((w, alto))
    muro.fill((86, 72, 66))
    tw, th, jt = m.v(40), m.v(12.4), m.v(2.0)
    fino = max(1, round(m.v(0.9)))
    y = m.v(-2.5)
    linha = 0
    while y < alto:
        x = (-(tw + jt) / 2 if linha % 2 else 0) - rnd.uniform(0, m.v(4))
        while x < w:
            base = (rnd.randint(150, 184), rnd.randint(66, 92), rnd.randint(50, 68))
            r = pygame.Rect(round(x), round(y), round(tw * rnd.uniform(0.97, 1.02)), round(th))
            pygame.draw.rect(muro, base, r, border_radius=max(1, round(m.v(1.3))))
            pygame.draw.line(muro, lerp_cor(base, (255, 226, 196), 0.3), (r.left + 2, r.top), (r.right - 3, r.top), fino)
            pygame.draw.line(muro, lerp_cor(base, (40, 20, 20), 0.35), (r.left + 2, r.bottom - 1), (r.right - 3, r.bottom - 1), fino)
            if rnd.random() < 0.2:  # tijolo lascado
                ex = r.left + rnd.uniform(0.1, 0.8) * r.w
                pygame.draw.ellipse(muro, lerp_cor(base, (70, 46, 40), 0.5),
                                    (ex, r.top + rnd.uniform(0, r.h * 0.5), m.v(rnd.uniform(2, 5)), m.v(rnd.uniform(1.4, 3))))
            x += tw + jt
        y += th + jt
        linha += 1
    rufo = round(m.v(TOPO_HUD - 5.5))
    pygame.draw.rect(muro, (178, 170, 158), (0, rufo, w, alto - rufo))  # rufo de concreto
    pygame.draw.rect(muro, (214, 206, 192), (0, rufo, w, max(1, round(m.v(1.8)))))
    pygame.draw.rect(muro, (120, 112, 104), (0, alto - max(1, round(m.v(1.2))), w, max(1, round(m.v(1.2)))))
    for _ in range(int(w / m.v(9))):  # manchas no concreto
        pygame.draw.circle(muro, (160, 152, 140), (rnd.uniform(0, w), rnd.uniform(rufo + m.v(2), alto - 1)), m.v(rnd.uniform(0.6, 1.4)))
    muro.blit(manchas(w, alto, 90 + numero, max(4, round(m.v(12))), 205, 255), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    topo_c, base_c = LUZ_MURO[numero]
    muro.blit(mapa_cor(w, alto, lambda u, v: lerp_cor(topo_c, base_c, v), (2, 16)), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    s.blit(muro, (0, 0))
    sombra = pygame.Surface((1, 16), pygame.SRCALPHA)  # sombra do muro no chão
    for i in range(16):
        sombra.set_at((0, i), (10, 6, 8, int(120 * (1 - i / 16) ** 1.6)))
    s.blit(pygame.transform.smoothscale(sombra, (w, max(2, round(m.v(8))))), (0, alto))


# ---------------------------------------------------------------- a cena de cada etapa
CABELO_PRETO = (20, 16, 14)
# Rivais de cada etapa: pele, cabelo e porte variados (as cores do uniforme vêm do jogo).
RIVAIS = {
    1: [dict(pele=PELES[4], cabelo=CABELO_PRETO, penteado="black"),
        dict(pele=PELES[1], cabelo=CABELO, penteado="raspado", porte=0.9),
        dict(pele=PELES[3], cabelo=(150, 100, 50), penteado="moicano", porte=1.12)],
    2: [dict(pele=PELES[2], cabelo=CABELO_PRETO, penteado="faixa"),
        dict(pele=PELES[0], cabelo=(90, 60, 30), penteado="careca", porte=1.1, barba=True),
        dict(pele=PELES[3], cabelo=(200, 160, 90), penteado="coque", porte=0.92),
        dict(pele=PELES[4], cabelo=CABELO_PRETO, penteado="curto")],
    3: [dict(pele=PELES[1], cabelo=CABELO, penteado="curto"),
        dict(pele=PELES[4], cabelo=CABELO_PRETO, penteado="black", porte=1.05),
        dict(pele=PELES[0], cabelo=(70, 46, 30), penteado="raspado", porte=1.08, barba=True),
        dict(pele=PELES[2], cabelo=CABELO_PRETO, penteado="moicano"),
        dict(pele=PELES[3], cabelo=(196, 150, 80), penteado="curto", porte=0.95)],
}
# O zagueiro grandão que guarda o item: o rival mais forte, com braçadeira de capitão e cara fechada.
GUARDAS = {1: dict(pele=PELES[1], cabelo=CABELO_PRETO, penteado="raspado"),
           2: dict(pele=PELES[4], cabelo=CABELO_PRETO, penteado="careca"),
           3: dict(pele=PELES[2], cabelo=CABELO_PRETO, penteado="raspado")}
# Sombra de cada etapa: deslocamento (lógico), largura e altura em relação ao corpo, transparência e cor.
SOMBRAS = {1: ((5.0, 1.0), 1.5, 0.4, 105, (66, 30, 16)), 2: ((2.5, 0.6), 1.3, 0.38, 100, (16, 38, 18)),
           3: ((0.0, 0.5), 1.05, 0.34, 80, (6, 18, 12))}
# Poeira e pedacinhos de chão que o pé levanta em cada piso.
POEIRA = {1: (226, 186, 138), 2: (204, 180, 136), 3: (150, 170, 140)}
GRAMA = {2: ((96, 150, 60), (70, 120, 44)), 3: ((70, 160, 70), (40, 120, 50))}


class Particula:
    __slots__ = ("tipo", "x", "y", "z", "vx", "vy", "vz", "g", "vida", "dur", "r0", "r1", "cor", "alfa", "a", "va")

    def __init__(self, tipo, x, y, dur, r0, r1, cor, alfa=255, vx=0.0, vy=0.0, z=0.0, vz=0.0, g=0.0, a=0.0, va=0.0):
        self.tipo, self.x, self.y, self.z = tipo, x, y, z
        self.vx, self.vy, self.vz, self.g = vx, vy, vz, g
        self.vida, self.dur, self.r0, self.r1 = 0.0, dur, r0, r1
        self.cor, self.alfa, self.a, self.va = cor, alfa, a, va


class Ator:
    """O que a cena lembra de um rival entre um quadro e outro: lado, fase da passada e onde estava."""
    __slots__ = ("lado", "passo", "x", "y", "poeira", "movendo")

    def __init__(self, x, y, vx):
        self.lado = 1 if vx >= 0 else -1
        self.passo = 0.0
        self.movendo = False
        self.x, self.y = x, y
        self.poeira = 0.0


class CenaEtapa:
    """Tudo o que a etapa mostra além das regras: cenário, poças, jogadores, bola, item e efeitos.

    Só lê o estado da Fase; nunca o altera e não usa o random global."""

    def __init__(self, numero, visual_jogador, visual_rival, lama, persegue):
        self.numero = numero
        self.lama = [pygame.Rect(r) for r in lama]
        self.persegue = list(persegue)
        self.ap_jogador = aparencia_jogador(visual_jogador)
        self.chave_jogador = ("jogador", numero)
        tabela = RIVAIS[numero]
        self.ap_rivais = [{**visual_rival, "humor": "furioso" if p else "bravo", **tabela[i % len(tabela)]}
                          for i, p in enumerate(self.persegue)]
        self.ap_guarda = {**visual_rival, "porte": 1.18, "bracadeira": True, "humor": "furioso", "barba": True, **GUARDAS[numero]}
        self.rnd = random.Random(500 + numero)  # só para os efeitos
        self.tam = None
        self.fundo = None
        self.enfeitar = None
        self.particulas = []
        self.atores = None
        self.guarda_ant = None
        self.jog_ant = None  # (x, y, vidas, lado, bola) do quadro anterior
        self.t_ant = None
        self.lado = 1
        self.virou_em = -9.0
        self.pegou_em = None
        self.queda = None  # (x, y, lado, quando): o jogador caído onde foi desarmado
        self.bola_solta = None  # [x, y, vx, giro, quando]
        self.poeira_jog = 0.0
        self.brilhos_t = 0.0
        self.flashes = []  # flashes de câmera na torcida (etapa 3)
        r = random.Random(77)  # ciscos de poeira flutuando na luz (etapa 1): x, y, fase, velocidade
        self.ciscos = [(r.uniform(-133, 933), r.uniform(TOPO_HUD + 10, ALTURA), r.uniform(0, 6.28), r.uniform(0.8, 1.6))
                       for _ in range(26)] if numero == 1 else []

    # -------------------------------------------------- preparo (uma vez por tamanho de tela)
    def preparar(self, w, h, enfeitar=None):
        """Desenha o cenário e deixa prontos os quadros dos personagens para a tela de w x h.
        enfeitar(fundo, mapa): desenha por cima do cenário o que também não muda (o placar do jogo)."""
        if enfeitar is not None:
            self.enfeitar = enfeitar
        elif self.tam == (w, h):
            return
        self.tam = (w, h)
        m = self.m = Mapa.da_tela(w, h)
        k = m.k
        self.placas, self.torres = [], []
        if self.numero == 1:
            fundo = _fundo_varzea(w, h)
        elif self.numero == 2:
            fundo = _fundo_bairro(w, h)
        else:
            fundo, self.placas, self.torres = _fundo_estadio(w, h)
            self.tiras = []
            for i, r in enumerate(self.placas):
                tira = _placa_led(r.w, r.h, i)
                self.tiras.append(tira)
        rnd = random.Random(900 + self.numero)
        self.brilhos_lama = []
        for r in self.lama:
            img, pos, brilho = _poca_lama(m, r, rnd, self.numero)
            fundo.blit(img, pos)
            self.brilhos_lama.append((brilho, pos))
        if self.enfeitar:
            self.enfeitar(fundo, m)
        self.fundo = fundo.convert() if pygame.display.get_surface() else fundo
        self.bolas = [_bola_quadro(7 * k, i * 2 * math.pi / 5 / 8) for i in range(8)]  # a bola gira 1/5 de volta e se repete
        self.item_img = imagem_item(self.numero, k)
        cor_brilho = COR_ITEM[self.numero][0]
        self.brilho_item = [brilho_radial(m.v(34), m.v(34), lerp_cor((0, 0, 0), cor_brilho, 0.3 + 0.1 * i), 1.6) for i in range(8)]
        self.anel = _anel(m.v(100), m.v(100), (255, 255, 255), m.v(2.2) / 2, 255)
        self.alerta = _alerta(m.v(6.2))
        self.marca_jog = _anel(m.v(34), m.v(11), (255, 230, 60), m.v(1.5) / 2, 210)
        self.marca_rival = _anel(m.v(30), m.v(10), (240, 50, 40), m.v(1.4) / 2, 200)
        cor_lama = (84, 50, 30) if self.numero == 1 else (80, 58, 36)
        self.pe_lama = mancha_suave(m.v(9.5), m.v(2.8), cor_lama, 240, 0.5)  # a lama cobre a sola de quem pisa nela
        self._precarregar()

    def _precarregar(self):
        k = self.m.k
        for d in (1, -1):
            for tipo, n in (("parado", 4), ("corrida", 8), ("tonto", 2), ("comemora", 2), ("caindo", 1), ("virando", 1)):
                for i in range(n):
                    quadro(self.ap_jogador, tipo, i, d, k, 63, self.chave_jogador)
            for j, ap in enumerate(self.ap_rivais):
                for tipo, n in (("parado", 4), ("corrida", 8)):
                    for i in range(n):
                        quadro(ap, tipo, i, d, k, 58, ("rival", self.numero, j))
        for i in range(6):
            quadro(self.ap_guarda, "guarda", i, -1, k, 84, ("guarda", self.numero))

    # -------------------------------------------------- efeitos
    def _soltar(self, p):
        if len(self.particulas) < 260:
            self.particulas.append(p)

    def _poeira(self, x, y, lado, forte=1.0):
        rnd = self.rnd
        cor = POEIRA[self.numero]
        if self.numero == 3:
            n = 1
            alfa = 50
        else:
            n = 2
            alfa = (130 if self.numero == 1 else 80) * forte
        for _ in range(n):
            self._soltar(Particula("fumaca", x + rnd.uniform(-3, 3), y + rnd.uniform(-1, 1.5), rnd.uniform(0.45, 0.7), rnd.uniform(2, 3),
                                   rnd.uniform(5.5, 8.5), cor, alfa, vx=-lado * rnd.uniform(8, 20), vy=rnd.uniform(-3, 2), z=1,
                                   vz=rnd.uniform(4, 10)))
        if self.numero in GRAMA and rnd.random() < (0.35 if self.numero == 2 else 0.6):
            clara, escura = GRAMA[self.numero]
            for _ in range(2):
                self._soltar(Particula("fiapo", x + rnd.uniform(-3, 3), y, rnd.uniform(0.35, 0.55), 2.4, 2.4,
                                       rnd.choice((clara, escura)), 255, vx=-lado * rnd.uniform(15, 45), vy=rnd.uniform(-6, 6),
                                       z=1, vz=rnd.uniform(30, 55), g=220, a=rnd.uniform(0, 6.28), va=rnd.uniform(-14, 14)))
        if self.numero == 1 and rnd.random() < 0.3:  # pedrinha que pula
            self._soltar(Particula("gota", x, y, 0.35, 0.9, 0.9, (150, 104, 70), 255, vx=-lado * rnd.uniform(20, 40),
                                   vy=rnd.uniform(-4, 4), z=1, vz=rnd.uniform(25, 40), g=240))

    def _respingo(self, x, y, lado, forte=1.0):
        rnd = self.rnd
        for _ in range(round(4 * forte)):
            self._soltar(Particula("gota", x + rnd.uniform(-4, 4), y, rnd.uniform(0.35, 0.5), rnd.uniform(1.4, 2.3), 1.0,
                                   rnd.choice(((70, 44, 26), (92, 60, 36), (58, 36, 22))), 255, vx=rnd.uniform(-35, 35) - lado * 15,
                                   vy=rnd.uniform(-8, 8), z=2, vz=rnd.uniform(35, 70), g=260))
        self._soltar(Particula("onda", x, y, 0.55, 3, 13 * forte, (220, 200, 170), 110 * forte))

    def _explosao_item(self, x, y):
        rnd = self.rnd
        cor_brilho, cores = COR_ITEM[self.numero]
        self._soltar(Particula("anel", x, y, 0.45, 6, 50, cor_brilho, 230))
        self._soltar(Particula("anel", x, y, 0.7, 4, 34, (255, 255, 255), 150))
        for i in range(26):
            a = i / 26 * 2 * math.pi + rnd.uniform(-0.1, 0.1)
            v = rnd.uniform(70, 170)
            self._soltar(Particula("faisca", x, y, rnd.uniform(0.55, 0.95), rnd.uniform(1.7, 2.8), 0.6, rnd.choice(cores), 255,
                                   vx=math.cos(a) * v, vy=math.sin(a) * v, g=90))
        for _ in range(7):
            self._soltar(Particula("brilho", x + rnd.uniform(-26, 26), y + rnd.uniform(-26, 18), rnd.uniform(0.5, 0.9), 6.5, 0,
                                   (255, 255, 230), 255, vy=-rnd.uniform(10, 30)))

    def _impacto(self, x, y, lado):
        rnd = self.rnd
        self._soltar(Particula("anel", x, y - 26, 0.32, 4, 30, (255, 255, 255), 220))
        for i in range(3):
            self._soltar(Particula("estrela", x + rnd.uniform(-7, 7), y - 30 + rnd.uniform(-8, 8), 0.35 + i * 0.05, 9 - i * 2, 0,
                                   (255, 250, 210), 255))
        for i in range(7):
            a = i / 7 * 2 * math.pi
            self._soltar(Particula("fumaca", x + math.cos(a) * 5, y + 31 + math.sin(a) * 2, rnd.uniform(0.5, 0.8), 3, 9,
                                   POEIRA[self.numero], 120 if self.numero < 3 else 70, vx=math.cos(a) * 30, vy=math.sin(a) * 9, z=1,
                                   vz=6))

    def _atualizar_particulas(self, dt):
        vivas = []
        for p in self.particulas:
            p.vida += dt
            if p.vida >= p.dur:
                continue
            p.x += p.vx * dt
            p.y += p.vy * dt
            if p.g or p.vz:
                p.vz -= p.g * dt
                p.z += p.vz * dt
                if p.z < 0:
                    if p.tipo in ("gota", "fiapo"):
                        p.z, p.vz, p.vx, p.vy = 0.0, 0.0, p.vx * 0.3, p.vy * 0.3
                        p.g = 0.0
                    else:
                        p.z = 0.0
            if p.tipo in ("fumaca", "faisca"):
                p.vx *= 1 - 2.5 * dt
                p.vy *= 1 - 2.5 * dt
            p.a += p.va * dt
            vivas.append(p)
        self.particulas = vivas

    def _desenhar_particula(self, tela, p):
        m = self.m
        f = p.vida / p.dur
        x, y = m.p(p.x, p.y - p.z)
        if p.tipo == "fumaca":
            r = m.v(lerp(p.r0, p.r1, suave(min(1.0, f * 1.4))))
            img = ponto_suave(p.cor, round(r * 2) / 2)
            img.set_alpha(int(p.alfa * (1 - f) ** 1.4))
            tela.blit(img, (x - img.get_width() / 2, y - img.get_height() / 2))
            img.set_alpha(255)
        elif p.tipo in ("gota", "faisca"):
            r = m.v(lerp(p.r0, p.r1, f))
            img = ponto_suave(p.cor, max(0.5, round(r * 2) / 2))
            img.set_alpha(int(p.alfa * min(1.0, (1 - f) * 3)))
            tela.blit(img, (x - img.get_width() / 2, y - img.get_height() / 2))
            img.set_alpha(255)
        elif p.tipo == "fiapo":
            c, s = math.cos(p.a) * m.v(p.r0) / 2, math.sin(p.a) * m.v(p.r0) / 2
            pygame.draw.line(tela, p.cor, (x - c, y - s), (x + c, y + s), max(1, round(m.v(0.9))))
        elif p.tipo in ("brilho", "estrela"):
            tam = m.v(p.r0) * math.sin(math.pi * min(1.0, f * (1.6 if p.tipo == "estrela" else 1.0)))
            if tam >= 1:
                img = brilhinho(round(tam), p.cor)
                tela.blit(img, (x - img.get_width() / 2, y - img.get_height() / 2))
        elif p.tipo in ("anel", "onda"):
            r = m.v(lerp(p.r0, p.r1, 1 - (1 - f) ** 2))
            achatado = 0.34 if p.tipo == "onda" else 1.0
            img = pygame.transform.smoothscale(self.anel, (max(2, round(r * 2)), max(2, round(r * 2 * achatado))))
            if p.cor != (255, 255, 255):
                img.fill((*p.cor, 255), special_flags=pygame.BLEND_RGBA_MULT)
            img.set_alpha(int(p.alfa * (1 - f)))
            tela.blit(img, (x - img.get_width() / 2, y - img.get_height() / 2))

    # -------------------------------------------------- quadro a quadro
    def atualizar(self, fase, t):
        """Acompanha o que mudou na Fase desde o último quadro (passada, desarme, item) e anda com os efeitos."""
        dt = 1 / 60 if self.t_ant is None else limitar(t - self.t_ant, 0.0, 0.05)
        self.t_ant = t
        rnd = self.rnd
        if self.atores is None:
            self.atores = [Ator(r[0], r[1], r[2]) for r in fase.rivais]
            self.guarda_ant = fase.guarda[1]
        # jogador
        movendo = fase.passo_bola > 0
        if self.jog_ant is not None:
            x0, y0, vidas0, lado0, bola0 = self.jog_ant
            if fase.vidas < vidas0:  # desarmado: cai onde estava e a bola escapa
                self.queda = (x0, y0, lado0, t)
                self._impacto(x0, y0, lado0)
                self.bola_solta = [bola0[0], bola0[2], lado0 * rnd.uniform(110, 150), 0.0, t]
            elif fase.lado_bola != lado0 and movendo:
                self.virou_em = t
        ix, iy = fase.item
        pegou = fase.rect().colliderect(pygame.Rect(ix - 18, iy - 18, 36, 36))
        if pegou and self.pegou_em is None:
            self.pegou_em = t
            self._explosao_item(ix, iy)
        self.jog_ant = (fase.x, fase.y, fase.vidas, fase.lado_bola, fase.bola_pos())
        pes = pygame.Rect(int(fase.x) - 10, int(fase.y) + 20, 20, 12)  # o mesmo teste de lama do jogo
        na_lama = any(pes.colliderect(l) for l in self.lama)
        if movendo:
            self.poeira_jog += dt
            intervalo = 0.11 if na_lama else 0.085
            if self.poeira_jog >= intervalo:
                self.poeira_jog = 0.0
                if na_lama:
                    self._respingo(fase.x - fase.lado_bola * 3, fase.y + 30, fase.lado_bola)
                else:
                    self._poeira(fase.x - fase.lado_bola * 5, fase.y + 31, fase.lado_bola)
        # rivais: lado pelo movimento, passada pela distância andada
        for a, r in zip(self.atores, fase.rivais):
            dist = math.hypot(r[0] - a.x, r[1] - a.y)
            if r[2] > 0.25:
                a.lado = 1
            elif r[2] < -0.25:
                a.lado = -1
            a.passo += dist * 0.085
            a.movendo = dist > 0.05
            a.x, a.y = r[0], r[1]
            if dist > 0.05 and self.numero < 3:
                a.poeira += dt
                pes = pygame.Rect(int(r[0]) - 9, int(r[1]) + 19, 18, 11)
                lama = any(pes.colliderect(l) for l in self.lama)
                if a.poeira > (0.16 if lama else 0.22):
                    a.poeira = 0.0
                    if lama:
                        self._respingo(r[0] - a.lado * 3, r[1] + 28, a.lado, 0.7)
                    elif self.numero == 1:
                        self._poeira(r[0] - a.lado * 5, r[1] + 29, a.lado, 0.6)
        self.guarda_movendo = abs(fase.guarda[1] - self.guarda_ant) > 0.05
        self.guarda_ant = fase.guarda[1]
        # brilhinhos em volta do item
        if self.pegou_em is None:
            self.brilhos_t += dt
            if self.brilhos_t > 0.22:
                self.brilhos_t = 0.0
                a = rnd.uniform(0, 2 * math.pi)
                d = rnd.uniform(14, 24)
                self._soltar(Particula("brilho", ix + math.cos(a) * d, iy + math.sin(a) * d, rnd.uniform(0.5, 0.8),
                                       rnd.uniform(3.2, 5), 0, (255, 255, 230), 255, vy=-8))
        # ambiente
        if self.numero == 3:  # flashes de câmera na torcida
            if rnd.random() < dt * 5:
                x = rnd.choice((rnd.uniform(-128, -32), rnd.uniform(832, 928)))
                self.flashes.append([x, rnd.uniform(TOPO_HUD + 14, ALTURA - 8), t])
            self.flashes = [f for f in self.flashes if t - f[2] < 0.14]
        if self.bola_solta:
            b = self.bola_solta
            b[0] += b[2] * dt
            b[2] *= 1 - 2.2 * dt
            b[3] += b[2] * dt * 0.06
        self._atualizar_particulas(dt)

    def desenhar(self, tela, fase, t):
        """O quadro inteiro da etapa (sem o placar dinâmico): cenário, sombras, personagens e efeitos."""
        w, h = tela.get_size()
        if self.tam != (w, h):
            self.preparar(w, h)
        m = self.m
        k = m.k
        self.atualizar(fase, t)
        tela.blit(self.fundo, (0, 0))
        topo = round(m.p(0, TOPO_HUD)[1])
        recorte = tela.get_clip()
        tela.set_clip(pygame.Rect(0, topo, w, h - topo))

        for i, (img, pos) in enumerate(self.brilhos_lama):  # a lama molhada brilha devagar
            img.set_alpha(int(150 + 80 * math.sin(t * 1.6 + i * 1.7)))
            tela.blit(img, pos)
        for r, tira in zip(self.placas, self.tiras if self.placas else ()):  # placas de LED correndo
            alto = tira.get_height()
            desl = int(t * m.v(42)) % alto
            y = 0
            while y < r.h:
                pedaco = min(r.h - y, alto - (desl + y) % alto)
                tela.blit(tira, (r.x, r.y + r.h - y - pedaco), pygame.Rect(0, (desl + y) % alto, r.w, pedaco))
                y += pedaco
        for x, y, t0 in self.flashes:
            g = brilho_radial(m.v(9), m.v(9), (255, 255, 240), 1.6)
            tela.blit(g, g.get_rect(center=m.p(x, y)), special_flags=pygame.BLEND_RGB_ADD)

        # quem está em campo, com os pés em y (para desenhar de trás para a frente)
        ix, iy = fase.item
        pegou = self.pegou_em is not None
        piscando = fase.invencivel > 0 and (fase.invencivel // 6) % 2 == 1
        atores = []
        for j, r in enumerate(fase.rivais):
            atores.append((r[1] + 30, "rival", j, r))
        atores.append((fase.guarda[1] + 42, "guarda", 0, fase.guarda))
        atores.append((fase.y + 32, "jogador", 0, None))
        if self.queda and t - self.queda[3] < 0.75:
            atores.append((self.queda[1] + 32, "queda", 0, None))
        atores.sort(key=lambda a: a[0])

        # sombras e marcas no chão, antes de todos
        off, larg, alt, alfa, cor = SOMBRAS[self.numero]
        noite = self.numero == 3

        def sombra(x, y, w_log):
            img = sombra_eliptica(m.v(w_log * larg), m.v(w_log * alt), alfa, cor)
            px, py = m.p(x + off[0], y + off[1])
            tela.blit(img, (px - img.get_width() / 2, py - img.get_height() / 2))
            if noite:  # os quatro refletores fazem quatro sombras fracas em cruz
                fraca = sombra_eliptica(m.v(w_log * 1.25), m.v(w_log * 0.3), 34, cor)
                for dx, dy in ((-7, -2.4), (7, -2.4), (-7, 2.4), (7, 2.4)):
                    px, py = m.p(x + dx, y + dy)
                    tela.blit(fraca, (px - fraca.get_width() / 2, py - fraca.get_height() / 2))

        for pe_y, tipo, j, r in atores:
            if tipo == "rival":
                sombra(r[0], pe_y, 21 * self.ap_rivais[j].get("porte", 1.0))
            elif tipo == "guarda":
                sombra(r[0], pe_y, 34)
            elif tipo == "jogador":
                if not pegou:
                    sombra(fase.x, pe_y, 22)
                else:
                    sobe = self._pulo(t)
                    sombra(fase.x, pe_y, 22 * (1 - sobe * 0.03))
                bx, by, by_chao = fase.bola_pos()
                sombra(bx + 1, by_chao + 4, 9)
        if not pegou:
            bob = math.sin(t * 2.6) * 2.2
            img = sombra_eliptica(m.v(24 - bob), m.v(6.5), 85, cor)
            px, py = m.p(ix + off[0] * 0.6, iy + 21)
            tela.blit(img, (px - img.get_width() / 2, py - img.get_height() / 2))
        if self.bola_solta and t - self.bola_solta[4] < 0.6:
            sombra(self.bola_solta[0], self.bola_solta[1] + 4, 9)
        px, py = m.p(fase.x, fase.y + 32)
        tela.blit(self.marca_jog, (px - self.marca_jog.get_width() / 2, py - self.marca_jog.get_height() / 2))
        for r in fase.rivais:
            if r[4]:
                px, py = m.p(r[0], r[1] + 30)
                tela.blit(self.marca_rival, (px - self.marca_rival.get_width() / 2, py - self.marca_rival.get_height() / 2))
        if not pegou:  # o brilho do item pulsa
            nivel = int((math.sin(t * 4.2) + 1) / 2 * 7.99)
            g = self.brilho_item[nivel]
            tela.blit(g, g.get_rect(center=m.p(ix, iy + math.sin(t * 2.6) * 2.2)), special_flags=pygame.BLEND_RGB_ADD)
        for p in self.particulas:  # o que fica no chão (ondas na lama)
            if p.tipo == "onda":
                self._desenhar_particula(tela, p)

        # personagens
        for pe_y, tipo, j, r in atores:
            if tipo == "rival":
                self._desenhar_rival(tela, j, r, t)
            elif tipo == "guarda":
                i = int(t * 9) % 6 if self.guarda_movendo else 0
                sp = quadro(self.ap_guarda, "guarda", i, -1, k, 84, ("guarda", self.numero))
                self._colar(tela, sp, r[0], pe_y)
            elif tipo == "queda":
                x, y, lado, t0 = self.queda
                sp = quadro(self.ap_jogador, "caindo", 0, lado, k, 63, self.chave_jogador)
                f = (t - t0) / 0.75
                sp.img.set_alpha(int(255 * min(1.0, (1 - f) * 2.2)))
                self._colar(tela, sp, x, pe_y)
                sp.img.set_alpha(255)
            else:
                self._desenhar_jogador(tela, fase, t, piscando)
        if not pegou:  # o item flutua por cima de todos: é o objetivo, não pode sumir atrás do zagueiro
            img = self.item_img
            tela.blit(img, img.get_rect(center=m.p(ix, iy + math.sin(t * 2.6) * 2.2)))
        for p in self.particulas:
            if p.tipo != "onda":
                self._desenhar_particula(tela, p)

        # por cima de tudo: o aviso de quem persegue e as estrelinhas de quem foi desarmado
        for r in fase.rivais:
            if r[4]:
                px, py = m.p(r[0], r[1] - 28 - 9 + math.sin(t * 5 + r[0] * 0.01) * 1.3)
                tela.blit(self.alerta, self.alerta.get_rect(center=(px, py)))
        if fase.aviso > 0:
            for i in range(3):
                a = t * 5 + i * 2 * math.pi / 3
                px, py = m.p(fase.x + math.cos(a) * 11, fase.y - 36 + math.sin(a) * 3.5)
                img = brilhinho(round(m.v(4.2 if math.sin(a) > 0 else 3.2)), (255, 236, 120))
                tela.blit(img, img.get_rect(center=(px, py)))
        if self.numero == 1:  # ciscos de poeira na luz do fim de tarde
            for x0, y0, fase_c, vel in self.ciscos:
                x = (x0 + t * 6 * vel + 133) % 1066 - 133
                y = y0 + math.sin(t * 0.7 * vel + fase_c) * 6
                img = ponto_suave((255, 226, 170), round(m.v(1.1 * vel) * 2) / 2)
                img.set_alpha(int(40 + 40 * math.sin(t * 1.3 * vel + fase_c)))
                tela.blit(img, img.get_rect(center=m.p(x, y)))
                img.set_alpha(255)
        tela.set_clip(recorte)

    def _pulo(self, t):
        """Altura (lógica) do pulo de comemoração."""
        return abs(math.sin((t - self.pegou_em) * 6.5)) * 6 if self.pegou_em is not None else 0.0

    def _colar(self, tela, sp, x, pe_y, sobe=0.0):
        px, py = self.m.p(x, pe_y - sobe)
        tela.blit(sp.img, (round(px - sp.ax), round(py - sp.ay)))
        if sobe < 0.5 and self.lama:  # pé afundado na lama
            pes = pygame.Rect(int(x) - 10, int(pe_y) - 12, 20, 12)
            if any(pes.colliderect(l) for l in self.lama):
                g = self.pe_lama
                tela.blit(g, g.get_rect(center=self.m.p(x, pe_y - 0.6)))

    def _desenhar_rival(self, tela, j, r, t):
        a = self.atores[j]
        k = self.m.k
        ap = self.ap_rivais[j]
        chave = ("rival", self.numero, j)
        if a.movendo:
            i = int(a.passo / (2 * math.pi) * 8) % 8
            sp = quadro(ap, "corrida", i, a.lado, k, 58, chave)
        else:
            i = int(t / 0.45 + j) % 4
            sp = quadro(ap, "parado", i, a.lado, k, 58, chave)
        self._colar(tela, sp, r[0], r[1] + 30)

    def _desenhar_jogador(self, tela, fase, t, piscando):
        k = self.m.k
        d = fase.lado_bola
        chave = self.chave_jogador
        movendo = fase.passo_bola > 0
        sobe = 0.0
        if self.pegou_em is not None:
            sp = quadro(self.ap_jogador, "comemora", int((t - self.pegou_em) * 6.5 / math.pi) % 2, d, k, 63, chave)
            sobe = self._pulo(t)
        elif movendo and t - self.virou_em < 0.1:
            sp = quadro(self.ap_jogador, "virando", 0, d, k, 63, chave)
        elif movendo:
            sp = quadro(self.ap_jogador, "corrida", int(fase.passo_bola / (2 * math.pi) * 8) % 8, d, k, 63, chave)
        elif fase.aviso > 0:
            sp = quadro(self.ap_jogador, "tonto", int(t * 3) % 2, d, k, 63, chave)
        else:
            sp = quadro(self.ap_jogador, "parado", int(t / 0.45) % 4, d, k, 63, chave)
        atras = fase.dir_y_bola < 0
        if atras:
            self._desenhar_bola(tela, fase)
        if piscando:
            sp.img.set_alpha(95)
        self._colar(tela, sp, fase.x, fase.y + 32, sobe)
        if piscando:
            sp.img.set_alpha(255)
        if not atras:
            self._desenhar_bola(tela, fase)
        if self.bola_solta and t - self.bola_solta[4] < 0.6:
            b = self.bola_solta
            img = self.bolas[int(b[3] * 8) % 8]
            img.set_alpha(int(255 * min(1.0, (0.6 - (t - b[4])) * 4)))
            tela.blit(img, img.get_rect(center=self.m.p(b[0], b[1])))
            img.set_alpha(255)

    def _desenhar_bola(self, tela, fase):
        bx, by, _ = fase.bola_pos()
        giro = fase.rot_bola / (2 * math.pi / 5)
        img = self.bolas[int(giro * 8) % 8]
        tela.blit(img, img.get_rect(center=self.m.p(bx, by)))


def aparencia_jogador(visual):
    """O nosso jogador com o uniforme de uma etapa (as cores do jogo) e o cabelo de franja."""
    return {**visual, "pele": PELE, "cabelo": CABELO, "penteado": "franja", "humor": "focado"}
