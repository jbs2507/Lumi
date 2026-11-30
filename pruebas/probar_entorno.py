"""probar_entorno.py — Comprueba que las librerías de Lumi están instaladas (tarea T02).

Uso:  python pruebas/probar_entorno.py
Guarda una captura de la salida como evidencia de T02.
"""
import sys

print("Python", sys.version.split()[0])
for nombre in ("cv2", "numpy", "pandas", "sklearn", "matplotlib"):
    try:
        modulo = __import__(nombre)
        print("OK    ", nombre, getattr(modulo, "__version__", ""))
    except ImportError:
        print("FALTA ", nombre, "-> pip install -r requirements.txt")

try:
    import tkinter
    raiz = tkinter.Tk()
    raiz.title("Lumi — prueba")
    tkinter.Label(raiz, text="Tkinter funciona", padx=40, pady=30).pack()
    raiz.after(1500, raiz.destroy)      # se cierra sola
    raiz.mainloop()
    print("OK     tkinter", tkinter.TkVersion)
except Exception as error:
    print("FALTA  tkinter:", error)
