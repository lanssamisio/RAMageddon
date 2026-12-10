"""Boss 2: chefe que se teletransporta, atira e ataca de perto.

Os frames ficam em boss2.png (4x4):
    linha 1: idle
    linha 2: teletransporte
    linha 3: ataque à distância
    linha 4: ataque corpo a corpo
"""

import math
from pathlib import Path

import pygame

from .config import (
    BOSS2_DIST_ALVO,
    BOSS2_ORBITAIS,
    BOSS2_PADROES,
    BOSS2_QUADRO_IDLE,
    BOSS2_RAIO_ORBITAL,
    BOSS2_SPRITE_COLUNAS,
    BOSS2_SPRITE_ESCALA,
    BOSS2_SPRITE_LINHAS,
    BOSS2_SPRITESHEET,
    BOSS2_TAMANHO,
    BOSS2_TEMPO_ENTRADA,
    BOSS2_TEMPO_FADE_MORTE,
    BOSS2_TEMPO_INVULNERAVEL,
    BOSS2_TEMPO_TRANSICAO,
    BOSS2_VEL_CORPO,
    BOSS2_VEL_ORBITAL,
    BOSS2_VEL_PROJETIL,
    BOSS2_VIDA_INVOCAR_ARANHAS,
    BOSS2_VIDA_INVOCAR_DRONES,
    BOSS2_VIDA,
)
from .fisica import mover
from .inimigos import Inimigo
from .projeteis import ProjetilOrbital, ProjetilRoxo
from .sprites import fatiar_spritesheet

ESTADOS_SEGUROS = (
    "entrada",
    "sumir",
    "oculto",
    "surgir",
    "transicao",
    "corpo_a_corpo",
)
ESTADOS_INTANGIVEIS = ("entrada", "sumir", "oculto", "transicao")
FORA_DA_TELA = (-1000, -1000)
DURACAO_FLASH_DANO = 0.12

_cache_frames = None


def _carregar_frames():
    """Carrega a spritesheet uma vez e devolve os 16 frames escalados."""
    global _cache_frames
    if _cache_frames is not None:
        return _cache_frames

    raiz = Path(__file__).resolve().parent.parent
    caminho = raiz / "assets" / "images" / BOSS2_SPRITESHEET
    try:
        folha = pygame.image.load(str(caminho))
        if pygame.display.get_surface() is not None:
            folha = folha.convert_alpha()
        frames = fatiar_spritesheet(
            folha, BOSS2_SPRITE_COLUNAS, BOSS2_SPRITE_LINHAS
        )
        _cache_frames = [
            pygame.transform.smoothscale(quadro, BOSS2_SPRITE_ESCALA)
            for quadro in frames
        ]
    except (pygame.error, OSError):
        _cache_frames = []
    return _cache_frames


