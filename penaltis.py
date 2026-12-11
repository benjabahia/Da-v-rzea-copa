"""Parte dos pênaltis (Etapa 4) do Da Várzea à Copa.

Este arquivo é chamado pelo jogo principal (o_sonho_do_hexa.py) quando o jogador chega nos pênaltis.
Ele não abre janela sozinho: desenha na tela interna `tela`, de 960x540, que o jogo principal amplia
para a janela. O jogo principal chama comecar() uma vez e depois, a cada quadro, passa as teclas
para evento() e chama quadro(dt), com os segundos que se passaram desde o quadro anterior. Todo movimento
é calculado por esse tempo, então a jogada tem o mesmo ritmo em computadores rápidos e lentos.
"""
import pygame
import os
import random
import math
from pygame.locals import *

largura = 960
altura = 540

# Os pênaltis desenham nesta tela interna de 960x540; o jogo principal amplia ela para a janela de 1280x720.
tela = pygame.Surface((largura, altura)).convert()

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "imagens")  # todas as imagens ficam na pasta imagens/

# sons que aconteceram neste quadro; o jogo principal toca e limpa a lista
sons_pendentes = []

# ---------------------------------------------------------------- dificuldade e ritmo
VEL_SETA = 42  # graus por segundo
VEL_FORCA = 75  # pontos da barra (de 0 a 100) por segundo
ANGULO_MAX = 38  # até onde a seta gira para cada lado
DUR_CORRIDA = 0.62  # segundos da corrida até a bola
DUR_PREPARO = 0.14  # e da armada do chute, no fim da corrida
TEMPO_REACAO_GOLEIRO = 0.1  # segundos até ele começar a saltar
DUR_SALTO_GOLEIRO = 0.7  # e quanto o salto dura
ALCANCE_GOLEIRO = (45, 125)  # pixels que ele anda para o lado no salto, sorteados entre estes dois
FOLGA_DEFESA = 9  # pixels em volta da bola que ainda contam como defesa


def suave_fim(k):
    """0 a 1, começando rápido e freando no fim."""
    return 1 - (1 - k) ** 2



#Informações sobre o fundo e os objetos
fundo_penalti = pygame.image.load(os.path.join(PASTA, 'estadio_quartas.png')).convert()
gol_img = pygame.image.load(os.path.join(PASTA, 'estadio_inicial', 'gol.png')).convert_alpha()
gol_rect = gol_img.get_bounding_rect()  # a imagem é do tamanho da tela; só esta parte não é transparente
bola = pygame.image.load(os.path.join(PASTA, 'estadio_inicial', 'bola.png')).convert_alpha()
bola = pygame.transform.scale(bola, (52*0.6, 52*0.6))
MARCA_PENALTI = (480, 452)
bola_rect_original = bola.get_rect(midbottom=MARCA_PENALTI)
bola_rect = bola.get_rect(midbottom=MARCA_PENALTI)
_raio_defesa = bola_rect.width // 2 + FOLGA_DEFESA
_bola_defesa = pygame.Surface((_raio_defesa * 2, _raio_defesa * 2), pygame.SRCALPHA)
pygame.draw.circle(_bola_defesa, (255, 255, 255), (_raio_defesa, _raio_defesa), _raio_defesa)
bola_mascara = pygame.mask.from_surface(_bola_defesa)  # a bola, para saber se o goleiro defendeu
AREA_GOL = pygame.Rect(300, 112, 360, 143)


# BARRA NOVA: imagens da barra de força
barra_moldura = pygame.image.load(os.path.join(PASTA, 'barra_moldura.png')).convert_alpha()
barra_cheia = pygame.image.load(os.path.join(PASTA, 'barra_cheia.png')).convert_alpha()

#Informações da seta 
seta_original = pygame.image.load(os.path.join(PASTA, 'seta.png')).convert_alpha()
seta_img = pygame.Surface((seta_original.get_width(), seta_original.get_height() * 2), pygame.SRCALPHA)
seta_img.blit(seta_original, (0, 0))
angulo = 0
sentido_seta = 1

#Informações da intensidade
BARRA = pygame.Rect(560, 300, 22, 130)
força = 0
sentido_forca = 1



