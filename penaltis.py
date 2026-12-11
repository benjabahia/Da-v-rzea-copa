"""Parte dos pênaltis (Etapa 4) do Da Várzea à Copa.

Este arquivo é chamado pelo jogo principal (o_sonho_do_hexa.py) quando o jogador chega nos pênaltis.
Ele não abre janela sozinho: desenha na tela interna `tela`, de 960x540, que o jogo principal amplia
para a janela. O jogo principal chama comecar() uma vez e depois, a cada quadro, passa as teclas
para evento() e chama quadro().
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

#Informações sobre o fundo e os objetos
fundo_penalti = pygame.image.load(os.path.join(PASTA, 'estadio_quartas.png')).convert()
gol_img = pygame.image.load(os.path.join(PASTA, 'estadio_inicial', 'gol.png')).convert_alpha()
# Informações da bola (tamanho original e reduzido ao chegar no gol)
bola_base = pygame.image.load(os.path.join(PASTA, 'estadio_inicial', 'bola.png')).convert_alpha()
bola_base = pygame.transform.scale(bola_base, (round(52 * 0.6), round(52 * 0.6)))
bola = bola_base
bola_mask = pygame.mask.from_surface(bola)
MARCA_PENALTI = (480, 452)
bola_rect_original = bola.get_rect(midbottom=MARCA_PENALTI)
bola_rect = bola.get_rect(midbottom=MARCA_PENALTI)
AREA_GOL = pygame.Rect(300, 112, 360, 143)


#Informações da seta 
seta_original = pygame.image.load(os.path.join(PASTA, 'seta.png')).convert_alpha()
seta_img = pygame.Surface((seta_original.get_width(), seta_original.get_height() * 2), pygame.SRCALPHA)
seta_img.blit(seta_original, (0, 0))
angulo = 0
ANGULO_MAX = 45
ANGULO_MIN = -45   
girando_direita = True
girando_esquerda = False

#Informações da intensidade
BARRA = pygame.Rect(560, 300, 22, 130)
força = 0
vel_força = 0.5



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

def seta(tela):
    global clicou, girando_direita, girando_esquerda, angulo
    girada = pygame.transform.rotate(seta_img, angulo)
    tela.blit(girada, girada.get_rect(center=bola_rect.center))
    vel_seta = 0.3 * efeitos["vel_seta_mult"]  # COLETIVA: a pressão acelera a seta
    if etapa == "mirando":
        if girando_direita:
            angulo += vel_seta
            if angulo >= ANGULO_MAX:
                girando_direita = False
                girando_esquerda = True
        if girando_esquerda:
            angulo -= vel_seta
            if angulo <= ANGULO_MIN:
                girando_esquerda = False 
                girando_direita = True
        
def desenhar_barra(tela):
    pygame.draw.rect(tela, (15, 15, 15), BARRA.inflate(8, 8), border_radius=6)
    pygame.draw.rect(tela, (50, 40, 35), BARRA, border_radius=4)
    altura_cheia = int(BARRA.height * força / 100)
    cheia = pygame.Rect(BARRA.x, BARRA.bottom - altura_cheia, BARRA.width, altura_cheia)

    if força < 50:
        cor = (30, 150, 70)
    elif força < 80:
        cor = (250, 215, 40)
    else:
        cor = (220, 50, 40)
    pygame.draw.rect(tela, cor, cheia, border_radius=4)

    y_limite = BARRA.bottom - int(BARRA.height * 0.8)
    pygame.draw.line(tela, (255, 255, 255), (BARRA.x - 4, y_limite), (BARRA.right + 4, y_limite), 2) #risco da força alta

def movendo_força():
    global força, vel_força
    força += vel_força
    if força >= 100:
        vel_força = -vel_força
    if força <= 0:
        vel_força = -vel_força

def calculando_chute():
    alvo_altura = 238 - força * 1.32 #quanto maior a força, mais alto será, ou seja, menor o y
    dist_y = bola_rect.centery - alvo_altura
    alvo_lateral = bola_rect.centerx - math.tan(math.radians(angulo)) * dist_y
    return (alvo_lateral, alvo_altura)

desloc_x = 0
desloc_y = 0
rebote_vx = 0
rebote_vy = 0
pos_bola_x = float(bola_rect_original.centerx)
pos_bola_y = float(bola_rect_original.centery)

def atualizar_bola_visual(escala):
    global bola, bola_mask
    tam = max(12, round(bola_base.get_width() * escala))
    bola = pygame.transform.smoothscale(bola_base, (tam, tam))
    bola_mask = pygame.mask.from_surface(bola)

def movimento_bola(alvo_lateral, alvo_altura):
    global bola_rect, desloc_x, desloc_y, chutando, chegou, pos_bola_x, pos_bola_y
    inicio_x, inicio_y = bola_rect_original.center
    dist_total_y = max(1.0, inicio_y - alvo_altura)
    vel_y = 1.8 + força / 45
    vel_x = (alvo_lateral - inicio_x) / (dist_total_y / vel_y)
    desloc_x += vel_x
    desloc_y -= vel_y

    progresso = min(1.0, max(0.0, -desloc_y / dist_total_y))
    escala = 1.0 - 0.28 * progresso
    atualizar_bola_visual(escala)

    arco = math.sin(progresso * math.pi) * 18
    pos_bola_x = inicio_x + desloc_x
    pos_bola_y = inicio_y + desloc_y - arco

    if progresso >= 1.0:
        pos_bola_x = float(alvo_lateral)
        pos_bola_y = float(alvo_altura)
        chutando = False
        chegou = True
    bola_rect = bola.get_rect(center=(round(pos_bola_x), round(pos_bola_y)))

def movimento_pos_chute():
    """Continuação suave da bola após chegar ao gol (rebote na defesa, queda na rede ou saída)."""
    global bola_rect, pos_bola_x, pos_bola_y, rebote_vx, rebote_vy
    if rebote_vx == 0 and rebote_vy == 0:
        return
    pos_bola_x += rebote_vx
    pos_bola_y += rebote_vy
    rebote_vx *= 0.985
    rebote_vy *= 0.985
    if abs(rebote_vx) < 0.04 and abs(rebote_vy) < 0.04:
        rebote_vx = 0
        rebote_vy = 0
    bola_rect = bola.get_rect(center=(round(pos_bola_x), round(pos_bola_y)))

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
    global bola, bola_mask, bola_rect, desloc_x, desloc_y, chutando, chegou, agarrou, etapa, força, angulo
    global rebote_vx, rebote_vy, pos_bola_x, pos_bola_y
    bola = bola_base
    bola_mask = pygame.mask.from_surface(bola)
    bola_rect = bola.get_rect(midbottom=MARCA_PENALTI)
    pos_bola_x, pos_bola_y = float(bola_rect.centerx), float(bola_rect.centery)
    desloc_x = desloc_y = 0
    rebote_vx = rebote_vy = 0
    chutando = chegou = agarrou = False
    etapa = "mirando"
    força = 0
    angulo = 0
    preparar_cobranca_coletiva()  # COLETIVA
    goleiro.pulo = None
    goleiro.agarrar = False
    goleiro.atual = 0
    goleiro.x = goleiro.pes[0]
    goleiro.y = goleiro.pes[1]
    goleiro.altura_pulo = 0
    goleiro.image = goleiro.sprites_g[0]
    goleiro.mask = goleiro.masks_g[0]
    goleiro.rect = goleiro.image.get_rect(midbottom=goleiro.pes)
    jogador_chutando.animar = False
    jogador_chutando.chute_disparado = False
    jogador_chutando.reacao = None
    jogador_chutando.atual = 0
    jogador_chutando.image = jogador_chutando.sprites[0]
    jogador_chutando.x, jogador_chutando.y = 200, 300
    jogador_chutando.rect.topleft = (200, 300)


class Goleiro(pygame.sprite.Sprite):
    def __init__(self):
        pygame.sprite.Sprite.__init__(self)
        self.sprites_g = []
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_0_parado.png')))
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_1_agachado.png')))
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_dir_2_impulso.png')))
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_dir_3_mergulho_alto.png')))
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_dir_4_mergulho_baixo.png')))
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_dir_5_caido.png')))
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_esq_2_impulso.png')))
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_esq_3_mergulho_alto.png')))
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_esq_4_mergulho_baixo.png')))
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_esq_5_caido.png')))
        # PULO PARA CIMA: três quadros novos (índices 10, 11 e 12)
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_cima_2_impulso.png')))
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_cima_3_salto.png')))
        self.sprites_g.append(pygame.image.load(os.path.join(PASTA, 'sprites_goleiro', 'goleiro_cima_4_aterrissa.png')))
        self.sequencias = {
            "direita_alto":   [1, 2, 3, 5],
            "direita_medio":  [1, 2, 3, 5],
            "direita_baixo":  [1, 2, 4, 5],
            "esquerda_alto":  [1, 6, 7, 9],
            "esquerda_medio": [1, 6, 7, 9],
            "esquerda_baixo": [1, 6, 8, 9],
            "meio_alto":      [1, 10, 11, 12],
            "meio_medio":     [1, 10, 11, 12],
            "meio_baixo":     [0, 1, 1, 0],
        }
        self.alturas_pulo = {
            "baixo": 0,
            "medio": 34,
            "alto": 70,
        }
        self.atual = 0
        self.pes = (480, 258)
        self.pulo = None
        self.x = self.pes[0]
        self.y = self.pes[1]
        self.vel_x = 0
        self.vel_anim = 0.026
        self.altura_pulo = 0
        altura_ideal = 110 / self.sprites_g[0].get_height()
        self.sprites_g = [pygame.transform.scale(img, (round(img.get_width() * altura_ideal), round(img.get_height() * altura_ideal))) for img in self.sprites_g]
        self.masks_g = [pygame.mask.from_surface(img) for img in self.sprites_g]
        self.image = self.sprites_g[0]
        self.mask = self.masks_g[0]
        self.rect = self.image.get_rect(midbottom=self.pes)
        
        
        self.agarrar = False 
    def agarrando(self, pulo=None):
        # COLETIVA: pulo pode vir de sortear_pulo()
        if pulo == "meio":
            pulo = "meio_baixo"
        if pulo is None:
            lado = random.choice(["direita", "esquerda", "meio"])
            altura_pulo = random.choice(["baixo", "medio", "alto"])
            pulo = f"{lado}_{altura_pulo}"
        self.agarrar = True
        self.pulo = pulo
        nivel = pulo.split("_")[-1]
        if pulo.startswith("meio"):
            self.altura_pulo = 0 if nivel == "baixo" else (18 if nivel == "medio" else 28)
        else:
            self.altura_pulo = self.alturas_pulo.get(nivel, 0)
        config_fase = {
            1: (1.50, 0.024),
            2: (2.00, 0.024),
            3: (2.35, 0.024),
        }
        vel_lado, self.vel_anim = config_fase.get(fase, (2.15, 0.029))
        if self.pulo.startswith('direita'):
            self.vel_x = vel_lado
        elif self.pulo.startswith('esquerda'):
            self.vel_x = -vel_lado
        else:
            self.vel_x = 0
    def update(self):
        self.y = self.pes[1]
        if self.agarrar:
            sequencia = self.sequencias[self.pulo]
            self.atual += self.vel_anim
            if self.atual >= len(sequencia):
                self.atual = len(sequencia) - 1
                self.agarrar = False
            if 1 <= self.atual < len(sequencia) - 1:
                self.x = max(325, min(635, self.x + self.vel_x))
                progresso = (self.atual - 1) / (len(sequencia) - 2)
                self.y = self.pes[1] - math.sin(progresso * math.pi) * self.altura_pulo
            momento = sequencia[int(self.atual)]
        elif self.pulo is None:
            momento = 0
        else:
            momento = self.sequencias[self.pulo][-1]
        self.image = self.sprites_g[momento]
        self.mask = self.masks_g[momento]
        self.rect = self.image.get_rect(midbottom=(round(self.x), round(self.y)))

class Jogador_Chute(pygame.sprite.Sprite):
   
    def __init__(self):
        pygame.sprite.Sprite.__init__(self)
        self.sprites = []
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_0_parado.png')))
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_1_corrida_a.png')))
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_2_corrida_b.png')))
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_3_preparo.png')))
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_4_contato.png')))
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_5_finalizacao.png')))
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_6_comemorando.png')))
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_7_lamento_a.png')))
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_8_lamento_b.png')))
        self.sprites.append(pygame.image.load(os.path.join(PASTA, 'sprites_chute', 'chute_9_lamento_c.png')))
        self.sprites = [pygame.transform.scale(img, (round(160 * 0.85), round(210 * 0.85))) for img in self.sprites]
        self.atual = 0
        self.image = self.sprites[self.atual]
        self.rect = self.image.get_rect()
        self.rect.topleft = 200, 300
        self.vel_x = 0.91
        self.vel_y = -0.094
        self.x, self.y = self.rect.topleft
        self.animar = False
        self.chute_disparado = False
        self.reacao = None        # "comemorar" ou "lamentar", depois que a bola chega
        self.passo_reacao = 0

    def reagir(self, tipo):
        """tipo: "comemorar" (gol) ou "lamentar" (defesa ou fora). Começa quando o chute termina."""
        self.reacao = tipo
        self.passo_reacao = 0

    def chute(self):
        self.animar = True
        self.chute_disparado = False
        self.atual = 0
        self.x, self.y = 200, 300

    def update(self):
        global chutou
        if self.animar:
            self.atual = self.atual + 0.025
            self.x += self.vel_x 
            self.y += self.vel_y
            self.rect.topleft = (round(self.x), round(self.y))
            if self.atual >= 6:
                self.atual = 5
                self.animar = False
                chutou = True
            self.image = self.sprites[int(self.atual // 1)]
        elif self.reacao == "comemorar":
            self.passo_reacao += 0.02
            self.image = self.sprites[6]  # chute_6_comemorando
            pulo = abs(math.sin(self.passo_reacao * 3)) * 14  # pulinhos de alegria
            self.rect.topleft = (round(self.x), round(self.y - pulo))
        elif self.reacao == "lamentar":
            self.passo_reacao = min(2.99, self.passo_reacao + 0.012)
            self.image = self.sprites[7 + int(self.passo_reacao)]  # lamento a -> b -> c
            self.rect.topleft = (round(self.x), round(self.y))


# ==================== CONFETES (tela de campeão) ====================
# Cada confete cai, balança pros lados, gira e "vira" no ar.
# As velocidades são pequenas porque o jogo roda a 200 FPS (relogio.tick(200)).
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
    
chutou = False 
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
ia_passos = 0
ia_alvo_angulo = 0
ia_alvo_forca = 0
fonte_aviso = pygame.font.Font(None, 30)
fonte_reserva = pygame.font.Font(None, 34)


def gols_para_passar():
    return 2 if fase == 1 else 3  # quartas: 2 gols; semifinal e final: 3


def eh_vez_reserva():
    return efeitos["reserva"] and contagem == 0


def preparar_cobranca_coletiva():
    """Chamada a cada nova cobrança: velocidade da força e, na vez do reserva, onde ele vai errar."""
    global vel_força, ia_passos, ia_alvo_angulo, ia_alvo_forca
    vel_força = 0.5 * efeitos["vel_forca_mult"]
    ia_passos = 0
    if eh_vez_reserva():
        if random.random() < 0.5:  # isola por cima do travessão
            ia_alvo_angulo, ia_alvo_forca = random.choice([-10, 10]), 97
        else:  # chuta para fora, ao lado da trave
            ia_alvo_angulo, ia_alvo_forca = random.choice([-37, 37]), 58


def jogada_do_reserva():
    """O reserva trava a seta e a força sozinho (o ESPAÇO não funciona na vez dele)."""
    global etapa, ia_passos
    ia_passos += 1
    if etapa == "mirando" and ia_passos > 110 and abs(angulo - ia_alvo_angulo) < 1.8:
        etapa = "força"
    elif etapa == "força" and força >= ia_alvo_forca:
        etapa = "chutando"
        jogador_chutando.chute()


def sortear_pulo():
    """O goleiro melhora a cada fase (quartas -> semifinal -> final) e considera os efeitos da coletiva."""
    leitura_base = {1: 0.15, 2: 0.40, 3: 0.65}.get(fase, 0.40)
    chance_leitura = min(0.85, leitura_base + efeitos["leitura_goleiro"])
    if random.random() < chance_leitura:
        if angulo > 10:
            lado = "esquerda"
        elif angulo < -10:
            lado = "direita"
        else:
            lado = "meio"

        chance_altura = {1: 0.35, 2: 0.60, 3: 0.80}.get(fase, 0.60)
        if random.random() < chance_altura:
            if força < 35:
                nivel = "baixo"
            elif força <= 65:
                nivel = "medio"
            else:
                nivel = "alto"
        else:
            nivel = random.choice(["baixo", "medio", "alto"])
        return f"{lado}_{nivel}"
    return None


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


def quadro():
    """Atualiza e desenha um quadro dos pênaltis (o jogo principal chama 200 vezes por segundo)."""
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
    tela.blit(gol_img, (0, 0))
    tela.blit(bola, bola_rect)
    desenhar_placar(tela)

    if chutando:
        movimento_bola(alvo_lateral, alvo_altura)
    elif aguardando:
        movimento_pos_chute()

    if eh_vez_reserva() and etapa in ("mirando", "força"):  # COLETIVA
        jogada_do_reserva()

    if etapa == "mirando":
        seta(tela)

    elif etapa == "força":
        seta(tela)
        desenhar_barra(tela)
        movendo_força()
    if (
        not chutando and not chegou and not agarrou and not aguardando
        and jogador_chutando.animar
        and not jogador_chutando.chute_disparado
        and jogador_chutando.atual >= 4.0
    ):
        jogador_chutando.chute_disparado = True
        alvo_lateral, alvo_altura = calculando_chute()
        chutando = True
        goleiro.agarrando(sortear_pulo())  # COLETIVA: o goleiro pode ler o canto
        sons_pendentes.append("chute")

    if chegou:
        chegou = False
        offset = (bola_rect.x - goleiro.rect.x, bola_rect.y - goleiro.rect.y)
        if goleiro.mask.overlap(bola_mask, offset) is not None:
            agarrou = True
        if AREA_GOL.contains(bola_rect):
            if not agarrou:
                resultado = "GOL!" 
                placar[contagem] = 'gol'
                pontuacao += 1 
                sons_pendentes.append("gol")
                jogador_chutando.reagir("comemorar")
                rebote_vx = (alvo_lateral - bola_rect_original.centerx) * 0.002
                rebote_vy = 0.25 if alvo_altura < 235 else 0.0
            else:
                resultado = "DEFENDEU!"
                placar[contagem] = 'erro'
                sons_pendentes.append("lamento")
                jogador_chutando.reagir("lamentar")
                dir_rebote = -1 if alvo_lateral < goleiro.rect.centerx else 1
                if abs(alvo_lateral - goleiro.rect.centerx) < 12:
                    dir_rebote = random.choice([-1, 1])
                rebote_vx = dir_rebote * 0.9
                rebote_vy = 1.1
        else:
            resultado = "FORA!"
            placar[contagem] = 'erro'
            sons_pendentes.append("lamento")
            jogador_chutando.reagir("lamentar")
            rebote_vx = (alvo_lateral - bola_rect_original.centerx) * 0.004
            rebote_vy = -0.35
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
    todas_as_sprites.update()
