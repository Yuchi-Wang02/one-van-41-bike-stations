"""Build excel/Bike_Van_Planner.xlsx: plan the vans for one station on one day.

    python excel/build_planner.py

Plan     the choices (green cells), what they need, an hour table and one chart
Days     bikes in and out by the hour on the 12 festival weekend days, counted from the trip files
Plans    every plan of the replay, from results/compare_plans.csv
Read me  how to use it

Every result in the workbook is a live formula. The same hour table is written once more in Python below
(hour_table), to check the workbook and to measure how far an hour table is from the trip-by-trip count.
"""
import datetime as dt
import json
import sys
from math import ceil
from pathlib import Path

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.text import RichText
from openpyxl.drawing.line import LineProperties
from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, TwoCellAnchor
from openpyxl.drawing.text import CharacterProperties, Font as ChartFont, Paragraph, ParagraphProperties
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from formula_values import fill                         # noqa: E402
from playbook import config as cfg, rack                # noqa: E402
from playbook.experiments import test_days              # noqa: E402

FILE = HERE / "Bike_Van_Planner.xlsx"
HOURS = range(cfg.DAY_START_H, 24)
START = {"day": "2025-03-30", "docks": cfg.DOCKS_14, "opening": round(cfg.OPENING * cfg.DOCKS_14), "arrive": dt.time(cfg.SHIFT[0]), "home": dt.time(cfg.SHIFT[1]),
         "vans": 1, "load": cfg.VAN_BIKES, "km": cfg.DEPOT_KM, "road": cfg.ROAD_FACTOR, "kmh": cfg.VAN_KMH, "park": cfg.VAN_STOP_MIN,
         "bike": cfg.VAN_BIKE_MIN, "gate": cfg.GATE}

INK, SOFT, GREEN, PINK, HAIR = "2B2530", "6A6270", "D5E3D9", "F7D3DB", "DDD8DF"
TIME, WHOLE = "h:mm AM/PM", "#,##0"


# ---------------------------------------------------------------- the hour table, once more in Python

def clock(h):
    return {12: "noon", 24: "midnight"}.get(h, f"{h % 12} {'am' if h < 12 else 'pm'}")


def hour_name(h):
    a, b = clock(h), clock(h + 1)
    return f"{a.split()[0] if a[-2:] == b[-2:] else a} to {b}"


