"""GTFS-Realtime (vehicle-positions) da SMTR: posições dos ônibus agora.

O feed é um arquivo protobuf (formato binário do Google). Em vez de instalar a biblioteca oficial,
lemos só os campos que usamos com um decodificador pequeno (`campos`), seguindo a especificação
em https://gtfs.org/realtime/reference/. Cada ônibus vira um registro com a mesma cara do GPS do
replay (`id_veiculo, servico, latitude, longitude, datetime, shape_id`), e o resto do sistema
(limpeza, previsão, rotas) não muda.

Linha (`servico`): o feed traz `route_id` (ex.: O0636AAA0A). Traduzimos para o número da linha
(636) pela tabela `routes.txt` do GTFS estático. O traçado (`shape_id`) vem do `trip_id` quando ele
existe no GTFS estático; senão fica vazio e o modo ao vivo deduz o traçado pela posição (`infere_shape`).
"""
import csv, datetime as dt, io, json, os, struct, urllib.request, zipfile

from app.config import DATA_DIR

URL = os.getenv("GTFS_RT_URL", "https://dados.mobilidade.rio/gtfs/realtime/onibus/vehicle-positions")
URL_ESTATICO = os.getenv("GTFS_ESTATICO_URL", "https://dados.mobilidade.rio/gtfs/schedule")
LINHAS = os.path.join(os.path.dirname(__file__), "..", "..", "modelo", "linhas-por-route-id.json")   # routes.txt do GTFS do desafio
CACHE = os.path.join(DATA_DIR, "aovivo")   # último feed baixado e o GTFS estático atual, guardados localmente


# ---------- decodificador mínimo de protobuf ----------

def _varint(b, i):
    n = s = 0
    while True:
        c = b[i]; i += 1; n |= (c & 0x7F) << s; s += 7
        if c < 0x80: return n, i


def campos(b):
    """{número do campo: [valores]} de uma mensagem protobuf. Texto e submensagens ficam em bytes."""
    out, i = {}, 0
    while i < len(b):
        chave, i = _varint(b, i); num, tipo = chave >> 3, chave & 7
        if tipo == 0: v, i = _varint(b, i)
        elif tipo == 1: v = struct.unpack_from("<d", b, i)[0]; i += 8
        elif tipo == 2: n, i = _varint(b, i); v = bytes(b[i:i + n]); i += n
        elif tipo == 5: v = struct.unpack_from("<f", b, i)[0]; i += 4
        else: raise ValueError(f"tipo protobuf {tipo} desconhecido")
        out.setdefault(num, []).append(v)
    return out


def _um(c, n, padrao=None): return c[n][0] if n in c else padrao
def _texto(c, n): return _um(c, n, b"").decode("utf-8", "replace")


def veiculos(dados):
    """(horário do feed em epoch, [{id_veiculo, route_id, trip_id, latitude, longitude, timestamp}]) do vehicle-positions."""
    msg = campos(dados)
    feito = _um(campos(_um(msg, 1, b"")), 3, 0)                       # FeedHeader.timestamp
    out = []
    for ent in msg.get(2, []):                                        # FeedMessage.entity
        e = campos(ent)
        if 4 not in e: continue                                       # FeedEntity.vehicle
        v = campos(e[4][0])
        trip, pos, desc = (campos(_um(v, n, b"")) for n in (1, 2, 8))  # TripDescriptor, Position, VehicleDescriptor
        if 1 not in pos or 2 not in pos: continue
        ident = _texto(desc, 1) or _texto(desc, 2) or _texto(e, 1)    # id, senão label, senão id da entidade
        out.append({"id_veiculo": ident, "route_id": _texto(trip, 5), "trip_id": _texto(trip, 1),
                    "latitude": round(pos[1][0], 6), "longitude": round(pos[2][0], 6),
                    "timestamp": _um(v, 5, 0) or feito})
    return feito, out


# ---------- linha e traçado pelo GTFS estático ----------

class Tradutor:
    """route_id -> linha e trip_id -> shape_id. Começa com o routes.txt do desafio (versionado) e,
    se conseguir baixar o GTFS estático atual da SMTR uma vez, completa com ele."""

    def __init__(self):
        with open(LINHAS, encoding="utf-8") as f: self.linha = json.load(f)
        self.shape = {}   # trip_id -> shape_id
        self.estatico = None   # texto com a situação do GTFS estático atual

    def carrega_estatico(self):
        """Baixa (ou reaproveita do disco, se tiver menos de 1 dia) o GTFS estático atual. Uma requisição só."""
        caminho = os.path.join(CACHE, "gtfs-estatico.zip")
        try:
            if not os.path.exists(caminho) or dt.datetime.now().timestamp() - os.path.getmtime(caminho) > 86400:
                os.makedirs(CACHE, exist_ok=True)
                with urllib.request.urlopen(URL_ESTATICO, timeout=120) as r: dados = r.read()
                with open(caminho + ".tmp", "wb") as f: f.write(dados)
                os.replace(caminho + ".tmp", caminho)
            z = zipfile.ZipFile(caminho)
            rd = lambda n: csv.DictReader(io.TextIOWrapper(z.open(n), "utf-8-sig"))
            linha = {r["route_id"]: r["route_short_name"] for r in rd("routes.txt")}
            shape = {r["trip_id"]: r.get("shape_id", "") for r in rd("trips.txt")}
            self.linha = {**self.linha, **linha}; self.shape = shape
            self.estatico = f"GTFS estático atual carregado: {len(linha)} linhas, {len(shape)} viagens"
        except Exception as e:
            self.estatico = f"GTFS estático atual indisponível ({type(e).__name__}); usando o do desafio"
        print("ao vivo:", self.estatico)

    def registro(self, v):
        """Registro no formato do GPS do replay."""
        quando = dt.datetime.fromtimestamp(v["timestamp"], dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return {"id_veiculo": v["id_veiculo"], "servico": self.linha.get(v["route_id"], ""),
                "latitude": v["latitude"], "longitude": v["longitude"], "datetime": quando,
                "route_id": v["route_id"], "trip_id": v["trip_id"], "shape_id": self.shape.get(v["trip_id"], "")}


def baixa():
    """Bytes do feed agora. Guarda a última cópia em disco (pedido da organização: salvar localmente)."""
    req = urllib.request.Request(URL, headers={"User-Agent": "no-ponto-builders-day"})
    with urllib.request.urlopen(req, timeout=30) as r: dados = r.read()
    try:
        os.makedirs(CACHE, exist_ok=True)
        with open(os.path.join(CACHE, "vehicle-positions.pb"), "wb") as f: f.write(dados)
    except OSError: pass
    return dados
