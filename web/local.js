"use strict";
/* GitHub Pages build: answers the app's /api calls inside the browser by running the Python code with Pyodide.
   Nothing the visitor types leaves the device. (Speech goes to the browser's own speech service.) */
window.LOCAL = (() => {
  const base = new URL(".", document.currentScript.src.replace(/static\/[^/]*$/, "")), PY = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
  let handle = null;
  const ready = (async () => {
    await new Promise((ok, bad) => { const s = document.createElement("script"); s.src = PY + "pyodide.js"; s.onload = ok; s.onerror = () => bad(new Error("offline")); document.head.append(s); });
    const py = await loadPyodide({ indexURL: PY });
    const zip = await (await fetch(new URL("static/app.zip", base))).arrayBuffer();
    py.unpackArchive(zip, "zip", { extractDir: "/home/pyodide/khadya" });
    py.runPython("import sys; sys.path.insert(0, '/home/pyodide/khadya'); import browser");
    handle = py.runPython("browser.handle");
    LOCAL.ok = true;
  })();
  const hex = async (blob) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", await blob.arrayBuffer()))].map((b) => b.toString(16).padStart(2, "0")).join("");
  async function raw(path, body, method) {
    await ready;
    const file = body instanceof Blob;
    try { return handle(method, path, body && !file ? JSON.stringify(body) : "", file ? await hex(body) : ""); } catch (e) { throw Object.assign(new Error(String(e)), { status: /KeyError/.test(String(e)) ? 404 : 500 }); }
  }
  return {
    ok: false, ready,
    async api(path, body, method) {
      if (path === "/api/info") return (await fetch(new URL("static/info.json", base))).json();
      if (path === "/api/speech/recorded") return (await fetch(new URL("static/speech-summary.json", base))).json();
      return JSON.parse(await raw(path, body, method));
    },
    sample: (name) => fetch(new URL(`samples/${name}`, base)),
    /* Open or save what the server would have sent as a page or a file. */
    async open(path, name) {
      const w = name ? null : window.open("", "_blank");            // opened now, while the click still allows it
      let text = await raw(path, null, "GET");
      if (!name) text = text.replaceAll('"/static/', `"${new URL("static/", base)}`);
      const url = URL.createObjectURL(new Blob([text], { type: name ? "application/json" : "text/html" }));
      if (w) w.location = url; else { const a = document.createElement("a"); a.href = url; a.download = name; a.click(); }
      setTimeout(() => URL.revokeObjectURL(url), 60000);
    },
  };
})();
