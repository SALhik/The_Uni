#!/usr/bin/env python3
"""Record pad, route and edge geometry with KiCad's bundled Python/pcbnew.

Usage: <KiCad Python> scripts/geometry_snapshot.py REPO OUTPUT.json
This does not include zone fill polygons or arbitrary silkscreen/artwork.
"""
import json
from pathlib import Path
import sys
import pcbnew


def xy(v):
    return [v.x, v.y]


def snapshot(path):
    board = pcbnew.LoadBoard(str(path))
    footprints = []
    for fp in board.GetFootprints():
        pads = [[p.GetNumber(), xy(p.GetPosition()), xy(p.GetSize()),
                 xy(p.GetDrillSize()), xy(p.GetOffset()), p.GetOrientationDegrees(),
                 int(p.GetShape()), int(p.GetAttribute()), p.GetLayerSet().FmtHex(), p.GetNetname()]
                for p in fp.Pads()]
        # References are intentionally omitted: this review names mechanical items.
        footprints.append([fp.GetValue(), xy(fp.GetPosition()), fp.GetOrientationDegrees(),
                           fp.GetLayer(), sorted(pads, key=str)])
    tracks = []
    for t in board.GetTracks():
        if isinstance(t, pcbnew.PCB_VIA):
            tracks.append(['via', xy(t.GetPosition()), t.GetWidth(pcbnew.F_Cu), t.GetDrill(), t.GetNetname()])
        elif isinstance(t, pcbnew.PCB_ARC):
            tracks.append(['arc', xy(t.GetStart()), xy(t.GetMid()), xy(t.GetEnd()),
                           t.GetWidth(), t.GetLayer(), t.GetNetname()])
        else:
            tracks.append(['track', xy(t.GetStart()), xy(t.GetEnd()), t.GetWidth(), t.GetLayer(), t.GetNetname()])
    edges = []
    for d in board.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts:
            item = [int(d.GetShape()), xy(d.GetStart()), xy(d.GetEnd()), d.GetWidth()]
            if d.GetShape() == pcbnew.SHAPE_T_ARC:
                item.append(xy(d.GetArcMid()))
            edges.append(item)
    return {'footprints': sorted(footprints, key=str), 'tracks': sorted(tracks, key=str),
            'edges': sorted(edges, key=str), 'zone_count': len(board.Zones())}


if __name__ == '__main__':
    root, output = Path(sys.argv[1]), Path(sys.argv[2])
    files = [root / 'unisplit_orthosteno.kicad_pcb'] + sorted((root / 'Case').rglob('*.kicad_pcb'))
    output.write_text(json.dumps({str(p.relative_to(root)): snapshot(p) for p in files}, indent=2) + '\n')
