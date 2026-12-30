import os
from qgis.core import QgsProject, QgsVectorLayer, QgsRasterLayer

pasta = "/run/media/familia/SUPER_SHANDAO/Nova Pasta"
print("Pasta existe?", os.path.exists(pasta), "| Gravável?", os.access(pasta, os.W_OK))

for lyr in QgsProject.instance().mapLayers().values():
    tipo = "VETOR" if isinstance(lyr, QgsVectorLayer) else "RASTER" if isinstance(lyr, QgsRasterLayer) else "OUTRO"
    cnt = lyr.featureCount() if isinstance(lyr, QgsVectorLayer) else "-"
    print(f"- [{tipo}] {lyr.name()} | CRS: {lyr.crs().authid()} | Feições: {cnt}")
