export const QUESTION_MAX_LENGTH = 500;
export type ChatTurn = { question: string; answer: string };

export type AnswerStatus = "found" | "needs_model" | "not_found";

export type AnswerSource = {
  id: string;
  model: string;
  cells: string;
  url: string;
  section: string;
};

export type Answer = {
  status: AnswerStatus;
  answer: string;
  sources: AnswerSource[];
  usage?: { input_tokens: number; output_tokens: number; total_tokens: number } | null;
};
