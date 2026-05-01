const fs = require("fs");
const http = require("http");
const path = require("path");
const { spawn } = require("child_process");

const root = path.resolve(__dirname, "..");
const host = process.env.HOST || "0.0.0.0";
const port = Number(process.env.PORT || 8000);
const jobsRoot = path.join(root, "server", "jobs");
const uploadsRoot = path.join(root, "server", "uploads");
const types = {
  ".css": "text/css",
  ".html": "text/html",
  ".js": "text/javascript",
  ".png": "image/png",
  ".svg": "image/svg+xml",
};
const jobs = new Map();

fs.mkdirSync(jobsRoot, { recursive: true });
fs.mkdirSync(uploadsRoot, { recursive: true });

function send(res, status, body, type = "text/plain") {
  res.writeHead(status, { "Content-Type": type });
  res.end(body);
}

function sendJson(res, status, body) {
  send(res, status, JSON.stringify(body), "application/json");
}

function readRequest(req, limit = 50 * 1024 * 1024) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    req.on("data", chunk => {
      size += chunk.length;
      if (size > limit) {
        reject(new Error("Upload is too large. Maximum size is 50 MB."));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", () => resolve(Buffer.concat(chunks)));
    req.on("error", reject);
  });
}

function parseMultipart(req, body) {
  const contentType = req.headers["content-type"] || "";
  const match = contentType.match(/boundary=(?:"([^"]+)"|([^;]+))/);
  if (!match) throw new Error("Missing multipart boundary.");
  const boundary = Buffer.from(`--${match[1] || match[2]}`);
  const parts = [];
  let start = body.indexOf(boundary);

  while (start !== -1) {
    start += boundary.length;
    if (body[start] === 45 && body[start + 1] === 45) break;
    if (body[start] === 13 && body[start + 1] === 10) start += 2;
    const headerEnd = body.indexOf(Buffer.from("\r\n\r\n"), start);
    if (headerEnd === -1) break;
    const headerText = body.slice(start, headerEnd).toString("utf8");
    let dataStart = headerEnd + 4;
    let next = body.indexOf(boundary, dataStart);
    if (next === -1) break;
    let dataEnd = next;
    if (body[dataEnd - 2] === 13 && body[dataEnd - 1] === 10) dataEnd -= 2;
    const disposition = headerText.match(/content-disposition:[^\r\n]+/i)?.[0] || "";
    const name = disposition.match(/name="([^"]+)"/)?.[1] || "";
    const filename = disposition.match(/filename="([^"]*)"/)?.[1] || "";
    parts.push({ name, filename, data: body.slice(dataStart, dataEnd) });
    start = next;
  }

  return parts;
}

function makeJobId() {
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}

function runPython(args, onLine) {
  return new Promise((resolve, reject) => {
    const child = spawn("python3", args, { cwd: root });
    let stdout = "";
    let stderr = "";
    child.stdout.on("data", chunk => {
      const text = chunk.toString();
      stdout += text;
      if (onLine) {
        for (const line of text.split(/\r?\n/).filter(Boolean)) onLine(line);
      }
    });
    child.stderr.on("data", chunk => {
      stderr += chunk.toString();
    });
    child.on("error", reject);
    child.on("close", code => resolve({ code, stdout, stderr }));
  });
}

function safeJoin(base, requestPath) {
  const joined = path.normalize(path.join(base, requestPath));
  return joined.startsWith(base) ? joined : null;
}

function isLikelyPptx(buffer) {
  return buffer.length > 4 && buffer[0] === 0x50 && buffer[1] === 0x4b;
}

async function handleUpload(req, res) {
  try {
    const body = await readRequest(req);
    const file = parseMultipart(req, body).find(part => part.name === "pptx" && part.filename);
    if (!file) {
      sendJson(res, 400, { error: "Upload a .pptx file using the pptx form field." });
      return;
    }
    if (!file.filename.toLowerCase().endsWith(".pptx")) {
      sendJson(res, 400, { error: "Only .pptx files are supported." });
      return;
    }
    if (!isLikelyPptx(file.data)) {
      sendJson(res, 400, { error: "The uploaded file does not look like a valid .pptx archive." });
      return;
    }

    const jobId = makeJobId();
    const uploadDir = path.join(uploadsRoot, jobId);
    const jobDir = path.join(jobsRoot, jobId);
    const outputDir = path.join(jobDir, "components");
    fs.mkdirSync(uploadDir, { recursive: true });
    fs.mkdirSync(outputDir, { recursive: true });
    const inputPath = path.join(uploadDir, "input.pptx");
    fs.writeFileSync(inputPath, file.data);

    const analysisRun = await runPython(["pipeline/check_pptx.py", inputPath]);
    let analysis;
    try {
      analysis = JSON.parse(analysisRun.stdout.trim());
    } catch {
      analysis = { suitable: false, errors: ["Suitability check did not return valid JSON."], warnings: [], slides: [] };
    }
    if (analysisRun.code !== 0 && analysis.suitable) {
      analysis.suitable = false;
      analysis.errors = ["Suitability check failed before conversion."];
    }

    if (!analysis.suitable) {
      fs.rmSync(uploadDir, { recursive: true, force: true });
      fs.rmSync(jobDir, { recursive: true, force: true });
      sendJson(res, 422, { error: "This PPTX is not suitable for conversion.", analysis });
      return;
    }

    const job = {
      id: jobId,
      filename: path.basename(file.filename),
      status: "queued",
      message: "Queued for conversion",
      analysis,
      progress: [],
      results: [],
      skipped: [],
      createdAt: new Date().toISOString(),
    };
    jobs.set(jobId, job);
    sendJson(res, 202, { jobId, job });
    startConversion(job, inputPath, outputDir);
  } catch (error) {
    sendJson(res, 500, { error: error.message });
  }
}

