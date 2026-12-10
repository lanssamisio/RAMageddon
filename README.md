# RAMargedom

Jogo 2D de ação e exploração inspirado em Zelda, desenvolvido em Python com Pygame-ce.

Projeto desenvolvido para a disciplina **Introdução à Programação** do Centro de Informática, Universidade Federal de Pernambuco.

## Sobre o jogo

- Tela fixa de **800 x 600 pixels** a **60 FPS**.
- Movimento em quatro direções com animação baseada em tempo.
- Colisões por uma grade de tiles de 25 x 25 pixels, incluindo paredes internas invisíveis.
- Espada colecionável que libera o portal animado da sala inicial.
- Navegação entre cinco salas exclusivamente por portais, usados com a tecla `E`.
- Inventário com espada, arma de tiro, chave de fenda e poções de cura.
- HUD com ícones em slots, mensagens contextuais e fonte Press Start 2P.
- Dois chefes com múltiplas fases, padrões de ataque e animações próprias.
- O último chefe deixa oito memórias espalhadas pela arena, além dos itens habituais.
- Princesa presa em uma jaula na Sala 5, resgatada com a chave de fenda.
- Transições suaves com efeito de pixelização.
- Trilha sonora para o menu, as áreas comuns e cada chefe.
- Sistema de depuração integrado ao jogo.

## Ideação e objetivo do projeto



- **Ideia e inspiração:** jogo de ação 2D com salas fechadas, combate e progressão inspirada em Zelda.
- **Objetivo principal:** atravessar as cinco salas, derrotar os dois chefes, obter a chave de fenda e resgatar a princesa.
- **Regras e progressão:** cada portal só é ativado após o objetivo da sala ser concluído; a troca de sala acontece ao pressionar `E` perto do portal ativo.
- **Fluxo pretendido:** Sala 1 → Sala 2 → Sala 3 → Sala 4 → Sala 5 → Sala 1.
- **Personagem e elementos:** jogador, espada, arma de tiro, poções, chave de fenda, chefes, princesa e jaula.

## Controles

| Ação | Teclas |
| :--- | :--- |
| Mover para cima | `W` ou `↑` |
| Mover para baixo | `S` ou `↓` |
| Mover para esquerda | `A` ou `←` |
| Mover para direita | `D` ou `→` |
| Atacar | `Espaço` ou `J` |
| Usar poção | `H` |
| Entrar no portal | `E` perto de um portal ativo |
| Atirar com a arma | Botão esquerdo do mouse, após obter a arma |

### Depuração

| Tecla | Função |
| :---: | :--- |
| `F1` | Liga ou desliga o modo de depuração |
| `F2` | Mostra as tiles sólidas e os contatos do jogador |
| `F3` | Mostra a grade de tiles |
| `F4` | Mostra hitboxes e entidades |
| `F5` | Mostra FPS, posição, tile, direção e estado da transição |
| `F6` | Invoca o portal da sala atual na frente do jogador |

## Como executar

### Pré-requisitos

- Python 3
- `pip`

### Windows

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Linux e macOS

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

## Estrutura do projeto

```text
RAMargedom/
├── assets/
│   ├── audio/
│   │   ├── intro.mp3
│   │   ├── 1_come_to.mp3
│   │   ├── 2_boss1.mp3
│   │   └── 3_boss2.mp3
│   └── images/
│       ├── andar_baixo.png
│       ├── andar_baixo.txt
│       ├── andar_cima.png
│       ├── andar_cima.txt
│       ├── aranha.png
│       ├── boss2.png
│       ├── boss_arena.png
│       ├── boss_arena2.png
│       ├── chave.png
│       ├── coracao.png
│       ├── coracao_perdido.png
│       ├── drone.png
│       ├── espada.png
│       ├── golpe.png
│       ├── mapa inicial.png
│       ├── menu.png
│       ├── pocao_cura.png
│       ├── pocao_curatudo.png
│       ├── portal.png
│       ├── princesa.png
│       ├── sala2.png
│       ├── sala_princesa.png
│       └── sprite_boss1.png
├── src/
│   ├── __init__.py
│   ├── audio.py
│   ├── boss.py
│   ├── boss2.py
│   ├── carregador.py
│   ├── config.py
│   ├── debug.py
│   ├── fisica.py
│   ├── inimigos.py
│   ├── jogador.py
│   ├── projeteis.py
│   ├── salas.py
│   ├── sprites.py
│   └── transicao.py
├── main.py
├── requirements.txt
└── README.md
```

