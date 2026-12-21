"""Create a multi-size PNG-backed Windows ICO from Aether's SVG mark, stdlib only."""
from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SVG = PROJECT / "web" / "aether-logo.svg"
OUTPUT = PROJECT / "assets" / "aether.ico"


def png_chunk(kind: bytes, data: bytes) -> bytes:
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def lerp_color(t: float) -> tuple[float, float, float]:
    cyan, violet = (0, 240, 255), (138, 43, 226)
    return tuple(cyan[i] * (1-t) + violet[i] * t for i in range(3))


def sample(x: float, y: float) -> tuple[float, float, float, float]:
    """Evaluate the SVG's open A, tilted orbital ring, accent bead and soft glow."""
    cx = cy = 48.0
    # Rotated elliptical orbit from aether-logo.svg: rotate(-34 48 48).
    angle = math.radians(34); dx=x-cx; dy=y-cy
    ex=dx*math.cos(angle)-dy*math.sin(angle); ey=dx*math.sin(angle)+dy*math.cos(angle)
    ellipse_r=math.sqrt((ex/37)**2+(ey/15.5)**2)
    ellipse_distance=abs(ellipse_r-1)*15.5
    lines=[]
    for ax,ay,bx,by in ((48,13,22,79),(48,13,74,79)):
        vx=bx-ax; vy=by-ay; t=max(0,min(1,((x-ax)*vx+(y-ay)*vy)/(vx*vx+vy*vy)))
        lines.append(math.hypot(x-(ax+t*vx),y-(ay+t*vy)))
    line_distance=min(lines)
    # Soft colored bloom behind the fine white and gradient strokes.
    glow_a=.15*math.exp(-min(ellipse_distance,line_distance)*.60)
    glow_rgb=lerp_color(max(0,min(1,(x+y-20)/150)))
    out=[11.0,13.0,20.0,255.0]
    def over(rgb, alpha):
        nonlocal out
        a=max(0,min(1,alpha)); out=[rgb[i]*a+out[i]*(1-a) for i in range(3)]+[255.0]
    if glow_a>.002: over(glow_rgb,glow_a)
    if ellipse_distance<1.15:
        white_alpha=.35*max(0,1-ellipse_distance/1.15); over((235,240,255),white_alpha)
        if ellipse_distance<.85: over(lerp_color(max(0,min(1,(x-10)/78))),.63)
    for distance in lines:
        if distance<1.08:
            if distance<.67: over(lerp_color(max(0,min(1,(y-13)/66))),.92)
            if distance<.38: over((248,252,255),.77)
    dot=math.hypot(x-77.3,y-27.1)
    if dot<3: over((0,240,255),.98)
    elif dot<5.6 and dot>4.5: over((0,240,255),.30)
    return tuple(out)  # type: ignore[return-value]


def render_png(size: int) -> bytes:
    # 3x supersampling smooths the fine orbital and letter strokes without dependencies.
    samples=3; rows=bytearray()
    for py in range(size):
        rows.append(0)
        for px in range(size):
            accum=[0.0,0.0,0.0,0.0]
            for sy in range(samples):
                for sx in range(samples):
                    x=(px+(sx+.5)/samples)*96/size; y=(py+(sy+.5)/samples)*96/size
                    color=sample(x,y)
                    for channel in range(4): accum[channel]+=color[channel]
            rows.extend(round(v/(samples*samples)) for v in accum)
    header=struct.pack(">IIBBBBB",size,size,8,6,0,0,0)
    return b"\x89PNG\r\n\x1a\n"+png_chunk(b"IHDR",header)+png_chunk(b"IDAT",zlib.compress(bytes(rows),9))+png_chunk(b"IEND",b"")


def build() -> None:
    if not SVG.is_file(): raise FileNotFoundError(f"SVG du logo absent : {SVG}")
    sizes=(256,128,64,48,32,24,16); images=[render_png(n) for n in sizes]
    offset=6+16*len(sizes); directory=bytearray(struct.pack("<HHH",0,1,len(sizes)))
    for size,png in zip(sizes,images):
        directory.extend(struct.pack("<BBBBHHII",0 if size==256 else size,0 if size==256 else size,0,0,1,32,len(png),offset)); offset+=len(png)
    OUTPUT.parent.mkdir(parents=True,exist_ok=True); OUTPUT.write_bytes(bytes(directory)+b"".join(images))
    print(f"Icône créée : {OUTPUT}")


if __name__ == "__main__": build()