def by_hour(moves):
    """Bikes in and bikes out for each clock hour."""
    count = lambda way: [sum(step == way and minute // 60 == h for minute, step in moves) for h in HOURS]
    return count(1), count(-1)


def round_trip(s):
    """Minutes to load, drive to the depot, unload and drive back: rack.round_trip with every choice of the planner."""
    return 2 * (s["park"] + s["bike"] * s["load"]) + 2 * s["km"] * s["road"] / s["kmh"] * 60


def hour_table(moves, s, vans):
    """For each hour: (bikes in, bikes out, is a van there, bikes the vans take, bikes in the docks at its end, no dock, no bike)."""
    hours = lambda t: t.hour + t.minute / 60
    per_hour, rows = int(vans * s["load"] * 60 / round_trip(s)), []
    start = now = min(s["opening"], s["docks"])
    for h, come, go in zip(HOURS, *by_hour(moves)):
        there = hours(s["arrive"]) < h + 1 <= hours(s["home"])
        wanted = now + come - go                        # bikes there would be if the docks had no end
        take = min(per_hour, max(0, wanted - start)) if there else 0
        now = max(0, min(s["docks"], wanted - take))
        rows.append((come, go, "yes" if there else "-", take, now, max(0, wanted - take - s["docks"]), max(0, -wanted)))
    return rows


def gap(days):
    """Hour table and trip by trip, side by side: riders refused with the van, the same with nobody, bikes the van takes out."""
    refused, rows = lambda table: sum(no_dock + no_bike for *_, no_dock, no_bike in table), []
    for moves in days:
        van, nobody = hour_table(moves, START, 1), hour_table(moves, START, 0)
        one, alone = (rack.one_day(moves, START["docks"], START["opening"], shift) for shift in (cfg.SHIFT, None))
        rows.append((refused(van), one["refused"], refused(nobody), alone["refused"], sum(row[3] for row in van), one["carried"]))
    return [sum(column) for column in zip(*rows)]


# ---------------------------------------------------------------- the workbook

def put(ws, cell, value, form="General", size=10, bold=False, colour=INK, side="left", wrap=False, font="Arial", indent=0, fill=None):
    c = ws[cell]
    c.value, c.number_format, c.font = value, form, Font(name=font, size=size, bold=bold, color=colour)
    c.alignment = Alignment(horizontal=side, vertical="center", wrap_text=wrap, indent=indent)
    if fill:
        c.fill = PatternFill("solid", fgColor=fill)


def line(ws, cells, colour=HAIR):
    """A thin line under each row of these cells."""
    for row in ws[cells]:
        for c in row:
            c.border = Border(bottom=Side(style="thin", color=colour))


def page(ws, title, text, widths, freeze=None, wide=True):
    """Title, one line under it, column widths, frozen headings, and a page setup that prints on one sheet of paper."""
    put(ws, "A1", title, size=18, font="Georgia")
    put(ws, "A2", text, colour=SOFT)
    ws.row_dimensions[1].height, ws.row_dimensions[2].height = 28, 18
    for column, width in widths.items():
        ws.column_dimensions[column].width = width
    ws.freeze_panes = freeze
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation, ws.page_setup.paperSize = "landscape" if wide else "portrait", ws.PAPERSIZE_LETTER
    ws.page_setup.fitToWidth = ws.page_setup.fitToHeight = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins.left = ws.page_margins.right = ws.page_margins.top = ws.page_margins.bottom = 0.5
    ws.print_options.horizontalCentered = True
    ws.oddFooter.left.text, ws.oddFooter.left.size = "Yuchi Wang, github.com/Yuchi-Wang02/one-van-41-bike-stations. Data: Capital Bikeshare trip history, March 2024, 2025 and 2026.", 8


def plan_sheet(ws, s):
    page(ws, "How Many Vans Does One Station Need?", "Vans for one station on one day: 14th St (Jefferson Dr & 14th St SW), Washington, DC. Change the green cells and everything else follows.",
         dict(A=33, B=14, C=29, D=16, E=8, F=8.5, G=9.5, H=10.5, I=9.5, J=12, K=9, L=7.5, M=12, N=9, O=8.5), "A5")
    for cell, text in {"A4": "Your choices", "A19": "What it takes", "A32": "Bikes in the docks at the end of each hour. A bar that touches the line is a full station.",
                       "D27": "One hour, step by step"}.items():
        put(ws, cell, text, bold=True)
    ws.sheet_view.selection[0].activeCell = ws.sheet_view.selection[0].sqref = "B5"
    ws.print_area = "A1:O49"

    choices = [("Plan against this past day", dt.date.fromisoformat(s["day"]), "d mmmm yyyy", "pick one from the list"),
               ("Docks", s["docks"], WHOLE, "14th St today"),
               ("Bikes in the docks at 5 am", s["opening"], WHOLE, "my guess; the van leaves as many"),
               ("Van arrives", s["arrive"], TIME, "as on the run sheet"),
               ("Van goes home", s["home"], TIME, "as on the run sheet"),
               ("Vans parked here", s["vans"], WHOLE, "as on the run sheet"),
               ("Bikes per load", s["load"], WHOLE, "my guess"),
               ("Distance to the depot, km", s["km"], "General", "my guess; the depot is made up"),
               ("Road factor: street km / straight km", s["road"], "General", "my guess"),
               ("Van speed, km/h", s["kmh"], "General", "my guess, in festival traffic"),
               ("Minutes to park and leave, each end", s["park"], "General", "my guess"),
               ("Minutes to load or unload one bike", s["bike"], "General", "my guess"),
               ("1 pm rule: stay at this count or more", s["gate"], WHOLE, "as on the run sheet")]
    results = [("Minutes for one round trip", "=2*(B15+B16*B11)+2*B12*B13/B14*60", "0.0", "load, drive, unload, drive back"),
               ("Bikes the vans can take in an hour", "=B10*B11*60/B20", "0.0", "the hour table counts whole bikes"),
               ("Bikes to take out over the day", "=I25", WHOLE, "the total under The vans take"),
               ("Loads", "=ROUNDUP(B22/B11,0)", WHOLE, "if every load is full"),
               ("Busiest hour", '=IF(B25=0,"none",INDEX(D6:D24,MATCH(B25,N6:N24,0)))', WHOLE, "the highest number under No dock"),
               ("Bikes to take out in that hour", "=MAX(N6:N24)", WHOLE, "if nobody is to be refused"),
               ("Vans needed in that hour", "=ROUNDUP(B25/(B21/B10),0)", WHOLE, "fewer if there is room by then"),
               ("Riders refused with this plan", "=K25", WHOLE, "usually too few, see Read me"),
               ("Riders refused with nobody", "=N25+O25", WHOLE, "no dock or no bike, gray columns"),
               ("Count at 1 pm", "=SUM(F6:F13)-SUM(G6:G13)", WHOLE, "bikes in minus out since 5 am"),
               ("The 1 pm rule says", '=IF(B29>=B17,"stay","go home")', WHOLE, "if go home, type 1:00 PM in B9")]
    for first, rows in ((5, choices), (20, results)):
        for r, (label, value, form, note) in enumerate(rows, first):
            put(ws, f"A{r}", label)
            put(ws, f"B{r}", value, form, bold=rows is results, side="right", fill=GREEN if rows is choices else None)
            put(ws, f"C{r}", note, size=9, colour=SOFT, indent=1)
        line(ws, f"A{first - 1}:C{r}")

    def allow(cells, kind, message, low, high=None):
        limits = dict(operator="between", formula1=low, formula2=high) if high else dict(formula1=low)
        rule = DataValidation(type=kind, allow_blank=False, showErrorMessage=True, errorTitle="Please check", error=message, **limits)
        ws.add_data_validation(rule)
        for cell in cells.split():
            rule.add(cell)

    allow("B5", "list", "Pick a day from the list. The days are on the sheet Days.", "Days!$B$5:$M$5")
    allow("B7", "whole", "Between 0 and the number of docks.", "0", "$B$6")
    allow("B8", "time", "A time like 10:00 AM, not later than the time the van goes home.", "0", "$B$9")
    allow("B9", "time", "A time like 5:00 PM, not earlier than the time the van arrives. Midnight is 24:00.", "$B$8", "1")
    allow("B6 B10 B11", "whole", "A whole number, 1 or more.", "1", "500")
    allow("B12 B15", "decimal", "A number, 0 or more.", "0", "500")
    allow("B13 B14 B16", "decimal", "A number above 0.", "0.01", "500")
    allow("B17", "whole", "A whole number of bikes.", "-500", "500")

    heads = ["Hour", "Ends at", "Bikes in", "Bikes out", "Van there at the end", "The vans take", "In the docks at the end", "Riders refused", "Docks",
             "In the docks at the end", "No dock", "No bike"]
    look = lambda column: dict(colour=SOFT if column in "MNO" else INK, side="left" if column == "D" else "right")
    for column, text in zip("DEFGHIJKLMNO", heads):
        put(ws, f"{column}4", text, bold=True, wrap=True, **look(column))
    put(ws, "O3", "With nobody there", **look("O"))
    ws.row_dimensions[3].height, ws.row_dimensions[4].height = 17, 42
    first = {"D": "At 5 am", "E": cfg.DAY_START_H / 24, "J": "=MIN(B7,B6)", "L": "=$B$6", "M": "=MIN(B7,B6)"}
    total = {"D": "All day", **{c: f"=SUM({c}6:{c}24)" for c in "FGIKNO"}}
    day = "MATCH($B$5,Days!$B$5:$M$5,0)"
    for r in range(5, 31):
        ws.row_dimensions[r].height = 17
    for r in range(5, 26):
        h, wanted, alone = r - 6 + cfg.DAY_START_H, f"J{r - 1}+F{r}-G{r}", f"M{r - 1}+F{r}-G{r}"        # row 6 is the hour from 5 to 6 am
        row = first if r == 5 else total if r == 25 else {
            "D": hour_name(h), "E": (h + 1) / 24,
            "F": f"=INDEX(Days!$B$6:$M$24,MATCH($D{r},Days!$A$6:$A$24,0),{day})",
            "G": f"=INDEX(Days!$B$28:$M$46,MATCH($D{r},Days!$A$28:$A$46,0),{day})",
            "H": f'=IF(AND($B$8<E{r},$B$9>=E{r}),"yes","-")',
            "I": f'=IF(H{r}="yes",MIN(INT($B$21),MAX(0,{wanted}-$J$5)),0)',
            "J": f"=MAX(0,MIN($B$6,{wanted}-I{r}))",
            "K": f"=MAX(0,{wanted}-I{r}-$B$6)+MAX(0,-({wanted}))",
            "L": "=$B$6",
            "M": f"=MAX(0,MIN($B$6,{alone}))",
            "N": f"=MAX(0,{alone}-$B$6)",
            "O": f"=MAX(0,-({alone}))"}
        for column, value in row.items():
            put(ws, f"{column}{r}", value, "h AM/PM" if column == "E" else WHOLE, bold=r == 25, **look(column))
    for cells, colour in {"M3:O3": HAIR, "D5:O23": HAIR, "D4:O4": INK, "D24:O24": INK}.items():
        line(ws, cells, colour)
    for r, text in enumerate(("1. Take the bikes in the docks, add the bikes in, subtract the bikes out.",
                              "2. If a van is there when the hour ends, it takes what is above the 5 am number, at most what the vans can take in an hour.",
                              "3. What then does not fit in the docks, or is missing, is a rider refused."), 28):
        put(ws, f"D{r}", text, size=9, colour=SOFT)
    ws.add_chart(chart(ws))


def chart(ws):
    """Bars: bikes in the docks at the end of each hour. Line: all the docks. A bar that touches the line is a full station."""
    words = lambda size: RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=CharacterProperties(
        sz=size * 100, solidFill=INK, latin=ChartFont(typeface="Arial"))), r=[], endParaRPr=CharacterProperties())])
    bars, docks = BarChart(), LineChart()
    bars.add_data(Reference(ws, min_col=10, min_row=4, max_row=24), titles_from_data=True)
    docks.add_data(Reference(ws, min_col=12, min_row=4, max_row=24), titles_from_data=True)
    for c in (bars, docks):
        c.set_categories(Reference(ws, min_col=5, min_row=5, max_row=24))
    bars.series[0].graphicalProperties = GraphicalProperties(solidFill=PINK, ln=LineProperties(solidFill=INK, w=9525))
    docks.series[0].graphicalProperties = GraphicalProperties(ln=LineProperties(solidFill=INK, w=22225))
    docks.series[0].marker.symbol, docks.series[0].smooth = "none", False
    bars.gapWidth = 35
    both = bars
    both += docks
    both.legend.position, both.legend.overlay, both.legend.txPr = "t", False, words(10)
    both.x_axis.delete = both.y_axis.delete = False
    both.x_axis.number_format, both.x_axis.majorTickMark, both.x_axis.txPr = "h AM/PM", "none", words(9)
    both.x_axis.axPos, both.y_axis.crossBetween = "b", "between"
    both.y_axis.scaling.min, both.y_axis.majorTickMark, both.y_axis.txPr = 0, "none", words(9)
    both.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill=HAIR, w=6350))
    both.x_axis.graphicalProperties = GraphicalProperties(ln=LineProperties(solidFill=INK, w=9525))
    both.y_axis.graphicalProperties = GraphicalProperties(ln=LineProperties(noFill=True))
    both.graphical_properties = GraphicalProperties(noFill=True, ln=LineProperties(noFill=True))
    both.roundedCorners = False
    both.anchor = TwoCellAnchor("twoCell", _from=AnchorMarker(col=0, row=32), to=AnchorMarker(col=15, row=49))
    return both


