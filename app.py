from flask import Flask, request, redirect, send_file
import requests, threading, os

app = Flask(__name__)

FUENTES_FILE = "fuentes_iptv.txt"
LISTA_FILE   = "static/lista.m3u"

os.makedirs("static", exist_ok=True)

def leer_fuentes():
    if not os.path.exists(FUENTES_FILE):
        return []
    with open(FUENTES_FILE) as f:
        return [l.strip() for l in f if l.strip() and not l.startswith("#")]

def generar_lista():
    todas = ["#EXTM3U"]
    for url in leer_fuentes():
        try:
            r = requests.get(url, timeout=15)
            lineas = [l for l in r.text.splitlines() if not l.startswith("#EXTM3U")]
            todas += lineas
        except Exception as e:
            print(f"Error: {url} → {e}")
    with open(LISTA_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(todas))

@app.route("/")
def index():
    return redirect("/iptv")

@app.route("/iptv")
def panel():
    fuentes = leer_fuentes()
    items = "".join(f'<li>{u} <a href="/iptv/eliminar?url={u}">[❌ quitar]</a></li>' for u in fuentes)
    return f"""
    <html><head><title>IPTV Manager</title></head>
    <body style="font-family:sans-serif;max-width:600px;margin:40px auto">
      <h2>📺 IPTV - Gestor de Fuentes</h2>
      <form method="POST" action="/iptv/agregar">
        <input name="url" placeholder="http://servidor.xyz/lista.m3u"
               style="width:70%;padding:8px">
        <button type="submit" style="padding:8px 16px">Agregar</button>
      </form>
      <h3>Fuentes activas ({len(fuentes)})</h3>
      <ul>{items}</ul>
      <form method="POST" action="/iptv/actualizar">
        <button style="padding:10px 20px;background:green;color:white;border:none;cursor:pointer">
          🔄 Actualizar lista ahora
        </button>
      </form>
      <hr>
      <p>🔗 URL para 9xtream:<br>
         <code id="url">https://TU-APP.railway.app/iptv/lista.m3u</code></p>
    </body></html>
    """

@app.route("/iptv/agregar", methods=["POST"])
def agregar():
    url = request.form.get("url", "").strip()
    if url:
        with open(FUENTES_FILE, "a") as f:
            f.write(url + "\n")
        threading.Thread(target=generar_lista).start()
    return redirect("/iptv")

@app.route("/iptv/eliminar")
def eliminar():
    url = request.args.get("url", "").strip()
    fuentes = [f for f in leer_fuentes() if f != url]
    with open(FUENTES_FILE, "w") as f:
        f.write("\n".join(fuentes) + "\n")
    threading.Thread(target=generar_lista).start()
    return redirect("/iptv")

@app.route("/iptv/actualizar", methods=["POST"])
def actualizar():
    threading.Thread(target=generar_lista).start()
    return redirect("/iptv")

@app.route("/iptv/lista.m3u")
def lista():
    if not os.path.exists(LISTA_FILE):
        generar_lista()
    return send_file(LISTA_FILE, mimetype="audio/x-mpegurl")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)