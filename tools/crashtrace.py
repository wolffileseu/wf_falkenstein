"""Run a 32 bit server under a minimal debugger and write down where it crashes.

Usage: crashtrace.py <report file> <exe> [arguments ...]
The program behaves as if it had been started directly; on an access violation (or another fatal exception)
the report gets module + offset of the faulting address and of the return addresses on the stack."""
import ctypes
import os
import struct
import subprocess
import sys
from ctypes import wintypes as w

k = ctypes.WinDLL("kernel32", use_last_error=True)
k.OpenThread.restype = k.OpenProcess.restype = w.HANDLE
k.ReadProcessMemory.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
k.Wow64GetThreadContext.argtypes = [w.HANDLE, ctypes.c_void_p]
k.GetFinalPathNameByHandleW.argtypes = [w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD]
k.CloseHandle.argtypes = [w.HANDLE]
DEBUG_ONLY_THIS_PROCESS, CONTINUE, NOT_HANDLED = 2, 0x00010002, 0x80010001
FATAL = {0xC0000005: "access violation", 0xC0000374: "heap corruption", 0xC00000FD: "stack overflow", 0xC0000094: "division by zero", 0xC0000409: "fail fast"}


def path_of(handle):
    buf = ctypes.create_unicode_buffer(600)
    k.GetFinalPathNameByHandleW(handle, buf, 600, 0)
    return buf.value


def image_size(read, base):
    head = read(base, 0x400)
    pe = struct.unpack_from("<I", head, 0x3C)[0] if len(head) == 0x400 else 0
    return struct.unpack_from("<I", head, pe + 0x50)[0] if 0 < pe < 0x380 else 0x10000


def main():
    report, cmd = sys.argv[1], sys.argv[2:]
    p = subprocess.Popen(cmd, creationflags=DEBUG_ONLY_THIS_PROCESS, stdin=subprocess.DEVNULL, env={**os.environ, "_NO_DEBUG_HEAP": "1"})   # the normal heap, or the fault may hide
    proc = int(p._handle)
    modules, out = {}, []

    def read(addr, n):
        buf, got = ctypes.create_string_buffer(n), ctypes.c_size_t()
        k.ReadProcessMemory(proc, addr, buf, n, ctypes.byref(got))
        return buf.raw[:got.value]

    def where(addr):
        for base, (size, name) in modules.items():
            if base <= addr < base + size:
                return f"{name}+{addr - base:#x}"
        return None

    ev = ctypes.create_string_buffer(256)
    while True:
        if not k.WaitForDebugEvent(ev, 0xFFFFFFFF):
            break
        code, pid, tid = struct.unpack_from("<III", ev.raw, 0)
        answer = CONTINUE
        if code in (3, 6):                                                   # process created / module loaded
            file, base = struct.unpack_from("<Q", ev.raw, 16)[0], struct.unpack_from("<Q", ev.raw, 32 if code == 3 else 24)[0]
            if code == 3:
                base = struct.unpack_from("<Q", ev.raw, 40)[0]
            modules[base] = (image_size(read, base), path_of(file).replace("/", "\\").split("\\")[-1])
            k.CloseHandle(file)
        elif code == 7:
            modules.pop(struct.unpack_from("<Q", ev.raw, 16)[0], None)
        elif code == 1:
            exc = struct.unpack_from("<I", ev.raw, 16)[0]
            addr = struct.unpack_from("<Q", ev.raw, 32)[0]
            answer = CONTINUE if exc in (0x80000003, 0x4000001F) else NOT_HANDLED
            if exc in FATAL and len(out) < 200:
                th = k.OpenThread(0x1F03FF, False, tid)
                ctx = ctypes.create_string_buffer(716)
                struct.pack_into("<I", ctx, 0, 0x10007)
                k.Wow64GetThreadContext(th, ctx)
                edi, esi, ebx, edx, ecx, eax, ebp, eip, _, _, esp = struct.unpack_from("<11I", ctx.raw, 0x9C)
                k.CloseHandle(th)
                info = struct.unpack_from("<QQ", ev.raw, 48)
                out.append(f"{FATAL[exc]} at {where(addr) or hex(addr)}, {'write' if info[0] == 1 else 'read'} {info[1]:#x}")
                out.append(f"  eax {eax:08x} ebx {ebx:08x} ecx {ecx:08x} edx {edx:08x} esi {esi:08x} edi {edi:08x} ebp {ebp:08x} esp {esp:08x}")
                stack = read(esp, 6000)
                hits = [(i * 4, where(v)) for i, v in enumerate(struct.unpack(f"<{len(stack) // 4}I", stack[:len(stack) // 4 * 4]))]
                out += [f"  esp+{o:#05x} {n}" for o, n in hits if n][:60]
                texts = [t.decode("latin1") for v in struct.unpack(f"<{len(stack) // 4}I", stack[:len(stack) // 4 * 4])[:400]
                         if v > 0x10000 and (t := read(v, 60).split(b"\0")[0]) and len(t) > 4 and all(31 < c < 127 for c in t)]
                out.append("  strings: " + " | ".join(dict.fromkeys(texts)))
                open(report, "w", encoding="utf-8").write("\n".join(out) + "\n")
        elif code == 5:
            k.ContinueDebugEvent(pid, tid, CONTINUE)
            break
        k.ContinueDebugEvent(pid, tid, answer)
    return p.wait()


if __name__ == "__main__":
    sys.exit(main())