def days_sheet(ws, days):
    page(ws, "Days", "Bikes in and out at 14th St by the hour on the 12 festival weekend days, counted from the official trip files.",
         {"A": 25, **{c: 12 for c in "BCDEFGHIJKLM"}}, "B6")
    put(ws, "A5", "Hour", bold=True)
    for top, title, way in ((6, "Bikes in (returns)", 0), (28, "Bikes out (departures)", 1)):
        put(ws, f"A{top - 2 if way == 0 else top - 1}", title, bold=True)
        for k, h in enumerate(HOURS):
            put(ws, f"A{top + k}", hour_name(h))
        put(ws, f"A{top + 19}", "All day", bold=True)
        for column, (day, moves) in zip("BCDEFGHIJKLM", days.items()):
            put(ws, f"{column}5", dt.date.fromisoformat(day), "d mmm yyyy", bold=True, side="right")
            for k, n in enumerate(by_hour(moves)[way]):
                put(ws, f"{column}{top + k}", n, WHOLE, side="right")
            put(ws, f"{column}{top + 19}", f"=SUM({column}{top}:{column}{top + 18})", WHOLE, bold=True, side="right")
        line(ws, f"A{top + 18}:M{top + 18}", INK)
    line(ws, "A5:M5", INK)
    line(ws, "A27:M27", INK)
    for r in range(4, 51):
        ws.row_dimensions[r].height = 15.5
    put(ws, "A49", "Count at 1 pm (in minus out)")
    put(ws, "A50", "The 1 pm rule says")
    for column in "BCDEFGHIJKLM":
        put(ws, f"{column}49", f"=SUM({column}6:{column}13)-SUM({column}28:{column}35)", WHOLE, side="right")
        put(ws, f"{column}50", f'=IF({column}49>=Plan!$B$17,"stay","go home")', side="right")


