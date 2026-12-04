import assert from "node:assert/strict";
import { test } from "node:test";
import { wrapPlainTextAsHtml } from "./pdf.js";

test("plain-text receipts escape the subject and body", () => {
  const html = wrapPlainTextAsHtml("<b>1</b>", "</title><script>x()</script>");
  assert.ok(!html.includes("<script>"));
  assert.ok(html.includes("<title>&lt;/title&gt;&lt;script&gt;x()&lt;/script&gt;</title>"));
  assert.ok(html.includes("&lt;b&gt;1&lt;/b&gt;"));
});
