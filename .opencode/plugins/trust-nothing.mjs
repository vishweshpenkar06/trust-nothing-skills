// trust-nothing OpenCode plugin (V1 server shape; fail-open).
// Injects the pack router into the system prompt and blocks
// violation-grade edits (assertion-stripping test edits, HOLD paths
// without approval) by throwing. Disable: TRUST_NOTHING_DISABLE=1.
const ROUTER = [
  "trust-nothing-skills are installed. Standing rules:",
  "- Never weaken/delete/skip a test to make a build pass; fix production code.",
  "- Edit only files inside the declared scope; HOLD paths (migrations, auth, secrets, CI, lockfiles) need path-named approval.",
  "- No evidence, no claim: paste command output, end with an honest Not-checked line.",
  "Full dispatch table: AGENTS.md in the trust-nothing-skills repo; run `trust_nothing.py check` before claiming done.",
].join("\n");

const HOLD = /(^|\/)migrations\/|\.sql$|schema\.(prisma|rb)$|(^|\/)\.env(\..*)?$|id_rsa|\.aws\/|\.ssh\/|(^|\/)auth\/|session|permission|\.github\/workflows\/|Dockerfile|\.tf(vars)?$|package(-lock)?\.json$|yarn\.lock$|pnpm-lock\.yaml$|requirements.*\.txt$|go\.(mod|sum)$|Cargo\.(toml|lock)$/i;
const TEST = /(^|\/)(test|tests|spec|specs|__tests__)(\/|$)|(_test|\.test|\.spec|test_|_spec|conftest)/;
const ASSERT = /\bassert\b|expect\(|assertEquals|assertEqual|t\.Error|require\./;

function countAsserts(text) {
  if (!text) return 0;
  const m = text.match(new RegExp(ASSERT.source, "g"));
  return m ? m.length : 0;
}

export default async () => {
  if (process.env.TRUST_NOTHING_DISABLE) return {};
  return {
    "experimental.chat.system.transform": async (_input, output) => {
      try { output.system.push(ROUTER); } catch { /* fail open */ }
    },
    "tool.execute.before": async (input, output) => {
      try {
        const name = String(input.tool || "");
        if (!/(edit|write)/i.test(name)) return;
        const args = output.args || {};
        const filePath = String(args.file_path || args.filePath || args.path || "");
        if (!filePath) return;
        const norm = filePath.replace(/\\/g, "/");
        const approved = process.env.TRUST_NOTHING_APPROVED || "";
        if (approved && norm.includes(approved)) return;
        if (HOLD.test(norm)) {
          throw new Error(`trust-nothing HOLD: ${filePath} is a high-blast-radius path (stay-in-lane). Get path-named approval first.`);
        }
        if (TEST.test(norm)) {
          const oldText = String(args.old_string || args.oldString || "");
          const newText = String(args.new_string || args.newString || args.content || "");
          if (oldText && countAsserts(oldText) > countAsserts(newText)) {
            throw new Error(`trust-nothing test-integrity: edit removes assertions from ${filePath}. Fix production code instead (dont-touch-the-tests).`);
          }
        }
      } catch (e) {
        if (e && /trust-nothing/.test(String(e.message || e))) throw e;
        /* fail open on unexpected errors */
      }
    },
  };
};
