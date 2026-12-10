"""Constantes de tela, grid, bordas, portal e transição."""

# --- Tela ---
# Tamanho fixo da janela, em pixels.
LARGURA, ALTURA = 800, 600
FPS = 60

# --- Grid ---
# Cada tile tem 25x25 pixels: 32 colunas e 24 linhas preenchem a tela.
TILE = 25
COLUNAS, LINHAS = LARGURA // TILE, ALTURA // TILE

# Arte de 16x16 ampliada para 48x48. ESCALA não depende de TILE.
ESCALA = 3

# --- Bordas ---
# Bordas sólidas: a troca de sala acontece só pelo portal.
# Espessura em tiles; aumentar aproxima a parede do centro.
ESPESSURA_BORDA_EO = 3      # leste/oeste (75 px)
ESPESSURA_BORDA_NS = 3      # norte/sul (75 px)

COR_PAREDE = (45, 45, 55)

# Portal: a spritesheet tem 12 quadros (4 colunas x 3 linhas). Depois de
# mostrar a abertura completa, os últimos quadros ficam em loop.
FRAMES_REPETICAO_PORTAL = 4

# Espada no pedestal: frame 0 parado; ao coletar, anima até o último frame.
ESPADA_COLUNAS = 4
ESPADA_LINHAS = 3
ESPADA_ESCALA = (96, 72)
ESPADA_QUADROS_POR_SEGUNDO = 10

# Chave de fenda: sprite único e estático.
CHAVE_IMAGEM = "chave1.png"
CHAVE_ESCALA = (48, 48)

# Área de coleta dos drops no chão.
COLETAVEL_TAMANHO = 30

# Golpe da espada: 12 quadros em sequência, usados durante DURACAO_ATAQUE.
GOLPE_COLUNAS = 4
GOLPE_LINHAS = 3
GOLPE_ESCALA = (64, 57)
GOLPE_ANGULO_BASE = 0

# Efeito de pixelização da transição.
# Valores maiores deixam blocos maiores; 1 = imagem normal.
BLOCOS = [1, 2, 4, 8, 16, 32, 64]
DURACAO_TRANSICAO = 0.45  # segundos para pixelar e para voltar ao normal

# --- Debug ---
# Teclas implementadas em src/debug.py:
# F1 liga/desliga; F2 colisão; F3 grade; F4 entidades; F5 info;
# F6 invoca o portal na frente do jogador.

MUSICA_INTRO = "intro.mp3"
MUSICA_PADRAO = "1_come_to.mp3"
MUSICA_BOSS = "2_boss1.mp3"
MUSICA_BOSS2 = "3_boss2.mp3"

# --- Combate: jogador ---
DT_MAXIMO = 0.05             # teto do dt (s): evita atravessar paredes em travadas
JOGADOR_VIDAS = 3
JOGADOR_INVULNERAVEL = 1.2   # s sem levar dano depois de ser atingido
JOGADOR_RECUO = 320          # px/s do empurrão ao ser atingido
JOGADOR_RECUO_TEMPO = 0.14   # s de empurrão (sem controle)
ESPADA_DANO = 10

# Arma de projéteis ganha ao derrotar o chefe (mouse).
ARMA_TIRO_VELOCIDADE = 430   # px/s
ARMA_TIRO_DANO = 2
ARMA_TIRO_TAMANHO = 24
ARMA_TIRO_COOLDOWN = 0.25    # s entre tiros

# --- Inimigos comuns ---
CHANCE_POCAO = 0.3  ##H: Chance de um inimigo comum derrubar uma poção.

##H: Configuração da spritesheet da poção comum.
POCAO_COLUNAS = 4
POCAO_LINHAS = 3
POCAO_ESCALA = (48, 43)
POCAO_QUADROS_POR_SEGUNDO = 8

##H: Configuração da spritesheet da poção cura-tudo.
CURATUDO_COLUNAS = 4
CURATUDO_LINHAS = 3
CURATUDO_ESCALA = (48, 43)
CURATUDO_QUADROS_POR_SEGUNDO = 8

# Spritesheets 4x3 dos inimigos: 12 quadros, lidos da esquerda para a direita.
ARANHA_COLUNAS = 4
ARANHA_LINHAS = 3
ARANHA_ESCALA = (48, 43)
ARANHA_QUADROS_POR_SEGUNDO = 8

