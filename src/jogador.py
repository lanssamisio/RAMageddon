"""O personagem: movimento em 4 direções, ataque com espada e animação de andar."""

import math
from pathlib import Path

import pygame

from .carregador import carregar_quadros
from .config import (
    ALTURA,
    ARMA_TIRO_COOLDOWN,
    ARMA_TIRO_VELOCIDADE,
    ESPADA_DANO,
    GOLPE_ANGULO_BASE,
    GOLPE_COLUNAS,
    GOLPE_ESCALA,
    GOLPE_LINHAS,
    JOGADOR_INVULNERAVEL,
    JOGADOR_RECUO,
    JOGADOR_RECUO_TEMPO,
    JOGADOR_VIDAS,
    LARGURA,
)
from .fisica import mover
from .projeteis import TiroJogador
from .sprites import fatiar_spritesheet

# --- Animações ---------------------------------------------------------------
# A chave é a direção (x, y): (0,1) baixo | (0,-1) cima | (-1,0) esquerda | (1,0) direita.
#   "imagem": nome dos arquivos em assets/images, sem extensão.
#   "parado": número do quadro exibido quando o personagem não está andando.
#   "ordem":  sequência de quadros enquanto anda (os números vêm do .txt, começando em 0).
ANIMACOES = {
    (0, 1): {"imagem": "andar_baixo", "parado": 0, "ordem": [2, 0, 4, 0]},
    (0, -1): {"imagem": "andar_cima", "parado": 0, "ordem": [2, 0, 4, 0]},
}

# Direções laterais usam o sprite de baixo espelhado:
# (espelhar horizontalmente, espelhar verticalmente).
ESPELHOS = {
    (-1, 0): (True, False),   # esquerda
    (1, 0): (True, False),    # direita
}
QUADROS_POR_SEGUNDO = 8

# Mapeia teclas para uma direção cardinal.
# O valor é (x, y), onde y negativo aponta para cima na tela.
TECLAS_DIRECAO = {
    pygame.K_UP: (0, -1), pygame.K_w: (0, -1),
    pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
    pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0),
    pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0),
}
TECLAS_ATAQUE = (pygame.K_SPACE, pygame.K_j)
#NEW: H usa uma poção guardada no inventário.
TECLA_USAR_POCAO = pygame.K_h

_cache_golpe = None


def carregar_golpe():
    """Carrega a animação do golpe uma vez e reaproveita nos próximos frames."""
    global _cache_golpe
    if _cache_golpe is None:
        raiz = Path(__file__).resolve().parent.parent
        folha = pygame.image.load(str(raiz / "assets" / "images" / "golpe.png"))
        folha = folha.convert_alpha()
        _cache_golpe = [
            pygame.transform.scale(quadro, GOLPE_ESCALA)
            for quadro in fatiar_spritesheet(folha, GOLPE_COLUNAS, GOLPE_LINHAS)
        ]
    return _cache_golpe


