# Da Várzea à Copa ⚽🇧🇷

Jogo feito em Python com **pygame-ce**: a jornada de um garoto do campinho de barro até a Copa do Mundo, em busca do **hexa**.

---

## Como rodar

1. Instale o [Python](https://www.python.org/downloads/) (na instalação, marque **"Add Python to PATH"**).
2. Baixe o projeto: botão verde **Code** → **Download ZIP**, e descompacte.
3. Abra o terminal dentro da pasta do jogo e instale o pygame-ce:
   ```
   pip install -r requirements.txt
   ```
4. Rode o jogo:
   ```
   python da_varzea_a_copa.py
   ```

---

## Capa

A tela inicial é uma capa animada no estádio, à noite. Os refletores acendem, o título "DA VÁRZEA À COPA" cai e pousa, e os quatro estágios do jogador aparecem um por vez, cada um num pedestal mais alto que o anterior: Base, Bairro, Profissional e Seleção. Um rastro de luz dourada passa de um estágio ao outro. O ESPAÇO funciona desde o primeiro instante.

---

## Etapas

### Etapas 1 a 3: da várzea ao clube
Atravesse o campo e pegue o item do outro lado, desviando dos adversários (e da lama!). Cada etapa tem **4 vidas**. Em todas as etapas, desde o campo de barro, o jogador conduz a bola no pé.

| Etapa | Onde | Item |
|---|---|---|
| 1 | Campo de barro | Chuteira |
| 2 | Time de bairro | Energético |
| 3 | Clube profissional | Camisa amarela |

Perdeu todas as vidas? O sonho acaba... e é hora de estudar para o ENEM.

### Etapa 4: a Copa do Mundo nos pênaltis
Convocado para a Seleção, você disputa a Copa em três fases: **quartas, semifinal e final**, cada uma num estádio diferente.

Em cada cobrança:
1. A **seta** balança sozinha: aperte **ESPAÇO** para travar a mira.
2. A **barra de força** sobe e desce: aperte **ESPAÇO** de novo para travar a força.
3. O jogador corre, chuta e o goleiro tenta defender! Ele tem chances iguais de pular para a direita, para a esquerda ou para cima.

Regras:
- Cada fase tem **3 cobranças**. As bolinhas no canto de cima à direita mostram os gols e os erros.
- **Quartas:** faça pelo menos **2 gols** para passar.
- **Semifinal e final:** faça os **3 gols**.
- **Força acima do risco branco** da barra = a bola vai por cima do gol!
- Caiu na semifinal? Você fica com o **3º lugar** se tiver feito 2 gols, ou com o **4º lugar** se tiver feito menos.
- Venceu a final? Vem a **tela de campeão**, no mesmo estilo da capa: o estádio à noite, o jogador erguendo a taça, fogos e confetes.

### Coletiva de imprensa (entre as fases)
Antes da semifinal e antes da final, você enfrenta uma **coletiva de imprensa** com 2 perguntas, numa sala de imprensa à noite com o mesmo visual da capa: o repórter pergunta, o jogador responde à mesa, e os 4 pilares ficam no alto da tela. Cada resposta mexe em 4 pilares: **Técnico, Torcida, Elenco e Mídia**.

- Se algum pilar chegar a **0 ou 100**, você é cortado da Seleção e o jogo acaba.
- Pilar **baixo (25 ou menos)** ou **alto (80 ou mais)** muda os pênaltis da fase seguinte:

| Pilar | Baixo | Alto |
|---|---|---|
| Técnico | Você começa no banco: o **reserva** bate a 1ª cobrança (e erra). Se a fase pede 3 gols, você ganha 1 cobrança extra | A barra de força enche 25% mais rápido |
| Torcida | A seta gira 30% mais rápido | A seta gira 20% mais rápido |
| Elenco | A barra de força enche 30% mais rápido | A seta gira 20% mais rápido |
| Mídia | O goleiro lê seu canto (35% das vezes) | O goleiro lê seu canto (25% das vezes) |

Na coletiva: **setas** ou **W/S** escolhem a resposta, **1, 2 ou 3** respondem direto, o **mouse** também funciona, e **ESPAÇO** confirma.

---

## Controles

| Tecla | O que faz |
|---|---|
| **Setas** ou **WASD** | Movem o jogador (etapas 1 a 3) |
| **ESPAÇO** | Começa, continua, trava a mira e a força nos pênaltis |
| **1, 2, 3** e **mouse** | Escolhem a resposta na coletiva de imprensa |
| **R** | Volta à capa (na tela do ENEM e na de campeão) |
| **M** | Liga e desliga o som |
| **ESC** | Sai do jogo |

---

## Estrutura de pastas

O jogo procura os arquivos nestes lugares, então mantenha tudo como está:

```
da_varzea_a_copa.py       jogo principal: rode este (capa, etapas 1 a 3, coletiva, tela de campeão e tela do ENEM)
visual_etapas.py          arte das etapas 1 a 3: cenários, jogadores, itens e efeitos
visual_derrota.py         arte da tela de derrota: o quarto do ENEM, o estudante e os letreiros
visual_fim.py             arte do fim de cada rodada dos pênaltis: classificado, 3º e 4º lugar, vice e eliminado
penaltis.py               etapa 4 (pênaltis)
requirements.txt          o que instalar (pygame-ce)
README.md
fontes/                   ArchivoBlack-Regular.ttf, Anton-Regular.ttf e as licenças
imagens/                  o que os pênaltis usam (as telas tela_*.png são antigas: o jogo não usa mais)
  seta.png  aviso_continuar.png
  placar_vazio.png  placar_gol.png  placar_erro.png
  estadio_quartas.png  estadio_semifinal.png  estadio_final.png
  tela_vitoria_semifinal.png  tela_vitoria_final.png  tela_campeao.png
  tela_derrota_oitavas_quartas.png  tela_derrota_final.png
  tela_derrota_semifinal_3lugar.png  tela_derrota_semifinal_4lugar.png
  estadio_inicial/        gol.png, bola.png
  sprites_chute/          chute_0_parado.png ... chute_9_lamento_c.png
  sprites_goleiro/        goleiro_0_parado.png ... goleiro_esq_5_caido.png, goleiro_cima_2_impulso.png ... goleiro_cima_4_aterrissa.png
sons/                     (opcional) apito.wav, chute.wav, gol.wav... substituem os sons gerados pelo jogo
```

A capa, as etapas 1 a 3, a coletiva, as telas de fim de rodada dos pênaltis, a tela de campeão e a tela do ENEM são desenhadas direto pelo código, sem arquivos de imagem. As fontes da pasta `fontes/` têm licença livre (SIL Open Font License, texto em `fontes/`). Os sons também são gerados pelo código; a pasta `sons/` só é usada se você quiser trocar algum.

---

## Feito com

- [Python](https://www.python.org/)
- [pygame-ce](https://pyga.me/)
