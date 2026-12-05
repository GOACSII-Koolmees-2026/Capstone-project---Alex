import json
import pandas as pd
from bokeh.plotting import figure, show
from bokeh.layouts import row, column
from bokeh.models import GeoJSONDataSource, ColumnDataSource, LinearColorMapper, ColorBar, DataTable, TableColumn
from bokeh.palettes import YlOrRd8

deaths = pd.read_csv("bangkok_road_deaths_2024_2025.txt", sep="\t")
deaths["number"] = deaths["district_code"] - 1000

with open("bangkok_districts.geojson", encoding="utf-8") as f:
    districts = json.load(f)

colors = LinearColorMapper(palette=YlOrRd8[::-1], low=0, high=deaths["deaths"].max())

maps = []
for year in [2024, 2025]:

    year_deaths = deaths[deaths["year"] == year].set_index("district_code")["deaths"]
    for d in districts["features"]:
        code = d["properties"]["district_code"]
        d["properties"]["deaths"] = int(year_deaths[code])
        d["properties"]["number"] = str(code - 1000)
    source = GeoJSONDataSource(geojson=json.dumps(districts))

    p = figure(title=f"{year}: {year_deaths.sum()} road deaths", match_aspect=True,
               x_axis_type="mercator", y_axis_type="mercator",
               tooltips="@number. @name_en: @deaths deaths")
    p.add_tile("Esri.WorldStreetMap")
    p.x_range.range_padding = p.y_range.range_padding = 0.25
    shapes = p.patches("xs", "ys", source=source, line_color="white", fill_alpha=0.8,
                       fill_color={"field": "deaths", "transform": colors})
    p.text("label_x", "label_y", text="number", source=source,
           text_font_size="8pt", text_align="center", text_baseline="middle")
    p.hover.renderers = [shapes]
    p.axis.visible = False
    p.grid.visible = False
    maps.append(p)

maps[1].add_layout(ColorBar(color_mapper=colors, title="Deaths"), "right")
maps[1].width = 700

key = deaths.pivot(index=["number", "district"], columns="year", values="deaths").reset_index()
key.columns = ["No.", "District", "2024", "2025"]
columns = [TableColumn(field=c, title=c, width=180 if c == "District" else 60) for c in key.columns]

tables = []
for half in [key[:25], key[25:]]:
    tables.append(DataTable(source=ColumnDataSource(half), columns=columns,
                            index_position=None, width=450, height=670))

show(column(row(maps), row(tables)))
