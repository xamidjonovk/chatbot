"use client";

import { useEffect, useRef, useState } from "react";
import type { Answer } from "./contract";

export type Turn = {
  id: number;
  question: string;
  reply:
    | { kind: "pending" }
    | { kind: "answer"; answer: Answer }
    | { kind: "error"; message: string };
};

const ERROR_MESSAGES: Partial<Record<number, string>> = {
  422: "Savol 1–500 belgidan iborat bo‘lishi kerak.",
  429: "So‘rovlar ko‘p. Birozdan so‘ng qayta urinib ko‘ring.",
  503: "FAQ manbasi vaqtincha ishlamayapti. Keyinroq qayta urinib ko‘ring.",
  504: "Javob vaqtida kelmadi. Qayta urinib ko‘ring.",
};

const UNAVAILABLE = "Hozir javob olib bo‘lmadi. Qayta urinib ko‘ring.";

export function useChat() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const latestTurns = useRef<Turn[]>([]);
  const currentRequest = useRef<AbortController | null>(null);
  const nextId = useRef(0);

  useEffect(() => () => currentRequest.current?.abort(), []);

  function updateTurns(update: (items: Turn[]) => Turn[]) {
    latestTurns.current = update(latestTurns.current);
    setTurns(latestTurns.current);
  }

  async function send(
    question: string,
    { retryId, signal }: { retryId?: number; signal?: AbortSignal } = {},
  ): Promise<Answer | undefined> {
    if (currentRequest.current || signal?.aborted) return;

    const id = retryId ?? ++nextId.current;
    const previousTurns = latestTurns.current;
    const request = new AbortController();
    currentRequest.current = request;
    const pending: Turn = { id, question, reply: { kind: "pending" } };
    updateTurns((items) =>
      retryId === undefined
        ? [...items, pending]
        : items.map((turn) => (turn.id === id ? pending : turn)),
    );

    function cancel() {
      request.abort();
      if (currentRequest.current !== request) return;
      currentRequest.current = null;
      updateTurns(() => previousTurns);
    }
    signal?.addEventListener("abort", cancel, { once: true });

    let reply: Turn["reply"];
    try {
      const response = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question,
          history: previousTurns
            .filter((turn) => (retryId === undefined || turn.id < retryId) && turn.reply.kind === "answer")
            .slice(-10)
            .flatMap((turn) =>
              turn.reply.kind === "answer"
                ? [{ question: turn.question, answer: turn.reply.answer.answer }]
                : [],
            ),
        }),
        signal: request.signal,
      });
      if (response.ok) {
        const answer: Answer = await response.json();
        reply = { kind: "answer", answer };
      } else {
        reply = {
          kind: "error",
          message: ERROR_MESSAGES[response.status] ?? UNAVAILABLE,
        };
      }
    } catch {
      reply = { kind: "error", message: UNAVAILABLE };
    } finally {
      signal?.removeEventListener("abort", cancel);
    }

    if (currentRequest.current === request && !request.signal.aborted) {
      currentRequest.current = null;
      updateTurns((items) =>
        items.map((turn) => (turn.id === id ? { ...turn, reply } : turn)),
      );
      return reply.kind === "answer" ? reply.answer : undefined;
    }
  }

  function reset() {
    currentRequest.current?.abort();
    currentRequest.current = null;
    updateTurns(() => []);
  }

  return {
    turns,
    isPending: turns.some((turn) => turn.reply.kind === "pending"),
    send,
    reset,
  };
}
