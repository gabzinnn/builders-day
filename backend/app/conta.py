"""Conta do passageiro: consentimento, preferências e rotina (trajetos com dias e horário).

Opcional: o passageiro continua podendo usar tudo sem conta. Quem cria conta dá consentimento explícito,
pode ver e apagar os dados a qualquer momento ("apagar minha conta" apaga a linha e o login do Auth).
Com SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY grava no Supabase (migrations/002); sem eles, em arquivo (testes e local).
"""
import datetime as dt
import json
import os
import threading
import urllib.error
import urllib.parse
import urllib.request

from app.config import DATA_DIR


class ContaIndisponivel(Exception):
    """O banco das contas não respondeu (ex.: migração 002 não aplicada ou Supabase fora do ar). Vira 503 com o motivo."""


def _agora(): return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Contas:
    def __init__(self, pasta: str | None = None):
        url, chave = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        self.url, self.chave = (url.rstrip("/"), chave) if url and chave and pasta is None else (None, None)
        self.pasta = pasta or os.path.join(DATA_DIR, "contas")
        os.makedirs(self.pasta, exist_ok=True)
        self._trava = threading.Lock()

    # --- Supabase (PostgREST e Auth admin, com a service role; só no backend) ---
    def _pedido(self, metodo, caminho, corpo=None, prefer="return=representation"):
        req = urllib.request.Request(self.url + caminho, method=metodo, data=None if corpo is None else json.dumps(corpo).encode(),
                                     headers={"apikey": self.chave, "Authorization": f"Bearer {self.chave}",
                                              "Content-Type": "application/json", "Prefer": prefer})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                dados = r.read()
                return json.loads(dados) if dados else None
        except urllib.error.HTTPError as e:
            print("contas: Supabase falhou:", repr(e)[:300])
            # Sem a tabela (migração 002 não aplicada) o PostgREST responde 404: diz o que fazer em vez de um 500 mudo.
            if e.code == 404 and caminho.startswith("/rest/"):
                raise ContaIndisponivel("A tabela de contas não existe no banco. Aplique backend/migrations/002_conta_passageiro.sql no Supabase.") from e
            raise ContaIndisponivel(f"O banco de contas recusou o pedido (HTTP {e.code}).") from e
        except (urllib.error.URLError, TimeoutError) as e:
            print("contas: Supabase falhou:", repr(e)[:300])
            raise ContaIndisponivel("Não foi possível falar com o banco de contas agora.") from e

    def _filtro(self, user_id): return "/rest/v1/contas_passageiro?user_id=eq." + urllib.parse.quote(user_id)

    # --- arquivo ---
    def _arquivo(self, user_id): return os.path.join(self.pasta, f"{user_id}.json")

    def ler(self, user_id: str) -> dict | None:
        if self.url:
            linhas = self._pedido("GET", self._filtro(user_id) + "&select=*") or []
            return linhas[0] if linhas else None
        if not os.path.exists(self._arquivo(user_id)): return None
        with open(self._arquivo(user_id), encoding="utf-8") as f: return json.load(f)

    def salvar(self, user_id: str, **campos) -> dict:
        atual = self.ler(user_id) or {}
        linha = {"user_id": user_id, "preferencias": {}, "rotinas": []} | atual | campos | {"atualizado_em": _agora()}
        if self.url:
            self._pedido("POST", "/rest/v1/contas_passageiro?on_conflict=user_id", linha,
                         prefer="resolution=merge-duplicates,return=minimal")
        else:
            with self._trava, open(self._arquivo(user_id), "w", encoding="utf-8") as f: json.dump(linha, f, ensure_ascii=False)
        return linha

    def todas(self) -> list[dict]:
        """Todas as contas com consentimento (para os avisos da agenda, só no backend)."""
        if self.url:
            return self._pedido("GET", "/rest/v1/contas_passageiro?select=user_id,rotinas&consentido_em=not.is.null") or []
        contas = []
        for nome in os.listdir(self.pasta):
            if nome.endswith(".json"):
                with open(os.path.join(self.pasta, nome), encoding="utf-8") as f: contas.append(json.load(f))
        return [c for c in contas if c.get("consentido_em")]

    def email(self, user_id: str) -> str | None:
        """E-mail do login, lido do Supabase Auth na hora de avisar. Não fica guardado na nossa tabela."""
        if not self.url: return None
        try: return (self._pedido("GET", "/auth/v1/admin/users/" + urllib.parse.quote(user_id)) or {}).get("email")
        except ContaIndisponivel: return None

    def apagar(self, user_id: str) -> None:
        """Apaga os dados e o login. Sem volta."""
        if self.url:
            self._pedido("DELETE", self._filtro(user_id), prefer="return=minimal")
            self._pedido("DELETE", "/auth/v1/admin/users/" + urllib.parse.quote(user_id), prefer="return=minimal")
        elif os.path.exists(self._arquivo(user_id)):
            os.remove(self._arquivo(user_id))
