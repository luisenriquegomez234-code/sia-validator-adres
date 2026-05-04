import pandas as pd
import json

file1 = r"c:\Equipo de Trabajo\Datos\Proyectos\Workspaces\Modelo_SIA\sia-validator\documentacion\Plantilla_FUR_Primera_Vez.xlsx"
file2 = r"c:\Equipo de Trabajo\Datos\Proyectos\Workspaces\Modelo_SIA\sia-validator\documentacion\Plantilla_FUR_SERVICIOS.xlsx"

try:
    df1 = pd.read_excel(file1, nrows=0)
    cols1 = list(df1.columns)
except Exception as e:
    cols1 = str(e)

try:
    df2 = pd.read_excel(file2, nrows=0)
    cols2 = list(df2.columns)
except Exception as e:
    cols2 = str(e)

print(json.dumps({"Plantilla_FUR_Primera_Vez": cols1, "Plantilla_FUR_SERVICIOS": cols2}, indent=4))
