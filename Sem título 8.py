import csv
import shutil
import tempfile
from pathlib import Path
import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions()

PASTA_PENDRIVE = Path("/run/media/familia/SUPER_SHANDAO/Nova Pasta")
MDE_PATH = PASTA_PENDRIVE / "mde_rmsp.tif"
GPKG_ORIGEM = PASTA_PENDRIVE / "rmsp_ferro_mineracao.gpkg"
CAMADA_MIN = "mineracao_utm23s"
CSV_TMP = Path("/tmp/mineracao_altimetria.csv")

ds_gpkg = ogr.GetDriverByName("GPKG").Open(str(GPKG_ORIGEM), 0)
if ds_gpkg is None:
    raise RuntimeError(f"Falha ao abrir GPKG: {GPKG_ORIGEM}")

lyr = ds_gpkg.GetLayerByName(CAMADA_MIN)
if lyr is None:
    raise RuntimeError(f"Camada ausente no GPKG: {CAMADA_MIN}")

mde_ds = gdal.Open(str(MDE_PATH), gdal.GA_ReadOnly)
if mde_ds is None:
    raise RuntimeError(f"Falha ao abrir MDE: {MDE_PATH}")

band = mde_ds.GetRasterBand(1)
nodata = band.GetNoDataValue()
mde_srs = osr.SpatialReference()
mde_srs.ImportFromWkt(mde_ds.GetProjection())

lyr_srs = lyr.GetSpatialRef()
tx = None
if lyr_srs and mde_ds.GetProjection() and not lyr_srs.IsSame(mde_srs):
    tx = osr.CoordinateTransformation(lyr_srs, mde_srs)

campos = [f.GetName() for f in lyr.schema]
linhas = []

mem_drv = ogr.GetDriverByName("Memory")

for feat in lyr:
    geom = feat.GetGeometryRef()
    row = {c: feat.GetField(c) for c in campos}

    if geom is None or geom.IsEmpty():
        row.update({"alt_media_m": "", "alt_min_m": "", "alt_max_m": "", "n_pixels": 0})
        linhas.append(row)
        continue

    g_copy = geom.Clone()
    if tx is not None:
        g_copy.Transform(tx)

    with tempfile.NamedTemporaryFile(suffix=".gpkg", dir="/tmp", delete=True) as tmp_vec:
        # Usa GMemory / /vsimem para evitar disco extra
        vsi_path = f"/vsimem/poly_{feat.GetFID()}.shp"
        shp_drv = ogr.GetDriverByName("ESRI Shapefile")
        mem_ds = shp_drv.CreateDataSource(vsi_path)
        mem_lyr = mem_ds.CreateLayer("poly", mde_srs, geom.GetGeometryType())
        defn = mem_lyr.GetLayerDefn()
        out_feat = ogr.Feature(defn)
        out_feat.SetGeometry(g_copy)
        mem_lyr.CreateFeature(out_feat)
        mem_ds = None

        warp_opts = gdal.WarpOptions(
            format="MEM",
            cutlineDSName=vsi_path,
            cropToCutline=True,
            dstNodata=np.nan,
        )
        rec = gdal.Warp("", mde_ds, options=warp_opts)
        shp_drv.DeleteDataSource(vsi_path)

        if rec is None:
            row.update({"alt_media_m": "", "alt_min_m": "", "alt_max_m": "", "n_pixels": 0})
            linhas.append(row)
            continue

        arr = rec.GetRasterBand(1).ReadAsArray().astype("float64")
        rec = None

        if nodata is not None:
            arr[arr == nodata] = np.nan

        validos = arr[~np.isnan(arr)]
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
print(f"CSV gerado com {len(linhas)} feições em {PASTA_PENDRIVE / CSV_TMP.name}")
