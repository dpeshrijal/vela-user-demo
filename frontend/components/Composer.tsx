"use client";

import { FormEvent } from "react";
import { SuggestedPrompts } from "@/components/SuggestedPrompts";

export function Composer({
  error,
  input,
  isSending,
  onInputChange,
  onPrompt,
  onSubmit,
  placeholder,
}: {
  error: string | null;
  input: string;
  isSending: boolean;
  onInputChange: (value: string) => void;
  onPrompt: (message: string) => Promise<void>;
  onSubmit: () => Promise<void>;
  placeholder: string;
}) {
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await onSubmit();
  }

  return (
    <div className="composer-shell">
      <form className="composer" onSubmit={handleSubmit}>
        <span className="composer-mark" aria-hidden="true">
          V
        </span>
        <input
          aria-label="Message the AI payment agent"
          onChange={(event) => onInputChange(event.target.value)}
          placeholder={placeholder}
          value={input}
        />
        <button disabled={isSending || !input.trim()} type="submit">
          Send
        </button>
      </form>

      <SuggestedPrompts disabled={isSending} onPrompt={onPrompt} />

      {error ? <p className="composer-error">{error}</p> : null}
      <p className="poc-note">POC environment. Payment execution is simulated.</p>
    </div>
  );
}
