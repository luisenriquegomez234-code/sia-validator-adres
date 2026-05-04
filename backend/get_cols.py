import pandas as pd
import json

def get_mapping():
    file1 = r"c:\Equipo de Trabajo\Datos\Proyectos\Workspaces\Modelo_SIA\sia-validator\documentacion\Plantilla_FUR_Primera_Vez.xlsx"
    file2 = r"c:\Equipo de Trabajo\Datos\Proyectos\Workspaces\Modelo_SIA\sia-validator\documentacion\Plantilla_FUR_SERVICIOS.xlsx"

    try:
        df1 = pd.read_excel(file1)
        cols1 = list(df1.columns)
    except Exception as e:
        cols1 = str(e)

    try:
        df2 = pd.read_excel(file2)
        cols2 = list(df2.columns)
    except Exception as e:
        cols2 = str(e)
    
    with open("column_mapping.json", "w") as f:
        json.dumps({"FUR": cols1, "SER": cols2}, f)
        
get_mapping()
