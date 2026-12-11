"""Valores fixos do jogo: tamanhos, velocidades, volumes, cores, estilos e caminhos das pastas."""
import os


# ---------------------------------------------------------------- pastas
# Todos os caminhos partem da pasta deste arquivo (a raiz do projeto), então o jogo acha os
# arquivos de qualquer pasta de onde for aberto.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_PATH = os.path.join(BASE_DIR, "assets")
IMAGES_PATH = os.path.join(ASSETS_PATH, "images")  # imagens dos pênaltis
FONTS_PATH = os.path.join(ASSETS_PATH, "fonts")  # fontes de licença livre (OFL)
SOUNDS_PATH = os.path.join(ASSETS_PATH, "sounds")  # opcional: um arquivo aqui (ex.: apito.wav) substitui o som gerado
MUSIC_PATH = os.path.join(ASSETS_PATH, "music")

LARGURA, ALTURA = 800, 600
FPS = 60
TOPO_HUD = 50

# ---------------------------------------------------------------- dificuldade
VIDAS = 4  # vidas em cada fase de coleta; voltam ao máximo ao passar de fase

# velocidades verticais em pixels por frame, por fase
VEL_ITEM = {1: 5, 2: 8, 3: 11}
VEL_GUARDA = {1: 2.5, 2: 4, 3: 6}

# velocidade do jogador, por fase; na 3 ele corre mais, porque tomou o energético no fim da 2
VEL_JOGADOR = {1: 3.2, 2: 3.6, 3: 4.8}

# o guarda é maior que os outros rivais, para alcançar todos os pontos de onde se pega o item
ESCALA_GUARDA = 1.3
LARGURA_GUARDA, ALTURA_GUARDA = 42, 84  # área de colisão, igual ao desenho (braços incluídos)
X_GUARDA = LARGURA - 73  # logo à frente do item

# ---------------------------------------------------------------- som
# volumes de 0.0 (mudo) a 1.0 (máximo)
VOLUME_APITO = 0.35
VOLUME_CHUTE = 0.8
VOLUME_GOL = 0.7
VOLUME_LAMENTO = 0.7
VOLUME_ITEM = 0.5
VOLUME_VIDA = 0.5
VOLUME_DERROTA = 0.6
VOLUME_TORCIDA = 0.15  # torcida de fundo no pênalti
VOLUME_VITORIA = 0.7  # fanfarra da tela de campeão

EXTENSOES_SOM = (".wav", ".ogg", ".mp3")
TAXA = 22050  # amostras por segundo; mais que isso só deixa a abertura do jogo lenta

# ---------------------------------------------------------------- cores
PELE = (224, 172, 105)
CABELO = (40, 25, 15)
BRANCO = (245, 245, 245)
PRETO = (15, 15, 15)
AMARELO = (255, 215, 0)
VERDE = (0, 150, 60)
AZUL = (30, 70, 200)
VERMELHO = (220, 30, 30)
DOURADO = (235, 185, 40)
PRATA = (195, 200, 210)
TEXTO = (245, 245, 245)

# O visual do jogador muda a cada consumível pego
VISUAL_JOGADOR = {
    1: {"camisa": (170, 165, 150), "calcao": (100, 70, 45), "meia": None, "pe": PELE},  # descalço
    2: {"camisa": (170, 165, 150), "calcao": (100, 70, 45), "meia": None, "pe": VERMELHO},  # com chuteira
    3: {"camisa": BRANCO, "listra": VERMELHO, "calcao": PRETO, "meia": BRANCO, "pe": VERMELHO},  # uniforme do clube
    4: {"camisa": AMARELO, "gola": VERDE, "calcao": AZUL, "meia": BRANCO, "pe": VERMELHO, "numero": "10"},
}
VISUAL_RIVAL_BARRO = {"camisa": (60, 90, 160), "calcao": (80, 60, 40), "meia": None, "pe": PELE}
VISUAL_RIVAL_BAIRRO = {"camisa": (125, 50, 165), "calcao": (70, 70, 80), "meia": (125, 50, 165), "pe": PRETO}
VISUAL_ZAGUEIRO = {"camisa": (140, 0, 30), "calcao": BRANCO, "meia": (140, 0, 30), "pe": PRETO}


