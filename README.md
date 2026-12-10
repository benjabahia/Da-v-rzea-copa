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
| R | Voltar ao menu, na tela de campeão ou de vice |
| Esc | Fechar o jogo |

## Como o jogo funciona

O jogo tem quatro etapas. Nas três primeiras, o objetivo é atravessar o campo e pegar um item sem encostar nos adversários. A quarta é a cobrança de pênalti. Depois de cada item coletado, uma tela mostra a evolução do jogador antes da etapa seguinte.

Quem encosta em um adversário é desarmado: volta ao início da etapa e fica um instante protegido, piscando. Não há limite de vidas nem de tempo. Poças de lama reduzem a velocidade do jogador enquanto os pés estiverem nelas.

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

## Organização do código

Todo o jogo está em `jogo.py`:

| Parte | O que faz |
|---|---|
| Cores e visuais | Define as cores e os uniformes |
| Funções `desenhar_...` e `fundo_...` | Desenham personagens, itens e cenários, sem arquivos de imagem |
| Constantes no começo do arquivo | Tamanho da tela e velocidades do item e do guarda |
| Classe `Fase` | Controla as etapas 1 a 3: movimento, adversários, guarda, lama e item |
| Classe `Penalti` | Controla a cobrança final |
| Função `main` | Laço principal e troca entre as telas |
