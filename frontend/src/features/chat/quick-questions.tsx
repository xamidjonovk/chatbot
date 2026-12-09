import { ArrowUpRight } from "lucide-react";

const questions = [
  "HD-316FN necha litr?",
  "TC100P siqish taymeri qancha?",
  "C2600 da HEPA filtr bormi?",
];

export function QuickQuestions({ onSelect }: { onSelect: (question: string) => void }) {
  return (
    <ul className="suggestion-list" aria-label="Tavsiya etilgan savollar">
      {questions.map((question) => (
        <li key={question}>
          <button className="suggestion" type="button" onClick={() => onSelect(question)}>
            {question} <ArrowUpRight size={16} aria-hidden="true" />
          </button>
        </li>
      ))}
    </ul>
  );
}
