"""Analiza un CV desde la terminal y escribe el resultado como JSON.

Sirve para llamar al analizador desde n8n (nodo "Execute Command"), desde un
formulario o desde cualquier script, sin abrir la interfaz de Streamlit.

Uso (desde esta carpeta):
    python analizar_cli.py cv.pdf puesto.txt
    python analizar_cli.py cv.pdf puesto.txt --modelo gemini-3.5-flash-lite

La clave se lee del .env de la raíz, igual que en la app. Si todo sale bien se
imprime el JSON y el código de salida es 0. Si algo falla se imprime
{"ok": false, "error": "..."} y el código de salida es 1; así n8n puede distinguir
los dos casos sin leer texto.
"""
import argparse
import json
import sys
from pathlib import Path

from models.criterios import evaluacion_principal, recomendacion_final
from models.errores import ErrorAnalizador
from services import modelo_llm
from services.cv_evaluator import evaluar_con_respaldo
from services.pdf_processor import extraer_texto_pdf


def analizar(ruta_cv: str, ruta_puesto: str, modelo: str | None = None) -> dict:
    """Lee el PDF y el puesto, llama al modelo y devuelve el resultado como diccionario."""
    modelo_llm.cargar_entorno()
    puesto = Path(ruta_puesto).read_text(encoding="utf-8")
    texto_cv = extraer_texto_pdf(ruta_cv)
    clave = modelo_llm.obtener_clave("google")
    modelos = [modelo] if modelo else modelo_llm.cadena_de_respaldo(
        modelo_llm.MODELOS_GEMINI_BASE[0], modelo_llm.listar_modelos("google", clave)
    )
    analisis, usado, _ = evaluar_con_respaldo(texto_cv, puesto, modelos, clave)
    porcentaje = analisis.porcentaje_ajuste
    return {
        "ok": True,
        "modelo": usado,
        "analisis": analisis.model_dump(),
        "evaluacion_principal": evaluacion_principal(porcentaje).etiqueta,
        "recomendacion_final": recomendacion_final(porcentaje)[0].etiqueta,
    }


def main(argv: list[str] | None = None) -> int:
    lector = argparse.ArgumentParser(description="Analiza un CV en PDF contra la descripción de un puesto.")
    lector.add_argument("cv", help="ruta del CV en PDF")
    lector.add_argument("puesto", help="ruta de un archivo de texto con la descripción del puesto")
    lector.add_argument("--modelo", help="nombre del modelo (por defecto, uno de Gemini con respaldo)")
    args = lector.parse_args(argv)
    try:
        resultado = analizar(args.cv, args.puesto, args.modelo)
        codigo = 0
    except (ErrorAnalizador, OSError) as exc:
        resultado, codigo = {"ok": False, "error": str(exc)}, 1
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return codigo


if __name__ == "__main__":
    sys.exit(main())
