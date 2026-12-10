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
  const currentRequest = useRef<AbortController | null>(null);
  const nextId = useRef(0);

  useEffect(() => () => currentRequest.current?.abort(), []);

  async function send(question: string, retryId?: number): Promise<void> {
    if (currentRequest.current) return;

    const id = retryId ?? ++nextId.current;
    const request = new AbortController();
    currentRequest.current = request;
    const pending: Turn = { id, question, reply: { kind: "pending" } };
    setTurns((items) =>
      retryId === undefined
        ? [...items, pending]
        : items.map((turn) => (turn.id === id ? pending : turn)),
    );

    let reply: Turn["reply"];
    try {
      const response = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question,
          history: turns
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
    }

    if (currentRequest.current === request && !request.signal.aborted) {
      currentRequest.current = null;
      setTurns((items) =>
        items.map((turn) => (turn.id === id ? { ...turn, reply } : turn)),
      );
    }
  }

  function reset() {
    currentRequest.current?.abort();
    currentRequest.current = null;
    setTurns([]);
  }

  return {
    turns,
    isPending: turns.some((turn) => turn.reply.kind === "pending"),
    send,
    reset,
  };
}
