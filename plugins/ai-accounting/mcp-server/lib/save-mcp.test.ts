import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { test } from "node:test";
import { runSaveBillsFromMcp } from "./save.js";
import { buildFilename } from "./filenames.js";

test("MCP save streams attachments, dedupes filenames, and writes manifest", async () => {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "bill-mcp-save-"));
  const originalFetch = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = async () => {
    calls++;
    return new Response("PDF bytes", { headers: { "content-length": "9" } });
  };
  try {
    const item = {
      threadId: "thread1", date: "2026-09-15", vendor: "Vendor", subject: "Invoice",
      foundVia: ["keyword"],
      attachments: [{ filename: "invoice.pdf", downloadUrl: "https://sdmntprcentralus.oaiusercontent.com/files/example/raw" }],
    };
    const result = await runSaveBillsFromMcp([item, { ...item, threadId: "thread2" }], "business", "2026-09-01_2026-09-30", temp);
    assert.equal(result.savedCount, 2);
    assert.equal(result.failedCount, 0);
    assert.equal(calls, 2);
    assert.notEqual(result.saved[0].filename, result.saved[1].filename);
    for (const saved of result.saved) assert.equal(fs.readFileSync(path.join(result.folderPath, saved.filename), "utf8"), "PDF bytes");
    assert.equal(fs.readFileSync(path.join(result.folderPath, "manifest.csv"), "utf8").match(/saved/g)?.length, 2);
  } finally {
    globalThis.fetch = originalFetch;
    fs.rmSync(temp, { recursive: true, force: true });
  }
});

test("MCP save rejects foreign links and cleans up empty downloads after one retry", async () => {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "bill-mcp-fail-"));
  const originalFetch = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = async () => { calls++; return new Response(""); };
  try {
    const base = {
      date: "2026-09-15", vendor: "Vendor", subject: "Invoice", foundVia: ["keyword"],
    };
    const result = await runSaveBillsFromMcp([
      { ...base, threadId: "bad", attachments: [{ filename: "bad.pdf", downloadUrl: "https://example.com/files/malicious" }] },
      { ...base, threadId: "empty", attachments: [{ filename: "empty.pdf", downloadUrl: "https://sdmntprcentralus.oaiusercontent.com/files/empty/raw" }] },
    ], "business", "2026-09-01_2026-09-30", temp);
    assert.equal(result.savedCount, 0);
    assert.equal(result.failedCount, 2);
    assert.equal(calls, 2);
    assert.deepEqual(fs.readdirSync(result.folderPath), ["manifest.csv"]);
  } finally {
    globalThis.fetch = originalFetch;
    fs.rmSync(temp, { recursive: true, force: true });
  }
});

test("concurrent MCP saves into one folder never overwrite or delete each other's files", async () => {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "bill-mcp-race-"));
  const originalFetch = globalThis.fetch;
  let release!: () => void;
  const gate = new Promise<void>((resolve) => { release = resolve; });
  let calls = 0;
  globalThis.fetch = async (input) => {
    calls++;
    if (calls === 2) release();
    await gate; // both saves have reserved names from the same folder listing
    const body = String(input).includes("/a/") ? "AAAA" : "BBBB";
    return new Response(body, { headers: { "content-length": "4" } });
  };
  try {
    const item = (id: string) => ({
      threadId: id, date: "2026-09-15", vendor: "Vendor", subject: "Invoice", foundVia: ["keyword"],
      attachments: [{ filename: "invoice.pdf", downloadUrl: `https://x.oaiusercontent.com/files/${id}/raw` }],
    });
    const [a, b] = await Promise.all([
      runSaveBillsFromMcp([item("a")], "business", "2026-09-01_2026-09-30", temp),
      runSaveBillsFromMcp([item("b")], "business", "2026-09-01_2026-09-30", temp),
    ]);
    assert.equal(a.savedCount + b.savedCount, 2);
    assert.notEqual(a.saved[0].filename, b.saved[0].filename);
    assert.equal(fs.readFileSync(path.join(a.folderPath, a.saved[0].filename), "utf8"), "AAAA");
    assert.equal(fs.readFileSync(path.join(b.folderPath, b.saved[0].filename), "utf8"), "BBBB");
    assert.deepEqual(fs.readdirSync(a.folderPath).filter((f) => f.startsWith(".")), []);
  } finally {
    globalThis.fetch = originalFetch;
    fs.rmSync(temp, { recursive: true, force: true });
  }
});

test("a failed MCP save never removes a file it did not create", async () => {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "bill-mcp-own-"));
  const originalFetch = globalThis.fetch;
  let folder = "";
  globalThis.fetch = async () => {
    // Another save publishes the same name while this one is downloading.
    fs.writeFileSync(path.join(folder, buildFilename({
      isoDate: "2026-09-15", vendor: "Vendor", subject: "Invoice", ext: ".pdf", originalBaseName: "invoice",
    })), "theirs");
    return new Response("");
  };
  try {
    folder = path.join(temp, "Business", "2026-09-01_2026-09-30");
    fs.mkdirSync(folder, { recursive: true });
    const result = await runSaveBillsFromMcp([{
      threadId: "t", date: "2026-09-15", vendor: "Vendor", subject: "Invoice", foundVia: ["keyword"],
      attachments: [{ filename: "invoice.pdf", downloadUrl: "https://x.oaiusercontent.com/files/t/raw" }],
    }], "business", "2026-09-01_2026-09-30", temp);
    assert.equal(result.failedCount, 1);
    const left = fs.readdirSync(folder).filter((f) => f !== "manifest.csv");
    assert.ok(left.length >= 1);
    for (const name of left) assert.equal(fs.readFileSync(path.join(folder, name), "utf8"), "theirs");
  } finally {
    globalThis.fetch = originalFetch;
    fs.rmSync(temp, { recursive: true, force: true });
  }
});
