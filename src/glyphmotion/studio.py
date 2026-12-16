"""Lightweight local web preview studio for glyphmotion specs (stdlib http.server)."""
import io, json, os, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
from PIL import Image
from .scene import Scene

_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><title>glyphmotion studio</title>
<style>
  body{margin:0;font:14px/1.4 ui-monospace,monospace;background:#0d1117;color:#e6edf3;display:grid;grid-template-columns:1fr 1fr;height:100vh}
  #left{display:flex;flex-direction:column;padding:12px;gap:8px;border-right:1px solid #30363d}
  textarea{flex:1;background:#161b22;color:#e6edf3;border:1px solid #30363d;border-radius:6px;padding:10px;font:13px/1.45 ui-monospace,monospace;resize:none}
  #right{display:flex;flex-direction:column;align-items:center;justify-content:center;padding:12px;gap:10px;overflow:auto}
  img{max-width:100%;max-height:78vh;border:1px solid #30363d;border-radius:6px;background:#000}
  .row{display:flex;gap:8px;align-items:center;width:100%}
  button{background:#238636;color:#fff;border:0;border-radius:6px;padding:6px 12px;cursor:pointer;font:inherit}
  #err{color:#f85149;min-height:1.2em;font-size:12px}
</style></head><body>
<div id="left">
  <div class="row"><strong>glyphmotion studio</strong><button onclick="renderFrame()">Render</button><span id="err"></span></div>
  <textarea id="spec"></textarea>
  <div class="row"><label>t = <span id="tv">0.00</span>s</label><input id="scrubber" type="range" min="0" max="5" step="0.05" value="0" style="flex:1" oninput="tv.textContent=Number(this.value).toFixed(2);renderFrame()"></div>
</div>
<div id="right"><img id="preview" alt="preview"></div>
<script>
const sp = document.getElementById('spec'), sc = document.getElementById('scrubber'), err = document.getElementById('err'), img = document.getElementById('preview');
fetch('/spec').then(r=>r.text()).then(t=>{sp.value=t; try{sc.max=JSON.parse(t).duration||5}catch{} renderFrame()});
async function renderFrame(){
  err.textContent='';
  try{
    const obj = JSON.parse(sp.value); sc.max = obj.duration || 5;
    const r = await fetch('/frame?t='+encodeURIComponent(sc.value), {method:'POST', headers:{'Content-Type':'application/json'}, body:sp.value});
    if(!r.ok){ err.textContent = await r.text(); return; }
    img.src = URL.createObjectURL(await r.blob());
  }catch(e){ err.textContent = e.message; }
}
</script></body></html>"""


def serve(spec_path=None, port=8765, open_browser=True):
    base_dir = os.path.dirname(os.path.abspath(spec_path)) if spec_path else "."
    default_spec = open(spec_path, encoding="utf-8").read() if spec_path else json.dumps(
        {"size": [720, 900], "fps": 30, "duration": 3.0, "palette": "terminal",
         "layers": [{"type": "field", "kind": "plasma", "opacity": 0.35},
                    {"type": "big_text", "text": "HELLO\nSTUDIO", "size": 120, "rect": [40, 260, 640, 300]}]}, indent=2)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/":
                b = _HTML.encode("utf-8")
                self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(b)
            elif u.path == "/spec":
                b = default_spec.encode("utf-8")
                self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b)
            else:
                self.send_response(404); self.end_headers()

        def do_POST(self):
            u = urlparse(self.path)
            if u.path != "/frame":
                self.send_response(404); self.end_headers(); return
            t = float(parse_qs(u.query).get("t", ["0"])[0])
            n = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(n).decode("utf-8")
            try:
                sc = Scene(json.loads(raw), base_dir=base_dir)
                buf = io.BytesIO()
                Image.fromarray(sc.frame(t)).save(buf, format="PNG")
                self.send_response(200); self.send_header("Content-Type", "image/png"); self.end_headers(); self.wfile.write(buf.getvalue())
            except Exception as e:
                b = str(e).encode("utf-8")
                self.send_response(400); self.send_header("Content-Type", "text/plain"); self.end_headers(); self.wfile.write(b)

    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"glyphmotion studio running at {url} (Ctrl+C to stop)")
    if open_browser:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
