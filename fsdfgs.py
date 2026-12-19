import processing
from qgis.core import QgsProject

projeto = QgsProject.instance()

def camada_por_nome(parcial):
    parcial = parcial.lower()
    for lyr in projeto.mapLayers().values():
        if parcial in lyr.name().lower():
            return lyr
    return None

buffer_lyr = camada_por_nome("buffer_900m")
trilhos_lyr = camada_por_nome("trilhos_utm23s") or iface.activeLayer()
# Ajuste o termo abaixo para bater com o nome da sua camada (ex.: "quarry", "sigmine", "anm")
mineracao_lyr = camada_por_nome("quarry") or camada_por_nome("miner") or camada_por_nome("sigmine")

if not buffer_lyr or not mineracao_lyr:
    print("Confira os nomes no painel Camadas: preciso de 'buffer_500m' e da camada de mineração.")
else:
    # 1. Garante mineração em EPSG:31983
    min_utm = processing.run(
        "native:reprojectlayer",
        {
            "INPUT": mineracao_lyr,
            "TARGET_CRS": "EPSG:31983",
            "OUTPUT": "memory:mineracao_utm23s",
        },
    )["OUTPUT"]

    # 2. Áreas de mineração INTEIRAS que tocam/estão no buffer de 500 m
    min_no_buffer = processing.run(
        "native:extractbylocation",
        {
            "INPUT": min_utm,
            "PREDICATE": [0],  # 0 = intersects
            "INTERSECT": buffer_lyr,
            "OUTPUT": "memory:mineracao_dentro_500m",
        },
    )["OUTPUT"]

    # 3. Recorte exato da interseção (útil para calcular área em m²/ha)
    inter_min_buf = processing.run(
        "native:intersection",
        {
            "INPUT": min_utm,
            "OVERLAY": buffer_lyr,
            "INPUT_FIELDS": [],
            "OVERLAY_FIELDS": [],
            "OVERLAY_FIELDS_PREFIX": "buf_",
            "OUTPUT": "memory:intersecao_mineracao_buffer",
        },
    )["OUTPUT"]

    camadas_novas = [min_utm, min_no_buffer, inter_min_buf]

    # 4. Trechos de trilhos que cruzam áreas de mineração
    if trilhos_lyr:
        trilhos_no_min = processing.run(
            "native:intersection",
            {
                "INPUT": trilhos_lyr,
                "OVERLAY": min_utm,
                "INPUT_FIELDS": [],
                "OVERLAY_FIELDS": [],
                "OVERLAY_FIELDS_PREFIX": "min_",
                "OUTPUT": "memory:trilhos_em_mineracao",
            },
        )["OUTPUT"]
        camadas_novas.append(trilhos_no_min)

    projeto.addMapLayers(camadas_novas)
    print(
        f"Concluído | Mineração no buffer (feições): {min_no_buffer.featureCount()} | "
        f"Recortes: {inter_min_buf.featureCount()}"
    )
