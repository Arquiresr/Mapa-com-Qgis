import csv
import shutil
from pathlib import Path
from osgeo import ogr, osr

ogr.UseExceptions()

PASTA_PENDRIVE = Path("/run/media/familia/SUPER_SHANDAO/Nova Pasta")
GPKG_ORIGEM = PASTA_PENDRIVE / "rmsp_ferro_mineracao.gpkg"
CSV_ALT = PASTA_PENDRIVE / "mineracao_altimetria.csv"

CAMADA_MIN = "mineracao_utm23s"
CAMADA_BUF = "buffer_500m_desativadas"  # ajuste se o nome no GPKG for outro
CRS_ALVO = "EPSG:31983"

CSV_TMP = Path("/tmp/mineracao_alt_buffer500.csv")
GPKG_TMP = Path("/tmp/rmsp_cruzamento_desativ.gpkg")

ds = ogr.GetDriverByName("GPKG").Open(str(GPKG_ORIGEM), 0)
if ds is None:
    raise RuntimeError(f"Não consegui abrir {GPKG_ORIGEM}")

lyr_min = ds.GetLayerByName(CAMADA_MIN)
lyr_buf = ds.GetLayerByName(CAMADA_BUF)
if lyr_min is None or lyr_buf is None:
    camadas_disp = [ds.GetLayerByIndex(i).GetName() for i in range(ds.GetLayerCount())]
    raise RuntimeError(f"Camada não encontrada. Disponíveis: {camadas_disp}")

srs_alvo = osr.SpatialReference()
srs_alvo.ImportFromEPSG(31983)

# Une os buffers em memória para acelerar o teste espacial em EPSG:31983
mem_drv = ogr.GetDriverByName("Memory")
buf_ds = mem_drv.CreateDataSource("buf_mem")
buf_lyr = buf_ds.CreateLayer("buf_utm", srs_alvo, ogr.wkbMultiPolygon)
buf_defn = buf_lyr.GetLayerDefn()

srs_buf = lyr_buf.GetSpatialRef()
tx_buf = osr.CoordinateTransformation(srs_buf, srs_alvo) if (srs_buf and not srs_buf.IsSame(srs_alvo)) else None

uniao_buf = None
for feat in lyr_buf:
    geom = feat.GetGeometryRef()
    if geom is None or geom.IsEmpty():
        continue
    g = geom.Clone()
    if tx_buf is not None:
        g.Transform(tx_buf)
    if not g.IsValid():
        g = g.Buffer(0)
    uniao_buf = g if uniao_buf is None else uniao_buf.Union(g)

# Lê o CSV de altitude indexando por fid (fallback para índice posicional)
alt_por_fid = {}
with CSV_ALT.open("r", encoding="utf-8", newline="") as f:
    reader = csv.DictReader(f)
    campos_csv = reader.fieldnames or []
    for idx, row in enumerate(reader):
        chave = str(row.get("fid") or row.get("FID") or idx)
        alt_por_fid[chave] = row

srs_min = lyr_min.GetSpatialRef()
tx_min = osr.CoordinateTransformation(srs_min, srs_alvo) if (srs_min and not srs_min.IsSame(srs_alvo)) else None

# Prepara GeoPackage de saída em /tmp com a flag no_buffer_500m
if GPKG_TMP.exists():
    GPKG_TMP.unlink()
out_ds = ogr.GetDriverByName("GPKG").CreateDataSource(str(GPKG_TMP))
out_lyr = out_ds.CreateLayer("mineracao_alt_buffer500", srs_alvo, ogr.wkbMultiPolygon)
for i in range(lyr_min.GetLayerDefn().GetFieldCount()):
    out_lyr.CreateField(lyr_min.GetLayerDefn().GetFieldDefn(i))
out_lyr.CreateField(ogr.FieldDefn("no_buffer_500m", ogr.OFTInteger))
out_lyr.CreateField(ogr.FieldDefn("alt_media_m", ogr.OFTReal))
out_lyr.CreateField(ogr.FieldDefn("alt_min_m", ogr.OFTReal))
out_lyr.CreateField(ogr.FieldDefn("alt_max_m", ogr.OFTReal))

linhas_saida = []
dentro_total = 0

lyr_min.ResetReading()
for feat in lyr_min:
    fid = feat.GetFID()
    geom = feat.GetGeometryRef()
    no_buf = 0

    if geom is not None and not geom.IsEmpty() and uniao_buf is not None:
        g = geom.Clone()
        if tx_min is not None:
            g.Transform(tx_min)
        if not g.IsValid():
            g = g.Buffer(0)
        if g.Intersects(uniao_buf):
            no_buf = 1
            dentro_total += 1

    base = dict(alt_por_fid.get(str(fid), {}))
    base["fid"] = fid
    base["no_buffer_500m"] = no_buf
    linhas_saida.append(base)

    out_feat = ogr.Feature(out_lyr.GetLayerDefn())
    out_feat.SetFrom(feat)
    if geom is not None and not geom.IsEmpty():
        g_out = geom.Clone()
        if tx_min is not None:
            g_out.Transform(tx_min)
        out_feat.SetGeometry(ogr.ForceToMultiPolygon(g_out))
    out_feat.SetField("no_buffer_500m", no_buf)

    for col in ("alt_media_m", "alt_min_m", "alt_max_m"):
        val = base.get(col, "")
        if val not in ("", None):
            out_feat.SetField(col, float(val))
    out_lyr.CreateFeature(out_feat)

out_ds = None
ds = None

colunas_finais = list(dict.fromkeys(campos_csv + ["fid", "no_buffer_500m"]))
with CSV_TMP.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=colunas_finais, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(linhas_saida)

shutil.copy2(CSV_TMP, PASTA_PENDRIVE / CSV_TMP.name)
shutil.copy2(GPKG_TMP, PASTA_PENDRIVE / GPKG_TMP.name)

print(f"Total: {len(linhas_saida)} | No buffer 500m (desativadas): {dentro_total}")
print("CSV:", PASTA_PENDRIVE / CSV_TMP.name)
print("GPKG:", PASTA_PENDRIVE / GPKG_TMP.name)