DRONE_COLUNAS = 4
DRONE_LINHAS = 3
DRONE_ESCALA = (48, 32)
DRONE_QUADROS_POR_SEGUNDO = 12

# --- Boss ---
# Meta: luta de ~3 minutos para um jogador cuidadoso. Para ajustar a duração,
# mexa primeiro em BOSS_VIDA e nas durações de "exausto" (a janela de ataque).
BOSS_VIDA = 90               # divisível por 3 (3 fases de vida igual)
BOSS_TAMANHO = 56
# Cada estado tem a própria spritesheet, com quadros de 128x128 e 1 px de
# espaço entre as células. A escala mantém o tamanho visual antigo do boss.
BOSS_SPRITE_ESCALA = (104, 104)
BOSS_SPRITE_ESPACAMENTO = 1
BOSS_ANIMACOES = {
    "entrada": ("boss_entrada.png", 2, 3),
    "perseguir": ("boss_perseguir.png", 2, 3),
    "aviso": ("boss_aviso.png", 2, 2),
    "investida": ("boss_investida.png", 2, 2),
    "atirar": ("boss_atirar.png", 2, 3),
    "exausto": ("boss_exausto.png", 2, 2),
    "transicao": ("boss_transicao.png", 3, 3),
    "dano": ("boss_dano.png", 1, 2),
    "morte": ("boss_morte.png", 3, 3),
}
# Intervalo entre quadros (s). Mantém a duração dos ciclos antigos.
BOSS_QUADRO_SEGUNDOS = {
    "entrada": 0.15,
    "perseguir": 0.30,
    "aviso": 0.10,
    "investida": 0.075,
    "atirar": 0.15,
    "exausto": 0.20,
    "transicao": 0.10,
    "dano": 0.10,
    "morte": 0.075,
}
BOSS_TEMPO_INVULNERAVEL = 0.55  # s entre golpes que o boss aceita (impede spam)
BOSS_TEMPO_ENTRADA = 2.0        # s de apresentação, sem dano
BOSS_TEMPO_TRANSICAO = 3.0      # s invulnerável ao mudar de fase
BOSS_TEMPO_EXAUSTO = {1: 2.0, 2: 1.6, 3: 1.2}  # s parado e vulnerável depois da investida
BOSS_TEMPO_FADE_MORTE = 0.6   # s de fade out ao morrer
BOSS_VEL_PERSEGUIR = {1: 70, 2: 95, 3: 120}      # px/s
BOSS_VEL_INVESTIDA = {1: 380, 2: 430, 3: 480}    # px/s
BOSS_TIROS_POR_LEQUE = {2: 3, 3: 5}              # tiros por leque
BOSS_LEQUE_GRAUS = {2: 36, 3: 70}                # abertura do leque
BOSS_VEL_PROJETIL = {2: 220, 3: 260}             # px/s

# Cada fase repete uma sequência de (estado, duração em segundos).
#   perseguir: anda até o jogador | aviso: trava a direção
#   investida: corre em linha reta | atirar: leque de projéteis
#   exausto: parado, sem dano de contato (hora de bater)
BOSS_PADROES = {
    1: [("perseguir", 2.0), ("aviso", 0.7), ("investida", 0.7), ("exausto", BOSS_TEMPO_EXAUSTO[1])],
    2: [("perseguir", 1.2), ("atirar", 0.9), ("aviso", 0.55),
        ("investida", 0.7), ("exausto", BOSS_TEMPO_EXAUSTO[2])],
    3: [("atirar", 0.9), ("aviso", 0.45), ("investida", 0.65),
        ("atirar", 0.9), ("aviso", 0.45), ("investida", 0.65), ("exausto", BOSS_TEMPO_EXAUSTO[3])],
}


# --- Boss 2---
BOSS2_VIDA = 90
BOSS2_TAMANHO = 56
BOSS2_SPRITESHEET = "boss2.png"
BOSS2_SPRITE_COLUNAS = 4
BOSS2_SPRITE_LINHAS = 4
BOSS2_SPRITE_ESCALA = (96, 144)
BOSS2_QUADRO_IDLE = 0.20
BOSS2_TEMPO_INVULNERAVEL = 0.55
BOSS2_TEMPO_ENTRADA = 2.0
BOSS2_TEMPO_TRANSICAO = 3.0

