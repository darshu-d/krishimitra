import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Answer } from "./Answer";
import type { ChatResult } from "./api";

const result: ChatResult = {
  answer: "Spray tricyclazole 0.6 g per litre [S1]. <b>not html</b>",
  language: "en",
  grounded: true,
  citations: [{ tag: "S1", doc_id: "paddy-blast", title: "Paddy blast", section: "Management",
    source: "TNAU", url: "", text: "Spray tricyclazole 75 WP at 0.6 g per litre." }],
  tools: [{ tool: "search_advisories", input: { query: "paddy blast" }, error: false, ms: 5 }],
  tool_outputs: {},
  latency_ms: 1200,
  usage: {},
};

describe("Answer", () => {
  it("turns citation markers into buttons that open the passage", () => {
    render(<Answer result={result} />);
    expect(screen.queryByText(/75 WP/)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "source S1" }));
    expect(screen.getByText(/75 WP/)).toBeTruthy();
  });

  it("renders model text as text, not HTML", () => {
    const { container } = render(<Answer result={result} />);
    expect(container.querySelector("b")).toBeNull();
  });

  it("warns when the answer is not grounded", () => {
    render(<Answer result={{ ...result, grounded: false, citations: [] }} />);
    expect(screen.getByText(/KVK/)).toBeTruthy();
  });
});
