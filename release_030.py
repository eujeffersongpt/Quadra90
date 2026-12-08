from pathlib import Path
root=Path(__file__).resolve().parent
p=root/'godot'
def edit(path,changes):
    s=path.read_text(encoding='utf8')
    for a,b in changes:
        if a not in s: raise RuntimeError(f"{path}: missing {a}")
        s=s.replace(a,b)
    path.write_text(s,encoding='utf8')
edit(p/'project.godot',[('config/version="0.1.7"','config/version="0.3.0"')])
edit(p/'export_presets.cfg',[('0.1.7','0.3.0'),('version/code=17','version/code=30'),('com.quadra90.prototype','com.quadra90.prototype.test030'),('package/name="Quadra 90"','package/name="Quadra 90 Teste 0.3"')])
edit(root/'Validar_e_Exportar.py',[('0.1.7','0.3.0')])
edit(p/'telemetry.gd',[('"version":"0.2.0"','"version":"0.3.0"')])
print("Candidato 0.3.0: ARM64, instalação separada, debug; sem publicar.")
