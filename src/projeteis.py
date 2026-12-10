"""Projéteis do chefe e da arma de tiro do jogador."""

from pathlib import Path

import pygame

from .config import ALTURA, ARMA_TIRO_TAMANHO, LARGURA


class Projetil:
    """Quadrado de energia em linha reta. Some ao bater na parede ou na espada."""

    TAMANHO = 12
    COR = (255, 150, 30)

    def __init__(self, centro, direcao, velocidade):
        self.posicao = pygame.Vector2(centro)
        self.velocidade = pygame.Vector2(direcao) * velocidade
        self.rect = pygame.Rect(0, 0, self.TAMANHO, self.TAMANHO)
        self.rect.center = (round(self.posicao.x), round(self.posicao.y))
        self.vivo = True

    def atualizar(self, dt, sala):
        self.posicao += self.velocidade * dt
        self.rect.center = (round(self.posicao.x), round(self.posicao.y))

        fora_da_tela = not (0 <= self.rect.centerx < LARGURA and 0 <= self.rect.centery < ALTURA)
        if fora_da_tela or any(self.rect.colliderect(t) for t in sala.tiles_solidos_perto(self.rect)):
            self.vivo = False

    def desenhar(self, superficie):
        pygame.draw.rect(superficie, self.COR, self.rect)


class TiroJogador(Projetil):
    "tiro da arma"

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
    """Energia roxa disparada pelo Boss 2."""

    TAMANHO = 14
    COR = (185, 95, 255)
