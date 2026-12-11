"""A coletiva de imprensa entre as fases dos pênaltis (EntrevistaCopa)."""
import math
import random

import pygame

from constants import AMARELO, BRANCO, DOURADO, DUR_TITULO, ESTILOS_ESTAGIOS, FPS, PRETO, TEXTO
from utils.craque import quadro_craque
from utils.desenho import (
    botao_pulsando, brilho_radial, desfocar, faixa_gradiente, painel_escuro, reflexo_titulo, titulo_pousando)
from utils.helpers import estrela, lerp, lerp_cor, limitar, quebrar_texto
from utils.textos import (
    criar_ao_vivo, criar_botao, criar_subtitulo, criar_titulo, desenhar_tecla, fonte, texto_contornado)


# ---------------------------------------------------------------- coletiva de imprensa (Reigns)
# Entre as fases dos pênaltis (antes da semifinal e antes da final). Os efeitos dela valem para os pênaltis
# da fase seguinte (penaltis.py): reserva bate a 1ª, seta mais rápida, força mais rápida e goleiro que lê o canto.
FASES_COPA = (("quartas", "QUARTAS DE FINAL", 2), ("semifinal", "SEMIFINAL", 3), ("final", "FINAL", 3))  # imagem, nome e gols para passar
LIMITE_BAIXO_PILAR = 25
LIMITE_ALTO_PILAR = 80
PERGUNTAS_POR_COLETIVA = 2
VEL_DIGITACAO = 45  # letras por segundo da pergunta aparecendo na tela
DUR_ENTRADA_RESPOSTA = 0.22  # segundos de cada resposta aparecendo, depois que a pergunta termina
ATRASO_ENTRE_RESPOSTAS = 0.07
T_CARIMBO = 0.6  # quando o jogador é cortado: segundos até o carimbo cair
T_LIBERA_CORTE = 0.9  # e até o ESPAÇO voltar a funcionar

# manchete da repercussão: o que sai na TV quando a resposta sobe ou derruba cada pilar
MANCHETES = {
    "tecnico": ("TÉCNICO APROVA", "TÉCNICO FECHA A CARA"),
    "torcida": ("TORCIDA VIBRA", "TORCIDA VAIA"),
    "elenco": ("ELENCO FECHA COM O CAMISA 10", "VESTIÁRIO ESTRANHA"),
    "midia": ("FALA VIRALIZA", "IMPRENSA CRITICA"),
}

PILARES_ENTREVISTA = (
    {
        "chave": "tecnico",
        "nome": "Técnico",
        "cor": (75, 175, 255),
        "alerta_baixo": "Banco: reserva bate a 1ª",
        "alerta_alto": "Pressão tática: força +25%",
        "derrota_zero": ("BARRADO PELO TÉCNICO", "Você perdeu a moral com o treinador e foi cortado!"),
        "derrota_cem": ("PRESSÃO DO PROTEGIDO", "Virou o 'queridinho' do técnico, travou de medo e caiu!"),
    },
    {
        "chave": "torcida",
        "nome": "Torcida",
        "cor": (255, 205, 50),
        "alerta_baixo": "Vaias: mira +30% vel.",
        "alerta_alto": "Euforia: mira +20% vel.",
        "derrota_zero": ("REVOLTA DA TORCIDA", "A arquibancada perdeu a paciência e você foi afastado!"),
        "derrota_cem": ("IDOLATRIA SUFOCANTE", "A cobrança de milhões na arquibancada travou sua perna!"),
    },
    {
        "chave": "elenco",
        "nome": "Elenco",
        "cor": (75, 215, 120),
        "alerta_baixo": "Vestiário rachado: força +30%",
        "alerta_alto": "Peso nas costas: mira +20%",
        "derrota_zero": ("ISOLADO DO ELENCO", "Sem clima no vestiário, a comissão tirou você da Copa!"),
        "derrota_cem": ("SOZINHO NO MUNDO", "Achou que carregava o time inteiro e sucumbiu à pressão!"),
    },
    {
        "chave": "midia",
        "nome": "Mídia",
        "cor": (215, 125, 255),
        "alerta_baixo": "Crise: goleiro te estuda",
        "alerta_alto": "Hype: goleiro lê seu canto",
        "derrota_zero": ("ESCÂNDALO NA IMPRENSA", "A crise nos jornais custou sua vaga na Seleção!"),
        "derrota_cem": ("FAMA SUBIU À CABEÇA", "Mais flashes que treino: perdeu o foco e foi cortado!"),
    },
)

REPORTERES = (
    ("TV Aberta", {"camisa": (35, 55, 110), "calcao": (25, 35, 65), "meia": PRETO, "pe": PRETO}, (225, 55, 55)),
    ("Rádio da Várzea", {"camisa": (155, 70, 30), "calcao": (55, 45, 35), "meia": PRETO, "pe": PRETO}, (245, 195, 45)),
    ("Jornal Tático", {"camisa": (60, 65, 80), "calcao": (35, 38, 48), "meia": PRETO, "pe": PRETO}, (70, 180, 240)),
    ("Canal de Cortes", {"camisa": (120, 40, 160), "calcao": (30, 30, 45), "meia": PRETO, "pe": PRETO}, (100, 225, 130)),
)

