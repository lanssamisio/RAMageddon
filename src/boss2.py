"""BOSS2 de 3 fases e os projéteis dele.

A luta dura cerca de 3 minutos porque o BOSS2 aceita um golpe por vez
(BOSS2_TEMPO_INVULNERAVEL) e só fica sem causar dano de contato nas pausas dele
(estado "exausto"). Todos os números ficam em config.py.

Enquanto não há sprites, o BOSS2 é desenhado como um quadrado colorido.
"""

import math

import pygame

from .config import (
    BOSS2_LEQUE_GRAUS,
    BOSS2_PADROES,
    BOSS2_TAMANHO,
    BOSS2_TEMPO_ENTRADA,
    BOSS2_TEMPO_EXAUSTO,
    BOSS2_TEMPO_INVULNERAVEL,
    BOSS2_TEMPO_TRANSICAO,
    BOSS2_TIROS_POR_LEQUE,
    BOSS2_VEL_INVESTIDA,
    BOSS2_VEL_PERSEGUIR,
    BOSS2_VEL_PROJETIL,
    BOSS2_VIDA,
)
from .fisica import mover
from .inimigos import Inimigo
from .projeteis import Projetil

# Estados em que o BOSS2 NÃO machuca ao encostar (e dá para bater com calma).
ESTADOS_SEGUROS = ("exausto", "transicao", "entrada")


class BOSS2(Inimigo):
    """Chefe de 3 fases: persegue, avisa, investe, atira e fica exausto."""

    eh_BOSS2 = True
    TAMANHO = BOSS2_TAMANHO
    VIDA = BOSS2_VIDA
    FORCA_RECUO = 0  # o BOSS2 não é empurrado pela espada
    TEMPO_INVULNERAVEL = BOSS2_TEMPO_INVULNERAVEL
    COR = (175, 45, 75)

    def __init__(self, x, y, fase_inicial=1):
        super().__init__(x, y)
        self.fase = fase_inicial
        # Reaparecer depois de morrer: volta no começo da fase em que estava.
        self.vida = BOSS2_VIDA - (fase_inicial - 1) * (BOSS2_VIDA // 3)

        self.indice = -1
        self.olhar = pygame.Vector2(0, 1)
        self.direcao_investida = pygame.Vector2(0, 1)
        self.disparou = False
        self.tempo_luta = 0.0

        # Pedidos para a sala (ela cria o coração, limpa os tiros, mostra o aviso).
        self.coracao_pendente = False
        self.limpar_projeteis = False
        self.anuncio = None

        self.estado = ""
        self.timer = 0.0
        self._iniciar("entrada", BOSS2_TEMPO_ENTRADA if fase_inicial == 1 else 1.0)

    # --- Estado ---
    @property
    def pode_ferir(self):
        return self.vivo and self.estado not in ESTADOS_SEGUROS

    def _fase_por_vida(self):
        terco = BOSS2_VIDA / 3
        if self.vida > 2 * terco:
            return 1
        if self.vida > terco:
            return 2
        return 3

    def _iniciar(self, estado, duracao):
        self.estado = estado
        self.timer = duracao
        self.disparou = False
        if estado == "aviso":
            # A direção é travada aqui: dá para desviar de lado durante o aviso.
            self.direcao_investida = self.olhar.copy()

    def _proximo_passo(self):
        padrao = BOSS2_PADROES[self.fase]
        self.indice = (self.indice + 1) % len(padrao)
        self._iniciar(*padrao[self.indice])

    # --- Combate ---
    def levar_dano(self, dano, origem):
        if self.estado in ("entrada", "transicao"):
            return False
        if not super().levar_dano(dano, origem):
            return False

        nova_fase = self._fase_por_vida()
        if self.vivo and nova_fase > self.fase:
            self.fase = nova_fase
            self.indice = -1
            self.coracao_pendente = True
            self.limpar_projeteis = True
            self.anuncio = f"O chefe ficou furioso! Fase {nova_fase}/3"
            self._iniciar("transicao", BOSS2_TEMPO_TRANSICAO)
        return True

    def ao_ferir(self, jogador):
        """O BOSS2 não recua depois de acertar."""

    def _disparar(self, sala):
        tiros_por_leque = BOSS2_TIROS_POR_LEQUE[self.fase]
        abertura = math.radians(BOSS2_LEQUE_GRAUS[self.fase])
        base = math.atan2(self.olhar.y, self.olhar.x)
        for i in range(tiros_por_leque):
            desvio = (
                0
                if tiros_por_leque == 1
                else (i / (tiros_por_leque - 1) - 0.5) * abertura
            )
            angulo = base + desvio
            direcao = (math.cos(angulo), math.sin(angulo))
            sala.projeteis_BOSS2.append(
                Projetil(self.rect.center, direcao, BOSS2_VEL_PROJETIL[self.fase])
            )

    # --- Lógica ---
    def atualizar(self, dt, sala, jogador):
        if not self.vivo:
            return
        if self.invulneravel > 0:
            self.invulneravel -= dt
        if self.estado != "entrada":
            self.tempo_luta += dt

        para = self._para_o_jogador(jogador)
        if para.length_squared() > 0:
            self.olhar = para.normalize()

        self.timer -= dt

        if self.estado == "perseguir":
            passo = self.olhar * BOSS2_VEL_PERSEGUIR[self.fase] * dt
            mover(self.rect, self.posicao, passo.x, passo.y, sala)

        elif self.estado == "investida":
            passo = self.direcao_investida * BOSS2_VEL_INVESTIDA[self.fase] * dt
            bateu_x, bateu_y = mover(self.rect, self.posicao, passo.x, passo.y, sala)
            if bateu_x or bateu_y:
                # Bateu na parede: fica exausto e vulnerável como no fim da investida.
                self._iniciar("exausto", BOSS2_TEMPO_EXAUSTO[self.fase])
                return

        # Carrega e só atira perto do fim do estado.
        elif self.estado == "atirar" and not self.disparou and self.timer <= 0.3:
            self._disparar(sala)
            self.disparou = True

        if self.timer <= 0:
            self._proximo_passo()
