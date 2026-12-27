"""Contact sheet of screenshots: contact.py folder pattern out [cols] [width]"""
import sys, re
from PIL import Image, ImageDraw
from common import *
f=sorted(p for p in (BUILD/"screenshots"/sys.argv[1]).glob("*.jpg") if re.search(sys.argv[2],p.stem)); c=int(sys.argv[4]) if len(sys.argv)>4 else 3; w=int(sys.argv[5]) if len(sys.argv)>5 else 640; h=w*9//16
s=Image.new("RGB",(c*w,((len(f)+c-1)//c)*h))
for i,p in enumerate(f):
    q=Image.open(p).resize((w,h)); ImageDraw.Draw(q).text((6,4),p.stem,fill="yellow"); s.paste(q,(i%c*w,i//c*h))
s.save(BUILD/"analysis"/sys.argv[3],quality=88)
