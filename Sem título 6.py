import csv
import shutil
from pathlib import Path
import numpy as np
import rasterio
from rasterio.mask import mask
from osgeo import ogr, osr

PASTA_PENDRIVE = Path("/run/media/familia/SUPER_SHANDAO/Nova Pasta")
MDE_PATH = PASTA_PENDRIVE / "mde_rmsp.tif"
GPKG_ORIGEM = PASTA_PENDRIVE / "rmsp_ferro_mineracao.gpkg"
CAMADA_MIN = "mineracao_utm23s"
CSV_TMP = Path("/tmp/mineracao_altimetria.csv")

drv = ogr.GetDriverByName("GPKG")
ds = drv.Open(str(GPKG_ORIGEM), 0)
if ds is None:
    raise RuntimeError(f"Não consegui abrir {GPKG_ORIGEM}")

lyr = ds.GetLayerByName(CAMADA_MIN)
if lyr is None:
    raise RuntimeError(f"Camada {CAMADA_MIN} não encontrada no GPKG")

lyr_srs = lyr.GetSpatialRef()
campos = [f.GetName() for f in lyr.schema]

linhas = []
with rasterio.open(MDE_PATH) as src:
    nodata = src.nodata
    src_wkt = src.crs.to_wkt() if src.crs else None

    coord_tx = None
    if lyr_srs and src_wkt:
        dst_srs = osr.SpatialReference()
        dst_srs.ImportFromWkt(src_wkt)
        if not lyr_srs.IsSame(dst_srs):
            coord_tx = osr.CoordinateTransformation(lyr_srs, dst_srs)

    for feat in lyr:
        geom = feat.GetGeometryRef()
        row = {c: feat.GetField(c) for c in campos}

        if geom is None or geom.IsEmpty():
            row.update({"alt_media_m": "", "alt_min_m": "", "alt_max_m": "", "n_pixels": 0})
            linhas.append(row)
            continue

        g_copy = geom.Clone()
        if coord_tx is not None:
            g_copy.Transform(coord_tx)

        geojson_geom = __import__("json").loads(g_copy.ExportToJson())
        try:
            recorte, _ = mask(src, [geojson_geom], crop=True, filled=True)
        except ValueError:
            row.update({"alt_media_m": "", "alt_min_m": "", "alt_max_m": "", "n_pixels": 0})
            linhas.append(row)
            continue

        banda = recorte[0].astype("float64")
        if nodata is not None:
            banda[banda == nodata] = np.nan

        validos = banda[~np.isnan(banda)]
        if validos.size == 0:
            row.update({"alt_media_m": "", "alt_min_m": "", "alt_max_m": "", "n_pixels": 0})
        else:
            row.update({
                "alt_media_m": round(float(validos.mean()), 2),
                "alt_min_m": round(float(validos.min()), 2),
                "alt_max_m": round(float(validos.max()), 2),
                "n_pixels": int(validos.size),
            })
        linhas.append(row)

with CSV_TMP.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=campos + ["alt_media_m", "alt_min_m", "alt_max_m", "n_pixels"])
    writer.writeheader()
    writer.writerows(linhas)

shutil.copy2(CSV_TMP, PASTA_PENDRIVE / CSV_TMP.name)
print(f"CSV salvo com {len(linhas)} registros em {PASTA_PENDRIVE / CSV_TMP.name}")
