from qgis.core import (
    QgsCategorizedSymbolRenderer,
    QgsLineSymbol,
    QgsRendererCategory,
    QgsVectorLayer,
)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor

lyr = iface.activeLayer()
if not isinstance(lyr, QgsVectorLayer):
    print("Selecione a camada de trilhos no painel Camadas.")
else:
    # Garante que não há filtro escondendo feições e que o traço fica bem visível
    lyr.setSubsetString("")
    lyr.setScaleBasedVisibility(False)

    # Descobre o primeiro campo de texto útil para colorir no mapa
    campos_texto = [
        f.name() for f in lyr.fields()
        if f.typeName().lower() in ("string", "text", "varchar", "qstring")
    ]
    campo = campos_texto[0] if campos_texto else None

    if campo:
        idx = lyr.fields().indexFromName(campo)
        valores = sorted({
            str(v) for v in lyr.uniqueValues(idx)
            if v is not None and str(v).strip() != ""
        })
        palavras_inativas = ("disused", "abandoned", "razed", "desativ", "inativ", "extint", "paralis")
        categorias = []

        for i, val in enumerate(valores[:60]):
            sim = QgsLineSymbol.createSimple({})
            if any(p in val.lower() for p in palavras_inativas):
                sim.setColor(QColor("#e63946"))
                sim.setWidth(1.6)
                sim.setPenStyle(Qt.DashLine)
            else:
                sim.setColor(QColor("#1d3557" if i % 2 == 0 else "#457b9d"))
                sim.setWidth(0.9)
            categorias.append(QgsRendererCategory(val, sim, val))

        # Categoria padrão para o restante (garante que nada suma)
        sim_padrao = QgsLineSymbol.createSimple({"color": "#2a9d8f", "width": "0.9"})
        categorias.append(QgsRendererCategory("", sim_padrao, "Outros / vazio"))

        lyr.setRenderer(QgsCategorizedSymbolRenderer(campo, categorias))
        print(f"Colorido por '{campo}' ({len(valores)} valores únicos).")
    else:
        sim = QgsLineSymbol.createSimple({"color": "#e63946", "width": "1.2"})
        lyr.renderer().setSymbol(sim)
        print("Sem campo de texto: aplicado traço único.")

    lyr.triggerRepaint()
    iface.layerTreeView().refreshLayerSymbology(lyr.id())
    iface.mapCanvas().setExtent(lyr.extent())
    iface.mapCanvas().refresh()
