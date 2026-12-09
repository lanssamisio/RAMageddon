"""Boss 2 

Totalmente separado do Boss 1: tem a própria classe, as próprias constantes
(BOSS2_* no config.py) e os próprios sprites (assets/images/boss2_*.png/.txt).

Movimento: ele NÃO anda. Em ciclo ele
    sumir  -> desaparece no lugar onde está (sem dano, não leva golpe)
    oculto -> invisível; uma marca mostra onde vai reaparecer
    surgir -> reaparece no novo ponto (sem dano de contato, já pode levar golpe)
    parado -> fica parado um tempo (é aqui que os ataques vão entrar)

Enquanto não há sprites, ele é desenhado como um quadrado roxo.
"""

import random

import pygame

from .carregador import carregar_quadros
from .config import (
    BOSS2_DIST_MIN_ANTERIOR,
    BOSS2_DIST_MIN_JOGADOR,
    BOSS2_MOSTRAR_MARCA,
    BOSS2_PADROES,
    BOSS2_TAMANHO,
    BOSS2_TEMPO_ENTRADA,
    BOSS2_TEMPO_INVULNERAVEL,
    BOSS2_TEMPO_TRANSICAO,
    BOSS2_TENTATIVAS_TELEPORTE,
    BOSS2_VIDA,
)
from .inimigos import Inimigo

# Sem dano de contato nestes estados.
ESTADOS_SEGUROS = ("entrada", "sumir", "oculto", "surgir", "transicao")
# Não leva golpe nestes estados.
ESTADOS_INTANGIVEIS = ("entrada", "sumir", "oculto", "transicao")

# nome do estado -> (arquivo, segundos por quadro, modo)
#   loop: repete | uma_vez: para no último quadro | duracao: estica até o fim do estado
ANIMACOES = {
    "entrada": ("boss2_entrada", 0.20, "uma_vez"),
    "parado": ("boss2_parado", 0.25, "loop"),
    "sumir": ("boss2_sumir", 0.10, "duracao"),
    "surgir": ("boss2_surgir", 0.10, "duracao"),
    "transicao": ("boss2_transicao", 0.20, "loop"),
}
ARQUIVO_DANO = ("boss2_dano", 0.10)
ARQUIVO_MORTE = ("boss2_morte", 0.15)
# Sem sprite no estado, usa o parado (com fade nos estados que somem/aparecem).
SUBSTITUTO = "parado"

DURACAO_DANO_PROVISORIO = 0.12   # s de flash branco do quadrado provisório
DURACAO_MORTE_PROVISORIA = 1.2   # s de fade do quadrado provisório
FORA_DA_TELA = (-1000, -1000)    # onde o rect fica parado enquanto está oculto


