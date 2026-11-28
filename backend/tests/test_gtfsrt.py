"""GTFS-realtime: o decodificador de protobuf feito à mão e o nosso feed Trip Updates.

Tudo em memória: montamos os bytes com `codifica` (ou à mão) e lemos de volta com `campos`.
Nenhum teste baixa o feed da SMTR.
"""
import struct

import pytest

from app.previsao import gtfsrt


def test_codifica_e_le_de_volta_inteiros_textos_e_submensagens():
    """`campos` é o inverso de `codifica`: o que entra sai igual, inclusive mensagem dentro de mensagem."""
    dados = gtfsrt.codifica([(1, 300), (2, "linha 636"), (3, [(1, "V1"), (2, 7)])])
    msg = gtfsrt.campos(dados)
    assert msg[1] == [300]
    assert msg[2] == [b"linha 636"]
    assert gtfsrt.campos(msg[3][0]) == {1: [b"V1"], 2: [7]}


def test_varint_grande_ocupa_varios_bytes():
    """Um horário em epoch (> 2^28) precisa de 5 bytes de varint e volta sem perder nada."""
    epoch = 1_764_340_200
    assert gtfsrt.campos(gtfsrt.codifica([(3, epoch)])) == {3: [epoch]}


def test_campo_repetido_vira_lista():
    """Campos repetidos (ex.: várias entidades no feed) ficam todos, na ordem."""
    assert gtfsrt.campos(gtfsrt.codifica([(2, "a"), (2, "b")]))[2] == [b"a", b"b"]


def test_valor_vazio_nao_entra_no_protobuf():
    """None é pulado: a viagem sem route_id conhecido não gera campo vazio."""
    assert gtfsrt.codifica([(1, None), (2, 5)]) == gtfsrt.codifica([(2, 5)])


def test_le_double_e_float_da_posicao():
    """Latitude/longitude chegam como float de 32 bits (tipo 5); o decodificador também aceita double (tipo 1)."""
    dados = bytes([1 << 3 | 5]) + struct.pack("<f", -22.9) + bytes([2 << 3 | 1]) + struct.pack("<d", -43.2)
    msg = gtfsrt.campos(dados)
    assert msg[1][0] == pytest.approx(-22.9, abs=1e-5)
    assert msg[2][0] == -43.2


def test_tipo_de_campo_desconhecido_da_erro_claro():
    """Feed corrompido não passa em silêncio."""
    with pytest.raises(ValueError, match="desconhecido"):
        gtfsrt.campos(bytes([1 << 3 | 3]))


def _feed_um_onibus(lat, lon, *, com_posicao=True):
    """vehicle-positions com um ônibus V9 da route O0636AAA0A, no formato oficial do GTFS-realtime."""
    pos = bytes([1 << 3 | 5]) + struct.pack("<f", lat) + bytes([2 << 3 | 5]) + struct.pack("<f", lon)
    veiculo = [(1, [(1, "T1"), (5, "O0636AAA0A")]), (8, [(1, "V9")]), (5, 1000)]
    corpo_v = gtfsrt.codifica(veiculo) + (bytes([2 << 3 | 2, len(pos)]) + pos if com_posicao else b"")
    entidade = gtfsrt.codifica([(1, "e1")]) + bytes([4 << 3 | 2, len(corpo_v)]) + corpo_v
    return gtfsrt.codifica([(1, [(1, "2.0"), (3, 999)])]) + bytes([2 << 3 | 2, len(entidade)]) + entidade


def test_veiculos_extrai_id_linha_e_posicao():
    """Cada ônibus do feed vira um dicionário simples, com o horário da posição."""
    feito, lista = gtfsrt.veiculos(_feed_um_onibus(-22.9, -43.2))
    assert feito == 999
    assert lista == [{"id_veiculo": "V9", "route_id": "O0636AAA0A", "trip_id": "T1",
                      "latitude": pytest.approx(-22.9, abs=1e-5), "longitude": pytest.approx(-43.2, abs=1e-5), "timestamp": 1000}]


def test_onibus_sem_posicao_fica_de_fora():
    """Sem latitude e longitude não dá para prever: o veículo é ignorado."""
    assert gtfsrt.veiculos(_feed_um_onibus(0, 0, com_posicao=False))[1] == []


def test_tradutor_poe_o_registro_no_formato_do_replay():
    """route_id vira o número da linha e o horário vira ISO em UTC, igual ao GPS do replay."""
    tradutor = gtfsrt.Tradutor()
    tradutor.linha, tradutor.shape = {"O0636AAA0A": "636"}, {"T1": "S1"}
    registro = tradutor.registro({"id_veiculo": "V9", "route_id": "O0636AAA0A", "trip_id": "T1",
                                  "latitude": -22.9, "longitude": -43.2, "timestamp": 0})
    assert registro["servico"] == "636" and registro["shape_id"] == "S1"
    assert registro["datetime"] == "1970-01-01T00:00:00Z"


def test_trip_updates_vazio_ainda_e_um_feed_valido():
    """Sem ônibus, o feed tem só o cabeçalho (versão 2.0, FULL_DATASET e horário)."""
    msg = gtfsrt.campos(gtfsrt.trip_updates([], 1234, {}))
    assert 2 not in msg
    assert gtfsrt.campos(msg[1][0]) == {1: [b"2.0"], 2: [0], 3: [1234]}
