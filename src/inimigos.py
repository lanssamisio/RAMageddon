"""Inimigos comuns que perseguem o jogador.

A aranha anda pelo chão; o drone voa e atravessa paredes internas.
Os dois usam spritesheets 4x3, com 12 quadros de animação.
"""

from pathlib import Path

import pygame

from .config import (
    ARANHA_COLUNAS,
    ARANHA_ESCALA,
    ARANHA_LINHAS,
    ARANHA_QUADROS_POR_SEGUNDO,
    DRONE_COLUNAS,
    DRONE_ESCALA,
    DRONE_LINHAS,
    DRONE_QUADROS_POR_SEGUNDO,
)
from .fisica import mover
from .sprites import fatiar_spritesheet

_cache_frames = {}


def carregar_animacao(nome, colunas, linhas, escala, espacamento=0):
    """Carrega e escala os quadros de uma spritesheet uma única vez."""
    chave = (nome, colunas, linhas, escala, espacamento)
    if chave in _cache_frames:
        return _cache_frames[chave]

    raiz = Path(__file__).resolve().parent.parent
    folha = pygame.image.load(str(raiz / "assets" / "images" / nome))
    if pygame.display.get_surface() is not None:
        folha = folha.convert_alpha()

    _cache_frames[chave] = [
        pygame.transform.smoothscale(quadro, escala)
        for quadro in fatiar_spritesheet(folha, colunas, linhas, espacamento)
    ]
    return _cache_frames[chave]


