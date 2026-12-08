import {
  ArrowUpRight,
  FileSpreadsheet,
  Refrigerator,
  WashingMachine,
  Wind,
} from "lucide-react";

const SUGGESTIONS = [
  {
    icon: Refrigerator,
    label: "Sovitkich sig‘imi",
    question: "HD-316FN necha litr?",
  },
  {
    icon: WashingMachine,
    label: "Kir yuvish mashinasi",
    question: "TC100P siqish taymeri qancha?",
  },
  {
    icon: Wind,
    label: "Changyutkich filtri",
    question: "C2600 da HEPA filtr bormi?",
  },
];

export function QuickQuestions({
  onSelect,
}: {
  onSelect: (question: string) => void;
}) {
  return (
    <aside className="quick-questions" aria-labelledby="suggestion-title">
      <h2 id="suggestion-title">Namunaviy savollar</h2>
      <ul className="suggestion-list">
        {SUGGESTIONS.map(({ icon: Icon, label, question }) => (
          <li key={question}>
            <button
              type="button"
              className="suggestion"
              onClick={() => onSelect(question)}
            >
              <span className="suggestion-icon">
                <Icon size={19} aria-hidden="true" />
              </span>
              <span className="suggestion-text">
                <span>{label}</span>
                <small>{question}</small>
              </span>
              <ArrowUpRight
                className="suggestion-arrow"
                size={15}
                aria-hidden="true"
              />
            </button>
          </li>
        ))}
      </ul>
      <div className="catalog-note">
        <FileSpreadsheet size={17} aria-hidden="true" />
        <p>
          <strong>Excel manbasi</strong>
          Javob ostida FAQ katagi va rasmiy havola ko‘rinadi.
        </p>
      </div>
    </aside>
  );
}