function startConversion(job, inputPath, outputDir) {
  job.status = "running";
  job.message = "Converting PPTX to SVG";
  runPython(
    ["pipeline/pptx_to_svg.py", "--input", inputPath, "--output-dir", outputDir, "--json-progress"],
    line => {
      try {
        const event = JSON.parse(line);
        job.progress.push(event);
        if (event.event === "saved") job.results.push(event);
        if (event.event === "skip") job.skipped.push(event);
        if (event.event === "complete") {
          job.status = "complete";
          job.message = `Converted ${event.converted.length} SVG file(s)`;
        }
      } catch {
        job.progress.push({ event: "log", message: line });
      }
    }
  ).then(result => {
    if (result.code !== 0) {
      job.status = "failed";
      job.message = result.stderr || "Conversion failed";
    } else if (job.status !== "complete") {
      job.status = "complete";
      job.message = `Converted ${job.results.length} SVG file(s)`;
    }
  }).catch(error => {
    job.status = "failed";
    job.message = error.message;
  });
}

function handleJob(req, res, pathname) {
  const match = pathname.match(/^\/api\/jobs\/([^/]+)$/);
  if (!match) return false;
  const job = jobs.get(match[1]);
  if (!job) sendJson(res, 404, { error: "Job not found" });
  else sendJson(res, 200, { job });
  return true;
}

function handleJobFile(req, res, pathname) {
  const match = pathname.match(/^\/jobs\/([^/]+)\/components\/([^/]+\.svg)$/);
  if (!match) return false;
  const filePath = safeJoin(path.join(jobsRoot, match[1], "components"), match[2]);
  if (!filePath) {
    send(res, 403, "Forbidden");
    return true;
  }
  fs.readFile(filePath, (error, data) => {
    if (error) send(res, 404, "Not found");
    else send(res, 200, data, "image/svg+xml");
  });
  return true;
}

function removeSvgFiles(directory) {
  if (!fs.existsSync(directory)) return 0;
  let removed = 0;
  for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
    const entryPath = path.join(directory, entry.name);
    if (entry.isDirectory()) {
      removed += removeSvgFiles(entryPath);
    } else if (entry.isFile() && entry.name.toLowerCase().endsWith(".svg")) {
      fs.rmSync(entryPath, { force: true });
      removed += 1;
    }
  }
  return removed;
}

function handleClearSvgs(req, res) {
  const removed = removeSvgFiles(path.join(root, "components")) + removeSvgFiles(jobsRoot);
  for (const job of jobs.values()) {
    job.results = [];
    job.progress.push({ event: "clear", message: "SVG files cleared" });
    if (job.status === "complete") {
      job.status = "cleared";
      job.message = "SVG files cleared";
    }
  }
  sendJson(res, 200, { removed });
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, `http://${host}:${port}`);
  if (req.method === "POST" && url.pathname === "/api/upload") {
    handleUpload(req, res);
    return;
  }
  if (req.method === "DELETE" && url.pathname === "/api/svg-files") {
    handleClearSvgs(req, res);
    return;
  }
  if (req.method === "GET" && handleJob(req, res, url.pathname)) return;
  if ((req.method === "GET" || req.method === "HEAD") && handleJobFile(req, res, url.pathname)) return;
  if (url.pathname === "/") {
    res.writeHead(302, { Location: "/demo/index.html" });
    res.end();
    return;
  }

  let filePath = path.normalize(path.join(root, decodeURIComponent(url.pathname)));

  if (!filePath.startsWith(root)) {
    send(res, 403, "Forbidden");
    return;
  }

  if (fs.existsSync(filePath) && fs.statSync(filePath).isDirectory()) {
    filePath = path.join(filePath, "index.html");
  }

  fs.readFile(filePath, (error, data) => {
    if (error) {
      send(res, 404, "Not found");
      return;
    }
    send(res, 200, data, types[path.extname(filePath)] || "application/octet-stream");
  });
});

server.listen(port, host, () => {
  console.log(`Serving http://${host}:${port}/demo/index.html`);
});
