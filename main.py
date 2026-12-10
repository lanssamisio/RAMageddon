"""RAMargedom - ponto de entrada. Rode com: python main.py"""

import pygame

from src.audio import tocar_musica
from src.carregador import PASTA
from src.config import (
    ALTURA,
    DT_MAXIMO,
    FPS,
    JOGADOR_VIDAS,
    LARGURA,
    MUSICA_BOSS,
    MUSICA_BOSS2,
    MUSICA_INTRO,
    MUSICA_PADRAO,
    TILE,
)
from src.debug import Debug
from src.jogador import Jogador
from src.salas import criar_salas
from src.transicao import Transicao

TECLA_ENTRAR_PORTAL = pygame.K_e


def desenhar_texto(superficie, fonte, texto, centro_x, y, cor=(255, 255, 255)):
    """Desenha texto centralizado com uma sombra simples para legibilidade."""
    sombra = fonte.render(texto, True, (0, 0, 0))
    imagem = fonte.render(texto, True, cor)
    x = centro_x - imagem.get_width() // 2
    superficie.blit(sombra, (x + 2, y + 2))
    superficie.blit(imagem, (x, y))


#NEW: O HUD mostra o estado de cada categoria do inventário.
def desenhar_coletaveis(superficie, fonte, jogador):
    inventario = jogador.inventario
    linhas = (
        f"Espada: {int(inventario['espada'] > 0)}/1",
        f"Chave de fenda: {int(inventario['chave'] > 0)}/1",
        f"Arma: {int(inventario['arma'] > 0)}/1",
        f"Poções: {inventario['pocao']}/3",
    )
    altura_linha = fonte.get_linesize()
    y = ALTURA - 10 - altura_linha * len(linhas)

    for linha in linhas:
        imagem = fonte.render(linha, True, (255, 255, 255))
        superficie.blit(imagem, (10, y))
        y += altura_linha


def desenhar_acoes_menu(superficie, fonte):
    """Mostra os controles de gameplay no canto inferior esquerdo do menu."""
    acoes = (
        ("Mover", "WASD / setas"),
        ("Atacar", "Espaço / J"),
        ("Usar poção", "H"),
        ("Entrar no portal", "E"),
        ("Atirar", "Mouse esquerdo"),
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
        superficie.blit(imagem, (x_inicial + 40 * indice, 75))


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
    tocar_musica(MUSICA_INTRO)
    pygame.display.set_caption("RAMargedom")
    relogio = pygame.time.Clock()
    fonte = pygame.font.Font(None, 28)
    fonte_grande = pygame.font.Font(None, 36)
    tamanho_coracao = (30, 27)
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

    #MENU

    fundo_menu = pygame.image.load(
        str(PASTA/"menu.png")
    ).convert()
    fundo_menu = pygame.transform.scale(fundo_menu, (LARGURA, ALTURA))

    botao_jogar = pygame.Rect(320, 285, 160, 45)
    botao_sair = pygame.Rect(330, 34, 140, 45)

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

    rodando = True

    while rodando and menu_ativo:
            relogio.tick(FPS)
            pos_mouse = pygame.mouse.get_pos()
    
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    rodando = False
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
            elif evento.type == pygame.KEYDOWN and not debug.tratar_tecla(evento.key, sala, jogador):
                if evento.key == TECLA_ENTRAR_PORTAL:
                    entrar_portal = True
                jogador.tratar_evento(evento)

        # Limpa teclas de movimento que já foram soltas.
        jogador.atualizar_teclas(pygame.key.get_pressed())

        # --- 2. MOVIMENTO E REGRAS ---
        # O portal continua animado durante a transição; o resto fica pausado.
        if sala.portal:
            sala.portal.atualizar(dt)

        if not transicao.ativa:
            jogador.atualizar(dt, sala)

            # Coleta de itens por colisão com o jogador.
            #NEW: Registra itens permanentes no inventário.
            for item in sala.itens:
                if not item.coletado and jogador.rect.colliderect(item.rect):
                    item.coletar()

                    if item.tipo == "espada":
                        # Na sala 1, pegar a espada ativa o portal.
                        jogador.adicionar_item("espada")
                        sala.portal.ativo = True
                        mensagem = "A espada abriu um portal!"
                        timer_mensagem = 4.0

                    #NEW: Uma poção fixa é guardada, sem curar na coleta.
                    elif item.tipo == "pocao":
                        jogador.adicionar_item("pocao")

                    elif item.tipo == "chave":
                        jogador.adicionar_item("chave")
                        mensagem = "Voce pegou a chave de fenda!"
                        timer_mensagem = 4.0

            # Arma ganha do chefe: segurar o botão esquerdo mira no cursor.
            #NEW: A arma é consultada no inventário.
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

            # Única forma de trocar de sala: pressionar E dentro do portal ativo.
            if entrar_portal and portal_ao_alcance(sala, jogador):
                sala.tiros_jogador.clear()
                transicao.iniciar(sala.portal.destino)
        else:
            # Durante a transição o gameplay pausa e só o efeito é atualizado.
            if transicao.atualizar(dt):
                # No pico da pixelização a troca de sala não é visível.
                sala = salas[transicao.sala_destino]
                jogador.posicionar_na_entrada(sala)
                if sala.id == 4:
                    tocar_musica(MUSICA_BOSS2)
                elif sala.boss:
                    tocar_musica(MUSICA_BOSS)
                else:
                    tocar_musica(MUSICA_PADRAO)

        if timer_mensagem > 0:
            timer_mensagem -= dt

        # --- 3. RENDERIZAÇÃO ---
        # Desenha sala, jogador, debug e HUD nessa ordem.
        sala.desenhar(canvas)
        jogador.desenhar(canvas)
        debug.desenhar(canvas, fonte, jogador, sala, relogio, dt, transicao)
        desenhar_coletaveis(canvas, fonte, jogador)
        canvas.blit(fonte.render(sala.nome, True, (255, 255, 255)), (10, 8))
        #NEW: O aviso da arma acompanha o inventário.
        if jogador.inventario["arma"] > 0:
            arma = fonte.render("Arma: orbe (mouse)", True, (120, 220, 255))
            canvas.blit(arma, (10, 30))
        desenhar_vidas(canvas, coracao, coracao_perdido, jogador.vidas)
        desenhar_barra_boss(canvas, fonte, sala)

        #NEW: A dica inicial consulta a espada no inventário.
        if sala.id == 1 and jogador.inventario["espada"] == 0:
            desenhar_texto(canvas, fonte_grande, "Pegue a espada no pedestal", LARGURA // 2, ALTURA - 90)
        elif sala.dica and not sala.limpa and timer_mensagem <= 0:
            desenhar_texto(canvas, fonte, sala.dica, LARGURA // 2, ALTURA - 90)
        if timer_mensagem > 0:
            desenhar_texto(canvas, fonte_grande, mensagem, LARGURA // 2, ALTURA - 90, (255, 235, 120))

        if not transicao.ativa and portal_ao_alcance(sala, jogador):
            desenhar_texto(
                canvas,
                fonte,
                "Pressione E para entrar no portal",
                LARGURA // 2,
                ALTURA - 120,
                (170, 230, 255),
            )

        # A transição faz o blit final do canvas na tela.
        transicao.desenhar(canvas, tela)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
