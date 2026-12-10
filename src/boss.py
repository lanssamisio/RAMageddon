"""Boss de 3 fases e os projéteis dele.

A luta dura cerca de 3 minutos porque o boss aceita um golpe por vez
(BOSS_TEMPO_INVULNERAVEL) e só fica sem causar dano de contato nas pausas dele
(estado "exausto"). Todos os números ficam em config.py."""

import math

import pygame

from .config import (
    BOSS_LEQUE_GRAUS,
    BOSS_PADROES,
    BOSS_SPRITE_COLUNAS,
    BOSS_SPRITE_ESCALA,
    BOSS_SPRITE_LINHAS,
    BOSS_SPRITESHEET,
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
from .inimigos import Inimigo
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

    SPRITESHEET = BOSS_SPRITESHEET
    COLUNAS = BOSS_SPRITE_COLUNAS
    LINHAS = BOSS_SPRITE_LINHAS
    ESCALA = BOSS_SPRITE_ESCALA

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
        
        # Sprites do boss: frames 0-3 perseguem, 4-5 avisam,
        # 6-7 investem e 8-11 ficam atordoados.
        self.quadros_entrada = self.frames[0:4]
        self.indice_entrada = 0
        self.timer_entrada = 0.0
        self.intervalo_entrada = 0.20

        self.quadros_perseguir = self.frames[0:4]
        self.indice_perseguir = 0
        self.timer_perseguir = 0.0
        self.intervalo_perseguir = 0.40

        self.quadros_aviso = self.frames[4:6]
        self.indice_aviso = 0
        self.timer_aviso = 0.0
        self.intervalo_aviso = 0.20

        self.quadros_investida = self.frames[6:8]
        self.indice_investida = 0
        self.timer_investida = 0.0
        self.intervalo_investida = 0.15

        self.quadros_atirar = self.frames[4:6]
        self.indice_atirar = 0
        self.timer_atirar = 0.0
        self.intervalo_atirar = 0.20

        self.quadros_exausto = self.frames[8:12]
        self.indice_exausto = 0
        self.timer_exausto = 0.0
        self.intervalo_exausto = 0.20

        self.quadros_transicao = self.frames[8:12]
        self.indice_transicao = 0
        self.timer_transicao = 0.0
        self.intervalo_transicao = 0.20

        self.quadros_dano = self.frames[8:10]
        self.indice_dano = 0
        self.timer_dano = 0.0
        self.intervalo_dano = 0.10
        self.dano_ativo = False

        self.quadros_morte = self.frames[8:12]
        self.indice_morte = 0
        self.timer_morte = 0.0
        self.tempo_morte_total = 0.0
        self.intervalo_morte = 0.15
        self.morte_ativa = False
        self.morte_concluida = False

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

    def _iniciar(self, estado, duracao):
        self.estado = estado
        self.timer = duracao
        self.disparou = False
        if estado == "aviso":
            # A direção é travada aqui: dá para desviar de lado durante o aviso.
            self.direcao_investida = self.olhar.copy()
            self.indice_aviso = 0
            self.timer_aviso = 0.0
        #sempre que o boss começar a perseguir novamente, a animação recomeçará do primeiro quadro.
        if estado == "perseguir":
            self.indice_perseguir = 0
            self.timer_perseguir = 0.0
        #Reiniciar animação
        if estado == "investida":
            self.indice_investida = 0
            self.timer_investida = 0.0
       
        if estado == "atirar":
            self.indice_atirar = 0
            self.timer_atirar = 0.0

        if estado == "transicao":
            self.indice_transicao = 0
            self.timer_transicao = 0.0

        if estado == "dano":
            self.indice_dano = 0
            self.timer_dano = 0.0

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
            self.indice_morte = 0
            self.timer_morte = 0.0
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

        elif self.quadros_dano:
            self.indice_dano = 0
            self.timer_dano = 0.0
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

    # --- Lógica ---
    def atualizar(self, dt, sala, jogador):
        if not self.vivo and not self.morte_ativa:
            return

        if self.morte_ativa:
            if not self.quadros_morte:
                self.morte_ativa = False
                self.morte_concluida = True
                return

            self.timer_morte += dt
            self.tempo_morte_total += dt

            while self.timer_morte >= self.intervalo_morte:
                self.timer_morte -= self.intervalo_morte

                if self.indice_morte < len(self.quadros_morte) - 1:
                    self.indice_morte += 1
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

        # Avança os frames da animação de entrada
        if self.estado == "entrada" and self.quadros_entrada:
            self.timer_entrada += dt

            while self.timer_entrada >= self.intervalo_entrada:
                self.timer_entrada -= self.intervalo_entrada

                if self.indice_entrada < len(self.quadros_entrada) - 1:
                    self.indice_entrada += 1

        # Avança os frames da animação de perseguição
        if self.estado == "perseguir" and self.quadros_perseguir:
            self.timer_perseguir += dt
            while self.timer_perseguir >= self.intervalo_perseguir:
                self.timer_perseguir -= self.intervalo_perseguir
                self.indice_perseguir = (
                    (self.indice_perseguir + 1) % len(self.quadros_perseguir)
                )
        
        # Avança os frames da animação de aviso
        if self.estado == "aviso" and self.quadros_aviso:
            self.timer_aviso += dt
            while self.timer_aviso >= self.intervalo_aviso:
                self.timer_aviso -= self.intervalo_aviso
                self.indice_aviso = (
                    (self.indice_aviso + 1) % len(self.quadros_aviso)
                )

        # Avança os frames da animação de investida
        if self.estado == "investida" and self.quadros_investida:
            self.timer_investida += dt
            while self.timer_investida >= self.intervalo_investida:
                self.timer_investida -= self.intervalo_investida
                self.indice_investida = (
                    (self.indice_investida + 1) % len(self.quadros_investida)
                )

        # Avança os frames da animação de atirar
        if self.estado == "atirar" and self.quadros_atirar:
            self.timer_atirar += dt
            while self.timer_atirar >= self.intervalo_atirar:
                self.timer_atirar -= self.intervalo_atirar
                self.indice_atirar = (
                    (self.indice_atirar + 1) % len(self.quadros_atirar)
                )

        # Avança os frames da animação de exaustão
        if self.estado == "exausto" and self.quadros_exausto:
            self.timer_exausto += dt
            while self.timer_exausto >= self.intervalo_exausto:
                self.timer_exausto -= self.intervalo_exausto
                self.indice_exausto = (
                    (self.indice_exausto + 1) % len(self.quadros_exausto)
                )

        # Avança os frames da animação de transição
        if self.estado == "transicao" and self.quadros_transicao:
            self.timer_transicao += dt
            while self.timer_transicao >= self.intervalo_transicao:
                self.timer_transicao -= self.intervalo_transicao
                self.indice_transicao = (
                    (self.indice_transicao + 1) % len(self.quadros_transicao)
                )

       # Avança os frames da animação de dano
        if self.dano_ativo and self.quadros_dano:
            self.timer_dano += dt

            while self.timer_dano >= self.intervalo_dano:
                self.timer_dano -= self.intervalo_dano
                self.indice_dano += 1

                if self.indice_dano >= len(self.quadros_dano):
                    self.indice_dano = 0
                    self.dano_ativo = False
                    break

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

        quadro = None
        alpha = 255
        if self.morte_ativa and self.quadros_morte:
            quadro = self.quadros_morte[self.indice_morte]
            progresso = min(1.0, self.tempo_morte_total / BOSS_TEMPO_FADE_MORTE)
            alpha = max(0, round(255 * (1 - progresso)))
            if alpha <= 0:
                return
        elif self.dano_ativo and self.quadros_dano:
            quadro = self.quadros_dano[self.indice_dano]

        elif self.estado == "entrada" and self.quadros_entrada:
            quadro = self.quadros_entrada[self.indice_entrada]

        elif self.estado == "perseguir" and self.quadros_perseguir:
            quadro = self.quadros_perseguir[self.indice_perseguir]

        elif self.estado == "aviso" and self.quadros_aviso:
            quadro = self.quadros_aviso[self.indice_aviso]

        elif self.estado == "investida" and self.quadros_investida:
            quadro = self.quadros_investida[self.indice_investida]
        elif self.estado == "atirar" and self.quadros_atirar:
            quadro = self.quadros_atirar[self.indice_atirar]
        elif self.estado == "exausto" and self.quadros_exausto:
            quadro = self.quadros_exausto[self.indice_exausto]
        elif self.estado == "transicao" and self.quadros_transicao:
            quadro = self.quadros_transicao[self.indice_transicao]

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
