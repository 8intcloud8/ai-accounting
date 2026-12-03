import { randomUUID } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { Readable, Transform } from "node:stream";
import { pipeline } from "node:stream/promises";
import { mapWithConcurrency } from "./concurrency.js";
import { buildFilename, dedupeFilename } from "./filenames.js";
import { appendManifestRows, type ManifestRow } from "./manifest.js";
import { renderHtmlToPdf, wrapPlainTextAsHtml } from "./pdf.js";
import { expandHome } from "./paths.js";
import { toDisplayDate } from "./dates.js";
import { categoryLabel } from "./category.js";
import type {
  BillCategory,
  McpSaveBillItemInput,
  SaveBillsFailedItem,
  SaveBillsSavedItem,
  SaveBillsStructured,
} from "./saveTypes.js";

const SAVE_CONCURRENCY = Number(process.env.SAVE_CONCURRENCY ?? 5) || 5;
const DEFAULT_ROOT = process.env.BILLS_ROOT_DEFAULT ?? "~/Documents/Bills";
const MAX_MCP_ATTACHMENT_BYTES = 100 * 1024 * 1024;

function removeIfExists(p: string): void {
  try {
    fs.rmSync(p, { force: true });
  } catch {
    // best-effort cleanup only
  }
}

/** Retries `fn` once on failure. `fn` writes only to `privatePath`, a file this
 * attempt owns, so cleanup never touches a file another save created. Returns
 * the failure reason if both attempts fail. */
async function attemptWithOneRetry(
  fn: () => Promise<void>,
  privatePath: string,
): Promise<{ ok: true } | { ok: false; reason: string }> {
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      await fn();
      return { ok: true };
    } catch (e) {
      removeIfExists(privatePath);
      if (attempt === 1) {
        return { ok: false, reason: e instanceof Error ? e.message : String(e) };
      }
    }
  }
  return { ok: false, reason: "unreachable" };
}

/** A hidden file in the destination folder that only this attempt writes to. */
function privateTempPath(folderPath: string, ext: string): string {
  return path.join(folderPath, `.saving-${randomUUID()}${ext}`);
}

function publishOnce(source: string, dest: string): void {
  try {
    fs.linkSync(source, dest); // atomic, and fails if dest exists
  } catch (e) {
    const code = (e as NodeJS.ErrnoException).code;
    if (code !== "EPERM" && code !== "ENOTSUP" && code !== "EXDEV" && code !== "ENOSYS") throw e;
    fs.copyFileSync(source, dest, fs.constants.COPYFILE_EXCL); // folders without hard links
  }
}

/** Moves a finished private file to its name without overwriting anything: if
 * another save took the name meanwhile, the next free "-2", "-3"... is used. */
function publish(source: string, folderPath: string, wanted: string, usedFilenames: Set<string>): string {
  let filename = wanted;
  try {
    for (;;) {
      try {
        publishOnce(source, path.join(folderPath, filename));
        usedFilenames.add(filename);
        return filename;
      } catch (e) {
        if ((e as NodeJS.ErrnoException).code !== "EEXIST") throw e;
        usedFilenames.add(filename);
        filename = dedupeFilename(wanted, usedFilenames);
      }
    }
  } finally {
    removeIfExists(source);
  }
}

/** Writes with `write(tempPath)`, retrying once, then publishes. Returns the
 * name actually used, which can differ from `wanted` when saves overlap. */
async function saveFile(
  write: (tempPath: string) => Promise<void>,
  folderPath: string,
  wanted: string,
  usedFilenames: Set<string>,
): Promise<{ filename: string; result: { ok: true } | { ok: false; reason: string } }> {
  const dot = wanted.lastIndexOf(".");
  const tempPath = privateTempPath(folderPath, dot < 0 ? "" : wanted.slice(dot));
  const result = await attemptWithOneRetry(() => write(tempPath), tempPath);
  if (!result.ok) return { filename: wanted, result };
  try {
    return { filename: publish(tempPath, folderPath, wanted, usedFilenames), result };
  } catch (e) {
    return { filename: wanted, result: { ok: false, reason: e instanceof Error ? e.message : String(e) } };
  }
}

interface ThreadOutcome {
  saved: SaveBillsSavedItem[];
  failed: SaveBillsFailedItem[];
  manifestRows: ManifestRow[];
  inlineConverted: boolean;
}

