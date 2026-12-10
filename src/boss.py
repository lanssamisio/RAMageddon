"""Boss de 3 fases e os projéteis dele.

A luta dura cerca de 3 minutos porque o boss aceita um golpe por vez
(BOSS_TEMPO_INVULNERAVEL) e só fica sem causar dano de contato nas pausas dele
(estado "exausto"). Todos os números ficam em config.py."""

import math

import pygame

from .config import (
    BOSS_ANIMACOES,
    BOSS_LEQUE_GRAUS,
    BOSS_PADROES,
    BOSS_QUADRO_SEGUNDOS,
    BOSS_SPRITE_ESCALA,
    BOSS_SPRITE_ESPACAMENTO,
    BOSS_TAMANHO,
    BOSS_TEMPO_ENTRADA,
    BOSS_TEMPO_EXAUSTO,
    BOSS_TEMPO_FADE_MORTE,
    BOSS_TEMPO_INVULNERAVEL,
    BOSS_TEMPO_TRANSICAO,
    BOSS_TIROS_POR_LEQUE,
    BOSS_VEL_INVESTIDA,
    BOSS_VEL_PERSEGUIR,
    BOSS_VEL_PROJETIL,
    BOSS_VIDA,
)
from .fisica import mover
from .inimigos import Inimigo, carregar_animacao
from .projeteis import Projetil

# Estados em que o boss NÃO machuca ao encostar (e dá para bater com calma).
ESTADOS_SEGUROS = ("exausto", "transicao", "entrada")


