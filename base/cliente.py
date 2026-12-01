from dataclasses import dataclass
from types import MappingProxyType
from urllib.parse import urlsplit


ORIGENES = MappingProxyType({
    "norte": "https://norte.test",
    "sur": "https://sur.test:8443",
})


@dataclass(frozen=True)
class Solicitud:
    metodo: str
    url: str
    cabeceras: tuple[tuple[str, str], ...] = ()
    cuerpo: bytes | None = None


class TransporteSimulado:
    def __init__(self):
        self.solicitudes = []

    def enviar(self, solicitud):
        self.solicitudes.append(solicitud)
        return {"productos": []}


def comprobar_destino(solicitud):
    destino = urlsplit(solicitud.url)
    origen = f"{destino.scheme}://{destino.netloc}"
    if origen not in ORIGENES.values():
        raise ValueError("Origen fuera del catálogo")


class Cliente:
    def __init__(self, transporte):
        self._transporte = transporte

    def listar(self, clave):
        return self._consultar(f"{ORIGENES[clave]}/productos")

    def _consultar(self, url):
        solicitud = Solicitud("GET", url, (("Accept", "application/json"),))
        comprobar_destino(solicitud)
        return self._transporte.enviar(solicitud)
