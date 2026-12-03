"""Inimigos comuns que perseguem o jogador.

Enquanto não há sprites, cada inimigo é desenhado como um quadrado colorido.
"""

import pygame

from .fisica import mover


class Inimigo:
    """Inimigo simples: vida, invulnerabilidade, empurrão e perseguição."""

    tipo = "inimigo"
    eh_boss = False
    TAMANHO = 24
    VIDA = 1
    VELOCIDADE = 100
    FORCA_RECUO = 260           # empurrão ao levar golpe (px/s)
    TEMPO_RECUO = 0.12
    TEMPO_INVULNERAVEL = 0.2
    COR = (200, 60, 60)

    def __init__(self, x, y):
        self.rect = pygame.Rect(0, 0, self.TAMANHO, self.TAMANHO)
        self.rect.center = (x, y)
        self.posicao = pygame.Vector2(self.rect.topleft)
        self.vida = self.VIDA
        self.invulneravel = 0.0
        self.recuo = pygame.Vector2()
        self.timer_recuo = 0.0
        self.drop_tratado = False

    @property
    def vivo(self):
        return self.vida > 0

    @property
    def pode_ferir(self):
        """Se encostar no jogador agora, causa dano?"""
        return self.vivo

    # --- Combate ---
    def levar_dano(self, dano, origem):
        """Devolve True se o golpe valeu. `origem` é o ponto de onde veio."""
        if not self.vivo or self.invulneravel > 0:
            return False
        self.vida -= dano
        self.invulneravel = self.TEMPO_INVULNERAVEL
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
        if not self.vivo:
            return
        if self.invulneravel > 0:
            self.invulneravel -= dt

        if self.timer_recuo > 0:
            self.timer_recuo -= dt
            passo = self.recuo * dt
            mover(self.rect, self.posicao, passo.x, passo.y, sala)
            return

        self.pensar(dt, sala, jogador)

    def pensar(self, dt, sala, jogador):
        """Persegue o jogador em linha reta."""
        para = self._para_o_jogador(jogador)
        if para.length_squared() == 0:
            return

        passo = para.normalize() * (self.VELOCIDADE * dt)
        mover(self.rect, self.posicao, passo.x, passo.y, sala)

    def _para_o_jogador(self, jogador):
        return pygame.Vector2(jogador.rect.center) - pygame.Vector2(self.rect.center)

    # --- Desenho ---
    def desenhar(self, superficie):
        if self.vivo:
            pygame.draw.rect(superficie, self.COR, self.rect)
