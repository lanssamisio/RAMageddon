import pygame

pygame.init()

tela = pygame.display.set_mode((800, 600))
pygame.display.set_caption("Teste - Entrada Boss 1")

relogio = pygame.time.Clock()

# Carrega a spritesheet
folha = pygame.image.load(
    "assets/images/boss_entrada.png"
).convert_alpha()

# Lê as coordenadas do TXT
quadros = []

with open("assets/images/boss_entrada.txt", encoding="utf-8-sig") as arquivo:
    for linha in arquivo:
        linha = linha.strip()

        if linha:
            nome, x, y, largura, altura = linha.rsplit(",", 4)

            retangulo = pygame.Rect(
                int(x), int(y), int(largura), int(altura)
            )

            quadro = folha.subsurface(retangulo).copy()
            quadros.append(quadro)

# Controle da animação
indice = 0
tempo = 0
rodando = True

while rodando:

    dt = relogio.tick(60) / 1000
    tempo += dt

    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            rodando = False

    # Avança a animação a cada 0,125 segundos
    if tempo >= 0.18:
        indice = (indice + 1) % len(quadros)
        tempo = 0

    tela.fill((30, 30, 40))

    # Desenha o frame atual no centro
    imagem = quadros[indice]
    posicao = imagem.get_rect(center=(400, 300))

    tela.blit(imagem, posicao)

    pygame.display.flip()

pygame.quit()