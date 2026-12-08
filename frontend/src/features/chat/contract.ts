export const QUESTION_MAX_LENGTH = 500;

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
};
