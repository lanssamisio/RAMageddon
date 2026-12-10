"""RAMargedom - ponto de entrada. Rode com: python main.py"""

import pygame

from src.audio import tocar_musica
from src.carregador import PASTA, carregar_spritesheet
from src.config import (
    ALTURA,
    CHAVE_IMAGEM,
    DT_MAXIMO,
    ESPADA_COLUNAS,
    ESPADA_LINHAS,
    FPS,
    JOGADOR_VIDAS,
    LARGURA,
    MEMORIA_COLUNAS,
    MEMORIA_ESCALA,
    MEMORIA_LINHAS,
    MUSICA_BOSS,
    MUSICA_BOSS2,
    MUSICA_INTRO,
    MUSICA_PADRAO,
    POCAO_COLUNAS,
    POCAO_LINHAS,
    TILE,
)
from src.debug import Debug
from src.jogador import Jogador
from src.salas import criar_salas
from src.sprites import fatiar_spritesheet
from src.transicao import Transicao

TECLA_ENTRAR_PORTAL = pygame.K_e
TELA_CHEIA = False


def alternar_tela_cheia():
    """Alterna entre janela e tela cheia preservando a resolução lógica."""
    global TELA_CHEIA
    TELA_CHEIA = not TELA_CHEIA
    if TELA_CHEIA:
        flag = pygame.SCALED | pygame.FULLSCREEN
    else:
        flag = 0
    return pygame.display.set_mode((LARGURA, ALTURA), flag)


def desenhar_texto(superficie, fonte, texto, centro_x, y, cor=(255, 255, 255)):
    """Desenha texto centralizado com uma sombra simples para legibilidade."""
    sombra = fonte.render(texto, False, (0, 0, 0))
    imagem = fonte.render(texto, False, cor)
    x = centro_x - imagem.get_width() // 2
    superficie.blit(sombra, (x + 2, y + 2))
    superficie.blit(imagem, (x, y))


#NEW: Carrega ícones dos spritesheets para os slots do HUD.
def carregar_icone(nome, colunas=1, linhas=1):
    """Carrega o primeiro quadro de uma imagem de item para o HUD."""
    folha = pygame.image.load(str(PASTA / nome)).convert_alpha()
    quadro = fatiar_spritesheet(folha, colunas, linhas)[0]
    return pygame.transform.scale(quadro, (50, 50))


#NEW: Desenha slot de inventário com ícones apagados ou ativos.
def desenhar_slot(superficie, x, y, itens):
    """Desenha um slot com itens ativos ou apagados conforme o inventário."""
    tamanho = 72
    painel = pygame.Surface((tamanho, tamanho), pygame.SRCALPHA)
    painel.fill((0, 0, 10, 205))
    superficie.blit(painel, (x, y))
    ativos = any(tem for _, tem in itens)
    borda = (140, 240, 255) if ativos else (110, 110, 120)

    for indice, (icone, tem) in enumerate(itens):
        if len(itens) == 1:
            imagem = pygame.transform.scale(icone, (50, 50))
            posicao = (x + 11, y + 11)
        else:
            imagem = pygame.transform.scale(icone, (32, 50))
            posicao = (x + 4 + indice * 34, y + 11)
        if not tem:
            imagem.set_alpha(50)
        superficie.blit(imagem, posicao)

    pygame.draw.rect(superficie, borda, (x, y, tamanho, tamanho), 2)


def desenhar_coletaveis(superficie, fonte, jogador, icones):
    #NEW: Slots empilhados verticalmente no centro da borda direita.
    inventario = jogador.inventario
    tamanho = 72
    espaco = 8
    x = LARGURA - 12 - tamanho
    y = (ALTURA - (tamanho * 3 + espaco * 2)) // 2
    desenhar_slot(
        superficie,
        x,
        y,
        (
            (icones["espada"], inventario["espada"] > 0),
            (icones["arma"], inventario["arma"] > 0),
        ),
    )
    desenhar_slot(
        superficie,
        x,
        y + tamanho + espaco,
        ((icones["chave"], inventario["chave"] > 0),),
    )
    y_pocao = y + (tamanho + espaco) * 2
    desenhar_slot(
        superficie,
        x,
        y_pocao,
        ((icones["pocao"], inventario["pocao"] > 0),),
    )
    quantidade = fonte.render(str(inventario["pocao"]), False, (255, 255, 255))
    largura_caixa = max(26, quantidade.get_width() + 10)
    caixa = pygame.Surface(
        (largura_caixa, quantidade.get_height() + 6),
        pygame.SRCALPHA,
    )
    caixa.fill((0, 0, 0, 195))
    posicao = (x - espaco - largura_caixa, y_pocao + 8)
    superficie.blit(caixa, posicao)
    superficie.blit(quantidade, (posicao[0] + 5, posicao[1] + 3))


