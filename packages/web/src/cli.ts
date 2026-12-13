#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import process from "node:process";

import {
  ScanError,
  generateManifest,
  loadManifest,
  manifestsEqual,
  writeManifest,
} from "./scan.js";

function usage(): never {
  console.error(`Usage:
  cache-ceiling-web generate --app <next-root> --output <web-ceilings.json>
  cache-ceiling-web verify --app <next-root> --web <web-ceilings.json>`);
  process.exit(2);
}

function readArg(args: string[], name: string): string | undefined {
  const index = args.indexOf(name);
  if (index === -1) return undefined;
  return args[index + 1];
}

function main(argv: string[]): number {
  const [command, ...rest] = argv;
  if (command !== "generate" && command !== "verify") {
    usage();
  }

  try {
    if (command === "generate") {
      const app = readArg(rest, "--app");
      const output = readArg(rest, "--output");
      if (!app || !output) usage();
      const existingPath = path.resolve(output);
      const existing = fs.existsSync(existingPath)
        ? loadManifest(existingPath)
        : null;
      const manifest = generateManifest(app, existing);
      writeManifest(output, manifest);
      return 0;
    }

    const app = readArg(rest, "--app");
    const web = readArg(rest, "--web");
    if (!app || !web) usage();
    const committed = loadManifest(web);
    const scanned = generateManifest(app, committed);
    if (manifestsEqual(committed, scanned)) {
      return 0;
    }
    console.error("cache-ceiling-web: web-ceilings.json does not match Next.js source");
    console.error("Committed:");
    console.error(JSON.stringify(committed, null, 2));
    console.error("From source:");
    console.error(JSON.stringify(scanned, null, 2));
    return 1;
  } catch (err) {
    if (err instanceof ScanError) {
      console.error(`cache-ceiling-web: ${err.message}`);
      return 2;
    }
    throw err;
  }
}

process.exit(main(process.argv.slice(2)));
