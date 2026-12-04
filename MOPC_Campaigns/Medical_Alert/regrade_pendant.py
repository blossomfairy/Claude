#!/usr/bin/env python3
"""Regrade an AI pendant to charcoal: desaturate and darken blue/purple hues in a fixed box.
Usage: python3 regrade_pendant.py SRC.mov OUT.mov  (box x290-480, y1380-1740 is set for 770771672_ai)."""
import sys,subprocess,cv2,numpy as np
src,dst=sys.argv[1:3];W,H=1080,1920
cap=cv2.VideoCapture(src)
enc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r","24","-i","-","-c:v","libx264","-crf","14","-preset","slow","-pix_fmt","yuv420p",dst],stdin=subprocess.PIPE)
x0,x1,y0,y1=290,480,1380,1740
while True:
    ok,f=cap.read()
    if not ok: break
    r=f[y0:y1,x0:x1];h=cv2.cvtColor(r,cv2.COLOR_BGR2HSV).astype(np.float32)
    m=((h[...,0]>100)&(h[...,0]<165)&(h[...,1]>18)).astype(np.float32)
    m=cv2.GaussianBlur(m,(0,0),2)[...,None]
    g=h.copy();g[...,1]*=0.22;g[...,2]*=0.7
    gb=cv2.cvtColor(g.clip(0,255).astype(np.uint8),cv2.COLOR_HSV2BGR).astype(np.float32)
    f[y0:y1,x0:x1]=(r*(1-m)+gb*m).clip(0,255).astype(np.uint8)
    enc.stdin.write(f.tobytes())
enc.stdin.close();enc.wait()