#NEW: Exibe mensagens sobre um painel escuro semitransparente.
def desenhar_caixa_mensagem(superficie, fonte, texto, y, cor=(255, 255, 255)):
    """Desenha uma mensagem em painel escuro semitransparente."""
    imagem = fonte.render(texto, False, cor)
    largura = min(imagem.get_width() + 24, LARGURA - 24)
    altura = imagem.get_height() + 16
    x = (LARGURA - largura) // 2
    painel = pygame.Surface((largura, altura), pygame.SRCALPHA)
    painel.fill((0, 0, 0, 175))
    superficie.blit(painel, (x, y))
    superficie.blit(imagem, (x + 12, y + 8))


def desenhar_acoes_menu(superficie, fonte):
    """Mostra os controles de gameplay no canto inferior esquerdo do menu."""
    acoes = (
        ("Mover", "WASD / setas"),
        ("Atacar", "Espaço / J"),
        ("Usar poção", "H"),
        ("Entrar no portal", "E"),
        ("Atirar", "Mouse esquerdo"),
        ("Tela cheia", "F11"),
    )
    titulo = "Ações do jogador"
    linhas = [f"{acao}: {tecla}" for acao, tecla in acoes]
    largura = max(fonte.size(texto)[0] for texto in (titulo, *linhas)) + 24
    altura_linha = fonte.get_linesize()
    altura = altura_linha * (len(linhas) + 1) + 20
    x = 16
    y = ALTURA - altura - 16

    painel = pygame.Surface((largura, altura), pygame.SRCALPHA)
    painel.fill((0, 0, 0, 170))
    superficie.blit(painel, (x, y))
    superficie.blit(
        fonte.render(titulo, True, (255, 235, 120)),
        (x + 12, y + 8),
    )
    for indice, linha in enumerate(linhas, start=1):
        superficie.blit(
            fonte.render(linha, True, (255, 255, 255)),
            (x + 12, y + 8 + altura_linha * indice),
        )


def desenhar_vidas(superficie, coracao, coracao_perdido, vidas):
    x_inicial = int(superficie.get_width() * 0.9) - 50
    for indice in range(JOGADOR_VIDAS):
        imagem = coracao if indice < vidas else coracao_perdido
        superficie.blit(imagem, (x_inicial + 32 * indice, 75))