#Informações do placar:
placar_imgs = {
    "vazio": pygame.image.load(os.path.join(PASTA, 'placar_vazio.png')).convert_alpha(),
    "gol":   pygame.image.load(os.path.join(PASTA, 'placar_gol.png')).convert_alpha(),
    "erro":  pygame.image.load(os.path.join(PASTA, 'placar_erro.png')).convert_alpha(),
}
placar = ["vazio", "vazio", "vazio"]

def desenhar_placar(tela):
    base = 808 if len(placar) == 3 else 754  # COLETIVA: com 4 cobranças, o placar começa mais à esquerda
    for i, estado in enumerate(placar):
        x = base + i * 54     
        tela.blit(placar_imgs[estado], (x, 18))

def seta(tela, dt):
    global sentido_seta, angulo
    girada = pygame.transform.rotate(seta_img, angulo)
    tela.blit(girada, girada.get_rect(center=bola_rect.center))
    if etapa == "mirando":
        angulo += sentido_seta * VEL_SETA * efeitos["vel_seta_mult"] * dt  # COLETIVA: a pressão acelera a seta
        if abs(angulo) >= ANGULO_MAX:
            sentido_seta = -1 if angulo > 0 else 1
            angulo = max(-ANGULO_MAX, min(ANGULO_MAX, angulo))

def desenhar_barra(tela):
    # BARRA NOVA: a moldura (com o risco da força alta e a palavra FORÇA) e o preenchimento são imagens;
    # do preenchimento, só aparece a parte de baixo, do tamanho da força
    tela.blit(barra_moldura, (BARRA.x - 14, BARRA.y - 14))
    altura_cheia = int(BARRA.height * força / 100)
    if altura_cheia > 0:
        tela.blit(barra_cheia, (BARRA.x, BARRA.bottom - altura_cheia),
                  pygame.Rect(0, BARRA.height - altura_cheia, BARRA.width, altura_cheia))

def movendo_força(dt):
    global força, sentido_forca
    força += sentido_forca * VEL_FORCA * efeitos["vel_forca_mult"] * dt  # COLETIVA: a barra pode encher mais rápido
    if not 0 < força < 100:
        sentido_forca = -1 if força >= 100 else 1
        força = max(0, min(100, força))

def calculando_chute():
    alvo_altura = 238 - força * 1.32 #quanto maior a força, mais alto será, ou seja, menor o y
    dist_y = bola_rect.centery - alvo_altura
    alvo_lateral = bola_rect.centerx - math.tan(math.radians(angulo)) * dist_y
    return (alvo_lateral, alvo_altura)

avanco_bola = 0  # caminho da bola até o alvo, de 0 a 1
def movimento_bola(alvo_lateral, alvo_altura, dt):
    global bola_rect, avanco_bola, chutando, chegou
    inicio_x, inicio_y = bola_rect_original.center
    vel = 200 + força * 4  # pixels por segundo, na vertical
    avanco_bola = min(1, avanco_bola + vel * dt / (inicio_y - alvo_altura))
    if avanco_bola >= 1:
        chutando = False
        chegou = True
    bola_rect = bola.get_rect(center=(round(inicio_x + (alvo_lateral - inicio_x) * avanco_bola),
                                      round(inicio_y + (alvo_altura - inicio_y) * avanco_bola)))

#Resultado
fonte_resultado = pygame.font.Font(None, 110)
resultado = ""

