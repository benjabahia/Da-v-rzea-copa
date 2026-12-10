import pygame
import os
import random
import math
from pygame.locals import *
from sys import exit

pygame.init()

largura = 960
altura = 540

tela = pygame.display.set_mode((largura, altura))
pygame.display.set_caption('O Sonho do Hexa')

PASTA = os.path.dirname(os.path.abspath(__file__)) 

#Informações sobre o fundo e os objetos
fundo_penalti = pygame.image.load(os.path.join(PASTA, 'estadio_oitavas.png')).convert()
gol_img = pygame.image.load(os.path.join(PASTA, 'estadio_inicial', 'gol.png')).convert_alpha()
bola = pygame.image.load(os.path.join(PASTA, 'estadio_inicial', 'bola.png')).convert_alpha()
bola = pygame.transform.scale(bola, (52*0.6, 52*0.6))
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
    for i, estado in enumerate(placar):
        x = 808 + i * 54     
        tela.blit(placar_imgs[estado], (x, 18))

def seta(tela):
    global clicou, girando_direita, girando_esquerda, angulo
    girada = pygame.transform.rotate(seta_img, angulo)
    tela.blit(girada, girada.get_rect(center=bola_rect.center))
    vel_seta = 0.3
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
def movimento_bola(alvo_lateral, alvo_altura):
    global bola_rect, desloc_x, desloc_y, chutando, chegou
    vel_y = 1  + força/45
    vel_x = math.tan(math.radians(angulo)) * vel_y
    desloc_x -= vel_x
    desloc_y -= vel_y
    inicio_x, inicio_y = bola_rect_original.center
    if bola_rect.centery <= alvo_altura:
        chutando = False
        chegou = True
    bola_rect = bola.get_rect(center=(inicio_x + desloc_x, inicio_y + desloc_y))

#Resultado
fonte_resultado = pygame.font.Font(None, 110)
resultado = ""

