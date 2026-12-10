"""Salas do jogo: dados, mapa de colisão, itens e portal."""

import math
import random
from pathlib import Path

import pygame

from .boss import Boss
from .boss2 import Boss2
from .carregador import carregar_spritesheet
from .config import (
    ALTURA,
    ARMA_TIRO_DANO,
    BOSS2_MEMORIAS,
    CHANCE_POCAO,
    CHAVE_COLUNAS,
    CHAVE_ESCALA,
    CHAVE_LINHAS,
    CHAVE_QUADROS_POR_SEGUNDO,
    COLETAVEL_TAMANHO,
    COLUNAS,
    COR_PAREDE,
    CURATUDO_COLUNAS,
    CURATUDO_ESCALA,
    CURATUDO_LINHAS,
    CURATUDO_QUADROS_POR_SEGUNDO,
    ESPADA_COLUNAS,
    ESPADA_ESCALA,
    ESPADA_LINHAS,
    ESPADA_QUADROS_POR_SEGUNDO,
    ESPESSURA_BORDA_EO,
    ESPESSURA_BORDA_NS,
    FRAMES_REPETICAO_PORTAL,
    JOGADOR_VIDAS,
    LARGURA,
    LINHAS,
    MEMORIA_COLUNAS,
    MEMORIA_ESCALA,
    MEMORIA_LINHAS,
    MEMORIA_QUADROS_POR_SEGUNDO,
    POCAO_COLUNAS,
    POCAO_ESCALA,
    POCAO_LINHAS,
    POCAO_QUADROS_POR_SEGUNDO,
    PRINCESA_COLUNAS,
    PRINCESA_ESCALA,
    PRINCESA_LINHAS,
    PRINCESA_SEGUNDOS_POR_QUADRO,
    PRINCESA_SPRITESHEET,
    TILE,
)
from .inimigos import Aranha, Drone, Inimigo
from .sprites import fatiar_spritesheet

TIPOS_INIMIGO = {
    "aranha": Aranha,
    "drone": Drone,
    "inimigo": Inimigo,
    "boss": Boss,
    "boss2": Boss2,
}

# A troca de sala acontece só pelos portais. Todos começam desligados;
# F6 liga o portal da sala atual na frente do jogador.
# "itens": lista de (tipo, x, y) em pixels.
# "inimigos": lista de (tipo, x, y) em pixels; o portal só abre quando todos morrem.


