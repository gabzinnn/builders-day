"""Configuração comum dos testes: nenhum teste chama roteador a pé de verdade (sem rede)."""
import pytest


@pytest.fixture(autouse=True)
def _sem_roteador_a_pe(monkeypatch):
    monkeypatch.setenv("WALK_ROUTER", "reta")
