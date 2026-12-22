import { readFile, stat } from "node:fs/promises";
import { basename, join } from "node:path";

export const dynamic = "force-dynamic";

// Only serve the existing public assets, never project metadata or .env files.
const admin = basename(process.cwd()) === "backoffice";
const files = admin
  ? ["index.html", "styles.css", "incidents/index.html", "incidents/app.js",
     "incidents/style.css", "suppliers/index.html", "suppliers/directory.js"]
  : ["index.html", "application.html", "styles.css", "i18n.js", "validation.js", "favicon.svg"];
const types: Record<string, string> = {
  html: "text/html", css: "text/css", js: "text/javascript", svg: "image/svg+xml",
};
const source = (file: string) => join(process.cwd(), "source", file);
async function version() {
  const times = await Promise.all(files.map(async file => (await stat(source(file))).mtimeMs));
  return times.join("-");
}

export async function GET(request: Request) {
  const url = new URL(request.url);
  const headers = { "Cache-Control": "no-store" };
  if (url.pathname === "/dev-version") return new Response(await version(), { headers });
  if (admin && ["/", "/backoffice"].includes(url.pathname)) {
    return new Response(null, { status: 307, headers: { Location: "/backoffice/" } });
  }
  let file = url.pathname.slice(1);
  if (admin) file = file.replace(/^backoffice\//, "");
  if (!file || file.endsWith("/")) file += "index.html";
  if (!files.includes(file)) return new Response("Not found", { status: 404 });
  const ext = file.split(".").pop()!;
  let body = await readFile(source(file), "utf8");
  if (ext === "html") {
    // Static HTML lives outside the Next module graph. Refresh when its assets change.
    const watcher = `<script>setInterval(async () => {
      const response = await fetch('/dev-version');
      if (response.ok && await response.text() !== "${await version()}") location.reload();
    }, 1500)</script>`;
    body = body.replace("</body>", watcher + "</body>");
  }
  return new Response(body, { headers: { ...headers, "Content-Type": types[ext] + "; charset=utf-8" } });
}
