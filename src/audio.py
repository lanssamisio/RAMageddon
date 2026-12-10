from pathlib import Path

import pygame

# A raiz do projeto fica duas pastas acima deste arquivo.
ROOT_DIR = Path(__file__).resolve().parent.parent

# Pasta dos arquivos de áudio.
AUDIO_DIR = ROOT_DIR / "assets" / "audio"

_musica_atual = None


def tocar_musica(nome_arquivo, volume=0.2):
    """Carrega e toca uma música em loop infinito, sem reiniciar a mesma faixa."""
    global _musica_atual
    if _musica_atual == nome_arquivo:
        return

    if not pygame.mixer.get_init():
        pygame.mixer.init()

    caminho = AUDIO_DIR / nome_arquivo
    if not caminho.exists():
        return

    pygame.mixer.music.load(caminho)
    pygame.mixer.music.set_volume(volume)
    pygame.mixer.music.play(loops=-1)
    _musica_atual = nome_arquivo