class Jogador:
    TAMANHO = 24
    VELOCIDADE = 250        # pixels por segundo
    DURACAO_ATAQUE = 0.25   # segundos

    def __init__(self, x, y):
        # rect é usado para colisão/desenho; posicao guarda o movimento com float.
        # O Rect só aceita inteiros, então arredondamos ao copiar para ele.
        self.rect = pygame.Rect(0, 0, self.TAMANHO, self.TAMANHO)
        self.posicao = pygame.Vector2(x, y)
        self.rect.topleft = (round(x), round(y))

        #NEW: Itens coletáveis e poções ficam registrados no inventário.
        self.inventario = {
            "espada": 0,
            "chave": 0,
            "arma": 0,
            "pocao": 0,
        }

        # Direção atual do olhar/ataque.
        self.virado = pygame.Vector2(0, 1)

        # Pilha de teclas de movimento para priorizar a última pressionada.
        self.pilha_teclas = []
        self.atacando = False
        self.timer_ataque = 0.0
        self.cooldown_tiro = 0.0

        # Combate: vidas, tempo sem poder ser ferido, empurrão e alvos já
        # atingidos no golpe atual (cada golpe acerta cada alvo uma vez).
        self.vidas = JOGADOR_VIDAS
        self.invulneravel = 0.0
        self.recuo = pygame.Vector2()
        self.timer_recuo = 0.0
        self.alvos_atingidos = []

        # Estado da animação: só anda quando alguma tecla de direção está segurada.
        self.andando = False
        self.tempo_anim = 0.0

    #NEW: Adiciona itens e quantidades ao inventário.
    def adicionar_item(self, tipo, quantidade=1):
        self.inventario[tipo] += quantidade

    #NEW: Só consome uma poção quando há vida para recuperar.
    def usar_pocao(self):
        if self.inventario["pocao"] == 0 or self.vidas >= JOGADOR_VIDAS:
            return False

        self.inventario["pocao"] -= 1
        self.curar()
        return True

    # --- Entrada ---
    def tratar_evento(self, evento):
        """Processa eventos pontuais (somente teclas pressionadas agora)."""
        if evento.type != pygame.KEYDOWN:
            return

        if evento.key in TECLAS_DIRECAO:
            # A tecla mais recente fica no fim da pilha e ganha prioridade.
            self.pilha_teclas.append(evento.key)
        elif evento.key in TECLAS_ATAQUE:
            self.atacar()
        #NEW: Permite consumir poção do inventário com H.
        elif evento.key == TECLA_USAR_POCAO:
            self.usar_pocao()

    def atualizar_teclas(self, teclas):
        """Remove da pilha teclas que já foram soltas."""
        self.pilha_teclas = [tecla for tecla in self.pilha_teclas if teclas[tecla]]

    def atacar(self):
        """Inicia o ataque se o jogador tiver espada e não estiver atacando."""
        if self.inventario["espada"] > 0 and not self.atacando:
            self.atacando = True
            self.timer_ataque = self.DURACAO_ATAQUE
            self.alvos_atingidos = []

    def atirar(self, alvo):
        """Cria um tiro na direção do cursor, se a arma estiver pronta."""
        if self.inventario["arma"] == 0 or self.cooldown_tiro > 0:
            return None
        if self.atacando or self.timer_recuo > 0:
            return None

        direcao = pygame.Vector2(alvo) - pygame.Vector2(self.rect.center)
        if direcao.length_squared() == 0:
            direcao = self.virado.copy()
        self.cooldown_tiro = ARMA_TIRO_COOLDOWN
        return TiroJogador(self.rect.center, direcao.normalize(), ARMA_TIRO_VELOCIDADE)

    # --- Lógica ---
    def atualizar(self, dt, sala):
        if self.cooldown_tiro > 0:
            self.cooldown_tiro = max(0.0, self.cooldown_tiro - dt)
        if self.invulneravel > 0:
            self.invulneravel -= dt

        # Empurrão ao ser atingido: sem controle por um instante.
        if self.timer_recuo > 0:
            self.timer_recuo -= dt
            passo = self.recuo * dt
            mover(self.rect, self.posicao, passo.x, passo.y, sala)
            self.andando = False
            self.tempo_anim = 0.0
            return

        # Ataque imobiliza o jogador e zera a animação até o timer acabar.
        if self.atacando:
            self.timer_ataque -= dt
            if self.timer_ataque <= 0:
                self.atacando = False
            self.andando = False
            self.tempo_anim = 0.0
            return

        direcao = pygame.Vector2(0, 0)
        if self.pilha_teclas:
            # Usa a última tecla pressionada para evitar movimento diagonal.
            direcao = pygame.Vector2(TECLAS_DIRECAO[self.pilha_teclas[-1]])
            self.virado = direcao.copy()

        # Animação avança por tempo, independente do FPS.
        self.andando = direcao.length() > 0
        self.tempo_anim = self.tempo_anim + dt if self.andando else 0.0

        # Move e resolve colisões no eixo X, depois no eixo Y.
        mover(
            self.rect, self.posicao,
            direcao.x * self.VELOCIDADE * dt,
            direcao.y * self.VELOCIDADE * dt,
            sala,
        )

    # --- Combate ---
    def golpear(self, alvos):
        """Aplica o golpe da espada nos alvos tocados (1 vez por alvo por golpe)."""
        if not self.atacando:
            return
        area = self.hitbox_espada()
        for alvo in alvos:
            if alvo.vivo and alvo not in self.alvos_atingidos and area.colliderect(alvo.rect):
                self.alvos_atingidos.append(alvo)
                alvo.levar_dano(ESPADA_DANO, self.rect.center)

    def levar_dano(self, origem, dano=1):
        """Perde vida e é empurrado para longe de `origem`. True se o dano valeu."""
        if self.invulneravel > 0 or self.vidas <= 0:
            return False
        self.vidas -= dano
        self.invulneravel = JOGADOR_INVULNERAVEL

        afastar = pygame.Vector2(self.rect.center) - pygame.Vector2(origem)
        if afastar.length_squared() == 0:
            afastar = pygame.Vector2(0, 1)
        self.recuo = afastar.normalize() * JOGADOR_RECUO
        self.timer_recuo = JOGADOR_RECUO_TEMPO
        self.atacando = False
        return True

    def curar(self, quantidade=1):
        self.vidas = min(JOGADOR_VIDAS, self.vidas + quantidade)

    def renascer(self, sala=None):
        """Depois de perder todas as vidas: vida cheia, na entrada, com folga."""
        self.vidas = JOGADOR_VIDAS
        self.timer_recuo = 0.0
        self.atacando = False
        self.posicionar_na_entrada(sala)
        self.invulneravel = 2.0

    def posicionar_na_entrada(self, sala=None):
        """Coloca o jogador logo abaixo do portal da sala de destino."""
        portal = sala.portal if sala else None

        if portal:
            self.posicao.x = portal.rect.centerx - self.TAMANHO // 2
            self.posicao.y = portal.rect.bottom + 8
            if sala:
                area = sala.area_jogavel
                if self.posicao.y + self.TAMANHO > area.bottom:
                    self.posicao.y = portal.rect.top - self.TAMANHO - 8
                self.posicao.x = max(
                    area.left,
                    min(area.right - self.TAMANHO, self.posicao.x),
                )
                self.posicao.y = max(
                    area.top,
                    min(area.bottom - self.TAMANHO, self.posicao.y),
                )
        else:
            self.posicao.x = LARGURA // 2 - self.TAMANHO // 2
            self.posicao.y = ALTURA // 2 - self.TAMANHO // 2

        self.rect.topleft = (round(self.posicao.x), round(self.posicao.y))
        # Folga ao entrar numa sala, para os inimigos não pegarem de surpresa.
        self.invulneravel = max(self.invulneravel, 1.0)

    def hitbox_espada(self):
        """Retângulo da área alcançada pela espada."""
        comprimento, largura = 34, 20
        area = pygame.Rect(0, 0, comprimento, largura) if self.virado.x != 0 else pygame.Rect(0, 0, largura, comprimento)
        centro = pygame.Vector2(self.rect.center) + self.virado * (self.TAMANHO / 2 + comprimento / 2)
        area.center = (round(centro.x), round(centro.y))
        return area

    # --- Animação ---
    def _chave(self):
        """Direção arredondada para usar como chave do dicionário ANIMACOES."""
        return (round(self.virado.x), round(self.virado.y))

    def _quadro_atual(self):
        """Sprite da direção atual; sem arte própria, usa o de baixo espelhado."""
        chave = self._chave()
        animacao = ANIMACOES.get(chave)

        if animacao:
            espelho = (False, False)
        else:
            # Direção sem sprite própria: usa a de baixo com o espelho certo.
            animacao = ANIMACOES[(0, 1)]
            espelho = ESPELHOS.get(chave, (False, False))

        quadros = carregar_quadros(animacao["imagem"])
        if not quadros:
            return None

        if self.andando:
            ordem = animacao["ordem"]
            indice = ordem[int(self.tempo_anim * QUADROS_POR_SEGUNDO) % len(ordem)]
        else:
            indice = animacao["parado"]

        quadro = quadros[indice]

        # Remove o fundo branco do sprite.
        quadro.set_colorkey((255, 255, 255))

        if espelho != (False, False):
            quadro = pygame.transform.flip(quadro, espelho[0], espelho[1])

        return quadro

    # --- Desenho ---
    def desenhar(self, superficie):
        # Pisca enquanto está invulnerável.
        if self.invulneravel > 0 and int(self.invulneravel * 12) % 2 == 0:
            return

        quadro = self._quadro_atual()
        if quadro:
            # O sprite é maior que a hitbox: alinhamos os pés na base dela.
            posicao = quadro.get_rect(midbottom=(self.rect.centerx, self.rect.bottom + 4))
            superficie.blit(quadro, posicao)
        else:
            # Sem sprite: quadrado vermelho com marca amarela na direção virada.
            pygame.draw.rect(superficie, (200, 50, 50), self.rect)
            marca = pygame.Vector2(self.rect.center) + self.virado * 10
            pygame.draw.rect(superficie, (255, 220, 0), (marca.x - 4, marca.y - 4, 8, 8))

        # O ataque é desenhado por cima do personagem.
        if self.atacando:
            quadros = carregar_golpe()
            progresso = 1 - max(0.0, self.timer_ataque) / self.DURACAO_ATAQUE
            indice = min(int(progresso * len(quadros)), len(quadros) - 1)
            quadro = quadros[indice]

            angulo = GOLPE_ANGULO_BASE + math.degrees(math.atan2(-self.virado.y, self.virado.x))
            quadro = pygame.transform.rotate(quadro, angulo)
            posicao = quadro.get_rect(center=self.hitbox_espada().center)
            superficie.blit(quadro, posicao)
