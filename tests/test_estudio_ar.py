"""Estudio de Argentina (RADAR_PAIS=ar): ciudades y carpetas propias, sin tocar lo de EEUU."""
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def cargar(monkeypatch, pais):
    if pais:
        monkeypatch.setenv("RADAR_PAIS", pais)
    else:
        monkeypatch.delenv("RADAR_PAIS", raising=False)
    import estudio
    return importlib.reload(estudio)


def test_argentina_usa_sus_ciudades_y_carpetas(monkeypatch):
    e = cargar(monkeypatch, "ar")
    assert set(e.CIUDADES) == {"caba", "cordoba", "rosario"}
    assert e.CRUDO.parts[-2:] == ("datos_ar", "crudo") and e.RESULTADOS.name == "resultados_ar"
    assert e.EMAILS.parent.name == "datos_ar"
    assert e.entrada_apify("caba")["locationQuery"].endswith("Argentina")
    assert e.entrada_apify("caba")["maxCrawledPlacesPerSearch"] == e.C.NEGOCIOS_POR_BUSQUEDA_AR


def test_sin_variable_sigue_siendo_eeuu(monkeypatch):
    e = cargar(monkeypatch, None)
    assert "caba" not in e.CIUDADES and "houston" in e.CIUDADES
    assert e.CRUDO.parts[-2:] == ("datos", "crudo") and e.RESULTADOS.name == "resultados"


def test_costo_argentina(monkeypatch):
    e = cargar(monkeypatch, "ar")
    total = e.costo_ciudad() * len(e.CIUDADES)
    assert total < 4.0                                   # unos USD 3,60 en el peor caso
    cargar(monkeypatch, None)


class ApiFalsa:
    def __init__(self, libre):
        self.libre, self.corridas = libre, []

    def credito(self):
        return 5.0 - self.libre, 5.0

    def arrancar(self, actor, entrada, tope):
        assert tope <= self.libre + 1e-9
        self.libre -= tope
        self.corridas.append(entrada["locationQuery"])
        return {"id": f"r{len(self.corridas)}"}

    def esperar(self, rid, al_avanzar=None, cada=15):
        return {"status": "SUCCEEDED", "defaultDatasetId": "d", "finishedAt": "2026-12-02T03:00:00Z"}

    def items(self, did):
        return [{"searchString": "plumber", "title": "X"}]


def test_reparte_las_ciudades_entre_cuentas(monkeypatch, tmp_path):
    """Con 2,98 en la primera cuenta y 1,50 en la segunda, entran las 3 ciudades (1,32 cada una)."""
    e = cargar(monkeypatch, "ar")
    monkeypatch.setattr(e, "CRUDO", tmp_path / "crudo")
    monkeypatch.setattr(e, "ESTADO", tmp_path / "corridas.json")
    a, b = ApiFalsa(2.98), ApiFalsa(1.50)
    apis = iter([a, b])
    monkeypatch.setattr(e, "cuentas_apify", lambda: e.Cuentas(["t1", "t2"], fabrica=lambda t: next(apis),
                                                              avisar=lambda m: None))
    e.cmd_descargar(confirmar=False)
    assert len(a.corridas) == 2 and len(b.corridas) == 1
    assert sorted(p.name for p in (tmp_path / "crudo").iterdir()) == ["caba.json", "cordoba.json", "rosario.json"]
    cargar(monkeypatch, None)
