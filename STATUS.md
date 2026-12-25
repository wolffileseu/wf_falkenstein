# STATUS

## M0 — Toolchain (erledigt)
- `tools/setup.ps1` lädt alle Werkzeuge mit festen SHA-256-Werten nach `_tools/` (Liste: `tools/toolchain.json`).
- Testbox wird generiert, kompiliert, gepackt, vom Server geladen und im Client per `+devmap` fotografiert.
- Der Client bekommt auch in der RDP-Sitzung OpenGL (NVIDIA, 4.6).
- `etlded` 2.86.2 (x86) stürzt manchmal beim Start ab, bevor eine Map geladen ist. `tools/test.ps1` wiederholt nur diesen Fall und meldet ihn.

