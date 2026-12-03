"""Movimento com colisão contra as tiles sólidas da sala (jogador e inimigos)."""


def mover(rect, posicao, dx, dy, sala):
    """Move em X e depois em Y, corrigindo o Rect a cada contato.

    `posicao` (Vector2 com float) e `rect` ficam sincronizados.
    Devolve (bateu_x, bateu_y).
    """
    bateu_x = bateu_y = False

    posicao.x += dx
    rect.x = round(posicao.x)
    for tile in sala.tiles_solidos_perto(rect):
        if rect.colliderect(tile):
            if dx > 0:
                rect.right = tile.left
                bateu_x = True
            elif dx < 0:
                rect.left = tile.right
                bateu_x = True
            posicao.x = rect.x

    posicao.y += dy
    rect.y = round(posicao.y)
    for tile in sala.tiles_solidos_perto(rect):
        if rect.colliderect(tile):
            if dy > 0:
                rect.bottom = tile.top
                bateu_y = True
            elif dy < 0:
                rect.top = tile.bottom
                bateu_y = True
            posicao.y = rect.y

    return bateu_x, bateu_y
