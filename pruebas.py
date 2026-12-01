import importlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit


RAIZ = Path(__file__).resolve().parent
DESTINOS = (
    ("norte", "norte.test", None),
    ("sur", "sur.test", 8443),
)
IDENTIFICADORES = (
    ("dos palabras", "dos%20palabras"),
    ("café 雪", "caf%C3%A9%20%E9%9B%AA"),
    ("/a/b/", "%2Fa%2Fb%2F"),
    ("%2F?#", "%252F%3F%23"),
    (".", "%2E"),
    ("..", "%2E%2E"),
)


class PruebasCatalogo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporal = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporal.cleanup)
        raiz = Path(temporal.name)
        shutil.copytree(RAIZ / "base", raiz / "base")
        for anterior, variante, parche in (
            ("base", "variante_a", "A.diff"),
            ("variante_a", "variante_b", "B.diff"),
        ):
            destino = raiz / variante
            shutil.copytree(raiz / anterior, destino)
            subprocess.run(
                ["git", "apply", str(RAIZ / parche)], cwd=destino, check=True
            )
        sys.path.insert(0, str(raiz))
        cls.addClassCleanup(sys.path.remove, str(raiz))
        cls.base, cls.a, cls.b = (
            importlib.import_module(f"{nombre}.cliente")
            for nombre in ("base", "variante_a", "variante_b")
        )

    def comprobar_solicitud(self, solicitud, host, puerto, ruta):
        url = urlsplit(solicitud.url)
        self.assertEqual(
            (url.scheme, url.hostname, url.port, url.path, url.query, url.fragment),
            ("https", host, puerto, ruta, "", ""),
        )
        self.assertEqual(solicitud.metodo, "GET")
        self.assertEqual(solicitud.cabeceras, (("Accept", "application/json"),))
        self.assertIsNone(solicitud.cuerpo)
        return url

    def test_listado_en_cada_destino(self):
        for modulo in (self.base, self.a, self.b):
            for clave, host, puerto in DESTINOS:
                with self.subTest(version=modulo.__name__, clave=clave):
                    transporte = modulo.TransporteSimulado()
                    respuesta = modulo.Cliente(transporte).listar(clave)
                    self.assertEqual(respuesta, {"productos": []})
                    solicitud, = transporte.solicitudes
                    self.comprobar_solicitud(solicitud, host, puerto, "/productos")

    def test_identificador_como_un_segmento(self):
        for modulo in (self.a, self.b):
            for clave, host, puerto in DESTINOS:
                for identificador, segmento in IDENTIFICADORES:
                    with self.subTest(version=modulo.__name__, clave=clave,
                                      identificador=identificador):
                        transporte = modulo.TransporteSimulado()
                        modulo.Cliente(transporte).buscar(clave, identificador)
                        solicitud, = transporte.solicitudes
                        url = self.comprobar_solicitud(
                            solicitud, host, puerto, f"/productos/{segmento}"
                        )
                        _, _, capturado = url.path.split("/")
                        self.assertEqual(unquote(capturado, errors="strict"),
                                         identificador)

    def test_solicitudes_equivalentes(self):
        for clave, _, _ in DESTINOS:
            with self.subTest(clave=clave):
                capturas = []
                for modulo in (self.a, self.b):
                    transporte = modulo.TransporteSimulado()
                    cliente = modulo.Cliente(transporte)
                    cliente.listar(clave)
                    for identificador, _ in IDENTIFICADORES:
                        cliente.buscar(clave, identificador)
                    capturas.append([
                        (s.metodo, s.url, s.cabeceras, s.cuerpo)
                        for s in transporte.solicitudes
                    ])
                self.assertEqual(*capturas)

    def test_clave_desconocida_sin_llamadas(self):
        for modulo in (self.base, self.a, self.b):
            with self.subTest(version=modulo.__name__):
                transporte = modulo.TransporteSimulado()
                cliente = modulo.Cliente(transporte)
                with self.assertRaises(KeyError):
                    cliente.listar("desconocido")
                self.assertEqual(transporte.solicitudes, [])
                if modulo is not self.base:
                    with self.assertRaises(KeyError):
                        cliente.buscar("desconocido", "a/b")
                    self.assertEqual(transporte.solicitudes, [])

    def test_identificador_vacio_sin_llamadas(self):
        for modulo in (self.a, self.b):
            with self.subTest(version=modulo.__name__):
                transporte = modulo.TransporteSimulado()
                with self.assertRaises(ValueError):
                    modulo.Cliente(transporte).buscar("norte", "")
                self.assertEqual(transporte.solicitudes, [])

    def test_control_defensivo_sin_llamadas(self):
        for modulo in (self.base, self.a, self.b):
            for url in (
                "https://externo.test/productos",
                "http://norte.test/productos",
                "https://sur.test:8444/productos",
            ):
                with self.subTest(version=modulo.__name__, url=url):
                    transporte = modulo.TransporteSimulado()
                    solicitud = modulo.Solicitud("GET", url)
                    with self.assertRaisesRegex(ValueError, "Origen fuera del catálogo"):
                        modulo.comprobar_destino(solicitud)
                        transporte.enviar(solicitud)
                    self.assertEqual(transporte.solicitudes, [])


if __name__ == "__main__":
    unittest.main()
