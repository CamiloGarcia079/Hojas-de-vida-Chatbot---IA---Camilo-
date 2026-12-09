"""El comando para n8n: devuelve JSON y un código de salida claro. No llama al modelo real."""
import json

import analizar_cli
from conftest import EJEMPLOS, analisis_valido
from models.cv_model import AnalisisCV
from models.errores import ErrorEvaluacion

CV = str(EJEMPLOS / "cv_ejemplo_laura_mendez.pdf")
PUESTO = str(EJEMPLOS / "puesto_backend_junior.txt")


def _falso(analisis):
    def evaluar(texto_cv, puesto, modelos, clave=None):
        return AnalisisCV(**analisis), modelos[0], []
    return evaluar


def test_imprime_el_json_del_analisis(monkeypatch, capsys):
    monkeypatch.setattr(analizar_cli, "evaluar_con_respaldo", _falso(analisis_valido(porcentaje_ajuste=82)))
    assert analizar_cli.main([CV, PUESTO, "--modelo", "modelo-de-prueba"]) == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["ok"] is True
    assert salida["modelo"] == "modelo-de-prueba"
    assert salida["analisis"]["porcentaje_ajuste"] == 82
    assert salida["evaluacion_principal"] == "Excelente"
    assert salida["recomendacion_final"] == "Candidato recomendado"


def test_un_error_del_modelo_sale_como_json_y_codigo_1(monkeypatch, capsys):
    def falla(*_, **__):
        raise ErrorEvaluacion("Ningún modelo respondió.")
    monkeypatch.setattr(analizar_cli, "evaluar_con_respaldo", falla)
    assert analizar_cli.main([CV, PUESTO, "--modelo", "x"]) == 1
    salida = json.loads(capsys.readouterr().out)
    assert salida == {"ok": False, "error": "Ningún modelo respondió."}


def test_un_archivo_que_no_existe_sale_como_json_y_codigo_1(capsys):
    assert analizar_cli.main(["no_existe.pdf", PUESTO, "--modelo", "x"]) == 1
    assert json.loads(capsys.readouterr().out)["ok"] is False
