# Da Várzea à Copa

Jogo em Python com Pygame que conta a trajetória de um jogador de futebol: ele começa descalço num campo de barro, evolui na carreira e termina disputando a Copa do Mundo, num mata-mata decidido nos pênaltis.

## Participantes

- Benjamim Bahia
- Rafael Gomes
- João Vitor Godoy
- Vitor Didier
- Miguel Remides
- Eduardo Aguiar

## Como executar

É preciso ter o Python 3.13 instalado (o Pygame 2.6.1 não tem pacote pronto para o 3.14). Os comandos abaixo são para Windows e devem ser rodados dentro da pasta do projeto:

```powershell
py -3.13 -m pip install pygame
py -3.13 jogo.py
```

## Controles

| Tecla | Ação |
|---|---|
| Espaço | Começar, avançar nas telas, travar a direção e chutar |
| Setas ou WASD | Mover o jogador |
| R | Voltar ao menu, na tela de campeão, de vice ou de derrota |
| M | Ligar e desligar o som |
| Esc | Fechar o jogo |

## Sons

Os sons são gerados pelo próprio código quando o jogo abre, sem arquivos de áudio. Se o computador não tiver áudio, o jogo roda normalmente, em silêncio.

| Nome | Quando toca |
|---|---|
| `apito` | No começo de cada etapa e de cada fase da Copa |
| `chute` | Quando o batedor encosta na bola |
| `gol` | Quando a cobrança entra, com a comemoração |
| `lamento` | Quando o goleiro defende ou a bola vai para fora |
| `item` | Ao pegar a chuteira, o energético ou a camisa |
| `vida` | Ao perder uma vida |
| `derrota` | Na tela de derrota |
| `torcida` | Ao fundo, em volume baixo e em repetição, durante as cobranças de cada fase da Copa |
| `vitoria` | Uma vez, ao entrar na tela de campeão: fanfarra com a torcida explodindo, de cerca de 5 segundos |

Para trocar um som, crie a pasta `sons` ao lado do `jogo.py` e coloque nela um arquivo com o nome da tabela, em `.wav`, `.ogg` ou `.mp3` (por exemplo, `sons/apito.wav`). Se o arquivo não puder ser lido, o jogo usa o som gerado. O arquivo de `torcida` toca em repetição. Apertar R numa tela final interrompe o som que estiver tocando, inclusive a fanfarra.

Os volumes ficam no começo do `jogo.py`, nas constantes `VOLUME_...`, de `0.0` a `1.0`.

## Como o jogo funciona

O jogo tem quatro etapas. Nas três primeiras, o objetivo é atravessar o campo e pegar um item sem encostar nos adversários. A quarta é a Copa do Mundo, um mata-mata decidido nos pênaltis. Depois de cada item coletado, uma tela mostra a evolução do jogador antes da etapa seguinte.

Poças de lama reduzem a velocidade do jogador enquanto os pés estiverem nelas. Não há limite de tempo.

### Vidas

Cada uma das três etapas de coleta começa com 4 vidas, mostradas como corações no meio da barra do topo. Ao passar de etapa, as vidas voltam a 4.

Quem encosta em um adversário ou no guarda é desarmado: perde 1 vida, volta ao início da etapa e fica um instante protegido, piscando. Um mesmo contato nunca tira mais de uma vida. O coração perdido pisca e fica só com o contorno, e a mensagem de desarme diz quantas vidas restam.

Ao perder a última vida, o jogo vai para a tela de derrota. A Copa não usa vidas.

Para mudar a quantidade, altere `VIDAS` no começo do `jogo.py`.

Alguns adversários apenas circulam pelo campo. Outros marcam o jogador, ou seja, vão atrás dele. Além deles, cada etapa tem um guarda que protege o item.

| Etapa | Cenário | Adversários (fora o guarda) | Poças de lama | Item |
|---|---|---|---|---|
| 1. Base | Campo de barro com traves de madeira | 3, nenhum marca | 5 | Chuteira |
| 2. Bairro | Gramado malcuidado, com falhas de terra | 4, um marca | 2 pequenas | Energético |
| 3. Profissional | Gramado listrado de clube | 5, três marcam | Nenhuma | Camisa amarela |

A cada etapa, o jogador, os adversários, o item e o guarda ficam mais rápidos.

### Item e guarda

O item fica sempre do lado direito do campo e sobe e desce sem parar por toda a área abaixo do placar, invertendo nas bordas.

O guarda usa o uniforme dos rivais da etapa, é um pouco maior que eles e patrulha na vertical logo à frente do item. Ele alcança todos os pontos de onde dá para pegar o item, então não adianta ficar parado ali esperando: é preciso aguardar antes dele e avançar no momento em que o guarda estiver longe e o item estiver passando.

Velocidades em pixels por quadro (o jogo roda a 60 quadros por segundo):

| Etapa | Item | Guarda |
|---|---|---|
| 1. Base | 5 | 2,5 |
| 2. Bairro | 8 | 4 |
| 3. Profissional | 11 | 6 |

Para ajustar, mude `VEL_ITEM` e `VEL_GUARDA` no começo do `jogo.py`.

### Evolução do jogador

