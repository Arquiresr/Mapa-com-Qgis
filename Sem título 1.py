import processing
from qgis.core import QgsProject, QgsRasterLayer

raster = iface.activeLayer()

if raster is None or not isinstance(raster, QgsRasterLayer):
    print("Selecione uma camada raster (MDE) no painel Camadas antes de rodar.")
else:
    utm_mde = processing.run(
        "native:warp",
        {
            "INPUT": raster,
            "TARGET_CRS": "EPSG:31983",
            "RESAMPLING": 1,  # 1 = Bilinear
            "OUTPUT": "memory:mde_utm23s",
        },
    )["OUTPUT"]

    hillshade = processing.run(
        "native:hillshade",
        {
            "INPUT": utm_mde,
            "BAND": 1,
            "Z_FACTOR": 1.5,
            "AZIMUTH": 315,
            "ALTITUDE": 45,
            "OUTPUT": "memory:hillshade_utm23s",
        },
    )["OUTPUT"]

    QgsProject.instance().addMapLayers([utm_mde, hillshade])
    print("Pronto! Criadas: mde_utm23s e hillshade_utm23s.")
