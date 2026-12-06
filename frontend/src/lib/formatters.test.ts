import { describe, expect, it } from "vitest";
import { formatQuantity, statusClass } from "./formatters";

describe("MediGuard display formatting", () => {
  it("formats quantities using the Indian grouping convention", () => {
    expect(formatQuantity(125000)).toBe("1,25,000");
  });

  it("turns trust labels into stable UI classes", () => {
    expect(statusClass("Needs verification")).toBe("needs-verification");
  });
});
