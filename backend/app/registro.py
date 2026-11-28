"""Registro de eventos, triagens e decisões humanas (auditoria).

Sempre grava em arquivo (uma linha JSON por registro em DATA_DIR/registro/). Com SUPABASE_URL e
SUPABASE_SERVICE_ROLE_KEY no ambiente, também grava no Supabase (D-001, tabelas em migrations/) e, ao subir,
lê de lá, então nada se perde num novo deploy do Railway. Se o Supabase falhar, o arquivo continua valendo.
"""
import json
import os
import threading
import urllib.error
import urllib.request

from app.config import DATA_DIR

# Colunas exatas dos CSVs de entrega; triagens vão inteiras num jsonb.
COLUNAS = {
    "eventos": ["id_evento", "detectado_em", "tipo", "servico", "id_veiculo", "stop_id", "descricao", "evidencia",
                "confianca", "modelo_detector"],
    "decisoes": ["id_evento", "avaliado_em", "modelo_triagem", "confianca_triagem", "recomendacao", "texto_sugerido",
                 "justificativa", "decisao_humana", "operador", "decidido_em", "texto_final"],
}


class Supabase:
    """PostgREST com a service role. Só existe no backend (docs/seguranca-lgpd.md)."""
    def __init__(self, url, chave): self.url, self.chave = url.rstrip("/") + "/rest/v1/", chave

    def _chama(self, metodo, caminho, corpo=None):
        req = urllib.request.Request(self.url + caminho, method=metodo, data=None if corpo is None else json.dumps(corpo).encode(),
                                     headers={"apikey": self.chave, "Authorization": f"Bearer {self.chave}", "Content-Type": "application/json",
                                              "Prefer": "resolution=merge-duplicates,return=minimal"})
        with urllib.request.urlopen(req, timeout=10) as r:
            dados = r.read()
            return json.loads(dados) if dados else None

    def ler(self, nome):
        # O Supabase devolve no máximo 1000 linhas por consulta: lê em páginas até acabar.
        linhas, pagina = [], 1000
        while True:
            parte = self._chama("GET", f"{nome}?select=*&order=id_evento&limit={pagina}&offset={len(linhas)}") or []
            linhas += parte
            if len(parte) < pagina: break
        if nome == "triagens": return [l["dados"] for l in linhas]
        return [{k: ("" if v is None else v) for k, v in l.items()} for l in linhas]

    def gravar(self, nome, item):
        if nome == "triagens": linha = {"id_evento": item["id_evento"], "dados": item}
        else: linha = {k: (None if item.get(k) in ("", None) else item[k]) for k in COLUNAS[nome]}
        self._chama("POST", nome, linha)   # upsert pela chave id_evento


class Registro:
    def __init__(self, pasta: str | None = None):
        url, chave = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        self.banco = Supabase(url, chave) if url and chave and pasta is None else None   # testes passam pasta: só arquivo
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
        if self.banco:
            try: return self.banco.ler(nome)
            except (urllib.error.URLError, TimeoutError, KeyError) as e: print(f"Supabase indisponível ao ler {nome}, usando o arquivo:", repr(e))
        if not os.path.exists(self._arquivo(nome)): return []
        with open(self._arquivo(nome), encoding="utf-8") as f:
            return [json.loads(linha) for linha in f if linha.strip()]

    def _gravar(self, nome, destino, item):
        with self._trava:
            destino[item["id_evento"]] = item
            with open(self._arquivo(nome), "a", encoding="utf-8") as f:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")   # a última linha de cada id vale
        if self.banco:
            try: self.banco.gravar(nome, item)
            except (urllib.error.URLError, TimeoutError) as e: print(f"falha ao gravar {nome} no Supabase (ficou no arquivo):", repr(e))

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