# (tags, id_reporter, pergunta, ((opcao, efeitos, reacao), ...))
PERGUNTAS_ENTREVISTA = (
    (
        ("geral", "quartas"),
        0,
        "Você já prometeu gol de cavadinha na próxima fase. Não acha soberba demais?",
        (
            ("Quem cresceu no barro não treme. O goleiro que escolha o canto!", {"torcida": 16, "midia": 14, "tecnico": -18, "elenco": -12},
             "A torcida vibra na rede, mas o técnico fecha a cara no fundo da sala."),
            ("Respeito o adversário; bato como o professor mandar.", {"tecnico": 15, "elenco": 14, "torcida": -12, "midia": -14},
             "O treinador assente satisfeito, embora a imprensa boceje."),
            ("Se entrar vira poesia; se perder a gente culpa a grama.", {"midia": 14, "torcida": 8, "tecnico": -10, "elenco": 6},
             "Risos na bancada! Virou corte viral, mas o técnico anotou no bloquinho."),
        ),
    ),
    (
        ("geral", "raspando"),
        2,
        "A classificação veio no sufoco. Faltou treino de pênalti ou sobrou nervosismo?",
        (
            ("Faltou nada! Eu escolhi dar emoção pro público.", {"torcida": 14, "midia": 10, "tecnico": -16, "elenco": -12},
             "Os torcedores gostam da marra, mas os zagueiros não curtem a brincadeira."),
            ("O grupo todo sentiu o jogo. Precisamos ajustar juntos.", {"elenco": 16, "tecnico": 12, "midia": -12, "torcida": -10},
             "Vestiário fechado com você, mas os críticos acham falta de confiança."),
            ("No treino eu acerto todas, hoje a bola que estava quadrada.", {"midia": 12, "elenco": 6, "tecnico": -12, "torcida": -8},
             "Manchete garantida amanhã cedo, e o treinador suspira fundo."),
        ),
    ),
    (
        ("geral", "folgado"),
        3,
        "Com esse aproveitamento perfeito, você já se considera o dono da camisa 10?",
        (
            ("Dono não, proprietário! Ninguém tira essa bola de mim.", {"torcida": 16, "midia": 15, "elenco": -18, "tecnico": -14},
             "Chuva de flashes! Só que o resto do elenco torce o nariz no corredor."),
            ("Camisa 10 é só um número; o mérito é de todo o time.", {"elenco": 16, "tecnico": 14, "torcida": -12, "midia": -12},
             "Discurso de capitão! Os colegas aplaudem, mas não rendeu manchete."),
            ("Enquanto o Pix do patrocínio cair, eu sigo batendo todas.", {"midia": 16, "torcida": -10, "tecnico": -15, "elenco": -8},
             "Os memes explodiram, e a comissão técnica não achou a menor graça."),
        ),
    ),
    (
        ("geral", "quartas"),
        1,
        "A Rádio da Várzea quer saber: você esqueceu o campinho de barro depois da fama?",
        (
            ("Jamais! É de lá que vem minha marra e meu chute forte.", {"torcida": 16, "elenco": 10, "midia": -10, "tecnico": -8},
             "A galera da várzea vai à loucura, mas a mídia acha papo repetido."),
            ("Agora sou atleta de elite, o foco é 100% tático.", {"tecnico": 16, "midia": 10, "torcida": -16, "elenco": -8},
             "O professor gostou do profissionalismo, mas a torcida achou você esnobe."),
            ("Saudade só do churrasco pós-jogo; aqui a dieta é triste!", {"midia": 14, "elenco": 12, "tecnico": -14, "torcida": 6},
             "O vestiário caiu na gargalhada, já o preparador físico ficou furioso."),
        ),
    ),
    (
        ("geral", "semi"),
        0,
        "O goleiro rival disse que já decorou o seu canto favorito. Vai mudar?",
        (
            ("Ele pode saber o canto e mesmo assim não vai alcançar.", {"torcida": 15, "midia": 14, "tecnico": -14, "elenco": -10},
             "Frase de efeito para a TV! O técnico preferia menos exposição."),
            ("Estudamos o goleiro com a comissão e vamos seguir o plano.", {"tecnico": 16, "elenco": 10, "midia": -14, "torcida": -10},
             "Resposta cirúrgica para o técnico, mas o rival não sentiu pressão."),
            ("Vou olhar pra esquerda, chutar pra direita e piscar pra câmera.", {"midia": 16, "torcida": 10, "tecnico": -16, "elenco": -8},
             "Auditório riu alto, mas o treinador balança a cabeça preocupado."),
        ),
    ),
    (
        ("geral", "semi"),
        2,
        "Dizem que você discutiu com um companheiro no treino de pênaltis. É verdade?",
        (
            ("Quem bate mal tem que ouvir mesmo; aqui é Copa do Mundo!", {"midia": 14, "tecnico": -12, "elenco": -18, "torcida": 8},
             "Clima esquentou no vestiário! A imprensa adorou a polêmica."),
            ("Coisa normal de treino, nosso grupo está mais unido do que nunca.", {"elenco": 16, "tecnico": 12, "midia": -14, "torcida": -6},
             "Paz no vestiário e alívio do técnico, mesmo com os repórteres frustrados."),
            ("A gente só apostava quem pagava o açaí depois do treino.", {"elenco": 12, "torcida": 10, "midia": 8, "tecnico": -12},
             "Desarmou a crise com humor, embora o técnico ache tudo muito solto."),
        ),
    ),
    (
        ("geral", "final"),
        0,
        "Falta um passo para a taça! Você garante o título para o país hoje?",
        (
            ("Pode gravar meu nome na taça, ninguém para a gente agora!", {"torcida": 18, "midia": 16, "tecnico": -18, "elenco": -14},
             "O estádio inteiro entra em transe, e a comissão sua frio com o salto alto!"),
            ("Vamos dar a vida em cada cobrança, passo a passo com o grupo.", {"tecnico": 15, "elenco": 15, "torcida": -12, "midia": -12},
             "Maturidade elogiada no vestiário, mas parte da torcida queria mais fogo."),
            ("Se eu garantir e perder, vou ter que estudar pro ENEM de novo!", {"torcida": 12, "midia": 14, "tecnico": -14, "elenco": 6},
             "Referência sincera arrancou risadas, mas o técnico pediu seriedade."),
        ),
    ),
    (
        ("geral", "final"),
        3,
        "Seu vídeo dançando no vestiário viralizou antes da decisão. Faltou foco?",
        (
            ("Alegria é nossa arma! Quem entra travado perde nos pênaltis.", {"torcida": 14, "elenco": 14, "tecnico": -16, "midia": -10},
             "O elenco fecha com você na resenha, mas o treinador ferve de raiva."),
            ("Peço desculpas, já apaguei e estou 100% concentrado no jogo.", {"tecnico": 16, "midia": 10, "torcida": -14, "elenco": -10},
             "Técnico e jornalistas aprovam, mas o grupo achou que você arregou."),
            ("Foi só aquecimento pro passinho da comemoração do título!", {"midia": 16, "torcida": 12, "tecnico": -14, "elenco": -8},
             "Mais milhões de visualizações, e o técnico anotando seu nome no banco."),
        ),
    ),
    (
        ("geral",),
        1,
        "O técnico anda cobrando mais disciplina tática. Você concorda com ele?",
        (
            ("Tática é boa, mas na marca da cal quem decide é o craque.", {"torcida": 14, "midia": 10, "tecnico": -18, "elenco": -8},
             "Recado direto que o treinador não vai engolir fácil."),
            ("O professor manda, a gente obedece. É assim que se ganha Copa.", {"tecnico": 18, "elenco": 8, "torcida": -14, "midia": -12},
             "O técnico sorriu de orelha a orelha, mas a torcida achou sem sangue."),
            ("Concordo com metade: eu obedeço no campo e improviso no chute.", {"elenco": 10, "midia": 12, "tecnico": -10, "torcida": 8},
             "Equilíbrio malandro que agradou a mídia e dividiu a comissão."),
        ),
    ),
    (
        ("geral",),
        2,
        "A imprensa internacional disse que você só sabe bater forte no meio. O que responde?",
        (
            ("Manda eles avisarem pro goleiro tentar segurar então!", {"torcida": 16, "midia": -14, "tecnico": -10, "elenco": 10},
             "A torcida vibra com a resposta atravessada; os gringos ficaram mordidos."),
            ("Eles têm razão em estudar, por isso vario os cantos nos treinos.", {"midia": 15, "tecnico": 12, "torcida": -12, "elenco": -8},
             "Os analistas aplaudem sua leitura, mas a arquibancada queria resposta firme."),
            ("Chuto forte mesmo, lá na várzea não tinha rede pra segurar bola!", {"torcida": 12, "midia": 12, "tecnico": -12, "elenco": -6},
             "Frase folclórica virou capa de jornal pelo mundo todo."),
        ),
    ),
    (
        ("geral", "quartas"),
        3,
        "Tem torcedor tatuando seu rosto antes mesmo da próxima fase. Qual a sensação?",
        (
            ("Se já tatuou antes do título, é porque sabe quem é o melhor!", {"torcida": 16, "midia": 14, "tecnico": -16, "elenco": -14},
             "Ego lá no alto! A torcida ama, mas o vestiário começa a torcer o nariz."),
            ("É lindo demais, mas ainda não ganhamos nada. Pé no chão.", {"tecnico": 14, "elenco": 14, "torcida": -12, "midia": -10},
             "Postura exemplar para o grupo, embora esfrie um pouco o oba-oba."),
            ("Espero que o tatuador tenha desenhado minha chuteira vermelha certa!", {"midia": 15, "torcida": 10, "tecnico": -10, "elenco": -6},
             "Descontração virou tendência nas redes, com leve incômodo do técnico."),
        ),
    ),
    (
        ("geral", "semi"),
        1,
        "Se a disputa ficar apertada, você prefere bater o primeiro ou o último pênalti?",
        (
            ("O último, óbvio! A foto da taça tem que ser comigo decidindo.", {"torcida": 14, "midia": 14, "tecnico": -14, "elenco": -16},
             "Ambição pura que empolga a TV, mas soou egoísta para os colegas."),
            ("Bato o que o técnico escolher para ajudar a equipe.", {"tecnico": 16, "elenco": 14, "midia": -14, "torcida": -10},
             "Resposta de manual: grupo feliz, manchete zero."),
            ("Qualquer um, desde que o goleiro pule pro lado errado.", {"midia": 10, "torcida": 10, "tecnico": -10, "elenco": 6},
             "Leveza que manteve o astral bom, sem agradar muito o professor."),
        ),
    ),
    (
        ("geral", "raspando"),
        0,
        "Os comentaristas acharam que o time sentiu a pressão. Como está sua cabeça?",
        (
            ("Pressão é boleto vencido; pênalti em Copa é diversão!", {"torcida": 16, "midia": 14, "tecnico": -14, "elenco": -10},
             "O país inteiro adotou a frase, mas o técnico pediu mais concentração."),
            ("Temos feito trabalho mental com o grupo todo para manter a calma.", {"tecnico": 14, "elenco": 14, "midia": -12, "torcida": -10},
             "Transmite segurança ao elenco e ao treinador, sem brilho midiático."),
            ("Confesso que o coração bateu forte, mas ninguém aqui desiste.", {"torcida": 10, "elenco": 12, "midia": 8, "tecnico": -12},
             "Sinceridade comoveu parte do público, mas gerou dúvida na comissão."),
        ),
    ),
    (
        ("geral", "folgado"),
        2,
        "Com tantos gols seguidos, surgiu proposta da Europa. Você já está negociando?",
        (
            ("Meu empresário já está no telefone; depois da taça eu parto!", {"midia": 16, "torcida": -16, "tecnico": -16, "elenco": -12},
             "Bomba na imprensa! Mas torcida e técnico odiaram ver sua cabeça fora da Copa."),
            ("Não quero saber de contrato agora, minha vida é essa Seleção!", {"torcida": 15, "tecnico": 14, "elenco": 12, "midia": -16},
             "A arquibancada aplaude de pé e o técnico sorri; a mídia ficou sem furo."),
            ("Só aceito se deixarem eu levar meu time inteiro do bairro junto.", {"elenco": 16, "torcida": 12, "midia": 10, "tecnico": -14},
             "Os companheiros adoraram a lealdade, já o técnico quer menos conversa."),
        ),
    ),
    (
        ("geral", "final"),
        1,
        "Última coletiva antes do grande dia! Qual mensagem deixa para os garotos do barro?",
        (
            ("Olhem pra mim: com talento e confiança ninguém segura você!", {"torcida": 14, "midia": 12, "tecnico": -14, "elenco": -12},
             "Inspirador e marrento ao mesmo tempo — dividiu opiniões na sala."),
            ("Treinem duro, respeitem o técnico e acreditem nos amigos!", {"tecnico": 16, "elenco": 16, "torcida": -10, "midia": -14},
             "Comissão e elenco emocionados; a imprensa achou discurso morno."),
            ("Guardem a chuteira velha porque o sonho não tem preço!", {"torcida": 16, "elenco": 10, "midia": 10, "tecnico": -12},
             "A torcida se emocionou em peso, e o clima ficou elétrico para a final."),
        ),
    ),
    (
        ("geral",),
        3,
        "Um influenciador desafiou você a acertar o ângulo sem olhar para a bola. Aceita?",
        (
            ("Aceito ao vivo! Aqui tem habilidade de sobra pra dar show.", {"midia": 18, "torcida": 12, "tecnico": -18, "elenco": -12},
             "Engajamento recorde! O técnico quase arrancou os cabelos na hora."),
            ("Desafio eu aceito dentro de campo, valendo vaga contra o rival.", {"tecnico": 15, "elenco": 12, "torcida": 6, "midia": -16},
             "Postura séria elogiada pelo técnico; os canais de corte reclamaram."),
            ("Só se ele pagar o energético de todo o elenco depois!", {"elenco": 16, "midia": 12, "tecnico": -12, "torcida": -8},
             "O elenco vibrou com a moral, mas o treinador não curtiu a distração."),
        ),
    ),
    (
        ("geral", "raspando"),
        2,
        "Se houvesse outro pênalti decisivo agora, o que você faria diferente?",
        (
            ("Nada! Eu bateria exatamente igual, confio no meu taco.", {"torcida": 12, "midia": 10, "tecnico": -16, "elenco": -10},
             "Teimosia admirada por uns, vista como arrogância pelo treinador."),
            ("Ajustaria a corrida e ouviria as dicas do nosso treinador de goleiros.", {"tecnico": 16, "elenco": 10, "midia": -12, "torcida": -12},
             "O professor gostou de ver humildade para corrigir os detalhes."),
            ("Respiraria mais fundo e olharia menos para a barra de força.", {"elenco": 14, "torcida": 8, "midia": -10, "tecnico": -8},
             "Papo transparente que aproximou o grupo, mesmo sem render manchete."),
        ),
    ),
    (
        ("geral", "quartas"),
        0,
        "O técnico adversário disse que você é o elo fraco emocional do time. E aí?",
        (
            ("Anota meu nome porque hoje eu faço gol e mando beijo pro banco dele!", {"torcida": 18, "midia": 16, "tecnico": -16, "elenco": -10},
             "Clima de guerra! A torcida inflamou, mas o técnico teme cartão ou descontrole."),
            ("Deixo ele falar; nossa resposta vai ser dentro das quatro linhas.", {"tecnico": 16, "elenco": 14, "torcida": -12, "midia": -14},
             "Elegância aprovada pela comissão, embora o público quisesse troco."),
            ("Elo fraco é a defesa dele que vai ter que me segurar!", {"torcida": 12, "elenco": 12, "midia": 10, "tecnico": -12},
             "Devolveu na medida certa para o vestiário, deixando o técnico alerta."),
        ),
    ),
)



