import json
import pandas as pd
from bokeh.plotting import figure, show
from bokeh.layouts import row, column, gridplot
from bokeh.models import GeoJSONDataSource, ColumnDataSource, LinearColorMapper, ColorBar, DataTable, TableColumn
from bokeh.palettes import YlOrRd8

deaths = pd.read_csv("bangkok_road_deaths_2021_2025.txt", sep="\t")
deaths["number"] = deaths["district_code"] - 1000

total_deaths = {2021: 789, 2022: 848, 2023: 806, 2024: 675, 2025: 624}

with open("bangkok_districts.geojson", encoding="utf-8") as f:
    districts = json.load(f)

colors = LinearColorMapper(palette=YlOrRd8[::-1], low=0, high=deaths["deaths"].max())

years = sorted(deaths["year"].unique())
maps = []
for year in years:

    year_deaths = deaths[deaths["year"] == year].set_index("district_code")["deaths"]
    for d in districts["features"]:
        code = d["properties"]["district_code"]
        d["properties"]["deaths"] = int(year_deaths[code])
        d["properties"]["number"] = str(code - 1000)
    source = GeoJSONDataSource(geojson=json.dumps(districts))

    mapped = year_deaths.sum()
    title = f"{year}: {mapped} road deaths"
    if total_deaths[year] > mapped:
        title += f" (+{total_deaths[year] - mapped} not mapped)"

    p = figure(title=title, match_aspect=True, width=480, height=480,
               x_axis_type="mercator", y_axis_type="mercator",
               tooltips="@number. @name_en: @deaths deaths")
    p.add_tile("Esri.WorldStreetMap")
    p.x_range.range_padding = p.y_range.range_padding = 0.25
    shapes = p.patches("xs", "ys", source=source, line_color="white", fill_alpha=0.8,
                       fill_color={"field": "deaths", "transform": colors})
    p.text("label_x", "label_y", text="number", source=source,
           text_font_size="7pt", text_align="center", text_baseline="middle")
    p.hover.renderers = [shapes]
    p.axis.visible = False
    p.grid.visible = False
    maps.append(p)

maps[-1].add_layout(ColorBar(color_mapper=colors, title="Deaths"), "right")
maps[-1].width = 560

population = pd.read_csv("bangkok_population_2024.txt", sep="\t").set_index("district_code")["population_2024"]
recent = deaths[deaths["year"] >= 2024].groupby("district_code")["deaths"].mean()
rate = (recent / population * 100000).round(1)

for d in districts["features"]:
    d["properties"]["rate"] = float(rate[d["properties"]["district_code"]])
source = GeoJSONDataSource(geojson=json.dumps(districts))
rate_colors = LinearColorMapper(palette=YlOrRd8[::-1], low=0, high=rate.max())

p = figure(title="Deaths per 100,000 people (2024-2025 average)", match_aspect=True, width=560, height=480,
           x_axis_type="mercator", y_axis_type="mercator",
           tooltips="@number. @name_en: @rate per 100,000 people")
p.add_tile("Esri.WorldStreetMap")
p.x_range.range_padding = p.y_range.range_padding = 0.25
shapes = p.patches("xs", "ys", source=source, line_color="white", fill_alpha=0.8,
                   fill_color={"field": "rate", "transform": rate_colors})
p.text("label_x", "label_y", text="number", source=source,
       text_font_size="7pt", text_align="center", text_baseline="middle")
p.hover.renderers = [shapes]
p.axis.visible = False
p.grid.visible = False
p.add_layout(ColorBar(color_mapper=rate_colors, title="Per 100,000"), "right")
maps.append(p)

key = deaths.pivot(index=["number", "district"], columns="year", values="deaths").reset_index()
key.columns = ["No.", "District"] + [str(y) for y in years]
key["Per 100k"] = rate.values
columns = [TableColumn(field=c, title=c, width=160 if c == "District" else 50) for c in key.columns]

tables = []
for half in [key[:25], key[25:]]:
    tables.append(DataTable(source=ColumnDataSource(half), columns=columns,
                            index_position=None, width=520, height=670))

show(column(gridplot(maps, ncols=3), row(tables)))