def desenhar_resultado(tela, texto):
    cores = {"GOL!": (250, 215, 40), "DEFENDEU!": (240, 240, 240), "FORA!": (220, 60, 50)}
    cor = cores[texto]
    img = fonte_resultado.render(texto, True, cor)
    contorno = fonte_resultado.render(texto, True, (15, 15, 15))
    centro = (largura // 2, 58)  # no alto, acima do gol: não cobre o jogador nem o goleiro
    r = img.get_rect(center=centro)
    for dx in (-4, 0, 4):           
        for dy in (-4, 0, 4):
            tela.blit(contorno, r.move(dx, dy))
    tela.blit(img, r)                

def nova_cobranca():
    global bola_rect, avanco_bola, chutando, chegou, agarrou, etapa, força, angulo, sentido_forca
    bola_rect = bola.get_rect(midbottom=MARCA_PENALTI)
    avanco_bola = 0
    sentido_forca = 1
    chutando = chegou = agarrou = False
    etapa = "mirando"
    força = 0
    angulo = 0
    preparar_cobranca_coletiva()  # COLETIVA
    goleiro.preparar()
    jogador_chutando.preparar()


class Goleiro(pygame.sprite.Sprite):
    def __init__(self):
        pygame.sprite.Sprite.__init__(self)
        self.sprites_g = []
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_0_parado.png')).convert_alpha())
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_1_agachado.png')).convert_alpha())
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_dir_2_impulso.png')).convert_alpha())
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_dir_3_mergulho_alto.png')).convert_alpha())
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_dir_4_mergulho_baixo.png')).convert_alpha())
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_dir_5_caido.png')).convert_alpha())
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_esq_2_impulso.png')).convert_alpha())
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_esq_3_mergulho_alto.png')).convert_alpha())
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_esq_4_mergulho_baixo.png')).convert_alpha())
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_esq_5_caido.png')).convert_alpha())
        # PULO PARA CIMA: três quadros novos (índices 10, 11 e 12)
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_cima_2_impulso.png')).convert_alpha())
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_cima_3_salto.png')).convert_alpha())
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_cima_4_aterrissa.png')).convert_alpha())
        self.sequencias = {
            "direita_alto":  [1, 2, 3, 5],
            "direita_baixo": [1, 2, 4, 5],
            "esquerda_alto": [1, 6, 7, 9],
            "esquerda_baixo": [1, 6, 8, 9],
            "cima": [1, 10, 11, 12],  # PULO PARA CIMA: agacha, impulsiona, salta e volta ao chão de braços erguidos
        }
        self.pes = (480, 258)
        altura_ideal = 110 / self.sprites_g[0].get_height()
        self.sprites_g = [pygame.transform.smoothscale(img, (round(img.get_width() * altura_ideal), round(img.get_height() * altura_ideal))) for img in self.sprites_g]
        self.mascaras = [pygame.mask.from_surface(img) for img in self.sprites_g]
        self.preparar()

    def preparar(self):
        """Volta para o meio do gol, em pé."""
        self.pulo = None
        self.tempo = 0  # segundos desde o chute
        self.lado = 0
        self.alcance = 0
        self.posicionar(0, 0, 0)

    def posicionar(self, momento, dx, sobe):
        self.momento = momento
        self.image = self.sprites_g[momento]
        self.rect = self.image.get_rect(midbottom=(round(self.pes[0] + dx), round(self.pes[1] - sobe)))

    def defendeu(self, mascara, rect):
        """Só conta se a bola chegar no desenho do goleiro, e não na parte transparente da imagem."""
        return self.mascaras[self.momento].overlap(mascara, (rect.x - self.rect.x, rect.y - self.rect.y)) is not None

    def agarrando(self, pulo=None):
        # COLETIVA: pulo vem de sortear_pulo(); "meio" = o goleiro fica parado no centro
        if pulo == "meio":
            self.preparar()
            return
        if pulo is None:
            # PULO PARA CIMA: chances iguais de pular para a direita, para a esquerda ou para cima
            lado = random.choice(["direita", "esquerda", "cima"])
            pulo = lado if lado == "cima" else lado + random.choice(["_alto", "_baixo"])
        self.pulo = pulo
        self.tempo = 0
        # PULO PARA CIMA: o goleiro sobe sem sair do meio
        self.alcance = random.uniform(*ALCANCE_GOLEIRO)
        self.lado = 1 if pulo.startswith("direita") else -1 if pulo.startswith("esquerda") else 0

    def update(self, dt):
        if self.pulo is None:
            return
        self.tempo += dt
        k = (self.tempo - TEMPO_REACAO_GOLEIRO) / DUR_SALTO_GOLEIRO  # 0 a 1 durante o salto
        if k < 0:
            quadro_pulo = 0  # agacha
        elif k < 0.22:
            quadro_pulo = 1  # impulsiona
        elif k < 0.9:
            quadro_pulo = 2  # no ar
        else:
            quadro_pulo = 3  # no chão
        k = max(0, min(1, k))
        altura_pulo = 8 if self.pulo.endswith("baixo") else 44
        self.posicionar(self.sequencias[self.pulo][quadro_pulo], self.lado * self.alcance * suave_fim(k),
                        altura_pulo * math.sin(math.pi * k))

INICIO_CORRIDA = (200, 300)  # canto de cima, à esquerda, da imagem do jogador
PONTO_CHUTE = (366, 270)  # e onde ele está quando o pé encosta na bola

class Jogador_Chute(pygame.sprite.Sprite):
   
    def __init__(self):
        pygame.sprite.Sprite.__init__(self)
        self.sprites = []
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_0_parado.png')).convert_alpha())
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_1_corrida_a.png')).convert_alpha())
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_2_corrida_b.png')).convert_alpha())
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_3_preparo.png')).convert_alpha())
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_4_contato.png')).convert_alpha())
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_5_finalizacao.png')).convert_alpha())
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_6_comemorando.png')).convert_alpha())
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_7_lamento_a.png')).convert_alpha())
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_8_lamento_b.png')).convert_alpha())
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_9_lamento_c.png')).convert_alpha())
        self.preparar()

    def preparar(self):
        """Volta para o lugar de onde começa a corrida."""
        self.animar = False
        self.tempo = 0            # segundos desde o começo da corrida
        self.tocou_bola = False   # fica True no quadro em que o pé encosta na bola
        self.reacao = None        # "comemorar" ou "lamentar", depois que a bola chega
        self.passo_reacao = 0
        self.x, self.y = INICIO_CORRIDA
        self.posicionar(0)

    def posicionar(self, indice, sobe=0):
        self.image = self.sprites[indice]
        self.rect = self.image.get_rect(topleft=(round(self.x), round(self.y - sobe)))

    def reagir(self, tipo):
        """tipo: "comemorar" (gol) ou "lamentar" (defesa ou fora). Começa quando a bola chega."""
        self.animar = False
        self.reacao = tipo
        self.passo_reacao = 0

    def chute(self):
        self.preparar()
        self.animar = True

    def update(self, dt):
        if self.animar:
            antes = self.tempo
            self.tempo += dt
            fim_corrida = DUR_CORRIDA
            contato = DUR_CORRIDA + DUR_PREPARO
            k = min(1, self.tempo / contato)
            k = k * (0.6 + 0.4 * k)  # arranca devagar e chega acelerando
            self.x = INICIO_CORRIDA[0] + (PONTO_CHUTE[0] - INICIO_CORRIDA[0]) * k
            self.y = INICIO_CORRIDA[1] + (PONTO_CHUTE[1] - INICIO_CORRIDA[1]) * k
            if self.tempo < fim_corrida:
                passada = self.tempo / 0.105
                self.posicionar(1 + int(passada) % 2, 5 * abs(math.sin(math.pi * passada)))
            elif self.tempo < contato:
                self.posicionar(3)
            else:
                if antes < contato:
                    self.tocou_bola = True
                depois = self.tempo - contato
                self.x += 12 * suave_fim(min(1, depois / 0.3))  # o corpo segue um pouco depois do chute
                self.posicionar(4 if depois < 0.08 else 5 if depois < 0.6 else 0)
        elif self.reacao == "comemorar":
            self.passo_reacao += 4 * dt
            self.posicionar(6, abs(math.sin(self.passo_reacao * 3)) * 14)  # pulinhos de alegria
        elif self.reacao == "lamentar":
            self.passo_reacao = min(2.99, self.passo_reacao + 2.4 * dt)
            self.posicionar(7 + int(self.passo_reacao))  # lamento a -> b -> c


# ==================== CONFETES (tela de campeão) ====================
# Cada confete cai, balança pros lados, gira e "vira" no ar.
CORES_CONFETE = [(250, 215, 40), (30, 150, 70), (250, 250, 250), (40, 80, 190)]

class Confete:
    def __init__(self):
        self.resetar(no_topo=False)

    def resetar(self, no_topo=True):
        self.x = random.uniform(0, largura)
        # no começo espalha pela tela toda; depois renasce logo acima do topo
        self.y = random.uniform(-40, -10) if no_topo else random.uniform(-altura, altura)
        self.vel_y = random.uniform(0.3, 0.8)          # velocidade de queda
        self.balanco = random.uniform(0, math.tau)
        self.vel_balanco = random.uniform(0.009, 0.021) # rapidez do vai-e-vem
        self.amplitude = random.uniform(0.2, 0.55)      # quanto balança pros lados
        self.angulo = random.uniform(0, 360)
        self.vel_giro = random.uniform(-1.8, 1.8)
        self.virada = random.uniform(0, math.tau)
        self.cor = random.choice(CORES_CONFETE)
        self.largura = random.randint(6, 11)
        self.altura = random.randint(3, 6)

    def update(self):
        self.y += self.vel_y
        self.balanco += self.vel_balanco
        self.x += math.sin(self.balanco) * self.amplitude
        self.angulo += self.vel_giro
        self.virada += 0.045
        if self.y > altura + 20:                       # saiu por baixo: volta lá em cima
            self.resetar(no_topo=True)

    def desenhar(self, tela):
        esticado = abs(math.cos(self.virada))
        w = max(1, int(self.largura * esticado))
        papel = pygame.Surface((w, self.altura), pygame.SRCALPHA)
        cor = self.cor if math.cos(self.virada) > 0 else tuple(int(c * 0.75) for c in self.cor)
        papel.fill(cor)
        papel = pygame.transform.rotate(papel, self.angulo)
        tela.blit(papel, papel.get_rect(center=(self.x, self.y)))

confetes = [Confete() for _ in range(180)]
# ====================================================================

todas_as_sprites = pygame.sprite.Group()
jogador_chutando = Jogador_Chute()
goleiro = Goleiro()
todas_as_sprites.add(jogador_chutando)
todas_as_sprites.add(goleiro)
    
chutando = False
chegou = False
agarrou = False
vitoria = False
fundo_jogo = True
contagem = 0
pontuacao = 0
etapa = "mirando"
estadio_atual = "oitavas"
fase = 1
rodada_concluida = False
aguardando = False
campeao = False  # TELA DE CAMPEÃO: fica True quando vence a final; o jogo principal mostra a tela de campeão

FASES = ['quartas', 'semifinal', 'final']  # as oitavas saíram do jogo

# ==================== COLETIVA DE IMPRENSA: efeitos nos pênaltis ====================
# A coletiva (no o_sonho_do_hexa.py) acontece antes da semifinal e antes da final. O que o jogador
# responde muda os pênaltis da fase seguinte:
#   reserva          -> o reserva, nervoso, bate a 1ª cobrança (e, se a fase pede 3 gols, há 1 cobrança extra)
#   vel_seta_mult    -> a seta gira mais rápido
#   vel_forca_mult   -> a barra de força enche mais rápido
#   leitura_goleiro  -> chance de o goleiro pular para o lado certo
EFEITOS_PADRAO = {"reserva": False, "vel_seta_mult": 1.0, "vel_forca_mult": 1.0, "leitura_goleiro": 0.0, "alertas": []}
efeitos = dict(EFEITOS_PADRAO)
total_cobrancas = 3
ia_tempo = 0  # segundos desde que o reserva começou a mirar
ia_alvo_angulo = 0
ia_alvo_forca = 0
fonte_aviso = pygame.font.Font(None, 30)
fonte_reserva = pygame.font.Font(None, 34)


def gols_para_passar():
    return 2 if fase == 1 else 3  # quartas: 2 gols; semifinal e final: 3


def eh_vez_reserva():
    return efeitos["reserva"] and contagem == 0


def preparar_cobranca_coletiva():
    """Chamada a cada nova cobrança: na vez do reserva, sorteia onde ele vai errar."""
    global ia_tempo, ia_alvo_angulo, ia_alvo_forca
    ia_tempo = 0
    if eh_vez_reserva():
        if random.random() < 0.5:  # isola por cima do travessão
            ia_alvo_angulo, ia_alvo_forca = random.choice([-10, 10]), 97
        else:  # chuta para fora, ao lado da trave
            ia_alvo_angulo, ia_alvo_forca = random.choice([-37, 37]), 58


def jogada_do_reserva(dt):
    """O reserva trava a seta e a força sozinho (o ESPAÇO não funciona na vez dele)."""
    global etapa, ia_tempo
    ia_tempo += dt
    if etapa == "mirando" and ia_tempo > 0.55 and abs(angulo - ia_alvo_angulo) < 2.5:
        etapa = "força"
    elif etapa == "força" and força >= ia_alvo_forca:
        etapa = "chutando"
        jogador_chutando.chute()


def sortear_pulo():
    """Com a mídia em crise ou em euforia, o goleiro às vezes lê para onde a seta aponta."""
    if efeitos["leitura_goleiro"] > 0 and random.random() < efeitos["leitura_goleiro"]:
        if angulo > 10:  # seta para a esquerda
            return random.choice(["esquerda_alto", "esquerda_baixo"])
        if angulo < -10:
            return random.choice(["direita_alto", "direita_baixo"])
        return "meio"
    return None  # pulo sorteado, como antes


def desenhar_textos_coletiva(tela):
    """RESERVA em cima do batedor e, embaixo, a situação vinda da coletiva."""
    if eh_vez_reserva() or (efeitos["reserva"] and contagem == 1 and resultado):
        img = fonte_reserva.render("RESERVA", True, (255, 130, 80))
        r = img.get_rect(midbottom=(jogador_chutando.rect.centerx, jogador_chutando.rect.top - 4))
        tela.blit(fonte_reserva.render("RESERVA", True, (15, 15, 15)), r.move(2, 2))
        tela.blit(img, r)
    if eh_vez_reserva():
        linha, cor = "NO BANCO: o reserva bate a 1ª cobrança!", (255, 160, 90)
    elif efeitos["alertas"]:
        linha, cor = "Coletiva: " + "  |  ".join(efeitos["alertas"][:2]), (255, 190, 120)
    else:
        return
    img = fonte_aviso.render(linha, True, cor)
    faixa = pygame.Surface((img.get_width() + 30, 34), pygame.SRCALPHA)
    faixa.fill((10, 12, 24, 190))
    faixa.blit(img, img.get_rect(center=(faixa.get_width() // 2, 17)))
    tela.blit(faixa, faixa.get_rect(midbottom=(largura // 2, altura - 6)))


def proxima_fase(novos_efeitos):
    """Depois da coletiva: começa a próxima fase com os efeitos dela."""
    global fase, fundo_jogo, efeitos
    efeitos = novos_efeitos
    fase += 1
    iniciar_fase()
    fundo_jogo = True
    sons_pendentes.extend(["apito", "iniciar_torcida"])
# =====================================================================================

def carregar_tela(nome):
    return pygame.image.load(os.path.join(PASTA, nome)).convert()

def iniciar_fase():
    global fundo_penalti, placar, contagem, pontuacao, resultado, estado, aguardando, total_cobrancas
    fundo_penalti = carregar_tela(f"estadio_{FASES[fase - 1]}.png")
    # COLETIVA: se o reserva começa batendo numa fase de 3 gols, o titular ganha 1 cobrança extra
    total_cobrancas = 3 + (1 if efeitos["reserva"] and gols_para_passar() == 3 else 0)
    placar = ["vazio"] * total_cobrancas
    contagem = 0
    pontuacao = 0
    resultado = ""
    aguardando = False
    estado = "jogando"
    nova_cobranca()

def tela_do_fim(venceu):
    if venceu:
        return ["tela_vitoria_semifinal.png", "tela_vitoria_final.png", "tela_campeao.png"][fase - 1]
    if fase == 1:
        return "tela_derrota_oitavas_quartas.png"
    if fase == 2:
        if pontuacao >= 2:
            return "tela_derrota_semifinal_3lugar.png"
        return "tela_derrota_semifinal_4lugar.png"
    return "tela_derrota_final.png"

# ==================== AVISO "PRESSIONE ESPAÇO PARA CONTINUAR" ====================
aviso_img = pygame.image.load(os.path.join(PASTA, 'aviso_continuar.png')).convert_alpha()
aviso_rect = aviso_img.get_rect(center=(largura // 2, altura - 42))
# ==================================================================================


def comecar():
    """Começa os pênaltis do zero, nas oitavas."""
    global fase, fundo_jogo, vitoria, efeitos, campeao
    fase = 1
    campeao = False  # TELA DE CAMPEÃO
    efeitos = dict(EFEITOS_PADRAO)  # COLETIVA: as quartas começam sem efeitos
    fundo_jogo = True
    vitoria = False
    iniciar_fase()
    sons_pendentes.extend(["apito", "iniciar_torcida"])


def evento(event):
    """Trata uma tecla. Devolve "enem" (perdeu e apertou espaço), "menu" (campeão e apertou R),
    "coletiva" (passou de fase e apertou espaço) ou None."""
    global etapa, fase, fundo_jogo
    if event.type != KEYDOWN:
        return None
    if fundo_jogo:
        if event.key == K_SPACE and not eh_vez_reserva():  # COLETIVA: na vez do reserva, ele bate sozinho
            if etapa == "mirando":
                etapa = "força"
            elif etapa == "força":
                etapa = "chutando"
                jogador_chutando.chute()
    else:
        if vitoria and event.key == K_SPACE and fase < 3:
            return "coletiva"  # COLETIVA: antes da próxima fase, a coletiva; depois o jogo chama proxima_fase()
        elif not vitoria and event.key == K_SPACE:
            return "enem"  # depois da tela de derrota vem a tela do ENEM
        elif vitoria and fase == 3 and event.key == K_r:
            return "menu"  # campeão: R volta para o começo do jogo
    return None


def quadro(dt):
    """Atualiza e desenha um quadro dos pênaltis. dt: segundos desde o quadro anterior."""
    global chutando, chegou, agarrou, resultado, aguardando, inicio_espera, contagem, pontuacao
    global alvo_lateral, alvo_altura, rodada_concluida, vitoria, tela_fim, fundo_jogo, campeao

    if not fundo_jogo:
        tela.blit(tela_fim, (0, 0))
        # ===== CONFETES: só na tela de campeão =====
        if vitoria and fase == 3:
            for c in confetes:
                c.update()
                c.desenhar(tela)
        # ===========================================
        # ===== AVISO: nas telas em que o ESPAÇO continua (vitória nas quartas e na semi, e derrotas) =====
        if (vitoria and fase < 3) or not vitoria:
            tela.blit(aviso_img, aviso_rect)  # para piscar, coloque esta linha dentro de um if
        # ===========================================================================================
        return

    tela.blit(fundo_penalti, (0, 0))
    tela.blit(gol_img, gol_rect, gol_rect)
    tela.blit(bola, bola_rect)
    desenhar_placar(tela)

    if chutando:
        movimento_bola(alvo_lateral, alvo_altura, dt)

    if eh_vez_reserva() and etapa in ("mirando", "força"):  # COLETIVA
        jogada_do_reserva(dt)

    if etapa == "mirando":
        seta(tela, dt)

    elif etapa == "força":
        seta(tela, dt)
        desenhar_barra(tela)
        movendo_força(dt)
    if jogador_chutando.tocou_bola:
        jogador_chutando.tocou_bola = False
        alvo_lateral, alvo_altura = calculando_chute()
        chutando = True
        goleiro.agarrando(sortear_pulo())  # COLETIVA: o goleiro pode ler o canto
        sons_pendentes.append("chute")

    if chegou:
        chegou = False
        if goleiro.defendeu(bola_mascara, bola_rect.inflate(FOLGA_DEFESA * 2, FOLGA_DEFESA * 2)):
            agarrou = True
        if AREA_GOL.contains(bola_rect):
            if not agarrou:
                resultado = "GOL!" 
                placar[contagem] = 'gol'
                pontuacao += 1 
                sons_pendentes.append("gol")
                jogador_chutando.reagir("comemorar")
            else:
                resultado = "DEFENDEU!"
                placar[contagem] = 'erro'
                sons_pendentes.append("lamento")
                jogador_chutando.reagir("lamentar")
        else:
            resultado = "FORA!"
            placar[contagem] = 'erro'
            sons_pendentes.append("lamento")
            jogador_chutando.reagir("lamentar")
        aguardando = True
        inicio_espera = pygame.time.get_ticks()
        contagem += 1
    if aguardando and pygame.time.get_ticks() - inicio_espera >= 2500:
            aguardando = False 
            rodada_concluida = True
            resultado = ""
            if contagem == total_cobrancas:  # COLETIVA: 3 cobranças, ou 4 com o reserva
                vitoria = pontuacao >= gols_para_passar()  # quartas: 2 gols; semifinal e final: 3
                if vitoria and fase == 3:  # TELA DE CAMPEÃO: agora é desenhada pelo jogo principal
                    campeao = True
                else:
                    tela_fim = carregar_tela(tela_do_fim(vitoria))
                fundo_jogo = False
                sons_pendentes.append("parar_torcida")
                if vitoria and fase == 3:
                    sons_pendentes.append("vitoria")
                elif not vitoria:
                    sons_pendentes.append("derrota")
            else:
                nova_cobranca()

    if fundo_jogo:
        todas_as_sprites.draw(tela)
        if resultado:  # depois dos sprites, para o jogador não cobrir o GOL!, DEFENDEU! ou FORA!
            desenhar_resultado(tela, resultado)
        desenhar_textos_coletiva(tela)  # COLETIVA
    todas_as_sprites.update(dt)
