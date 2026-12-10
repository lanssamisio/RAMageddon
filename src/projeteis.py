"""Projéteis do chefe e da arma de tiro do jogador."""

import math
from pathlib import Path

import pygame

from .config import ALTURA, ARMA_TIRO_TAMANHO, LARGURA


class Projetil:
    """Bola de fogo animada lançada pelo Boss 1."""

    TAMANHO = 12
    COR = (255, 150, 30)

    IMAGEM_TAMANHO = 128
    TEMPO_QUADRO = 0.12
    quadros = None

    def __init__(self, centro, direcao, velocidade):
        self.posicao = pygame.Vector2(centro)
        self.velocidade = pygame.Vector2(direcao) * velocidade
        self.rect = pygame.Rect(0, 0, self.TAMANHO, self.TAMANHO)
        self.rect.center = (round(self.posicao.x), round(self.posicao.y))
        self.vivo = True

        self.quadro_atual = 0
        self.tempo_animacao = 0

    @classmethod
    def obter_quadros(cls):
        if Projetil.quadros is None:
            raiz = Path(__file__).resolve().parent.parent
            caminho = raiz / "assets" / "images" / "tiro_boss1.png"

            spritesheet = pygame.image.load(
                str(caminho)
            ).convert_alpha()

            Projetil.quadros = []

            for linha in range(2):
                for coluna in range(2):
                    area = pygame.Rect(
                        coluna * 128,
                        linha * 128,
                        128,
                        128
                    )

                    quadro = spritesheet.subsurface(area).copy()
                    Projetil.quadros.append(quadro)

        return Projetil.quadros

    def atualizar(self, dt, sala):
        self.posicao += self.velocidade * dt
        self.rect.center = (round(self.posicao.x), round(self.posicao.y))

        fora_da_tela = not (
            0 <= self.rect.centerx < LARGURA
            and 0 <= self.rect.centery < ALTURA
        )

        if fora_da_tela or any(
            self.rect.colliderect(t)
            for t in sala.tiles_solidos_perto(self.rect)
        ):
            self.vivo = False

        self.tempo_animacao += dt

        while self.tempo_animacao >= self.TEMPO_QUADRO:
            self.tempo_animacao -= self.TEMPO_QUADRO
            self.quadro_atual = (self.quadro_atual + 1) % 4

    def desenhar(self, superficie):
        quadros = self.obter_quadros()
        imagem = quadros[self.quadro_atual]
        posicao = imagem.get_rect(center=self.rect.center)
        superficie.blit(imagem, posicao)


class TiroJogador(Projetil):
    """Tiro da arma do jogador."""

    TAMANHO = ARMA_TIRO_TAMANHO
    COR = (70, 210, 255)
    imagem = None

    def __init__(self, centro, direcao, velocidade):
        super().__init__(centro, direcao, velocidade)

        if TiroJogador.imagem is None:
            raiz = Path(__file__).resolve().parent.parent
            caminho = raiz / "assets" / "images" / "tiro_arma.png"

            imagem_original = pygame.image.load(
                str(caminho)
            ).convert_alpha()

            TiroJogador.imagem = pygame.transform.scale(
                imagem_original,
                (self.TAMANHO, self.TAMANHO)
            )

    def desenhar(self, superficie):
        posicao = TiroJogador.imagem.get_rect(
            center=self.rect.center
        )

        superficie.blit(TiroJogador.imagem, posicao)


class ProjetilRoxo(Projetil):
    """Hadouken disparado pelo Boss 2."""

    TAMANHO = 14
    IMAGEM_TAMANHO = 32
    imagem = None

    @classmethod
    def obter_imagem(cls):
        if cls.imagem is None:
            raiz = Path(__file__).resolve().parent.parent
            caminho = raiz / "assets" / "images" / "hadouken.png"

            imagem_original = pygame.image.load(
                str(caminho)
            ).convert_alpha()

            cls.imagem = pygame.transform.scale(
                imagem_original,
                (cls.IMAGEM_TAMANHO, cls.IMAGEM_TAMANHO)
            )

        return cls.imagem

    def desenhar(self, superficie):
        imagem = self.obter_imagem()
        posicao = imagem.get_rect(center=self.rect.center)
        superficie.blit(imagem, posicao)


class ProjetilOrbital(Projetil):
    """Hadouken que gira ao redor do Boss 2 durante o ataque orbital."""

    TAMANHO = 12

    def __init__(self, boss, angulo, raio, velocidade):
        self.boss = boss
        self.angulo = angulo
        self.raio = raio
        self.velocidade_angular = velocidade
        self.posicao = pygame.Vector2(boss.rect.center)
        self.rect = pygame.Rect(0, 0, self.TAMANHO, self.TAMANHO)
        self.vivo = True

        self._atualizar_posicao()

    def _atualizar_posicao(self):
        centro_x, centro_y = self.boss.rect.center

        self.posicao.update(
            centro_x + math.cos(self.angulo) * self.raio,
            centro_y + math.sin(self.angulo) * self.raio,
        )

        self.rect.center = (
            round(self.posicao.x),
            round(self.posicao.y)
        )

    def atualizar(self, dt, sala):
        if not self.boss.vivo or self.boss.estado != "orbitar":
            self.vivo = False
            return

        self.angulo = (
            self.angulo + self.velocidade_angular * dt
        ) % math.tau

        self._atualizar_posicao()

    def desenhar(self, superficie):
        imagem = ProjetilRoxo.obter_imagem()
        posicao = imagem.get_rect(center=self.rect.center)
        superficie.blit(imagem, posicao)