# ---- arte da coletiva: a mesma da capa e da tela de campeão (noite, dourado, painéis escuros com filete)
# A coletiva é desenhada direto em 1280x720 (16:9), o tamanho da janela, sem faixas dos lados.
LARGURA_COLETIVA, ALTURA_COLETIVA = 1280, 720
CENTRO_COLETIVA = LARGURA_COLETIVA // 2
Y_CENA, Y_CENA_FIM = 222, 452  # faixa da sala de imprensa
X_REPORTER, PES_REPORTER = 170, 446
X_ENTREVISTADO, PES_ENTREVISTADO = 1070, 466
ESCALA_COLETIVA = 0.66
_arte_coletiva = {}


def estilo_reporter(cor):
    """Roupa do repórter para o quadro_craque: camisa da emissora, calça e sapatos escuros."""
    return {"camisa": (cor, lerp_cor(cor, (0, 0, 0), 0.35), lerp_cor(cor, (255, 255, 255), 0.3)),
            "calcao": ((40, 42, 56), (22, 24, 34), (70, 74, 92)), "meia": ((40, 42, 56), (22, 24, 34), (70, 74, 92)),
            "faixa_meia": None, "chuteira": ((28, 28, 34), (12, 12, 16), (90, 90, 100)), "pose": "baixo",
            "rosto": "confiante", "gola": "redonda", "medalha": False, "numero": None, "punho": None,
            "listra_calcao": False}


