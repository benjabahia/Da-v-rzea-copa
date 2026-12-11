"""Da Várzea à Copa: ponto de entrada do jogo. Rode com: python main.py (ou python main.py --tela-cheia)"""
import sys
from types import SimpleNamespace

import pygame

from constants import ALTURA, FPS, LARGURA, LARGURA_LARGA, VISUAL_JOGADOR
from utils.textos import desenhar_aviso_espaco
from classes import visual_derrota, visual_fim
from classes.coletiva import ALTURA_COLETIVA, EntrevistaCopa, LARGURA_COLETIVA
from classes.fase import Fase
from classes.janela import escala_do_windows, Janela
from classes.som import Som
from classes.tela_campeao import TelaCampeao
from classes.tela_inicial import desenhar_menu, TelaInicial
from classes.transicao import desenhar_transicao


def main():
    escala = escala_do_windows()  # antes de abrir a janela
    pygame.init()
    janela = Janela(escala, tela_cheia="--tela-cheia" in sys.argv[1:])  # F11 alterna durante o jogo
    tela_etapa = pygame.Surface(janela.tamanho).convert()  # etapas 1 a 3, fim de rodada e derrota, do tamanho da janela
    tela_4x3 = pygame.Surface((LARGURA, ALTURA)).convert()  # capa e campeão
    tela_16x9 = pygame.Surface((LARGURA_COLETIVA, ALTURA_COLETIVA)).convert()  # coletiva, do tamanho da janela
    tela_larga = pygame.Surface((LARGURA_LARGA, ALTURA)).convert()  # capa e campeão com as bordas
    tela = tela_4x3  # a tela interna em uso; nos pênaltis, a do penaltis.py
    pygame.display.set_caption("Da Várzea à Copa")
    relogio = pygame.time.Clock()
    som = Som()

    capa = TelaInicial()
    tela_campeao = TelaCampeao()
    cena_derrota = visual_derrota.CenaDerrota(VISUAL_JOGADOR[1])  # o quarto do ENEM
    cena_derrota.preparar(*janela.tamanho)  # já na abertura, para a derrota não travar quando acontecer
    cena_fim = visual_fim.CenaFim()  # as telas de fim de rodada dos pênaltis
    inicio_fim = None  # quando a tela de fim de rodada apareceu; None enquanto a bola rola
    penaltis = None  # o penaltis.py é carregado na primeira vez que o jogador chega lá

    estado = "menu"
    fase = None
    entrevista = None  # coletiva de imprensa entre as fases dos pênaltis
    motivo_derrota = None  # título e frase da derrota quando o jogador é cortado na coletiva
    t = 0.0
    dt = 1 / FPS  # segundos que o último quadro durou de verdade; os pênaltis se movem por ele
    inicio_derrota = 0.0

    while True:
        t += 1 / FPS
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                return
            if evento.type == pygame.MOUSEMOTION and estado == "entrevista":
                entrevista.atualizar_hover(janela.para_tela(evento.pos, tela))
                continue
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1 and estado == "entrevista":
                entrevista.clicar(janela.para_tela(evento.pos, tela))
                continue
            if evento.type != pygame.KEYDOWN:
                continue
            if evento.key == pygame.K_ESCAPE:
                pygame.quit()
                return
            if evento.key == pygame.K_F11:
                janela.alternar_tela_cheia()
                continue
            if evento.key == pygame.K_m:
                som.alternar()
                continue
            if estado == "derrota" and t - inicio_derrota < 1:
                continue  # no primeiro segundo da derrota, só ESC funciona

            if estado == "entrevista":
                if evento.key in (pygame.K_UP, pygame.K_w):
                    entrevista.mover_selecao(-1)
                elif evento.key in (pygame.K_DOWN, pygame.K_s):
                    entrevista.mover_selecao(1)
                elif evento.key in (pygame.K_1, pygame.K_KP1):
                    entrevista.escolher_indice(0)
                elif evento.key in (pygame.K_2, pygame.K_KP2):
                    entrevista.escolher_indice(1)
                elif evento.key in (pygame.K_3, pygame.K_KP3):
                    entrevista.escolher_indice(2)
                elif evento.key in (pygame.K_SPACE, pygame.K_RETURN):
                    entrevista.confirmar()
                continue

            if estado == "penalti":
                acao = penaltis.evento(evento)
                if acao in ("enem", "menu"):
                    tela = tela_4x3
                    som.parar_tudo()
                    motivo_derrota = None
                    if acao == "enem":  # perdeu nos pênaltis: depois da tela de derrota, vem a do ENEM
                        estado, inicio_derrota = "derrota", t
                    else:  # campeão: R volta para a capa
                        estado, fase, entrevista = "menu", None, None
                        capa.iniciar()
                elif acao == "coletiva":  # passou de fase: coletiva de imprensa antes da próxima
                    tela = tela_16x9
                    entrevista.iniciar_coletiva(SimpleNamespace(fase=penaltis.fase - 1, gols=penaltis.pontuacao,
                                                                total_cobrancas=penaltis.total_cobrancas))
                    estado = "entrevista"
                continue

            if evento.key == pygame.K_SPACE:
                if estado == "menu":
                    fase, estado = Fase(1, janela.tamanho), "fase"
                    som.tocar("apito")
                elif estado == "trans1":
                    fase, estado = Fase(2, janela.tamanho), "fase"
                    som.tocar("apito")
                elif estado == "trans2":
                    fase, estado = Fase(3, janela.tamanho), "fase"
                    som.tocar("apito")
                elif estado == "trans3":
                    if penaltis is None:
                        from classes import penaltis
                    tela = penaltis.tela
                    penaltis.comecar()
                    entrevista, motivo_derrota = EntrevistaCopa(), None
                    estado = "penalti"
            elif evento.key == pygame.K_r and estado in ("derrota", "campeao"):
                estado, fase, entrevista, motivo_derrota = "menu", None, None, None
                som.parar_tudo()
                capa.iniciar()  # a capa recomeça a animação de entrada

        # atualização
        if estado == "fase":
            vidas_antes = fase.vidas
            pegou = fase.atualizar(pygame.key.get_pressed())
            if fase.vidas < vidas_antes:
                som.tocar("vida")
            if fase.vidas == 0:
                motivo_derrota = None
                estado, inicio_derrota = "derrota", t
                som.tocar("derrota")
            elif pegou:
                estado = f"trans{fase.numero}"
                som.tocar("item")
        elif estado == "entrevista":
            entrevista.atualizar()
            if entrevista.concluida:
                if entrevista.eliminado:  # cortado na coletiva: tela de derrota com o motivo
                    motivo_derrota = entrevista.motivo_derrota
                    tela = tela_4x3
                    estado, inicio_derrota = "derrota", t
                    som.tocar("derrota")
                else:  # volta aos pênaltis, com os efeitos da coletiva
                    tela = penaltis.tela
                    penaltis.proxima_fase(entrevista.efeitos_ativos())
                    estado = "penalti"
        elif estado == "menu":
            capa.atualizar()
        elif estado == "campeao":
            tela_campeao.atualizar()

        # desenho
        if estado == "menu":
            desenhar_menu(tela, capa)
        elif estado == "fase":
            fase.desenhar(tela_etapa, t)
        elif estado in ("trans1", "trans2", "trans3"):
            fase.desenhar(tela_etapa, t)
            desenhar_transicao(tela_etapa, fase.numero, t, fase.cena.pegou_em)
        elif estado == "penalti":
            penaltis.quadro(dt)
            for nome in penaltis.sons_pendentes:  # sons que aconteceram nos pênaltis neste quadro
                if nome == "iniciar_torcida":
                    som.iniciar_torcida()
                elif nome == "parar_torcida":
                    som.parar_torcida()
                else:
                    som.tocar(nome)
            penaltis.sons_pendentes.clear()
            if penaltis.campeao:  # venceu a final: a tela de campeão, desenhada pelo código, em 800x600
                tela = tela_4x3
                tela_campeao.iniciar()
                estado = "campeao"
            elif penaltis.fundo_jogo:
                inicio_fim = None
                if penaltis.aguardando:  # enquanto se vê o resultado da cobrança, adianta a arte do fim da rodada
                    telas = visual_fim.TELAS_DA_FASE[penaltis.fase]
                    if penaltis.contagem == penaltis.total_cobrancas:  # foi a última: já se sabe qual vai aparecer
                        arquivo = penaltis.tela_do_fim(penaltis.pontuacao >= penaltis.gols_para_passar())
                        telas = [visual_fim.TELA_DO_ARQUIVO[arquivo]] if arquivo in visual_fim.TELA_DO_ARQUIVO else []
                    cena_fim.adiantar(telas, janela.tamanho)
            else:  # acabou a rodada: classificado ou eliminado
                inicio_fim = t if inicio_fim is None else inicio_fim
                tela_fim = visual_fim.TELA_DO_ARQUIVO[penaltis.tela_fim]
                cena_fim.desenhar(tela_etapa, tela_fim, t, t - inicio_fim)
                if t - inicio_fim >= visual_fim.T_AVISO:
                    m = cena_fim.m
                    desenhar_aviso_espaco(tela_etapa, "PARA CONTINUAR", m.p(*visual_fim.CENTRO_AVISO[tela_fim]),
                                          t - inicio_fim - visual_fim.T_AVISO, escala=m.k, antes="PRESSIONE")
        elif estado == "campeao":
            tela_campeao.desenhar(tela)
        elif estado == "entrevista":
            entrevista.desenhar(tela, t)
        elif estado == "derrota":
            cena_derrota.desenhar(tela_etapa, t, t - inicio_derrota, t - inicio_derrota >= 1, motivo=motivo_derrota)

        # capa e campeão: o cenário continua nas bordas e a tela 800x600 vai no meio, em 16:9
        if estado == "menu":
            capa.desenhar_bordas(tela_larga, tela)
            janela.mostrar(tela_larga)
        elif estado == "campeao":
            tela_campeao.desenhar_bordas(tela_larga, tela)
            janela.mostrar(tela_larga)
        elif estado in ("fase", "trans1", "trans2", "trans3", "derrota") or estado == "penalti" and inicio_fim is not None:
            janela.mostrar(tela_etapa)
        else:
            janela.mostrar(tela)
        dt = min(relogio.tick(FPS) / 1000, 0.05)  # um engasgo não faz a jogada pular


if __name__ == "__main__":
    main()