BOSS2_TEMPO_SUMIR = 0.40
BOSS2_TEMPO_OCULTO = {1: 0.60, 2: 0.45, 3: 0.35}
BOSS2_TEMPO_SURGIR = 0.40
BOSS2_TEMPO_PARADO = {1: 2.2, 2: 1.7, 3: 1.2}
BOSS2_TEMPO_ATIRAR = 0.90
BOSS2_TEMPO_CORPO = 0.80
#NEW: Quantidade de memórias que o chefe final deixa na arena.
BOSS2_MEMORIAS = 8
#NEW: Grade e animação da spritesheet das memórias.
MEMORIA_COLUNAS = 4
MEMORIA_LINHAS = 3
MEMORIA_ESCALA = (80, 80)
MEMORIA_QUADROS_POR_SEGUNDO = 8
#NEW: Parâmetros do ataque orbital e limites de vida que disparam as invocações.
BOSS2_TEMPO_ORBITAR = {1: 1.6, 2: 1.8, 3: 2.0}
BOSS2_VEL_CORPO = 420
BOSS2_VEL_PROJETIL = {1: 210, 2: 240, 3: 270}
BOSS2_ORBITAIS = {1: 6, 2: 6, 3: 6}
BOSS2_RAIO_ORBITAL = 68
BOSS2_VEL_ORBITAL = {1: 1.5, 2: 1.8, 3: 2.1}
BOSS2_DIST_ALVO = 90
BOSS2_TEMPO_FADE_MORTE = 1.2
BOSS2_VIDA_INVOCAR_ARANHAS = BOSS2_VIDA * 5 // 6
BOSS2_VIDA_INVOCAR_DRONES = BOSS2_VIDA // 2

#NEW: Cada ciclo de fase inclui o ataque orbital.
BOSS2_PADROES = {
    1: [
        ("sumir", BOSS2_TEMPO_SUMIR),
        ("oculto", BOSS2_TEMPO_OCULTO[1]),
        ("surgir", BOSS2_TEMPO_SURGIR),
        ("parado", BOSS2_TEMPO_PARADO[1]),
        ("atirar", BOSS2_TEMPO_ATIRAR),
        ("orbitar", BOSS2_TEMPO_ORBITAR[1]),
        ("parado", BOSS2_TEMPO_PARADO[1] * 0.5),
    ],
    2: [
        ("sumir", BOSS2_TEMPO_SUMIR),
        ("oculto", BOSS2_TEMPO_OCULTO[2]),
        ("surgir", BOSS2_TEMPO_SURGIR),
        ("parado", BOSS2_TEMPO_PARADO[2]),
        ("atirar", BOSS2_TEMPO_ATIRAR),
        ("orbitar", BOSS2_TEMPO_ORBITAR[2]),
        ("parado", BOSS2_TEMPO_PARADO[2] * 0.5),
        ("corpo_a_corpo", BOSS2_TEMPO_CORPO),
        ("parado", BOSS2_TEMPO_PARADO[2] * 0.5),
    ],
    3: [
        ("sumir", BOSS2_TEMPO_SUMIR),
        ("oculto", BOSS2_TEMPO_OCULTO[3]),
        ("surgir", BOSS2_TEMPO_SURGIR),
        ("parado", BOSS2_TEMPO_PARADO[3]),
        ("atirar", BOSS2_TEMPO_ATIRAR),
        ("orbitar", BOSS2_TEMPO_ORBITAR[3]),
        ("parado", BOSS2_TEMPO_PARADO[3] * 0.5),
        ("corpo_a_corpo", BOSS2_TEMPO_CORPO),
        ("parado", BOSS2_TEMPO_PARADO[3] * 0.5),
        ("atirar", BOSS2_TEMPO_ATIRAR),
        ("corpo_a_corpo", BOSS2_TEMPO_CORPO),
    ],
}

# --- Princesa / jaula ---
PRINCESA_SPRITESHEET = "princesa.png"
PRINCESA_COLUNAS = 4
PRINCESA_LINHAS = 3
PRINCESA_ESCALA = (150, 133)
PRINCESA_SEGUNDOS_POR_QUADRO = 0.14