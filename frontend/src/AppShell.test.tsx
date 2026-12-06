/** @vitest-environment jsdom */
import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AppShell } from "./App";

const sharedProps = {
  session: { user_name: "Demo user", role: "facility_manager" as const, is_demo_account: true, facility_id: 1, facility_name: "Sunrise Community Clinic" },
  activeView: "overview" as const,
  onNavigate: vi.fn(),
  onSignOut: vi.fn(),
};

describe("sidebar role switcher", () => {
  it("switches between both demo accounts through the role menu", async () => {
    const user = userEvent.setup();
    const onSwitchRole = vi.fn();
    const { rerender } = render(<AppShell {...sharedProps} role="facility_manager" onSwitchRole={onSwitchRole} />);

    await user.click(screen.getByRole("button", { name: /switch workspace role/i }));
    expect(screen.getByRole("menu")).toBeTruthy();
    await user.click(screen.getByRole("menuitem", { name: /central admin/i }));
    expect(onSwitchRole).toHaveBeenLastCalledWith("central_admin");

    rerender(<AppShell {...sharedProps} role="central_admin" onSwitchRole={onSwitchRole} />);
    await user.click(screen.getByRole("button", { name: /switch workspace role/i }));
    await user.click(screen.getByRole("menuitem", { name: /facility manager/i }));
    expect(onSwitchRole).toHaveBeenLastCalledWith("facility_manager");
    expect(onSwitchRole).toHaveBeenCalledTimes(2);
  });
});