class Boss2(Inimigo):
    """Chefe de 3 fases que se teletransporta pela arena."""

    eh_boss = True
    TAMANHO = BOSS2_TAMANHO
    VIDA = BOSS2_VIDA
    FORCA_RECUO = 0
    TEMPO_INVULNERAVEL = BOSS2_TEMPO_INVULNERAVEL
    COR = (120, 70, 210)

    def __init__(self, x, y, fase_inicial=1):
        super().__init__(x, y)
        self.fase = fase_inicial
        self.vida = BOSS2_VIDA - (fase_inicial - 1) * (BOSS2_VIDA // 3)

        self.indice = -1
        self.olhar = pygame.Vector2(0, 1)
        self.tempo_luta = 0.0

        self.coracao_pendente = False
        self.limpar_projeteis = False
        self.anuncio = None
        #NEW: Guarda pedidos de invocação e impede que cada limite dispare mais de uma vez.
        self.invocacoes_pendentes = []
        self.invocacoes_disparadas = set()
        if fase_inicial >= 2:
            self.invocacoes_disparadas.add("aranhas_fase1")
        if fase_inicial >= 3:
            self.invocacoes_disparadas.add("drones_fase2")
            self._solicitar_invocacao(
                "invocacao_fase3",
                ["drone"] * 3 + ["aranha"] * 3,
                "Fase 3: o chefe invocou 3 drones e 3 aranhas!",
            )

        frames = _carregar_frames()
        self.frames = frames
        self.quadros_idle = frames[0:4]
        self.quadros_teleporte = frames[4:8]
        self.quadros_atirar = frames[8:12]
        self.quadros_corpo = frames[12:16]

        self.indice_anim = 0
        self.tempo_anim = 0.0

        self.destino = None
        self.origem = pygame.Vector2(self.rect.center)
        self.direcao_corpo = pygame.Vector2(0, 1)
        self.disparou = False

        self.dano_ativo = False
        self.timer_dano = 0.0

        self.morte_ativa = False
        self.morte_concluida = False
        self.timer_morte = 0.0

        self.estado = ""
        self.timer = 0.0
        self.duracao = 0.0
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
        self.duracao = duracao
        self.indice_anim = 0
        self.tempo_anim = 0.0
        if estado == "atirar":
            self.disparou = False

    def _proximo_passo(self):
        padrao = BOSS2_PADROES[self.fase]
        self.indice = (self.indice + 1) % len(padrao)
        self._iniciar(*padrao[self.indice])

    def _solicitar_invocacao(self, chave, tipos, anuncio):
        #NEW: A sala consome a fila depois de terminar de percorrer os inimigos.
        if chave in self.invocacoes_disparadas:
            return
        self.invocacoes_disparadas.add(chave)
        self.invocacoes_pendentes.extend(tipos)
        self.anuncio = anuncio

    # --- Teletransporte ---
    def _ao_entrar(self, sala, jogador):
        """Efeitos de quem acabou de entrar no estado atual."""
        if self.estado == "oculto":
            self.origem = pygame.Vector2(self.rect.center)
            self._atualizar_destino(sala, jogador)
            self._colocar(FORA_DA_TELA)
        elif self.estado == "surgir" and self.destino is not None:
            self._colocar(self.destino)
        elif self.estado == "orbitar":
            #NEW: Distribui projéteis igualmente ao redor do chefe conforme a fase.
            quantidade = BOSS2_ORBITAIS[self.fase]
            for indice in range(quantidade):
                angulo = 2 * math.pi * indice / quantidade
                sala.projeteis_boss.append(
                    ProjetilOrbital(
                        self,
                        angulo,
                        BOSS2_RAIO_ORBITAL,
                        BOSS2_VEL_ORBITAL[self.fase],
                    )
                )
        elif self.estado == "corpo_a_corpo":
            para = self._para_o_jogador(jogador)
            if para.length_squared() > 0:
                self.direcao_corpo = para.normalize()
            else:
                self.direcao_corpo = self.olhar.copy()

    def _colocar(self, centro):
        self.rect.center = (round(centro[0]), round(centro[1]))
        self.posicao.update(self.rect.topleft)

    def _atualizar_destino(self, sala, jogador):
        """Mantém o destino perto do jogador, preso à área livre."""
        alvo = pygame.Vector2(jogador.rect.center)
        base = alvo - self.origem
        if base.length_squared() == 0:
            base = pygame.Vector2(0, -1)
        base = base.normalize()

        area = sala.area_jogavel.inflate(-self.TAMANHO, -self.TAMANHO)
        for angulo in (0, 45, -45, 90, -90, 135, -135, 180):
            ponto = alvo - base.rotate(angulo) * BOSS2_DIST_ALVO
            ponto.x = max(area.left, min(area.right, ponto.x))
            ponto.y = max(area.top, min(area.bottom, ponto.y))

            caixa = pygame.Rect(0, 0, self.TAMANHO, self.TAMANHO)
            caixa.center = (round(ponto.x), round(ponto.y))
            if not any(caixa.colliderect(t) for t in sala.tiles_solidos_perto(caixa)):
                self.destino = ponto
                return

        self.destino = alvo

    # --- Combate ---
    def levar_dano(self, dano, origem):
        if self.morte_ativa or self.estado in ESTADOS_INTANGIVEIS:
            return False
        vida_anterior = self.vida
        if not super().levar_dano(dano, origem):
            return False

        if not self.vivo:
            self.morte_ativa = True
            self.morte_concluida = False
            self.timer_morte = 0.0
            self.dano_ativo = False
            return True

        #NEW: Invoca inimigos ao cruzar os limites de vida definidos para cada fase.
        if vida_anterior > BOSS2_VIDA_INVOCAR_ARANHAS >= self.vida:
            self._solicitar_invocacao(
                "aranhas_fase1",
                ["aranha"] * 2,
                "O chefe invocou aranhas!",
            )
        if vida_anterior > BOSS2_VIDA_INVOCAR_DRONES >= self.vida:
            self._solicitar_invocacao(
                "drones_fase2",
                ["drone"] * 2,
                "O chefe invocou drones!",
            )

        nova_fase = self._fase_por_vida()
        if nova_fase > self.fase:
            self.fase = nova_fase
            self.indice = -1
            self.coracao_pendente = True
            self.limpar_projeteis = True
            if nova_fase == 3:
                self._solicitar_invocacao(
                    "invocacao_fase3",
                    ["drone"] * 3 + ["aranha"] * 3,
                    "Fase 3: o chefe invocou 3 drones e 3 aranhas!",
                )
            else:
                self.anuncio = f"O chefe ficou furioso! Fase {nova_fase}/3"
            self._iniciar("transicao", BOSS2_TEMPO_TRANSICAO)
        else:
            self.dano_ativo = True
            self.timer_dano = 0.0
        return True

    def ao_ferir(self, jogador):
        """O boss não recua depois de acertar."""

    def hitbox_ataque(self):
        """Área do golpe corpo a corpo enquanto o arco está ativo."""
        if not self.vivo or self.estado != "corpo_a_corpo":
            return None
        if self.indice_anim not in (1, 2):
            return None

        centro = pygame.Vector2(self.rect.center) + self.direcao_corpo * (
            self.TAMANHO * 0.9
        )
        caixa = pygame.Rect(0, 0, round(self.TAMANHO * 2), round(self.TAMANHO * 1.2))
        caixa.center = (round(centro.x), round(centro.y))
        return caixa

    # --- Lógica ---
    def atualizar(self, dt, sala, jogador):
        if not self.vivo and not self.morte_ativa:
            return
        if self.morte_ativa:
            self._animar_morte(dt)
            return

        if self.invulneravel > 0:
            self.invulneravel -= dt
        if self.estado != "entrada":
            self.tempo_luta += dt

        para = self._para_o_jogador(jogador)
        if para.length_squared() > 0:
            self.olhar = para.normalize()

        self._animar(dt)
        self._animar_dano(dt)

        if self.estado == "oculto":
            self._atualizar_destino(sala, jogador)
        elif self.estado == "atirar":
            if not self.disparou and self.indice_anim >= 2:
                self._disparar(sala)
                self.disparou = True
        elif self.estado == "corpo_a_corpo":
            self._avancar_corpo_a_corpo(dt, sala)

        self.timer -= dt
        if self.timer <= 0:
            self._proximo_passo()
            self._ao_entrar(sala, jogador)

    def _animacao_do_estado(self):
        if self.estado in ("entrada", "parado", "transicao", "dano"):
            return self.quadros_idle, "loop"
        if self.estado == "sumir":
            return self.quadros_teleporte[:2], "duracao"
        if self.estado == "surgir":
            return self.quadros_teleporte[3:4], "duracao"
        if self.estado == "atirar":
            return self.quadros_atirar, "duracao"
        if self.estado == "corpo_a_corpo":
            return self.quadros_corpo, "duracao"
        return self.quadros_idle, "loop"

    def _animar(self, dt):
        if self.estado == "oculto":
            return

        quadros, modo = self._animacao_do_estado()
        if not quadros:
            return

        if modo == "duracao":
            progresso = 1 - max(0.0, self.timer) / max(self.duracao, 0.001)
            self.indice_anim = min(
                len(quadros) - 1, int(progresso * len(quadros))
            )
            return

        self.tempo_anim += dt
        while self.tempo_anim >= BOSS2_QUADRO_IDLE:
            self.tempo_anim -= BOSS2_QUADRO_IDLE
            self.indice_anim = (self.indice_anim + 1) % len(quadros)

    def _animar_dano(self, dt):
        if not self.dano_ativo:
            return
        self.timer_dano += dt
        if self.timer_dano >= DURACAO_FLASH_DANO:
            self.dano_ativo = False

    def _animar_morte(self, dt):
        if self.morte_concluida:
            return
        self.timer_morte += dt
        if self.timer_morte >= BOSS2_TEMPO_FADE_MORTE:
            self.morte_concluida = True

    def _disparar(self, sala):
        direcao = self.olhar
        if direcao.length_squared() == 0:
            direcao = pygame.Vector2(0, 1)
        sala.projeteis_boss.append(
            ProjetilRoxo(
                self.rect.center,
                direcao,
                BOSS2_VEL_PROJETIL[self.fase],
            )
        )

    def _avancar_corpo_a_corpo(self, dt, sala):
        if self.indice_anim not in (1, 2):
            return
        passo = self.direcao_corpo * BOSS2_VEL_CORPO * dt
        mover(self.rect, self.posicao, passo.x, passo.y, sala)

    # --- Desenho ---
    def _desenhar_quadro(self, superficie, quadro, centro, alpha=255):
        if alpha < 255:
            quadro.set_alpha(alpha)
        superficie.blit(quadro, quadro.get_rect(center=centro))
        if alpha < 255:
            quadro.set_alpha(255)

    def _desenhar_marcador(self, superficie):
        if self.destino is None or len(self.quadros_teleporte) < 3:
            return
        quadro = self.quadros_teleporte[2]
        piscando = (pygame.time.get_ticks() // 120) % 2 == 0
        alpha = 255 if piscando else 80
        self._desenhar_quadro(
            superficie,
            quadro,
            (round(self.destino.x), round(self.destino.y)),
            alpha,
        )

    def _desenhar_provisorio(self, superficie, alpha=255):
        provisorio = pygame.Surface((self.TAMANHO, self.TAMANHO), pygame.SRCALPHA)
        provisorio.fill((*self.COR, alpha))
        pygame.draw.rect(
            provisorio, (255, 255, 255, alpha), provisorio.get_rect(), 3
        )
        superficie.blit(provisorio, self.rect)

    def desenhar(self, superficie):
        if not self.vivo and not self.morte_ativa:
            return

        if self.morte_ativa:
            progresso = min(1.0, self.timer_morte / BOSS2_TEMPO_FADE_MORTE)
            alpha = max(0, round(255 * (1 - progresso)))
            quadros = self.quadros_idle or self.quadros_teleporte
            if alpha > 0:
                if quadros:
                    self._desenhar_quadro(
                        superficie, quadros[0], self.rect.center, alpha
                    )
                else:
                    self._desenhar_provisorio(superficie, alpha)
            return

        if self.estado == "oculto":
            self._desenhar_marcador(superficie)
            return

        quadros, _ = self._animacao_do_estado()
        if not quadros:
            self._desenhar_provisorio(superficie)
            return

        quadro = quadros[min(self.indice_anim, len(quadros) - 1)]
        alpha = 255
        if self.estado == "sumir" and self.indice_anim == 1:
            alpha = 255 if (pygame.time.get_ticks() // 45) % 2 == 0 else 40

        self._desenhar_quadro(superficie, quadro, self.rect.center, alpha)