def plans_sheet(ws):
    page(ws, "Plans", "Every plan, replayed on the 12 festival weekend days at 41 stations. Source: results/compare_plans.csv.",
         dict(A=54, B=13, C=16, D=10, E=12, F=13), "B5")
    heads = ["Plan", "Failed trips", "Change against nobody", "Hours", "Trips kept", "Trips kept per hour"]
    for column, text in zip("ABCDEF", heads):
        put(ws, f"{column}4", text, bold=True, side="left" if column == "A" else "right", wrap=True)
    ws.row_dimensions[4].height = 30
    total = pd.read_csv(cfg.RESULTS / "compare_plans.csv").groupby("plan", sort=False)[["failed", "hours"]].sum()
    for r, (plan, row) in enumerate(total.iterrows(), 5):
        ws.row_dimensions[r].height = 20
        put(ws, f"A{r}", plan)
        put(ws, f"B{r}", int(row.failed), WHOLE, side="right")
        put(ws, f"C{r}", f"=B{r}/B$5-1", "0%", side="right")
        put(ws, f"D{r}", round(row.hours), WHOLE, side="right")
        put(ws, f"E{r}", f"=B$5-B{r}", WHOLE, side="right")
        put(ws, f"F{r}", f'=IF(D{r}=0,"-",E{r}/D{r})', "0.0", side="right")
    line(ws, f"A5:F{r}")
    line(ws, "A4:F4", INK)
    for r, text in enumerate(("A failed trip is a recorded trip that does not work in the replay: no bike at the start, or no dock at the end.",
                              "Hours are van or shuttle hours over the 12 days, the last trip included, plus the hours of the people at the corral.",
                              "This sheet counts trips at all 41 stations. The sheet Plan counts riders at 14th St alone."), r + 2):
        put(ws, f"A{r}", text, colour=SOFT)