### Principais módulos

- **`main.py`**: inicializa o Pygame, executa o loop principal e integra movimento, itens, salas, música e interface.
- **`src/config.py`**: reúne resolução, FPS, tiles, bordas, cores, configurações de sprites, fases dos chefes e tempos de animação.
- **`src/jogador.py`**: implementa movimento, colisões, animações, ataque, inventário, uso de poções e tiro com a arma.
- **`src/salas.py`**: define as cinco salas, paredes internas, itens, drops, portais e a interação com a jaula da princesa.
- **`src/inimigos.py`**: contém a classe base dos inimigos, animações e o comportamento de aranhas e drones.
- **`src/boss.py`**: implementa o Boss 1, seus estados, fases e fade de morte.
- **`src/boss2.py`**: implementa o Boss 2, com teletransporte, projéteis roxos, ataque orbital e invocações de aranhas e drones por fase.
- **`src/projeteis.py`**: define os tiros do jogador, os projéteis do Boss 2 e os projéteis orbitais.
- **`src/fisica.py`**: centraliza o movimento com colisão separada nos eixos X e Y.
- **`src/transicao.py`**: aplica o efeito de pixelização durante a troca de salas.
- **`src/debug.py`**: fornece visualizações do estado interno e das colisões.
- **`src/audio.py`**: carrega e alterna as músicas do jogo.
- **`src/carregador.py`**: carrega e recorta os frames das sprites do jogador a partir dos arquivos `.png` e `.txt`.
- **`src/sprites.py`**: divide spritesheets em quadros individuais.

## Arquitetura do projeto

O código inteiro foi dividido nas seguintes partes com o intuito de deixá-lo mais organizado, intuitivo e inteligível:

- **Assets**: Pasta em que se encontram todas as imagens e músicas utilizadas pelo jogo. Em `assets/images` estão os sprites do personagem, dos inimigos, dos chefes, da princesa, dos itens, da jaula, os fundos das salas e as spritesheets do portal e do menu. Em `assets/audio` ficam as faixas do menu, das áreas comuns e dos chefes. Os arquivos `.txt` associados ao jogador armazenam as coordenadas dos quadros de cada animação.
- **Classes**: Os arquivos da pasta `src` são organizados em módulos orientados a objetos e definem o jogador, as salas, os itens, os inimigos, os chefes, os projéteis, o portal, a jaula e a transição entre áreas. É nessa divisão que ficam a movimentação do personagem, a animação, as colisões, os ataques e a criação dos elementos visuais.
- **Functions**: Funções auxiliares distribuídas pelos módulos de `src`. Em `src/carregador.py`, por exemplo, estão as funções responsáveis por ler coordenadas e carregar os quadros das animações; em `src/salas.py`, por gerar o mapa e criar as salas; e em `src/sprites.py`, por separar uma spritesheet em quadros individuais.
- **Config**: Arquivo em que as constantes gerais são definidas. `src/config.py` concentra o tamanho da tela, os FPS, o tamanho dos tiles, as bordas, os portais, as cores, os sprites, as fases dos chefes, os blocos da transição e a duração dos efeitos.
- **Engine**: Arquivo principal que faz o jogo entrar em funcionamento contínuo. O `main.py` cria o Pygame, inicializa a tela, produz as salas e executa o loop responsável por ler eventos, atualizar o jogador e os estados da partida e renderizar o cenário a cada frame.
- **Main**: Arquivo que contém a função `main()` e o bloco `if __name__ == "__main__":`. Esse trecho garante que o jogo seja iniciado apenas quando `main.py` for executado diretamente como programa principal.

