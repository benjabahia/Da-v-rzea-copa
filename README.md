# Da Várzea à Copa ⚽🇧🇷

<p align="center"><img src="imagens/galeria/capa.gif" alt="Capa animada do jogo" width="100%"></p>

Jogo feito em Python com **pygame-ce**: a jornada de um garoto do campinho de barro até a Copa do Mundo, em busca do **hexa**.

<p align="center">
  <img src="https://img.shields.io/badge/Python-3-009639?style=for-the-badge&logo=python&logoColor=white" alt="Python 3">
  <img src="https://img.shields.io/badge/pygame--ce-2D-FFD700?style=for-the-badge&labelColor=1E46C8" alt="pygame-ce">
  <img src="https://img.shields.io/badge/Git-GitHub-1E46C8?style=for-the-badge&logo=github&logoColor=white" alt="Git e GitHub">
  <img src="https://img.shields.io/badge/rumo_ao-HEXA-FFD700?style=for-the-badge&labelColor=009639" alt="rumo ao hexa">
</p>

<img src="imagens/galeria/banners/divisor.png" alt="" width="100%">

<img src="imagens/galeria/banners/equipe.png" alt="Equipe" width="100%">

- Benjamin Bahia
- Eduardo Aguiar
- João Godoy
- Miguel Remides
- Rafael Gomes
- Vitor Didier

<img src="imagens/galeria/banners/divisor.png" alt="" width="100%">

<img src="imagens/galeria/banners/galeria.png" alt="Galeria" width="100%">

| | |
|---|---|
| ![Capa](imagens/galeria/capa.png) Capa animada | ![Etapa 1](imagens/galeria/etapa1.png) Etapa 1: campo de barro |
| ![Etapa 2](imagens/galeria/etapa2.png) Etapa 2: time de bairro | ![Etapa 3](imagens/galeria/etapa3.png) Etapa 3: clube profissional |
| ![Pênaltis](imagens/galeria/penaltis.png) Pênaltis na Copa: GOL! | ![Classificado](imagens/galeria/classificado.png) Classificado: rumo à semifinal |
| ![Coletiva](imagens/galeria/coletiva.png) Coletiva de imprensa pré-semifinal | ![Derrota](imagens/galeria/derrota.png) Derrota: hora de estudar para o ENEM |

<img src="imagens/galeria/banners/divisor.png" alt="" width="100%">

<img src="imagens/galeria/banners/executar.png" alt="Como Executar o Projeto" width="100%">