def desenhar_resultado(tela, texto):
    cores = {"GOL!": (250, 215, 40), "DEFENDEU!": (240, 240, 240), "FORA!": (220, 60, 50)}
    cor = cores[texto]
    img = fonte_resultado.render(texto, True, cor)
    contorno = fonte_resultado.render(texto, True, (15, 15, 15))
    centro = (largura // 2, 330)
    r = img.get_rect(center=centro)
    for dx in (-4, 0, 4):           
        for dy in (-4, 0, 4):
            tela.blit(contorno, r.move(dx, dy))
    tela.blit(img, r)                

def nova_cobranca():
    global bola_rect, desloc_x, desloc_y, chutando, chegou, agarrou, etapa, força, angulo
    bola_rect = bola.get_rect(midbottom=MARCA_PENALTI)
    desloc_x = desloc_y = 0
    chutando = chegou = agarrou = False
    etapa = "mirando"
    força = 0
    angulo = 0
    goleiro.pulo = None
    goleiro.agarrar = False
    goleiro.atual = 0
    goleiro.x = goleiro.pes[0]
    jogador_chutando.animar = False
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
        self.sequencias = {
            "direita_alto":  [1, 2, 3, 5],
            "direita_baixo": [1, 2, 4, 5],
            "esquerda_alto": [1, 6, 7, 9],
            "esquerda_baixo": [1, 6, 8, 9],
        }
        self.atual = 0
        self.pes = (480, 258)
        self.pulo = None
        self.x = self.pes[0]
        altura_ideal = 110 / self.sprites_g[0].get_height()
        self.sprites_g = [pygame.transform.scale(img, (round(img.get_width() * altura_ideal), round(img.get_height() * altura_ideal))) for img in self.sprites_g]
        self.image = self.sprites_g[0]
        self.rect = self.image.get_rect(midbottom=self.pes)
        
        
        self.agarrar = False 
    def agarrando(self):
        self.agarrar = True
        self.pulo = random.choice(list(self.sequencias))
        self.vel_x = 1.2 if self.pulo.startswith('direita') else -1.2
    def update(self):
        if self.agarrar:
            sequencia = self.sequencias[self.pulo]
            self.atual += 0.018
            if self.atual >= len(sequencia):
                self.atual = len(sequencia) - 1
                self.agarrar = False
            if 1 <= self.atual < len(sequencia) - 1:
                self.x += self.vel_x
            momento = sequencia[int(self.atual)]
        elif self.pulo is None:
            momento = 0
        else:
            momento = self.sequencias[self.pulo][-1]
        self.image = self.sprites_g[momento]
        self.rect = self.image.get_rect(midbottom=(round(self.x), self.pes[1]))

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
        self.atual = 0
        self.image = self.sprites[self.atual]
        self.image = pygame.transform.scale(self.image, (160*0.8, 210*0.8))
        self.rect = self.image.get_rect()
        self.rect.topleft = 200, 300
        self.vel_x = 0.65
        self.vel_y = -0.07
        self.x, self.y = self.rect.topleft
        self.animar = False

    def chute(self):
        self.animar = True
        self.x, self.y = 200, 300

    def update(self):
        global chutou
        if self.animar:
            self.atual = self.atual + 0.018
            self.x += self.vel_x 
            self.y += self.vel_y
            self.rect.topleft = (round(self.x), round(self.y))
            if self.atual >= len(self.sprites) - 4:
                self.atual = 0
                self.animar = False
                chutou = True
            self.image = self.sprites[int(self.atual//1)]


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
relogio = pygame.time.Clock()
    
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

FASES = ['oitavas', 'quartas', 'semifinal', 'final']

def carregar_tela(nome):
    return pygame.image.load(os.path.join(PASTA, nome)).convert()

def iniciar_fase():
    global fundo_penalti, placar, contagem, pontuacao, resultado, estado, aguardando
    fundo_penalti = carregar_tela(f"estadio_{FASES[fase - 1]}.png")
    placar = ["vazio", "vazio", "vazio"]
    contagem = 0
    pontuacao = 0
    resultado = ""
    aguardando = False
    estado = "jogando"
    nova_cobranca()

def tela_do_fim(venceu):
    if venceu:
        return ["tela_vitoria_quartas.png", "tela_vitoria_semifinal.png",
                "tela_vitoria_final.png", "tela_campeao.png"][fase - 1]
    if fase <= 2:
        return "tela_derrota_oitavas_quartas.png"
    if fase == 3:
        if pontuacao >= 2:
            return "tela_derrota_semifinal_3lugar.png"
        return "tela_derrota_semifinal_4lugar.png"
    return "tela_derrota_final.png"

while True:
    relogio.tick(200)
    
    if fundo_jogo:
        tela.blit(fundo_penalti, (0, 0))      # no lugar do tela.fill((30, 30, 40))
        tela.blit(gol_img, (0, 0))
        tela.blit(bola, bola_rect)
        score = desenhar_placar(tela)
   
    if chutando:
        movimento = movimento_bola(alvo_lateral, alvo_altura)
    
    for event in pygame.event.get():
        if event.type == QUIT:
            pygame.quit()

            exit()
        if event.type == KEYDOWN:
            if fundo_jogo:
                if etapa == "mirando":
                    etapa = "força"
                elif etapa == "força":
                    etapa = "chutando"
                    jogador_chutando.chute()
            else:
                if vitoria and event.key == K_SPACE and fase < 4:
                    fase += 1
                    reiniciando = iniciar_fase()
                    fundo_jogo = True
                elif event.key == K_r and (not vitoria or fase == 4):
                    fase = 1
                    reiniciando = iniciar_fase()
                    fundo_jogo = True
                elif event.key == K_ESCAPE:
                        pygame.quit()
                        exit()             
       
    if not fundo_jogo:
        tela.blit(tela_fim, (0, 0))
        # ===== CONFETES: só na tela de campeão =====
        if vitoria and fase == 4:
            for c in confetes:
                c.update()
                c.desenhar(tela)
        # ===========================================
        pygame.display.flip()
        continue

    if etapa == "mirando":
        desenhando = seta(tela)

    elif etapa == "força":
        desenhando = seta(tela)
        desenhando_força = desenhar_barra(tela)
        movendo = movendo_força()
    if not chutando and not chegou and not agarrou and jogador_chutando.rect.colliderect(bola_rect):
        alvo_lateral = list(calculando_chute())[0]
        alvo_altura = list(calculando_chute())[1]
        chutando = True
        goleiro.agarrando()
    
        
    if chegou:
        chegou = False
        if goleiro.rect.colliderect(bola_rect):
            agarrou = True
        if AREA_GOL.contains(bola_rect):
            if not agarrou:
                resultado = "GOL!" 
                placar[contagem] = 'gol'
                pontuacao += 1 
            else:
                resultado = "DEFENDEU!"
                placar[contagem] = 'erro'
        else:
            resultado = "FORA!"
            placar[contagem] = 'erro'
        aguardando = True
        inicio_espera = pygame.time.get_ticks()
        contagem += 1
    if resultado:
        desenhar_resultado(tela, resultado)
    
    
    if aguardando and pygame.time.get_ticks() - inicio_espera >= 2500:
            aguardando = False 
            rodada_concluida = True
            resultado = ""
            if contagem == 3:
                if fase <= 2:
                    vitoria = pontuacao >= 2
                else:
                    vitoria = pontuacao == 3
                tela_fim = carregar_tela(tela_do_fim(vitoria))
                fundo_jogo = False
            else:
                nova_cobranca()

    if fundo_jogo:
        todas_as_sprites.draw(tela)
    todas_as_sprites.update()
    pygame.display.flip()