# ---------------------------------------------------------------- cenários
# As etapas 1 a 3 (visual_etapas.py) e a derrota (visual_derrota.py) são desenhadas já na largura 16:9 da janela.
# As outras telas de 800x600 (capa e campeão) vão no meio de uma tela de LARGURA_LARGA x 600, com MARGEM_LARGA de
# cada lado.
LARGURA_LARGA = round(ALTURA * 16 / 9)  # 1067: 800x600 com as bordas, em 16:9
MARGEM_LARGA = (LARGURA_LARGA - LARGURA) // 2  # 133 px a mais de cada lado


# ---------------------------------------------------------------- visual "muro grafitado"
# Letras de grafite, fita crepe, cartazes colados e muro de tijolo, no mesmo estilo das telas dos pênaltis.
# As fontes ficam na pasta assets/fonts/ (licença livre OFL); sem elas, o jogo usa a fonte padrão.
VERDE_GRAFITE = (30, 130, 60)
AMARELO_GRAFITE = (250, 220, 70)
PAPEL = (242, 234, 214)
FITA = (239, 228, 201)
TINTA = (15, 15, 15)


# ---------------------------------------------------------------- capa, coletiva e tela de campeão
# Estádio à noite, jogador detalhado, título e botões. O que fica parado é desenhado uma vez,
# ao abrir o jogo; a cada quadro só se desenha o que se move.
SUPER = 2  # jogador, taça e palco são desenhados com o dobro do tamanho e reduzidos, para suavizar as bordas
ESCALA_CRAQUE = 0.88
ESCALA_TACA = 1.15  # a taça em relação ao jogador
CONTORNO = (34, 22, 20)
CONTORNO_OURO = (80, 44, 6)
LUZ = (-0.85, -0.53)  # direção de onde vem a luz principal: de cima, à esquerda
PELE_CRAQUE = (PELE, (186, 128, 72), (242, 200, 142))  # base, sombra e luz
CAMISA_CRAQUE = (AMARELO, (222, 158, 0), (255, 238, 125))
CALCAO_CRAQUE = (AZUL, (20, 44, 140), (80, 120, 235))
MEIA_CRAQUE = (BRANCO, (185, 190, 205), (255, 255, 255))
CHUTEIRA_CRAQUE = (VERMELHO, (140, 14, 20), (255, 120, 110))
VERDE_ESCURO = (0, 96, 38)
LAMPADAS = ((26, 104), (774, 104))  # centro dos refletores de cada torre
DUR_TITULO = 0.45
ESTILOS_ESTAGIOS = (
    {  # 1. Base: camiseta e calção simples, descalço, com a bola de meia no pé (mesmas cores do jogo)
        "camisa": ((170, 165, 150), (128, 122, 108), (205, 200, 186)), "calcao": ((100, 70, 45), (70, 48, 30), (134, 98, 66)),
        "meia": None, "chuteira": None, "pose": "baixo", "rosto": "sorriso", "gola": "redonda", "medalha": False,
        "numero": None, "punho": None, "listra_calcao": False, "bola_pe": True},
    {  # 2. Bairro: a mesma roupa, agora com a chuteira vermelha
        "camisa": ((170, 165, 150), (128, 122, 108), (205, 200, 186)), "calcao": ((100, 70, 45), (70, 48, 30), (134, 98, 66)),
        "meia": None, "chuteira": CHUTEIRA_CRAQUE, "pose": "baixo", "rosto": "sorriso", "gola": "redonda",
        "medalha": False, "numero": None, "punho": None, "listra_calcao": False},
    {  # 3. Profissional: uniforme branco com listra vermelha, calção preto, braços cruzados
        "camisa": ((236, 236, 240), (186, 188, 202), (255, 255, 255)), "calcao": ((40, 40, 46), (18, 18, 22), (78, 78, 88)),
        "meia": MEIA_CRAQUE, "faixa_meia": VERMELHO, "chuteira": ((34, 34, 40), (14, 14, 18), (120, 120, 130)),
        "pose": "cruzados", "rosto": "confiante", "gola": "redonda", "medalha": False, "numero": None,
        "punho": VERMELHO, "listra": ((206, 30, 36), (150, 16, 24))},
    {  # 4. Seleção: camisa amarela 10, gola verde, segurando a bola
        "pose": "bola", "rosto": "sorriso", "medalha": False},
)
