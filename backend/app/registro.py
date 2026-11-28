"""Registro de eventos, triagens e decisões humanas (auditoria).

Versão em arquivo: uma linha JSON por registro em DATA_DIR/registro/, relida quando a API sobe.
A troca por Supabase (D-001) muda só esta classe: as rotas e a operação usam os mesmos métodos.
Limite conhecido: no Railway o disco some num novo deploy; exporte os CSVs antes (scripts/exportar_csvs.py).
"""
import json
import os
import threading

from app.config import DATA_DIR


class Registro:
    def __init__(self, pasta: str | None = None):
        self.pasta = pasta or os.path.join(DATA_DIR, "registro")
        os.makedirs(self.pasta, exist_ok=True)
        self._trava = threading.Lock()
        self.eventos: dict[str, dict] = {}
        self.triagens: dict[str, dict] = {}
        self.decisoes: dict[str, dict] = {}
        for nome, destino in (("eventos", self.eventos), ("triagens", self.triagens), ("decisoes", self.decisoes)):
            for item in self._ler(nome): destino[item["id_evento"]] = item

    def _arquivo(self, nome): return os.path.join(self.pasta, f"{nome}.jsonl")

    def _ler(self, nome):
        if not os.path.exists(self._arquivo(nome)): return []
        with open(self._arquivo(nome), encoding="utf-8") as f:
            return [json.loads(linha) for linha in f if linha.strip()]

    def _gravar(self, nome, destino, item):
        with self._trava:
            destino[item["id_evento"]] = item
            with open(self._arquivo(nome), "a", encoding="utf-8") as f:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")   # a última linha de cada id vale

    def salvar_evento(self, evento: dict): self._gravar("eventos", self.eventos, evento)
    def salvar_triagem(self, triagem: dict): self._gravar("triagens", self.triagens, triagem)
    def salvar_decisao(self, decisao: dict): self._gravar("decisoes", self.decisoes, decisao)

    def decisoes_parecidas(self, tipo: str, servico: str, k: int = 5) -> list[dict]:
        """Decisões humanas anteriores do mesmo tipo (mesma linha primeiro), SEM o nome do operador (LGPD)."""
        casos = []
        for d in self.decisoes.values():
            ev = self.eventos.get(d["id_evento"], {})
            if ev.get("tipo") != tipo: continue
            tri = self.triagens.get(d["id_evento"], {}).get("parecer") or {}
            casos.append((ev.get("servico") != servico, {
                "servico": ev.get("servico"), "descricao": ev.get("descricao"),
                "recomendacao_da_ia": tri.get("recomendacao"), "decisao_humana": d["decisao_humana"],
                "texto_final": d.get("texto_final", "")}))
        return [c for _, c in sorted(casos, key=lambda x: x[0])[:k]]
