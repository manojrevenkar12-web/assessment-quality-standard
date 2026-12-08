import { fireEvent, render, screen } from "@testing-library/react";
import App from "./App";
import report from "../public/data/report.json";

afterEach(() => vi.restoreAllMocks());

describe("console", () => {
  it("shows a loading state, then the ledger and every section", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify(report)));
    render(<App />);
    expect(screen.getByRole("status")).toBeTruthy();
    expect(await screen.findByRole("group", { name: "World" })).toBeTruthy();
    for (const t of ["Making the judgement explicit", "Which stage caused it", "What the Leadership Team sees"]) {
      expect(screen.getByText(t)).toBeTruthy();
    }
  });

  it("switches worlds and focuses a change", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify(report)));
    render(<App />);
    const group = await screen.findByRole("group", { name: "World" });
    const second = group.querySelectorAll("button")[1] as HTMLButtonElement;
    fireEvent.click(second);
    expect(second.getAttribute("aria-pressed")).toBe("true");
    const dot = screen.getAllByRole("button", { name: /^Change 3:/ })[0];
    fireEvent.click(dot);
    expect(dot.getAttribute("aria-pressed")).toBe("true");
  });

  it("says what to do when results are missing, and retries", async () => {
    const f = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("x", { status: 404 }));
    render(<App />);
    expect((await screen.findByRole("alert")).textContent).toMatch(/returned 404/);
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(f).toHaveBeenCalledTimes(2);
  });

  it("shows an empty state when no world has run", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({ ...report, worlds: [] })));
    render(<App />);
    expect(await screen.findByText("No worlds have run yet")).toBeTruthy();
  });
});
