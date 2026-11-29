import requests
import json
import pandas as pd
import openpyxl
from pathlib import Path
import numpy as np

# URLs fijas solo para los 8 medicamentos sin foto del envase en CIMA.
# Acediur: foto real. Los otros 7: imagen con nombre, dosis y aviso de sustitución.
FOTOS_ALTERNATIVAS = {
    ("59288", "663361"): "https://es.alfasigma.com/wp-content/uploads/2022/03/Acediur-30-cpr.jpg",
    ("60597", "693734"): "https://placehold.co/600x400/png?text=ACETENSIL+PLUS%5Cn20+mg+%2F+12%2C5+mg%5CnFoto+no+disponible",
    ("65104", "934570"): "https://placehold.co/600x400/png?text=ACOVIL%5Cn10+mg%5CnFoto+no+disponible",
    ("59564", "772681"): "https://placehold.co/600x400/png?text=ACOVIL%5Cn2%2C5+mg%5CnFoto+no+disponible",
    ("59562", "772665"): "https://placehold.co/600x400/png?text=ACOVIL%5Cn5+mg%5CnFoto+no+disponible",
    ("65463", "999739"): "https://placehold.co/600x400/png?text=AMLODIPINO+ARISTO%5Cn10+mg%5CnFoto+no+disponible",
    ("65462", "999738"): "https://placehold.co/600x400/png?text=AMLODIPINO+ARISTO%5Cn5+mg%5CnFoto+no+disponible",
    ("81645", "714330"): "https://placehold.co/600x400/png?text=AMLODIPINO+AUROVITAS%5Cn10+mg%5CnFoto+no+disponible",
}

# --- Obtención de lista medicamentos ---

# url a la que queremos acceder
url_ficha_tecnica = "https://cima.aemps.es/cima/rest/buscarEnFichaTecnica?pagina=1"

# settings del payload para obtener los nregistro de los medicamentos asociados a nuestra enfermedad
payload = json.dumps([
  {
    "seccion": "4.1",
    "texto": "Hipertensión",
    "contiene": 1
  }
])

headers = {
  'Content-Type': 'application/json'
}

response = requests.request(
    "POST",
    url_ficha_tecnica,
    headers=headers,
    data=payload
)

lista_medicamentos = response.json()

nregistros = []
for resultado in lista_medicamentos["resultados"]:
    nregistros.append(resultado["nregistro"])

# --- Obtención de lista de características de los medicamentos ---
medicamentos = []
for nregistro in nregistros:

    # Con el nregistro accedemos a las caracteristicas del medicamento
    url_medicamento = f"https://cima.aemps.es/cima/rest/medicamento?nregistro={nregistro}"

    response = requests.request("GET", url_medicamento)
    medicamento = response.json()

    # Primer Código Nacional disponible
    presentaciones = medicamento.get("presentaciones", [])
    cn = presentaciones[0].get("cn") if presentaciones else None

    # Vías de administración
    vias = [
        via.get("nombre")
        for via in medicamento.get("viasAdministracion", [])
    ]

    # URL HTML de la ficha técnica
    url_html_ficha = None

    for doc in medicamento.get("docs", []):
        if doc.get("tipo") == 1:
            url_html_ficha = doc.get("urlHtml")
            break

    # Foto de materiales de CIMA; URL fija solo si falta.
    url_foto_materiales = None
    for foto in medicamento.get("fotos") or []:
        if "material" in (foto.get("tipo") or "").lower() and foto.get("url"):
            url_foto_materiales = foto["url"]
            break

    if not url_foto_materiales:
        url_foto_materiales = FOTOS_ALTERNATIVAS.get((str(nregistro), str(cn)))

    datos = {
        "nregistro": medicamento.get("nregistro"),
        "nombre": medicamento.get("nombre"),
        "pactivos": medicamento.get("pactivos"),
        "labtitular": medicamento.get("labtitular"),
        "labcomercializador": medicamento.get("labcomercializador"),

        "cn": cn,

        "dosis": medicamento.get("dosis"),

        "forma_farmaceutica_simplificada":
            medicamento.get("formaFarmaceuticaSimplificada", {}).get("nombre"),

        "estado_aut":
            medicamento.get("estado", {}).get("aut"),

        "estado_rev":
            (medicamento.get("estado") or {}).get("rev", np.nan),

        "vias_administracion": vias,

        "comercializado": int(medicamento.get("comerc", False)),
        "requiere_receta": int(medicamento.get("receta", False)),
        "generico": int(medicamento.get("generico", False)),
        "afecta_conduccion": int(medicamento.get("conduc", False)),
        "triangulo_negro": int(medicamento.get("triangulo", False)),
        "medicamento_huerfano": int(medicamento.get("huerfano", False)),
        "biosimilar": int(medicamento.get("biosimilar", False)),

        "url_html_ficha_tecnica": url_html_ficha,
        "url_foto_materiales": url_foto_materiales,

        "num_registros_atc":
            len(medicamento.get("atcs", [])),

        "num_principios_activos":
            len(medicamento.get("principiosActivos", [])),

        "num_excipientes":
            len(medicamento.get("excipientes", []))
    }

    medicamentos.append(datos)


df = pd.DataFrame(medicamentos)

# Convertir las fechas de milisegundos Unix al formato dia, mes y ano.
for columna in ["estado_aut", "estado_rev"]:
    df[columna] = pd.to_datetime(
        df[columna], unit="ms", errors="coerce"
    ).dt.strftime("%d/%m/%y")

print(df)

# Ejecutar desde la raíz del proyecto
output_path = Path("data/raw/medicamentos.xlsx")
output_path.parent.mkdir(parents=True, exist_ok=True)
df.to_excel(output_path, index=False)


   