class Boss2(Inimigo):
    """Chefe de 3 fases que se teletransporta pela arena."""

    eh_boss = True
    TAMANHO = BOSS2_TAMANHO
    VIDA = BOSS2_VIDA
    FORCA_RECUO = 0  # o boss não é empurrado pela espada
    TEMPO_INVULNERAVEL = BOSS2_TEMPO_INVULNERAVEL
    COR = (120, 70, 210)

    def __init__(self, x, y, fase_inicial=1):
        super().__init__(x, y)
        self.fase = fase_inicial
        # Reaparecer depois de morrer: volta no começo da fase em que estava.
        self.vida = BOSS2_VIDA - (fase_inicial - 1) * (BOSS2_VIDA // 3)

        self.indice = -1
        self.olhar = pygame.Vector2(0, 1)
        self.tempo_luta = 0.0

        # Pedidos para a sala (ela cria a poção, limpa os tiros, mostra o aviso).
        self.coracao_pendente = False
        self.limpar_projeteis = False
        self.anuncio = None

        # Teletransporte.
        self.destino = None
        self.origem = pygame.Vector2(self.rect.center)

        # Animações (listas vazias se o arquivo ainda não existe).
        self.quadros = {
            nome: carregar_quadros(arquivo, escalar=False) or []
            for nome, (arquivo, _, _) in ANIMACOES.items()
        }
        self.quadros_dano = carregar_quadros(ARQUIVO_DANO[0], escalar=False) or []
        self.quadros_morte = carregar_quadros(ARQUIVO_MORTE[0], escalar=False) or []
        self.indice_anim = 0
        self.tempo_anim = 0.0

        self.dano_ativo = False
        self.indice_dano = 0
        self.timer_dano = 0.0

        self.morte_ativa = False
        self.morte_concluida = False
        self.indice_morte = 0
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

    def _proximo_passo(self):
        padrao = BOSS2_PADROES[self.fase]
        self.indice = (self.indice + 1) % len(padrao)
        self._iniciar(*padrao[self.indice])

    # --- Teletransporte ---
    def _ao_entrar(self, sala, jogador):
        """Efeitos de quem acabou de entrar no estado atual."""
        if self.estado == "oculto":
            self.origem = pygame.Vector2(self.rect.center)
            self.destino = self._escolher_destino(sala, jogador)
            # O rect sai da arena: golpes e tiros não acertam o boss invisível.
            self._colocar(FORA_DA_TELA)
        elif self.estado == "surgir" and self.destino is not None:
            self._colocar(self.destino)

    def _colocar(self, centro):
        self.rect.center = (round(centro[0]), round(centro[1]))
        self.posicao.update(self.rect.topleft)

    def _escolher_destino(self, sala, jogador):
        """Sorteia um ponto livre, longe do jogador e do lugar de onde ele saiu."""
        area = sala.area_jogavel.inflate(-2 * self.TAMANHO, -2 * self.TAMANHO)
        alvo = pygame.Vector2(jogador.rect.center)
        candidatos = []
        for _ in range(BOSS2_TENTATIVAS_TELEPORTE):
            ponto = pygame.Vector2(
                random.randint(area.left, area.right),
                random.randint(area.top, area.bottom),
            )
            caixa = pygame.Rect(0, 0, self.TAMANHO, self.TAMANHO)
            caixa.center = (round(ponto.x), round(ponto.y))
            if any(caixa.colliderect(t) for t in sala.tiles_solidos_perto(caixa)):
                continue  # dentro de parede
            candidatos.append(
                (ponto, ponto.distance_to(alvo), ponto.distance_to(self.origem))
            )

        if not candidatos:
            return pygame.Vector2(self.origem)  # sem lugar livre: fica onde estava

        bons = [
            c for c in candidatos
            if c[1] >= BOSS2_DIST_MIN_JOGADOR and c[2] >= BOSS2_DIST_MIN_ANTERIOR
        ]
        if bons:
            return random.choice(bons)[0]
        # Nenhum atende aos dois limites: o mais longe do jogador.
        return max(candidatos, key=lambda c: c[1])[0]

    # --- Combate ---
    def levar_dano(self, dano, origem):
        if self.morte_ativa or self.estado in ESTADOS_INTANGIVEIS:
            return False
        if not super().levar_dano(dano, origem):
            return False

        if not self.vivo:
            self.morte_ativa = True
            self.morte_concluida = False
            self.indice_morte = 0
            self.timer_morte = 0.0
            self.dano_ativo = False
            return True

        nova_fase = self._fase_por_vida()
        if nova_fase > self.fase:
            self.fase = nova_fase
            self.indice = -1
            self.coracao_pendente = True
            self.limpar_projeteis = True
            self.anuncio = f"O chefe ficou furioso! Fase {nova_fase}/3"
            self._iniciar("transicao", BOSS2_TEMPO_TRANSICAO)
        else:
            self.dano_ativo = True
            self.indice_dano = 0
            self.timer_dano = 0.0
        return True

    def ao_ferir(self, jogador):
        """O boss não recua depois de acertar."""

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

        self.timer -= dt
        if self.timer <= 0:
            self._proximo_passo()
            self._ao_entrar(sala, jogador)

    def _animar(self, dt):
        quadros, proprio = self._quadros_do_estado()
        # Sem sprite do estado, o parado de reserva roda em loop.
        config = ANIMACOES.get(self.estado if proprio else SUBSTITUTO)
        if not quadros or config is None:
            return
        _, intervalo, modo = config

        if modo == "duracao":
            progresso = 1 - max(0.0, self.timer) / max(self.duracao, 0.001)
            self.indice_anim = min(len(quadros) - 1, int(progresso * len(quadros)))
            return

        self.tempo_anim += dt
        while self.tempo_anim >= intervalo:
            self.tempo_anim -= intervalo
            if self.indice_anim < len(quadros) - 1:
                self.indice_anim += 1
            elif modo == "loop":
                self.indice_anim = 0

    def _animar_dano(self, dt):
        if not self.dano_ativo:
            return
        self.timer_dano += dt
        if self.quadros_dano:
            while self.timer_dano >= ARQUIVO_DANO[1]:
                self.timer_dano -= ARQUIVO_DANO[1]
                self.indice_dano += 1
                if self.indice_dano >= len(self.quadros_dano):
                    self.indice_dano = 0
                    self.dano_ativo = False
                    break
        elif self.timer_dano >= DURACAO_DANO_PROVISORIO:
            self.dano_ativo = False

    def _animar_morte(self, dt):
        if self.morte_concluida:
            return
        self.timer_morte += dt
        if not self.quadros_morte:
            if self.timer_morte >= DURACAO_MORTE_PROVISORIA:
                self.morte_concluida = True
            return
        while self.timer_morte >= ARQUIVO_MORTE[1]:
            self.timer_morte -= ARQUIVO_MORTE[1]
            if self.indice_morte < len(self.quadros_morte) - 1:
                self.indice_morte += 1
            else:
                self.morte_concluida = True
                break

    # --- Desenho ---
    def _quadros_do_estado(self):
        """(quadros, tem_sprite_proprio) do estado atual, com o parado de reserva."""
        proprios = self.quadros.get(self.estado)
        if proprios:
            return proprios, True
        return self.quadros.get(SUBSTITUTO) or [], False

    def _opacidade(self):
        """Fade do desenho provisório/substituto: some e aparece com o teleporte."""
        if self.morte_ativa:
            return max(0, round(255 * (1 - self.timer_morte / DURACAO_MORTE_PROVISORIA)))
        fim = max(0.0, self.timer) / max(self.duracao, 0.001)
        if self.estado in ("entrada", "surgir"):
            return round(255 * (1 - fim))
        if self.estado == "sumir":
            return round(255 * fim)
        if self.estado == "oculto":
            return 0
        return 255

    def _desenhar_marca(self, superficie):
        """Anel que fecha sobre o ponto onde o boss vai reaparecer."""
        if not (BOSS2_MOSTRAR_MARCA and self.estado == "oculto" and self.destino is not None):
            return
        progresso = 1 - max(0.0, self.timer) / max(self.duracao, 0.001)
        raio = round(self.TAMANHO * (1.6 - 1.0 * progresso))
        centro = (round(self.destino.x), round(self.destino.y))
        pygame.draw.circle(superficie, (200, 90, 255), centro, raio, 3)
        pygame.draw.circle(superficie, (200, 90, 255), centro, 4)

    def desenhar(self, superficie):
        if not self.vivo and not self.morte_ativa:
            return
        self._desenhar_marca(superficie)

        # Com a animação de morte pronta, o último quadro fica no chão.
        if self.morte_ativa and self.quadros_morte:
            quadro = self.quadros_morte[self.indice_morte]
            superficie.blit(quadro, quadro.get_rect(center=self.rect.center))
            return
        if self.morte_concluida:
            return

        opacidade = self._opacidade()
        if opacidade <= 0:
            return

        if self.dano_ativo and self.quadros_dano:
            quadro = self.quadros_dano[self.indice_dano]
            superficie.blit(quadro, quadro.get_rect(center=self.rect.center))
            return

        quadros, proprio = self._quadros_do_estado()
        if quadros:
            quadro = quadros[min(self.indice_anim, len(quadros) - 1)]
            # Sprite próprio já traz o fade que o artista desenhou.
            fade = 255 if proprio and self.estado != "oculto" else opacidade
            if fade < 255:
                quadro.set_alpha(fade)
            superficie.blit(quadro, quadro.get_rect(center=self.rect.center))
            if fade < 255:
                quadro.set_alpha(255)
            return

        # Sem nenhum sprite: quadrado provisório.
        cor = (255, 255, 255) if self.dano_ativo else self.COR
        provisorio = pygame.Surface((self.TAMANHO, self.TAMANHO), pygame.SRCALPHA)
        provisorio.fill((*cor, opacidade))
        pygame.draw.rect(
            provisorio, (255, 255, 255, opacidade), provisorio.get_rect(), 3
        )
        superficie.blit(provisorio, self.rect)