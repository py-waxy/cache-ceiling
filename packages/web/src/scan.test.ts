import assert from "node:assert/strict";
import path from "node:path";
import { describe, it } from "node:test";
import { fileURLToPath } from "node:url";

import {
  ScanError,
  generateManifest,
  loadManifest,
  manifestsEqual,
  scanApp,
} from "./scan.js";

const here = path.dirname(fileURLToPath(import.meta.url));
const testdata = path.resolve(here, "../testdata");

describe("scanApp", () => {
  it("reads revalidate and apis from an App Router page", () => {
    const manifest = scanApp(path.join(testdata, "pass"));
    assert.deepEqual(manifest, {
      pages: [
        {
          path: "/products/[slug]",
          revalidate_seconds: 60,
          apis: ["/api/products/{slug}/"],
        },
      ],
    });
  });

  it("fails when revalidate is present without apis", () => {
    assert.throws(
      () => scanApp(path.join(testdata, "missing-apis")),
      (err: unknown) => err instanceof ScanError && /apis/.test(err.message),
    );
  });
});

describe("generateManifest", () => {
  it("preserves shared_seconds from an existing manifest", () => {
    const existing = {
      pages: [
        {
          path: "/products/[slug]",
          revalidate_seconds: 60,
          shared_seconds: 60,
          apis: ["/api/products/{slug}/"],
        },
      ],
    };
    const manifest = generateManifest(path.join(testdata, "pass"), existing);
    assert.equal(manifest.pages[0]?.shared_seconds, 60);
  });
});

describe("verify helpers", () => {
  it("matches the committed pass fixture", () => {
    const root = path.join(testdata, "pass");
    const committed = loadManifest(path.join(root, "web-ceilings.json"));
    const scanned = generateManifest(root, committed);
    assert.equal(manifestsEqual(committed, scanned), true);
  });

  it("detects drift", () => {
    const root = path.join(testdata, "drift");
    const committed = loadManifest(path.join(root, "web-ceilings.json"));
    const scanned = generateManifest(root, committed);
    assert.equal(manifestsEqual(committed, scanned), false);
    assert.equal(scanned.pages[0]?.revalidate_seconds, 3600);
  });
});