class Boss(Inimigo):
    """Chefe de 3 fases: persegue, avisa, investe, atira e fica exausto."""

    eh_boss = True
    TAMANHO = BOSS_TAMANHO
    VIDA = BOSS_VIDA
    FORCA_RECUO = 0  # o boss não é empurrado pela espada
    TEMPO_INVULNERAVEL = BOSS_TEMPO_INVULNERAVEL
    COR = (175, 45, 75)

    def __init__(self, x, y, fase_inicial=1):
        super().__init__(x, y)
        self.fase = fase_inicial
        # Reaparecer depois de morrer: volta no começo da fase em que estava.
        self.vida = BOSS_VIDA - (fase_inicial - 1) * (BOSS_VIDA // 3)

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

        # Cada estado tem a própria spritesheet. Algumas folhas deixam a
        # última célula vazia, então descartamos quadros sem pixels.
        self.animacoes = {}
        for estado, (arquivo, colunas, linhas) in BOSS_ANIMACOES.items():
            try:
                quadros = carregar_animacao(
                    arquivo,
                    colunas,
                    linhas,
                    BOSS_SPRITE_ESCALA,
                    BOSS_SPRITE_ESPACAMENTO,
                )
            except (pygame.error, OSError):
                quadros = []
            self.animacoes[estado] = [
                quadro
                for quadro in quadros
                if quadro.get_bounding_rect().width > 0
            ]
        self.indice_quadro = {estado: 0 for estado in self.animacoes}
        self.timer_quadro = {estado: 0.0 for estado in self.animacoes}

        self.dano_ativo = False
        self.morte_ativa = False
        self.morte_concluida = False
        self.tempo_morte_total = 0.0

        # Inicia o estado inicial do boss
        self._iniciar("entrada", BOSS_TEMPO_ENTRADA if fase_inicial == 1 else 1.0)

    # --- Estado ---
    @property
    def pode_ferir(self):
        return self.vivo and self.estado not in ESTADOS_SEGUROS

    def _fase_por_vida(self):
        terco = BOSS_VIDA / 3
        if self.vida > 2 * terco:
            return 1
        if self.vida > terco:
            return 2
        return 3

    def _reiniciar_quadro(self, estado):
        self.indice_quadro[estado] = 0
        self.timer_quadro[estado] = 0.0

    def _iniciar(self, estado, duracao):
        self.estado = estado
        self.timer = duracao
        self.disparou = False
        if estado == "aviso":
            # A direção é travada aqui: dá para desviar de lado durante o aviso.
            self.direcao_investida = self.olhar.copy()
        # Sempre que um estado começa, a animação volta ao primeiro quadro.
        self._reiniciar_quadro(estado)

    def _proximo_passo(self):
        padrao = BOSS_PADROES[self.fase]
        self.indice = (self.indice + 1) % len(padrao)
        self._iniciar(*padrao[self.indice])

    # --- Combate ---
    def levar_dano(self, dano, origem):
        if self.estado in ("entrada", "transicao"):
            return False
        if not super().levar_dano(dano, origem):
            return False
        if not self.vivo:
            self.morte_ativa = True
            self.morte_concluida = False
            self._reiniciar_quadro("morte")
            self.tempo_morte_total = 0.0
            return True

        nova_fase = self._fase_por_vida()
        if nova_fase > self.fase:
            self.fase = nova_fase
            self.indice = -1
            self.coracao_pendente = True
            self.limpar_projeteis = True
            self.anuncio = f"O chefe ficou furioso! Fase {nova_fase}/3"
            self._iniciar("transicao", BOSS_TEMPO_TRANSICAO)

        elif self.animacoes.get("dano"):
            self._reiniciar_quadro("dano")
            self.dano_ativo = True

        return True       

    def ao_ferir(self, jogador):
        """O boss não recua depois de acertar."""

    def _disparar(self, sala):
        tiros_por_leque = BOSS_TIROS_POR_LEQUE[self.fase]
        abertura = math.radians(BOSS_LEQUE_GRAUS[self.fase])
        base = math.atan2(self.olhar.y, self.olhar.x)
        for i in range(tiros_por_leque):
            desvio = (
                0
                if tiros_por_leque == 1
                else (i / (tiros_por_leque - 1) - 0.5) * abertura
            )
            angulo = base + desvio
            direcao = (math.cos(angulo), math.sin(angulo))
            sala.projeteis_boss.append(
                Projetil(self.rect.center, direcao, BOSS_VEL_PROJETIL[self.fase])
            )

    # --- Animação ---
    def _animar_estado(self, dt):
        estado = self.estado
        quadros = self.animacoes.get(estado, [])
        if not quadros:
            return

        intervalo = BOSS_QUADRO_SEGUNDOS[estado]
        self.timer_quadro[estado] += dt
        while self.timer_quadro[estado] >= intervalo:
            self.timer_quadro[estado] -= intervalo
            if estado == "entrada":
                # A apresentação toca uma vez e para no último quadro.
                if self.indice_quadro[estado] < len(quadros) - 1:
                    self.indice_quadro[estado] += 1
            else:
                self.indice_quadro[estado] = (
                    self.indice_quadro[estado] + 1
                ) % len(quadros)

    def _animar_dano(self, dt):
        quadros = self.animacoes.get("dano", [])
        if not quadros:
            self.dano_ativo = False
            return

        intervalo = BOSS_QUADRO_SEGUNDOS["dano"]
        self.timer_quadro["dano"] += dt
        while self.timer_quadro["dano"] >= intervalo:
            self.timer_quadro["dano"] -= intervalo
            self.indice_quadro["dano"] += 1
            if self.indice_quadro["dano"] >= len(quadros):
                self.indice_quadro["dano"] = 0
                self.dano_ativo = False
                break

    def _quadro_atual(self):
        if self.morte_ativa:
            estado = "morte"
        elif self.dano_ativo:
            estado = "dano"
        else:
            estado = self.estado

        quadros = self.animacoes.get(estado, [])
        if not quadros:
            return None
        indice = min(self.indice_quadro[estado], len(quadros) - 1)
        return quadros[indice]

    # --- Lógica ---
    def atualizar(self, dt, sala, jogador):
        if not self.vivo and not self.morte_ativa:
            return

        if self.morte_ativa:
            quadros = self.animacoes.get("morte", [])
            if not quadros:
                self.morte_ativa = False
                self.morte_concluida = True
                return

            self.tempo_morte_total += dt
            self.timer_quadro["morte"] += dt
            intervalo = BOSS_QUADRO_SEGUNDOS["morte"]

            while self.timer_quadro["morte"] >= intervalo:
                self.timer_quadro["morte"] -= intervalo

                if self.indice_quadro["morte"] < len(quadros) - 1:
                    self.indice_quadro["morte"] += 1
                else:
                    self.morte_concluida = True
                    break

            return
        if self.invulneravel > 0:
            self.invulneravel -= dt
        if self.estado != "entrada":
            self.tempo_luta += dt

        para = self._para_o_jogador(jogador)
        if para.length_squared() > 0:
            self.olhar = para.normalize()

        self._animar_estado(dt)
        if self.dano_ativo:
            self._animar_dano(dt)

        self.timer -= dt

        if self.estado == "perseguir":
            passo = self.olhar * BOSS_VEL_PERSEGUIR[self.fase] * dt
            mover(self.rect, self.posicao, passo.x, passo.y, sala)

        elif self.estado == "investida":
            passo = self.direcao_investida * BOSS_VEL_INVESTIDA[self.fase] * dt
            bateu_x, bateu_y = mover(self.rect, self.posicao, passo.x, passo.y, sala)
            if bateu_x or bateu_y:
                # Bateu na parede: fica exausto e vulnerável como no fim da investida.
                self._iniciar("exausto", BOSS_TEMPO_EXAUSTO[self.fase])
                return

        # Carrega e só atira perto do fim do estado.
        elif self.estado == "atirar" and not self.disparou and self.timer <= 0.3:
            self._disparar(sala)
            self.disparou = True

        if self.timer <= 0:
            self._proximo_passo()

    def desenhar(self, superficie):
        if not self.vivo and not self.morte_ativa:
            return

        alpha = 255
        if self.morte_ativa:
            progresso = min(1.0, self.tempo_morte_total / BOSS_TEMPO_FADE_MORTE)
            alpha = max(0, round(255 * (1 - progresso)))
            if alpha <= 0:
                return

        quadro = self._quadro_atual()

        if quadro and self.estado in ("aviso", "investida"):
            direcao = self.direcao_investida
            if direcao.length_squared() == 0:
                direcao = self.olhar
            angulo = -math.degrees(math.atan2(direcao.y, direcao.x))
            quadro = pygame.transform.rotate(quadro, angulo)

        if quadro:
            if alpha < 255:
                quadro.set_alpha(alpha)
            posicao = quadro.get_rect(center=self.rect.center)
            superficie.blit(quadro, posicao)
            if alpha < 255:
                quadro.set_alpha(255)
        else:
            super().desenhar(superficie)