async function downloadMcpAttachment(downloadUrl: string, destPath: string): Promise<void> {
  const url = new URL(downloadUrl);
  if (url.protocol !== "https:" ||
      !/^[a-z0-9-]+\.oaiusercontent\.com$/i.test(url.hostname) ||
      !url.pathname.startsWith("/files/")) {
    throw new Error("Attachment URL is not an approved Gmail MCP file link.");
  }
  const response = await fetch(url, { redirect: "error", signal: AbortSignal.timeout(60_000) });
  if (!response.ok || !response.body) throw new Error(`Attachment download failed (${response.status}).`);
  const declaredSize = Number(response.headers.get("content-length"));
  if (declaredSize > MAX_MCP_ATTACHMENT_BYTES) throw new Error("Attachment exceeds 100 MB limit.");
  let bytes = 0;
  const limiter = new Transform({
    transform(chunk: Buffer, _encoding, callback) {
      bytes += chunk.length;
      callback(bytes > MAX_MCP_ATTACHMENT_BYTES ? new Error("Attachment exceeds 100 MB limit.") : null, chunk);
    },
  });
  await pipeline(
    Readable.fromWeb(response.body as Parameters<typeof Readable.fromWeb>[0]),
    limiter,
    fs.createWriteStream(destPath, { flags: "wx" }),
  );
  if (bytes === 0) throw new Error("Attachment download was empty.");
}

async function processMcpItem(
  item: McpSaveBillItemInput,
  categoryLbl: string,
  folderPath: string,
  usedFilenames: Set<string>,
): Promise<ThreadOutcome> {
  const { threadId, date: isoDate, vendor, subject, attachments } = item;
  const gmailLink = `https://mail.google.com/mail/u/0/#all/${threadId}`;
  const foundVia = item.foundVia.join(", ") || "gmail-mcp";
  const saved: SaveBillsSavedItem[] = [];
  const failed: SaveBillsFailedItem[] = [];
  const manifestRows: ManifestRow[] = [];
  let inlineConverted = false;

  function record(filename: string, result: { ok: true } | { ok: false; reason: string }) {
    manifestRows.push({
      date: toDisplayDate(isoDate), vendor, subject, category: categoryLbl,
      filename, gmailLink, foundVia, status: result.ok ? "saved" : "failed",
    });
    if (result.ok) saved.push({ vendor, date: isoDate, filename });
    else failed.push({ vendor, date: isoDate, subject, reason: result.reason });
  }

  if (attachments.length > 0) {
    for (const attachment of attachments) {
      const rawName = attachment.filename || "attachment";
      const dot = rawName.lastIndexOf(".");
      const wanted = dedupeFilename(buildFilename({
        isoDate, vendor, subject,
        ext: dot < 0 ? "" : rawName.slice(dot),
        originalBaseName: dot < 0 ? rawName : rawName.slice(0, dot),
      }), usedFilenames);
      const { filename, result } = await saveFile(
        (tempPath) => downloadMcpAttachment(attachment.downloadUrl, tempPath), folderPath, wanted, usedFilenames,
      );
      record(filename, result);
    }
  } else {
    const wanted = dedupeFilename(buildFilename({
      isoDate, vendor, subject, ext: ".pdf", originalBaseName: subject,
    }), usedFilenames);
    const { filename, result } = await saveFile(async (tempPath) => {
      if (!item.html && !item.text) throw new Error("No inline email body was supplied by Gmail MCP.");
      await renderHtmlToPdf(item.html || wrapPlainTextAsHtml(item.text || "", subject), tempPath);
      if (fs.statSync(tempPath).size === 0) throw new Error("wrote 0 bytes");
    }, folderPath, wanted, usedFilenames);
    inlineConverted = result.ok;
    record(filename, result);
  }
  return { saved, failed, manifestRows, inlineConverted };
}

export async function runSaveBillsFromMcp(
  items: McpSaveBillItemInput[],
  category: BillCategory,
  dateRangeTag: string,
  rootFolder: string,
): Promise<SaveBillsStructured> {
  const resolvedRoot = path.resolve(expandHome(rootFolder?.trim() || DEFAULT_ROOT));
  const folderPath = path.resolve(resolvedRoot, categoryLabel(category), dateRangeTag);
  if (folderPath !== resolvedRoot && !folderPath.startsWith(resolvedRoot + path.sep)) {
    throw new Error(`Resolved save folder (${folderPath}) escapes root_folder (${resolvedRoot})`);
  }
  fs.mkdirSync(folderPath, { recursive: true });
  const usedFilenames = new Set<string>(fs.readdirSync(folderPath));
  const outcomes = await mapWithConcurrency(items, SAVE_CONCURRENCY, (item) =>
    processMcpItem(item, categoryLabel(category), folderPath, usedFilenames),
  );
  const saved = outcomes.flatMap((o) => o.saved);
  const failed = outcomes.flatMap((o) => o.failed);
  const manifestRows = outcomes.flatMap((o) => o.manifestRows);
  if (manifestRows.length > 0) appendManifestRows(folderPath, manifestRows);
  return {
    savedCount: saved.length,
    failedCount: failed.length,
    inlineConvertedCount: outcomes.filter((o) => o.inlineConverted).length,
    folderPath, saved, failed,
  };
}