1. **Base:** roupa simples, descalço.
2. **Bairro:** mesma roupa, agora com chuteira.
3. **Profissional:** uniforme do clube.
4. **Seleção:** camisa amarela número 10.

### Etapa 4: a Copa do Mundo nos pênaltis

A Copa tem quatro fases (oitavas, quartas, semifinal e final), cada uma num estádio, com 3 cobranças. Para passar, é preciso fazer pelo menos 2 gols nas oitavas e nas quartas e os 3 gols na semifinal e na final. As três cobranças são batidas mesmo quando a fase já está decidida.

Cada cobrança tem dois passos:

1. **Direção:** uma seta balança sobre a bola, de 45° para cada lado. Aperte Espaço para travá-la.
2. **Força:** uma barra sobe e desce. Aperte Espaço para chutar. Acima da linha branca da barra (força 80), a bola vai por cima do gol.

O batedor corre até a bola e, quando encosta nela, a bola sai na direção da seta; quanto mais forte o chute, mais alto ela vai. No mesmo instante o goleiro sorteia, com a mesma chance, uma de cinco reações: pular para a direita ou para a esquerda, alto ou baixo, ou ficar no meio, agachando e se levantando no mesmo lugar. A bola vale gol se parar inteira dentro do gol sem tocar no goleiro. Só contam as partes visíveis dele e da bola, no momento em que ela chega. O resultado (GOL, DEFENDEU ou FORA) fica 2,5 segundos na tela, e os círculos no canto de cima mostram as cobranças da fase.

Entre uma fase e outra, uma tela mostra o placar da fase, o caminho até a final e quantos gols a próxima fase pede. Espaço continua.

A disputa, as imagens dos estádios, do batedor, do goleiro, da bola, da seta e do placar vêm de `pênaltis_pygame.py`, de um colega. O jogo usa as cópias em `assets/penalti/`. A cena é desenhada em 960x540, como no original, e reduzida para 800x450 entre duas faixas: a de cima mostra a fase e o placar, e a de baixo, as instruções. O original andava um passo a cada quadro, a 200 quadros por segundo; aqui a lógica anda em passos de 1/200 s, então a velocidade é a mesma a 60 quadros por segundo. As regras diferentes são duas, ambas do goleiro: o original contava como defesa o retângulo inteiro da imagem dele, incluindo as partes transparentes, e não tinha a opção de ficar no meio.

### Finais

- **Vencer a final:** o jogador levanta a taça como campeão do mundo (veja abaixo).
- **Perder a final:** termina como vice-campeão, no pódio, com a medalha de prata.
- **Cair nas oitavas, nas quartas ou na semifinal, ou ficar sem vidas em uma etapa de coleta:** a tela "VOCÊ FALHOU EM SER JOGADOR" mostra o jogador, à noite, sentado no quarto estudando para o ENEM no computador, com a bola e a chuteira esquecidas no canto.

Em qualquer final, R volta ao menu, e a próxima partida recomeça da etapa 1, com as vidas cheias. Na tela de derrota, as teclas (menos Esc e M) ficam bloqueadas no primeiro segundo, para a cena não ser pulada sem querer; a linha com R e Esc aparece quando elas voltam a funcionar.

### Tela de campeão

É uma final de Copa à noite, com cara de transmissão de TV. A entrada dura cerca de 3 segundos:

1. O estádio está escuro, e só o jogador, no pódio, está iluminado.
2. Os refletores acendem, primeiro o da esquerda e depois o da direita.
3. O jogador ergue a taça.
4. O título entra e assenta, junto com o acorde final da fanfarra. Começam os fogos, os confetes saem dos canhões do palco e a torcida explode.

Depois, tudo continua em movimento: o jogador pula erguendo a taça, a torcida pula e faz ola, as bandeiras tremulam, há flashes de câmera, o painel de LED corre e caem confetes e fitas na frente e atrás do jogador. R e Esc funcionam desde o primeiro quadro.

Tudo é desenhado pelo código, sem imagens. O que não se move (céu, estádio, torcida, palco, quadros do jogador com a taça, título e botões) é desenhado uma vez, quando o jogo abre, o que leva cerca de 0,15 s. A cada quadro só se desenha o que se move.

## Organização do código

Todo o jogo está em `jogo.py`:

| Parte | O que faz |
|---|---|
| Cores e visuais | Define as cores e os uniformes |
| Funções `desenhar_...` e `fundo_...` | Desenham personagens, itens e cenários, sem arquivos de imagem (só a Copa usa imagens, de `assets/penalti/`) |
| Constantes no começo do arquivo | Tamanho da tela, número de vidas, velocidades do item e do guarda e volumes |
| Funções `som_...` e classe `Som` | Geram, carregam e tocam os sons |
| Classe `Fase` | Controla as etapas 1 a 3: movimento, adversários, guarda, lama, item e vidas |
| Classes `CopaPenaltis`, `GoleiroCopa` e `BatedorCopa` | Controlam a etapa 4: as quatro fases da Copa, a mira, a força, a bola, o goleiro e o batedor |
| Classe `TelaCampeao` | Desenha e anima a tela de campeão; os momentos da entrada ficam nas constantes `T_...` da seção |
| Função `main` | Laço principal e troca entre as telas |
