"""Forwardlog AIRROB design rules."""
from math import ceil,floor
def rules(kind,H,step=75,pro=False):
    up=lambda v,b:b+step*ceil((v-b)/step-1e-9)
    pitch=up(H+30+50,0)                                   # tote + 30 gap + 50 beam, next upright hole
    first={'Big':671,'Small':596}.get(kind) or up(H+301,71 if step==75 else 5)   # floorbot with tote passes under
    top=(1100 if H<=400 else H+700) if pro else {'Big':580,'Small':500}.get(kind) or max(580,H+210)
    return pitch,first,top
def levels(height,pitch,first,top):return floor((height-first-50-top)/pitch)+1
