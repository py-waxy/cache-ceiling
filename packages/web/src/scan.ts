import fs from "node:fs";
import path from "node:path";

export type PageEntry = {
  path: string;
  revalidate_seconds: number | null;
  shared_seconds?: number | null;
  apis: string[];
};

export type WebManifest = {
  pages: PageEntry[];
};

export class ScanError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ScanError";
  }
}

const PAGE_FILE = /(?:^|[/\\])page\.(?:ts|tsx|js|jsx)$/;
const PAGES_ROUTER_FILE = /\.(?:ts|tsx|js|jsx)$/;
const REVALIDATE =
  /export\s+const\s+revalidate\s*=\s*(?<value>false|\d+)\s*;?/;
const APIS_COMMENT =
  /@cache-ceiling\s+apis=(?<apis>[^\n*]+)/;

export function scanApp(appRoot: string): WebManifest {
  const root = path.resolve(appRoot);
  if (!fs.existsSync(root) || !fs.statSync(root).isDirectory()) {
    throw new ScanError(`app root not found: ${root}`);
  }

  const pages: PageEntry[] = [];
  const appDir = path.join(root, "app");
  const pagesDir = path.join(root, "pages");

  if (fs.existsSync(appDir)) {
    for (const file of walkFiles(appDir)) {
      if (!PAGE_FILE.test(file)) continue;
      const entry = parsePageFile(file, routeFromAppFile(appDir, file));
      if (entry) pages.push(entry);
    }
  }

  if (fs.existsSync(pagesDir)) {
    for (const file of walkFiles(pagesDir)) {
      if (!PAGES_ROUTER_FILE.test(file)) continue;
      const base = path.basename(file);
      if (base.startsWith("_") || base.startsWith("api")) continue;
      if (base === "api" || file.includes(`${path.sep}api${path.sep}`)) continue;
      const route = routeFromPagesFile(pagesDir, file);
      if (route == null) continue;
      const entry = parsePageFile(file, route);
      if (entry) pages.push(entry);
    }
  }

  pages.sort((a, b) => a.path.localeCompare(b.path));
  return { pages };
}

export function generateManifest(
  appRoot: string,
  existing?: WebManifest | null,
): WebManifest {
  const scanned = scanApp(appRoot);
  if (!existing) return scanned;

  const sharedByPath = new Map<string, number | null | undefined>();
  for (const page of existing.pages) {
    if ("shared_seconds" in page) {
      sharedByPath.set(page.path, page.shared_seconds);
    }
  }

  return {
    pages: scanned.pages.map((page) => {
      if (!sharedByPath.has(page.path)) return page;
      return { ...page, shared_seconds: sharedByPath.get(page.path) };
    }),
  };
}

export function manifestsEqual(a: WebManifest, b: WebManifest): boolean {
  return stableStringify(a) === stableStringify(b);
}

export function loadManifest(filePath: string): WebManifest {
  let raw: string;
  try {
    raw = fs.readFileSync(filePath, "utf8");
  } catch {
    throw new ScanError(`web manifest not found: ${filePath}`);
  }
  let data: unknown;
  try {
    data = JSON.parse(raw);
  } catch (err) {
    throw new ScanError(`invalid JSON in ${filePath}: ${String(err)}`);
  }
  if (
    typeof data !== "object" ||
    data === null ||
    !Array.isArray((data as WebManifest).pages)
  ) {
    throw new ScanError(`web manifest must contain a pages array: ${filePath}`);
  }
  return data as WebManifest;
}

export function writeManifest(filePath: string, manifest: WebManifest): void {
  fs.mkdirSync(path.dirname(path.resolve(filePath)), { recursive: true });
  fs.writeFileSync(filePath, `${JSON.stringify(manifest, null, 2)}\n`, "utf8");
}

function parsePageFile(filePath: string, route: string): PageEntry | null {
  const source = fs.readFileSync(filePath, "utf8");
  const revalidateMatch = source.match(REVALIDATE);
  const apisMatch = source.match(APIS_COMMENT);

  if (!revalidateMatch && !apisMatch) {
    return null;
  }
  if (revalidateMatch && !apisMatch) {
    throw new ScanError(
      `${route}: export const revalidate requires @cache-ceiling apis=... (${filePath})`,
    );
  }
  if (!revalidateMatch && apisMatch) {
    throw new ScanError(
      `${route}: @cache-ceiling apis requires export const revalidate (${filePath})`,
    );
  }

  const rawValue = revalidateMatch!.groups!.value;
  const revalidate_seconds = rawValue === "false" ? null : Number(rawValue);
  const apis = apisMatch!.groups!.apis
    .split(",")
    .map((part) => part.trim())
    .filter(Boolean);

  if (apis.length === 0) {
    throw new ScanError(`${route}: @cache-ceiling apis list is empty (${filePath})`);
  }

  return { path: route, revalidate_seconds, apis };
}

function routeFromAppFile(appDir: string, filePath: string): string {
  const rel = path.relative(appDir, path.dirname(filePath));
  if (!rel || rel === ".") return "/";
  const parts = rel.split(path.sep).filter((part) => !part.startsWith("("));
  return `/${parts.join("/")}`;
}

function routeFromPagesFile(pagesDir: string, filePath: string): string | null {
  let rel = path.relative(pagesDir, filePath).replace(/\\/g, "/");
  rel = rel.replace(/\.(?:ts|tsx|js|jsx)$/, "");
  if (rel === "index") return "/";
  if (rel.endsWith("/index")) rel = rel.slice(0, -"/index".length);
  if (rel.startsWith("api/") || rel === "api") return null;
  return `/${rel}`;
}

function walkFiles(dir: string): string[] {
  const out: string[] = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === "node_modules" || entry.name === ".next") continue;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walkFiles(full));
    else out.push(full);
  }
  return out;
}

function stableStringify(manifest: WebManifest): string {
  const pages = [...manifest.pages]
    .map((page) => ({
      path: page.path,
      revalidate_seconds: page.revalidate_seconds,
      ...(page.shared_seconds !== undefined
        ? { shared_seconds: page.shared_seconds }
        : {}),
      apis: [...page.apis],
    }))
    .sort((a, b) => a.path.localeCompare(b.path));
  return JSON.stringify({ pages });
}