def read_me_sheet(ws, twelve, one):
    page(ws, "Read me", "Plan the vans for one station on one day, with a past day as the model.", dict(A=4, B=104), wide=False)
    steps = ["On Plan, pick a past day from the list and change the green cells. Nothing else needs typing.",
             'Read "What it takes" from the top: minutes for one round trip, bikes in an hour, vans needed in the busiest hour.',
             "Compare the riders refused with this plan and with nobody. The hour table shows when they come.",
             "If the 1 pm rule says go home, type 1:00 PM as the time the van goes home.",
             "For another station, type its docks on Plan and its hourly bikes in and out over one of the days on Days."]
    day, shift = dt.date.fromisoformat(START["day"]), f"{clock(cfg.SHIFT[0])} to {clock(cfg.SHIFT[1])}"
    direction = ("The hour table is too kind: too few riders refused, too many bikes taken out. Inside an hour it sets bikes in against bikes out, "
                 f"and its van takes bikes without a break. Trip by trip (playbook/rack.py) the van waits for {cfg.VAN_BIKES // 2} bikes and is then away for most of an hour.")
    size = (f"Over the 12 days, with one van from {shift}: {twelve[0]} riders refused in the hour table, {twelve[1]} trip by trip. With nobody: {twelve[2]} and {twelve[3]}. "
            f"Bikes taken out: {twelve[4]} and {twelve[5]}. On {day.day} {day:%B %Y} alone: {one[0]} riders refused and {one[1]}. On some days the table shows a few riders too many.")
    limit = "The counts are past trips, not a forecast. They hold only riders who found a bike and a dock."
    source = ("Source: Capital Bikeshare trip history, March 2024, 2025 and 2026 (capitalbikeshare.com/system-data). "
              "Built by excel/build_planner.py in github.com/Yuchi-Wang02/one-van-41-bike-stations. Not affiliated with Capital Bikeshare.")
    for r, text in enumerate(steps, 4):
        put(ws, f"A{r}", r - 3, side="right")
        put(ws, f"B{r}", text, indent=1)
        ws.row_dimensions[r].height = 22
    for r, text, height in ((10, direction, 46), (11, size, 46), (12, limit, 24), (14, source, 32)):
        put(ws, f"B{r}", text, wrap=True, colour=SOFT if text is source else INK, indent=1)
        ws.row_dimensions[r].height = height


