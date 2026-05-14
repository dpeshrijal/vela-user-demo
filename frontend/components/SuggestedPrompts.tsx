export const SUGGESTED_PROMPTS = [
  "Send $100 to Ram",
  "What is my KYC status?",
  "Why was this decision made?",
];

export function SuggestedPrompts({
  disabled,
  onPrompt,
}: {
  disabled: boolean;
  onPrompt: (message: string) => Promise<void>;
}) {
  return (
    <div className="prompt-row" aria-label="Suggested prompts">
      {SUGGESTED_PROMPTS.map((prompt) => (
        <button
          disabled={disabled}
          key={prompt}
          onClick={() => onPrompt(prompt)}
          type="button"
        >
          {prompt}
        </button>
      ))}
    </div>
  );
}