class Inimigo:
    """Inimigo simples: vida, invulnerabilidade, empurrão e perseguição."""

    eh_boss = False
    TAMANHO = 24
    VIDA = 15
    VELOCIDADE = 100
    FORCA_RECUO = 260           # empurrão ao levar golpe (px/s)
    TEMPO_RECUO = 0.12
    TEMPO_INVULNERAVEL = 0.2
    COR = (200, 60, 60)

    # Sprites: a classe filha preenche estes valores. Sem spritesheet,
    # o inimigo continua sendo desenhado como um retângulo colorido.
    SPRITESHEET = None
    COLUNAS = 0
    LINHAS = 0
    ESCALA = (0, 0)
    QUADROS_POR_SEGUNDO = 0
    QUADROS_ANDANDO = 4
    ATRAVESSA_PAREDES = False

    def __init__(self, x, y):
        self.rect = pygame.Rect(0, 0, self.TAMANHO, self.TAMANHO)
        self.rect.center = (x, y)
        self.posicao = pygame.Vector2(self.rect.topleft)
        self.vida = self.VIDA
        self.invulneravel = 0.0
        self.recuo = pygame.Vector2()
        self.timer_recuo = 0.0
        self.drop_tratado = False

        self.frames = []
        self.indice_frame = 0
        self.timer_animacao = 0.0
        self.estado_animacao = "andar"
        if self.SPRITESHEET:
            self.frames = carregar_animacao(
                self.SPRITESHEET, self.COLUNAS, self.LINHAS, self.ESCALA
            )

    @property
    def vivo(self):
        return self.vida > 0

    @property
    def pode_ferir(self):
        """Se encostar no jogador agora, causa dano?"""
        return self.vivo

    def hitbox_ataque(self):
        """Área extra de um golpe ativo, ou None para inimigos sem golpe."""
        return

    # --- Combate ---
    def levar_dano(self, dano, origem):
        """Devolve True se o golpe valeu. `origem` é o ponto de onde veio."""
        if not self.vivo or self.invulneravel > 0:
            return False
        self.vida -= dano
        self.invulneravel = self.TEMPO_INVULNERAVEL
        self._iniciar_dano()
        if self.FORCA_RECUO > 0:
            self._empurrar(origem, self.FORCA_RECUO, self.TEMPO_RECUO)
        return True

    def ao_ferir(self, jogador):
        """Depois de machucar o jogador, recua um pouco (evita grudar nele)."""
        self._empurrar(jogador.rect.center, 220, 0.25)

    def _empurrar(self, origem, forca, tempo):
        afastar = pygame.Vector2(self.rect.center) - pygame.Vector2(origem)
        if afastar.length_squared() == 0:
            afastar = pygame.Vector2(0, -1)
        self.recuo = afastar.normalize() * forca
        self.timer_recuo = tempo

    # --- Lógica ---
    def atualizar(self, dt, sala, jogador):
        self._animar(dt)
        if not self.vivo:
            return

        if self.invulneravel > 0:
            self.invulneravel -= dt

        if self.timer_recuo > 0:
            self.timer_recuo -= dt
            self._mover(self.recuo * dt, sala)
            return

        self.pensar(dt, sala, jogador)

    def _iniciar_dano(self):
        if not self.frames:
            return
        self.estado_animacao = "dano"
        self.indice_frame = min(self.QUADROS_ANDANDO, len(self.frames) - 1)
        self.timer_animacao = 0.0

    def _animar(self, dt):
        if not self.frames or self.estado_animacao == "final":
            return

        self.timer_animacao += dt
        duracao_frame = 1.0 / self.QUADROS_POR_SEGUNDO

        if self.estado_animacao == "dano":
            while self.timer_animacao >= duracao_frame:
                self.timer_animacao -= duracao_frame
                if self.indice_frame >= len(self.frames) - 1:
                    if self.vivo:
                        self.estado_animacao = "andar"
                        self.indice_frame = 0
                    else:
                        self.estado_animacao = "final"
                    self.timer_animacao = 0.0
                    break
                self.indice_frame += 1
            return

        while self.timer_animacao >= duracao_frame:
            self.timer_animacao -= duracao_frame
            self.indice_frame = (self.indice_frame + 1) % self.QUADROS_ANDANDO

    def _mover(self, passo, sala):
        """Move com colisão ou livremente, no caso dos inimigos voadores."""
        if not self.ATRAVESSA_PAREDES:
            mover(self.rect, self.posicao, passo.x, passo.y, sala)
            return

        self.posicao += passo
        self.rect.topleft = (round(self.posicao.x), round(self.posicao.y))
        # O drone atravessa paredes internas, mas não pode sair da sala.
        self.rect.clamp_ip(sala.area_jogavel)
        self.posicao.update(self.rect.topleft)

    def pensar(self, dt, sala, jogador):
        """Persegue o jogador em linha reta."""
        para = self._para_o_jogador(jogador)
        if para.length_squared() == 0:
            return

        passo = para.normalize() * (self.VELOCIDADE * dt)
        self._mover(passo, sala)

    def _para_o_jogador(self, jogador):
        return pygame.Vector2(jogador.rect.center) - pygame.Vector2(self.rect.center)

    # --- Desenho ---
    def desenhar(self, superficie):
        if not self.vivo and self.estado_animacao not in ("dano", "final"):
            return

        if self.frames:
            quadro = self.frames[self.indice_frame]
            posicao = quadro.get_rect(center=self.rect.center)
            superficie.blit(quadro, posicao)
        else:
            pygame.draw.rect(superficie, self.COR, self.rect)


class Aranha(Inimigo):
    """Inimiga terrestre: persegue e colide com as paredes."""

    SPRITESHEET = "aranha.png"
    COLUNAS = ARANHA_COLUNAS
    LINHAS = ARANHA_LINHAS
    ESCALA = ARANHA_ESCALA
    QUADROS_POR_SEGUNDO = ARANHA_QUADROS_POR_SEGUNDO
    VELOCIDADE = 90
    COR = (120, 80, 60)


class Drone(Inimigo):
    """Inimigo voador: mais rápido e atravessa paredes internas."""

    SPRITESHEET = "drone.png"
    COLUNAS = DRONE_COLUNAS
    LINHAS = DRONE_LINHAS
    ESCALA = DRONE_ESCALA
    QUADROS_POR_SEGUNDO = DRONE_QUADROS_POR_SEGUNDO
    VELOCIDADE = 140
    ATRAVESSA_PAREDES = True
    COR = (80, 170, 220)