def desenhar_barra_boss(superficie, fonte, sala):
    """Barra de vida do chefe embaixo da tela, com marcas nas trocas de fase."""
    boss = sala.boss
    if boss is None or not boss.vivo:
        return

    largura, altura = 360, 14
    x = (LARGURA - largura) // 2
    y = ALTURA - 40
    desenhar_texto(superficie, fonte, f"CHEFE  -  fase {boss.fase}/3", LARGURA // 2, y - 24)

    pygame.draw.rect(superficie, (30, 0, 0), (x, y, largura, altura))
    largura_vida = round(largura * max(0, boss.vida) / boss.VIDA)
    pygame.draw.rect(superficie, (210, 50, 60), (x, y, largura_vida, altura))
    pygame.draw.rect(superficie, (255, 255, 255), (x, y, largura, altura), 2)
    for terco in (1, 2):
        marca = x + largura * terco // 3
        pygame.draw.line(superficie, (255, 255, 255), (marca, y), (marca, y + altura), 2)


def portal_ao_alcance(sala, jogador):
    """True quando o jogador está perto de um portal ativo."""
    return bool(
        sala.portal
        and sala.portal.ativo
        and jogador.rect.colliderect(sala.portal.rect.inflate(24, 24))
    )


def main():
    # --- Inicialização ---
    pygame.init()
    tela = pygame.display.set_mode((LARGURA, ALTURA))
    #NEW: Pré-carrega os quadros antes da luta para evitar travada ao derrotar o chefe.
    carregar_spritesheet(
        "ramm.png",
        MEMORIA_COLUNAS,
        MEMORIA_LINHAS,
        MEMORIA_ESCALA,
    )
    tocar_musica(MUSICA_INTRO)
    pygame.display.set_caption("RAMargedom")
    relogio = pygame.time.Clock()
    fonte = pygame.font.Font(None, 28)
    #NEW: Fonte pixelada e ícones locais usados no HUD.
    fonte_hud = pygame.font.Font(
        str(PASTA.parent / "fonts" / "PressStart2P-Regular.ttf"),
        12,
    )
    icones = {
        "espada": carregar_icone("espada.png", ESPADA_COLUNAS, ESPADA_LINHAS),
        "arma": carregar_icone("sprite_arma.png"),
        "chave": carregar_icone(CHAVE_IMAGEM),
        "pocao": carregar_icone("pocao_cura.png", POCAO_COLUNAS, POCAO_LINHAS),
    }
    tamanho_coracao = (24, 22)
    coracao = pygame.transform.scale(
        pygame.image.load(str(PASTA / "coracao.png")).convert_alpha(),
        tamanho_coracao,
    )
    coracao_perdido = pygame.transform.scale(
        pygame.image.load(str(PASTA / "coracao_perdido.png")).convert_alpha(),
        tamanho_coracao,
    )

    # O jogo é desenhado no canvas; a transição decide como ele vai para a tela.
    canvas = pygame.Surface((LARGURA, ALTURA))

    # Cenas da animação final.
    nomes_cenas = (
        "cenafinal1.png",
        "cenafinal2.png",
        "cenafinal3.png",
        "cenafinal4.png",
    )
    nomes_cenas_iniciais = (
        "cenainicial1.png",
        "cenainicial2.png",
        "cenainicial3.png",
        "cenainicial4.png",
        "cenainicial5.png",
    )

    imagens_cena_inicial = []

    for nome in nomes_cenas_iniciais:
        imagem = pygame.image.load(
            str(PASTA / nome)
        ).convert()

        imagem = pygame.transform.scale(
            imagem, (LARGURA, ALTURA)
        )

        imagens_cena_inicial.append(imagem)

    imagens_cena_final = []

    for nome in nomes_cenas:
        imagem = pygame.image.load(str(PASTA / nome)).convert()
        imagem = pygame.transform.scale(imagem, (LARGURA, ALTURA))
        imagens_cena_final.append(imagem)

    #MENU

    fundo_menu = pygame.image.load(
        str(PASTA/"menu.png")
    ).convert()
    fundo_menu = pygame.transform.scale(fundo_menu, (LARGURA, ALTURA))

    botao_jogar = pygame.Rect(320, 285, 160, 45)
    botao_sair = pygame.Rect(330, 340, 140, 45)

    # Superficies semitransparentes usadas para destacar os botoes no hover.
    brilho_jogar = pygame.Surface(botao_jogar.size, pygame.SRCALPHA)
    brilho_jogar.fill((255, 255, 255, 50))
    brilho_sair = pygame.Surface(botao_sair.size, pygame.SRCALPHA)
    brilho_sair.fill((255, 255, 255, 50))

    menu_ativo = True

    salas = criar_salas()
    sala = salas[1]
    jogador = Jogador(12 * TILE, 15 * TILE)
    transicao = Transicao()
    debug = Debug()

    mensagem = ""
    timer_mensagem = 0.0
    timer_nome_sala = 2.0
    timer_dica = 3.0 if sala.dica else 0.0
    # Controle da animação final.
    cena_final = False
    tempo_cena_final = 0.0
    indice_cena_final = 0

    rodando = True

    while rodando and menu_ativo:
            relogio.tick(FPS)
            pos_mouse = pygame.mouse.get_pos()
    
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    rodando = False
                elif evento.type == pygame.KEYDOWN and evento.key == pygame.K_F11:
                    tela = alternar_tela_cheia()
                elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                    if botao_jogar.collidepoint(evento.pos):
                        menu_ativo = False
                    elif botao_sair.collidepoint(evento.pos):
                        rodando = False
    
            tela.blit(fundo_menu, (0, 0))

            # Desenha o brilho sobre o fundo quando o mouse esta sobre cada botao.
            if botao_jogar.collidepoint(pos_mouse):
                tela.blit(brilho_jogar, botao_jogar.topleft)
            if botao_sair.collidepoint(pos_mouse):
                tela.blit(brilho_sair, botao_sair.topleft)

            desenhar_acoes_menu(tela, fonte)
            pygame.display.flip()

        # --- Cena inicial ---
    tempo_cena_inicial = 0.0

    while rodando and tempo_cena_inicial < 15.0:
        dt = min(relogio.tick(FPS) / 1000, DT_MAXIMO)
        tempo_cena_inicial += dt

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                rodando = False

            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_F11:
                    tela = alternar_tela_cheia()

        if not rodando:
            break

        indice_cena = min(int(tempo_cena_inicial // 3), 4)

        tela.blit(
            imagens_cena_inicial[indice_cena],
            (0, 0)
        )

        pygame.display.flip()

    if rodando:
        tocar_musica(MUSICA_PADRAO)

    while rodando:
        # dt é o tempo do frame em segundos; usar dt deixa o movimento
        # e a animação consistentes mesmo se o FPS variar.
        # DT_MAXIMO evita que uma travada faça o jogador/boss atravessar paredes.
        dt = min(relogio.tick(FPS) / 1000, DT_MAXIMO)
        entrar_portal = False

        # --- 1. EVENTOS ---
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                rodando = False
            elif evento.type == pygame.KEYDOWN and evento.key == pygame.K_F11:
                tela = alternar_tela_cheia()
            elif (
                not cena_final
                and evento.type == pygame.KEYDOWN
                and not debug.tratar_tecla(evento.key, sala, jogador)
            ):
                if evento.key == TECLA_ENTRAR_PORTAL:
                    entrar_portal = True
                jogador.tratar_evento(evento)

        # --- CENA FINAL ---
        if cena_final:
            tempo_cena_final += dt
            indice_cena_final = int(tempo_cena_final // 5)

            # As quatro imagens terminaram: retornar ao menu.
            if indice_cena_final >= 4:
                cena_final = False
                menu_ativo = True

                while rodando and menu_ativo:
                    relogio.tick(FPS)
                    pos_mouse = pygame.mouse.get_pos()

                    for evento in pygame.event.get():
                        if evento.type == pygame.QUIT:
                            rodando = False

                        elif evento.type == pygame.KEYDOWN and evento.key == pygame.K_F11:
                            tela = alternar_tela_cheia()

                        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                            if botao_jogar.collidepoint(evento.pos):
                                menu_ativo = False
                            elif botao_sair.collidepoint(evento.pos):
                                rodando = False

                    tela.blit(fundo_menu, (0, 0))

                    if botao_jogar.collidepoint(pos_mouse):
                        tela.blit(brilho_jogar, botao_jogar.topleft)

                    if botao_sair.collidepoint(pos_mouse):
                        tela.blit(brilho_sair, botao_sair.topleft)

                    desenhar_acoes_menu(tela, fonte)
                    pygame.display.flip()

                if not rodando:
                    break

                # Prepara uma nova partida.
                salas = criar_salas()
                sala = salas[1]
                jogador = Jogador(12 * TILE, 15 * TILE)
                transicao = Transicao()
                debug = Debug()

                mensagem = ""
                timer_mensagem = 0.0
                timer_nome_sala = 2.0
                timer_dica = 3.0 if sala.dica else 0.0

                tocar_musica(MUSICA_PADRAO)
                continue

            # Exibe a imagem correspondente durante cinco segundos.
            tela.blit(imagens_cena_final[indice_cena_final], (0, 0))
            pygame.display.flip()
            continue

        # Limpa teclas de movimento que já foram soltas.
        jogador.atualizar_teclas(pygame.key.get_pressed())

        # --- 2. MOVIMENTO E REGRAS ---
        # O portal continua animado durante a transição; o resto fica pausado.
        if sala.portal:
            sala.portal.atualizar(dt)

        if not transicao.ativa:
            jogador.atualizar(dt, sala)

            # Coleta de itens por colisão com o jogador.
            ##H: Registra itens permanentes no inventário.
            for item in sala.itens:
                if not item.coletado and jogador.rect.colliderect(item.rect):
                    item.coletar()

                    if item.tipo == "espada":
                        # Na sala 1, pegar a espada ativa o portal.
                        jogador.adicionar_item("espada")
                        sala.portal.ativo = True
                        mensagem = "A espada abriu um portal!"
                        timer_mensagem = 4.0

                    ##H: Uma poção fixa é guardada, sem curar na coleta.
                    elif item.tipo == "pocao":
                        jogador.adicionar_item("pocao")

                    elif item.tipo == "chave":
                        jogador.adicionar_item("chave")
                        mensagem = "Voce pegou a chave de fenda!"
                        timer_mensagem = 4.0

            # Arma ganha do chefe: segurar o botão esquerdo mira no cursor.
            ##H: A arma é consultada no inventário.
            if jogador.inventario["arma"] > 0 and pygame.mouse.get_pressed()[0]:
                tiro = jogador.atirar(pygame.mouse.get_pos())
                if tiro:
                    sala.tiros_jogador.append(tiro)

            # Inimigos, tiros, corações e portal da sala.
            aviso = sala.atualizar(dt, jogador)
            if aviso:
                mensagem = aviso
                timer_mensagem = 4.0

            # Perdeu todas as vidas: a sala recomeça (o boss volta na mesma fase).
            if jogador.vidas <= 0:
                sala.reiniciar()
                jogador.renascer(sala)
                mensagem = "Voce caiu! Tente de novo."
                timer_mensagem = 3.0

            # Entrada nos portais.
            if entrar_portal and portal_ao_alcance(sala, jogador):
                sala.tiros_jogador.clear()

                if sala.id == 5:
                    # O portal final inicia a sequência de encerramento.
                    cena_final = True
                    tempo_cena_final = 0.0
                    indice_cena_final = 0
                    pygame.mixer.music.stop()

                else:
                    # Os demais portais continuam funcionando normalmente.
                    transicao.iniciar(sala.portal.destino)
        else:
            # Durante a transição o gameplay pausa e só o efeito é atualizado.
            if transicao.atualizar(dt):
                # No pico da pixelização a troca de sala não é visível.
                sala = salas[transicao.sala_destino]
                jogador.posicionar_na_entrada(sala)
                #NEW: Mostra o nome e a dica da sala apenas por alguns segundos.
                timer_nome_sala = 2.0
                timer_dica = 3.0 if sala.dica and not sala.limpa else 0.0
                if sala.id == 4:
                    tocar_musica(MUSICA_BOSS2)
                elif sala.boss:
                    tocar_musica(MUSICA_BOSS)
                else:
                    tocar_musica(MUSICA_PADRAO)

        if timer_mensagem > 0:
            timer_mensagem -= dt
        if not transicao.ativa:
            if timer_nome_sala > 0:
                timer_nome_sala -= dt
            if timer_dica > 0:
                timer_dica -= dt

        # --- 3. RENDERIZAÇÃO ---
        # Desenha sala, jogador, debug e HUD nessa ordem.
        sala.desenhar(canvas)
        jogador.desenhar(canvas)
        debug.desenhar(canvas, fonte, jogador, sala, relogio, dt, transicao)
        desenhar_coletaveis(canvas, fonte_hud, jogador, icones)
        if timer_nome_sala > 0:
            #NEW: O nome da sala aparece em um painel e some após a entrada.
            desenhar_caixa_mensagem(
                canvas, fonte_hud, sala.nome, 8, (255, 235, 120)
            )
        desenhar_vidas(canvas, coracao, coracao_perdido, jogador.vidas)
        desenhar_barra_boss(canvas, fonte_hud, sala)

        if timer_mensagem > 0:
            desenhar_caixa_mensagem(
                canvas, fonte_hud, mensagem, ALTURA - 96, (255, 235, 120)
            )
        else:
            pedestal = next(
                (
                    item
                    for item in sala.itens
                    if item.tipo == "espada" and not item.coletado
                ),
                None,
            )
            perto_do_pedestal = bool(
                pedestal
                and jogador.rect.colliderect(pedestal.rect.inflate(120, 120))
            )
            if perto_do_pedestal:
                #NEW: A dica do pedestal só aparece quando o jogador se aproxima.
                desenhar_caixa_mensagem(
                    canvas,
                    fonte_hud,
                    "Pegue a espada no pedestal",
                    ALTURA - 96,
                )
            elif sala.dica and not sala.limpa and timer_dica > 0:
                desenhar_caixa_mensagem(
                    canvas, fonte_hud, sala.dica, ALTURA - 96
                )

        if not transicao.ativa and portal_ao_alcance(sala, jogador):
            desenhar_caixa_mensagem(
                canvas,
                fonte_hud,
                "Pressione E para entrar no portal",
                ALTURA - 140,
                (170, 230, 255),
            )

        # A transição faz o blit final do canvas na tela.
        transicao.desenhar(canvas, tela)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
