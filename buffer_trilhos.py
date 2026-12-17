import processing
from qgis.core import QgsProject, QgsVectorLayer

camada = iface.activeLayer()

if camada is None:
    print("Nenhuma camada selecionada. Clique na camada de trilhos no painel Camadas.")
elif not isinstance(camada, QgsVectorLayer):
    print("A camada selecionada nao e vetorial:", camada.name())
else:
    utm = processing.run(
        "native:reprojectlayer",
        {
            "INPUT": camada,
            "TARGET_CRS": "EPSG:31983",
            "OUTPUT": "memory:trilhos_utm23s",
        },
    )["OUTPUT"]

    buf = processing.run(
        "native:buffer",
        {
            "INPUT": utm,
            "DISTANCE": 500,
            "SEGMENTS": 8,
            "END_CAP_STYLE": 0,
            "JOIN_STYLE": 0,
            "MITER_LIMIT": 2,
            "DISSOLVE": False,
            "OUTPUT": "memory:buffer_500m",
        },
    )["OUTPUT"]

    QgsProject.instance().addMapLayers([utm, buf])
    print("Pronto! Criadas: trilhos_utm23s e buffer_500m (500 m).")
