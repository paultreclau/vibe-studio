"""Builds a temporary test harness page from index.html (deleted after verification)."""
import pathlib

root = pathlib.Path(__file__).resolve().parent
src = (root.parent / "index.html").read_text(encoding="utf-8")

mock = """  <!-- ===== TEMPORARY TEST HARNESS (removed right after verification) ===== -->
  <script>
    (function () {
      const mem = Object.create(null);
      const shim = {
        getItem: k => (k in mem ? mem[k] : null),
        setItem: (k, v) => { mem[k] = String(v); },
        removeItem: k => { delete mem[k]; },
        clear: () => { for (const k in mem) delete mem[k]; },
        key: i => Object.keys(mem)[i] ?? null,
        get length() { return Object.keys(mem).length; }
      };
      let shimmed = false;
      try {
        Object.defineProperty(window, "localStorage", { configurable: true, get: () => shim });
        shimmed = window.localStorage === shim;
      } catch (e) {}
      window.__harness = { shimmed, calls: [], mem, errors: [] };
      shim.setItem("vibe2_gh_token", "ghp_TESTTOKEN");
      shim.setItem("vibe2_my_apps", JSON.stringify([
        { repo: "vibe-studio", url: "https://paultreclau.github.io/vibe-studio/" },
        { repo: "ai--router", url: "https://paultreclau.github.io/ai--router/" },
        { repo: "my-library", url: "https://paultreclau.github.io/my-library/" }
      ]));
      window.addEventListener("error", e => window.__harness.errors.push(String(e.message)));
      const json = (obj, status = 200) => new Response(JSON.stringify(obj), {
        status, headers: { "Content-Type": "application/json" }
      });
      window.fetch = async function (url, opts = {}) {
        const u = String(url);
        const method = (opts.method || "GET").toUpperCase();
        let body = null;
        try { body = opts.body ? JSON.parse(opts.body) : null; } catch {}
        const h = opts.headers || {};
        window.__harness.calls.push({ url: u, method, body, auth: h.Authorization || h.authorization || "" });
        if (u === "https://api.github.com/user") return json({ login: "paultreclau" });
        if (/^https:\\/\\/api\\.github\\.com\\/user\\/repos/.test(u)) return json([
          { name: "vibe-studio", size: 400, has_pages: true, owner: { login: "paultreclau" } },
          { name: "ai--router", size: 200, has_pages: true, owner: { login: "paultreclau" } },
          { name: "my-library", size: 300, has_pages: true, owner: { login: "paultreclau" } }
        ]);
        const m = u.match(/^https:\\/\\/api\\.github\\.com\\/repos\\/([^/]+)\\/([^/]+)$/);
        if (m && method === "PATCH") {
          const name = body && body.name;
          if (name === "already-taken") return json({ message: "Validation Failed", errors: [{ resource: "Repository", field: "name", message: "has already been taken" }] }, 422);
          return json({ id: 1, name, full_name: "paultreclau/" + name, html_url: "https://github.com/paultreclau/" + name }, 200);
        }
        if (m) return json({ name: m[2] });
        return json({ message: "not mocked " + method + " " + u }, 500);
      };
      const panel = document.createElement("div");
      panel.id = "harnessPanel";
      panel.style.cssText = "position:fixed;bottom:0;left:0;right:0;z-index:99999;background:#001b00;color:#7dff7d;font:10px/1.35 monospace;padding:4px 6px;max-height:34vh;overflow:auto;white-space:pre-wrap;";
      const draw = () => {
        const c = window.__harness.calls.filter(x => x.method === "PATCH" || x.method === "POST" || x.method === "DELETE" || /\\/user$/.test(x.url));
        const rows = window.__harness.calls.map(x => `${x.method} ${x.url}${x.body ? " " + JSON.stringify(x.body) : ""}`).join("\\n");
        panel.textContent = `HARNESS shim=${window.__harness.shimmed} errors=${window.__harness.errors.length}\\n` + rows;
        const list = document.getElementById("myAppsList");
        const info = document.getElementById("renameInfo");
        const rowsHtml = list ? list.innerText.replace(/\\n+/g, " | ") : "";
        const inputVal = document.getElementById("repoNameInput") ? document.getElementById("repoNameInput").value : "";
        const pill = document.getElementById("activeTargetLabel") ? document.getElementById("activeTargetLabel").textContent : "";
        const mem = window.__harness.mem;
        info.textContent = `STATE repoInput=[${inputVal}] pill=[${pill}] KEY_REPO=[${mem.vibe2_repo_name || ""}] APPS_IN_STORAGE=${mem.vibe2_my_apps || ""} | LIST: ${rowsHtml}`;
      };
      document.addEventListener("DOMContentLoaded", () => {
        const info = document.createElement("div");
        info.id = "renameInfo";
        info.style.cssText = "position:fixed;top:0;left:0;right:0;z-index:99999;background:#101020;color:#9ad;font:10px/1.35 monospace;padding:4px 6px;max-height:22vh;overflow:auto;white-space:pre-wrap;";
        document.body.appendChild(info);
        document.body.appendChild(panel);
        draw();
        setInterval(draw, 400);
      });
    })();
  </script>

"""

marker = "  <script>\n    const $ = (id) => document.getElementById(id);"
assert marker in src, "app script marker not found"
out = src.replace(marker, mock + "  <script>\n    const $ = (id) => document.getElementById(id);", 1)
(root / "index.html").write_text(out, encoding="utf-8")
print("wrote", root / "index.html", len(out), "chars")
