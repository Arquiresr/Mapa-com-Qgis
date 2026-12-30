import shutil
from pathlib import Path
import geopandas as gpd
import numpy as np
import rasterio
from rasterio.mask import mask

PASTA_PENDRIVE = Path("/run/media/familia/SUPER_SHANDAO/Nova Pasta")
MDE_PATH = PASTA_PENDRIVE / "mde_rmsp.tif"
GPKG_ORIGEM = PASTA_PENDRIVE / "rmsp_ferro_mineracao.gpkg"
CAMADA_MIN = "mineracao_utm23s"  # ou "inter_mineracao_500m"

SAIDA_TMP_GPKG = Path("/tmp/mineracao_altimetria.gpkg")
SAIDA_TMP_CSV = Path("/tmp/mineracao_altimetria.csv")

mineracao = gpd.read_file(GPKG_ORIGEM, layer=CAMADA_MIN)

with rasterio.open(MDE_PATH) as src:
    if mineracao.crs != src.crs:
        mineracao = mineracao.to_crs(src.crs)

    nodata = src.nodata
    medias = []
    minimos = []
    maximos = []
    pixels_validos = []

    for geom in mineracao.geometry:
        if geom is None or geom.is_empty:
            medias.append(np.nan)
            minimos.append(np.nan)
            maximos.append(np.nan)
            pixels_validos.append(0)
            continue

        try:
            recorte, _ = mask(src, [geom], crop=True, filled=True)
        except ValueError:
            # Polígono fora da extensão do MDE
            medias.append(np.nan)
            minimos.append(np.nan)
            maximos.append(np.nan)
            pixels_validos.append(0)
            continue

        banda = recorte[0].astype("float64")
        if nodata is not None:
            banda[banda == nodata] = np.nan

        validos = banda[~np.isnan(banda)]
        if validos.size == 0:
            medias.append(np.nan)
            minimos.append(np.nan)
            maximos.append(np.nan)
            pixels_validos.append(0)
        else:
            medias.append(float(validos.mean()))
            minimos.append(float(validos.min()))
            maximos.append(float(validos.max()))
            pixels_validos.append(int(validos.size))

mineracao["alt_media_m"] = medias
mineracao["alt_min_m"] = minimos
mineracao["alt_max_m"] = maximos
mineracao["n_pixels"] = pixels_validos

# Salva primeiro em /tmp para evitar falhas de escrita no pendrive
if SAIDA_TMP_GPKG.exists():
    SAIDA_TMP_GPKG.unlink()

mineracao.to_file(SAIDA_TMP_GPKG, layer="mineracao_altimetria", driver="GPKG")
mineracao.drop(columns="geometry").to_csv(SAIDA_TMP_CSV, index=False)

shutil.copy2(SAIDA_TMP_GPKG, PASTA_PENDRIVE / SAIDA_TMP_GPKG.name)
shutil.copy2(SAIDA_TMP_CSV, PASTA_PENDRIVE / SAIDA_TMP_CSV.name)

print(
    f"Processados: {len(mineracao)} | "
    f"Com cobertura MDE: {(mineracao['n_pixels'] > 0).sum()} | "
    f"Altitude média geral: {mineracao['alt_media_m'].mean():.1f} m"
)
