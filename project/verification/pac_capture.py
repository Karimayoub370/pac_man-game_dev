import ctypes as C
import struct
import zlib
from pathlib import Path

def capture(filename):
    x=C.CDLL('libX11.so.6')
    P=C.c_void_p; U=C.c_ulong; I=C.c_int
    x.XOpenDisplay.argtypes=[C.c_char_p]; x.XOpenDisplay.restype=P
    x.XDefaultRootWindow.argtypes=[P]; x.XDefaultRootWindow.restype=U
    x.XQueryTree.argtypes=[P,U,C.POINTER(U),C.POINTER(U),C.POINTER(C.POINTER(U)),C.POINTER(C.c_uint)]
    x.XFetchName.argtypes=[P,U,C.POINTER(C.c_char_p)]
    x.XFree.argtypes=[P]
    x.XGetImage.argtypes=[P,U,I,I,C.c_uint,C.c_uint,U,I]; x.XGetImage.restype=P
    x.XGetPixel.argtypes=[P,I,I]; x.XGetPixel.restype=U
    x.XDestroyImage.argtypes=[P]; x.XCloseDisplay.argtypes=[P]
    d=x.XOpenDisplay(None)
    if not d: raise RuntimeError('capture display unavailable')
    def find(win):
        name=C.c_char_p()
        if x.XFetchName(d,win,C.byref(name)) and name.value:
            match=name.value.startswith(b'PAC / MAZE')
            x.XFree(name)
            if match: return win
        root,parent=U(),U(); children=C.POINTER(U)(); n=C.c_uint()
        if x.XQueryTree(d,win,C.byref(root),C.byref(parent),C.byref(children),C.byref(n)):
            ids=[children[i] for i in range(n.value)]
            if children: x.XFree(children)
            for child in ids:
                result=find(child)
                if result: return result
        return 0
    win=find(x.XDefaultRootWindow(d))
    if not win: raise RuntimeError('game window not found')
    image=x.XGetImage(d,win,0,0,900,720,U(-1).value,2)
    raw=bytearray()
    for y in range(720):
        raw.append(0)
        for px in range(900):
            color=x.XGetPixel(image,px,y)
            raw.extend(((color>>16)&255,(color>>8)&255,color&255))
    x.XDestroyImage(image); x.XCloseDisplay(d)
    def chunk(name,data):
        return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data)&0xffffffff)
    data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',900,720,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
    Path(filename).write_bytes(data)
