import { describe, expect, it } from "@jest/globals";

import { safeWebUrl, validateCandidate } from "../src/lib/candidate-form";
import { listQuery } from "../src/lib/pipeline";

function candidateForm(overrides: Record<string, string> = {}) {
  const form = new FormData();
  for (const [name, value] of Object.entries({
    full_name: "  Fixture Candidate  ",
    email: "fixture@example.com",
    phone: "555-0100",
    position: "Executive Assistant",
    experience_years: "0",
    ...overrides,
  })) {
    form.set(name, value);
  }
  return form;
}

describe("safeWebUrl", () => {
  it("normalizes a valid HTTPS URL", () => {
    expect(safeWebUrl("https://example.com")).toBe("https://example.com/");
  });

  it.each(["unavailable", "ftp://example.com", ""])("rejects unusable URL %s", (value) => {
    expect(safeWebUrl(value)).toBeNull();
  });
});

describe("validateCandidate", () => {
  it("trims names and keeps zero experience and unset links", () => {
    expect(validateCandidate(candidateForm()).candidate).toMatchObject({
      full_name: "Fixture Candidate",
      experience_years: 0,
      linkedin_url: null,
      cv_url: null,
    });
  });

  it("identifies specific invalid fields", () => {
    const result = validateCandidate(candidateForm({
      full_name: " ", email: "incorrect", experience_years: "-1", linkedin_url: "ftp://example.com",
    }));
    expect(Object.keys(result.errors ?? {}).sort()).toEqual([
      "email", "experience_years", "full_name", "linkedin_url",
    ]);
  });
});

describe("listQuery", () => {
  it("keeps validated filters and ordinary decimal page numbers", () => {
    const input = new URLSearchParams("status=received&stage=review&search=+Fixture+&page=12");
    expect(listQuery(input).toString()).toBe("status=received&stage=review&search=Fixture&page=12");
  });

  it.each(["0", "-2", "1.25", "0x10", "1e2"])("drops invalid page %s and unsupported filters", (page) => {
    const input = new URLSearchParams({ status: "unknown", stage: "unknown", page });
    expect(listQuery(input).toString()).toBe("");
  });
});