## Organização das salas

```text
[1] → [2] → [3] → [4] → [5]
 ↑                         │
 └─────────────────────────┘
```

| Sala | Conteúdo principal | Como liberar o portal |
| :--- | :--- | :--- |
| **Sala 1** | Espada e portal inicial | Coletar a espada |
| **Sala 2** | Aranhas, drone e tutorial de combate | Derrotar todos os inimigos |
| **Sala 3** | Boss 1 | Derrotar o chefe e coletar a arma |
| **Sala 4** | Boss 2 | Derrotar o chefe e coletar a chave de fenda |
| **Sala 5** | Princesa e jaula | Usar a chave de fenda na jaula |

A **Sala 1** apresenta o mapa inicial, a espada e o portal. Ao coletar a espada, o portal é ativado e leva à **Sala 2**. A progressão segue por cinco salas; na **Sala 5**, a princesa está presa em uma jaula que só abre com a chave de fenda obtida do Boss 2. Depois do resgate, o portal da sala é ativado e retorna à **Sala 1**.

Todos os portais começam desligados e só podem ser usados com a tecla `E` quando estiverem ativos e o jogador estiver ao alcance. As bordas são sólidas: não há saídas laterais.

## Tecnologias utilizadas

- **Python**: linguagem principal.
- **Pygame Community Edition (`pygame-ce`)**: janela, eventos, desenho, animação e controle de FPS.
- **Módulos padrão de Python**: `math`, `pathlib` e `random`.

## Conceitos de Introdução à Programação

O projeto aplica diversos conceitos vistos ao longo da disciplina:

- **Condicionais**: verificam teclas pressionadas, colisões, coleta de itens e estados da transição.
- **Laços**: atualizam o jogo, percorrem mapas e processam os frames das animações.
- **Listas e tuplas**: armazenam configurações, coordenadas, quadros e dados das salas.
- **Dicionários**: associam direções às animações e identificadores às configurações das salas.
- **Funções e modularização**: separaram responsabilidades em módulos reutilizáveis.
- **Classes e objetos**: modelam o jogador, itens, portais, salas e transições.
- **Colisões**: usam `pygame.Rect` e tiles sólidas próximas ao personagem.
- **Vetores**: representam posição e direção por meio de `pygame.Vector2`.
- **Tempo independente de FPS**: usa `dt` para movimento e animações consistentes.

### Exemplos no código

```python
# src/jogador.py: direção selecionada pela pilha das teclas pressionadas
if self.pilha_teclas:
    direcao = pygame.Vector2(TECLAS_DIRECAO[self.pilha_teclas[-1]])
```

```python
# src/salas.py: geração do mapa por linha e coluna
linha_mapa += "#" if eh_borda else "."
```

```python
# src/jogador.py: movimento com tempo independente da quantidade de frames
self.posicao.x += direcao.x * self.VELOCIDADE * dt
```

```python
# src/transicao.py: troca da sala no pico do efeito pixelado
if self.estado == "saindo":
    self.estado = "entrando"
    return True
```

## Desafios, erros e aprendizados

>**Dificuldades com o GitHub:** A colaboração eficaz no GitHub é crucial para o desenvolvimento de software em equipe. No entanto, membros da equipe não estavam familiarizados com essa plataforma e tiveram dificuldade para utilizá-la adequadamente. Isso levou a dificuldades na coordenação do trabalho.

### Desafios técnicos

