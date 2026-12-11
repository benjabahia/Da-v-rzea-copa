"""Funções de conta reaproveitadas em várias telas: interpolação, limites, curvas e texto."""
import math


def lerp(a, b, k):
    return a + (b - a) * k


def lerp_cor(c1, c2, k):
    return tuple(int(lerp(a, b, k)) for a, b in zip(c1, c2))


def limitar(v, lo, hi):
    return max(lo, min(hi, v))


def cor_em(paradas, k):
    """Cor de um gradiente com paradas [(posição de 0 a 1, cor), ...]."""
    k = limitar(k, 0, 1)
    for (p1, c1), (p2, c2) in zip(paradas, paradas[1:]):
        if k <= p2:
            return lerp_cor(c1, c2, (k - p1) / (p2 - p1) if p2 > p1 else 0)
    return paradas[-1][1]


def cotovelo(ombro, mao, l1, l2, lado):
    """Cinemática inversa de dois ossos: onde fica o cotovelo, dobrado para fora do corpo."""
    (sx, sy), (hx, hy) = ombro, mao
    dist = math.hypot(hx - sx, hy - sy) or 1
    ux, uy = (hx - sx) / dist, (hy - sy) / dist
    d = min(dist, l1 + l2 - 0.01)
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    nx, ny = -uy, ux
    if nx * lado < 0:
        nx, ny = -nx, -ny
    return sx + ux * a + nx * h, sy + uy * a + ny * h


def estrela(cx, cy, r_fora, r_dentro, pontas=5, giro=-math.pi / 2):
    return [(cx + math.cos(giro + i * math.pi / pontas) * (r_fora if i % 2 == 0 else r_dentro),
             cy + math.sin(giro + i * math.pi / pontas) * (r_fora if i % 2 == 0 else r_dentro))
            for i in range(pontas * 2)]


def arco_pontos(cx, cy, rx, ry, a0, a1, n):
    return [(cx + math.cos(a0 + (a1 - a0) * i / n) * rx, cy + math.sin(a0 + (a1 - a0) * i / n) * ry)
            for i in range(n + 1)]


def ponto_bezier(a, c, b, k):
    return ((1 - k) ** 2 * a[0] + 2 * (1 - k) * k * c[0] + k * k * b[0],
            (1 - k) ** 2 * a[1] + 2 * (1 - k) * k * c[1] + k * k * b[1])


def quebrar_texto(msg, f, max_largura):
    """Divide um texto em linhas que caibam dentro de max_largura pixels."""
    linhas = []
    atual = ""
    for palavra in msg.split():
        tentativa = f"{atual} {palavra}".strip()
        if f.size(tentativa)[0] <= max_largura:
            atual = tentativa
        else:
            if atual:
                linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas
