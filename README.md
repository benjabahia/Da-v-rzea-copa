# Da Várzea à Copa

Jogo em Python com Pygame que conta a trajetória de um jogador de futebol: ele começa descalço num campo de barro, evolui na carreira e termina batendo um pênalti na final da Copa do Mundo.

## Participantes

- Benjamim Bahia
- Rafael Gomes
- João Vitor Godoy
- Victor Didier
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
| `apito` | No começo de cada etapa, inclusive antes do pênalti |
| `chute` | Na cobrança do pênalti |
| `gol` | Quando o pênalti entra, com a comemoração |
| `lamento` | Quando o goleiro defende ou a bola vai para fora ou na trave |
| `item` | Ao pegar a chuteira, o energético ou a camisa |
| `vida` | Ao perder uma vida |
| `derrota` | Na tela de derrota |
| `torcida` | Ao fundo, em volume baixo e em repetição, só no pênalti |

Para trocar um som, crie a pasta `sons` ao lado do `jogo.py` e coloque nela um arquivo com o nome da tabela, em `.wav`, `.ogg` ou `.mp3` (por exemplo, `sons/apito.wav`). Se o arquivo não puder ser lido, o jogo usa o som gerado. O arquivo de `torcida` toca em repetição.

Os volumes ficam no começo do `jogo.py`, nas constantes `VOLUME_...`, de `0.0` a `1.0`.

## Como o jogo funciona

O jogo tem quatro etapas. Nas três primeiras, o objetivo é atravessar o campo e pegar um item sem encostar nos adversários. A quarta é a cobrança de pênalti. Depois de cada item coletado, uma tela mostra a evolução do jogador antes da etapa seguinte.

Poças de lama reduzem a velocidade do jogador enquanto os pés estiverem nelas. Não há limite de tempo.

### Vidas

Cada uma das três etapas de coleta começa com 4 vidas, mostradas como corações no meio da barra do topo. Ao passar de etapa, as vidas voltam a 4.

Quem encosta em um adversário ou no guarda é desarmado: perde 1 vida, volta ao início da etapa e fica um instante protegido, piscando. Um mesmo contato nunca tira mais de uma vida. O coração perdido pisca e fica só com o contorno, e a mensagem de desarme diz quantas vidas restam.

Ao perder a última vida, o jogo vai para a tela de derrota. A cobrança de pênalti não usa vidas.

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

### Etapa 4: o pênalti

A cobrança acontece em um estádio e tem dois passos:

1. **Direção:** uma seta balança de um lado para o outro. Aperte Espaço para travá-la.
2. **Força:** uma barra sobe e desce. Aperte Espaço para chutar.

| Chute | Resultado |
|---|---|
| Força acima de 90 | Vai por cima do gol |
| Mira na trave ou para fora | Erra o gol |
| Força abaixo de 30 | O goleiro defende |
| Força de 30 a 75 | Gol, a menos que o goleiro escolha o mesmo lado da bola |
| Força de 75 a 90, na direção do gol | Gol |

O goleiro escolhe o lado por sorteio.

### Finais

- **Gol:** o jogador levanta a taça como campeão do mundo.
- **Pênalti perdido:** termina como vice-campeão, no pódio, com a medalha de prata.
- **Sem vidas em uma etapa de coleta:** a tela "VOCÊ FALHOU EM SER JOGADOR" mostra o jogador, à noite, sentado no quarto estudando para o ENEM no computador, com a bola e a chuteira esquecidas no canto.

Em qualquer final, R volta ao menu, e a próxima partida recomeça da etapa 1, com as vidas cheias. Na tela de derrota, as teclas (menos Esc e M) ficam bloqueadas no primeiro segundo, para a cena não ser pulada sem querer; a linha com R e Esc aparece quando elas voltam a funcionar.

## Organização do código

Todo o jogo está em `jogo.py`:

| Parte | O que faz |
|---|---|
| Cores e visuais | Define as cores e os uniformes |
| Funções `desenhar_...` e `fundo_...` | Desenham personagens, itens e cenários, sem arquivos de imagem |
| Constantes no começo do arquivo | Tamanho da tela, número de vidas, velocidades do item e do guarda e volumes |
| Funções `som_...` e classe `Som` | Geram, carregam e tocam os sons |
| Classe `Fase` | Controla as etapas 1 a 3: movimento, adversários, guarda, lama, item e vidas |
| Classe `Penalti` | Controla a cobrança final |
| Função `main` | Laço principal e troca entre as telas |
