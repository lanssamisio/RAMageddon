import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from src.boss2 import Boss2
from src.config import COLUNAS, LINHAS
from src.salas import Sala


#NEW: Utilitários para exercitar as mecânicas do chefe sem abrir a janela do jogo.
class JogadorFalso:
    def __init__(self, x=100, y=100, recebe_dano=False):
        self.rect = pygame.Rect(x, y, 24, 24)
        self.atacando = False
        self.recebe_dano = recebe_dano
        self.danos_recebidos = []

    def golpear(self, inimigos):
        pass

    def levar_dano(self, origem):
        if not self.recebe_dano:
            return False
        self.danos_recebidos.append(origem)
        return True


def criar_sala_de_teste(boss):
    sala = Sala.__new__(Sala)
    sala.inimigos = [boss]
    sala.projeteis_boss = []
    sala.tiros_jogador = []
    sala.drops = []
    sala.mapa = ["." * COLUNAS for _ in range(LINHAS)]
    sala.paredes = []
    sala.jaula = None
    sala.portal = None
    return sala


class Boss2FeaturesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1, 1))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    #NEW: Confere que cada invocação ocorre no limite correto e sem duplicação.
    def test_invocacoes_disparam_nos_limites_e_so_uma_vez(self):
        boss = Boss2(400, 300)
        boss.estado = "parado"
        sala = criar_sala_de_teste(boss)
        jogador = JogadorFalso()

        boss.levar_dano(15, (0, 0))
        sala.atualizar(0.01, jogador)
        self.assertEqual(
            ["aranha", "aranha"],
            [type(inimigo).__name__.lower() for inimigo in sala.inimigos[1:]],
        )

        boss.invulneravel = 0
        boss.estado = "parado"
        boss.levar_dano(30, (0, 0))
        sala.atualizar(0.01, jogador)
        self.assertEqual(2, sum(type(inimigo).__name__ == "Drone" for inimigo in sala.inimigos))

        boss.invulneravel = 0
        boss.estado = "parado"
        boss.levar_dano(15, (0, 0))
        sala.atualizar(0.01, jogador)
        self.assertEqual(5, sum(type(inimigo).__name__ == "Drone" for inimigo in sala.inimigos))
        self.assertEqual(5, sum(type(inimigo).__name__ == "Aranha" for inimigo in sala.inimigos))

    #NEW: Confere movimento, dano por contato e remoção ao terminar o ataque orbital.
    def test_projeteis_orbitam_e_param_quando_o_ataque_termina(self):
        boss = Boss2(400, 300)
        boss.estado = "orbitar"
        boss.timer = 10
        boss.duracao = 10
        sala = criar_sala_de_teste(boss)
        jogador = JogadorFalso(456, 288, recebe_dano=True)
        boss._ao_entrar(sala, jogador)

        self.assertEqual(6, len(sala.projeteis_boss))
        primeiro = sala.projeteis_boss[0]
        angulo_inicial = primeiro.angulo
        sala.atualizar(0.01, jogador)
        self.assertGreater(primeiro.angulo, angulo_inicial)
        self.assertEqual(1, len(jogador.danos_recebidos))

        boss.estado = "parado"
        sala.atualizar(0.01, jogador)
        self.assertEqual([], sala.projeteis_boss)


if __name__ == "__main__":
    unittest.main()