- **Colisões por eixo:** impedir que o personagem atravesse paredes exigiu separar o movimento horizontal do vertical e corrigir o `Rect` após cada contato.
- **Movimento consistente:** substituir incrementos fixos por movimento multiplicado por `dt` evitou que a velocidade mudasse em máquinas com FPS diferente.
- **Direções sem sprites laterais:** como os arquivos disponíveis são voltados para cima e baixo, as animações laterais reutilizam o sprite inferior com espelhamento horizontal.
- **Arquivos de animação:** coordenadas diferentes podem produzir folhas incompletas ou índices inválidos; o carregador verifica a existência dos arquivos e usa um desenho provisório quando necessário.
- **Transição entre salas:** a troca precisa ocorrer no pico da pixelização para que o jogador não enxergue a alteração diretamente.
- **Consistência do posicionamento:** o jogador entra logo abaixo do portal da sala de destino, dentro da área livre.
- **Desempenho:** procurar todas as tiles do mapa a cada movimento seria desnecessário, então `tiles_solidos_perto()` limita a busca aos retângulos próximos.

### Erros encontrados e soluções

- **Sprite não aparecia:** o caminho dos arquivos era validado e os arquivos necessários foram organizados em `assets/images/`, com o nome sem extensão usado pelo carregador.
- **Jogador atravessava cantos das paredes:** as colisões foram resolvidas separadamente nos eixos X e Y.
- **Animação acelerava ou desacelerava:** o tempo dos quadros passou a ser controlado por `dt` e não pela quantidade de iterações do loop.
- **Teclas de movimento conflitavam:** foi criada uma pilha para priorizar a última direção acionada.
- **Sala não trocava no momento correto:** a transição recebeu estados explícitos de saída e entrada.
- **Depuração alterava a lógica do jogo:** as representações visuais foram separadas da física e agrupadas em `src/debug.py`.

### Aprendizados

- Organização em módulos facilita manutenção e trabalho em equipe.
- Constantes centralizadas reduzem números mágicos espalhados pelo código.
- Testar colisões, movimentação e estados separadamente torna os erros mais fáceis de localizar.
- Assets externos devem ser tratados como recursos que podem faltar ou estar incompletos.
- Ferramentas de depuração ajudam a verificar estados que não ficam visíveis na tela comum.
- Git e GitHub auxiliam a controlar alterações e integrar partes desenvolvidas por integrantes diferentes.

## Divisão de tarefas

> Preencha esta tabela com os nomes e responsabilidades efetivas de cada integrante.

| Integrante | Responsabilidades |
| :--- | :--- |
| **[@lanssamisio](https://github.com/lanssamisio)** | Estrutura geral do projeto e integração das partes; responsável por detalhar ao final as funcionalidades implementadas. |
| **[@Maplely](https://github.com/Maplely)** | Desenvolvimento e apoio às funcionalidades do jogo; responsável por detalhar ao final os módulos implementados. Code Reviwer |
| **[@hrrymnz](https://github.com/hrrymnz)** | Desenvolvimento e apoio às funcionalidades do jogo; responsável pelo relatório. Code Reviwer|

Pode-se organizar a divisão por módulos, por exemplo:

| Área | Possível responsável | Principais entregas |
| :--- | :--- | :--- |
| Arquitetura e loop principal | [Nome do integrante] | Inicialização, integração dos módulos e gerenciamento de estados. |
| Jogador e controles | [Nome do integrante] | Movimento, animações, colisões e ataque. |
| Salas e mapa | [Nome do integrante] | Configuração das salas, paredes, portais e itens. |
| Interface e assets | [Nome do integrante] | Sprites, fundo, portal e apresentação visual. |
| Transições e depuração | [Nome do integrante] | Pixelização, troca de salas e ferramentas de F1 a F6. |
| Documentação e testes | [Nome do integrante] | README, revisão do código e testes de execução. |

## Equipe

| GitHub |
| :--- |
| [@lanssamisio](https://github.com/lanssamisio) |
| [@Maplely](https://github.com/Maplely) |
| [@hrrymnz](https://github.com/hrrymnz) |

---

Projeto acadêmico desenvolvido no CIn-UFPE.
