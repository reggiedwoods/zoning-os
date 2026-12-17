import { answerParts, highlight } from "./highlight";

describe("highlight", () => {
  it("splits around the first match", () => {
    expect(highlight("a quote here, quote", "quote")).toEqual([
      { start: 0, text: "a ", highlighted: false },
      { start: 2, text: "quote", highlighted: true },
      { start: 7, text: " here, quote", highlighted: false },
    ]);
  });

  it("returns the text unchanged when the quote is missing or blank", () => {
    expect(highlight("text", "absent")).toEqual([
      { start: 0, text: "text", highlighted: false },
    ]);
    expect(highlight("text", "  ")).toHaveLength(1);
  });

  it("keeps markup as plain text", () => {
    const segments = highlight("<script>x</script> rule", "rule");
    expect(segments[0]?.text).toBe("<script>x</script> ");
  });
});

describe("answerParts", () => {
  it("separates citation markers from text", () => {
    expect(answerParts("Seven feet[1] and more[2].")).toEqual([
      { kind: "text", start: 0, text: "Seven feet" },
      { kind: "cite", start: 10, number: 1 },
      { kind: "text", start: 13, text: " and more" },
      { kind: "cite", start: 22, number: 2 },
      { kind: "text", start: 25, text: "." },
    ]);
  });
});
