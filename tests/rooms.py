"""A made-up facility: two rooms, one door, two items of equipment, a breaker board and a hose reel."""
import collections
import csv
import os
import shutil
import tempfile

Panel = collections.namedtuple("Panel", "depth_ft width_ft section")
Authority = collections.namedtuple("Authority", "name attribution_example code_example")

ROOMS = ("BAY", "STORE")
PANEL = Panel(4.0, 3.5, "the test rule, part 9")
AUTHORITY = Authority("Safety Office", "Safety Office letter 2030-01-15", "Code 12-345")
HEAD_RULE = "test rule H"


def needs_zone(kind, label):
    return "breaker" in kind


def _table(text):
    head, *lines = text.strip().split("\n")
    names = head.split(",")
    return [dict(zip(names, line.split(","))) for line in lines]


TABLES = {
    "rooms.csv": _table("""
room,outline,outline_basis,outline_source,height_ft,height_basis,height_source,ceiling,head_height_ft,head_basis,head_source
BAY,0 0; 31 0; 31 17; 0 17,measured,tape,11,estimated,guess,open,,,
STORE,31 0; 44 0; 44 17; 31 17,measured,tape,10,measured,laser,tile,,,
"""),
    "openings.csv": _table("""
id,room_a,room_b,x1,y1,x2,y2,clear_width_ft,kind,exit,basis,source,height_ft,height_basis,height_source
D1,BAY,STORE,31,6,31,10,4,door,no,measured,tape,,,
D2,BAY,outside,0,6,0,10,4,double door,yes,measured,tape,,,
"""),
    "equipment.csv": _table("""
number,name,room,shape,x_ft,y_ft,rot_deg,w_ft,d_ft,h_ft,footprint_basis,footprint_source,position_basis,position_source,height_basis,height_source,utilities,install_w_ft,install_d_ft,install_basis,install_source
1,lathe,BAY,box,8,7,0,6,3,5,measured,tape,measured,tape,measured,tape,power,,,,
2,drum,STORE,round,37,8,90,2,2,3,estimated,guess,estimated,guess,estimated,guess,,,,,
"""),
    "fixed.csv": _table("""
id,kind,label,room,shape,x_ft,y_ft,w_ft,d_ft,h_ft,z_ft,position_basis,position_source,clear_side,clear_depth_ft,clear_basis,clear_source,clear_width_ft,clear_width_basis,clear_width_source
B1,breaker board,BB-1,BAY,box,20,16.25,5,1,6,0,measured,tape,S,4.5,spec,maker,5,spec,maker
H1,hose reel,,BAY,box,29,16.25,1,1,1,3,measured,tape,,,,,,,
"""),
    "corridor.csv": _table("""
figure,value_ft,basis,source,note
corridor_width,7,measured,tape,
"""),
    "ehs.csv": _table("""
figure,value_ft,source,por_ref,note
egress_lane_width,,,,
panel_working_width,,,,
exit_front_depth,,,,
"""),
}


def folder(case):
    """A fresh copy of the made-up register in a folder removed when `case` ends."""
    d = tempfile.mkdtemp()
    case.addCleanup(shutil.rmtree, d, True)
    for name in TABLES:
        write(d, name, TABLES[name])
    return d


def write(d, name, rows, columns=None):
    columns = columns or list(TABLES[name][0])
    with open(os.path.join(d, name), "w", newline="", encoding="utf-8") as f:
        out = csv.DictWriter(f, columns, extrasaction="ignore")
        out.writeheader()
        out.writerows(rows)


def edit(d, name, row, **cells):
    """Set `cells` of the made-up register's row number `row` (0 is the first row under the header)."""
    rows = [dict(r) for r in TABLES[name]]
    rows[row].update(cells)
    write(d, name, rows)