def criar_sala_imprensa():
    """A parte parada: céu de fundo, parede de patrocínio iluminada e a vinheta."""
    w, h = LARGURA_COLETIVA, ALTURA_COLETIVA
    s = faixa_gradiente(w, h, [(0, (5, 7, 22)), (0.35, (16, 18, 46)), (1, (8, 10, 26))]).convert()
    parede = pygame.Rect(0, Y_CENA, w, Y_CENA_FIM - Y_CENA)
    pygame.draw.rect(s, (20, 26, 58), parede)
    f = pygame.font.Font(None, 19)
    for fila, y in enumerate(range(Y_CENA + 12, Y_CENA_FIM - 24, 48)):  # placas da parede de patrocínio
        for x in range(-48 + (fila % 2) * 72, w, 144):
            placa = pygame.Rect(x, y, 130, 36)
            pygame.draw.rect(s, (28, 36, 76), placa, border_radius=5)
            img = f.render("COPA DO MUNDO", True, (58, 72, 124))
            s.blit(img, img.get_rect(center=(placa.centerx + 10, placa.centery)))
            pygame.draw.polygon(s, (90, 78, 40), estrela(placa.x + 13, placa.centery, 6, 2.6))
    for cx, cy, rx, ry, cor in ((420, Y_CENA, 340, 180, (46, 44, 40)),
                                (X_ENTREVISTADO, Y_CENA + 48, 210, 180, (60, 56, 44))):
        s.blit(brilho_radial(rx, ry, cor, 1.4), (cx - rx, cy - ry), special_flags=pygame.BLEND_RGB_ADD)
    pygame.draw.line(s, DOURADO, (0, Y_CENA - 1), (w, Y_CENA - 1), 1)
    pygame.draw.line(s, DOURADO, (0, Y_CENA_FIM), (w, Y_CENA_FIM), 1)
    vinheta = brilho_radial(900, 460, (255, 255, 255), 0.9)
    escuro = pygame.Surface(s.get_size())
    escuro.fill((120, 120, 132))
    escuro.blit(vinheta, (w // 2 - 900, h // 2 - 460), special_flags=pygame.BLEND_RGB_ADD)
    s.blit(escuro, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    return s


def criar_mesa():
    """Mesa da coletiva com os microfones das emissoras, na frente do jogador."""
    s = pygame.Surface((LARGURA_COLETIVA, ALTURA_COLETIVA), pygame.SRCALPHA)
    topo = 402
    microfones = ((X_ENTREVISTADO - 36, (225, 55, 55)), (X_ENTREVISTADO, (245, 195, 45)),
                  (X_ENTREVISTADO + 36, (70, 180, 240)))
    for (mx, cor), inclina in zip(microfones, (10, 0, -10)):
        pygame.draw.line(s, (150, 156, 176), (mx, topo), (mx + inclina, 382), 4)
        pygame.draw.rect(s, cor, (mx + inclina - 8, 376, 17, 10), border_radius=3)
        pygame.draw.circle(s, (40, 40, 48), (mx + inclina, 375), 6)
    mesa = pygame.Rect(X_ENTREVISTADO - 170, topo, LARGURA_COLETIVA - (X_ENTREVISTADO - 170), Y_CENA_FIM - topo)
    pygame.draw.rect(s, (22, 38, 96), mesa)
    pygame.draw.rect(s, (34, 56, 130), (mesa.x, mesa.y, mesa.w, 8))
    pygame.draw.line(s, DOURADO, (mesa.x, mesa.y + 8), (mesa.right, mesa.y + 8), 2)
    for i in range(1, mesa.w // 22):  # luzinhas na frente da mesa, como no pódio
        pygame.draw.circle(s, (255, 230, 160), (mesa.x + i * 22, mesa.bottom - 11), 1.8)
    return s


def criar_plateia():
    """Jornalistas sentados em primeiro plano, em silhueta: cabeças e ombros com um filete de luz,
    alguns celulares erguidos com a tela acesa e câmeras de TV no ombro. Deixa livres o repórter e a mesa."""
    s = pygame.Surface((LARGURA_COLETIVA, ALTURA_COLETIVA), pygame.SRCALPHA)
    rnd = random.Random(11)
    corpo, cabeca, filete = (10, 12, 30), (15, 17, 38), (70, 72, 110)
    x = -12
    while x < X_ENTREVISTADO - 190:
        if X_REPORTER - 60 < x < X_REPORTER + 62:  # o repórter fica à vista
            x = X_REPORTER + 62
            continue
        r = rnd.uniform(15, 19)
        hy = Y_CENA_FIM - rnd.uniform(20, 28)
        ombros = pygame.Rect(0, 0, r * 3.4, 60)
        ombros.midtop = (x, hy + r * 0.7)
        pygame.draw.rect(s, corpo, ombros, border_radius=round(r))
        pygame.draw.arc(s, filete, ombros, math.radians(35), math.radians(145), 2)
        pygame.draw.circle(s, cabeca, (x, hy), r)
        pygame.draw.arc(s, filete, (x - r, hy - r, r * 2, r * 2), math.radians(40), math.radians(140), 2)
        extra = rnd.random()
        if extra < 0.3:  # celular erguido, gravando
            lado = rnd.choice((-1, 1))
            mao = (x + lado * r * 1.5, hy - 26)
            pygame.draw.line(s, corpo, (x + lado * r * 1.2, hy + r), mao, 7)
            cel = pygame.Rect(0, 0, 13, 21)
            cel.midbottom = (mao[0], mao[1] + 4)
            pygame.draw.rect(s, (20, 20, 26), cel, border_radius=3)
            pygame.draw.rect(s, (150, 190, 245), cel.inflate(-4, -5), border_radius=2)
        elif extra < 0.45 and abs(x - X_REPORTER) > 140:  # câmera de TV no ombro (longe do repórter)
            cam = pygame.Rect(0, 0, 48, 26)
            cam.midleft = (x - 6, hy - 2)
            pygame.draw.rect(s, (22, 24, 34), cam, border_radius=4)
            pygame.draw.rect(s, (50, 52, 70), cam, 1, border_radius=4)
            pygame.draw.circle(s, (30, 32, 44), (cam.right + 4, cam.centery), 10)
            pygame.draw.circle(s, (90, 120, 170), (cam.right + 4, cam.centery), 6)
            pygame.draw.circle(s, (230, 50, 50), (cam.x + 8, cam.y + 7), 3)
        x += rnd.uniform(52, 66)
    return s


def criar_carimbo():
    """Carimbo vermelho "CORTADO!", com falhas de tinta, um pouco torto."""
    vermelho = (215, 40, 40, 255)
    img = texto_contornado("CORTADO!", 118, vermelho[:3], vermelho[:3], 1)
    w, h = img.get_width() + 60, img.get_height() + 34
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, vermelho, s.get_rect(), 8, border_radius=14)
    pygame.draw.rect(s, vermelho, s.get_rect().inflate(-22, -22), 3, border_radius=8)
    s.blit(img, img.get_rect(center=(w // 2, h // 2 + 3)))
    rnd = random.Random(4)
    for _ in range(380):  # falhas de tinta
        pygame.draw.circle(s, (0, 0, 0, 0), (rnd.uniform(0, w), rnd.uniform(0, h)), rnd.uniform(0.8, 2.6))
    return pygame.transform.rotozoom(s, 8, 1.0)


def arte_coletiva():
    """Monta uma vez (na primeira coletiva) o que não muda: sala, mesa, jogador e repórteres."""
    if not _arte_coletiva:
        a = _arte_coletiva
        a["sala"] = criar_sala_imprensa()
        a["mesa"] = criar_mesa().convert_alpha()
        estilo = dict(ESTILOS_ESTAGIOS[3], pose="baixo")
        a["jogador"] = {}
        for rosto in ("confiante", "sorriso", "triste"):
            img, pes, _ = quadro_craque(0, None, dict(estilo, rosto=rosto), ESCALA_COLETIVA)
            a["jogador"][rosto] = (img.convert_alpha(), pes)
        a["reporteres"] = []
        for _, visual, _ in REPORTERES:
            img, pes, _ = quadro_craque(0, None, estilo_reporter(visual["camisa"]), ESCALA_COLETIVA)
            a["reporteres"].append((img.convert_alpha(), pes))
        a["sombra"] = desfocar(pygame.transform.smoothscale(painel_escuro(72, 14, 7, 160, None, fundo=(0, 0, 10)), (72, 14)), 0.4)
        ao_vivo = criar_ao_vivo()
        a["ao_vivo"] = pygame.transform.smoothscale(ao_vivo, (round(ao_vivo.get_width() * 1.2),
                                                              round(ao_vivo.get_height() * 1.2))).convert_alpha()
        a["brilho"] = brilho_radial(600, 48, (60, 46, 12), 1.4)
        a["botao_continuar"] = criar_botao("ESPAÇO", "CONTINUAR", 1.2, fundo=215, borda=230).convert_alpha()
        a["botao_campo"] = criar_botao("ESPAÇO", "ENTRAR EM CAMPO", 1.2, fundo=215, borda=230).convert_alpha()
        a["ajuda"] = [criar_botao("1 2 3", "RESPONDER", 0.8).convert_alpha(),
                      criar_botao("ESPAÇO", "CONFIRMAR", 0.8).convert_alpha()]
        a["titulos"] = {}
        a["plateia"] = criar_plateia().convert_alpha()
        a["carimbo"] = criar_carimbo().convert_alpha()
        a["flash"] = [brilho_radial(22, 22, (round(255 * k),) * 3, 1.6) for k in (1, 0.6, 0.3)]
        a["ponta"] = brilho_radial(16, 16, (200, 190, 150), 1.5)  # brilho na ponta da barra que se mexe
    return _arte_coletiva


def titulo_coletiva(msg):
    a = arte_coletiva()
    if msg not in a["titulos"]:
        img, mascara = criar_titulo(msg, 70)
        a["titulos"][msg] = (img.convert_alpha(), mascara)
    return a["titulos"][msg]


class EntrevistaCopa:
    """Coletiva de imprensa estilo Reigns entre as fases do mata-mata da Copa."""

    def __init__(self):
        self.valores = {p["chave"]: 50 for p in PILARES_ENTREVISTA}
        self.valores_visuais = dict(self.valores)
        self.usadas = set()
        self.resetar_estado_tela()

    def resetar_estado_tela(self):
        self.perguntas = []
        self.indice = 0
        self.selecionada = 0
        self.etapa = "pergunta"  # pergunta -> reacao -> resumo
        self.reacao_atual = ""
        self.deltas_atuais = {}
        self.eliminado = False
        self.motivo_derrota = None
        self.concluida = False
        self.fase_origem = 0
        self.rects_opcoes = []
        self.quadros = 0  # quadros desde o começo da coletiva (animações)
        self.flashes = []  # [x, y, idade] dos flashes de câmera na parede
        self.pilar_derrota = None  # chave do pilar que cortou o jogador
        self.polemica = False  # a última resposta mexeu forte nos pilares: mais flashes
        self.mudar_etapa("pergunta")

    def mudar_etapa(self, etapa):
        self.etapa = etapa
        self.inicio_etapa = self.quadros
        self.digitado = 0.0  # letras da pergunta já na tela
        self.fim_digitacao = None  # quadro em que a pergunta terminou de aparecer

    def tempo_etapa(self):
        return (self.quadros - self.inicio_etapa) / FPS

    def completar_digitacao(self):
        """Mostra a pergunta inteira de uma vez. Devolve True se ainda estava aparecendo."""
        if self.fim_digitacao is not None:
            return False
        self.digitado = len(self.pergunta_atual()[2])
        self.fim_digitacao = self.quadros
        return True

    def respostas_liberadas(self):
        return self.etapa == "pergunta" and self.fim_digitacao is not None

    def entrada_resposta(self, i):
        """De 0 a 1: o quanto a resposta i já apareceu (todas esperam a pergunta terminar)."""
        if self.fim_digitacao is None:
            return 0.0
        tt = (self.quadros - self.fim_digitacao) / FPS - i * ATRASO_ENTRE_RESPOSTAS
        return limitar(tt / DUR_ENTRADA_RESPOSTA, 0.0, 1.0)

    def sortear_perguntas(self, fase_atual, gols, total_cobrancas):
        tag_fase = {0: "semi", 1: "final"}.get(fase_atual, "geral")
        tag_placar = "folgado" if gols >= total_cobrancas else "raspando"
        disponiveis = [i for i in range(len(PERGUNTAS_ENTREVISTA)) if i not in self.usadas]
        if len(disponiveis) < PERGUNTAS_POR_COLETIVA:
            self.usadas.clear()
            disponiveis = list(range(len(PERGUNTAS_ENTREVISTA)))

        def pontuar(i):
            tags = PERGUNTAS_ENTREVISTA[i][0]
            peso = 0
            if tag_fase in tags:
                peso += 3
            if tag_placar in tags:
                peso += 2
            return peso + random.random() * 2.5

        escolhidas = sorted(disponiveis, key=pontuar, reverse=True)[:PERGUNTAS_POR_COLETIVA]
        self.usadas.update(escolhidas)
        return [PERGUNTAS_ENTREVISTA[i] for i in escolhidas]

    def iniciar_coletiva(self, copa):
        self.resetar_estado_tela()
        self.fase_origem = copa.fase
        self.perguntas = self.sortear_perguntas(copa.fase, copa.gols, copa.total_cobrancas)

    def pergunta_atual(self):
        return self.perguntas[self.indice]

    def mover_selecao(self, delta):
        if self.respostas_liberadas():
            self.selecionada = (self.selecionada + delta) % 3

    def escolher_indice(self, idx):
        if self.etapa == "pergunta" and not self.respostas_liberadas():
            self.completar_digitacao()  # qualquer tecla enquanto a pergunta aparece só completa o texto
        elif self.etapa == "pergunta" and 0 <= idx < 3:
            self.selecionada = idx
            self.confirmar()

    def confirmar(self):
        if self.etapa == "pergunta":
            if self.completar_digitacao():
                return
            _, _, _, opcoes = self.pergunta_atual()
            _, efeitos, reacao = opcoes[self.selecionada]
            self.deltas_atuais = dict(efeitos)
            self.reacao_atual = reacao
            for p in PILARES_ENTREVISTA:
                chave = p["chave"]
                novo = limitar(self.valores[chave] + efeitos.get(chave, 0), 0, 100)
                self.valores[chave] = novo
                if novo <= 0 and not self.eliminado:
                    self.eliminado = True
                    self.motivo_derrota = p["derrota_zero"]
                    self.pilar_derrota = chave
                elif novo >= 100 and not self.eliminado:
                    self.eliminado = True
                    self.motivo_derrota = p["derrota_cem"]
                    self.pilar_derrota = chave
            self.polemica = self.eliminado or max(abs(d) for d in efeitos.values()) >= 16
            self.mudar_etapa("reacao")
        elif self.etapa == "reacao":
            if self.eliminado:
                if self.tempo_etapa() >= T_LIBERA_CORTE:  # o corte não pode ser pulado antes do carimbo
                    self.concluida = True
                return
            self.indice += 1
            if self.indice < len(self.perguntas):
                self.selecionada = 0
                self.mudar_etapa("pergunta")
            else:
                self.mudar_etapa("resumo")
        elif self.etapa == "resumo":
            self.concluida = True

    def clicar(self, pos):
        if self.etapa == "pergunta":
            if not self.respostas_liberadas():
                self.completar_digitacao()
                return
            for i, rect in enumerate(self.rects_opcoes):
                if rect.collidepoint(pos):
                    self.escolher_indice(i)
                    return
        else:
            self.confirmar()

    def atualizar_hover(self, pos):
        if self.respostas_liberadas():
            for i, rect in enumerate(self.rects_opcoes):
                if rect.collidepoint(pos):
                    self.selecionada = i
                    return

    def manchete(self):
        """A manchete da repercussão: o pilar que mais subiu e o que mais caiu."""
        if self.eliminado:
            return self.motivo_derrota[0]
        subiu = max(self.deltas_atuais, key=self.deltas_atuais.get)
        caiu = min(self.deltas_atuais, key=self.deltas_atuais.get)
        partes = []
        if self.deltas_atuais[subiu] > 0:
            partes.append(MANCHETES[subiu][0])
        if self.deltas_atuais[caiu] < 0:
            partes.append(MANCHETES[caiu][1])
        return ", MAS ".join(partes) if len(partes) == 2 else (partes[0] if partes else "COLETIVA MORNA")

    def efeitos_ativos(self):
        v = self.valores
        reserva = v["tecnico"] <= LIMITE_BAIXO_PILAR
        vel_seta_mult = 1.0
        vel_forca_mult = 1.0
        leitura_goleiro = 0.0
        alertas = []

        if v["tecnico"] <= LIMITE_BAIXO_PILAR:
            alertas.append(PILARES_ENTREVISTA[0]["alerta_baixo"])
        elif v["tecnico"] >= LIMITE_ALTO_PILAR:
            vel_forca_mult *= 1.25
            alertas.append(PILARES_ENTREVISTA[0]["alerta_alto"])

        if v["torcida"] <= LIMITE_BAIXO_PILAR:
            vel_seta_mult *= 1.30
            alertas.append(PILARES_ENTREVISTA[1]["alerta_baixo"])
        elif v["torcida"] >= LIMITE_ALTO_PILAR:
            vel_seta_mult *= 1.20
            alertas.append(PILARES_ENTREVISTA[1]["alerta_alto"])

        if v["elenco"] <= LIMITE_BAIXO_PILAR:
            vel_forca_mult *= 1.30
            alertas.append(PILARES_ENTREVISTA[2]["alerta_baixo"])
        elif v["elenco"] >= LIMITE_ALTO_PILAR:
            vel_seta_mult *= 1.20
            alertas.append(PILARES_ENTREVISTA[2]["alerta_alto"])

        if v["midia"] <= LIMITE_BAIXO_PILAR:
            leitura_goleiro = max(leitura_goleiro, 0.35)
            alertas.append(PILARES_ENTREVISTA[3]["alerta_baixo"])
        elif v["midia"] >= LIMITE_ALTO_PILAR:
            leitura_goleiro = max(leitura_goleiro, 0.25)
            alertas.append(PILARES_ENTREVISTA[3]["alerta_alto"])

        return {
            "reserva": reserva,
            "vel_seta_mult": vel_seta_mult,
            "vel_forca_mult": vel_forca_mult,
            "leitura_goleiro": leitura_goleiro,
            "alertas": alertas,
        }

    def atualizar(self):
        self.quadros += 1
        for chave, alvo in self.valores.items():
            self.valores_visuais[chave] = lerp(self.valores_visuais[chave], alvo, 0.16)
        if self.etapa == "pergunta" and self.fim_digitacao is None:  # a pergunta aparecendo letra por letra
            self.digitado += VEL_DIGITACAO / FPS
            if self.digitado >= len(self.pergunta_atual()[2]):
                self.fim_digitacao = self.quadros
        # flashes de câmera: de vez em quando, e uma rajada logo depois de cada resposta
        chance = 0.025
        if self.etapa == "reacao" and self.tempo_etapa() < 1.0:
            chance = 0.3 if self.polemica else 0.08
        if random.random() < chance:
            self.flashes.append([random.uniform(20, LARGURA_COLETIVA - 20),
                                 random.uniform(Y_CENA + 14, Y_CENA_FIM - 70), 0])
        for f in self.flashes:
            f[2] += 1
        self.flashes = [f for f in self.flashes if f[2] < 6]

    def desenhar_pilar(self, tela, i, impactos_preview, tremor=0):
        """Um pilar: nome, valor, barra com as zonas de risco, a prévia da resposta marcada e,
        na repercussão, o brilho na ponta da barra e quanto ela mudou, subindo e sumindo."""
        a = arte_coletiva()
        p = PILARES_ENTREVISTA[i]
        chave = p["chave"]
        val = self.valores_visuais[chave]
        real = self.valores[chave]
        em_risco = real <= LIMITE_BAIXO_PILAR or real >= LIMITE_ALTO_PILAR
        caixa = pygame.Rect(33 + i * 308 + tremor, 136, 290, 70)
        tela.blit(painel_escuro(caixa.w, caixa.h, 10, 205, (235, 75, 65) if em_risco else DOURADO), caixa)
        cor_nome = (255, 125, 105) if em_risco else TEXTO
        nome = texto_contornado(p["nome"].upper(), 26, cor_nome, (6, 10, 26), 2)
        if "altura_nome" not in a:  # todos os nomes na mesma linha de base, com ou sem acento
            a["altura_nome"] = texto_contornado("ELENCO", 26, TEXTO, (6, 10, 26), 2).get_height()
        nome_r = nome.get_rect(bottomleft=(caixa.x + 12, caixa.y + 7 + a["altura_nome"]))
        tela.blit(nome, nome_r)
        valor = texto_contornado(f"{round(val)}", 29, AMARELO if not em_risco else (255, 125, 105), (6, 10, 26), 2)
        valor_r = valor.get_rect(topright=(caixa.right - 12, caixa.y + 5))
        tela.blit(valor, valor_r)
        barra = pygame.Rect(caixa.x + 12, caixa.y + 42, caixa.w - 24, 14)
        pygame.draw.rect(tela, (26, 30, 52), barra, border_radius=6)
        pygame.draw.rect(tela, (92, 30, 36), (barra.x, barra.y, round(barra.w * 0.25), barra.h), border_radius=6)
        pygame.draw.rect(tela, (92, 30, 36), (barra.x + round(barra.w * 0.8), barra.y, barra.w - round(barra.w * 0.8),
                                              barra.h), border_radius=6)
        cheio = max(5, round(barra.w * val / 100))
        pygame.draw.rect(tela, (235, 75, 65) if em_risco else p["cor"], (barra.x, barra.y, cheio, barra.h), border_radius=6)
        pygame.draw.rect(tela, (235, 185, 40, 200), barra, 1, border_radius=6)
        if self.etapa == "pergunta" and chave in impactos_preview:  # a resposta marcada mexe neste pilar
            raio = 6 if abs(impactos_preview[chave]) >= 14 else 4
            pygame.draw.circle(tela, AMARELO, (barra.centerx, barra.bottom + 7), raio)
        if self.etapa == "reacao" and chave in self.deltas_atuais:
            ponta = (barra.x + cheio, barra.centery)
            if abs(val - real) > 0.4:  # a barra ainda está correndo
                tela.blit(a["ponta"], a["ponta"].get_rect(center=ponta), special_flags=pygame.BLEND_RGB_ADD)
            tt = self.tempo_etapa()
            if tt < 1.4:  # quanto mudou: sai da ponta da barra, sobe e some
                d = self.deltas_atuais[chave]
                dimg = texto_contornado(f"{d:+d}", 28, (95, 230, 125) if d > 0 else (255, 105, 95), (6, 10, 26), 2)
                k = tt / 1.4
                dimg.set_alpha(255 if tt < 0.7 else round(255 * (1 - (tt - 0.7) / 0.7)))
                meia = dimg.get_width() / 2  # sobe da ponta da barra, mas no vão entre o nome e o valor
                x = limitar(ponta[0], nome_r.right + 8 + meia, valor_r.left - 8 - meia)
                tela.blit(dimg, dimg.get_rect(midbottom=(x, barra.y - 2 - round(26 * (1 - (1 - k) ** 2)))))

    def desenhar_pilares(self, tela, impactos_preview):
        """Cabeçalho de transmissão: selo AO VIVO, título dourado, subtítulo e os 4 pilares em painéis."""
        a = arte_coletiva()
        t = self.quadros / FPS
        tela.blit(a["ao_vivo"], (16, 14))
        if int(t * 2) % 2 == 0:
            pygame.draw.circle(tela, BRANCO, (27, 25), 4)
        proxima = FASES_COPA[self.fase_origem + 1][1]
        titulo, mascara = titulo_coletiva(f"COLETIVA PRÉ-{proxima}")
        img = titulo_pousando(titulo, min(1.0, t / DUR_TITULO))
        centro_titulo = (CENTRO_COLETIVA, 52)
        tela.blit(img, img.get_rect(center=centro_titulo))
        ciclo = (t - 1.0) % 5.0
        if t > 1.0 and ciclo < 0.7:
            reflexo_titulo(tela, titulo, mascara, centro_titulo, ciclo / 0.7)
        sub = (f"Pergunta {min(self.indice + 1, len(self.perguntas))} de {len(self.perguntas)}"
               if self.etapa != "resumo" else "Resumo pré-jogo") + "  ·  0 ou 100 num pilar: cortado"
        chave_sub = ("sub", sub)
        if chave_sub not in a["titulos"]:
            a["titulos"][chave_sub] = criar_subtitulo(sub, 860).convert_alpha()
        tela.blit(a["titulos"][chave_sub], a["titulos"][chave_sub].get_rect(center=(CENTRO_COLETIVA, 110)))
        for i in range(len(PILARES_ENTREVISTA)):
            self.desenhar_pilar(tela, i, impactos_preview)

    def desenhar_cena_imprensa(self, tela, id_reporter, pergunta, humor_jogador, letras=None):
        """Sala de imprensa à noite: flashes na parede, repórter com microfone, jogador à mesa, jornalistas
        em primeiro plano e o balão da fala. letras: quantas letras da fala já apareceram (None: todas)."""
        a = arte_coletiva()
        tela.set_clip(pygame.Rect(0, Y_CENA, LARGURA_COLETIVA, Y_CENA_FIM - Y_CENA))
        for x, y, idade in self.flashes:
            img = a["flash"][min(2, idade // 2)]
            tela.blit(img, img.get_rect(center=(x, y)), special_flags=pygame.BLEND_RGB_ADD)
            if idade < 2:
                pygame.draw.line(tela, BRANCO, (x - 6, y), (x + 6, y))
                pygame.draw.line(tela, BRANCO, (x, y - 6), (x, y + 6))
        img, pes = a["reporteres"][id_reporter]
        respira = math.sin(self.quadros / FPS * 2.1) * 1.4
        tela.blit(a["sombra"], a["sombra"].get_rect(center=(X_REPORTER, PES_REPORTER)))
        tela.blit(img, (round(X_REPORTER - pes[0]), round(PES_REPORTER - pes[1] + respira * 0.5)))
        nome_rep, _, cor_mic = REPORTERES[id_reporter]
        cracha = pygame.Rect(X_REPORTER + 5, round(PES_REPORTER - 108 + respira * 0.5), 14, 18)  # crachá da emissora
        pygame.draw.line(tela, cor_mic, (X_REPORTER - 6, cracha.y - 17), (cracha.centerx, cracha.y), 2)
        pygame.draw.rect(tela, cor_mic, cracha, border_radius=2)
        pygame.draw.rect(tela, BRANCO, cracha.inflate(-7, -11).move(0, 2))
        rosto = {"feliz": "sorriso", "triste": "triste"}.get(humor_jogador, "confiante")
        img, pes = a["jogador"][rosto]
        respira = math.sin(self.quadros / FPS * 2.1 + 1.6) * 1.4
        tela.blit(img, (round(X_ENTREVISTADO - pes[0]), round(PES_ENTREVISTADO - pes[1] + respira * 0.5)))
        tela.blit(a["mesa"], (0, 0))
        tela.blit(a["plateia"], (0, 0))
        tela.set_clip(None)

        # balão da fala, escuro com filete dourado, com o nome da emissora num selo
        balao = pygame.Rect(260, 246, 620, 146)
        ponta = (X_REPORTER + 44, balao.y + 74)  # o bico do balão aponta para o repórter
        tela.blit(painel_escuro(balao.w, balao.h, 14, 225), balao)
        pygame.draw.polygon(tela, (6, 10, 30), [(balao.x + 1, balao.y + 55), ponta, (balao.x + 1, balao.y + 84)])
        pygame.draw.lines(tela, DOURADO, False, [(balao.x, balao.y + 55), ponta, (balao.x, balao.y + 84)], 1)
        selo = texto_contornado(nome_rep.upper(), 22, BRANCO, (6, 10, 26), 2)
        caixa_selo = pygame.Rect(balao.x + 17, balao.y - 13, selo.get_width() + 19, 26)
        pygame.draw.rect(tela, cor_mic, caixa_selo, border_radius=6)
        pygame.draw.rect(tela, (6, 10, 30), caixa_selo, 1, border_radius=6)
        tela.blit(selo, selo.get_rect(center=caixa_selo.center))
        f = fonte(29)
        linhas = quebrar_texto(pergunta, f, balao.width - 40)[:4]  # quebra pelo texto inteiro: nada pula de linha
        y0 = balao.centery - len(linhas) * 28 // 2 + 7
        restam = len(pergunta) if letras is None else int(letras)
        x_fim, y_fim = balao.x + 20, y0
        for k, linha in enumerate(linhas):
            parte = linha[:max(0, restam)]
            restam -= len(linha) + 1  # +1: o espaço que a quebra de linha engoliu
            if parte:
                img = f.render(parte, True, TEXTO)
                tela.blit(img, (balao.x + 20, y0 + k * 28))
                x_fim, y_fim = balao.x + 20 + img.get_width(), y0 + k * 28
            if restam < 0:
                break
        if letras is not None and letras < len(pergunta) and int(self.quadros / FPS * 6) % 2 == 0:
            pygame.draw.rect(tela, TEXTO, (x_fim + 3, y_fim + 2, 3, 20))  # cursor piscando enquanto digita

    def desenhar_respostas(self, tela, opcoes):
        """As três respostas: só aparecem quando a pergunta termina, uma após a outra, subindo um pouco."""
        a = arte_coletiva()
        self.rects_opcoes = []
        f_op = fonte(29)
        for i, (fala, _, _) in enumerate(opcoes):
            rect = pygame.Rect(60, 464 + i * 70, LARGURA_COLETIVA - 120, 60)
            self.rects_opcoes.append(rect)
            k = self.entrada_resposta(i)
            if k <= 0:
                continue
            k = 1 - (1 - k) ** 3  # desacelera no fim
            camada = pygame.Surface((rect.w + 40, rect.h + 40), pygame.SRCALPHA)
            r = rect.move(-rect.x + 20, -rect.y + 20)
            ativo = i == self.selecionada and self.respostas_liberadas()
            if ativo:
                camada.blit(a["brilho"], a["brilho"].get_rect(center=r.center), special_flags=pygame.BLEND_RGB_ADD)
            camada.blit(painel_escuro(r.w, r.h, 30, 235 if ativo else 190, DOURADO if ativo else (70, 80, 120),
                                      2 if ativo else 1, (20, 30, 74) if ativo else (6, 10, 30)), r)
            tecla_r = pygame.Rect(r.x + 16, r.centery - 18, 38, 34)
            desenhar_tecla(camada, tecla_r, fonte(29).render(str(i + 1), True, (30, 30, 42)), 1.08)
            linhas = quebrar_texto(fala, f_op, r.width - 100)[:2]
            y0 = r.centery - len(linhas) * 25 // 2 + 1
            for n, linha in enumerate(linhas):
                img = f_op.render(linha, True, BRANCO if ativo else (196, 204, 226))
                camada.blit(img, (r.x + 74, y0 + n * 25))
            camada.set_alpha(round(255 * k))
            tela.blit(camada, (rect.x - 20, rect.y - 20 + round(10 * (1 - k))))
        k = self.entrada_resposta(2)
        if k > 0:
            x = CENTRO_COLETIVA - (sum(b.get_width() for b in a["ajuda"]) + 24) // 2
            for b in a["ajuda"]:
                b.set_alpha(round(255 * k))
                tela.blit(b, (x, 692 - b.get_height() // 2))
                x += b.get_width() + 24

    def desenhar_manchete(self, tela, tempo):
        """A repercussão como plantão de TV: selo URGENTE, a manchete e, embaixo, a frase da reação."""
        vermelho = (255, 105, 95)
        frase = self.motivo_derrota[1] if self.eliminado else self.reacao_atual
        linhas = quebrar_texto(frase, fonte(30), LARGURA_COLETIVA - 300)[:3]
        painel = pygame.Rect(120, 466, LARGURA_COLETIVA - 240, 86 + len(linhas) * 30)
        tela.blit(painel_escuro(painel.w, painel.h, 14, 228, vermelho if self.eliminado else DOURADO, 2), painel)
        selo = texto_contornado("URGENTE", 24, BRANCO, (90, 10, 10), 2)
        caixa = pygame.Rect(painel.x + 20, painel.y + 18, selo.get_width() + 34, 34)
        pygame.draw.rect(tela, (205, 40, 40), caixa, border_radius=6)
        if int(tempo * 2) % 2 == 0:
            pygame.draw.circle(tela, BRANCO, (caixa.x + 13, caixa.centery), 4)
        tela.blit(selo, selo.get_rect(midleft=(caixa.x + 24, caixa.centery)))
        titulo = texto_contornado(self.manchete(), 38, vermelho if self.eliminado else AMARELO, (6, 10, 26), 3)
        largura_max = painel.right - 20 - (caixa.right + 16)
        if titulo.get_width() > largura_max:  # manchete longa: aperta um pouco, sem quebrar a linha
            titulo = pygame.transform.smoothscale(titulo, (largura_max, titulo.get_height()))
        tela.blit(titulo, titulo.get_rect(midleft=(caixa.right + 16, caixa.centery + 1)))
        pygame.draw.line(tela, (70, 80, 120), (painel.x + 20, caixa.bottom + 12), (painel.right - 20, caixa.bottom + 12))
        for k, linha in enumerate(linhas):
            img = texto_contornado(linha, 30, TEXTO, (6, 10, 26), 2)
            tela.blit(img, (painel.x + 22, caixa.bottom + 22 + k * 30))
        return painel

    def desenhar_corte(self, tela, tempo):
        """Quando o jogador é cortado: a cena escurece, o pilar culpado treme em vermelho e cai o carimbo."""
        a = arte_coletiva()
        escuro = pygame.Surface((LARGURA_COLETIVA, ALTURA_COLETIVA))
        escuro.set_alpha(round(150 * min(1.0, tempo / 0.5)))
        tela.blit(escuro, (0, 0))
        i = [p["chave"] for p in PILARES_ENTREVISTA].index(self.pilar_derrota)
        tremor = round(math.sin(tempo * 55) * 5 * max(0.25, 1 - tempo / 1.2))
        self.desenhar_pilar(tela, i, {}, tremor)
        if tempo >= T_CARIMBO:  # o carimbo bate: começa grande e assenta
            k = min(1.0, (tempo - T_CARIMBO) / 0.15)
            img = a["carimbo"]
            if k < 1:
                img = pygame.transform.smoothscale_by(img, 1.6 - 0.6 * k)
                img.set_alpha(round(255 * k))
            tela.blit(img, img.get_rect(center=(CENTRO_COLETIVA, 318)))

    def desenhar(self, tela, t):
        a = arte_coletiva()
        tela.blit(a["sala"], (0, 0))
        if self.etapa in ("pergunta", "reacao"):
            _, id_rep, texto_pergunta, opcoes = self.pergunta_atual()
        else:
            _, id_rep, texto_pergunta, opcoes = self.perguntas[-1]
        impactos_preview = opcoes[self.selecionada][1] if self.respostas_liberadas() else {}
        self.desenhar_pilares(tela, impactos_preview)
        tempo = self.quadros / FPS
        tempo_etapa = self.tempo_etapa()

        if self.etapa == "pergunta":
            self.desenhar_cena_imprensa(tela, id_rep, texto_pergunta, None, self.digitado)
            self.desenhar_respostas(tela, opcoes)

        elif self.etapa == "reacao":
            humor = "triste" if self.eliminado else "feliz"
            self.desenhar_cena_imprensa(tela, id_rep, self.reacao_atual, humor)
            if self.eliminado:
                self.desenhar_corte(tela, tempo_etapa)
            painel = self.desenhar_manchete(tela, tempo)
            if not self.eliminado or tempo_etapa >= T_LIBERA_CORTE:
                botao_pulsando(tela, a["botao_continuar"], a["brilho"],
                               (CENTRO_COLETIVA, min(max(painel.bottom + 52, 656), ALTURA_COLETIVA - 40)), tempo)

        else:  # resumo pré-jogo
            efeitos = self.efeitos_ativos()
            self.desenhar_cena_imprensa(tela, id_rep, "Coletiva encerrada! Hora de ir para a marca da cal.", "feliz")
            n_linhas = 1 if not efeitos["alertas"] else (len(efeitos["alertas"][:4]) + 1) // 2
            painel = pygame.Rect(120, 466, LARGURA_COLETIVA - 240, 85 + n_linhas * 38)
            tela.blit(painel_escuro(painel.w, painel.h, 14, 220, DOURADO, 2), painel)
            proxima = FASES_COPA[self.fase_origem + 1][1]
            titulo = f"CONDIÇÕES PARA AS {proxima}" if "QUARTAS" in proxima else f"CONDIÇÕES PARA A {proxima}"
            img = texto_contornado(titulo, 38, AMARELO, (6, 10, 26), 3)
            tela.blit(img, img.get_rect(center=(CENTRO_COLETIVA, painel.y + 31)))
            if not efeitos["alertas"]:
                img = texto_contornado("Clima equilibrado! Você entra titular e sem penalidades.", 31, (95, 230, 125),
                                       (6, 10, 26), 2)
                tela.blit(img, img.get_rect(center=(CENTRO_COLETIVA, painel.y + 84)))
            else:
                alertas = efeitos["alertas"][:4]
                for k, alerta in enumerate(alertas):  # em duas colunas, cada um com um sinal de atenção
                    cx = painel.x + 60 + (k % 2) * (painel.w // 2)
                    cy = painel.y + 78 + (k // 2) * 38
                    pygame.draw.circle(tela, (255, 155, 80), (cx, cy), 13)
                    sinal = texto_contornado("!", 26, (20, 16, 10), (255, 155, 80), 1)
                    tela.blit(sinal, sinal.get_rect(center=(cx, cy + 1)))
                    img = texto_contornado(alerta, 29, (255, 205, 160), (6, 10, 26), 2)
                    tela.blit(img, img.get_rect(midleft=(cx + 24, cy)))
            botao_pulsando(tela, a["botao_campo"], a["brilho"],
                           (CENTRO_COLETIVA, min(max(painel.bottom + 52, 656), ALTURA_COLETIVA - 40)), tempo)
