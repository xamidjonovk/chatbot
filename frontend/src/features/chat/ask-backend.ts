import "server-only";

import { z } from "zod";
import { QUESTION_MAX_LENGTH, type Answer } from "./contract";

const DEFAULT_BACKEND = "http://127.0.0.1:8013";
const BACKEND_TIMEOUT_MS = 50_000;

export const questionSchema = z.strictObject({
  question: z.string().trim().min(1).max(QUESTION_MAX_LENGTH),
});

const sourceSchema = z.object({
  id: z.string().min(1),
  model: z.string().min(1),
  cells: z.string().min(1),
  url: z.url({ protocol: /^https$/ }),
  section: z.string().min(1),
});

const answerSchema: z.ZodType<Answer> = z.object({
  status: z.enum(["found", "needs_model", "not_found"]),
  answer: z.string().min(1),
  sources: z.array(sourceSchema),
});

type BackendResult =
  | { ok: true; answer: Answer }
  | { ok: false; status: 422 | 429 | 502 | 503 | 504 };

export async function askBackend(
  question: string,
  requestSignal: AbortSignal,
): Promise<BackendResult> {
  const deadline = AbortSignal.timeout(BACKEND_TIMEOUT_MS);
  try {
    const base = process.env.CHATBOT_API_URL || DEFAULT_BACKEND;
    const response = await fetch(new URL("/api/ask", base), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
      cache: "no-store",
      signal: AbortSignal.any([requestSignal, deadline]),
      redirect: "error",
    });
    if (!response.ok) {
      switch (response.status) {
        case 422:
        case 429:
        case 503:
        case 504:
          return { ok: false, status: response.status };
        default:
          return { ok: false, status: 502 };
      }
    }

    const answer = answerSchema.safeParse(await response.json());
    return answer.success
      ? { ok: true, answer: answer.data }
      : { ok: false, status: 502 };
  } catch {
    return { ok: false, status: deadline.aborted ? 504 : 502 };
  }
}
