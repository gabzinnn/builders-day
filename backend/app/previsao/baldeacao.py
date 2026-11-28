"""Rotas com troca de linha. A busca está em app/previsao/planejador.py; aqui ficam a função que o Bora chama e o índice
de veículos por traçado."""
import bisect
import collections

from app.previsao.modelo import JANELA_POSICAO


def veiculos_por_shape(p, T):
    """{shape_id: [id_veiculo]} pelo último GPS disponível em T (mesma regra do instante). Reaproveitado por ~10 s."""
    chave = int(T // 10)
    guardado = getattr(p, "_por_shape", None)
    if guardado and guardado[0] == chave: return guardado[1]
    out = collections.defaultdict(list)
    for v, regs in p.gps.items():
        i = bisect.bisect_left(regs, (T,)) - 1
        while i >= 0 and regs[i][4] >= T: i -= 1
        if i < 0 or T - regs[i][0] > JANELA_POSICAO: continue
        out[regs[i][3]].append(v)
    p._por_shape = (chave, out)
    return out


def planejar_com_troca(p, origem, destino, T, limite=6):
    """Só as rotas com pelo menos uma troca, da melhor para a pior (mesmo ranking de /previsao/rotas)."""
    from app.previsao.planejador import planejar_rotas
    return [r for r in planejar_rotas(p, origem, destino, T, limite + 8) if r["trocas"] >= 1][:limite]