def build(path=FILE, **changes):
    """Write the workbook. changes = other starting values, for example docks=40."""
    s = {**START, **changes}
    days = {d: test_days().moves(d)[cfg.S14] for d in cfg.TEST_DAYS}
    book = Workbook()
    book._named_styles["Normal"].font = Font(name="Arial", size=10, color=INK)
    book.properties.title, book.properties.creator = "How Many Vans Does One Station Need?", "Yuchi Wang"
    plan = book.active
    plan.title = "Plan"
    days_sheet(book.create_sheet("Days"), days)
    plan_sheet(plan, s)
    plans_sheet(book.create_sheet("Plans"))
    read_me_sheet(book.create_sheet("Read me"), gap(days.values()), gap([days[START["day"]]]))
    book.save(path)
    fill(path)
    return check(path, s, days)


def check(path, s, days):
    """Open the file again: every formula has a result, and the results are the ones Python gets."""
    formulas, values = load_workbook(path), load_workbook(path, data_only=True)
    cells = [(ws.title, c.coordinate) for ws in formulas for row in ws.iter_rows() for c in row if c.data_type == "f"]
    empty = [x for x in cells if values[x[0]][x[1]].value is None]
    assert cells and not empty, f"formulas without a result: {empty}"
    assert round_trip(START) == rack.round_trip(START["load"]), "the round trip is not the one of playbook/rack.py"

    def agree(sheet, block, expect):
        for row, wanted in zip(values[sheet][block], expect, strict=True):
            for c, x in zip(row, wanted, strict=True):
                assert c.value == x or not isinstance(x, (str, type(None))) and abs(c.value - x) < 1e-9, f"{sheet} {c.coordinate} is {c.value}, Python gets {x}"

    moves, per_van = days[s["day"]], s["load"] * 60 / round_trip(s)
    table = [(*van[:5], van[5] + van[6], s["docks"], *nobody[4:]) for van, nobody in zip(hour_table(moves, s, s["vans"]), hour_table(moves, s, 0))]
    come, go, _, out, _, refused, _, _, no_dock, no_bike = zip(*table)
    top, count, rule = max(no_dock), rack.net_by(moves, cfg.GATE_HOUR), lambda n: "stay" if n >= s["gate"] else "go home"
    results = [round_trip(s), s["vans"] * per_van, sum(out), ceil(sum(out) / s["load"]), hour_name(HOURS[no_dock.index(top)]) if top else "none", top,
               ceil(top / per_van), sum(refused), sum(no_dock) + sum(no_bike), count, rule(count)]
    agree("Plan", "F6:O24", table)
    agree("Plan", "F25:O25", [(sum(come), sum(go), None, sum(out), None, sum(refused), None, None, sum(no_dock), sum(no_bike))])
    agree("Plan", "B20:B30", [(x,) for x in results])
    counts = [rack.net_by(m, cfg.GATE_HOUR) for m in days.values()]
    agree("Days", "B49:M50", [counts, map(rule, counts)])
    plans = json.loads((cfg.RESULTS / "summary.json").read_text())["plans"]
    kept = {name: plans["Nobody helps"]["failed"] - x["failed"] for name, x in plans.items()}
    agree("Plans", f"A5:F{4 + len(plans)}", [(name, x["failed"], x["change"], round(x["hours"]), kept[name], kept[name] / round(x["hours"]) if x["hours"] else "-")
                                             for name, x in plans.items()])
    return len(cells), results


if __name__ == "__main__":
    n, results = build()
    print(f"{FILE.name}: {n} formulas, all with a result, all equal to the Python check")
    print(results)