def dados_portal(destino, ativo=False):
    """Configuração padrão do portal, usada por todas as salas."""
    return {
        "spritesheet": "assets/images/portal.png",
        "colunas": 4,
        "linhas": 3,
        "pos": (LARGURA // 2, ALTURA // 2),
        "destino": destino,
        "ativo": ativo,
        # A folha tem frames de 384x341; 80x71 mantém essa proporção.
        "escala": (80, 71),
    }


DADOS_SALAS = {
    1: {
        "nome": "Sala 1 - Inicio",
        "piso": (70, 70, 95),
        # Portal no centro da tela. A espada fica alinhada com ele, 4 tiles
        # abaixo da parede norte (tile 7).
        "itens": [(
            "espada",
            LARGURA // 2,
            (ESPESSURA_BORDA_NS + 4) * TILE + TILE // 2,
        )],
        "fundo": "assets/images/mapa inicial.png",
        # Ativado ao pegar a espada.
        "portal": dados_portal(2),
    },
    2: {
        "nome": "Sala 2 - Tutorial",
        "piso": (70, 95, 70),
        "fundo": "assets/images/sala2.png",
        # Tutorial: derrote todos para abrir o portal.
        "inimigos": [
            ("aranha", 200, 175),
            ("aranha", 600, 175),
            ("drone", 400, 455),
        ],
        "dica": "Derrote os inimigos para abrir o portal (Espaco ou J ataca)",
        # Paredes internas: (coluna, linha) em tiles de 25px.
        # Esquerda: coluna 3 (linhas 5-14) e coluna 4 (linhas 8-13).
        # Direita: espelho nas colunas 28 e 27, mesmas linhas.
        "paredes": (
            [(3, linha) for linha in range(5, 15)]
            + [(4, linha) for linha in range(8, 14)]
            + [(28, linha) for linha in range(5, 15)]
            + [(27, linha) for linha in range(8, 14)]
        ),
        "portal": dados_portal(3),
    },
    3: {
        "nome": "Sala 3 - Chefe 1",
        "piso": (95, 70, 70),
        "fundo": "assets/images/boss_arena.png",
        # O boss nasce no topo, longe do jogador (que entra no centro).
        "inimigos": [("boss", LARGURA // 2, 150)],
        "portal": dados_portal(4),
    },
    4: {
        "nome": "Sala 4 - Chefe 2",
        "piso": (95, 85, 60),
        "fundo": "assets/images/boss_arena2.png",
        "inimigos": [("boss2", LARGURA // 2, 150)],
        "portal": dados_portal(5),
    },
    5: {
        "nome": "Sala 5 - Princesa",
        "piso": (95, 75, 90),
        "fundo": "assets/images/sala_princesa.png",
        "jaula": {"pos": (LARGURA // 2, 180), "tamanho": (110, 130)},
        # Volta para a sala 1; só abre quando a chave é usada na jaula.
        "portal": dados_portal(1),
    },
}


def gerar_mapa():
    """Mapa em strings: '#' é parede, '.' é chão. Toda a borda é sólida."""
    mapa = []

    for linha in range(LINHAS):
        linha_mapa = ""
        for coluna in range(COLUNAS):
            eh_borda = (
                linha < ESPESSURA_BORDA_NS
                or linha >= LINHAS - ESPESSURA_BORDA_NS
                or coluna < ESPESSURA_BORDA_EO
                or coluna >= COLUNAS - ESPESSURA_BORDA_EO
            )
            linha_mapa += "#" if eh_borda else "."
        mapa.append(linha_mapa)

    return mapa


class Item:
    """Um item no chão que o jogador pega ao encostar."""

    def __init__(self, tipo, x, y, tamanho=22, raiz_projeto=None):
        self.tipo = tipo
        self.rect = pygame.Rect(0, 0, tamanho, tamanho)
        self.rect.center = (x, y)
        self.coletado = False
        self.tempo_coleta = None
        self.frames_espada = []
        self.frames_pocao = []
        self.frames_cura_tudo = []
        self.frames_chave = []
        self.imagem_arma = None
        #NEW: Guarda os quadros animados da spritesheet da memória.
        self.frames_memoria = []

        if tipo == "espada":
            raiz = Path(raiz_projeto) if raiz_projeto else Path(__file__).resolve().parent.parent
            caminho = raiz / "assets" / "images" / "espada.png"
            folha = pygame.image.load(str(caminho)).convert_alpha()
            self.frames_espada = [
                pygame.transform.scale(quadro, ESPADA_ESCALA)
                for quadro in fatiar_spritesheet(folha, ESPADA_COLUNAS, ESPADA_LINHAS)
            ]

        if tipo == "arma_projetil":
            raiz = Path(raiz_projeto) if raiz_projeto else Path(__file__).resolve().parent.parent
            caminho = raiz / "assets" / "images" / "sprite_arma.png"

            imagem = pygame.image.load(str(caminho)).convert_alpha()
            self.imagem_arma = pygame.transform.scale(imagem, (48, 48))

        #NEW: Carrega a imagem das memórias coletáveis do chefe final.
        if tipo == "memoria":
            self.frames_memoria = carregar_spritesheet(
                "ramm.png",
                MEMORIA_COLUNAS,
                MEMORIA_LINHAS,
                MEMORIA_ESCALA,
                raiz_projeto,
            )

        if tipo == "pocao":
            raiz = Path(raiz_projeto) if raiz_projeto else Path(__file__).resolve().parent.parent
            caminho = raiz / "assets" / "images" / "pocao_cura.png"
            folha = pygame.image.load(str(caminho)).convert_alpha()
            self.frames_pocao = [
                pygame.transform.scale(quadro, POCAO_ESCALA)
                for quadro in fatiar_spritesheet(folha, POCAO_COLUNAS, POCAO_LINHAS)
            ]

        if tipo == "chave":
            raiz = Path(raiz_projeto) if raiz_projeto else Path(__file__).resolve().parent.parent
            caminho = raiz / "assets" / "images" / "chave.png"
            folha = pygame.image.load(str(caminho)).convert_alpha()
            self.frames_chave = [
                pygame.transform.scale(quadro, CHAVE_ESCALA)
                for quadro in fatiar_spritesheet(folha, CHAVE_COLUNAS, CHAVE_LINHAS)
            ]

        ##H: Carrega a spritesheet própria da poção que restaura toda a vida.
        if tipo == "cura_tudo":
            raiz = Path(raiz_projeto) if raiz_projeto else Path(__file__).resolve().parent.parent
            caminho = raiz / "assets" / "images" / "pocao_curatudo.png"
            folha = pygame.image.load(str(caminho)).convert_alpha()
            self.frames_cura_tudo = [
                pygame.transform.scale(quadro, CURATUDO_ESCALA)
                for quadro in fatiar_spritesheet(folha, CURATUDO_COLUNAS, CURATUDO_LINHAS)
            ]

    def coletar(self):
        """Marca o item como coletado; a espada inicia a animação de retirada."""
        self.coletado = True
        if self.tipo == "espada":
            self.tempo_coleta = pygame.time.get_ticks()

    def desenhar(self, superficie):
        if self.coletado and self.tipo != "espada":
            return

        centro_x, centro_y = self.rect.center
        if self.tipo == "espada":
            if self.tempo_coleta is None:
                indice = 0
            else:
                passos = (
                    pygame.time.get_ticks() - self.tempo_coleta
                ) * ESPADA_QUADROS_POR_SEGUNDO // 1000
                indice = min(1 + passos, len(self.frames_espada) - 1)

            quadro = self.frames_espada[indice]
            posicao = quadro.get_rect(midbottom=(centro_x, centro_y + 22))
            superficie.blit(quadro, posicao)
        ##H: Desenha a poção comum usando sua spritesheet animada.
        elif self.tipo == "pocao":
            indice = (
                pygame.time.get_ticks()
                * POCAO_QUADROS_POR_SEGUNDO
                // 1000
            ) % len(self.frames_pocao)
            quadro = self.frames_pocao[indice]
            superficie.blit(quadro, quadro.get_rect(center=self.rect.center))
        elif self.tipo == "chave":
            indice = (
                pygame.time.get_ticks() * CHAVE_QUADROS_POR_SEGUNDO // 1000
            ) % len(self.frames_chave)
            quadro = self.frames_chave[indice]
            superficie.blit(quadro, quadro.get_rect(center=self.rect.center))
        elif self.tipo == "arma_projetil":
            balanco = round(2 * math.cos(math.radians(pygame.time.get_ticks() / 4)))

            posicao = self.imagem_arma.get_rect(
                midbottom=(centro_x, centro_y + 22 + balanco)
            )

            superficie.blit(self.imagem_arma, posicao)

        #NEW: Desenha a memória no chão da arena.
        elif self.tipo == "memoria":
            indice = (
                pygame.time.get_ticks() * MEMORIA_QUADROS_POR_SEGUNDO // 1000
            ) % len(self.frames_memoria)
            quadro = self.frames_memoria[indice]
            superficie.blit(quadro, quadro.get_rect(center=self.rect.center))

        ##H: A poção cura-tudo usa animação e arte próprias.
        elif self.tipo == "cura_tudo":
            indice = (
                pygame.time.get_ticks() * CURATUDO_QUADROS_POR_SEGUNDO // 1000
            ) % len(self.frames_cura_tudo)
            quadro = self.frames_cura_tudo[indice]
            superficie.blit(quadro, quadro.get_rect(center=self.rect.center))
        else:
            pygame.draw.rect(superficie, (255, 0, 255), self.rect)

class Portal:
    """Portal animado que leva o jogador para outra sala."""

    def __init__(
        self,
        spritesheet,
        colunas,
        linhas,
        pos,
        destino,
        ativo=False,
        escala=(80, 71),
        duracao_frame=0.12,
        frames_repeticao=FRAMES_REPETICAO_PORTAL,
        raiz_projeto=None,
    ):
        caminho = Path(spritesheet)
        if raiz_projeto and not caminho.is_absolute():
            caminho = Path(raiz_projeto) / caminho

        sheet = pygame.image.load(str(caminho)).convert_alpha()
        frames = fatiar_spritesheet(sheet, colunas, linhas)
        self.frames = [pygame.transform.scale(frame, escala) for frame in frames]
        # Depois de chegar ao fim, a animação volta ao primeiro dos frames
        # finais. Assim a "abertura" toca uma vez e o portal fica pulsando.
        self.inicio_repeticao = max(0, len(self.frames) - frames_repeticao)
        self.indice_frame = 0
        self.timer_animacao = 0.0
        self.duracao_frame = duracao_frame
        self.rect = self.frames[0].get_rect(center=pos)
        self.destino = destino
        self.ativo = ativo

    def atualizar(self, dt):
        if not self.ativo:
            return

        self.timer_animacao += dt
        # while compensa atrasos sem perder frames.
        while self.timer_animacao >= self.duracao_frame:
            self.timer_animacao -= self.duracao_frame
            self.indice_frame += 1
            if self.indice_frame >= len(self.frames):
                # Após a abertura, só os últimos frames se repetem.
                self.indice_frame = self.inicio_repeticao

    def desenhar(self, superficie):
        if not self.ativo:
            return
        superficie.blit(self.frames[self.indice_frame], self.rect)


_cache_princesa = None


def _carregar_frames_princesa():
    """Carrega a spritesheet da princesa uma vez."""
    global _cache_princesa
    if _cache_princesa is not None:
        return _cache_princesa

    raiz = Path(__file__).resolve().parent.parent
    caminho = raiz / "assets" / "images" / PRINCESA_SPRITESHEET
    try:
        folha = pygame.image.load(str(caminho))
        if pygame.display.get_surface() is not None:
            folha = folha.convert_alpha()
        frames = fatiar_spritesheet(folha, PRINCESA_COLUNAS, PRINCESA_LINHAS)
        _cache_princesa = [
            pygame.transform.smoothscale(quadro, PRINCESA_ESCALA)
            for quadro in frames
        ]
    except (pygame.error, OSError):
        _cache_princesa = []
    return _cache_princesa


class Jaula:
    """Jaula da princesa: abre com a chave e anima o resgate."""

    def __init__(self, pos, tamanho=(110, 130)):
        self.rect = pygame.Rect(0, 0, *tamanho)
        self.rect.center = pos
        self.aberta = False
        self.destrancada = False
        self.tocando = False
        self.indice_frame = 0
        self.tempo_frame = 0.0
        self.frames = _carregar_frames_princesa()

    def tentar_abrir(self, jogador):
        if self.destrancada:
            return None
        if jogador.inventario.get("chave", 0) <= 0:
            return "A jaula esta trancada. Encontre a chave de fenda."

        jogador.inventario["chave"] -= 1
        self.destrancada = True
        self.indice_frame = 4
        self.tempo_frame = 0.0
        return "Voce usou a chave de fenda e salvou a princesa!"

    def atualizar(self, dt):
        if not self.frames:
            if self.destrancada:
                self.aberta = True
            return

        self.tempo_frame += dt
        while self.tempo_frame >= PRINCESA_SEGUNDOS_POR_QUADRO:
            self.tempo_frame -= PRINCESA_SEGUNDOS_POR_QUADRO

            if not self.destrancada:
                self.indice_frame = (self.indice_frame + 1) % 4
                continue

            if self.indice_frame < 11:
                self.indice_frame += 1
            else:
                self.indice_frame = 8

            if self.indice_frame >= 7:
                self.aberta = True

    def desenhar(self, superficie):
        if self.frames:
            quadro = self.frames[min(self.indice_frame, len(self.frames) - 1)]
            superficie.blit(quadro, quadro.get_rect(center=self.rect.center))
            return

        pygame.draw.rect(superficie, (45, 38, 55), self.rect, border_radius=8)
        pygame.draw.rect(superficie, (110, 110, 125), self.rect, 4, border_radius=8)


class Sala:
    def __init__(self, id_sala, dados, raiz_projeto=None):
        self.id = id_sala
        self.nome = dados["nome"]
        self.piso = dados["piso"]
        self.dados = dados
        self.itens = [Item(*i, raiz_projeto=raiz_projeto) for i in dados.get("itens", [])]
        self.dica = dados.get("dica")

        # Combate: inimigos, tiros do boss, tiros do jogador e drops.
        self.inimigos = self._criar_inimigos()
        self.projeteis_boss = []
        self.tiros_jogador = []
        self.drops = []

        # Paredes internas em pixels: colidem, mas não são desenhadas (F2 as mostra).
        self.paredes = [
            pygame.Rect(coluna * TILE, linha * TILE, TILE, TILE)
            for coluna, linha in dados.get("paredes", [])
        ]

        self.portal = None
        config_portal = dados.get("portal")
        if config_portal:
            self.portal = Portal(**config_portal, raiz_projeto=raiz_projeto)

        self.jaula = None
        config_jaula = dados.get("jaula")
        if config_jaula:
            self.jaula = Jaula(**config_jaula)

        self.fundo = None
        caminho_fundo = dados.get("fundo")
        if caminho_fundo:
            caminho = Path(caminho_fundo)
            if raiz_projeto and not caminho.is_absolute():
                caminho = Path(raiz_projeto) / caminho
            imagem = pygame.image.load(str(caminho)).convert()
            self.fundo = pygame.transform.scale(imagem, (LARGURA, ALTURA))

        # O mapa é gerado uma vez: as bordas nunca mudam.
        self.mapa = gerar_mapa()

    @property
    def area_jogavel(self):
        """Área interna da sala, sem as paredes das bordas."""
        margem_x = ESPESSURA_BORDA_EO * TILE
        margem_y = ESPESSURA_BORDA_NS * TILE
        return pygame.Rect(
            margem_x,
            margem_y,
            LARGURA - 2 * margem_x,
            ALTURA - 2 * margem_y,
        )

    # --- Inimigos ---
    def _criar_inimigos(self, extras=None):
        inimigos = []
        for indice, (tipo, x, y) in enumerate(self.dados.get("inimigos", [])):
            extra = extras[indice] if extras else {}
            inimigos.append(TIPOS_INIMIGO[tipo](x, y, **extra))
        return inimigos

    #NEW: Encontra posições livres para criar os inimigos invocados pelo Boss 2.
    def _posicao_invocacao(self, classe, chefe, jogador, criados):
        area = self.area_jogavel
        metade = classe.TAMANHO // 2
        #NEW: Evita sobrepor inimigos existentes, invocados nesta onda ou o jogador.
        ocupados = [inimigo.rect for inimigo in self.inimigos if inimigo.vivo]
        ocupados.extend(inimigo.rect for inimigo in criados)
        area_jogador = jogador.rect.inflate(16, 16)

        def testar_posicao(x, y):
            rect = pygame.Rect(0, 0, classe.TAMANHO, classe.TAMANHO)
            rect.center = (round(x), round(y))
            #NEW: Mantém o ponto de surgimento dentro da arena e fora das paredes.
            rect.clamp_ip(area)
            if rect.colliderect(area_jogador):
                return None
            if any(rect.colliderect(outro) for outro in ocupados):
                return None
            if any(rect.colliderect(tile) for tile in self.tiles_solidos_perto(rect)):
                return None
            return rect.center

        #NEW: Procura primeiro em círculos ao redor do chefe para manter a onda próxima.
        for raio in range(64, max(LARGURA, ALTURA), TILE):
            for indice in range(16):
                angulo = 2 * math.pi * indice / 16
                centro = testar_posicao(
                    chefe.rect.centerx + math.cos(angulo) * raio,
                    chefe.rect.centery + math.sin(angulo) * raio,
                )
                if centro is not None:
                    return centro

        #NEW: Se a região próxima estiver cheia, procura qualquer espaço livre na arena.
        for y in range(area.top + metade, area.bottom - metade, TILE):
            for x in range(area.left + metade, area.right - metade, TILE):
                centro = testar_posicao(x, y)
                if centro is not None:
                    return centro

        raise RuntimeError(f"Não há espaço livre para invocar {classe.__name__}.")

    #NEW: Cria e adiciona inimigos da fila do Boss 2 sem sobrepor outros.
    def _invocar_inimigos(self, tipos, chefe, jogador):
        criados = []
        for tipo in tipos:
            #NEW: Usa o registro de tipos da sala para instanciar aranhas e drones.
            classe = TIPOS_INIMIGO[tipo]
            posicao = self._posicao_invocacao(classe, chefe, jogador, criados)
            inimigo = classe(*posicao)
            criados.append(inimigo)
        #NEW: Inclui a onda inteira somente depois de encontrar posições válidas.
        self.inimigos.extend(criados)

    @property
    def boss(self):
        return next((e for e in self.inimigos if e.eh_boss), None)

    @property
    def limpa(self):
        """True se todos os inimigos morreram e a animação do chefe terminou."""
        return bool(self.inimigos) and all(
            not e.vivo and (not e.eh_boss or e.morte_concluida)
            for e in self.inimigos
        )

    def reiniciar(self):
        """Depois de o jogador perder: inimigos de volta (o boss na fase em que estava)."""
        extras = [{"fase_inicial": e.fase} if e.eh_boss else {} for e in self.inimigos]
        self.inimigos = self._criar_inimigos(extras)
        self.projeteis_boss.clear()
        self.tiros_jogador.clear()
        self.drops.clear()

    def atualizar(self, dt, jogador):
        """Inimigos, tiros, drops e o portal. Devolve um aviso (texto) ou None."""
        aviso = None
        #NEW: Adia as invocações até o loop de inimigos atual terminar.
        invocacoes_pendentes = []

        if self.jaula:
            self.jaula.atualizar(dt)
            if not self.jaula.destrancada:
                tocando = jogador.rect.colliderect(self.jaula.rect.inflate(6, 6))
                if tocando and not self.jaula.tocando:
                    aviso_jaula = self.jaula.tentar_abrir(jogador)
                    if aviso_jaula:
                        aviso = aviso_jaula
                        if self.jaula.destrancada and self.portal:
                            self.portal.ativo = True
                self.jaula.tocando = tocando

        # Espada: acerta inimigos e rebate tiros.
        jogador.golpear(self.inimigos)
        if jogador.atacando:
            area = jogador.hitbox_espada()
            for tiro in self.projeteis_boss:
                if area.colliderect(tiro.rect):
                    tiro.vivo = False

        # Tiros do jogador: andam, somem nas paredes e ferem inimigos.
        for tiro in self.tiros_jogador:
            tiro.atualizar(dt, self)
            if not tiro.vivo:
                continue
            for inimigo in self.inimigos:
                if inimigo.vivo and tiro.rect.colliderect(inimigo.rect):
                    inimigo.levar_dano(ARMA_TIRO_DANO, tiro.rect.center)
                    tiro.vivo = False
                    break
        self.tiros_jogador = [t for t in self.tiros_jogador if t.vivo]

        for inimigo in self.inimigos:
            inimigo.atualizar(dt, self, jogador)

            if inimigo.pode_ferir and inimigo.rect.colliderect(jogador.rect) and jogador.levar_dano(inimigo.rect.center):
                inimigo.ao_ferir(jogador)

            ataque = inimigo.hitbox_ataque()
            if (
                ataque
                and ataque.colliderect(jogador.rect)
                and jogador.levar_dano(ataque.center)
            ):
                inimigo.ao_ferir(jogador)

            if inimigo.eh_boss:
                if inimigo.anuncio:
                    aviso, inimigo.anuncio = inimigo.anuncio, None
                if inimigo.coracao_pendente:
                    inimigo.coracao_pendente = False
                    ##H: A mudança de fase deixa uma poção comum para o inventário.
                    self.drops.append(
                        Item("pocao", LARGURA // 2, ALTURA - 5 * TILE, COLETAVEL_TAMANHO)
                    )
                if inimigo.limpar_projeteis:
                    inimigo.limpar_projeteis = False
                    self.projeteis_boss.clear()
                if isinstance(inimigo, Boss2) and inimigo.invocacoes_pendentes:
                    #NEW: Copia e limpa a fila do chefe para não repetir a mesma invocação.
                    invocacoes_pendentes.append(
                        (inimigo, inimigo.invocacoes_pendentes.copy())
                    )
                    inimigo.invocacoes_pendentes.clear()

            if (
                not inimigo.vivo
                and not inimigo.drop_tratado
                and (not inimigo.eh_boss or inimigo.morte_concluida)
            ):
                inimigo.drop_tratado = True

                if inimigo.eh_boss:
                    self.projeteis_boss.clear()
                    x, y = inimigo.rect.center

                    if isinstance(inimigo, Boss2):
                        self.drops.append(
                            Item("cura_tudo", x, y, COLETAVEL_TAMANHO)
                        )
                        self.drops.append(
                            Item("chave", x, y + 32, COLETAVEL_TAMANHO)
                        )
                        #NEW: Espalha memórias pela arena ao derrotar o chefe final.
                        area = self.area_jogavel
                        margem = 24
                        for _ in range(BOSS2_MEMORIAS):
                            memoria_x = random.randint(
                                area.left + margem, area.right - margem
                            )
                            memoria_y = random.randint(
                                area.top + margem, area.bottom - margem
                            )
                            self.drops.append(
                                Item(
                                    "memoria",
                                    memoria_x,
                                    memoria_y,
                                    COLETAVEL_TAMANHO,
                                )
                            )
                        aviso = (
                            "Chefe derrotado! Pegue a os drops!"
                        )
                    else:
                        self.drops.append(
                            Item("arma_projetil", x - 20, y, COLETAVEL_TAMANHO)
                        )
                        self.drops.append(
                            Item("cura_tudo", x + 20, y, COLETAVEL_TAMANHO)
                        )
                        aviso = "Chefe derrotado! Pegue a arma e a poção cura-tudo."

                elif random.random() < CHANCE_POCAO:
                    self.drops.append(
                        Item("pocao", *inimigo.rect.center, COLETAVEL_TAMANHO)
                    )

        #NEW: Só altera self.inimigos após o loop; os recém-criados começam a agir no próximo frame.
        for chefe, tipos in invocacoes_pendentes:
            self._invocar_inimigos(tipos, chefe, jogador)

        for tiro in self.projeteis_boss:
            tiro.atualizar(dt, self)
            if tiro.vivo and tiro.rect.colliderect(jogador.rect) and jogador.levar_dano(tiro.rect.center):
                tiro.vivo = False
        self.projeteis_boss = [t for t in self.projeteis_boss if t.vivo]

        for drop in self.drops:
            if drop.coletado or not jogador.rect.colliderect(drop.rect):
                continue
            if drop.tipo == "pocao":
                if jogador.inventario["pocao"] < 3:
                ##H: Poções comuns são guardadas para uso posterior com H.
                    drop.coletado = True
                    jogador.adicionar_item("pocao")
            elif drop.tipo == "cura_tudo":
                ##H: A cura-tudo restaura a vida imediatamente ao ser coletada.
                drop.coletado = True
                jogador.curar(JOGADOR_VIDAS)
            elif drop.tipo == "arma_projetil":
                drop.coletado = True
                ##H: A arma do chefe também passa pelo método comum do inventário.
                jogador.adicionar_item("arma")
                aviso = "Arma do chefe adquirida!"
            elif drop.tipo == "chave":
                drop.coletado = True
                jogador.adicionar_item("chave")
                aviso = "Voce pegou a chave de fenda do ultimo chefe!"
            elif drop.tipo == "memoria":
                #NEW: Remove a memória quando o jogador a coleta.
                drop.coletado = True
                aviso = "Memória recuperada!"
        self.drops = [d for d in self.drops if not d.coletado]

        # Limpou a sala: o portal abre quando não falta recompensa no chão.
        arma_pendente = any(
            drop.tipo == "arma_projetil" and not drop.coletado for drop in self.drops
        )
        chave_pendente = any(
            drop.tipo == "chave" and not drop.coletado for drop in self.drops
        )
        if (
            self.limpa
            and self.portal
            and not self.portal.ativo
            and not arma_pendente
            and not chave_pendente
        ):
            self.portal.ativo = True
            if aviso is None:
                boss = self.boss
                if boss:
                    segundos = int(boss.tempo_luta)
                    aviso = f"Chefe derrotado em {segundos // 60}:{segundos % 60:02d}! O portal se abriu!"
                else:
                    aviso = "Inimigos derrotados! O portal se abriu!"

        return aviso

    def tiles_solidos_perto(self, rect):
        """Tiles sólidas em contato: vizinhança do Rect e paredes internas."""
        resultado = []
        for linha in range(rect.top // TILE, rect.bottom // TILE + 1):
            for coluna in range(rect.left // TILE, rect.right // TILE + 1):
                if 0 <= linha < LINHAS and 0 <= coluna < COLUNAS and self.mapa[linha][coluna] == "#":
                    resultado.append(pygame.Rect(coluna * TILE, linha * TILE, TILE, TILE))

        for parede in self.paredes:
            if parede.colliderect(rect):
                resultado.append(parede)

        if self.jaula and not self.jaula.aberta and self.jaula.rect.colliderect(rect):
            resultado.append(self.jaula.rect)

        return resultado

    def desenhar(self, superficie):
        if self.fundo:
            superficie.blit(self.fundo, (0, 0))
        else:
            superficie.fill(self.piso)
            for indice_linha, linha in enumerate(self.mapa):
                for indice_coluna, simbolo in enumerate(linha):
                    if simbolo == "#":
                        pygame.draw.rect(
                            superficie,
                            COR_PAREDE,
                            (indice_coluna * TILE, indice_linha * TILE, TILE, TILE),
                        )

        if self.jaula:
            self.jaula.desenhar(superficie)

        if self.portal:
            self.portal.desenhar(superficie)

        for item in self.itens:
            item.desenhar(superficie)
        for drop in self.drops:
            drop.desenhar(superficie)
        for inimigo in self.inimigos:
            inimigo.desenhar(superficie)
        for tiro in self.projeteis_boss:
            tiro.desenhar(superficie)
        for tiro in self.tiros_jogador:
            tiro.desenhar(superficie)


def criar_salas(raiz_projeto=None):
    """Monta todas as salas uma vez, no início do jogo."""
    raiz = Path(raiz_projeto) if raiz_projeto else Path(__file__).resolve().parent.parent
    return {id_sala: Sala(id_sala, dados, raiz) for id_sala, dados in DADOS_SALAS.items()}