1. Instale o [Python](https://www.python.org/downloads/) (na instalação, marque **"Add Python to PATH"**).
2. Baixe o projeto: botão verde **Code** → **Download ZIP**, e descompacte.
3. Abra o terminal dentro da pasta do jogo e instale as dependências:

```bash
pip install -r requirements.txt
```

4. Execute o arquivo principal:

```bash
python da_varzea_a_copa.py
```

<img src="imagens/galeria/banners/divisor.png" alt="" width="100%">

<img src="imagens/galeria/banners/estrutura.png" alt="Estrutura do Projeto" width="100%">

```txt
Da-v-rzea-copa/
│
├── fontes/
│   ├── Anton-Regular.ttf
│   ├── ArchivoBlack-Regular.ttf
│   └── OFL-*.txt                 (licenças das fontes)
│
├── imagens/
│   ├── estadio_inicial/          (gol.png, bola.png)
│   ├── sprites_chute/            (chute_0_parado.png ... chute_9_lamento_c.png)
│   ├── sprites_goleiro/          (goleiro_0_parado.png ... goleiro_cima_4_aterrissa.png)
│   ├── galeria/                  (capa.gif, prints e banners/ usados neste README)
│   ├── estadio_quartas.png, estadio_semifinal.png, estadio_final.png
│   ├── seta.png, barra_moldura.png, barra_cheia.png, aviso_continuar.png
│   ├── placar_vazio.png, placar_gol.png, placar_erro.png
│   └── tela_vitoria_*.png, tela_derrota_*.png, tela_campeao.png
│
├── capturas/                     (prints da tela de derrota)
├── sons/                         (opcional: substitui os sons gerados pelo código)
│
├── da_varzea_a_copa.py           (ponto de entrada: rode este)
├── visual_etapas.py
├── visual_derrota.py
├── penaltis.py
├── requirements.txt
├── .gitignore
└── README.md
```

O jogo procura os arquivos nesses lugares, então mantenha tudo como está.

<img src="imagens/galeria/banners/explicacao.png" alt="Explicação da Estrutura" width="100%">

### `da_varzea_a_copa.py`

É o **ponto de entrada** do projeto: é por ele que o jogo começa (`python da_varzea_a_copa.py`).

Contém:

* a inicialização do pygame e a criação da janela;
* as constantes do jogo, no topo do arquivo (`FPS`, `VIDAS`, velocidades, cores e volumes);
* o loop principal, em `main()`, com a leitura de eventos, a atualização e o desenho;
* as classes das telas: `TelaInicial` (capa), `Fase` (etapas 1 a 3), `EntrevistaCopa` (coletiva), `TelaCampeao`, `Som` e `Janela`.

### `visual_etapas.py`

Guarda **só a parte gráfica** das etapas 1 a 3: cenários (campo de barro, time de bairro, clube), jogadores, sombras, itens e partículas. Assim, a classe `Fase` cuida só da lógica e chama este módulo para desenhar.

### `visual_derrota.py`

Desenha a **tela de derrota**: o quarto do ENEM, o estudante e os letreiros (classe `CenaDerrota`).

### `penaltis.py`

A **etapa 4**: mira, barra de força, chute, goleiro e placar. Contém as classes `Goleiro` e `Jogador_Chute` (sprites do pygame) e `Confete`, além das funções que recebem os efeitos da coletiva.

### `fontes/`

Fontes Anton e Archivo Black, usadas nos títulos. Têm licença livre (SIL Open Font License), com o texto da licença na própria pasta.

### `imagens/`

Imagens usadas nos pênaltis: estádios, gol, bola, seta, barra de força, placar, sprites do batedor e do goleiro e telas de vitória e derrota. As outras telas (capa, etapas 1 a 3, coletiva, campeão e derrota) são **desenhadas pelo código**, sem arquivos de imagem. A subpasta `galeria/` guarda só as imagens deste README.

### `sons/`

Opcional. Os sons são **gerados pelo próprio código** (classe `Som`). Se existir um arquivo como `apito.wav`, `chute.wav` ou `gol.wav` nesta pasta, ele substitui o som gerado.

### `requirements.txt`

Lista a biblioteca necessária: `pygame-ce`.

### `.gitignore`

Impede que arquivos automáticos do Python (`__pycache__/`, `*.pyc`) sejam enviados ao repositório.

<img src="imagens/galeria/banners/divisor.png" alt="" width="100%">

<img src="imagens/galeria/banners/arquitetura.png" alt="Arquitetura do Código" width="100%">

Esta seção explica como o código funciona por dentro: como o jogo roda quadro a quadro, como passa de uma tela para outra e como os arquivos conversam entre si.

### O *loop* do jogo
A função `main()` abre a janela e roda um `while True` que, a cada quadro (60 vezes por segundo):
1. **lê os eventos** (teclado e mouse);
2. **atualiza** a lógica da tela atual;
3. **desenha** a tela atual e a mostra na janela.

Nos pênaltis, o movimento usa `dt` (o tempo real que o quadro durou), para a seta, a barra e a bola andarem na mesma velocidade em qualquer computador.

### A máquina de estados
A variável `estado` diz em que tela o jogador está, e cada passo do *loop* faz algo diferente conforme ela:

```
menu → fase (1) → trans1 → fase (2) → trans2 → fase (3) → trans3
     → penalti (quartas) → entrevista → penalti (semifinal) → entrevista → penalti (final) → campeao
Em qualquer ponto: perdeu todas as vidas, perdeu nos pênaltis ou foi cortado na coletiva → derrota (o quarto do ENEM, desenhado por visual_derrota.py)
Na derrota ou no campeão, R volta ao menu.
```

### As classes principais
- **`TelaInicial`**: anima a capa (refletores, título caindo, os 4 estágios do jogador).
- **`Fase`**: uma etapa de 1 a 3. Guarda a posição do jogador, as vidas, os adversários, as poças de lama e o item. O método `atualizar()` move tudo, testa colisões (`colliderect`) e devolve `True` quando o item é pego; `desenhar()` usa a `CenaEtapa` de `visual_etapas.py`.
- **`EntrevistaCopa`**: a coletiva. Guarda os 4 pilares (Técnico, Torcida, Elenco, Mídia, começando em 50), sorteia as perguntas, aplica o efeito de cada resposta e, no fim, `efeitos_ativos()` devolve um dicionário com o que muda nos pênaltis (seta mais rápida, reserva batendo, goleiro lendo o canto...).
- **`TelaCampeao`**: a festa final com taça, fogos e confetes.
- **`Som`**: cria os efeitos sonoros por código (ondas geradas com `array`) ou carrega arquivos da pasta `sons/`.
- **`Janela`**: desenha numa tela interna de tamanho fixo e a amplia para a janela real, mantendo a proporção.
- Em `penaltis.py`: **`Goleiro`** e **`Jogador_Chute`** (herdam de `pygame.sprite.Sprite` e trocam de imagem para animar) e **`Confete`**.

### Como os módulos conversam
- `penaltis.py` só é importado quando o jogador chega à Copa, porque carrega as imagens ao ser importado.
- O jogo principal repassa cada tecla para `penaltis.evento()`, que responde com um texto: `"coletiva"` (passou de fase), `"enem"` (perdeu) ou `"menu"` (campeão apertou R). Assim o principal decide a próxima tela.
- Depois da coletiva, o principal chama `penaltis.proxima_fase(efeitos)`, passando o dicionário de efeitos.
- Os pênaltis não tocam som diretamente: colocam o nome do som na lista `sons_pendentes`, e o principal toca e limpa a lista a cada quadro.

### Etapa 4 em detalhe
Cada cobrança passa por três etapas: `"mirando"` (a seta balança), `"força"` (a barra sobe e desce) e `"chutando"`. O ângulo e a força definem para onde a bola vai (`calculando_chute`, `movimento_bola`); o goleiro sorteia o pulo (`sortear_pulo`), e a colisão entre goleiro e bola decide se foi defesa. `gols_para_passar()` diz quantos gols cada fase exige.

<img src="imagens/galeria/banners/divisor.png" alt="" width="100%">

<img src="imagens/galeria/banners/jogo.png" alt="O Jogo" width="100%">

### Capa

A tela inicial é uma capa animada no estádio, à noite. Os refletores acendem, o título "DA VÁRZEA À COPA" cai e pousa, e os quatro estágios do jogador aparecem um por vez, cada um num pedestal mais alto que o anterior: Base, Bairro, Profissional e Seleção. Um rastro de luz dourada passa de um estágio ao outro. O ESPAÇO funciona desde o primeiro instante.

### Etapas

#### Etapas 1 a 3: da várzea ao clube
Atravesse o campo e pegue o item do outro lado, desviando dos adversários (e da lama!). Cada etapa tem **4 vidas**. Em todas as etapas, desde o campo de barro, o jogador conduz a bola no pé.

| Etapa | Onde | Item |
|---|---|---|
| 1 | Campo de barro | Chuteira |
| 2 | Time de bairro | Energético |
| 3 | Clube profissional | Camisa amarela |

Perdeu todas as vidas? O sonho acaba... e é hora de estudar para o ENEM.

#### Etapa 4: a Copa do Mundo nos pênaltis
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

#### Coletiva de imprensa (entre as fases)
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

### Controles

| Tecla | O que faz |
|---|---|
| **Setas** ou **WASD** | Movem o jogador (etapas 1 a 3) |
| **ESPAÇO** | Começa, continua, trava a mira e a força nos pênaltis |
| **1, 2, 3** e **mouse** | Escolhem a resposta na coletiva de imprensa |
| **R** | Volta à capa (na tela do ENEM e na de campeão) |
| **M** | Liga e desliga o som |
| **ESC** | Sai do jogo |

<img src="imagens/galeria/banners/divisor.png" alt="" width="100%">

<img src="imagens/galeria/banners/ferramentas.png" alt="Ferramentas e bibliotecas" width="100%">

| Ferramenta | Por que usamos |
|---|---|
| **Python 3** | Linguagem usada na disciplina; simples de ler e com muitas bibliotecas para jogos. |
| **pygame-ce** | Biblioteca de jogos 2D: janela, desenho, eventos de teclado/mouse, sprites, colisão e som. Escolhemos a versão *community edition* por ser mantida ativamente e compatível com o pygame original. |
| `random`, `math`, `os`, `array` (biblioteca padrão) | Sorteios (posição dos adversários, pulo do goleiro), trajetórias e animações, caminhos de arquivos, geração dos sons por código. |
| **Git e GitHub** | Controle de versão e trabalho em equipe com branches e pull requests. |
| Fontes Anton e Archivo Black (SIL OFL) | Fontes gratuitas com licença livre para os títulos. |

<img src="imagens/galeria/banners/divisor.png" alt="" width="100%">

<img src="imagens/galeria/banners/divisao.png" alt="Divisão do trabalho" width="100%">

| Integrante | Contribuição |
|---|---|
| Benjamin Bahia | Etapas 1 a 3 e seu visual (`visual_etapas.py`), capa, tela de campeão, efeitos sonoros e integração dos pênaltis ao jogo principal. |
| Eduardo Aguiar | Itens coletáveis das etapas 1 a 3 (chuteira, energético e camisa), principalmente o energético. |
| João Godoy | Coletiva de imprensa e pilares; redimensionamento das telas. |
| Miguel Remides | Etapa 4 (pênaltis). |
| Rafael Gomes | Etapa 4 (pênaltis); revisão e formatação do README. |
| Vitor Didier | Etapa 4 (pênaltis): `penaltis.py`, sprites do batedor e do goleiro, estádios, barra, placar; organização das pastas; README. |

<img src="imagens/galeria/banners/divisor.png" alt="" width="100%">

<img src="imagens/galeria/banners/conceitos.png" alt="Conceitos da disciplina usados no projeto" width="100%">

| Conceito | Onde foi usado |
|---|---|
| Variáveis e constantes | Configurações no topo de `da_varzea_a_copa.py` (`FPS`, `VIDAS`, cores, volumes). |
| Condicionais (`if/elif/else`) | Máquina de estados em `main()`; regras de passar de fase em `penaltis.py` (`gols_para_passar`). |
| Laços (`while`, `for`) | *Game loop* `while True` em `main()`; `for evento in pygame.event.get()`; laços de desenho de cenário. |
| Funções | Funções de desenho (`desenhar_bola`, `desenhar_coracao`) e de lógica (`sortear_pulo`, `movimento_bola`). |
| Listas, tuplas e dicionários | Lista de poças de lama (`self.lama`), dicionários `VEL_ITEM`, `NOMES_ETAPAS`; cores como tuplas RGB. |
| Programação orientada a objetos | Classes `Fase`, `TelaInicial`, `EntrevistaCopa`, `TelaCampeao`, `Som`, `Janela`, `Confete`. |
| Herança | `Goleiro` e `Jogador_Chute` herdam de `pygame.sprite.Sprite` (`penaltis.py`). |
| Módulos | Código dividido em 3 arquivos (`import visual_etapas`, `import penaltis`). |
| Tratamento de exceções | `try/except` ao carregar fontes e sons (`da_varzea_a_copa.py`, `visual_etapas.py`). |
| Eventos e colisão | Teclado/mouse via `pygame.event`; `colliderect` para adversários, lama, item e bola/goleiro. |
| Números aleatórios | `random` para posições, velocidades e o pulo do goleiro. |


<img src="imagens/galeria/banners/divisor.png" alt="" width="100%">

<img src="imagens/galeria/banners/desafios.png" alt="Desafios, erros e lições aprendidas" width="100%">

**Qual foi o maior erro cometido durante o projeto? Como vocês lidaram com ele?**
Começamos com tudo num arquivo só (`jogo.py`), o que gerou conflitos no Git quando várias pessoas editavam ao mesmo tempo. Resolvemos dividindo o jogo em módulos e passando a usar branches e pull requests.

**Qual foi o maior desafio enfrentado durante o projeto? Como vocês lidaram com ele?**
Juntar os pênaltis, feitos separadamente, ao jogo principal, e fazer a coletiva de imprensa alterar a dificuldade dos pênaltis. Criamos funções de ligação em `penaltis.py` (`proxima_fase`, `preparar_cobranca_coletiva`) para trocar informações entre os módulos.

**Quais as lições aprendidas durante o projeto?**
Aprendemos a combinar desde o início a organização do código, a fazer commits pequenos, a testar cada parte antes de integrar e a separar a lógica do desenho.
